# Penelope Game — Asset Integration & Reading System Plan

**Status as of session end:**
- ✅ TRELLIS pipeline operational on RTX 5090 (commit `4cafd2c`)
- ✅ All 35 GLBs generated (commits `394fa53`, `da5dbf4`, `7b02a90`, `9c81429`)
- ❌ Game runtime does NOT yet use the new TRELLIS GLBs
- ❌ Reading progression system does NOT yet exist
- ❌ Cosmetic gating, grade unlocks, and Web Speech reading activities are not implemented
- ⚠️ In-flight uncommitted changes in `threejs/index.html` and `threejs/js/room_contracts.js` from the procedural reading stuffie hook work

---

## The Critical Problem

The TRELLIS-generated GLBs are **runtime-incompatible** with the existing game code:

| Current Code Expects | TRELLIS GLB Provides |
|---|---|
| Named nodes: `head`, `lArm`, `rArm`, `tail`, `lWing`, `rWing` | Single unnamed mesh |
| Per-species `footLocal` constant in `STUFFIE_MODEL_SETTINGS` | Mesh centered at variable Y |
| `MATERIAL_MANIFESTS` plush_*.png textures applied by node-name match | Vertex colours baked in, no separate texture |
| Cosmetic attachment via `Object.getObjectByName('head')` | No head bone exists |
| Per-mesh face-detail children (eyes, nose, blush) of `head` node | All faces in single mesh |
| Animation: per-bone wobble (`m.userData.head.rotation.y = ...`) | No bones to rotate |

If we swap the GLBs in without code changes, **all 12 stuffies will be invisible or broken**.

---

## Phase 1 — TRELLIS GLB Adapter Layer (priority 1)

**Goal:** Make the new GLBs render correctly in-game with bbox-derived positioning, while keeping the old GLB code path as a fallback for any future hand-authored assets.

### Phase 1a — Asset detection and bbox-driven placement

In [`threejs/index.html`](threejs/index.html) GLB load callback (around line 3596):

```js
function isTrellisGlb(root) {
  // TRELLIS GLBs have a single mesh and no named bone hierarchy
  let meshCount = 0, hasNamedBone = false;
  root.traverse(o => {
    if (o.isMesh) meshCount++;
    if (o.name === 'head' || o.name === 'lArm') hasNamedBone = true;
  });
  return meshCount === 1 && !hasNamedBone;
}

function applyTrellisAdapter(root, m, id) {
  // Compute bounding box in root-local space
  const bbox = new THREE.Box3().setFromObject(root);
  const size = bbox.getSize(new THREE.Vector3());
  const center = bbox.getCenter(new THREE.Vector3());

  // Auto-scale to ~1 m tall (TRELLIS produces variable scales)
  const targetH = 1.0;
  const scale = targetH / Math.max(size.y, 0.01);
  root.scale.setScalar(scale);

  // Position so feet sit at y=0 (root-local)
  root.position.y = -bbox.min.y * scale;

  // Synthesize a "head" anchor at upper sphere of bbox for cosmetics
  const headAnchor = new THREE.Object3D();
  headAnchor.position.set(0, size.y * scale * 0.85, 0);
  m.add(headAnchor);
  m.userData.head = headAnchor;
  m.userData.isTrellis = true;
  m.userData.bboxSize = size.clone().multiplyScalar(scale);
}
```

Updated load loop:
```js
_gltfLoader.load(`models/${id}.glb`, (gltf) => {
  const root = gltf.scene;
  m.add(root);
  if (isTrellisGlb(root)) {
    applyTrellisAdapter(root, m, id);
  } else {
    // existing per-species preScale + named bone wiring path
    const preSc = STUFFIE_MODEL_SETTINGS[id].preScale;
    root.scale.setScalar(preSc);
    // ... existing head/arm/tail wiring code
  }
  applyStuffieMaterialManifest(root, id);
  // ... rest of existing callback
});
```

### Phase 1b — Animation system fallback

The existing per-bone wobble (`ud.head.rotation.y = ...`) becomes a no-op for TRELLIS meshes (no bones). Animation reduces to:
- Idle floating (Y-bob) — already works on the root group
- Sway rotation — already on the root group
- Breathe scale — already on the root group
- The "click hop" / "spin" animations — already root-level

The **per-limb articulation** is lost on TRELLIS meshes (no head tilt, arm swing, ear wiggle). This is acceptable for v1 — the meshes are organic and the root-level wobble is enough to feel alive.

### Phase 1c — Material handling

