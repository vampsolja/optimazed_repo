"""Shared adapter registry; managed adapters register themselves here."""

from types import ModuleType

from sdlc.adapters import command, deepseek, opencode

MANAGED_ADAPTERS: dict[str, ModuleType] = {
    "command": command,
    "deepseek": deepseek,
    "opencode": opencode,
}


def require_strings(route: dict, keys) -> None:
    if any(not isinstance(route[key], str) or not route[key].strip() for key in keys):
        raise ValueError("route fields must be non-empty strings")


def require_string_list(route: dict, key: str) -> None:
    if not isinstance(route.get(key, []), list) or any(
        not isinstance(item, str) for item in route.get(key, [])
    ):
        raise ValueError(f"{key} must be an array of literal strings")


def resolve(name: str) -> ModuleType:
    try:
        return MANAGED_ADAPTERS[name]
    except (KeyError, TypeError):
        # Unhashable names (a malformed route value) are unknown too.
        raise KeyError(name) from None
