"""Wave 3 local tests: concurrent claims, spool flush, overlay mock parity."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

from mem_constant.transports.infranet_overlay import InfranetOverlayTransport, MockSAMBroker
from mem_constant.transports.local_spool import LocalSpoolTransport
from mem_constant.transports.tailnet_http import TailnetHTTPTransport
from mem_constant.hub.server import HubState, _make_server


TOKEN = "wave3-test-token"


def _start(tmp_path: Path):
    state = HubState(tmp_path / "hub.sqlite3", TOKEN)
    httpd = _make_server("127.0.0.1", 0, state)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    return httpd, "http://{0}:{1}".format(host, port), state


def _post(url: str, body: dict) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + TOKEN,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_concurrent_claim_overlap(tmp_path: Path) -> None:
    httpd, base, state = _start(tmp_path)
    results: list[int] = []

    def worker(claim_id: str) -> None:
        status, _payload = _post(
            base + "/claims",
            {"id": claim_id, "holder": claim_id, "scope": "src/mem_constant/*", "ttl_sec": 60},
        )
        results.append(status)

    try:
        t1 = threading.Thread(target=worker, args=("c-a",))
        t2 = threading.Thread(target=worker, args=("c-b",))
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        assert 200 in results
        assert 409 in results
        assert results.count(200) == 1
    finally:
        httpd.shutdown()
        state.conn.close()
        state.keeper.close()


def test_offline_spool_then_flush(tmp_path: Path) -> None:
    spool = LocalSpoolTransport(tmp_path / "spool.sqlite3")
    spool.put("note", {"revision": 1, "text": "offline"})
    httpd, base, state = _start(tmp_path)
    try:
        hub = TailnetHTTPTransport(base_url=base, token=TOKEN)
        assert hub.health()["ok"] is True
        for key, revision, payload in spool.pending():
            hub.put(key, {"revision": revision, "payload": payload})
        got = hub.get("note")
        assert got["payload"]["text"] == "offline"
    finally:
        spool.close()
        httpd.shutdown()
        state.conn.close()
        state.keeper.close()


def test_overlay_mock_parity() -> None:
    left = InfranetOverlayTransport(broker=MockSAMBroker(), allow_live_probe=False)
    right = InfranetOverlayTransport(broker=MockSAMBroker(), allow_live_probe=False)
    left.put("k", {"v": 7})
    right.put("k", {"v": 7})
    assert left.get("k") == right.get("k") == {"v": 7}
    assert left.health()["mock"]["ok"] is True
    assert right.health()["live_i2p_client"] == "optional"
    assert left.get("missing") is None