Vertex-coloured TRELLIS meshes don't need `MATERIAL_MANIFESTS` textures. In `applyStuffieMaterialManifest`, skip the `mat.map = plushMap` step when `mat.vertexColors === THREE.VertexColors` or when `obj.geometry.attributes.color` exists:

```js
if (obj.geometry?.attributes?.color) {
  // TRELLIS vertex-coloured mesh — keep colours, just tune material props
  mat.vertexColors = true;
  mat.color.set(0xFFFFFF);
} else if (matchesPlush) {
  mat.map = plushMap;
  mat.color.set(0xFFFFFF);
}
```

Other props (sheen, roughness, envMapIntensity) still apply.

### Phase 1d — Cosmetic attachment for TRELLIS heads

`buildCosmeticAccessories` reads `m.userData.head`. For TRELLIS meshes, this is the synthetic `headAnchor` from 1a. The cosmetic builders should still work — they attach to that anchor with offsets in `cs.bowX`, `cs.topY`, etc. Only adjustment needed: derive `cs` (cosmetic scale) from `m.userData.bboxSize` instead of from the head mesh geometry.

### Acceptance for Phase 1

- All 12 stuffies render visibly in the bedroom
- Each stuffie sits with feet on the floor (no floating, no buried)
- Bow / hat / crown cosmetics attach near the top of the head (within visual tolerance)
- Frame rate doesn't drop more than 5 fps from the new mesh complexity

**Estimated effort:** 1-2 sessions of focused gameplay code work.

---

## Phase 2 — Reading System Foundation (priority 2)

### Phase 2a — `G.reading` state object

In [`threejs/index.html`](threejs/index.html) `newG()`:
```js
G.reading = {
  gradeLevel: 'K',                   // K | 1 | 2 | 3 | 4 | 5
  xp: 0,
  streak: 0,
  lastActivityDate: null,
  dolchMastered: [],                 // word IDs
  passagesCompleted: [],             // passage IDs
  activitiesByGrade: {               // { K: {flash:0, read:0, comp:0, spell:0}, 1: {...}, ... }
    K: {flash:0, read:0, comp:0, spell:0},
    1: {flash:0, read:0, comp:0, spell:0},
    2: {flash:0, read:0, comp:0, spell:0},
    3: {flash:0, read:0, comp:0, spell:0},
    4: {flash:0, read:0, comp:0, spell:0},
    5: {flash:0, read:0, comp:0, spell:0},
  },
  cosmeticsUnlocked: [],             // cosmetic ids unlocked via reading
  stuffiesUnlocked: [],              // reading stuffie ids earned
  micEnabled: true,
  apiBackend: 'webspeech',           // webspeech | whisper | typed
};
```

`normalizeReading()` to safely upgrade older saves (similar to `normalizeStudyState`).

### Phase 2b — Reading data files

Generate offline (one-time, via Claude/GPT — we already have the LLM access in this conversation):

```
threejs/assets/reading/
├── dolch_pre_primer.json   (40 words, grade K)
├── dolch_primer.json       (52 words, grade K)
├── dolch_grade1.json       (41 words)
├── dolch_grade2.json       (46 words)
├── dolch_grade3.json       (41 words)
├── passages_K.json         (10 passages, ~200-300 lexile)
├── passages_1.json         (10 passages, ~300-450 lexile)
├── passages_2.json         (10 passages, ~450-600 lexile)
├── passages_3.json         (10 passages, ~600-750 lexile)
├── passages_4.json         (10 passages, ~750-900 lexile)
└── passages_5.json         (10 passages, ~900-1040 lexile)
```

JSON format defined in the previous plan. Comprehension Q&A is embedded inline in each passage object.

### Phase 2c — Grade progression structure

```js
const READING_GRADES = ['K', '1', '2', '3', '4', '5'];
const READING_GRADE_REWARDS = {
  K: { stuffie: 'owl',         cosmeticSet: ['tiny_crown',     'flash_K_badge', 'read_K_badge', 'spell_K_badge'] },
  1: { stuffie: 'caterpillar', cosmeticSet: ['glasses_round',  'flash_1_badge', 'read_1_badge', 'spell_1_badge'] },
  2: { stuffie: 'frog',        cosmeticSet: ['flower_crown',   'flash_2_badge', 'read_2_badge', 'spell_2_badge'] },
  3: { stuffie: 'rabbit',      cosmeticSet: ['backpack_exp',   'flash_3_badge', 'read_3_badge', 'spell_3_badge'] },
  4: { stuffie: 'deer',        cosmeticSet: ['rainbow_ribbon', 'flash_4_badge', 'read_4_badge', 'spell_4_badge'] },
  5: { stuffie: 'fennec',      cosmeticSet: ['glow_trail',     'flash_5_badge', 'read_5_badge', 'spell_5_badge'] },
};
// Each grade has 4 ACTIVITIES (flash, read, comp, spell). Completing each unlocks
// 1 cosmetic. Completing all 4 unlocks the grade's stuffie (the EPIC reward).
```

