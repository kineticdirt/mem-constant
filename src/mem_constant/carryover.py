"""Session carryover file: gitignored markdown the agent reads at new-chat boundaries."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

MEM_CONSTANT_YAML = "mem-constant.yaml"
LAST_SESSION = "last-session.md"
BUFFER_NAME = ".hook-buffer.jsonl"
METRICS_NAME = "metrics.jsonl"
DIGEST_STATE_NAME = ".digest-state.json"
CARRYOVER_DIR = ".mem-constant"
DEFAULT_MAX_CHARS = 8000
TRUNCATE_MARK = "\u2026[truncated]"

CARRYOVER_README = """# mem-constant session carryover

This directory holds **`.mem-constant/last-session.md`**, a short-lived note so a **new** Cursor chat can pick up where the last one stopped.

Also keep **`ops-discipline.md`** as an optional project pointer (why then prevention on failures). Spec: `docs/mem-constant/ops-discipline.md` after init.

## Bootstrap (existing repo)

If you already have `mem-constant.yaml` but no `.mem-constant/` folder:

```bash
mem-constant carryover bootstrap
```

## Write (end of session)

From the project root (where `mem-constant.yaml` lives), pipe a handoff or notes into the file:

```bash
mem-constant carryover write < handoff.txt
```

Or paste in the terminal (then press Ctrl+Z and Enter on Windows, or Ctrl+D on Unix):

```bash
mem-constant carryover write
```

## Read (you or the agent)

```bash
mem-constant carryover show
```

The Cursor rule **`mem-constant.mdc`** tells the agent to **read this file at the start of a new thread** when it exists. Use the format in `docs/mem-constant/global-handoff-template.md` when saving context.

## Automated export (Cursor hooks)

With **`mem-constant init --with-cursor-rules`**, the repo gets **`.cursor/hooks.json`** plus **`.cursor/hooks/mem_constant_carryover_hooks.py`**, which:

- append each **user** prompt and **assistant** reply to **`.mem-constant/.hook-buffer.jsonl`** during the session, and
- on **`sessionEnd`** (composer chat closed / completed), write **`.mem-constant/last-session.md`** from the buffer and, when Cursor provides it, **`transcript_path`**.

