"""Path checks shared by local integration surfaces."""

from pathlib import Path


def scoped_path(value: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("path must be a non-empty string")
    root = Path.cwd().resolve()
    try:
        path = Path(value).expanduser()
    except RuntimeError as error:
        raise ValueError("home directory cannot be resolved") from error
    path = path if path.is_absolute() else root / path
    if path.is_symlink():
        raise ValueError("path must not be a symlink")
    try:
        path = path.resolve()
    except RuntimeError as error:
        raise ValueError("path cannot be resolved") from error
    if not path.is_relative_to(root):
        raise PermissionError("path is outside the working directory")
    return path
