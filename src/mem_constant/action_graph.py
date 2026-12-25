"""Project typed decision answers into a small action/name/method graph.

The classifier is expected to emit labels, not prose. This module does not
load a model. Callers pass answers from Laya (or a fixture) and get nodes
plus a short inject string.
"""

from __future__ import annotations

import json
from pathlib import Path

MIN_CONFIDENCE = 0.55

_LABEL_QUESTION = {
    "action": "action_kind",
    "method": "method_kind",
    "name": "canonical_name",
    "fact": "canonical_name",
}


def bank_path() -> Path:
    return Path(__file__).with_name("action_question_bank.json")


def load_bank(path: Path | None = None) -> dict:
    src = path or bank_path()
    return json.loads(src.read_text(encoding="utf-8"))


def estimate_tokens(text: str) -> int:
    """Rough budget counter: 4 characters per token. Empty text is 0."""
    stripped = text.strip()
    if not stripped:
        return 0
    return max(1, len(stripped) // 4)


def questions_from_bank(bank: dict) -> dict:
    return {
        "record_class": _choice(
            "What kind of durable record is this note, if any?",
            {
                "action": "something that was done",
                "method": "a way of working or a named procedure",
                "name": "a proper name of a tool, person, project, or model",
                "fact": "a stable descriptive fact",
                "noise": "filler, repetition, or nothing worth keeping",
            },
        ),
        "canonical_name": _choice("Which known name is this note about?", bank["names"]),
        "action_kind": _choice("Which known action does this note record?", bank["actions"]),
        "method_kind": _choice("Which known method does this note describe?", bank["methods"]),
        "worth_keeping": {
            "type": "noul",
            "instructions": "Should a later session keep a short record of this note?",
        },
    }


def project_note(answers: dict, min_confidence: float = MIN_CONFIDENCE) -> dict | None:
    record = answers.get("record_class") or {}
    record_class = _accepted_choice(record, min_confidence)
    if record_class is None or record_class == "noise":
        return None
    question_id = _LABEL_QUESTION.get(record_class)
    if question_id is None:
        return None
    label_answer = answers.get(question_id) or {}
    label = _accepted_choice(label_answer, min_confidence)
    if label is None:
        return None
    confidence = min(float(record["confidence"]), float(label_answer["confidence"]))
    return {
        "node_id": f"{record_class}:{label}",
        "class": record_class,
        "label": label,
        "confidence": round(confidence, 4),
    }


def merge_nodes(existing: list[dict], incoming: list[dict]) -> list[dict]:
    by_id = {node["node_id"]: dict(node) for node in existing}
    for node in incoming:
        prev = by_id.get(node["node_id"])
        if prev is None:
            row = dict(node)
            row["seen"] = 1
            by_id[node["node_id"]] = row
            continue
        prev["seen"] = int(prev.get("seen") or 1) + 1
        if node["confidence"] > prev["confidence"]:
            prev["confidence"] = node["confidence"]
    return list(by_id.values())


def render_inject(nodes: list[dict], max_chars: int = 800) -> str:
    lines: list[str] = []
    used = 0
    for node in nodes:
        line = f"- {node['class']} {node['label']}"
        extra = len(line) + (1 if lines else 0)
        if used + extra > max_chars:
            break
        lines.append(line)
        used += extra
    return "\n".join(lines)


def _choice(instructions: str, criteria: dict) -> dict:
    return {"type": "choice", "instructions": instructions, "criteria": dict(criteria)}


def _accepted_choice(answer: dict, min_confidence: float) -> str | None:
    if answer.get("type") != "choice":
        return None
    choice = answer.get("choice")
    if not isinstance(choice, str) or choice == "other":
        return None
    if float(answer.get("confidence") or 0) < min_confidence:
        return None
    return choice
