"""T4 — MemoryAdapter contract + stub registry + doctor adapter lines."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from mem_constant.adapters import (
    MemoryAdapter,
    StubAdapter,
    get_adapter,
    list_adapters,
    register,
)
from mem_constant.adapters.registry import clear_registry

_REPO = Path(__file__).resolve().parents[1]
_SRC = str(_REPO / "src")


def _env() -> dict[str, str]:
    e = os.environ.copy()
    e["PYTHONPATH"] = _SRC + os.pathsep + e.get("PYTHONPATH", "")
    return e


def test_stub_health_ok() -> None:
    stub = StubAdapter()
    h = stub.health()
    assert isinstance(h, dict)
    assert h.get("ok") is True
    assert isinstance(stub, MemoryAdapter)


def test_stub_put_get_roundtrip() -> None:
    stub = StubAdapter()
    assert stub.get("missing-key") is None
    stub.put("k1", {"hello": "world"})
    assert stub.get("k1") == {"hello": "world"}
    stub.put("k1", "overwrite")
    assert stub.get("k1") == "overwrite"


def test_registry_lists_stub() -> None:
    clear_registry(keep_stub=True)
    names = list_adapters()
    assert "stub" in names
    adapter = get_adapter("stub")
    assert adapter is not None
    assert adapter.name == "stub"
    h = adapter.health()
    assert isinstance(h, dict) and h.get("ok") is True


def test_register_custom_adapter() -> None:
    clear_registry(keep_stub=True)
    custom = StubAdapter(name="custom-test")
    key = register(custom)
    assert key == "custom-test"
    assert "custom-test" in list_adapters()
    assert get_adapter("custom-test") is custom


def test_doctor_lists_adapter_stub() -> None:
    out = subprocess.run(
        [sys.executable, "-m", "mem_constant.cli", "doctor", "--path", str(_REPO)],
        check=True,
        capture_output=True,
        text=True,
        env=_env(),
    )
    body = out.stdout + out.stderr
    assert "adapter.stub:" in body
    assert "registered" in body
    assert "health=ok" in body