### Acceptance for Phase 2

- `G.reading` saves and loads correctly across sessions
- All reading data JSON files exist and parse
- `READING_GRADES` and `READING_GRADE_REWARDS` defined and exported

**Estimated effort:** 1 session.

---

## Phase 3 — Reading Activities UI (priority 3)

### Phase 3a — Reading panel in `study.html`

A full-screen overlay opened by clicking the writing desk in the study:

```html
<div id="readingOverlay" class="ov">
  <div class="ob readingPanel">
    <div class="readHeader">
      <span id="readGradeBadge">Grade K</span>
      <span id="readXpBar"><span id="readXpFill"></span></span>
      <button class="og" onclick="closeReading()">✕</button>
    </div>
    <div class="readActivities">
      <button class="readActivity" data-activity="flash">📚 Sight Words</button>
      <button class="readActivity" data-activity="read">📖 Read Aloud</button>
      <button class="readActivity" data-activity="comp">🤔 Comprehension</button>
      <button class="readActivity" data-activity="spell">🐝 Spelling Bee</button>
    </div>
    <div class="readGradeProgress">
      <!-- 4 cosmetic icons + 1 stuffie icon, lit when completed -->
    </div>
    <div id="readActivityArea"><!-- activity-specific UI --></div>
  </div>
</div>
```

### Phase 3b — Activity 1: Sight Word Flash Cards

- Show a Dolch word centred large
- "Tap to hear" button (uses `SpeechSynthesis` to pronounce)
- "I said it!" button records via `SpeechRecognition` (5 seconds)
- Compares spoken word against expected (case-insensitive, trim)
- Score: 10 XP per correct word, 10 words per session
- Completing 1 session unlocks the flash cosmetic for current grade

### Phase 3c — Activity 2: Read Aloud Passage

- Display passage text (one-screen-fit)
- "Start Reading" button starts `SpeechRecognition` with `continuous: true`
- Interim results highlight matched words in green
- WPM calculated from end time vs word count
- Score = WPM × accuracy_pct → XP scaled 30-80
- Completing unlocks the read cosmetic

### Phase 3d — Activity 3: Comprehension Quiz

- After read passage, present 3 multiple-choice Qs
- Tap-to-answer (no mic)
- 3/3 correct = unlock comp cosmetic, 60 XP
- 2/3 = 30 XP, 1/3 = 10 XP, 0 = retry option

### Phase 3e — Activity 4: Spelling Bee

- Show word for 2 seconds, then hide
- Player types or speaks letter-by-letter
- Per-letter accuracy
- 10 words per session, 15 XP per correct
- Completing unlocks the spell cosmetic

### Phase 3f — Web Speech API integration

```js
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const speech = new SR();
speech.lang = 'en-US';
speech.continuous = false;     // override per activity
speech.interimResults = true;
// fallback to typed input if SR is undefined (Firefox)
```

### Acceptance for Phase 3

- Click writing desk in study opens reading panel
- All 4 activities playable end-to-end at grade K
- XP increments correctly, persists in `G.reading.xp`
- Cosmetic unlock fires when an activity completes for the first time at a grade
- Stuffie unlock fires when all 4 activities done at a grade
- Settings panel can change grade level

**Estimated effort:** 2-3 sessions.

---

## Phase 4 — Cosmetic Gating & Shop Integration (priority 4)

### Phase 4a — `readingUnlock` flag in shop items

In `SHOP_ITEMS`:
```js
{ id: 'glasses_round', emoji:'👓', name:'Round Glasses', cost:140,
  bonus: { cosmetic:'glasses', vibe:3 },
  readingUnlock: { grade: '1', activity: 'flash' } },
```

In `renderShopItemCard()`:
```js
if (item.readingUnlock && !G.reading.cosmeticsUnlocked.includes(item.id)) {
  return `<div class="sitem locked">
    <div class="semoji">🔒</div>
    <div class="sname">${item.name}</div>
    <div class="sdesc">Unlock by completing ${item.readingUnlock.activity} at grade ${item.readingUnlock.grade}</div>
  </div>`;
}
```

