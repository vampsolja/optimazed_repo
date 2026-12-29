#!/usr/bin/env python3
"""Build a static documentation site from the Markdown tree without dependencies.

Converts README, docs/ and examples/ Markdown files to HTML with navigation,
prev/next links and a client-side search index. Output is a plain static site
suitable for GitHub Pages.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import posixpath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from xml.sax.saxutils import escape as xml_escape

from check_site import SITEMAP_NS, audit_site
from check_translations import english_counterpart, russian_counterpart
from site_output import inspect_output, publish_output, validate_output_path, write_manifest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "site"
CORPUS_FILES = (
    "README.md", "CHANGELOG.md", "README.ru.md", "CHANGELOG.ru.md",
    "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md", "SUPPORT.md", "GOVERNANCE.md",
    "CONTRIBUTING.ru.md", "CODE_OF_CONDUCT.ru.md", "SECURITY.ru.md", "SUPPORT.ru.md", "GOVERNANCE.ru.md",
)
CORPUS_DIRS = ("docs", "examples")
SKIP_PARTS = {"__pycache__", "work", ".venv", "site", "node_modules", "reports", ".git", ".github", ".opencode", "skills", "agents"}
# Only these reviewed Markdown references may cross the excluded-directory boundary.
REFERENCE_SKILLS = (
    "agent-efficiency", "agent-learning", "claim-freshness", "code-change",
    "fact-verification", "failure-investigation", "graphify-context", "headroom-context", "knowledge-curation",
    "legal-intake", "mcp-evaluation", "sdlc-intake", "sdlc-release", "sdlc-verify",
    "secure-review", "subagent-review",
)
REFERENCE_AGENTS = (
    "code-reviewer", "fact-checker", "freshness-reviewer", "knowledge-reviewer",
    "sdlc-release-reviewer",
)
REFERENCE_FILES = {
    Path(".github/pull_request_template.md"),
    *(Path(".opencode/skills") / name / "SKILL.md" for name in REFERENCE_SKILLS),
    *(Path(".opencode/agents") / f"{name}.md" for name in REFERENCE_AGENTS),
}
REFERENCE_FILES |= {
    counterpart for path in REFERENCE_FILES
    if (counterpart := russian_counterpart(path)) is not None
}
SITE_ASSETS = (
    "LICENSE",
    "scripts/coverage_report.py",
    "scripts/case_study_quality.py",
    "docs/sdlc/task.schema.json",
    "docs/case-studies/quality-gates.json",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/feature_request.yml",
)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
ROBOTS = "User-agent: *\nAllow: /\n"
BASE_URL = os.environ.get("SITE_BASE_URL", "")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TABLE_ROW = re.compile(r"^\s*\|.*\|\s*$")
TABLE_SPLIT = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
LIST_ITEM = re.compile(r"^(\s*)([-*]|\d+[.)])\s+(.*)$")
FENCE = re.compile(r"^\s*(```|~~~)\s*([A-Za-z0-9_-]*)\s*$")
BLOCKQUOTE = re.compile(r"^\s*>\s?(.*)$")


def escape(text: str) -> str:
    return html.escape(text, quote=False)


def is_corpus(path: Path) -> bool:
    if path in REFERENCE_FILES:
        return True
    if path.parts[:2] == ("docs", "superpowers") or path.parts[:3] == ("docs", "ru", "superpowers"):
        # Internal superpowers artifacts: plans and specs are not published.
        return False
    if any(part.startswith(".") or part in SKIP_PARTS for part in path.parts):
        return False
    if path.as_posix() in CORPUS_FILES:
        return True
    parts = path.parts
    return bool(parts) and parts[0] in CORPUS_DIRS and path.suffix == ".md"


def safe_source(path: Path) -> bool:
    """Reject symlinks, including symlinked parents, and paths outside the repository."""
    if path.is_absolute() or ".." in path.parts:
        return False
    source = ROOT / path
    return (
        source.is_file()
        and source.resolve().is_relative_to(ROOT.resolve())
        and not any((ROOT / parent).is_symlink() for parent in (path, *path.parents))
    )


def collect_corpus() -> list[Path]:
    files = [
        path.relative_to(ROOT)
        for path in sorted(ROOT.rglob("*.md"))
        if is_corpus(path.relative_to(ROOT)) and safe_source(path.relative_to(ROOT))
    ]
    ordered = [Path(name) for name in CORPUS_FILES if safe_source(Path(name))]
    ordered.extend(path for path in files if path.as_posix() not in CORPUS_FILES)
    return ordered


def relative_url(url: str, page_dir: Path) -> str:
    base = page_dir.as_posix().strip("/") or "."
    return posixpath.relpath(url, base) if base != "." else url


def published_path(path: Path) -> Path:
    """Keep reviewed hidden-source references outside excluded artifact directories."""
    if path.parts[:1] == (".opencode",):
        return Path("reference", "opencode", *path.parts[1:])
    if path.parts[:1] == (".github",):
        return Path("reference", "github", *path.parts[1:])
    return path


def page_url(path: Path) -> str:
    if path.is_absolute():
        path = path.resolve().relative_to(ROOT.resolve())
    relative = published_path(path).as_posix()
    if relative == "README.md":
        return "index.html"
    return relative[:-3] + ".html"


def rewrite_link(target: str, page_dir: Path) -> str:
    url = urlsplit(target)
    if url.scheme or url.netloc or not url.path:
        return target
    path = Path(unquote(url.path))
    resolved = (ROOT / page_dir / path).resolve()
    if not resolved.is_relative_to(ROOT.resolve()):
        return target
    source = resolved.relative_to(ROOT.resolve())
    destination = page_url(source) if path.suffix == ".md" else published_path(source).as_posix()
    return (
        relative_url(destination, published_path(page_dir))
        + ("?" + url.query if url.query else "")
        + ("#" + url.fragment if url.fragment else "")
    )


def inline(text: str, page_dir: Path) -> str:
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\s][^*]*?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{escape(rewrite_link(m.group(2), page_dir))}">{m.group(1)}</a>', text)
    return text


def slug(text: str) -> str:
    value = re.sub(r"[^\wа-яёА-ЯЁ-]+", "-", text.lower()).strip("-")
    return value[:60] or "section"


def markdown_to_html(text: str, page_dir: Path) -> tuple[str, str]:
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                lines = lines[index + 1 :]
                break

    body: list[str] = []
    title = ""
    used_ids: set[str] = set()
    fence: str | None = None
    fence_buffer: list[str] = []
    list_stack: list[str] = []
    open_li = False
    paragraph: list[str] = []
    table: list[list[str]] = []

    def close_paragraph() -> None:
        if paragraph:
            body.append("<p>" + inline(" ".join(paragraph), page_dir) + "</p>")
            paragraph.clear()

    def close_table() -> None:
        if not table:
            return
        rows = table
        body.append("<table><tbody>")
        for row in rows:
            body.append("<tr>" + "".join(f"<td>{inline(cell, page_dir)}</td>" for cell in row) + "</tr>")
        body.append("</tbody></table>")
        table.clear()

    def close_list() -> None:
        nonlocal open_li
        while list_stack:
            if open_li:
                body.append("</li>")
                open_li = False
            body.append(f"</{list_stack.pop()}>")

    def unique_slug(text: str) -> str:
        base = slug(text)
        candidate = base
        suffix = 1
        while candidate in used_ids:
            suffix += 1
            candidate = f"{base}-{suffix}"
        used_ids.add(candidate)
        return candidate

    for line in lines:
        fence_match = FENCE.match(line)
        if fence_match:
            if fence is None:
                close_paragraph()
                close_table()
                close_list()
                fence, fence_buffer = fence_match.group(1), []
            else:
                body.append(
                    "<pre><code>"
                    + escape("\n".join(fence_buffer))
                    + "</code></pre>"
                )
                fence, fence_buffer = None, []
            continue
        if fence is not None:
            fence_buffer.append(line)
            continue

        heading = HEADING.match(line)
        if heading:
            close_paragraph()
            close_table()
            close_list()
            level = len(heading.group(1))
            title_text = heading.group(2).strip()
            if level == 1 and not title:
                title = title_text
            identifier = unique_slug(title_text)
            body.append(
                f"<h{level} id=\"{identifier}\">{inline(title_text, page_dir)}</h{level}>"
            )
            continue

        if TABLE_ROW.match(line):
            close_paragraph()
            close_list()
            if TABLE_SPLIT.match(line):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            table.append(cells)
            continue
        close_table()

        quote = BLOCKQUOTE.match(line)
        if quote:
            close_paragraph()
            close_list()
            body.append("<blockquote><p>" + inline(quote.group(1), page_dir) + "</p></blockquote>")
            continue

        item = LIST_ITEM.match(line)
        if item:
            close_paragraph()
            indent, marker, content = item.groups()
            depth = min(len(indent) // 2, 1)
            tag = "ul" if marker in {"-", "*"} else "ol"
            while len(list_stack) > depth + 1:
                if open_li:
                    body.append("</li>")
                    open_li = False
                body.append(f"</{list_stack.pop()}>")
            if list_stack and len(list_stack) == depth + 1 and list_stack[-1] != tag:
                if open_li:
                    body.append("</li>")
                    open_li = False
                body.append(f"</{list_stack.pop()}>")
            if open_li:
                body.append("</li>")
                open_li = False
            if len(list_stack) < depth + 1:
                body.append(f"<{tag}>")
                list_stack.append(tag)
            body.append("<li>" + inline(content, page_dir))
            open_li = True
            continue
        close_list()

        if not line.strip():
            close_paragraph()
            continue
        paragraph.append(line.strip())

    close_paragraph()
    close_table()
    close_list()
    if fence is not None:
        body.append("<pre><code>" + escape("\n".join(fence_buffer)) + "</code></pre>")
    return "\n".join(body), title or "Без названия"


STYLE = """:root {
  --bg: #0f1117; --panel: #161a23; --text: #d7dae2; --muted: #9aa2b1;
  --accent: #6ea8fe; --border: #262b38; --code-bg: #1c2130;
}
* { box-sizing: border-box; }
body { margin: 0; font: 15px/1.65 -apple-system, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); }
a { color: var(--accent); text-decoration: none; }
.content a { text-decoration: underline; text-underline-offset: 2px; }
a:hover { text-decoration: underline; }
.layout { display: flex; min-height: 100vh; }
nav.sidebar { width: 280px; flex: 0 0 280px; background: var(--panel); border-right: 1px solid var(--border); padding: 16px; overflow-y: auto; position: sticky; top: 0; height: 100vh; }
nav.sidebar h1 { font-size: 16px; margin: 0 0 12px; }
nav.sidebar h1 a { color: var(--text); }
nav.sidebar .group { margin: 14px 0 6px; font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
nav.sidebar ul { list-style: none; margin: 0; padding: 0; }
nav.sidebar li { margin: 2px 0; }
nav.sidebar li a { display: block; padding: 4px 8px; border-radius: 6px; color: var(--text); font-size: 13.5px; }
nav.sidebar li a:hover { background: var(--border); text-decoration: none; }
nav.sidebar li a.active { background: var(--border); color: var(--accent); }
main { padding: 28px 40px; max-width: 980px; min-width: 0; }
#search-box { width: 100%; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 13.5px; }
#search-results { margin-top: 8px; }
#search-results .hit { padding: 6px 8px; border-radius: 6px; }
#search-results .hit:hover { background: var(--border); }
#search-results .hit .snippet { display: block; color: var(--muted); font-size: 12.5px; }
#search-results .status { display: block; color: var(--muted); font-size: 12.5px; }
#search-results button { margin-top: 6px; padding: 4px 9px; border-radius: 6px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 12.5px; cursor: pointer; }
.content h1 { font-size: 26px; margin: 8px 0 16px; }
.content h2 { font-size: 20px; margin: 26px 0 10px; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
.content h3 { font-size: 17px; margin: 20px 0 8px; }
.content pre { background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 12px; overflow-x: auto; font-size: 13px; }
.content code { background: var(--code-bg); border-radius: 4px; padding: 1px 5px; font-size: 13px; overflow-wrap: anywhere; }
.content pre code { padding: 0; background: none; }
.content table { border-collapse: collapse; margin: 12px 0; display: block; overflow-x: auto; }
.content td { border: 1px solid var(--border); padding: 6px 10px; font-size: 14px; }
.content blockquote { border-left: 3px solid var(--accent); margin: 10px 0; padding: 4px 12px; color: var(--muted); }
.content ul, .content ol { padding-left: 24px; }
.pager { display: flex; justify-content: space-between; margin-top: 40px; border-top: 1px solid var(--border); padding-top: 14px; }
.pager .next { text-align: right; }
.pager span { color: var(--muted); font-size: 13px; display: block; }
.lang-switch { margin: 0 0 8px; font-size: 13px; text-align: right; }
footer.site { margin: 30px 0 0; color: var(--muted); font-size: 12.5px; }
@media (max-width: 900px) { .layout { flex-direction: column; } nav.sidebar { position: static; width: auto; height: auto; } }
@media (max-width: 640px) {
  main { padding: 20px 16px; }
  .pager { flex-direction: column; gap: 12px; }
  .pager .next { text-align: left; }
}
"""

SEARCH_JS = """(function () {
  var box = document.getElementById('search-box');
  var out = document.getElementById('search-results');
  if (!box || !out) return;
  var index = null;
  var loading = false;
  var failed = false;
  var root = new URL(SITE_ROOT || './', document.baseURI);
  function resultURL(value) {
    if (typeof value !== 'string') return null;
    try {
      var target = new URL(value, root);
      if (target.protocol !== root.protocol || target.origin !== root.origin ||
          !target.pathname.startsWith(root.pathname) || !target.pathname.endsWith('.html') ||
          /%2f|%5c/i.test(target.pathname) ||
          target.username || target.password) return null;
      return target.href;
    } catch (error) {
      return null;
    }
  }
  function showStatus(message, retry) {
    out.replaceChildren();
    var status = document.createElement('span');
    status.className = 'status';
    status.textContent = message;
    out.appendChild(status);
    if (retry) {
      var button = document.createElement('button');
      button.type = 'button';
      button.textContent = window.SEARCH_RETRY || 'Retry search';
      button.addEventListener('click', load);
      out.appendChild(button);
    }
  }
  function load() {
    if (index !== null || loading) return;
    loading = true;
    failed = false;
    run();
    Promise.resolve().then(function () {
      return fetch(new URL('search-index.json', root).href);
    }).then(function (response) {
      if (!response.ok) throw new Error('Search index request failed');
      return response.json();
    }).then(function (data) {
      if (!Array.isArray(data)) throw new Error('Invalid search index');
      index = data;
      loading = false;
      run();
    }).catch(function () {
      loading = false;
      failed = true;
      run();
    });
  }
  function run() {
    var query = box.value.trim().toLowerCase();
    out.replaceChildren();
    if (query.length < 2) return;
    if (index === null) {
      if (failed) showStatus(window.SEARCH_ERROR || 'Search is unavailable. Try again.', true);
      else if (loading) showStatus(window.SEARCH_LOADING || 'Loading search...', false);
      else load();
      return;
    }
    var terms = query.split(/\\s+/).filter(Boolean);
    var scored = [];
    for (var i = 0; i < index.length; i++) {
      var page = index[i];
      if (!page || typeof page.title !== 'string' || typeof page.text !== 'string') continue;
      var href = resultURL(page.url);
      if (!href) continue;
      var score = 0;
      for (var t = 0; t < terms.length; t++) {
        var term = terms[t];
        if (page.title.toLowerCase().indexOf(term) !== -1) score += 5;
        if (page.text.indexOf(term) !== -1) score += 1;
      }
      if (score > 0) scored.push([score, page, href]);
    }
    scored.sort(function (a, b) { return b[0] - a[0]; });
    scored.slice(0, 10).forEach(function (item) {
      var page = item[1];
      var snippet = '';
      for (var t = 0; t < terms.length && !snippet; t++) {
        var at = page.text.indexOf(terms[t]);
        if (at !== -1) snippet = page.text.slice(Math.max(0, at - 40), at + 90);
      }
      var link = document.createElement('a');
      link.className = 'hit';
      link.href = item[2];
      link.textContent = page.title;
      var detail = document.createElement('span');
      detail.className = 'snippet';
      detail.textContent = snippet;
      link.appendChild(detail);
      out.appendChild(link);
    });
    if (!out.firstChild) {
      var empty = document.createElement('span');
      empty.className = 'status';
      empty.textContent = window.SEARCH_EMPTY || 'Nothing found.';
      out.appendChild(empty);
    }
  }
  box.addEventListener('input', run);
  box.addEventListener('focus', load);
})();
"""


def strip_markdown(text: str) -> str:
    text = re.sub(r"```[a-zA-Z0-9_-]*\n.*?\n```", " ", text, flags=re.DOTALL)
    text = re.sub(r"```[a-zA-Z0-9_-]*.*", " ", text)
    text = re.sub(r"[|#>*`_]", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def summarize(text: str, limit: int = 155) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    head = text[:limit].rsplit(" ", 1)[0].rstrip(" ,.;:")
    return (head or text[:limit].rstrip(" ,.;:")) + "…"


def page_description(raw: str, title: str, fallback: str | None = None) -> str:
    """Return a short plain-text summary of the first prose paragraph."""
    lines = raw.splitlines()
    if lines and lines[0].strip() == "---":
        for number, line in enumerate(lines[1:], 1):
            if line.strip() == "---":
                lines = lines[number + 1 :]
                break
    prose = []
    in_fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped:
            if prose:
                break
            continue
        if stripped.startswith(("#", "|", ">", "<", "- ", "* ", "1. ", "2. ")):
            continue
        plain = strip_markdown(stripped).replace("{{", "").replace("}}", "").strip()
        if not plain or (plain.endswith(":") and len(plain) < 40):
            continue
        prose.append(stripped)
        if len(" ".join(prose)) >= 240:
            break
    summary = summarize(strip_markdown(" ".join(prose)))
    if "{{" in summary or len(summary) < 12:
        return fallback or title
    return summary


def normalize_base_url(value: str | None) -> str | None:
    """Return a trailing-slash http(s) base URL, or None when unset."""
    if value is None:
        return None
    raw = value.strip(" ")
    if not raw:
        return None
    if "\\" in raw or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in raw):
        raise ValueError("base URL must not include whitespace, control characters, or backslashes")
    if "?" in raw or "#" in raw:
        raise ValueError("base URL must not include a query or fragment")
    try:
        parts = urlsplit(raw)
        # urlsplit validates port ranges only when the port is accessed.
        _ = parts.port
    except ValueError as error:
        raise ValueError("base URL has an invalid host or port") from error
    if parts.scheme not in {"http", "https"} or not parts.hostname or parts.netloc.endswith(":"):
        raise ValueError("base URL must be an absolute http or https URL with a host and valid port")
    if parts.username is not None:
        raise ValueError("base URL must not include credentials")
    path = parts.path if parts.path.endswith("/") else parts.path + "/"
    return f"{parts.scheme}://{parts.netloc}{path}"


def robots_txt(base_url: str | None) -> str:
    text = ROBOTS
    if base_url:
        text += f"Sitemap: {base_url}sitemap.xml\n"
    return text


def git_lastmods(paths: list[Path]) -> dict[Path, str]:
    """Map tracked source paths to the commit date of their latest change."""
    wanted = {path.as_posix() for path in paths}
    if not wanted:
        return {}
    try:
        completed = subprocess.run(
            [
                "git", "-C", str(ROOT), "--literal-pathspecs",
                "log", "--topo-order", "--format=%x00%cs", "--name-only", "-z",
                "--", *sorted(wanted),
            ],
            capture_output=True,
            encoding="utf-8",
            errors="surrogateescape",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if completed.returncode != 0:
        return {}
    dates: dict[str, str] = {}
    current = ""
    for token in completed.stdout.split("\0"):
        # Git adds one newline between the commit date and the first path.
        value = token.removeprefix("\n")
        if not value:
            continue
        if ISO_DATE.fullmatch(value):
            current = value
        elif value in wanted and value not in dates and current:
            dates[value] = current
    return {path: dates[path.as_posix()] for path in paths if path.as_posix() in dates}


def sitemap_xml(pages: list[dict], base_url: str, lastmods: dict[Path, str] | None = None) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<urlset xmlns="{SITEMAP_NS}">',
    ]
    dates = lastmods or {}
    for page in pages:
        loc = xml_escape(base_url + quote(page["url"]))
        lastmod = dates.get(page["path"])
        if lastmod:
            lines.append(f"<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod></url>")
        else:
            lines.append(f"<url><loc>{loc}</loc></url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class FaviconMark:
    extent: int
    radius: int
    background: str
    accent: str
    stroke: int
    points: tuple[tuple[int, int], ...]


FAVICON_MARK = FaviconMark(
    extent=64,
    radius=14,
    background="#0f1117",
    accent="#6ea8fe",
    stroke=7,
    points=((18, 34), (27, 43), (46, 22)),
)


def favicon_svg() -> str:
    mark = FAVICON_MARK
    points = " ".join(f"{x},{y}" for x, y in mark.points)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {mark.extent} {mark.extent}"'
        ' role="img" aria-label="AI SDLC Control Plane">\n'
        f'<rect width="{mark.extent}" height="{mark.extent}" rx="{mark.radius}" fill="{mark.background}"/>\n'
        f'<polyline points="{points}" fill="none" stroke="{mark.accent}" stroke-width="{mark.stroke}"'
        ' stroke-linecap="round" stroke-linejoin="round"/>\n'
        "</svg>\n"
    )


def _distance_to_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    if not length:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length))
    return ((px - (ax + t * dx)) ** 2 + (py - (ay + t * dy)) ** 2) ** 0.5


def favicon_ico(size: int = 32) -> bytes:
    """Rasterize the shared mark into a single-image, 32-bit ICO fallback."""
    mark = FAVICON_MARK
    scale = mark.extent / size
    radius = mark.radius
    half_stroke = mark.stroke / 2
    background = bytes.fromhex(mark.background[1:])[::-1] + b"\xff"
    accent = bytes.fromhex(mark.accent[1:])[::-1] + b"\xff"
    segments = tuple(pairwise(mark.points))
    xor = bytearray()
    mask_stride = ((size + 31) // 32) * 4
    mask = bytearray(mask_stride * size)
    for y in range(size - 1, -1, -1):
        for x in range(size):
            px, py = (x + 0.5) * scale, (y + 0.5) * scale
            corner_x = min(max(px, radius), mark.extent - radius)
            corner_y = min(max(py, radius), mark.extent - radius)
            inside = (px - corner_x) ** 2 + (py - corner_y) ** 2 <= radius**2
            if not inside:
                xor.extend((0, 0, 0, 0))
                mask[(size - 1 - y) * mask_stride + x // 8] |= 0x80 >> (x % 8)
                continue
            stroke = min(
                _distance_to_segment(px, py, *start, *end) for start, end in segments
            )
            xor.extend(accent if stroke <= half_stroke else background)
    header = struct.pack(
        "<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0
    )
    entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(header) + len(xor) + len(mask), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + header + xor + mask


def build(out: Path, quiet: bool = False, base_url: str | None = None) -> dict:
    base_url = normalize_base_url(base_url if base_url is not None else BASE_URL)
    out = validate_output_path(
        out, ROOT, (*CORPUS_DIRS, "scripts", "tests", "work", "reports")
    )
    previous = inspect_output(out)
    corpus = collect_corpus()
    if not corpus:
        raise ValueError("no markdown corpus found")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".site-build-", dir=out.parent) as directory:
        stage = Path(directory) / "content"
        result = _render_site(stage, corpus, base_url)
        write_manifest(stage)
        validate_output_path(out, ROOT, (*CORPUS_DIRS, "scripts", "tests", "work", "reports"))
        publish_output(stage, out, previous)
    if not quiet:
        print(f"Built {result['pages']} pages into {out.relative_to(ROOT.resolve())}")
    return {"pages": result["pages"], "out": str(out.relative_to(ROOT.resolve()))}


def _render_site(out: Path, corpus: list[Path], base_url: str | None = None) -> dict:
    out.mkdir(parents=True)
    for name in SITE_ASSETS:
        asset = Path(name)
        if safe_source(asset):
            target = out / published_path(asset)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / asset, target)

    pages = []
    entries = []
    for path in corpus:
        raw = (ROOT / path).read_text(encoding="utf-8")
        body, fallback_title = markdown_to_html(raw, path.parent)
        title = fallback_title
        if path.name == "README.en.md":
            title = "AI SDLC Control Plane — English summary"
        url = page_url(path)
        target = out / url
        target.parent.mkdir(parents=True, exist_ok=True)
        pages.append({"path": path, "url": url, "title": title, "body": body, "source": raw})
        entries.append({"title": title, "url": url, "text": strip_markdown(raw).lower()})

    titles = {page["path"]: page["title"] for page in pages}
    for page in pages:
        page_dir = Path(page["url"]).parent
        site_root = posixpath.relpath(".", page_dir.as_posix() or ".") if page_dir.as_posix() not in ("", ".") else ""
        if site_root:
            site_root += "/"
        is_russian = english_counterpart(page["path"]) is not None
        lang = "ru" if is_russian else "en"
        nav_corpus = [
            candidate
            for candidate in corpus
            if (english_counterpart(candidate) is not None) == is_russian
        ]
        labels = {
            "en": {
                "docs": "Documentation",
                "examples": "Examples",
                "overview": "Overview",
                "search": "Search documentation...",
                "prev": "Previous",
                "next": "Next",
                "footer": "Static documentation built by scripts/build_site.py from Markdown.",
                "switch": "Русский",
            },
            "ru": {
                "docs": "Документация",
                "examples": "Примеры",
                "overview": "Обзор",
                "search": "Поиск по документации...",
                "prev": "Предыдущая",
                "next": "Следующая",
                "footer": "Статическая документация, собранная scripts/build_site.py. Обновляется при изменении Markdown.",
                "switch": "English",
            },
        }[lang]
        groups: dict[str, list[tuple[str, str, str]]] = {}
        for candidate in nav_corpus:
            url = page_url(candidate)
            label = titles[candidate]
            top = candidate.parts[0]
            section = labels["docs"] if top == "docs" else (labels["examples"] if top == "examples" else labels["overview"])
            groups.setdefault(section, []).append((label, url, str(candidate)))
        home = Path("README.ru.md") if is_russian else Path("README.md")
        if home not in titles:
            home = Path("README.md")
        home_url = relative_url(page_url(home), page_dir)
        nav = ['<nav class="sidebar">', f'<h1><a href="{home_url}">AI SDLC Control Plane</a></h1>']
        nav.append(f'<input id="search-box" type="search" placeholder="{escape(labels["search"])}" autocomplete="off">')
        nav.append('<div id="search-results" role="status" aria-live="polite"></div>')
        for section in sorted(groups):
            nav.append(f'<div class="group">{escape(section)}</div>')
            nav.append("<ul>")
            for label, url, _ in groups[section]:
                active = " class=\"active\"" if url == page["url"] else ""
                nav.append(f'<li><a href="{relative_url(url, page_dir)}"{active}>{escape(label)}</a></li>')
            nav.append("</ul>")
        nav.append("</nav>")

        counterpart = russian_counterpart(page["path"]) if not is_russian else english_counterpart(page["path"])
        lang_switch = ""
        if counterpart in titles:
            assert counterpart is not None
            lang_url = relative_url(page_url(counterpart), page_dir)
            lang_switch = f'<div class="lang-switch"><a href="{lang_url}">{escape(labels["switch"])}</a></div>'

        index = [item for item in nav_corpus if item != page["path"]]
        prev_url = relative_url(page_url(index[0]), page_dir) if index else page["url"]
        next_url = relative_url(page_url(index[-1]), page_dir) if index else page["url"]
        prev_title = titles.get(index[0], "") if index else ""
        next_title = titles.get(index[-1], "") if index else ""

        html_page = TEMPLATE.format(
            title=escape(page["title"]),
            description=html.escape(
                page_description(
                    page["source"],
                    page["title"],
                    fallback=(
                        f"Шаблон документа «{page['title']}» из базы знаний AI SDLC."
                        if is_russian
                        else f"{page['title']} — document template from the AI SDLC knowledge base."
                    ),
                ),
                quote=True,
            ),
            lang=lang,
            style=STYLE,
            nav="\n".join(nav),
            content=page["body"],
            site_root=site_root,
            lang_switch=lang_switch,
            search_empty=escape("Ничего не найдено." if is_russian else "Nothing found."),
            search_loading=escape("Загрузка поиска..." if is_russian else "Loading search..."),
            search_error=escape("Поиск недоступен. Повторите попытку." if is_russian else "Search is unavailable. Try again."),
            search_retry=escape("Повторить поиск" if is_russian else "Retry search"),
            prev_label=labels["prev"],
            next_label=labels["next"],
            footer=labels["footer"],
            prev_url=prev_url,
            prev_title=escape(prev_title),
            next_url=next_url,
            next_title=escape(next_title),
        )
        (out / page["url"]).write_text(html_page, encoding="utf-8")

    (out / "style.css").write_text(STYLE, encoding="utf-8")
    (out / "search.js").write_text(SEARCH_JS, encoding="utf-8")
    (out / "search-index.json").write_text(
        json.dumps(entries, ensure_ascii=False), encoding="utf-8"
    )
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (out / "robots.txt").write_text(robots_txt(base_url), encoding="utf-8")
    (out / "favicon.svg").write_text(favicon_svg(), encoding="utf-8")
    (out / "favicon.ico").write_bytes(favicon_ico())
    if base_url:
        lastmods = git_lastmods([page["path"] for page in pages])
        (out / "sitemap.xml").write_text(
            sitemap_xml(pages, base_url, lastmods), encoding="utf-8"
        )
    audit = audit_site(out)
    if audit.errors:
        raise ValueError(f"site link check failed ({len(audit.errors)} errors):\n" + "\n".join(audit.errors[:20]))
    return {"pages": len(pages)}


TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" type="image/svg+xml" href="{site_root}favicon.svg">
<link rel="icon" href="{site_root}favicon.ico" sizes="32x32">
<meta name="description" content="{description}">
<title>{title} — AI SDLC Control Plane</title>
<style>{style}</style>
</head>
<body>
<div class="layout">
{nav}
<main>
{lang_switch}
<article class="content">
{content}
</article>
<div class="pager">
<div><span>{prev_label}</span><a href="{prev_url}">{prev_title}</a></div>
<div class="next"><span>{next_label}</span><a href="{next_url}">{next_title}</a></div>
</div>
<footer class="site">{footer}</footer>
</main>
</div>
<script>var SITE_ROOT = "{site_root}"; var SEARCH_EMPTY = "{search_empty}";</script>
<script>var SEARCH_LOADING = "{search_loading}"; var SEARCH_ERROR = "{search_error}"; var SEARCH_RETRY = "{search_retry}";</script>
<script src="{site_root}search.js"></script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", default=str(DEFAULT_OUT),
        help="repository-local output; nonempty directories require an unchanged build manifest",
    )
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--base-url",
        default=BASE_URL,
        help="absolute deployed site URL; enables sitemap.xml and its robots.txt declaration",
    )
    args = parser.parse_args(argv)
    try:
        result = build(Path(args.out).expanduser(), quiet=args.quiet, base_url=args.base_url)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
