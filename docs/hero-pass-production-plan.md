# Level 1 Hero Pass + Level 2 Foundation

## Scope

Ship Level 1 as the production room on the stable base path, with authored/imported assets promoted only when they beat the base asset in the gameplay frame. Ship Level 2 as a compact but real Moonlit Study loop tied to bedroom progression.

**Canonical game (repo):** this hero pass — the Three.js stack under `threejs/` — is the **authoritative vertical slice** for the bedroom and study. Godot in `godot/` remains a parallel slice (cottage, minigames); new feature work for the room loop should land here first unless explicitly scoped to Godot.

## Status snapshot (`cleanroom-92`)

- Core runtime / progression spine: `97%`
- Room style systems and grouped shop: `96%`
- Level 2 study loop and shared-state integration: `96%` (`?dev=1` study bypass **localhost only**; brighter baseline lighting)
- Stuffie cosmetic fit pass: `98%`
- Bedroom visual hero pass: `96%` (warmer fill + shell envMap; chandelier tier drives ceiling fill)
- Furniture collision / edit reliability: `88%` (per-piece `rotation`/`scale` in `FURNITURE_MODEL_TRANSFORMS`; expanded `HOZY_PLACEMENT`; candle anchor y nudge; TRELLIS readability pass)
- Imported/authored promotion wave: `78%`
- Reading system (Phase 4 complete): `94%`

### Hozy / furniture tuning

Use `?hozyDebug=1` on `index.html` to surface detailed asset logs in the console while iterating on [`threejs/js/hozy_asset_manifest.js`](threejs/js/hozy_asset_manifest.js) (`FURNITURE_MODEL_TRANSFORMS`), [`threejs/js/room_contracts.js`](threejs/js/room_contracts.js) (`HOZY_PLACEMENT`, `FURNITURE_DEFS` anchors), and candle attach heights.

### `cleanroom-92` changes

- **Hozy loader**: removed the `FORCE_BASE_CLEANROOM` early return that skipped the entire shell + GLB path whenever `layoutPreset=clean-slate-v1` and `shipImports` was not `1` — the shell and materials now load with `hozyShell=1` as intended; clean-slate still skips GLB furniture only via the existing post-shell branch unless `shipImports=1` or `heroImports=…`.
- **Study door (bedroom)**: procedural door geometry is always built and no longer hidden when the Hozy shell is on, so the back wall always shows a door slab for travel affordance.
- **Review URL**: README default query adds `shipImports=1` and bumps `assetRev` to `cleanroom-92` so hero review matches shipped furniture.

### `cleanroom-82` changes

- **Study**: `studyDoorUnlocked()` returned true when `?dev=1` (now **localhost-only** for friends builds); brighter ambient/hemisphere/background, soft directional fill, higher `toneMappingExposure`.
- **Bedroom lighting**: stronger hemi/amb/sun/back/ceil defaults; higher `envMapIntensity` on `room_shell` floor/wall/trim; all furniture GLBs tagged `trellis-vertex-color` with `applyTrellisVertexColorReadability()` after maps; skip slot-mismatch warnings for those manifests.
- **Furniture**: `FURNITURE_MODEL_TRANSFORMS` gains `rotation` + `scale` per id; `HOZY_PLACEMENT` lists every furniture id; candle anchors lowered slightly on nightstand/dresser/bookshelf.
- **Back portrait**: always built; never hidden/removed by `applyWallDecorReviewPolicy`; **Wall art** pill button label.
- **Chandelier**: `applyChandelierStyle` drives `ceilL` intensity by tier (shop `roomStyle` entries were already correct).

### `cleanroom-81` changes

- **Spell TTS**: `tools/bake_dolch_tts.py` bakes Dolch words to `threejs/assets/reading/audio/dolch/` (ElevenLabs `output_format` `mp3_22050_32`); `study.html` `sayWord()` uses `G.reading.ttsBackend` (`cached` / `webspeech` / `off`) with a five-step slowdown on the 🔊 control; gear menu adds TTS pills in `index.html`.
- **Lexicon audit**: `tools/audit_reading_passages.py` + `textstat` → `tools/reading_audit_report.md` / `reading_audit.json`; `generate_reading_passages.py --regen-from-audit` replaces passages flagged `regen` (non-featured only).
- **Hozy orientation**: `tools/inspect_hozy_glbs.py`, `HOZY_PLACEMENT` in `room_contracts.js`, `applyHozyAdapter()` in `room_assets.js`.
- **Trellis contract**: `materialContract: 'trellis-vertex-color'` on `furniture_plant` and `decor_moon_cactus` manifests — skips UV-only `[hozy-contract]` noise for vertex-colour TRELLIS meshes.
- **Rug style path**: `applyRugStyle` null-safe `refs.edgeMat` / `refs.topMat` when procedural rug refs are absent.
- **Whisper**: documented curl smoke check in `tools/trellis_install_log.md`.