### Phase 4b — Reading milestones in progression

Add to `MILESTONE_ORDER`:
```js
'reading_initiation',     // complete first reading activity
'reading_grade_K_complete',  // all 4 activities at K → owl unlocked
'reading_grade_1_complete',  // → caterpillar
'reading_grade_2_complete',  // → frog
'reading_grade_3_complete',  // → rabbit
'reading_grade_4_complete',  // → deer
'reading_grade_5_complete',  // → fennec, MASTER
```

### Phase 4c — Refresh on reading progress

`G.reading` mutations call `refreshCosmetics()` and `refreshS()` so newly-unlocked items appear immediately.

### Acceptance for Phase 4

- All 6 reading-stuffie shop entries show 🔒 with "Unlock by..." text initially
- Completing an activity at grade K unlocks the K-tier cosmetic in the shop
- Completing all 4 K activities unlocks owl in the room
- Same for grades 1-5 in sequence
- Milestones grant CP rewards as listed in `MILESTONE_DEFAULTS`

**Estimated effort:** 1 session.

---

## Phase 5 — Settings & Polish (priority 5)

### Phase 5a — Reading settings panel

Sub-panel of the gear ⚙ menu:
- Grade level: K / 1 / 2 / 3 / 4 / 5 (parent/teacher-set)
- Microphone: on/off (graceful fallback to typed)
- API backend: WebSpeech (default) / Whisper (if HF_TOKEN set) / Typed only

Persisted in `G.reading.gradeLevel`, `.micEnabled`, `.apiBackend`.

### Phase 5b — Cleanup & cleanroom-80 commit

- Update [`docs/hero-pass-production-plan.md`](docs/hero-pass-production-plan.md) with reading-system status
- Bump `HOZY_ASSET_REVISION` to `cleanroom-80`
- `node --check` on edited JS files
- Heavy save/load smoke test

### Acceptance for Phase 5

- Settings UI fully functional
- All cleanroom-80 changes committed
- Game starts cleanly on a fresh save
- Save → reload → reading state persists

**Estimated effort:** 1 session.

---

## Estimated Total

| Phase | Description | Sessions |
|---|---|---|
| 1 | TRELLIS GLB adapter (CRITICAL — game broken without this) | 1-2 |
| 2 | Reading state + data | 1 |
| 3 | Reading UI + Web Speech | 2-3 |
| 4 | Shop gating + milestones | 1 |
| 5 | Settings + commit | 1 |
| **Total** | | **6-8 sessions** |

---

## Recommended Execution Order

```mermaid
flowchart TD
  start[New session]
  p1a[Phase 1a: GLB adapter detection + bbox]
  p1b[Phase 1b: animation fallback]
  p1c[Phase 1c: vertex color material handling]
  p1d[Phase 1d: cosmetic anchor synthesis]
  test1[QA: all 12 stuffies render correctly]
  p2[Phase 2: G.reading state + data files]
  p3a[Phase 3a-b: reading overlay UI + flash cards]
  p3b[Phase 3c-d: read aloud + comprehension]
  p3c[Phase 3e-f: spelling + Web Speech]
  p4[Phase 4: shop gating]
  p5[Phase 5: settings + final commit]

  start --> p1a --> p1b --> p1c --> p1d --> test1
  test1 --> p2 --> p3a --> p3b --> p3c --> p4 --> p5
```

**Block 1 (MUST be first):** Phase 1 entirely — without it, the game is visually broken because the new GLBs don't render correctly with the old code path.

**Block 2:** Phases 2-5 can be done in order; each builds on the previous.

---

## Open Questions (for the next session)

1. **Animation regression on TRELLIS meshes** — single rigid mesh means no head/limb wobble. Acceptable for v1, or do we need to slice the mesh into parts in Blender post-process?
2. **Vertex-colour clarity** — TRELLIS meshes have ~300k+ vertices, which means ~1 MB of vertex colours per mesh. Heavy. Should we mesh-decimate to 50k verts post-TRELLIS to reduce file size + GPU load?
3. **Reading content authoring** — generate Dolch + passages JSON now via LLM in-chat, or in a one-off batch script the user runs? (Recommendation: batch script → committed JSON.)
4. **Microphone permissions** — do we need a parent-consent gate, or does the browser handle it?
5. **Whisper backend** — wire up as an optional power-user feature for higher accuracy, or skip for MVP?
