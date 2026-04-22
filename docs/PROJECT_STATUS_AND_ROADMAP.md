# Penelope Game — Project Status and Roadmap

## What is Penelope Game?

A cozy simulation where you care for Penelope and plush friends: improve her home, follow milestones, earn currency, and grow the room toward a **production-quality bedroom** and **Moonlit Study** loop.

## Canonical runtime (April 2026 onward)

| Area | Status |
|------|--------|
| **Canonical ship bar** | **Three.js hero pass** in [`threejs/`](../threejs) — bedroom + study, progression, shop, stuffies, clean-slate default |
| Plan / priorities | [`hero-pass-production-plan.md`](./hero-pass-production-plan.md) |
| Godot 4 project | **Parallel slice** — cottage rooms, minigames, expeditions; **not** the hero-pass source of truth for the bedroom vertical slice |
| Archived TS | [`../src/`](../src) — reference only |

Core hero-pass systems live in `threejs/index.html` and friends (contracts, manifest, `study.html`). Godot retains currency/mission/minigame scaffolding for the broader game vision.

## How to run (canonical)

1. **Hero pass (Three.js):** from repo root:

   ```bash
   python3 tools/live_dev_server.py --port 8010
   ```

   Then open `http://127.0.0.1:8010/index.html` with your usual query flags (see `docs/hero-pass-production-plan.md`). On Windows, `py tools/live_dev_server.py --port 8010` if needed.

2. **Optional:** `npm run dev:room` (same server command).

3. **Godot slice:** open [`../godot/project.godot`](../godot/project.godot) in Godot 4.x, or use [`../Open-Godot-4.2-Penelope.bat`](../Open-Godot-4.2-Penelope.bat) on Windows.

## Repository layout

```
Penelope Game/
├── threejs/          # Canonical hero pass (bedroom + study)
├── docs/             # hero-pass plan, art direction, ComfyUI, playtest
├── tools/            # live server, generators, export scripts
├── assets_source/    # Blender / raw generated sources
├── godot/            # Godot 4 project (parallel cottage + minigames)
└── src/              # Archived TypeScript prototype
```

## Asset naming (Godot / legacy paths)

| Category | Pattern | Example |
|----------|---------|---------|
| Character sprites | `char_{name}_{pose}_{nn}.png` | `char_penelope_idle_01.png` |
| Backgrounds | `bg_{location}_{variant}.png` | `bg_room_day.png` |
| UI elements | `ui_{element}_{detail}.png` | `ui_panel_9slice.png` |
| Audio SFX | `sfx_{action}.ogg` | `sfx_coin_pickup.ogg` |
| Music | `music_{mood}.ogg` | `music_cozy_loop.ogg` |

## Open decisions

- **Engine strategy:** ship hero pass in Three.js vs. port room to Godot later — **current default: ship Three.js hero pass first.**
- **Art style:** see [`ART_DIRECTION.md`](./ART_DIRECTION.md).
- **Godot slice:** minigame depth, expedition content, and merge points with the hero-pass narrative remain TBD.

## Milestones (reordered for canonical track)

1. **Hero pass complete** — bedroom + study to production bar on clean-slate path; gated import promotion (`docs/hero-pass-production-plan.md`).
2. **Vertical slice** — stable review URL, save behavior acceptable for slice, playtest checklist cleared.
3. **Godot / minigame depth** — cottage and minigames where the Godot slice leads.
4. **Polish** — audio, tuning, packaging for web or desktop as chosen.
5. **Release candidate** — chosen platform(s), triage, export.
