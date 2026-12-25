"""Transport protocol, spool replay, tailnet client, overlay mock."""

from __future__ import annotations

from pathlib import Path

from mem_constant.transports.infranet_overlay import InfranetOverlayTransport, MockSAMBroker
from mem_constant.transports.local_spool import LocalSpoolTransport
from mem_constant.transports.protocol import Transport
from mem_constant.transports.tailnet_http import TailnetHTTPTransport


def test_local_spool_roundtrip_and_revision(tmp_path: Path) -> None:
    spool = LocalSpoolTransport(tmp_path / "spool.sqlite3")
    assert isinstance(spool, Transport)
    spool.put("note", {"revision": 1, "text": "one"})
    spool.put("note", {"revision": 2, "text": "two"})
    got = spool.get("note")
    assert got["text"] == "two"
    pending = spool.pending()
    assert ("note", 1, {"revision": 1, "text": "one"}) in pending
    assert ("note", 2, {"revision": 2, "text": "two"}) in pending
    assert spool.health()["ok"] is True
    spool.close()


def test_overlay_mock_broker_without_live_i2p() -> None:
    broker = MockSAMBroker()
    overlay = InfranetOverlayTransport(broker=broker, allow_live_probe=False)
    assert isinstance(overlay, Transport)
    overlay.put("k", {"v": 1})
    assert overlay.get("k") == {"v": 1}
    health = overlay.health()
    assert health["ok"] is True
    assert health["live_i2p_client"] == "optional"
    assert health["live_sam"] is False


def test_tailnet_health_without_server() -> None:
    hub = TailnetHTTPTransport(base_url="http://127.0.0.1:1", token="unused")
    health = hub.health()
    assert health["ok"] is False
    assert health["transport"] == "tailnet_http"
