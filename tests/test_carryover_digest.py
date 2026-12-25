"""Unit tests for carryover digest ≤ max_chars (ov-memc-01 T2)."""

from __future__ import annotations

from pathlib import Path

from mem_constant.carryover import (
    DEFAULT_MAX_CHARS,
    digest_text,
    load_max_chars,
)


def test_digest_undersize_unchanged() -> None:
    text = "short handoff\n\nnext steps: ship T3\n"
    assert digest_text(text, 8000) == text
    assert len(digest_text(text, 8000)) <= 8000


def test_digest_oversize_truncated_to_max() -> None:
    max_chars = 8000
    # Fixture session longer than max_chars (paragraphs + lines)
    paragraphs = []
    for i in range(200):
        paragraphs.append(
            f"## Turn {i}\n\n"
            f"User asked about item {i}. Assistant replied with detail " * 3
            + "end.\n"
        )
    fixture = "\n\n".join(paragraphs)
    assert len(fixture) > max_chars

    out = digest_text(fixture, max_chars)
    assert len(out) <= max_chars
    assert "…[truncated]" in out
    # Should prefer a clean boundary (not mid-word hard cut only)
    assert out.endswith("\n") or out.endswith("…[truncated]") or "…[truncated]" in out[-40:]


def test_digest_respects_custom_max() -> None:
    text = "alpha\n\nbeta\n\ngamma\n\n" + ("x" * 500)
    out = digest_text(text, 80)
    assert len(out) <= 80
    assert len(out) < len(text)


def test_digest_utf8_safe() -> None:
    # Multi-byte chars must not break length policy (str code points)
    text = "café 日本語 " * 2000
    assert len(text) > 100
    out = digest_text(text, 100)
    assert len(out) <= 100
    # Round-trip encode
    out.encode("utf-8")


def test_load_max_chars_from_yaml(tmp_path: Path) -> None:
    (tmp_path / "mem-constant.yaml").write_text(
        "version: 1\ncarryover:\n  max_chars: 1234\n  max_messages: 24\n",
        encoding="utf-8",
    )
    assert load_max_chars(tmp_path) == 1234


def test_load_max_chars_default_when_missing(tmp_path: Path) -> None:
    # No yaml file
    assert load_max_chars(tmp_path) == DEFAULT_MAX_CHARS
    # Yaml without carryover.max_chars
    (tmp_path / "mem-constant.yaml").write_text("version: 1\n", encoding="utf-8")
    assert load_max_chars(tmp_path) == DEFAULT_MAX_CHARS


def test_dogfood_yaml_max_chars() -> None:
    """If running from agent-dump dogfood tree, policy should be 8000."""
    repo = Path(__file__).resolve().parents[1]
    yaml_path = repo / "mem-constant.yaml"
    if not yaml_path.is_file():
        return
    assert load_max_chars(repo) == 8000
