"""Memory backend adapter contract (ASSUMED method names).

Option B core: MemPalace / Claude-Mem / vector / graph backends plug in via
``MemoryAdapter`` without vendor lock-in. Method names ``health`` / ``get`` /
``put`` are ASSUMED for T4 contract tests; real backends may wrap richer APIs.
"""

from __future__ import annotations

from typing import Any, Optional, Protocol, runtime_checkable


@runtime_checkable
class MemoryAdapter(Protocol):
    """Minimal host-neutral memory backend interface.

    ASSUMED contract (T4):
    - ``name``: stable registry key (e.g. ``\"stub\"``, ``\"mempalace\"``)
    - ``health()``: readiness probe → ``dict`` (preferred) or ``bool``
    - ``get(key)``: fetch by key → value or ``None`` on miss
    - ``put(key, value)``: store value (no return)

    BOUNDARY: no ponytail CC/deslop logic here — adapters are memory I/O only.
    """

    @property
    def name(self) -> str:
        """Stable adapter id used by the registry and doctor output."""
        ...

    def health(self) -> dict[str, Any] | bool:
        """Return ok status. Prefer ``{\"ok\": True, ...}``; ``bool`` also accepted."""
        ...

    def get(self, key: str) -> Optional[Any]:
        """Return stored value for ``key``, or ``None`` if missing."""
        ...

    def put(self, key: str, value: Any) -> None:
        """Store ``value`` under ``key``."""
        ...
