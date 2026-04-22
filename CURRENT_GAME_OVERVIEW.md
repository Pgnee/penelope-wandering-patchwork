# Penelope & the Wandering Patchwork — Current State Overview

## Canonical product (active)

**Hero pass — Three.js bedroom + Moonlit Study** ([`threejs/`](./threejs)): this is the **canonical vertical slice** for Penelope’s room, progression, shop, stuffies, furniture editing, and Level 2 study travel. Development, review URLs, and asset revisions (`HOZY_ASSET_REVISION` / `assetRev`) should assume this stack unless you explicitly switch context.

- **Entry:** [`threejs/index.html`](./threejs/index.html) (bedroom), [`threejs/study.html`](./threejs/study.html) (study)  
- **Run:** `python3 tools/live_dev_server.py --port 8010` → `http://127.0.0.1:8010/`  
- **Status / checklist:** [`docs/hero-pass-production-plan.md`](./docs/hero-pass-production-plan.md)  
- **Shipping default:** clean-slate procedural room; Hozy GLBs opt-in (`hozy=1`, `hozyShell=1`, `shipImports=1`, optional allowlist in `hozy_asset_manifest.js`)

## Godot project (parallel)

**Godot 4** ([`godot/`](./godot)) hosts the **cottage exploration + minigame** slice (GDScript, save under `user://`, multiple rooms and minigames). It remains valuable for expedition and minigame work but is **not** the hero-pass source of truth for the bedroom ship bar.

## Tech snapshot

| Track | Stack | Role |
|-------|--------|------|
| Hero pass (canonical) | Three.js (ES modules), `localStorage`, static server | Bedroom + study loop, room commerce, cosmetics |
| Godot slice | Godot 4.x, GDScript, Forward Plus | Cottage rooms, minigames, broader world scaffolding |
| Archived | `src/` TypeScript | Historical reference |

## Hero-pass runtime snapshot

| Area | State |
|------|--------|
| Bedroom shell / furniture | Clean-slate base + style tiers; collision permissive; shadows and materials in active polish |
| Study | Moondew gather / distill loop, interactables, shared `G.study` state with bedroom |
| Progression | Milestone spine, vibe, door / travel chip to study |
| Stuffies | GLB cast + cosmetic catalog with per-species fit overrides |
| Imports | Opt-in Hozy assets; optional strict allowlist when promoting GLBs |

## Godot slice snapshot (abbreviated)

| Area | State |
|------|--------|
| Home / cottage | Multiple 3D room scenes, props, stuffie roster |
| Minigames | Patch tear, match pairs, rescue rally, yarn weave, etc. |
| Save | JSON via `user://` |

## Key directories

```text
PenelopeGame/
├── threejs/        # Canonical hero pass (play here first)
├── docs/           # hero-pass-production-plan.md + art / pipeline notes
├── tools/          # live_dev_server.py, generators, Hozy tooling
├── assets_source/  # Blender / Comfy / source assets
├── godot/          # Parallel Godot game slice
└── src/            # Archived prototype
```

## Known gaps (hero pass)

- Imported GLB promotion is gated by camera review; allowlist empty = legacy “load all” when `shipImports=1`.  
- Final art pass and playtest gates are tracked in the hero-pass plan doc.  
- Godot ↔ Three.js are not a single unified binary; narrative and systems may diverge until a deliberate merge or port.
