"""mem-constant memory backend adapters (Option B core).

Exports the ASSUMED ``MemoryAdapter`` protocol, registry helpers, and the
potato-safe ``StubAdapter`` reference implementation.
"""

from mem_constant.adapters.base import MemoryAdapter
from mem_constant.adapters.registry import get_adapter, list_adapters, register
from mem_constant.adapters.stub import StubAdapter

# Ensure stub is registered on package import (doctor + tests rely on this).
from mem_constant.adapters import registry as _registry

_registry._ensure_defaults()

__all__ = [
    "MemoryAdapter",
    "StubAdapter",
    "register",
    "get_adapter",
    "list_adapters",
]
