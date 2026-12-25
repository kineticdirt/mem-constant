"""Claim overlap/TTL, handoff/v1 rules, bounded ledger render."""

from __future__ import annotations

import pytest

from mem_constant.coordination.claims import claim_expired, claims_overlap, normalize_claim
from mem_constant.coordination.handoff import validate_handoff
from mem_constant.coordination.ledger import render_ledger


def test_claim_overlap_and_ttl() -> None:
    now = 1_000_000.0
    a = normalize_claim({"id": "a", "holder": "mini", "scope": "src/mem_constant/*", "ttl_sec": 10}, now=now)
    b = normalize_claim({"id": "b", "holder": "pc", "scope": "src/mem_constant/cli.py", "ttl_sec": 10}, now=now)
    assert claims_overlap(a, b, now=now) is True
    assert claim_expired(a, now=now + 11) is True
    assert claims_overlap(a, b, now=now + 11) is False


def test_handoff_revision_and_size() -> None:
    first = validate_handoff({"id": "h1", "kind": "handoff", "body": "ok"})
    assert first["revision"] == 1
    second = validate_handoff({"id": "h1", "kind": "result", "revision": 2, "body": "done"}, previous=first)
    assert second["revision"] == 2
    with pytest.raises(ValueError):
        validate_handoff({"id": "h1", "revision": 4, "body": "skip"}, previous=first)
    huge = {"id": "h2", "body": "x" * 3000}
    with pytest.raises(ValueError):
        validate_handoff(huge)


def test_ledger_render_is_bounded() -> None:
    claims = [{"id": "c1", "holder": "mini", "scope": "repo", "status": "CLAIMED", "expires_at": 1}]
    handoffs = [{"id": "h1", "revision": 1, "kind": "handoff", "status": "published"}]
    text = render_ledger(claims, handoffs, max_chars=80)
    assert len(text) <= 80
    assert "truncated" in text or "c1" in text
