# Penelope & the Wandering Patchwork

Cozy home-building and progression around Penelope and plush companions.

## Canonical runtime (hero pass)

**The shipping target in active development is the vanilla Three.js bedroom + Moonlit Study** under [`threejs/`](./threejs): progression, room shop, stuffies, permissive furniture edit mode, clean-slate layout, and optional Hozy GLB imports. Treat this as the **source of truth** for gameplay, UI, and room art passes until a deliberate engine migration.

| Item | Location |
|------|----------|
| Main room | [`threejs/index.html`](./threejs/index.html) |
| Study (Level 2) | [`threejs/study.html`](./threejs/study.html) |
| Asset revision & import rules | [`threejs/js/hozy_asset_manifest.js`](./threejs/js/hozy_asset_manifest.js) |
| Plan / status | [`docs/hero-pass-production-plan.md`](./docs/hero-pass-production-plan.md) |

### Run the canonical build

1. From the repo root, start the static server (Python 3):

   ```bash
   python3 tools/live_dev_server.py --port 8010
   ```

   On Windows, if `python3` is not on your PATH, use `py tools/live_dev_server.py --port 8010`.

2. Open the review URL (adjust `assetRev` if you bump the revision in the manifest — it must match `HOZY_ASSET_REVISION` in [`threejs/js/hozy_asset_manifest.js`](./threejs/js/hozy_asset_manifest.js)):

   ```text
   http://127.0.0.1:8010/index.html?dev=1&hozy=1&hozyShell=1&shipImports=1&layoutPreset=clean-slate-v1&lightMode=cozy&assetRev=2026-04-22-cleanroom-102&reviewReset=1&reviewAutoStart=1
   ```

   Include **`shipImports=1`** so clean-slate still loads the shipped Hozy furniture GLBs (without it, the room stays on procedural furniture meshes for that preset). **`hozyShell=1`** loads the authored shell for lighting and walls.

   `?dev=1` only unlocks the study door on **localhost**; use real progression + `moonlit_study_key` for friends URLs.

### Regenerate Hozy PNG textures

From repo root (requires Pillow):

```bash
python3 tools/generate_hozy_textures.py
```

Writes under `threejs/assets/generated/` (wood, painted, wallpaper, plush, rugs, etc.) consumed by `room_contracts.js` material manifests.

### Regenerate cached ElevenLabs audio (Dolch + passages)

Requires `.env` at the repo root with `ELEVENLABS_API_KEY` (ElevenLabs **profile** key for header `xi-api-key`, not an OpenAI `sk_` key) and optional `ELEVENLABS_VOICE_ID`.

```bash
python3 tools/bake_dolch_tts.py
python3 tools/bake_reading_passage_tts.py
```

Outputs: `threejs/assets/reading/audio/dolch/*.mp3` + `TTS_INDEX.json`, and `threejs/assets/reading/audio/passages/*.mp3` + `PASSAGES_TTS_INDEX.json`. Commit those artifacts; never commit `.env`. After changing voice or text content, re-run the relevant baker and commit again.

3. Optional: `npm run dev:room` runs the same server command (see [`package.json`](./package.json)).

For a **static host** (GitHub Pages, S3, nginx, etc.), publish the contents of [`threejs/`](./threejs/) as the site root so `index.html` and `assets/` resolve as in local dev. Ensure `.mp3` and `.glb` MIME types are allowed. CI in this repo runs a lightweight file check on cached TTS manifests (see `.github/workflows/threejs-assets-smoke.yml`).

## Godot project (parallel / legacy slice)

The **Godot 4** project in [`godot/`](./godot) remains in the repo as a **parallel cottage + minigame slice** (expeditions, additional rooms, GDScript systems). It is **not** the hero-pass canonical path for the bedroom vertical slice. Use it when working on Godot-specific scenes and minigames.

- Windows batch launcher: [`Open-Godot-4.2-Penelope.bat`](./Open-Godot-4.2-Penelope.bat)  
- Open [`godot/project.godot`](./godot/project.godot) in Godot 4.x

## Project layout

```text
PenelopeGame/
├── threejs/        # Canonical hero pass: bedroom + study (Three.js)
├── docs/           # Design, hero-pass plan, workflows (start with hero-pass-production-plan.md)
├── tools/          # Asset pipeline, live server, generators
├── assets_source/  # Blender / source art
├── godot/          # Godot 4 project (cottage slice, minigames — not the hero-pass SOT)
└── src/            # Archived TypeScript prototype (reference)
```

## High-signal docs

- [`docs/hero-pass-production-plan.md`](./docs/hero-pass-production-plan.md) — **start here** for bedroom / study work  
- [`CURRENT_GAME_OVERVIEW.md`](./CURRENT_GAME_OVERVIEW.md)  
- [`docs/PROJECT_STATUS_AND_ROADMAP.md`](./docs/PROJECT_STATUS_AND_ROADMAP.md)  
- [`GAME_DESIGN_3D.md`](./GAME_DESIGN_3D.md)  
- [`docs/ART_DIRECTION.md`](./docs/ART_DIRECTION.md)