### `cleanroom-80` changes
- **TRELLIS GLB integration**: 35 SDXL+TRELLIS-generated GLBs (12 stuffies, 8
  furniture, 5 hozy decor, 10 cosmetics) are now consumed by the runtime via
  a hybrid adapter. `tools/decimate_trellis_meshes.py` decimates everything
  to ≤100k vertices while preserving vertex colours via cKDTree NN lookup;
  `tools/slice_trellis_meshes.py` slices the 10 sliceable stuffies into
  named `head`/`body`/`lArm`/`rArm` meshes for the existing per-bone code
  path; `applyTrellisAdapter()` auto-scales un-sliced meshes (caterpillar,
  frog), drops feet to y=0, and synthesises a `headAnchor` for cosmetic
  attachment. `applyStuffieMaterialManifest` now has a vertex-colour branch
  for TRELLIS meshes.
- **Reading system (Phases 2–4)**: a complete K–5 reading loop tied to the
  Moonlit Study writing desk. State lives in `G.reading`
  (`activitiesByGrade`, `cosmeticsUnlocked`, `stuffiesUnlocked`,
  `apiBackend`, `micEnabled`); content is hardcoded Dolch JSON (5 lists)
  plus 54 Qwen3-4B-generated passages with comprehension MCQs plus 6
  hand-authored Penelope/Floyd/Elenor featured stories. The overlay in
  `study.html` runs four activities (flash, read, comp, spell); each adds
  25% progress toward the grade's stuffie/cosmetic reward. The mic
  `recognise()` shim supports WebSpeech, local Whisper
  (`tools/whisper_service.py` on `:8011`), and typed input. 7 milestones
  fire as activities complete (`reading_initiation` → 50 CP; `reading_grade_K..5_complete` → 100/200/300/500/750/1000 CP); 6 reading-tier cosmetics
  in the shop (tiny_crown / glasses_round / flower_crown / backpack_exp /
  rainbow_ribbon / glow_trail) are gated behind their grade's completion.
- **Save key unification**: `study.html` now reads/writes `pen_v3_s<slot>`
  via the same `pen_active_slot` indirection used by `index.html`, so
  reading milestones earned in the study propagate back to the bedroom.

### `cleanroom-65` changes
- **Face detail mesh baked-map fix**: face-detail meshes (`eye`, `blush`, `smile`, `nose`,
  `bow`, `horn`, `mane`) now skip the body's baked spatial maps in
  `applyStuffieMaterialManifest`. Body AO/normal/roughness maps were projected through the
  body's UV space onto tiny unrelated meshes, causing patches and making the Smile
  `Cube.106` render as a dark rectangle (the "bounding box" appearance on the face). Face
  features now retain clean Blender colours with just roughness/sheen tweaks.
- **Stuffie edit hit cylinder tightened**: radius `0.55 → 0.30`, height `1.4 → 0.85` to
  better match stuffie world footprint (~0.25m radius, ~0.65m tall at preSc*baseS≈0.40).
  Grabbing in edit mode now feels closer to the actual model rather than a large cylinder.
- **Hozy rug style response**: `applyRugStyle` now handles the GLB furniture rug case
  (no `styleRefs`) by traversing to the `RugBody` mesh and swapping its map to
  `rugTextureForStyle(styleId)`. Rug style changes in the shop now update the imported rug too.
- **Rug fringe baked maps skip**: `applyBakedMaps` in `room_assets.js` skips meshes whose
  names start with `fringe` — fringe cylinder UV layouts are incompatible with the rug body's
  baked maps and were causing darkened / patchy fringe appearance.

