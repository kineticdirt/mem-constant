"""Infranet overlay seam.

Live I2P SAM client code lives in agent-dump (`projects/infranet/poc/overlay1`),
not in this standalone repo. This module is a stdlib seam: it probes
`127.0.0.1:7656` and otherwise uses an in-process mock broker for tests.
The live I2P client stays optional.
"""

from __future__ import annotations

import socket
from typing import Any, Optional


SAM_HOST = "127.0.0.1"
SAM_PORT = 7656


def probe_sam(host: str = SAM_HOST, port: int = SAM_PORT, timeout: float = 0.4) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


class MockSAMBroker:
    """In-process stand-in for overlay1 MockSAMBroker. No I2P daemon required."""

    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    def health(self) -> dict[str, Any]:
        return {"ok": True, "broker": "mock", "entries": len(self._store)}

    def put(self, key: str, value: Any) -> None:
        self._store[key] = value

    def get(self, key: str) -> Optional[Any]:
        return self._store.get(key)


class InfranetOverlayTransport:
    """Optional overlay transport. Does not import agent-dump overlay packages."""

    def __init__(self, broker: MockSAMBroker | None = None, allow_live_probe: bool = True) -> None:
        self._broker = broker or MockSAMBroker()
        self._allow_live_probe = allow_live_probe

    @property
    def name(self) -> str:
        return "infranet_overlay"

    def health(self) -> dict[str, Any]:
        live = probe_sam() if self._allow_live_probe else False
        mock = self._broker.health()
        return {
            "ok": True,
            "transport": self.name,
            "live_sam": live,
            "live_i2p_client": "optional",
            "mock": mock,
        }

    def put(self, key: str, value: Any) -> None:
        self._broker.put(key, value)

    def get(self, key: str) -> Optional[Any]:
        return self._broker.get(key)
