#!/usr/bin/env python3
"""Create Russian Markdown copies and rewrite their repository links."""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
FENCE = re.compile(r"^\s*(```|~~~)")


def ru_path(path: Path) -> Path | None:
    parts = path.parts
    if path.name == "README.en.md":
        return None
    if len(parts) == 1 and path.suffix == ".md":
        return Path(f"{path.stem}.ru.md")
    if parts[0] == "docs":
        return Path("docs", "ru", *parts[1:])
    if parts[0] == "examples":
        return Path("examples", "ru", *parts[1:])
    if parts[0] == ".opencode":
        return Path("docs", "ru", "opencode", *parts[1:])
    if parts[0] == ".github":
        return Path("docs", "ru", "github", *parts[1:])
    return None


def rewrite_target(target: str, src: Path, dst: Path) -> str:
    if not target or target.startswith(("#", "mailto:")) or "://" in target:
        return target
    clean, _, anchor = target.partition("#")
    if not clean:
        return target
    decoded = unquote(clean)
    if decoded.startswith("/"):
        return target
    original = Path(os.path.normpath((src.parent / decoded).as_posix()))
    mapped_md = ru_path(original) if original.suffix == ".md" else None
    if mapped_md is not None:
        new = os.path.relpath(ROOT / mapped_md, ROOT / dst.parent)
        return new.replace(os.sep, "/") + (f"#{anchor}" if anchor else "")
    # Non-Markdown assets stay canonical; point to the English copy explicitly.
    if original.exists():
        new = os.path.relpath(ROOT / original, ROOT / dst.parent)
        return new.replace(os.sep, "/") + (f"#{anchor}" if anchor else "")
    return target


def main() -> int:
    files = [
        Path(line)
        for line in os.popen("git ls-files '*.md'").read().splitlines()
        if line
    ]
    copied = 0
    for src in files:
        dst = ru_path(src)
        if dst is None:
            continue
        dest = dst
        dest.parent.mkdir(parents=True, exist_ok=True)
        text = (ROOT / src).read_text(encoding="utf-8")
        lines: list[str] = []
        fence: str | None = None
        for line in text.splitlines(keepends=True):
            stripped = line.strip()
            if fence is None and FENCE.match(line):
                fence = stripped[:3]
                lines.append(line)
                continue
            if fence is not None:
                if stripped.startswith(fence):
                    fence = None
                lines.append(line)
                continue
            lines.append(
                LINK.sub(
                    lambda m, source=src, target=dest: m.group(1)
                    + rewrite_target(m.group(2), source, target)
                    + m.group(3),
                    line,
                )
            )
        (ROOT / dest).write_text("".join(lines), encoding="utf-8")
        copied += 1
    print(f"copied {copied} Markdown files to Russian paths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
