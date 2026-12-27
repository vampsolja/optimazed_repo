#!/usr/bin/env python3
"""Check that every canonical Markdown page has a Russian counterpart."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CYRILLIC = re.compile(r"[А-Яа-яЁё]")
ALLOW_CYRILLIC = {Path("docs/TRANSLATION.md")}


def russian_counterpart(path: Path) -> Path | None:
    """Return the expected Russian path for a canonical Markdown path."""
    parts = path.parts
    if path.name == "README.en.md":
        return None
    if path.name.endswith(".ru.md"):
        return None
    if parts[:2] == ("docs", "superpowers"):
        # Internal superpowers artifacts: not translated.
        return None
    if len(parts) == 1 and path.suffix == ".md":
        return Path(f"{path.stem}.ru.md")
    if parts[0] == "docs" and parts[:2] != ("docs", "ru"):
        return Path("docs", "ru", *parts[1:])
    if parts[0] == "examples" and parts[:2] != ("examples", "ru"):
        return Path("examples", "ru", *parts[1:])
    if parts[0] == ".opencode":
        return Path("docs", "ru", "opencode", *parts[1:])
    if parts[0] == ".github":
        return Path("docs", "ru", "github", *parts[1:])
    return None


def english_counterpart(path: Path) -> Path | None:
    """Return the canonical English path for a Russian Markdown path."""
    parts = path.parts
    if path.name == "README.ru.md":
        return Path("README.md")
    if len(parts) == 1 and path.name.endswith(".ru.md"):
        return Path(path.name[:-6] + ".md")
    if parts[:3] == ("docs", "ru", "opencode") and parts[3:4] in (("skills",), ("agents",)):
        return Path(".opencode", *parts[3:])
    if parts[:3] == ("docs", "ru", "superpowers"):
        # Internal superpowers artifacts: not translated.
        return None
    if parts[:3] == ("docs", "ru", "github"):
        return Path(".github", *parts[3:])
    if parts[:2] == ("docs", "ru"):
        return Path("docs", *parts[2:])
    if parts[:2] == ("examples", "ru"):
        return Path("examples", *parts[2:])
    return None


def canonical_files() -> list[Path]:
    output = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "*.md"],
        cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout
    paths = [Path(name) for name in output.split("\0") if name]
    return [
        path
        for path in paths
        if (ROOT / path).is_file() and russian_counterpart(path) is not None and path != Path("README.en.md")
    ]


def check() -> list[str]:
    errors: list[str] = []
    for path in canonical_files():
        counterpart = russian_counterpart(path)
        assert counterpart is not None
        if not (ROOT / counterpart).is_file():
            errors.append(f"missing Russian counterpart: {counterpart} (for {path})")
            continue
        if path not in ALLOW_CYRILLIC:
            text = (ROOT / path).read_text(encoding="utf-8")
            for number, line in enumerate(text.splitlines(), start=1):
                if CYRILLIC.search(line):
                    errors.append(f"untranslated Cyrillic: {path}:{number}")
                    break
    return errors


def main() -> int:
    errors = check()
    if errors:
        for error in errors:
            print(f"error: {error}")
        return 1
    print(f"Translation check passed ({len(canonical_files())} canonical pages).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
