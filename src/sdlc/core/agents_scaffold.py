"""Copy or check shared agent instructions in a project."""

import os
import stat
from pathlib import Path
from uuid import uuid4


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
        _publish_entry(output, content, force)
    return [output for output, _ in entries]


def _file_identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev, metadata.st_ino, metadata.st_mode, metadata.st_nlink,
        metadata.st_size, metadata.st_mtime_ns, metadata.st_ctime_ns,
    )


def _publish_entry(output: Path, content: bytes, force: bool) -> None:
    # Preflight protects existing files, but the target may change before a write.
    try:
        metadata = output.lstat()
    except FileNotFoundError:
        metadata = None
    if metadata is not None:
        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(f"refusing to overwrite symlink: {output}")
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError(f"refusing non-file path: {output}")
        if metadata.st_nlink != 1:
            raise ValueError(f"refusing to overwrite hard link: {output}")
        if output.read_bytes() == content:
            return
        if not force:
            raise ValueError(f"refusing to overwrite existing file: {output}")
        if not os.access(output, os.W_OK):
            raise PermissionError(f"existing file is not writable: {output}")

    temporary = output.with_name(f".{output.name}.{uuid4().hex}.tmp")
    created = False
    try:
        # Exclusive creation preserves normal file mode/umask and avoids a
        # partially written destination if publication fails.
        with temporary.open("xb") as stream:
            created = True
            if stream.write(content) != len(content):
                raise OSError(f"incomplete instruction file write: {output}")
        if metadata is None:
            # Atomic publication must not replace a file created by another process.
            os.link(temporary, output)
        else:
            os.chmod(temporary, stat.S_IMODE(metadata.st_mode))
            if _file_identity(output.lstat()) != _file_identity(metadata):
                raise ValueError(f"existing file changed during installation: {output}")
            # Replace the destination entry, rather than writing through a link.
            temporary.replace(output)
    finally:
        if created:
            temporary.unlink(missing_ok=True)
