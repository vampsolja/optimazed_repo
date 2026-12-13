#!/usr/bin/env python3
"""Create missing Russian Markdown drafts without overwriting translations."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

from check_translations import russian_counterpart as ru_path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
FENCE = re.compile(r"^\s*(```|~~~)")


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
    if (ROOT / original).exists():
        new = os.path.relpath(ROOT / original, ROOT / dst.parent)
        return new.replace(os.sep, "/") + (f"#{anchor}" if anchor else "")
    return target


def main() -> int:
    output = subprocess.run(
        ["git", "ls-files", "*.md"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout
    files = [
        Path(line)
        for line in output.splitlines()
        if line
    ]
    copied = 0
    skipped = 0
    for src in files:
        dst = ru_path(src)
        if dst is None:
            continue
        dest = dst
        destination = ROOT / dest
        if destination.exists() or destination.is_symlink():
            skipped += 1
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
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
        # Exclusive creation also protects files created after the existence check.
        try:
            with destination.open("x", encoding="utf-8") as handle:
                handle.write("".join(lines))
        except FileExistsError:
            skipped += 1
            continue
        copied += 1
    print(f"created {copied} Russian drafts; preserved {skipped} existing paths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
