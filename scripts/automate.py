#!/usr/bin/env python3
"""Run deterministic project checks and produce a human-review report."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORT = ROOT / "reports" / "status.md"
CHECK_ENV_KEYS = (
    "PATH",
    "HOME",
    "USERPROFILE",
    "TMPDIR",
    "TMP",
    "TEMP",
    "SYSTEMROOT",
    "WINDIR",
    "PATHEXT",
    "LANG",
    "LC_ALL",
    "PYTHONPATH",
)


def portable(text: str | bytes) -> str:
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="replace")
    return text.replace(str(ROOT), ".").replace(sys.executable, "python")


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def check_environment() -> dict[str, str]:
    """Pass only process/runtime essentials, never ambient provider credentials."""
    env = {key: os.environ[key] for key in CHECK_ENV_KEYS if key in os.environ}
    env.update({"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    return env


def run_check(name: str, args: list[str], timeout: int) -> dict:
    command = [sys.executable, *args]
    display_command = "python " + " ".join(args)
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=check_environment(),
            check=False,
            text=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return {
            "name": name,
            "command": display_command,
            "returncode": completed.returncode,
            "duration_seconds": round(time.monotonic() - started, 2),
            "stdout": portable(completed.stdout[-8000:]),
            "stderr": portable(completed.stderr[-8000:]),
        }
    except subprocess.TimeoutExpired as error:
        return {
            "name": name,
            "command": display_command,
            "returncode": -1,
            "duration_seconds": round(time.monotonic() - started, 2),
            "stdout": portable((error.stdout or "")[-8000:]),
            "stderr": f"timeout after {timeout}s",
        }
    except OSError as error:
        return {
            "name": name,
            "command": display_command,
            "returncode": -1,
            "duration_seconds": round(time.monotonic() - started, 2),
            "stdout": "",
            "stderr": f"could not start check: {error}",
        }


def parse_json(result: dict) -> object | None:
    try:
        return json.loads(result["stdout"])
    except (json.JSONDecodeError, TypeError):
        return None


def collect_roadmap_items(path: Path) -> list[str]:
    if not path.is_file() or path.is_symlink():
        return []
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- [ ] "):
            items.append(stripped[6:].strip())
    return items


def collect_human_items(checks: list[dict]) -> list[str]:
    items: list[str] = []
    for check in checks:
        if check["name"] == "sdlc":
            data = parse_json(check)
            if isinstance(data, list):
                for task in data:
                    if not isinstance(task, dict):
                        continue
                    for gate in task.get("open_gates", []):
                        items.append(f"SDLC {task.get('path', '?')}: закрыть gate `{gate}`")
                    for error in task.get("errors", []):
                        items.append(f"SDLC {task.get('path', '?')}: {error}")
        if check["name"] == "technology-research":
            data = parse_json(check)
            if not isinstance(data, dict) or not isinstance(data.get("records"), list):
                items.append("Technology research: scan incomplete; inspect the command output.")
                continue
            for record in data["records"]:
                if not isinstance(record, dict):
                    continue
                path = record.get("path", "?")
                issues = record.get("issues", [])
                if isinstance(issues, list) and issues:
                    items.append(f"Technology research {path}: {', '.join(map(str, issues))}")
                else:
                    items.append(f"Technology research {path}: review the submitted evidence and decision.")
            if data.get("errors"):
                items.append("Technology research: some records could not be scanned; inspect the command output.")
        if check["name"] == "technology-sources":
            data = parse_json(check)
            if not isinstance(data, dict) or not isinstance(data.get("sources"), list):
                items.append("Technology sources: watch incomplete; inspect the command output.")
                continue
            for source in data["sources"]:
                if not isinstance(source, dict):
                    continue
                label = source.get("id", "?")
                status = source.get("status")
                if status != "ok":
                    items.append(f"Technology source {label}: probe status {status}; investigate.")
                elif source.get("changed") is True:
                    items.append(f"Technology source {label}: content changed; research and review it.")
                elif source.get("changed") is None:
                    items.append(f"Technology source {label}: no baseline; review and establish one.")
    items.extend(
        [
            "Проверить findings security/privacy review и принять остаточный риск.",
            "Проверить legal/compliance вопросы с профильным специалистом.",
            "Утвердить release/rollout для high-risk изменений.",
        ]
    )
    return items


def summarize_repo_map(result: dict) -> dict:
    data = parse_json(result)
    if not isinstance(data, dict):
        return {}
    return {
        "files": data.get("files"),
        "truncated": data.get("truncated"),
        "languages": data.get("languages", {}),
        "tests": data.get("tests"),
        "docs": data.get("docs"),
        "entry_points": data.get("entry_points", [])[:20],
    }


def build_report(checks: list[dict], human_items: list[str], repo_summary: dict) -> dict:
    failed = [check["name"] for check in checks if check["returncode"] != 0]
    return {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "automated_checks": "fail" if failed else "pass",
        "failed_checks": failed,
        "checks": checks,
        "human_review": human_items,
        "repo_map": repo_summary,
    }


def safe_inline(value: object) -> str:
    text = " ".join(str(value).split())
    return html.escape(text, quote=False).replace("|", "&#124;").replace("`", "&#96;")


def render_markdown(report: dict) -> str:
    lines = [
        "# Project status",
        "",
        f"Generated: {report['generated_at']}",
        f"Automated checks: **{report['automated_checks'].upper()}**",
        "Human review is tracked separately below; this status is not a release approval.",
        "",
        "## Automated checks",
        "",
        "| Check | Result | Seconds |",
        "|---|---|---|",
    ]
    for check in report["checks"]:
        status = "PASS" if check["returncode"] == 0 else f"FAIL ({check['returncode']})"
        lines.append(f"| {check['name']} | {status} | {check['duration_seconds']} |")

    if report.get("repo_map"):
        repo = report["repo_map"]
        lines.extend(
            [
                "",
                "## Repository map",
                "",
                f"- Files: {repo.get('files')}",
                f"- Truncated: {repo.get('truncated')}",
                f"- Tests: {repo.get('tests')}",
                f"- Docs: {repo.get('docs')}",
                f"- Languages: {', '.join(f'{safe_inline(key)} ({value})' for key, value in repo.get('languages', {}).items())}",
            ]
        )

    lines.extend(["", "## Human review queue", ""])
    if report["human_review"]:
        lines.extend(f"- [ ] {safe_inline(item)}" for item in report["human_review"])
    else:
        lines.append("- [ ] Нет обязательных ручных пунктов.")

    lines.extend(["", "## Command output", ""])
    for check in report["checks"]:
        output = "\n".join(
            [
                f"$ {check['command']}",
                f"exit={check['returncode']}",
                check["stdout"].strip() or "(no stdout)",
                check["stderr"].strip() or "(no stderr)",
            ]
        )
        longest_backticks = max(
            (len(match.group(0)) for match in re.finditer(r"`+", output)),
            default=0,
        )
        fence = "`" * max(3, longest_backticks + 1)
        lines.extend(
            [
                f"### {check['name']}",
                "",
                f"{fence}text",
                output,
                fence,
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def write_report(path: Path, text: str) -> None:
    if path.is_symlink():
        raise ValueError("report path must not be a symlink")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".status-",
            suffix=".tmp",
            delete=False,
        ) as handle:
            handle.write(text)
            temp_path = Path(handle.name)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", nargs="?", const=str(DEFAULT_REPORT), help="write Markdown report")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--timeout", type=positive_int, default=120, help="per-check timeout in seconds")
    parser.add_argument("--technology-watch", help="opt in to a network source-watch configuration")
    parser.add_argument("--technology-root", default="work", help="task root for the optional source watch")
    args = parser.parse_args(argv)
    if (ROOT / "src" / "sdlc").is_dir():
        existing = os.environ.get("PYTHONPATH", "")
        os.environ["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + existing if existing else "")

    checks = [
        run_check("documentation", ["scripts/check_docs.py"], args.timeout),
        run_check("translations", ["scripts/check_translations.py"], args.timeout),
        run_check("sdlc", ["-m", "sdlc", "check", "--all", "--json"], args.timeout),
        run_check("technology-research", ["-m", "sdlc", "technology", "scan"], args.timeout),
        run_check("secrets", ["scripts/secret_scan.py", "--json"], args.timeout),
        run_check("tests", ["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"], args.timeout),
        run_check("repo-map", ["scripts/repo_map.py", "--root", ".", "--json"], args.timeout),
        run_check("inventory", ["scripts/prompt_inventory.py"], args.timeout),
    ]
    if args.technology_watch:
        checks.append(run_check("technology-sources", ["-m", "sdlc", "technology", "watch",
                                 args.technology_watch, "--root", args.technology_root], args.timeout))
    human_items = collect_human_items(checks)
    human_items.extend(
        f"ROADMAP: {item}" for item in collect_roadmap_items(ROOT / "docs" / "ROADMAP.md")
    )
    repo_summary = summarize_repo_map(next(check for check in checks if check["name"] == "repo-map"))
    report = build_report(checks, human_items, repo_summary)

    if args.write:
        path = Path(args.write).expanduser()
        if not path.is_absolute():
            path = ROOT / path
        try:
            write_report(path, render_markdown(report))
        except (OSError, ValueError) as error:
            print(f"Cannot write report: {error}", file=sys.stderr)
            return 1
        message = f"Wrote {path}"
        print(message, file=sys.stderr if args.json else sys.stdout)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif not args.write:
        print(render_markdown(report))
    return 0 if report["automated_checks"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
