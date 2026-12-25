"""HTTP transport to the potato spine over Tailscale or loopback."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Optional
from urllib.parse import quote


def spine_url() -> str:
    return os.environ.get("MEMCONST_SPINE_URL", "http://potato:8772").rstrip("/")


def auth_token() -> str:
    env = os.environ.get("MEMCONST_AUTH_TOKEN", "").strip()
    if env:
        return env
    path = os.path.expanduser("~/.config/memconst/auth.token")
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


class TailnetHTTPTransport:
    """GET/PUT JSON against the hub. Token comes from env or the mode-600 token file."""

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self._base = (base_url or spine_url()).rstrip("/")
        self._token = token if token is not None else auth_token()

    @property
    def name(self) -> str:
        return "tailnet_http"

    def health(self) -> dict[str, Any]:
        try:
            payload = self._request("GET", "/health", auth=False)
        except Exception as exc:
            return {"ok": False, "transport": self.name, "error": str(exc)}
        ok = bool(payload.get("ok")) if isinstance(payload, dict) else False
        return {"ok": ok, "transport": self.name, "url": self._base}

    def put(self, key: str, value: Any) -> None:
        self._request("PUT", "/memories/" + quote(key, safe=""), body={"value": value})

    def request(self, method: str, path: str, body: dict[str, Any] | None = None, auth: bool = True) -> Any:
        return self._request(method, path, body=body, auth=auth)

    def get(self, key: str) -> Optional[Any]:
        try:
            payload = self._request("GET", "/memories/" + quote(key, safe=""))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise
        if isinstance(payload, dict) and "value" in payload:
            return payload.get("value")
        return payload

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        auth: bool = True,
    ) -> Any:
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if auth:
            if not self._token:
                raise RuntimeError("MEMCONST_AUTH_TOKEN is not set")
            headers["Authorization"] = "Bearer " + self._token
        req = urllib.request.Request(self._base + path, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8")
        if not raw:
            return {}
        return json.loads(raw)
