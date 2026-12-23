# Pixi engine — mem-constant project pointer

**Project:** Pixi RP (UI + engine), not a single campaign.  
**Runtime:** `~/pixi-rp/ObsidianWriterStack` was **missing** on potato on 2026-12-07. Fleet index (2026-11-28) places live Pixi on the Mini at `/Volumes/projects/pixi-rp/ObsidianWriterStack` port `8767`. That Mini path was not rechecked this pass. Design docs stay in this repo. `docs/pixi/POTATO-ONLY.md` is still on disk; read it before treating potato as a second live server.  
**Coord:** this `agent-dump` workspace. PC ObsidianWriterStack is deploy source, not a second live product.

## Source of truth (read first)

| Topic | Path |
|-------|------|
| **Engine design / gobstopper / delaying gratification** | `docs/pixi/ENGINE-GOBSTOPPER.md` |
| Continuity SoT map | `docs/pixi/CONTINUITY.md` |
| Permanence | `docs/pixi/WORLD_PERMANENCE.md` |
| Context + agency plan | `pixi-rp-context-agency-plan.md` — **missing** at agent-dump root on 2026-12-07 |
| Ledger | `AI_GROUPCHAT.md` |

## North stars (one line each)

- **Data-driven:** packages + `observed_world` + WORLD_DELTA; no per-character engine hardcodes.
- **Gobstopper:** peelable layers; core Send always on; outer features optional per scenario.
- **Delay gratification:** agency + earned reveals; explicit content OK; instant compliance / full-roster wish-fulfillment are anti-patterns.

## How to use

```bash
# From agent-dump root (mem-constant CLI installed)
mem-constant doctor --path .
# Open design SoT in editor:
#   docs/pixi/ENGINE-GOBSTOPPER.md
# Optional: refresh session carryover pointing here
#   mem-constant carryover write .mem-constant/pixi-engine.md
```

Do **not** run a full `mem-constant init` just for this pointer — this repo already has `.mem-constant/` carryover; the YAML package scaffold is separate from Pixi runtime.