### `cleanroom-64` changes
- **Stuffie face-floating root-cause fix**: GLB inspection confirmed all six stuffie models export
  face-part children (`EyePatch`, `Nose`, `MuzzlePatch`, `Blush`, `Smile`, species extras) with
  their **Blender world-space translations stored as head-local coords** — a Blender
  "parent-without-keep-transform" export artifact. Runtime fix in the GLB load callback subtracts
  `head.position` (head node's BearRoot-local offset ≈ `[0, 0.70, 0]`) from every mesh child of
  the head node, converting back to correct head-local space.
- **Head-node name matching for all stuffies**: GLB traversal previously used exact `name==='head'`
  which only matched bear; other stuffies use `head.001`–`head.005`. Changed to strip `.NNN`
  suffix before comparison so `lArm`, `rArm`, `tail`, `lWing`, `rWing` are also correctly wired
  for every stuffie.
- **Material manifest face-part tokens**: added `belly`, `muzzle`, `horn` tokens to `MATERIAL_MANIFESTS`
  for each stuffie so MuzzlePatch and BellyPatch participate in the plush atlas pass alongside body
  and head.
- **Room GLB sanity hook**: `checkRoomGlbSanity` in `room_assets.js` runs after every furniture and
  shell GLB load, warning in console when any mesh has local-position magnitude > 5 units (the same
  export-artifact signature as the stuffie face bug). Gated on the existing `warnedContracts` set so
  repeat warnings are suppressed.

### Phase 7 gate status (as of cleanroom-64)
- Stuffie face floating: **FIXED** (runtime position correction)
- Stuffie cosmetic fit (crown/hat dragon/unicorn): **PASS** (cleanroom-55/63)
- Bedroom visual (wallpaper, rug, chandelier, floor): **PASS** (cleanroom-56/63)
- Room shop grouped tabs + equipped state: **PASS** (cleanroom-63)
- Objective / travel chips: **PASS** (cleanroom-63)
- Base furniture polish (bookshelf, dresser, desk, chair, nightstand, plant): **DONE** (cleanroom-64)
- Study loop (gather → distill → return): *needs live playtest* — **PENDING**
- Save/load smoke: *needs live playtest* — **PENDING**

### `cleanroom-63` changes
- **Material hero pass (base + contracts)**: procedural `WD` / `PDW` / `PBW` / `QT` now set
  `envMapIntensity` for slightly richer highlights; floor plank repeat and roughness tuned; wall
  wallpaper materials use modest `envMapIntensity` with slightly lower roughness for calmer
  plaster read; `ceilL` fill nudged up for clearer ceiling jewelry.
- **Chandelier contact shadows**: non-flame, non-transparent standard/physical meshes on the
  chandelier group now `castShadow=true` so brass reads against the ceiling without lighting
  hacks.
- **Shop / HUD polish**: room-shop equipped badge is larger and higher-contrast; objective title
  bumped one step; travel chip padding/contrast increased; decor sections show a compact
  “equipped” summary (`N hero decor`).
- **Stuffie fit**: dragon/unicorn crown and hat offsets tightened slightly after validation pass.
- **Study readability**: moonbeam cylinder stack and floor pool default opacities raised; pool pulse
  baseline lifted; workbench under-glow animation now centers on `.10` with a slightly wider pulse
  (matches hero-pass target).
- **Strict ship-import gate (optional)**: `HOZY_SHIP_APPROVED_FURNITURE_IDS` in
  `hozy_asset_manifest.js` — when non-empty and `shipImports=1`, only listed furniture ids swap
  to GLB; empty set preserves previous “load all shipped GLBs” behavior.

### `cleanroom-56` changes
- **Directional shadow enabled**: `sun.castShadow=true`; shadow radius tightened to `6`, bias
  adjusted to `-0.0008` / normalBias `0.020`. Furniture now casts proper floor shadows from the
  window direction, significantly lifting the hero frame quality.
- **Rug initialization fix**: rug IIFE was loading `rug_medallion.png` on first render instead of
  the default starter woven skin. Edge/top material colors now match `starter_woven` defaults so
  `applyRoomStyles` has no visible flash to correct.
- **Desk lamp**: added arm + shade geometry and a `PointLight(0xFFD090, .55, 3.2)` at desk
  position. Also added open-book page overlay and a second desk item for visual density.
- **Plain ceiling style**: `applyCeilingLightStyle` now hides the entire fairy light rig in plain
  mode (`rig.visible=false`) and zeros point light intensities. Ceiling light comes from the
  `ceilL` fill point alone — no stray dot grid visible at the "no decoration" tier.

### `cleanroom-55` changes
- **Crown/hat double-application bug fixed**: removed embedded fit y/z from child element
  positions in `buildCosmeticAccessories`; all per-species fit offsets now halved and applied
  solely via `applyGroupFit`. Crown/hat no longer float above tall-head species (dragon, unicorn).
- **Bedroom floor**: warmer honey color `0xCBA882` (was pale `0xF1DFCF`), stronger grain contrast.
- **Ceiling emissive**: reduced from `0.12` to `0.06` — stops artificial self-glow.
- **Wallpaper tiling**: changed from `(6.0, 1.18)` to `(4.5, 1.8)` — near-square cells,
  medallion/floral prints no longer vertically stretched.
- **Wainscoting**: brighter ivory panel, richer caramel chair rail `0xC8A278`.
- **Wall tint**: per-wall warm ivory tints give slight depth between back and side walls.
- **Hemisphere**: ground component raised `0x9A7252` to lift floor/furniture illumination.
- **Study moonbeam**: inner beam opacity raised, floor pool brighter, skylight more opaque.
- **Study workbench glow**: `.06 → .10` base opacity; pulse amplitude increased.
- **Study cursor feedback**: `mousemove` raycaster now sets `cursor:pointer` over
  interactable objects (moonbeam, workbench, globe, fountain, arch).

## Current implementation model

- Live review environment: `http://127.0.0.1:8010`
- Shipping-safe path: clean-slate base room
- Promotion path: explicit `shipImports=1`
- Shared progression state:
  - `G.roomStyles`
  - `G.wallpaperStyle`
  - `G.progression`
  - `G.study`

## Phase 1: Bedroom hero room

- Finish shell treatment:
  - walls
  - trim
  - wainscot
  - ceiling
  - beams
  - floor
- Keep the clean-slate base path artifact-free:
  - no right-wall slab/window ghost
  - no left-wall shelf/protrusion
  - no mixed imported/base accidental state
- Promote imported shell only after camera review passes.

## Phase 2: Hero furniture set

- Bed tier ladder:
  - basic
  - cozy
  - canopy
  - royal
  - princess
- Rug system:
  - starter woven
  - rose medallion
  - velvet oval
  - pearl lattice
  - princess parlor
- Base furniture still needs final polish on:
  - bookshelf
  - dresser
  - desk
  - desk chair
  - nightstand
  - plant
- Imported promotion order:
  1. shell
  2. rug
  3. bed tiers
  4. dresser and bookshelf
  5. desk, chair, nightstand, plant
  6. chandelier / ceiling-light geometry

## Phase 3: Room styles and upgrades

- Finalize shipping room categories:
  - Walls
  - Rugs
  - Beds
  - Ceiling Lights
  - Chandeliers
  - Decor
  - Room Utility
- Keep buy/equip/save/reload behavior stable.
- Retire or hide old room upgrades that degrade the hero frame.

## Phase 4: Stuffie safety pass

- Treat floating or scary cosmetics as blockers.
- Use:
  - measured bounds
  - attachment-class logic
  - per-stuffie overrides
  - per-stuffie suppression when needed
- Validate:
  - bow
  - crown
  - hat
  - flower crown
  - glasses
  - scarf
  - cape
  - backpack

## Phase 5: Progression and system integration

- Keep the milestone spine:
  - First Cozy Setup
  - Personal Touches
  - Royal Bedroom
  - Moonlit Study Key Gate
  - Study Initiation
- Room style quality must affect `vibe`.
- Approved decor must contribute to progression.
- Bedroom door remains the canonical study travel trigger.

## Phase 6: Level 2 Moonlit Study

- Required loop:
  - travel from bedroom
  - gather Moondew
  - distill Moondew
  - side interactions
  - milestone reward
  - return to bedroom
- Study must stay synchronized with bedroom progression and save state.

## Phase 7: Final review gates

- Bedroom visual pass:
  - calm wallpaper tiling
  - readable rug skins
  - coherent shell
  - no artifacts
- Stuffie safety pass:
  - no floating cosmetics
  - no broken child-unfriendly presentation
- UI pass:
  - grouped room shop
  - visible equipped state
  - compact objective/travel chips
- Study pass:
  - readable lighting
  - intentional interaction emphasis

### Friends / first live build checklist (private testers)

Use a URL **without** relying on `?dev=1` for study access (`studyDoorUnlocked` is milestone + `moonlit_study_key` only off localhost).

- [ ] Cold load `index.html` with intended ship query (`hozy`, `hozyShell`, `shipImports` for clean-slate + GLB furniture, `layoutPreset`, `lightMode`, matching `assetRev`).
- [ ] Save slot round-trip: refresh, confirm furniture / progression / reading state.
- [ ] Room shop: buy or equip one item, return to room, visual sanity.
- [ ] Bedroom → study travel (with key / gate completed), then reading hub: flash, read (mic + **Listen (cached)** when `ttsBackend` is `cached`), comp, spell with **cached** spell TTS (`sayWord`).
- [ ] Return to bedroom; optional `?hozyDebug=1` once for console contract warnings.

### Cached TTS maintenance

- **Dolch (spell activity):** `python3 tools/bake_dolch_tts.py` → `threejs/assets/reading/audio/dolch/`.
- **Passages (Read activity):** `python3 tools/bake_reading_passage_tts.py` → `threejs/assets/reading/audio/passages/`.
- Prerequisites and voice rotation notes: [`README.md`](../README.md) (Regenerate cached ElevenLabs audio).

## Addendum

- Furniture collision pass is now on the permissive shipping model:
  - wide legal zones
  - wall penetration blocked
  - inter-furniture overlap mostly allowed
  - rug non-blocking
  - 15-degree rotation support on all furniture
- Remaining collision follow-up is limited to:
  - optional tighter overlap tuning for specific furniture pairs
  - final save/load auto-repair sweep on heavily edited legacy layouts
