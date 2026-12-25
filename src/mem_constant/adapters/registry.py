"""Adapter registry: register / get / list; auto-registers the stub."""

from __future__ import annotations

from typing import TYPE_CHECKING

from mem_constant.adapters.stub import StubAdapter

if TYPE_CHECKING:
    from mem_constant.adapters.base import MemoryAdapter

_REGISTRY: dict[str, "MemoryAdapter"] = {}
_BOOTSTRAPPED = False


def _ensure_defaults() -> None:
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED:
        return
    _BOOTSTRAPPED = True
    if "stub" not in _REGISTRY:
        _REGISTRY["stub"] = StubAdapter()


def register(adapter: "MemoryAdapter", *, name: str | None = None, overwrite: bool = False) -> str:
    """Register an adapter. Returns the registry key used.

    Raises ``ValueError`` if the key exists and ``overwrite`` is false.
    """
    _ensure_defaults()
    key = (name or adapter.name).strip()
    if not key:
        raise ValueError("adapter name must be non-empty")
    if key in _REGISTRY and not overwrite:
        raise ValueError(f"adapter already registered: {key}")
    _REGISTRY[key] = adapter
    return key


def get_adapter(name: str) -> "MemoryAdapter | None":
    """Return a registered adapter by name, or ``None``."""
    _ensure_defaults()
    return _REGISTRY.get(name)


def list_adapters() -> list[str]:
    """Return sorted registered adapter names."""
    _ensure_defaults()
    return sorted(_REGISTRY.keys())


def clear_registry(*, keep_stub: bool = True) -> None:
    """Test helper: clear registry; optionally re-seed stub."""
    global _BOOTSTRAPPED
    _REGISTRY.clear()
    _BOOTSTRAPPED = False
    if keep_stub:
        _ensure_defaults()
