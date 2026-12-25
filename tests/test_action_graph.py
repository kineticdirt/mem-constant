"""Cycle 1 projection gates. These do not load Laya."""

from __future__ import annotations

from mem_constant.action_graph import (
    estimate_tokens,
    load_bank,
    merge_nodes,
    project_note,
    questions_from_bank,
    render_inject,
)


def _choice(choice: str, confidence: float = 0.9) -> dict:
    return {"type": "choice", "choice": choice, "confidence": confidence}


def _keep(noul: float = 0.8, confidence: float = 0.9) -> dict:
    return {"type": "noul", "noul": noul, "confidence": confidence}


def _answers(record_class: str, label_id: str, label: str, keep: dict | None = None) -> dict:
    answers = {
        "record_class": _choice(record_class),
        "canonical_name": _choice("other", 0.4),
        "action_kind": _choice("other", 0.4),
        "method_kind": _choice("other", 0.4),
        "worth_keeping": keep or _keep(),
    }
    answers[label_id] = _choice(label)
    return answers


def test_bank_options_include_other() -> None:
    bank = load_bank()
    for key in ("names", "actions", "methods"):
        assert "other" in bank[key]


def test_questions_are_closed_sets() -> None:
    questions = questions_from_bank(load_bank())
    assert set(questions) == {
        "record_class",
        "canonical_name",
        "action_kind",
        "method_kind",
        "worth_keeping",
    }
    assert questions["worth_keeping"]["type"] == "noul"
    assert questions["record_class"]["type"] == "choice"


def test_name_projects_to_one_node() -> None:
    node = project_note(_answers("name", "canonical_name", "mem-constant"))
    assert node is not None
    assert node["node_id"] == "name:mem-constant"
    assert node["class"] == "name"


def test_noise_and_other_add_no_node() -> None:
    assert project_note(_answers("noise", "canonical_name", "mem-constant")) is None
    assert project_note(_answers("name", "canonical_name", "other", _keep())) is None


def test_low_confidence_is_dropped() -> None:
    answers = _answers("method", "method_kind", "why-then-prevention")
    answers["method_kind"] = _choice("why-then-prevention", 0.4)
    assert project_note(answers) is None


def test_keep_score_does_not_veto_a_confident_label() -> None:
    """Cycle 1 measurement: a low keep-noul erased the only correct hit."""
    answers = _answers("action", "action_kind", "test_run", _keep(0.2, 0.2))
    node = project_note(answers)
    assert node is not None
    assert node["label"] == "test_run"


def test_repeat_does_not_grow_the_graph() -> None:
    node = project_note(_answers("method", "method_kind", "test-design-refine-test"))
    assert node is not None
    once = merge_nodes([], [node])
    twice = merge_nodes(once, [node])
    assert len(twice) == 1
    assert twice[0]["seen"] == 2


def test_inject_is_shorter_than_the_note() -> None:
    note = (
        "Build the test cases and results first, then design, then refine "
        "the test cases, then run them. " * 8
    )
    node = project_note(_answers("method", "method_kind", "test-design-refine-test"))
    assert node is not None
    inject = render_inject([node])
    assert estimate_tokens(inject) <= max(8, estimate_tokens(note) // 4)
    assert "then design" not in inject
    assert inject == "- method test-design-refine-test"
