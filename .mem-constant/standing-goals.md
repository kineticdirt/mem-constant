# Standing goals

Updated 2026-12-07 about 18:30 ET from the m15 fleet-board session.
Evidence that day: SSH listing of `~/agent-dump/.mem-constant/`, path checks under `~/agent-dump`, and `AGENTS.md` on m15.
Fleet index row: `projects/index.md` (mem-constant), committed on the m15 clone before this file was written.

Read this file for durable goals. `last-session.md` is the morning news handoff. `scripts/situation_monitor/daily_situation_monitor.py --write-carryover` replaces that file and does not touch this one.

## How this directory is split

| File | What it is |
|------|------------|
| `standing-goals.md` | Durable goals. This file. |
| `last-session.md` | Situation-monitor carryover. Overwritten around 08:00. Not a goal list. |
| `pixi-engine.md` | Pixi design pointer. |
| `tableslop-map-goal.md` | Isla Primavera / map pointer. |
| `ops-discipline.md` | Why + prevention close-outs. |
| `role-agents/catalog.json` | Role cluster snapshot, last written 2026-09-13. Not regenerated on 2026-12-07. |
| `mem-constant.yaml` (repo root) | Package policy. `package_version` 0.4.0. Host id `potato`. |

In-flight ledger: m15 `~/Projects/fleet-board/AI_GROUPCHAT.md`.
Secrets stay in Bitwarden. This directory does not store keys, tokens, or vault contents.

## Fleet

- Potato (linuxbox) is the always-on hub and holds this tree, Isla, the map, and garden.
- Mini is the FortKnox index and the Hemingway host (`:8091`).
- m15 is the board and Command Deck (`127.0.0.1:8780` and the laptop Tailscale address on `:8780`).
- Reach is Tailscale. Control is OpenSSH with public keys. HTTP stays inside the tailnet. HTTPS is for leaving it.
- Shared notes are `data/notes.json` on m15. Standing goals are this directory.
- m15 reaches potato with `hub_m15_ed25519` on port 52222. As of the m15 notes, Mini still needs that key authorized for shell management.
- Private reach stays Tailscale. On 2026-12-05 the Cloudflare route dialog was left unsaved: no Tunnel CIDR and no Mesh route.

## Goals still in force

1. **Map (Isla Primavera).** Potato owns `campaigns/tropic-gooner/map/regions-ui.json`. Do not invent vertices. Do not wipe GM polygons. Redo one region border at a time, after a confirm that names the region. `master-enhanced.png` stays the painted check. Art-off stand-in is `map/version/height-base.png` plus `land.json` (both present 2026-12-07). Roads are one solid green non-scaling stroke. Joins live in `map/version/road-graph.json` (present 2026-12-07). Freeway interchanges are still a later contract. Black nodes are stops, not geography. Shore is the outer edge of the lightest green. Inland blue is noise. Day/night terminator is toggleable around 10°N with a Pacific clock offset. Do not brand that clock "Hawaii".
2. **Garden / characters.** Island Management and the Hemmingway harness live in `scripts/linuxbox/tableslop-garden/` (`island/clothing.py` present 2026-12-07). Character cards are the object. Clothing is a world superset; a character wears a mix drawn from what they own. The harness is config-driven and self-modifiable. No hardcoded scratch model path.
3. **Pixi.** Design stays data-driven (packages, `observed_world`, WORLD_DELTA), gobstopper layers, delay gratification. Design docs are still in this repo (`docs/pixi/ENGINE-GOBSTOPPER.md` and the files named in `pixi-engine.md`). Live Pixi is not the missing potato path `~/pixi-rp/ObsidianWriterStack` (absent 2026-12-07). Fleet index on 2026-11-28 put the live server on the Mini at `/Volumes/projects/pixi-rp/ObsidianWriterStack`, port 8767. That Mini path was not rechecked this pass.
4. **m15 desk.** Screen Off is DPMS blank in place (`kscreen-doctor --dpms off`). It must leave the session, Cursor, and the deck running. Plasma `ScreenSaver.SetActive` locks. Prefer the screensaver over sleep when the laptop stays up overnight.
5. **Voice.** Small local layer, not full hands-free. Overnight slice on 2026-12-06: push-to-talk, local whisper fallback, intent router. A live microphone listen was not run while Abhi was asleep. OpenRouter key was unset that night.
6. **Packages.** Fold advisory and malware watching into FortKnox / Knox. CachyOS `paru` / pacman still does not go through that gate (board note, 2026-11-28). Do not invent a second gate.
7. **Pixel 3a.** Fleet Tailscale device. No install from the board until the phone is online, the Tailscale key is valid, USB debugging is approved, and Abhi has reviewed it.
8. **mem-constant package.** Continuous-dev backlog is still `agents/MEMCONSTANT_DEV_TASK.md` (opencode snippet, Codex precedence, `mem-constant context`, step-thinking spec, CLI doctor, per-agent carryover). Not advanced on 2026-12-07 except the carryover bug below.

## Carryover bug closed 2026-12-07

`last-session.md` from the 08:01 brief repeated the same headlines. `main()` was copying every brief line that looked like a watchlist item, and the brief emits that list more than once. The writer now uses `_build_watchlist` (one headline per category) and drops duplicate lines. Standing goals stay in this file.

## Canonical host (2026-12-22)

The main repo is on the linuxbox: `ssh://abhinav@100.122.108.94:52222/home/abhinav/mem-constant.git`.
Homelab working clone: `/home/abhinav/homelab/mem-constant`.
Laptop clone: `/data/projects/mem-constant`.
PC clone waits on SSH: `C:\Users\abhinav\mem-constant`.
The live morning writer still uses `~/agent-dump/.mem-constant/last-session.md`.
Older archive copies were left in place.
