"""Shared adapter registry; managed adapters register themselves here."""

from types import ModuleType

from sdlc.adapters import deepseek, opencode

MANAGED_ADAPTERS: dict[str, ModuleType] = {
    "deepseek": deepseek,
    "opencode": opencode,
}


def resolve(name: str) -> ModuleType:
    try:
        return MANAGED_ADAPTERS[name]
    except (KeyError, TypeError):
        # Unhashable names (a malformed route value) are unknown too.
        raise KeyError(name) from None
