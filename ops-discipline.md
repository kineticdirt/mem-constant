# Ops discipline — mem-constant project pointer

**Policy SoT (this repo):** `docs/memory/ops-discipline.md`  
**After `mem-constant init` elsewhere:** `docs/mem-constant/ops-discipline.md`  
**Config:** `mem-constant.yaml` → `ops_discipline`

## Rule

1. **Why** — root cause with evidence (mechanism, not symptom).
2. **Prevention** — leave a durable guard/smoke/invariant/lock/watermark/doc before closing.

A fix without (2) is unfinished.

## Recent lessons (agent-dump / linuxbox)

| 2026-08-26 | Think/Cursor idle on hub_000 after deploy wedge | Ticks deferred on first 000 and waited for human/triage; Hub LISTEN-but-dead | `hub-recover-if-000.sh`: on 000 → `harness-safe-restart --target hub` (120s cooldown) → re-probe; only defer if still down; wired in think+cursor ticks |
| 2026-08-18 | System idle + queued work = “nominal” | Banner defaulted to All systems nominal; load≥8 skip LLM looked like empty idle; crontab -l timeout painted Harness OFF | Deferred + open-task counts; never nominal with queued work; crontab probe fail keeps last ACTIVE / shows ? not off |
| 2026-08-18 | Think 124 + no free/Cursor fallback | Free rotate was 429-only; GER `ger:` ids skip `lane-failover`; Hermes import hung under iowait (exit 124) | Skip LLM at load≥8; 124 rotates next free only if load<8; focus blurb is timeout not openai traceback |
| 2026-08-18 | API keys `unknown` + “gateway up” | Health timeout dropped `openrouter_key`; KPI painted unknown instead of reading the env file | Node `readOpsSecretsPresence()` always overlays set/missing; KPI has no unknown branch |
| 2026-08-18 | Hub Harness ring hid loops / USB-keys lie | 80 GER facts as equal SVG dots; loops were pink and unreadable; USB/keys from health timeout | `/api/harness/map` layered org (graphs → loops/staff/hardware/facts); dash `db_20260818-harness-org-r1`; KPI honesty above |
| 2026-08-18 | Public Hub 502 | D-state paid think (GER + C6 “run Playwright on potato”) wedged disk; Hub 200 in 3.8s then CF 502 | Kill D-state think not pause crontab; think tick verify = curl only on potato |
| 2026-08-18 | System “Think stalled” with no Diagnose/Restart | Failed tick left no `last_success_at`; stall policy treated `age==null` as stalled; poll `innerHTML` wiped System CTAs to Inbox/News | Fresh attempt ≠ stall; persist `last_success_at`; durable System Diagnose/Restart Hub; load() retry + last snapshot |
| 2026-08-18 | Hub Chat “no Edit / no pause without Cursor” | Edit/Copy no-op while `chatWaiting`; optimistic user bubble had no `msgIdx`; pause lived on System/Harness not Chat; mobile compose covered last-bubble actions | Chat ops bar (Diagnose/Pause/Resume/Cancel wait/Restart Hub); Edit/Copy ignore wait; restart kills D-state Hub before systemctl |
| 2026-08-18 | Hub Chat “Test” → kitchen-deny playwright; think pause came back | Deny scanned the full runner prompt; standing kitchen order contains “Playwright”. Think YOLO still ran `load-shed-pause.sh` (ger-healthgate 20:22Z). Hub Resume is a no-op once crontab is already uncommented | Deny user blob only; drop bare `playwright` needle; `load-shed-pause.sh` refuses unless `LOAD_SHED_ALLOW_PAUSE=1` |
| 2026-08-18 | Random Hub death / lanes paused overnight | Control treated the restaurant as a retry loop: HealthGate + load-shed paused crontab; Playwright/city-enrich D-stated Hub | Kitchen split: harness=hardware (crash-restart), graph=staff, loops=one dish. `harness-safe-restart.sh`; never pause crontab; Hub **Harness** silo |
| 2026-08-18 | Think+cursor stayed PAUSED after Hub 200 | Re-pause (`kospi-hub-up`) overwrote `restore_after` 04:17Z→05:26Z; auto-restore waits when `restore_after` is set even if Hub 200 / load&lt;8 | `load-shed-pause.sh` does not extend soak; cap `--auto-sec` 3600; fail-loud empty `restore_after`; resume clears stamp |
| 2026-08-19 | Hub `/Linuxbox/` 000 after truncated 200 | `readCursorLiveLog` + `readCursorLaneStatus` `readdirSync` `/mnt/archive/logs/cursor-agent` (and think-reports walk) on collect/start D-stated Hub (`folio_wait`); `/api/agent` awaited that collect | Static GET serves SD HTML first; never archive cursor logs on request/collect; `/api/agent` fail-soft cache/timeout; dash `db_20260819-hub-static-no-archive-r1` |
| 2026-08-18 | Hub “Think paused” after restore | HealthGate `ger:load-shed` called `load-shed-pause`; kospi pause reset `restore_after` into the future so auto-restore waited; Cursor Auto re-ran Playwright on potato | HealthGate skip-LLM keep crontab; potato never seed/pick Playwright; Cursor runs at load≥8; skip/defer only if Hub `/Linuxbox/` is 000 |
| 2026-08-16 | Hub “Think stalled” after hard reload | `work_pipeline.stalled=true` on load-shed; triage `load-shed-resume` ignored `restore_after` | pause ≠ stall; crontab overlay; resume blocked until soak unless `--force` |
| 2026-08-16 | Hub graph-eng API not_found while Hub 200 | Orphan node held :8790; systemd EADDRINUSE crash-loop | Kill orphan; restart `linuxbox-status`; see `scripts/graph-engineering/README.md` |
| 2026-08-16 | Mode3 seed hung on potato (SSH 255, load spike) | Ingest/mirror under load≥8 | SCP prebuilt KG; `GER_MIRROR_PALACE=1` only; load-shed |
| 2026-08-16 | GER assumed pip mempalace on potato | ModuleNotFoundError | `LocalKnowledgeGraph` in `graph_store.py` |
| 2026-08-26 | Cursor idle + stale fail(137) while work queued | cursor-tick nohup'd into mem gate exit 75 without updating cursor-lane-status; Hub showed yesterday's OOM fail while think mid-LLM blocked new runs | Pre-dispatch `CURSOR_MEM_CHECK_ONLY` in cursor-tick + `cursor-lane-defer.py` on exit 75; Hub deferred headline + anything_ai includes hermes pgrep |
| 2026-08-01+ | tableslop borders → ellipse stubs | tracked `regions-ui.json` + hard bundle/reset replayed HEAD stubs | GM gold + autorestore/guard; do not commit stubs over GM polys |
| 2026-12-07 | `last-session.md` repeated the morning watchlist | The 08:01 brief has 13 `: monitor` lines and 7 unique ones. `main()` copied every such line into carryover | Carryover calls `_build_watchlist` (one headline per category) and drops duplicate lines. Standing goals are `standing-goals.md`, which that write does not touch. |
| 2026-08-03+ | Porto Lujara border “missing” | PIP moved 277-pt poly to Paradise; Porto live=0 (not a wipe) | `TS-MAP-CITY-BORDER-MISSING` in always-on error-collect; GM Draw new Porto **or** reassign (empties Paradise) — never invent verts |

## How to use

```bash
mem-constant doctor --path .
mem-constant carryover show
# After a failure close-out, refresh carryover with Why + Prevention:
#   mem-constant carryover write < handoff.txt
```
