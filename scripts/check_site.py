#!/usr/bin/env python3
"""Check rendered local links, assets, anchors, unique IDs, and sitemap structure."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


class PageLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.names: set[str] = set()
        self.duplicates: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        identifier = attributes.get("id")
        if identifier is not None:
            if identifier in self.ids:
                self.duplicates.append(identifier)
            self.ids.add(identifier)
        name = attributes.get("name")
        if tag == "a" and name:
            if name in self.names:
                self.duplicates.append(name)
            self.names.add(name)
            self.ids.add(name)
        key = {"a": "href", "link": "href", "script": "src", "img": "src"}.get(tag)
        if key is not None and attributes.get(key) is not None:
            self.links.append(attributes[key] or "")


@dataclass
class SiteAudit:
    pages: int
    references: int
    anchors: int
    errors: list[str]


def _sitemap_location(root: Path) -> tuple[str, str, str] | None:
    robots = root / "robots.txt"
    if not robots.exists():
        return None
    declarations = []
    for line in robots.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition(":")
        if separator and key.strip().lower() == "sitemap":
            declarations.append(value.strip())
    if not declarations:
        return None
    url = urlsplit(declarations[0])
    prefix, _, filename = url.path.rpartition("/")
    if (
        len(declarations) != 1
        or url.scheme not in {"http", "https"}
        or not url.hostname
        or url.username is not None
        or url.query
        or url.fragment
        or filename != "sitemap.xml"
    ):
        raise ValueError("expected one absolute URL ending in /sitemap.xml")
    return url.scheme, url.netloc.lower(), unquote(prefix) + "/"


def _audit_sitemap(root: Path, pages: set[str], errors: list[str]) -> None:
    path = root / "sitemap.xml"
    if path.is_symlink():
        errors.append("sitemap.xml: symlink is not allowed")
        return
    try:
        location = _sitemap_location(root)
    except (OSError, ValueError) as error:
        errors.append(f"robots.txt: invalid Sitemap declaration ({error})")
        return
    if not path.exists():
        if location is not None:
            errors.append("robots.txt: declares sitemap.xml, but the file is missing")
        return
    try:
        tree = ElementTree.fromstring(path.read_text(encoding="utf-8"))
    except (ElementTree.ParseError, UnicodeDecodeError, OSError) as error:
        errors.append(f"sitemap.xml: cannot read or parse XML ({error})")
        return
    if tree.tag != f"{{{SITEMAP_NS}}}urlset":
        errors.append(f"sitemap.xml: unexpected root element {tree.tag!r}")
        return
    seen: set[str] = set()
    listed: set[str] = set()
    entries = tree.findall(f"{{{SITEMAP_NS}}}url")
    if not entries:
        errors.append("sitemap.xml: no URL entries")
    for number, entry in enumerate(entries, 1):
        loc = entry.findtext(f"{{{SITEMAP_NS}}}loc")
        label = f"sitemap.xml entry {number}"
        if not loc:
            errors.append(f"{label}: missing loc")
            continue
        try:
            url = urlsplit(loc)
            absolute = url.scheme in {"http", "https"} and bool(url.hostname)
        except ValueError:
            absolute = False
        if not absolute:
            errors.append(f"{label}: loc is not an absolute http(s) URL")
        duplicate = loc in seen
        if duplicate:
            errors.append(f"{label}: duplicate loc {loc!r}")
        seen.add(loc)
        if absolute:
            origin = (url.scheme, url.netloc.lower())
            if location is None:
                # Standalone root-hosted sitemaps may omit robots.txt.
                location = (*origin, "/")
            scheme, host, prefix = location
            decoded = unquote(url.path)
            page = decoded.removeprefix(prefix)
            if (
                origin != (scheme, host)
                or not decoded.startswith(prefix)
                or url.username is not None
                or url.query
                or url.fragment
                or page not in pages
            ):
                errors.append(f"{label}: unexpected loc {loc!r}; does not map to published HTML")
            elif page in listed and not duplicate:
                errors.append(f"{label}: duplicate published page {page!r}")
            else:
                listed.add(page)
        lastmod = entry.findtext(f"{{{SITEMAP_NS}}}lastmod")
        if lastmod is not None:
            try:
                if date.fromisoformat(lastmod).isoformat() != lastmod:
                    raise ValueError
            except ValueError:
                errors.append(f"{label}: lastmod is not YYYY-MM-DD")
    for page in sorted(pages - listed):
        errors.append(f"sitemap.xml: missing published page {page!r}")


def audit_site(directory: Path) -> SiteAudit:
    root = directory.resolve()
    pages: dict[Path, PageLinks] = {}
    errors: list[str] = []
    for path in sorted(root.rglob("*.html")):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            errors.append(f"{path.relative_to(root)}: symlinked HTML is not allowed")
            continue
        page = PageLinks()
        page.feed(path.read_text(encoding="utf-8"))
        page.close()
        pages[path] = page
        for duplicate in sorted(set(page.duplicates)):
            errors.append(f"{path.relative_to(root)}: duplicate id {duplicate!r}")
    if not pages:
        errors.append("no HTML pages found")
    references = 0
    anchors = 0
    for path, page in pages.items():
        for href in page.links:
            label = f"{path.relative_to(root)}: {href!r}"
            try:
                url = urlsplit(href)
            except ValueError:
                errors.append(f"{label}: malformed URL")
                continue
            if url.scheme or url.netloc:
                continue
            references += 1
            decoded = unquote(url.path)
            if decoded.startswith("/"):
                target = root / decoded.lstrip("/")
            else:
                target = path.parent / decoded if decoded else path
            target = target.resolve()
            if not target.is_relative_to(root):
                errors.append(f"{label}: target escapes site root")
                continue
            if target.is_dir():
                target = (target / "index.html").resolve()
            if not target.is_relative_to(root):
                errors.append(f"{label}: target escapes site root")
            elif not target.is_file():
                errors.append(f"{label}: missing target")
            elif url.fragment and target in pages:
                anchors += 1
                if unquote(url.fragment) not in pages[target].ids:
                    errors.append(f"{label}: missing anchor")
    _audit_sitemap(root, {path.relative_to(root).as_posix() for path in pages}, errors)
    return SiteAudit(len(pages), references, anchors, errors)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path("site"), help="built site directory")
    args = parser.parse_args(argv)
    audit = audit_site(args.site)
    for error in audit.errors:
        print(f"error: {error}")
    print(
        f"Site check: {audit.pages} pages, {audit.references} local references, "
        f"{audit.anchors} anchors, {len(audit.errors)} errors."
    )
    return 1 if audit.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
