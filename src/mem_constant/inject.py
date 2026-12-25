"""Assemble a budgeted inject pack from standing goals and hub state."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mem_constant.action_graph import render_inject
from mem_constant.carryover import digest_text, find_project_root, last_session_file, load_max_chars


DEFAULT_BUDGET = 4000


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8")


def _clip(text: str, remaining: int) -> str:
    if remaining <= 0:
        return ""
    if len(text) <= remaining:
        return text
    return digest_text(text, remaining)


def _load_action_nodes(root: Path) -> list[dict[str, Any]]:
    path = root / ".mem-constant" / "action-graph.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    if isinstance(data, dict) and isinstance(data.get("nodes"), list):
        return [row for row in data["nodes"] if isinstance(row, dict)]
    return []


def _hub_items(kind: str) -> Any:
    try:
        from mem_constant.transports.tailnet_http import TailnetHTTPTransport

        hub = TailnetHTTPTransport()
        if kind == "handoffs":
            payload = hub.request("GET", "/handoffs")
            return payload.get("items") or []
        if kind == "memories":
            payload = hub.request("GET", "/memories")
            return payload.get("items") or {}
        if kind == "carryover":
            payload = hub.request("GET", "/carryover")
            return payload.get("body") or ""
    except Exception:
        return [] if kind != "carryover" else ""
    return [] if kind != "carryover" else ""


def assemble_inject(root: Path, budget: int = DEFAULT_BUDGET) -> str:
    """Return standing goals, action graph, handoffs, memories, and last-session within budget."""
    if budget < 0:
        budget = 0
    root = Path(root)
    project = find_project_root(root) or root
    sections: list[tuple[str, str]] = []

    standing = _read_text(project / ".mem-constant" / "standing-goals.md")
    if standing:
        sections.append(("standing-goals", standing.strip()))

    nodes = _load_action_nodes(project)
    graph = render_inject(nodes) if nodes else ""
    if graph:
        sections.append(("action-graph", graph))

    handoffs = _hub_items("handoffs")
    if handoffs:
        lines = []
        for rec in handoffs:
            if not isinstance(rec, dict):
                continue
            lines.append(
                "- {id} rev={rev} {kind} {status}".format(
                    id=rec.get("id"),
                    rev=rec.get("revision"),
                    kind=rec.get("kind"),
                    status=rec.get("status"),
                )
            )
        if lines:
            sections.append(("handoffs", "\n".join(lines)))

    memories = _hub_items("memories")
    if isinstance(memories, dict) and memories:
        lines = []
        for key in sorted(memories):
            lines.append("- {0}: {1}".format(key, json.dumps(memories[key], ensure_ascii=False)))
        sections.append(("memories", "\n".join(lines)))

    last_session = _read_text(last_session_file(project))
    if not last_session:
        hub_carry = _hub_items("carryover")
        if isinstance(hub_carry, str):
            last_session = hub_carry
    if last_session:
        max_chars = load_max_chars(project)
        sections.append(("last-session", digest_text(last_session, max_chars).strip()))

    out_parts: list[str] = []
    used = 0
    for title, body in sections:
        header = "## {0}\n".format(title)
        block = header + body.strip() + "\n"
        remaining = budget - used
        if remaining <= 0:
            break
        clipped = _clip(block, remaining)
        if not clipped:
            break
        out_parts.append(clipped.rstrip() + "\n")
        used += len(out_parts[-1])
        if used >= budget:
            break
    text = "\n".join(part.rstrip() for part in out_parts).strip()
    if len(text) > budget:
        text = digest_text(text, budget)
    return text
