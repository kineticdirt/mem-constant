"""handoff/v1 size and revision rules."""

from __future__ import annotations

import json
from typing import Any

HANDOFF_MAX_BYTES = 2048
ALLOWED_KINDS = ("handoff", "decision", "result")
ALLOWED_STATUS = ("published", "withdrawn")


def validate_handoff(raw: dict[str, Any], previous: dict[str, Any] | None = None) -> dict[str, Any]:
    rec = dict(raw)
    rec["schema"] = "handoff/v1"
    hid = str(rec.get("id") or "").strip()
    if not hid:
        raise ValueError("handoff requires id")
    kind = str(rec.get("kind") or "handoff")
    if kind not in ALLOWED_KINDS:
        raise ValueError("handoff kind must be handoff, decision, or result")
    status = str(rec.get("status") or "published")
    if status not in ALLOWED_STATUS:
        raise ValueError("handoff status must be published or withdrawn")
    revision = int(rec.get("revision") or 0)
    if previous is None:
        if revision not in (0, 1):
            raise ValueError("first handoff revision must be 1")
        revision = 1
    else:
        prev_rev = int(previous.get("revision") or 0)
        if revision != prev_rev + 1:
            raise ValueError("handoff revision must increase by 1")
    rec["id"] = hid
    rec["kind"] = kind
    rec["status"] = status
    rec["revision"] = revision
    body = json.dumps(rec, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(body) > HANDOFF_MAX_BYTES:
        raise ValueError("handoff/v1 body exceeds 2048 bytes")
    rec["_bytes"] = len(body)
    return rec
