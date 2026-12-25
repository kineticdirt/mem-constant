"""Budgeted inject pack assembly."""

from __future__ import annotations

import json
from pathlib import Path

from mem_constant.inject import assemble_inject


def test_inject_includes_standing_goals_and_respects_budget(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MEMCONST_SPINE_URL", "http://127.0.0.1:1")
    (tmp_path / "mem-constant.yaml").write_text("version: 1\ncarryover:\n  max_chars: 8000\n", encoding="utf-8")
    goals = tmp_path / ".mem-constant"
    goals.mkdir()
    (goals / "standing-goals.md").write_text("# Standing goals\n\nKeep the map intact.\n", encoding="utf-8")
    (goals / "last-session.md").write_text("morning digest note\n", encoding="utf-8")
    (goals / "action-graph.json").write_text(
        json.dumps([{"class": "method", "label": "test-design-refine-test"}]),
        encoding="utf-8",
    )
    text = assemble_inject(tmp_path, budget=400)
    assert "standing-goals" in text
    assert "Keep the map intact." in text
    assert "action-graph" in text
    assert "last-session" in text
    assert len(text) <= 400


def test_inject_small_budget_truncates(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MEMCONST_SPINE_URL", "http://127.0.0.1:1")
    (tmp_path / "mem-constant.yaml").write_text("version: 1\n", encoding="utf-8")
    goals = tmp_path / ".mem-constant"
    goals.mkdir()
    (goals / "standing-goals.md").write_text("goal " * 200, encoding="utf-8")
    text = assemble_inject(tmp_path, budget=80)
    assert len(text) <= 80
