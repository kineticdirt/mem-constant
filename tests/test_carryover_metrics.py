"""Unit/integration: carryover metrics + repeat-skip (ov-memc-01 T7)."""

from __future__ import annotations

import json
from pathlib import Path

from mem_constant.carryover import (
    DEFAULT_MAX_CHARS,
    digest_state_file,
    digest_text,
    fingerprint_digest,
    last_session_file,
    metrics_file,
    write_carryover_digest,
    _ensure_gitignore_carryover_patterns,
)


def _init_yaml(tmp: Path, max_chars: int = 8000) -> None:
    (tmp / "mem-constant.yaml").write_text(
        f"version: 1\ncarryover:\n  max_chars: {max_chars}\n",
        encoding="utf-8",
    )


def _read_metrics(root: Path) -> list[dict]:
    path = metrics_file(root)
    assert path.is_file()
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [json.loads(ln) for ln in lines]


def test_write_emits_metrics_chars_le_max(tmp_path: Path) -> None:
    _init_yaml(tmp_path, max_chars=8000)
    body = "handoff\n\nnext: ship T7 metrics\n"
    result = write_carryover_digest(tmp_path, body)
    assert result["skipped"] is False
    assert result["event"] == "carryover_write"
    assert result["chars"] <= result["max_chars"]
    assert last_session_file(tmp_path).read_text(encoding="utf-8") == body

    rows = _read_metrics(tmp_path)
    assert len(rows) == 1
    row = rows[0]
    assert row["event"] == "carryover_write"
    assert row["skipped"] is False
    assert row["chars"] <= row["max_chars"]
    assert row["chars"] == result["chars"]
    assert "fingerprint" in row

    state = json.loads(digest_state_file(tmp_path).read_text(encoding="utf-8"))
    assert state["fingerprint"] == result["fingerprint"]


def test_repeat_identical_digest_skips(tmp_path: Path) -> None:
    _init_yaml(tmp_path, max_chars=500)
    body = "same digest twice\n"
    first = write_carryover_digest(tmp_path, body)
    assert first["skipped"] is False
    mtime1 = last_session_file(tmp_path).stat().st_mtime_ns

    second = write_carryover_digest(tmp_path, body)
    assert second["skipped"] is True
    assert second["event"] == "repeat_skip"
    assert second["fingerprint"] == first["fingerprint"]
    mtime2 = last_session_file(tmp_path).stat().st_mtime_ns
    assert mtime2 == mtime1  # no-op rewrite

    rows = _read_metrics(tmp_path)
    assert len(rows) == 2
    assert rows[0]["event"] == "carryover_write"
    assert rows[0]["skipped"] is False
    assert rows[1]["event"] == "repeat_skip"
    assert rows[1]["skipped"] is True
    assert rows[1]["chars"] <= rows[1]["max_chars"]


def test_oversize_input_metrics_chars_le_max(tmp_path: Path) -> None:
    max_chars = 200
    _init_yaml(tmp_path, max_chars=max_chars)
    huge = ("paragraph about work\n\n" * 80) + ("x" * 500)
    assert len(huge) > max_chars
    result = write_carryover_digest(tmp_path, huge)
    assert result["skipped"] is False
    assert result["chars"] <= max_chars
    assert len(last_session_file(tmp_path).read_text(encoding="utf-8")) <= max_chars

    rows = _read_metrics(tmp_path)
    assert len(rows) == 1
    assert rows[0]["chars"] <= rows[0]["max_chars"] == max_chars
    assert rows[0]["chars"] == result["chars"]


def test_fingerprint_stable_across_trailing_whitespace() -> None:
    a = "alpha\n\nbeta\n"
    b = "alpha  \n\nbeta\n\n"
    assert fingerprint_digest(a) == fingerprint_digest(b)
    assert fingerprint_digest(a) == fingerprint_digest(digest_text(a, DEFAULT_MAX_CHARS))


def test_gitignore_includes_metrics_and_state(tmp_path: Path) -> None:
    log: list[str] = []
    _ensure_gitignore_carryover_patterns(tmp_path, log)
    gi = (tmp_path / ".gitignore").read_text(encoding="utf-8")
    assert ".mem-constant/metrics.jsonl" in gi
    assert ".mem-constant/.digest-state.json" in gi
