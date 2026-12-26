"""Copy shared agent instructions into a project."""

from pathlib import Path


def scaffold(target: Path, force: bool = False) -> list[Path]:
    from sdlc import cli

    source = cli.TEMPLATE_DIR
    names = ("AGENTS.md", "skills/gate-checking/SKILL.md", "skills/evidence-recording/SKILL.md")
    target = target.expanduser().absolute()
    if target.is_symlink() or not target.is_dir():
        raise ValueError("target must be an existing directory without a symlink")
    entries = []
    for name in names:
        output = target / name
        for parent in (output, *output.parents):
            if parent == target:
                break
            if parent.is_symlink():
                raise ValueError(f"refusing to overwrite symlink: {output}")
        content = (source / name).read_bytes()
        if output.is_file() and output.stat().st_nlink != 1:
            raise ValueError(f"refusing to overwrite hard link: {output}")
        if output.exists() and (not output.is_file() or (output.read_bytes() != content and not force)):
            raise ValueError(f"refusing to overwrite existing file: {output}")
        entries.append((output, content))
    for output, content in entries:
        output.parent.mkdir(parents=True, exist_ok=True)
        if not output.exists() or output.read_bytes() != content:
            output.write_bytes(content)
    return [output for output, _ in entries]
