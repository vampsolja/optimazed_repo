"""Shared adapter registry; managed adapters register themselves here."""

from types import ModuleType

MANAGED_ADAPTERS: dict[str, ModuleType] = {}
