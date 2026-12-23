# GameSys — mem-constant goal pointer

**Product:** **GameSys** = the **entire** Isla Primavera play product on `https://map.tableslop.org/` (map · World · Cast · Phone · Radio · Sim · sims · Discord ingest).  
**North star:** `docs/plans/gamesys-isla-primavera-2026-08-14.md`  
**Not GameSys:** Hub ops, campaigns.tableslop.org (Theme A), Pixi `:8767`.

## Map ops (still true)

- **Potato owns** `regions-ui.json` (GM Draw → Save). Never invent verts; never wipe GM polys.
- **Started cities** (Paradise, Porto Lujara, Jackedsonville) must keep borders once drawn.
- **Error corrector** = `tableslop-error-collect.sh` → `reports/tableslop-errors/LATEST.json`.
- Roads/lanes = one **GameSys subsystem**, not the whole product.

## Pointers

| What | Path |
|------|------|
| GameSys north star | `docs/plans/gamesys-isla-primavera-2026-08-14.md` |
| Lock | `campaigns/tropic-gooner/map/REGIONS-UI-LOCK.md` |
| Guard | `scripts/linuxbox/tableslop-gm-borders-guard.sh` |
| Progress | `agents/tableslop-progress.md` |
| Ops discipline | `.mem-constant/ops-discipline.md` |
## Current map contract (checked 2026-12-07)

These files were present that day. The August rules above still hold: potato owns the GM polygons, and verts are not invented.

- Painted check: `campaigns/tropic-gooner/map/master-enhanced.png`.
- Art-off stand-in: `map/version/height-base.png` and `map/version/land.json`.
- Joins: `map/version/road-graph.json`. Roads on the live server are one solid green non-scaling stroke. Interchanges are not this contract.
- One border at a time: `regions-ui.json`, confirm names the region, siblings stay byte-for-byte.
- Shore is the outer edge of the lightest green. Inland blue is noise. The day/night terminator is toggleable around 10°N with a Pacific clock offset. Do not brand that clock Hawaii.
- Garden clothing tools: `scripts/linuxbox/tableslop-garden/island/clothing.py` (file present; catalog counts not re-counted).
