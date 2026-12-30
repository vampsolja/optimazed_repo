"""Copy or check shared agent instructions in a project."""

from pathlib import Path


def _entries(target: Path) -> tuple[Path, list[tuple[Path, bytes]]]:
    from sdlc import cli

    source = cli.TEMPLATE_DIR
    names = ("AGENTS.md", "skills/gate-checking/SKILL.md", "skills/evidence-recording/SKILL.md")
    target = target.expanduser().absolute()
    if target.is_symlink() or not target.is_dir():
        raise ValueError("target must be an existing directory without a symlink")
    entries = []
    for name in names:
        output = target / name
        for relative in reversed(Path(name).parents):
            if relative == Path("."):
                continue
            parent = target / relative
            if parent.is_symlink():
                raise ValueError(f"refusing symlink: {parent}")
            if parent.exists() and not parent.is_dir():
                raise ValueError(f"parent is not a directory: {parent}")
        if output.is_symlink():
            raise ValueError(f"refusing symlink: {output}")
        content = (source / name).read_bytes()
        if output.is_file() and output.stat().st_nlink != 1:
            raise ValueError(f"refusing to overwrite hard link: {output}")
        if output.exists() and not output.is_file():
            raise ValueError(f"refusing non-file path: {output}")
        entries.append((output, content))
    return target, entries


def check_scaffold(target: Path) -> list[str]:
    target, entries = _entries(target)
    issues = []
    for output, content in entries:
        name = output.relative_to(target).as_posix()
        if not output.exists():
            issues.append(f"missing: {name}")
        elif output.read_bytes() != content:
            issues.append(f"different: {name}")
    return issues


def scaffold(target: Path, force: bool = False) -> list[Path]:
    _, entries = _entries(target)
    for output, content in entries:
        if output.exists() and output.read_bytes() != content and not force:
            raise ValueError(f"refusing to overwrite existing file: {output}")
    for output, content in entries:
        output.parent.mkdir(parents=True, exist_ok=True)
        if not output.exists() or output.read_bytes() != content:
            output.write_bytes(content)
    return [output for output, _ in entries]
