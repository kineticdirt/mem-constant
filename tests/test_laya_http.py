"""Stdlib Laya HTTP client skips when the server is unreachable."""

from __future__ import annotations

from mem_constant.laya_http import LayaHTTPClient, laya_server_url


def test_default_laya_url(monkeypatch) -> None:
    monkeypatch.delenv("LAYA_SERVER_URL", raising=False)
    assert laya_server_url() == "http://127.0.0.1:8810/v1/systemone"


def test_laya_env_override(monkeypatch) -> None:
    monkeypatch.setenv("LAYA_SERVER_URL", "http://127.0.0.1:9/v1/systemone")
    assert laya_server_url() == "http://127.0.0.1:9/v1/systemone"


def test_laya_skips_when_unreachable() -> None:
    client = LayaHTTPClient(base_url="http://127.0.0.1:1/v1/systemone", timeout=0.2)
    result = client.decide("Continue memconstant testing.")
    assert result["skipped"] is True
    assert result["ok"] is False
