"""Hub HTTP routes, bearer token, claims, and handoffs on loopback."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from mem_constant.hub.schema import wal_keeper
from mem_constant.hub.server import HubState, _make_server


TOKEN = "test-token-not-a-secret"


def _start(tmp_path: Path):
    state = HubState(tmp_path / "hub.sqlite3", TOKEN)
    httpd = _make_server("127.0.0.1", 0, state)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    return httpd, f"http://{host}:{port}", state


def _call(url: str, method: str = "GET", body: dict | None = None, token: str | None = TOKEN):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        payload = json.loads(exc.read().decode("utf-8"))
        return exc.code, payload


def test_health_open_and_auth_required(tmp_path: Path) -> None:
    httpd, base, state = _start(tmp_path)
    try:
        status, payload = _call(base + "/health", token=None)
        assert status == 200
        assert payload["ok"] is True
        status, payload = _call(base + "/claims", token=None)
        assert status == 401
        keeper = wal_keeper(tmp_path / "hub.sqlite3")
        keeper.execute("SELECT 1")
        keeper.close()
    finally:
        httpd.shutdown()
        state.conn.close()
        state.keeper.close()


def test_memories_carryover_claims_handoffs(tmp_path: Path) -> None:
    httpd, base, state = _start(tmp_path)
    try:
        status, _ = _call(base + "/memories/alpha", method="PUT", body={"value": {"n": 1}})
        assert status == 200
        status, payload = _call(base + "/memories/alpha")
        assert payload["value"] == {"n": 1}
        status, _ = _call(base + "/carryover", method="PUT", body={"body": "session note"})
        assert status == 200
        status, payload = _call(base + "/carryover")
        assert payload["body"] == "session note"
        status, payload = _call(
            base + "/claims",
            method="POST",
            body={"id": "c1", "holder": "mini", "scope": "src/*", "ttl_sec": 60},
        )
        assert status == 200
        status, payload = _call(
            base + "/claims",
            method="POST",
            body={"id": "c2", "holder": "pc", "scope": "src/cli.py", "ttl_sec": 60},
        )
        assert status == 409
        status, payload = _call(
            base + "/handoffs",
            method="POST",
            body={"id": "h1", "kind": "handoff", "body": "wave2"},
        )
        assert status == 200
        assert payload["handoff"]["revision"] == 1
        status, payload = _call(
            base + "/handoffs",
            method="POST",
            body={"id": "h1", "kind": "result", "revision": 2, "body": "done"},
        )
        assert status == 200
        time.sleep(0.05)
    finally:
        httpd.shutdown()
        state.conn.close()
        state.keeper.close()


def test_refuses_bind_all() -> None:
    try:
        _make_server("0.0.0.0", 0, HubState(Path("/tmp/unused-memconst-hub.sqlite3"), TOKEN))
    except ValueError as exc:
        assert "0.0.0.0" in str(exc)
        return
    raise AssertionError("expected bind refusal")
