"""In-memory no-op reference adapter (potato-safe stub)."""

from __future__ import annotations

from typing import Any, Optional


class StubAdapter:
    """Reference ``MemoryAdapter``: health ok, get miss by default, put→dict.

    No vector DB, no network, no MemPalace dependency — safe for potato dogfood.
    """

    def __init__(self, name: str = "stub") -> None:
        self._name = name
        self._store: dict[str, Any] = {}

    @property
    def name(self) -> str:
        return self._name

    def health(self) -> dict[str, Any]:
        return {"ok": True, "adapter": self._name, "entries": len(self._store)}

    def get(self, key: str) -> Optional[Any]:
        return self._store.get(key)

    def put(self, key: str, value: Any) -> None:
        self._store[key] = value
