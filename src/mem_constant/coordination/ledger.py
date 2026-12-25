"""Bounded AI_GROUPCHAT renderer."""

from __future__ import annotations

from typing import Any

LEDGER_MAX_CHARS = 4000
LEDGER_MAX_ITEMS = 20


def render_ledger(
    claims: list[dict[str, Any]],
    handoffs: list[dict[str, Any]],
    max_chars: int = LEDGER_MAX_CHARS,
    max_items: int = LEDGER_MAX_ITEMS,
) -> str:
    lines = ["# AI_GROUPCHAT render", ""]
    lines.append("## Claims")
    for claim in claims[:max_items]:
        lines.append(
            "- {id} holder={holder} scope={scope} status={status} expires_at={expires}".format(
                id=claim.get("id"),
                holder=claim.get("holder"),
                scope=claim.get("scope"),
                status=claim.get("status"),
                expires=claim.get("expires_at"),
            )
        )
    if not claims:
        lines.append("- none")
    lines.append("")
    lines.append("## Handoffs")
    for rec in handoffs[:max_items]:
        lines.append(
            "- {id} rev={rev} kind={kind} status={status}".format(
                id=rec.get("id"),
                rev=rec.get("revision"),
                kind=rec.get("kind"),
                status=rec.get("status"),
            )
        )
    if not handoffs:
        lines.append("- none")
    text = "\n".join(lines) + "\n"
    if len(text) <= max_chars:
        return text
    mark = "\n...[truncated]\n"
    return text[: max(0, max_chars - len(mark))] + mark
