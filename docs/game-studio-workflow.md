# Game Studio Workflow For Penelope

This project is on the vanilla Three.js track.

## Skill Mapping

- `game-studio`
  - Use for cross-domain planning when a task spans runtime, asset pipeline, UI, and playtest.
  - Do not stop here once the task is classified.
- `three-webgl-game`
  - Source of truth for runtime boundaries.
  - Applies to renderer, scene graph, loader behavior, debug surfaces, browser safety, and playfield-first UI decisions.
- `web-3d-asset-pipeline`
  - Source of truth for GLB export, material-slot stability, pivot/origin conventions, texture packaging, and runtime-ready asset acceptance.
- `game-ui-frontend`
  - Source of truth for HUD density, overlay restraint, and protecting the 3D playfield from dashboard-style chrome.
- `game-playtest`
  - Source of truth for browser review, screenshot evidence, structured findings, and acceptance checks against the live game surface.

## Project Rules

- Local browser view is the authoritative visual truth source.
- Sandbox screenshots are diagnostic only.
- No visual acceptance call is valid unless the active `assetRev` and `ROOM_LAYOUT_VERSION` are confirmed in-browser.
- Hero assets are reviewed one at a time: shell, bed, dresser, rug, decor/attachments, then lighting.
- Runtime heuristics must not override authored material contracts on the production Hozy path.

## Current Runtime Track

- Engine/runtime: vanilla Three.js in [`threejs/index.html`](/home/p/PenelopeGame/threejs/index.html)
- Shipping 3D format: GLB / glTF 2.0
- Asset pipeline: Blender authoring -> GLB export -> baked/generated companion textures -> Three.js contract-driven material binding
- Visual acceptance path: local browser at `http://127.0.0.1:8001/index.html?hozy=1&hozyShell=1&assetRev=<rev>`

## Review Order

1. Asset freshness and review-state confirmation
2. Runtime correctness: loader state, layout migration, attachment placement
3. Hero asset review: silhouette, support contact, material correctness
4. UI/playfield readability review
5. Lighting review after asset truth is stable

## Future Activation Task

The Game Studio plugin exists on disk under the local Codex plugin cache, but it is not currently exposed as an enabled plugin in this session.

Future-session activation work should:

- expose the plugin in the session plugin list
- expose its skills in the session skill list
- make `game-studio`, `three-webgl-game`, `web-3d-asset-pipeline`, `game-ui-frontend`, and `game-playtest` directly invokable without fallback path discovery
