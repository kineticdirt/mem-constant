"""Transport protocol for spine sync."""

from __future__ import annotations

from typing import Any, Optional, Protocol, runtime_checkable


@runtime_checkable
class Transport(Protocol):
    """Minimal put/get/health seam used by CLI sync."""

    @property
    def name(self) -> str:
        ...

    def health(self) -> dict[str, Any]:
        ...

    def put(self, key: str, value: Any) -> None:
        ...

    def get(self, key: str) -> Optional[Any]:
        ...
