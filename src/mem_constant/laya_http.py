"""Stdlib Laya HTTP client. Does not load a local snapshot."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


DEFAULT_LAYA_URL = "http://127.0.0.1:8810/v1/systemone"


def laya_server_url() -> str:
    return os.environ.get("LAYA_SERVER_URL", DEFAULT_LAYA_URL).rstrip("/")


class LayaHTTPClient:
    """POST typed-decision requests to LAYA_SERVER_URL or :8810."""

    def __init__(self, base_url: str | None = None, timeout: float = 2.0) -> None:
        self.base_url = (base_url or laya_server_url()).rstrip("/")
        self.timeout = timeout

    def reachable(self) -> bool:
        req = urllib.request.Request(self.base_url, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return 200 <= int(resp.status) < 500
        except urllib.error.HTTPError as exc:
            return 400 <= int(exc.code) < 500
        except Exception:
            return False

    def decide(self, note: str, questions: dict[str, Any] | None = None) -> dict[str, Any]:
        """Call the Laya HTTP endpoint. Skip cleanly when unreachable."""
        if not self.reachable():
            return {"ok": False, "skipped": True, "reason": "laya unreachable", "url": self.base_url}
        payload = {"note": note, "questions": questions or {}}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.base_url,
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except Exception as exc:
            return {"ok": False, "skipped": True, "reason": str(exc), "url": self.base_url}
        if not raw:
            return {"ok": True, "skipped": False, "answers": {}}
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"ok": False, "skipped": True, "reason": "invalid json", "url": self.base_url}
        if isinstance(parsed, dict):
            parsed.setdefault("ok", True)
            parsed.setdefault("skipped", False)
            return parsed
        return {"ok": True, "skipped": False, "answers": parsed}
