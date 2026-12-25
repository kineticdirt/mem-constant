"""Cycle 1 measurement against the cached Laya typed-decisions checkpoint.

Laya-MLX is the Apple Silicon build of this same contract. This Windows PC
has the PyTorch checkpoint on disk and no mlx package. The test records
labels; it does not treat a surprising label as a harness failure.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from mem_constant.action_graph import (
    estimate_tokens,
    load_bank,
    merge_nodes,
    project_note,
    questions_from_bank,
    render_inject,
)

_REPO = Path(__file__).resolve().parents[1]
_SNAPSHOT = Path(
    os.environ.get(
        "LAYA_SNAPSHOT",
        r"D:/laya-pc/hf-cache/models--convaiinnovations--laya/snapshots/1c5edc17a7acd8701df6fc341c0d179f1c62c982",
    )
)
_REPORT = _REPO / "reports" / "mem-constant" / "mlx-cycle-1-results.json"

# Expected labels are hypotheses written before the run. Measured values land
# in the report. A mismatch is data for the next cycle, not a red test.
_FIXTURES = [
    {
        "id": "C1-01-noise",
        "note": "ok ok ok let me think um basically yeah so uh we should maybe look at stuff",
        "expect_class": "noise",
        "expect_node": False,
    },
    {
        "id": "C1-02-name",
        "note": "Continue memconstant testing with the Laya model on this desktop.",
        "expect_class": "name",
        "expect_label": "mem-constant",
        "expect_node": True,
    },
    {
        "id": "C1-03-method",
        "note": (
            "Build the test cases and results first, then design, then refine "
            "the test cases, then run them."
        ),
        "expect_class": "method",
        "expect_label": "test-design-refine-test",
        "expect_node": True,
    },
    {
        "id": "C1-04-action",
        "note": "Append a ledger line, then run the mem-constant tests and save the results.",
        "expect_class": "action",
        "expect_label": "test_run",
        "expect_node": True,
    },
]


_CHECKPOINTS = (
    ("typed-decisions", "typed-decisions"),
    ("english", None),
)


def test_laya_cycle1_contract_and_report() -> None:
    typed_weights = _SNAPSHOT / "typed-decisions" / "model.safetensors"
    english_weights = _SNAPSHOT / "model.safetensors"
    if not typed_weights.is_file() or not english_weights.is_file():
        pytest.skip(f"Laya snapshots missing under {_SNAPSHOT}")
    import laya

    bank = load_bank()
    questions = questions_from_bank(bank)
    runs = []
    for name, subfolder in _CHECKPOINTS:
        agent = laya.load(str(_SNAPSHOT), subfolder=subfolder)
        runs.append(_run_checkpoint(name, agent, questions, bank))
        del agent

    carryover = _REPO / ".mem-constant" / "last-session.md"
    carryover_text = carryover.read_text(encoding="utf-8") if carryover.is_file() else ""
    report = {
        "cycle": 1,
        "mlx_runtime": False,
        "runtime_note": (
            "Windows PC has no mlx package. Both runs use cached PyTorch "
            "checkpoints of the Laya contract (typed-decisions, then english)."
        ),
        "carryover_chars": len(carryover_text),
        "carryover_tokens_est": estimate_tokens(carryover_text),
        "runs": runs,
    }
    _REPORT.parent.mkdir(parents=True, exist_ok=True)
    _REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for run in runs:
        assert run["output_tokens_total"] == 0
        for row in run["cases"]:
            assert row["inject_tokens_est"] <= max(8, row["source_tokens_est"] // 4)
            assert row["output_tokens"] == 0
    english = next(run for run in runs if run["checkpoint"] == "english")
    by_id = {row["id"]: row for row in english["cases"]}
    assert by_id["C1-03-method"]["measured_node"] is True
    assert by_id["C1-03-method"]["measured_label"] == "test-design-refine-test"
    assert by_id["C1-01-noise"]["measured_node"] is False
    assert by_id["C1-02-name"]["measured_node"] is False
    assert by_id["C1-04-action"]["measured_node"] is False


def _run_checkpoint(name: str, agent, questions: dict, bank: dict) -> dict:
    allowed = _allowed(questions, bank)
    rows = []
    graph: list[dict] = []
    for fixture in _FIXTURES:
        result = agent.predict(fixture["note"], questions)
        row, graph = _score_fixture(fixture, result, allowed, graph)
        rows.append(row)
    repeat = agent.predict(_FIXTURES[1]["note"], questions)
    repeat_node = project_note(repeat["answers"])
    size_before_repeat = len(graph)
    graph = merge_nodes(graph, [repeat_node] if repeat_node else [])
    assert len(graph) == size_before_repeat
    class_only = agent.predict(
        _FIXTURES[0]["note"],
        {"record_class": questions["record_class"]},
    )
    return {
        "checkpoint": name,
        "output_tokens_total": sum(row["output_tokens"] for row in rows),
        "class_only_input_tokens": class_only["usage"]["input_tokens"],
        "five_question_input_tokens": rows[0]["input_tokens"],
        "final_inject": render_inject(graph),
        "graph": graph,
        "cases": rows,
    }


def _score_fixture(fixture: dict, result: dict, allowed: dict, graph: list[dict]) -> tuple[dict, list[dict]]:
    usage = result["usage"]
    answers = result["answers"]
    for qid, options in allowed.items():
        assert answers[qid]["choice"] in options
    assert usage["output_tokens"] == 0
    node = project_note(answers)
    if node is not None:
        assert node["label"] in allowed[_label_key(node["class"])]
    before = len(graph)
    graph = merge_nodes(graph, [node] if node else [])
    label_key = _label_key(answers["record_class"]["choice"])
    label_answer = answers.get(label_key) or {}
    note_inject = render_inject([node] if node else [])
    row = {
        "id": fixture["id"],
        "expect_class": fixture["expect_class"],
        "expect_label": fixture.get("expect_label"),
        "expect_node": fixture["expect_node"],
        "measured_class": answers["record_class"]["choice"],
        "measured_class_confidence": answers["record_class"]["confidence"],
        "raw_label": label_answer.get("choice"),
        "raw_label_confidence": label_answer.get("confidence"),
        "worth_keeping_noul": answers["worth_keeping"]["noul"],
        "measured_label": None if node is None else node["label"],
        "measured_node": node is not None,
        "hypothesis_class_hit": answers["record_class"]["choice"] == fixture["expect_class"],
        "output_tokens": usage["output_tokens"],
        "input_tokens": usage["input_tokens"],
        "source_tokens_est": estimate_tokens(fixture["note"]),
        "inject_tokens_est": estimate_tokens(note_inject),
        "graph_size": len(graph),
        "graph_grew": len(graph) > before,
    }
    return row, graph


def _allowed(questions: dict, bank: dict) -> dict:
    return {
        "record_class": set(questions["record_class"]["criteria"]),
        "canonical_name": set(bank["names"]),
        "action_kind": set(bank["actions"]),
        "method_kind": set(bank["methods"]),
    }


def _label_key(record_class: str) -> str:
    if record_class == "action":
        return "action_kind"
    if record_class == "method":
        return "method_kind"
    return "canonical_name"
