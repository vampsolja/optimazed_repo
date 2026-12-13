"""Ownership checks and file-scoped publication for generated site output."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

MANIFEST = ".site-build.json"
FORMAT = "ai-sdlc-site-v1"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_output_path(out: Path, root: Path, protected: tuple[str, ...]) -> Path:
    candidate = out.expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    for path in (candidate, *candidate.parents):
        if path in (root.absolute(), root.resolve()):
            break
        if path.is_symlink():
            raise ValueError("output path must not contain symlinks")
    target = candidate.resolve()
    repository = root.resolve()
    if target == repository or not target.is_relative_to(repository):
        raise ValueError("output must be inside the repository, not its root or an ancestor")
    relative = target.relative_to(repository)
    if relative.parts[0] in protected or any(part.startswith(".") for part in relative.parts):
        raise ValueError("output must not be a source, workspace, or hidden directory")
    return target


def inspect_output(out: Path) -> dict[str, str] | None:
    """Return a verified snapshot; refuse unknown, edited, or symlinked contents."""
    if out.is_symlink():
        raise ValueError("output must be a real directory")
    if not out.exists():
        return None
    if not out.is_dir():
        raise ValueError("output must be a real directory")
    entries = list(out.rglob("*"))
    if not entries:
        return {}
    if any(path.is_symlink() or not (path.is_file() or path.is_dir()) for path in entries):
        raise ValueError("output contains symlinks or unsupported entries")
    marker = out / MANIFEST
    if not marker.is_file():
        raise ValueError("nonempty output has no build manifest; choose a fresh or empty directory")
    try:
        metadata = json.loads(marker.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError) as error:
        raise ValueError("invalid output build manifest") from error
    if not isinstance(metadata, dict) or metadata.get("format") != FORMAT:
        raise ValueError("invalid output build manifest")
    owned = metadata.get("files")
    if not isinstance(owned, dict) or not all(
        isinstance(name, str) and isinstance(value, str) for name, value in owned.items()
    ):
        raise ValueError("invalid output build manifest")
    files = {path.relative_to(out).as_posix(): path for path in entries if path.is_file()}
    if set(files) != set(owned) | {MANIFEST} or MANIFEST in owned:
        raise ValueError("output contains unowned or missing files")
    directories = {
        parent.as_posix()
        for name in owned
        for parent in Path(name).parents
        if parent != Path(".")
    }
    actual_directories = {
        path.relative_to(out).as_posix() for path in entries if path.is_dir()
    }
    if actual_directories != directories:
        raise ValueError("output contains unowned or missing directories")
    snapshot = {name: digest(path) for name, path in files.items()}
    if any(snapshot[name] != expected for name, expected in owned.items()):
        raise ValueError("generated output was modified; refusing to overwrite it")
    return snapshot


def write_manifest(out: Path) -> None:
    files = {
        path.relative_to(out).as_posix(): digest(path)
        for path in sorted(out.rglob("*"))
        if path.is_file()
    }
    (out / MANIFEST).write_text(
        json.dumps({"format": FORMAT, "files": files}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def publish_output(stage: Path, out: Path, previous: dict[str, str] | None) -> None:
    if inspect_output(out) != previous:
        raise ValueError("output changed during the build; nothing was published")
    staged = {path.relative_to(stage).as_posix(): path for path in stage.rglob("*") if path.is_file()}
    owned = previous or {}
    # Only stale files explicitly verified in the ownership snapshot may be removed.
    for name in sorted(set(owned) - set(staged)):
        target = out / name
        if target.is_symlink() or digest(target) != owned[name]:
            raise ValueError("output changed during publication")
        target.unlink()
    old_dirs = {parent for name in owned for parent in Path(name).parents if parent != Path(".")}
    new_dirs = {parent for name in staged for parent in Path(name).parents if parent != Path(".")}
    for directory in sorted(old_dirs - new_dirs, key=lambda path: len(path.parts), reverse=True):
        (out / directory).rmdir()
    out.mkdir(parents=True, exist_ok=previous is not None)
    # Publish the manifest last. Interrupted publication is refused on the next run.
    for name in sorted(staged, key=lambda name: (name == MANIFEST, name)):
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if (target.exists() or target.is_symlink()) and (
            name not in owned or target.is_symlink() or digest(target) != owned[name]
        ):
            raise ValueError("output changed during publication")
        staged[name].replace(target)
