# mem-constant session carryover

Durable goals are **`standing-goals.md`** in this directory. Do not store them in `last-session.md`: the morning situation monitor replaces that file.

This directory holds **`.mem-constant/last-session.md`**, a short-lived note so a **new** Cursor chat can pick up where the last one stopped.

Also keep **`ops-discipline.md`** here as the project pointer for failure close-out (why → prevention). Spec SoT: `docs/memory/ops-discipline.md`.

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

## Canonical host (2026-12-22)

The main repo is on the linuxbox: `ssh://abhinav@100.122.108.94:52222/home/abhinav/mem-constant.git`.
Homelab working clone: `/home/abhinav/homelab/mem-constant`.
Laptop clone: `/data/projects/mem-constant`.
PC clone waits on SSH: `C:\Users\abhinav\mem-constant`.
The live morning writer still uses `~/agent-dump/.mem-constant/last-session.md`.
Older archive copies were left in place.
