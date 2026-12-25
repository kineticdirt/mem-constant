"""Stdlib HTTP hub bound to loopback plus Tailscale IPv4 when available."""

from __future__ import annotations

import argparse
import hmac
import json
import os
import sqlite3
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from mem_constant.coordination.claims import claim_expired, claims_overlap, normalize_claim
from mem_constant.coordination.handoff import validate_handoff
from mem_constant.hub.gc import collect
from mem_constant.hub.schema import open_db, wal_keeper


def tailscale_ipv4() -> str | None:
    try:
        out = subprocess.run(
            ["tailscale", "ip", "-4"],
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    ip = (out.stdout or "").strip().splitlines()
    if not ip:
        return None
    candidate = ip[0].strip()
    if candidate.startswith("100."):
        return candidate
    return None


def load_token() -> str:
    env = os.environ.get("MEMCONST_AUTH_TOKEN", "").strip()
    if env:
        return env
    path = Path.home() / ".config" / "memconst" / "auth.token"
    if path.is_file():
        return path.read_text(encoding="utf-8").strip()
    return ""


class HubState:
    def __init__(self, db_path: Path, token: str) -> None:
        self.db_path = Path(db_path)
        self.token = token
        self.conn = open_db(self.db_path)
        self.keeper = wal_keeper(self.db_path)
        self.lock = threading.Lock()


def _json_bytes(payload: Any, status: int = 200) -> tuple[int, bytes]:
    return status, json.dumps(payload, ensure_ascii=False).encode("utf-8")


class HubHandler(BaseHTTPRequestHandler):
    state: HubState

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON object required")
        return data

    def _authorized(self) -> bool:
        expected = self.state.token
        if not expected:
            return False
        header = self.headers.get("Authorization") or ""
        prefix = "Bearer "
        if not header.startswith(prefix):
            return False
        got = header[len(prefix) :]
        return hmac.compare_digest(got, expected)

    def _send(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        if path == "/health":
            self._send(200, {"ok": True, "service": "mem-constant-hub"})
            return
        if not self._authorized():
            self._send(401, {"ok": False, "error": "unauthorized"})
            return
        with self.state.lock:
            collect(self.state.conn)
            if path == "/memories":
                rows = self.state.conn.execute("SELECT key, value FROM memories").fetchall()
                self._send(200, {"items": {r["key"]: json.loads(r["value"]) for r in rows}})
                return
            if path.startswith("/memories/"):
                key = unquote(path[len("/memories/") :])
                row = self.state.conn.execute(
                    "SELECT value FROM memories WHERE key = ?", (key,)
                ).fetchone()
                if row is None:
                    self._send(404, {"ok": False, "error": "missing"})
                    return
                self._send(200, {"key": key, "value": json.loads(row["value"])})
                return
            if path == "/carryover":
                row = self.state.conn.execute("SELECT body FROM carryover WHERE id = 1").fetchone()
                self._send(200, {"body": None if row is None else row["body"]})
                return
            if path == "/claims":
                rows = self.state.conn.execute("SELECT payload FROM claims").fetchall()
                items = [json.loads(r["payload"]) for r in rows]
                self._send(200, {"items": items})
                return
            if path == "/handoffs":
                rows = self.state.conn.execute("SELECT payload FROM handoffs").fetchall()
                items = [json.loads(r["payload"]) for r in rows]
                self._send(200, {"items": items})
                return
        self._send(404, {"ok": False, "error": "not found"})

    def do_PUT(self) -> None:  # noqa: N802
        self._write()

    def do_POST(self) -> None:  # noqa: N802
        self._write()

    def _write(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if not self._authorized():
            self._send(401, {"ok": False, "error": "unauthorized"})
            return
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send(400, {"ok": False, "error": str(exc)})
            return
        now = time.time()
        with self.state.lock:
            collect(self.state.conn)
            if path.startswith("/memories/"):
                key = unquote(path[len("/memories/") :])
                value = body.get("value")
                self.state.conn.execute(
                    "INSERT OR REPLACE INTO memories (key, value, updated_at) VALUES (?, ?, ?)",
                    (key, json.dumps(value, ensure_ascii=False), now),
                )
                self.state.conn.commit()
                self._send(200, {"ok": True, "key": key})
                return
            if path == "/carryover":
                text = str(body.get("body") or "")
                self.state.conn.execute(
                    "INSERT OR REPLACE INTO carryover (id, body, updated_at) VALUES (1, ?, ?)",
                    (text, now),
                )
                self.state.conn.commit()
                self._send(200, {"ok": True})
                return
            if path == "/claims":
                try:
                    claim = normalize_claim(body, now=now)
                except ValueError as exc:
                    self._send(400, {"ok": False, "error": str(exc)})
                    return
                existing = [
                    json.loads(r["payload"])
                    for r in self.state.conn.execute("SELECT payload FROM claims").fetchall()
                ]
                for other in existing:
                    if claims_overlap(claim, other, now=now):
                        self._send(409, {"ok": False, "error": "claim overlap", "other": other.get("id")})
                        return
                if claim_expired(claim, now=now):
                    self._send(400, {"ok": False, "error": "claim already expired"})
                    return
                self.state.conn.execute(
                    "INSERT OR REPLACE INTO claims (id, payload, expires_at) VALUES (?, ?, ?)",
                    (claim["id"], json.dumps(claim, ensure_ascii=False), claim["expires_at"]),
                )
                self.state.conn.commit()
                self._send(200, {"ok": True, "claim": claim})
                return
            if path == "/handoffs":
                hid = str(body.get("id") or "")
                prev_row = self.state.conn.execute(
                    "SELECT payload FROM handoffs WHERE id = ?", (hid,)
                ).fetchone()
                previous = json.loads(prev_row["payload"]) if prev_row else None
                try:
                    rec = validate_handoff(body, previous=previous)
                except ValueError as exc:
                    self._send(400, {"ok": False, "error": str(exc)})
                    return
                rec.pop("_bytes", None)
                self.state.conn.execute(
                    "INSERT OR REPLACE INTO handoffs (id, revision, payload, updated_at) VALUES (?, ?, ?, ?)",
                    (rec["id"], rec["revision"], json.dumps(rec, ensure_ascii=False), now),
                )
                self.state.conn.commit()
                self._send(200, {"ok": True, "handoff": rec})
                return
        self._send(404, {"ok": False, "error": "not found"})


def _make_server(host: str, port: int, state: HubState) -> ThreadingHTTPServer:
    if host in ("0.0.0.0", "::", ""):
        raise ValueError("refusing to bind 0.0.0.0")
    handler = type("BoundHubHandler", (HubHandler,), {"state": state})
    httpd = ThreadingHTTPServer((host, port), handler)
    return httpd


def serve(
    db_path: Path,
    port: int = 8771,
    bind_tailnet: bool = True,
    token: str | None = None,
) -> None:
    token = token if token is not None else load_token()
    if not token:
        raise SystemExit("MEMCONST_AUTH_TOKEN is required")
    state = HubState(db_path, token)
    servers = [_make_server("127.0.0.1", port, state)]
    bound = ["127.0.0.1:%s" % port]
    if bind_tailnet:
        ts_ip = tailscale_ipv4()
        if ts_ip:
            servers.append(_make_server(ts_ip, port, state))
            bound.append("%s:%s" % (ts_ip, port))
    threads = []
    for httpd in servers:
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        threads.append(t)
    print("mem-constant hub listening on " + ", ".join(bound))
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        for httpd in servers:
            httpd.shutdown()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mem-constant-hub")
    parser.add_argument("--db", default=str(Path.home() / ".local" / "share" / "memconst" / "hub.sqlite3"))
    parser.add_argument("--port", type=int, default=8771)
    parser.add_argument("--bind-tailnet", action="store_true", default=True)
    parser.add_argument("--no-bind-tailnet", action="store_false", dest="bind_tailnet")
    ns = parser.parse_args(argv)
    serve(Path(ns.db), port=ns.port, bind_tailnet=ns.bind_tailnet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