Enable **chat/composer transcripts** in Cursor if you want the transcript section populated when the buffer is empty.
"""


def find_project_root(start: Path) -> Path | None:
    """Return the directory containing ``mem-constant.yaml``, searching upward from ``start``."""
    cur = start.resolve()
    if cur.is_file():
        cur = cur.parent
    for p in [cur, *cur.parents]:
        if (p / MEM_CONSTANT_YAML).is_file():
            return p
    return None


def carryover_directory(root: Path) -> Path:
    return root / CARRYOVER_DIR


def last_session_file(root: Path) -> Path:
    return carryover_directory(root) / LAST_SESSION


def metrics_file(root: Path) -> Path:
    return carryover_directory(root) / METRICS_NAME


def digest_state_file(root: Path) -> Path:
    return carryover_directory(root) / DIGEST_STATE_NAME


def load_max_chars(root: Path) -> int:
    """Return ``carryover.max_chars`` from yaml, or ``DEFAULT_MAX_CHARS``."""
    path = Path(root) / MEM_CONSTANT_YAML
    if not path.is_file():
        return DEFAULT_MAX_CHARS
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return DEFAULT_MAX_CHARS

    try:
        import yaml  # type: ignore

        data = yaml.safe_load(raw) or {}
        if isinstance(data, dict):
            carry = data.get("carryover")
            if isinstance(carry, dict) and "max_chars" in carry:
                return int(carry["max_chars"])
    except Exception:
        pass

    in_carry = False
    for line in raw.splitlines():
        if re.match(r"^carryover:\s*$", line):
            in_carry = True
            continue
        if in_carry:
            if re.match(r"^[A-Za-z0-9_]+:\s*", line) and not line.startswith((" ", "\t")):
                break
            m = re.match(r"^[ \t]+max_chars:\s*(\d+)\s*(?:#.*)?$", line)
            if m:
                return int(m.group(1))
    return DEFAULT_MAX_CHARS


def digest_text(text: str, max_chars: int) -> str:
    """Return ``text`` unchanged when it fits; otherwise truncate on a clean boundary."""
    if max_chars < 0:
        max_chars = 0
    if len(text) <= max_chars:
        return text
    mark = TRUNCATE_MARK
    if max_chars <= len(mark):
        return mark[:max_chars]
    budget = max_chars - len(mark)
    chunk = text[:budget]
    cut = max(chunk.rfind("\n\n"), chunk.rfind("\n"), chunk.rfind(" "))
    if cut >= max(1, budget // 4):
        chunk = chunk[:cut]
    chunk = chunk.rstrip()
    out = chunk + mark
    if len(out) > max_chars:
        out = out[:max_chars]
    return out


def fingerprint_digest(text: str) -> str:
    """SHA-256 of digest text, ignoring trailing whitespace on each line."""
    normalized = "\n".join(line.rstrip() for line in text.splitlines()).rstrip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def write_carryover_digest(root: Path, text: str) -> dict:
    """Write a digested carryover note, skipping identical repeats.

    Returns a metrics dict with ``event``, ``skipped``, ``chars``, ``max_chars``,
    and ``fingerprint``.
    """
    root = Path(root)
    max_chars = load_max_chars(root)
    digested = digest_text(text, max_chars)
    fingerprint = fingerprint_digest(digested)
    dest = last_session_file(root)
    dest.parent.mkdir(parents=True, exist_ok=True)

    skipped = False
    event = "carryover_write"
    state_path = digest_state_file(root)
    if dest.is_file() and state_path.is_file():
        try:
            prev = json.loads(state_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            prev = {}
        if isinstance(prev, dict) and prev.get("fingerprint") == fingerprint:
            skipped = True
            event = "repeat_skip"

    if not skipped:
        dest.write_text(digested, encoding="utf-8")
        state_path.write_text(
            json.dumps({"fingerprint": fingerprint, "chars": len(digested)}, indent=2) + "\n",
            encoding="utf-8",
        )

    row = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event": event,
        "skipped": skipped,
        "chars": len(digested),
        "max_chars": max_chars,
        "fingerprint": fingerprint,
    }
    metrics_path = metrics_file(root)
    with metrics_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    log: list[str] = []
    _ensure_gitignore_carryover_patterns(root, log)
    return row


def ensure_carryover_scaffold(target: Path, log: list[str]) -> None:
    """Create ``.mem-constant/`` and README; append a gitignore rule for ``last-session.md``."""
    d = carryover_directory(target)
    d.mkdir(parents=True, exist_ok=True)
    readme = d / "README.md"
    if not readme.is_file():
        readme.write_text(CARRYOVER_README, encoding="utf-8")
        log.append(f"wrote {readme}")
    _ensure_gitignore_carryover_patterns(target, log)


def _ensure_gitignore_carryover_patterns(target: Path, log: list[str]) -> None:
    lines_to_add = [
        f"{CARRYOVER_DIR}/{LAST_SESSION}",
        f"{CARRYOVER_DIR}/{BUFFER_NAME}",
        f"{CARRYOVER_DIR}/{METRICS_NAME}",
        f"{CARRYOVER_DIR}/{DIGEST_STATE_NAME}",
    ]
    gi = target / ".gitignore"
    existing_lines: set[str] = set()
    existing_text = ""
    if gi.is_file():
        existing_text = gi.read_text(encoding="utf-8")
        existing_lines = set(existing_text.splitlines())

    missing = [ln for ln in lines_to_add if ln not in existing_lines]
    if not missing:
        return
    header = "# mem-constant session carryover (may contain chat excerpts)"
    addition: list[str] = []
    if header not in existing_lines:
        addition.append(header)
    addition.extend(missing)
    block = "\n".join(addition) + "\n"
    if gi.is_file():
        prefix = "" if existing_text.endswith("\n") or not existing_text else "\n"
        gi.write_text(existing_text + prefix + block, encoding="utf-8")
        log.append(f"appended carryover rules to {gi}")
        return
    gi.write_text(block, encoding="utf-8")
    log.append(f"wrote {gi} with carryover rules")
