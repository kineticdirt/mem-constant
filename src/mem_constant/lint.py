"""Deterministic prose anti-slop lint (policy export — not code deslop).

BOUNDARY: do not import or call ponytail, janitor, or complexity-check.
Catalogue: ``templates/anti-slop.json`` (stdlib JSON only).
"""

from __future__ import annotations

import importlib.resources as ir
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MEM_CONSTANT_YAML = "mem-constant.yaml"


@dataclass(frozen=True)
class LintHit:
    rule_id: str
    kind: str
    match: str
    line: int
    column: int


def load_catalogue(path: Path | None = None) -> dict[str, Any]:
    """Load anti-slop catalogue from path or the bundled package template."""
    if path is not None:
        return json.loads(path.read_text(encoding="utf-8"))
    raw = ir.files("mem_constant.templates").joinpath("anti-slop.json").read_text(encoding="utf-8")
    return json.loads(raw)


def _line_col(text: str, index: int) -> tuple[int, int]:
    line = text.count("\n", 0, index) + 1
    last_nl = text.rfind("\n", 0, index)
    col = index - last_nl
    return line, col


def _word_boundary_find(haystack_lower: str, word_lower: str, start: int = 0) -> int:
    """Return index of whole-word match in lowercase haystack, or -1."""
    n = len(word_lower)
    i = start
    while True:
        j = haystack_lower.find(word_lower, i)
        if j < 0:
            return -1
        before_ok = j == 0 or not (haystack_lower[j - 1].isalnum() or haystack_lower[j - 1] == "_")
        after_ok = j + n >= len(haystack_lower) or not (
            haystack_lower[j + n].isalnum() or haystack_lower[j + n] == "_"
        )
        if before_ok and after_ok:
            return j
        i = j + 1


def lint_text(text: str, catalogue: dict[str, Any] | None = None) -> list[LintHit]:
    """Return named rule hits for *text* (empty list = clean)."""
    cat = catalogue if catalogue is not None else load_catalogue()
    hits: list[LintHit] = []
    lower = text.lower()

    for item in cat.get("banned_phrases") or []:
        if not isinstance(item, dict):
            continue
        phrase = str(item.get("phrase") or "").strip()
        rule_id = str(item.get("id") or phrase)
        if not phrase:
            continue
        needle = phrase.lower()
        start = 0
        while True:
            j = lower.find(needle, start)
            if j < 0:
                break
            line, col = _line_col(text, j)
            hits.append(
                LintHit(
                    rule_id=rule_id,
                    kind="banned_phrase",
                    match=text[j : j + len(needle)],
                    line=line,
                    column=col,
                )
            )
            start = j + max(1, len(needle))

    for item in cat.get("banned_words") or []:
        if not isinstance(item, dict):
            continue
        word = str(item.get("word") or "").strip()
        rule_id = str(item.get("id") or word)
        if not word:
            continue
        needle = word.lower()
        start = 0
        while True:
            j = _word_boundary_find(lower, needle, start)
            if j < 0:
                break
            line, col = _line_col(text, j)
            hits.append(
                LintHit(
                    rule_id=rule_id,
                    kind="banned_word",
                    match=text[j : j + len(needle)],
                    line=line,
                    column=col,
                )
            )
            start = j + max(1, len(needle))

    for item in cat.get("regex_rules") or []:
        if not isinstance(item, dict):
            continue
        pattern = str(item.get("pattern") or "")
        rule_id = str(item.get("id") or pattern)
        if not pattern:
            continue
        flags = 0
        flag_s = str(item.get("flags") or "")
        if "i" in flag_s.lower():
            flags |= re.IGNORECASE
        if "m" in flag_s.lower():
            flags |= re.MULTILINE
        if "s" in flag_s.lower():
            flags |= re.DOTALL
        try:
            rx = re.compile(pattern, flags)
        except re.error:
            continue
        for m in rx.finditer(text):
            line, col = _line_col(text, m.start())
            snippet = m.group(0)
            if len(snippet) > 80:
                snippet = snippet[:77] + "..."
            hits.append(
                LintHit(
                    rule_id=rule_id,
                    kind="regex",
                    match=snippet,
                    line=line,
                    column=col,
                )
            )

    limits = cat.get("limits") or {}
    if isinstance(limits, dict):
        em_max = limits.get("em_dash_max")
        rule_id = str(limits.get("em_dash_rule_id") or "em_dash_cap")
        if isinstance(em_max, int) and em_max >= 0:
            count = text.count("\u2014")  # em dash
            if count > em_max:
                idx = -1
                for _ in range(em_max + 1):
                    idx = text.find("\u2014", idx + 1)
                line, col = _line_col(text, idx if idx >= 0 else 0)
                hits.append(
                    LintHit(
                        rule_id=rule_id,
                        kind="limit",
                        match=f"em-dash count={count} max={em_max}",
                        line=line,
                        column=col,
                    )
                )

    hits.sort(key=lambda h: (h.line, h.column, h.rule_id))
    return hits


def lint_enabled(project_root: Path | None) -> bool:
    """Return False only when yaml explicitly sets ``lint.enabled: false``.

    Missing yaml / missing key → enabled (default True). Stdlib-friendly:
    prefers PyYAML when present; else a small line scan under ``lint:``.
    """
    if project_root is None:
        return True
    path = project_root / MEM_CONSTANT_YAML
    if not path.is_file():
        return True
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return True

    try:
        import yaml  # type: ignore

        data = yaml.safe_load(raw) or {}
        if isinstance(data, dict):
            lint = data.get("lint")
            if isinstance(lint, dict) and "enabled" in lint:
                return bool(lint.get("enabled"))
    except Exception:
        pass

    in_lint = False
    for line in raw.splitlines():
        if re.match(r"^lint:\s*$", line):
            in_lint = True
            continue
        if in_lint:
            if re.match(r"^[A-Za-z0-9_]+:\s*", line) and not line.startswith((" ", "\t")):
                break
            m = re.match(r"^[ \t]+enabled:\s*(true|false|yes|no|1|0)\s*(?:#.*)?$", line, re.I)
            if m:
                return m.group(1).lower() in ("true", "yes", "1")
    return True


def hits_to_json(hits: list[LintHit]) -> list[dict[str, Any]]:
    return [
        {
            "rule_id": h.rule_id,
            "kind": h.kind,
            "match": h.match,
            "line": h.line,
            "column": h.column,
        }
        for h in hits
    ]
