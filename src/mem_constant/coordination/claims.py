"""claim/v1 overlap and TTL rules."""

from __future__ import annotations

import fnmatch
import time
from typing import Any


DEFAULT_TTL_SEC = 3600


def normalize_claim(raw: dict[str, Any], now: float | None = None) -> dict[str, Any]:
    now = time.time() if now is None else now
    claim_id = str(raw.get("id") or "").strip()
    holder = str(raw.get("holder") or "").strip()
    scope = str(raw.get("scope") or "").strip()
    if not claim_id or not holder or not scope:
        raise ValueError("claim requires id, holder, and scope")
    ttl = int(raw.get("ttl_sec") or DEFAULT_TTL_SEC)
    created = float(raw.get("created_at") or now)
    expires = float(raw.get("expires_at") or (created + ttl))
    return {
        "schema": "claim/v1",
        "id": claim_id,
        "holder": holder,
        "scope": scope,
        "ttl_sec": ttl,
        "created_at": created,
        "expires_at": expires,
        "status": str(raw.get("status") or "CLAIMED"),
    }


def claim_expired(claim: dict[str, Any], now: float | None = None) -> bool:
    now = time.time() if now is None else now
    return float(claim.get("expires_at") or 0) <= now


def _scope_overlap(a: str, b: str) -> bool:
    if a == b:
        return True
    if fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a):
        return True
    a_pref = a.rstrip("*").rstrip("/")
    b_pref = b.rstrip("*").rstrip("/")
    if a_pref and b_pref and (a_pref.startswith(b_pref) or b_pref.startswith(a_pref)):
        return True
    return False


def claims_overlap(left: dict[str, Any], right: dict[str, Any], now: float | None = None) -> bool:
    if claim_expired(left, now) or claim_expired(right, now):
        return False
    if str(left.get("id")) == str(right.get("id")):
        return False
    return _scope_overlap(str(left.get("scope") or ""), str(right.get("scope") or ""))
