# Plan: Penelope Expansion V2 — The Moonlit Study + Cinematic Overhaul

## Visual North Star: Hozy + Stray (NOT Pokemon)

**Hozy (My Cozy Home):**
- Every surface feels tactile: knitted wool, worn wood grain, plush velvet
- Layered warm light — ambient fill + candle focal points + window bounce
- Translucent curtains blooming with backlight; floor-level warm mist
- Stuffies have WEIGHT and feel real in the space
- The room says "someone lives here lovingly"

**Stray:**
- High contrast: deep blacks with isolated pools of warm/cool light
- **STRONG RIM LIGHTING** on characters — colored edge glow separates them from backgrounds ← this is the single most important missing element
- Reflective floors catch every light source as color streaks
- Volumetric dust motes drift through light shafts
- Warm amber sources vs cool blue/teal ambient: temperature contrast = cinematic depth
- Animals feel small and ALIVE against elaborate, layered environments

**Combined for Penelope:** Cozy Hozy warmth in lived-in interiors, with Stray's dramatic contrast and character rim lighting. Every stuffie has a personal colored rim glow that makes them the hero of their corner.

---

## Phase 1: Cinematic Rim Lights (Current Room — DONE THIS SESSION)

The single biggest visual upgrade. Already implemented:
- `R.toneMappingExposure = 0.92` (up from 0.78 — richer, more saturated)
- Per-stuffie rim lights (PointLights behind+above each SPLACE position)

### Rim light color identity per stuffie:
| Stuffie | Rim Color | Personality |
|---------|-----------|-------------|
| Bear | `0xFF7020` warm campfire orange | Dependable, strong |
| Bunny | `0xFF60B8` cool pink | Playful, quick |
| Cat | `0x9030FF` deep violet | Mysterious, aloof |
| Fox | `0xFF3808` ember deep orange | Cunning, warm |
| Dragon | `0x10DDA0` teal-emerald | Ancient, powerful |
| Unicorn | `0xBB50FF` soft iris lavender | Ethereal, gentle |

Future stuffies (Phases 2+):
| Stuffie | Rim Color |
|---------|-----------|
| Moth | `0x90B0FF` pale moonbeam blue |
| Axolotl | `0x30FFD8` aqua |
| Capybara | `0xFFAA40` warm amber |
| Kirin | `0xFFCC30` deep gold |

---

## Phase 2: Four New Stuffies via Blender Headless

Add 4 new builder functions to `tools/generate_stuffies.py`, then run headless.

### Moth (`moth`)
**Personality:** Dreamy, ethereal, gentle reader  
**Colors:** Dusty lavender-grey body `0xB8A0C8`; cream-russet wings; glowing eye-spots `0xFF8820`  
**Parts:**
- `body`: small soft torso
- `head`: round, large gentle eyes, feathery antennae (fanning sphere chains)
- `lWing/rWing`: large upper wing pair — CIRCLE geometry (flat disc), each with painted eye-spot (orange outer ring, dark pupil, emissive)
- Lower wing pair joined to upper wing groups
- No separate arm parts — wings are arms
**Animation:** Wings flutter fast (rotation.z ±0.15 at 2.2× normal freq)  
**Halo:** Dusty lavender `0xC8A8FF`  
**SPLACE:** Front left of room, floor level, facing camera

### Axolotl (`axolotl`)
**Personality:** Bubbly, curious, water-lover  
**Colors:** Soft pink-salmon `0xFF9898`, lighter belly `0xFFCCBB`, bright magenta gills `0xFF3880`  
**Parts:**
- `body`: fat rounded torso + stubby limbs
- `head`: blunt, big innocent eyes, white sparkle highlights
- `tail`: long tapered cylinder, scale.z=0.5 for lateral flatten
- Gills: 3 pairs feathery branches from neck — cylinder + sphere-frills, emissive pink. All gills joined to `head`
**Halo:** Bubblegum pink `0xFF80AA`  
**SPLACE:** Front right, floor level, near window

### Capybara (`capybara`)
**Personality:** Serene, reliable, gentle giant. The anchor.  
**Colors:** Warm medium brown `0xA06840`, lighter muzzle `0xC08860`, dark wet nose  
**Parts:**
- `body`: CHONKY barrel sphere, scale (1.6, 0.9, 1.2)
- `head`: large blunt rectangle-ish, high-set ears (small spheres on skull crown), flat wide muzzle, tiny kind eyes
- `lArm/rArm`: four short stubby legs (front pair animated)
- Tiny tufted tail sphere
**Animation:** Very low floatA (0.004), slow gentle breathing  
**Halo:** Warm earth `0xC88040`  
**SPLACE:** Left side of room floor, cozy area near lava lamp/dresser side

### Kirin (`kirin`)
**Personality:** Majestic, ancient, ceremonial  
**Colors:** Jade-teal scales on legs `0x206850`, warm gold-cream body `0xE8C870`, iridescent mane  
**Parts:**
- `body`: elegant deer-like form
- `head`: deer head, two small branching horns (cylinder tree)
- `lArm/rArm`: front legs with jade scale box stamps
- `tail`: sphere chain with emissive gold tips `0xFFD040` (emissiveIntensity 0.8)
- Mane: sphere chain along neck/back, alternating gold/teal/white, emissive 0.3
- Flame hooves: 3-4 emissive orange-gold sphere clusters at each foot, pulse in render loop
**Animation:** High floatA (0.022); kirin-specific flame intensity pulse in render loop  
**Halo:** Iridescent teal-gold `0x60E8C0`  
**SPLACE:** Center back area, slightly elevated — ceremonial presence facing camera

### New SPLACE entries:
```javascript
moth:    [ -1.8,  0.706,  1.2,  0.2 ],  // front left
axolotl: [  2.2,  0.706,  1.6, -0.3 ],  // front right near window  
capybara:[ -2.8,  0.706, -1.0, -0.1 ],  // floor mid-left
kirin:   [  0.2,  0.706, -2.2,  0.0 ],  // center back
```

### New surfY entries (contact shadow height):
```javascript
moth:0.006, axolotl:0.006, capybara:0.006, kirin:0.006
```

---

## Phase 3: Multiple Expedition Slots

### Data Model Migration
```javascript
// OLD: G.exp = {id, started, duration, zone}
// NEW: G.exps = [{id, started, duration, zone}]
//      G.cooldowns = {bear: timestampMs, ...}  // rest period end time

function maxExpSlots() {
  if (G.shopItems?.includes('adventure_pack')) return 3;
  if (G.shopItems?.includes('expedition_satchel')) return 2;
  return 1;
}
```

Migration shim: on load, if `G.exp` exists (old format), convert to `G.exps = [G.exp]`.

### Rest Mechanic
After stuffie returns: 20-minute cooldown before next expedition.
- Stuffie still visible in room but head drops slowly, breathing slows (sleeping pose)
- `G.cooldowns[id] = Date.now() + cooldownMs`
- Per-stuffie cooldown times: dragon 12min, moth 15min, bear 20min, capybara 30min, others 20min
- Skip with "Cozy Cushion" consumable (200 ✨, one-time use per stuffie)

### Synergy Bonuses (requires Enchanted Tome study upgrade)
| Combo | Bonus | Why |
|-------|-------|-----|
| Bear + Bunny | +25% speed | Brave & Swift |
| Fox + Cat | +30% loot quality | Cunning Pair |
| Dragon + Kirin | +35% rare chance | Ancient Fire |
| Unicorn + Axolotl | 0 cooldown on return | Healing Waters |
| Moth + Dragon | Unlock Night zones | Night Wings |
| Capybara + any 2 | All slots finish together | Anchor |

### UI Changes
Multi-slot expedition panel:
```
┌──────────────────────────────────┐
│ 🧸 Bear          ── 12:34        │
│ 🦊 Fox           ── 08:11        │  ← 2nd slot (Expedition Satchel)
│ 🔒 Slot 3: Get Adventure Pack    │  ← upgrades in-place
│ SYNERGY: Cunning Pair +30% loot  │
└──────────────────────────────────┘
```

---

## Phase 4: New Cosmetics (5 items)

All pure Three.js geometry added in `buildCosmeticAccessories()`.

### Scarf (`scarf_knit`) — 180 ✨
Wrapped cylinder at neck, slightly overlapping, ribbed canvas texture.
```javascript
// Per-stuffie scarf colors
const SCARF_COLS = {
  bear:0xCC2020, bunny:0xFF80A0, cat:0x8030C0, fox:0xE05010,
  dragon:0x20A060, unicorn:0xC080FF, moth:0xF0E8D8, axolotl:0x20C8C0,
  capybara:0xD0A060, kirin:0xE8C830
};
// Build: cyl at neck y, radius slightly larger than body, height 0.10
// Small tassels at front (-z): tiny cylinder + sphere at each end
```

### Round Glasses (`glasses_round`) — 140 ✨
Two `TorusGeometry(0.040, 0.006, 8, 20)` rings at eye level + thin box bridge + translucent glass planes.
```javascript
// Offset from head-local origin (neck joint y=0, eye level ~y=0.35):
const eyeY = 0.35, eyeSpacing = 0.072;
// Left ring at (-eyeSpacing, eyeY, frameDepth)
// Right ring at (+eyeSpacing, eyeY, frameDepth)
// Bridge: tiny box connecting rings
// Glass: CircleGeometry(0.036, 12) with transparent blue tint material inside each ring
```

### Star Cape (`cape_star`) — 220 ✨
Two `PlaneGeometry(0.30, 0.50)` panels behind character, canvas star texture (deep navy + random star dots).
```javascript
// Left panel at (-0.08, topY-0.10, -0.06), rotated inward ~15°
// Right panel at (+0.08, topY-0.10, -0.06), rotated inward ~-15°
// Shoulder clasp: small gold sphere at (0, topY-0.02, -0.02)
// Canvas texture: #0A0820 background + 80 random white dots of varying brightness
```

### Flower Crown (`flower_crown`) — 160 ✨
Ring of 10 flower clusters around head, each: sphere center + 5 petal circles.
```javascript
// Radius around head = headRadius (0.22-0.25 depending on stuffie)
// 10 evenly spaced flowers: angle = i/10 * Math.PI * 2
// Each flower: main sphere (r=0.018, color varies) + 5 petal discs rotated around stem
// Crown sits at y = topY - 0.08 (just below ear tops)
// Alternating flower colors from palette: [0xFF6888, 0xFFCC44, 0x88DDFF, 0xFF88DD, 0xAAFF88]
```

### Expedition Backpack (`backpack_exp`) — 280 ✨
Tiny pack on character's back, visible in room even when not on expedition (shows readiness).
```javascript
// Main pack: box (0.12, 0.14, 0.06) at (0, topY-0.22, -0.08)
// Straps: two thin cylinders on shoulders
// Top roll: small cylinder lying horizontally on top
// Front badge: tiny circle plane with expedition zone icon (emissive, changes based on G.exps?)
// Pack color: warm tan canvas 0xD4A850, straps dark brown 0x4A2808
```

---

## Phase 5: The Moonlit Study Room

### File: `threejs/study.html`
Identical boilerplate (importmap, THREE version, same helper functions).
Different: camera position, room geometry, lighting, furniture, all 10 stuffie SPLACEs.

### Color Palette
- Walls: Deep charcoal stone `0x14161E` with blue-grey tint
- Floor: Polished near-black stone `metalness:0.35, roughness:0.25, color:0x0E1018` — reflects all lights beautifully
- Wood: Dark espresso `0x1E0E08`
- Metal: Oxidized copper-bronze `0x8B5E3C`, metalness 0.80
- Fabric: Deep burgundy velvet `0x6A1828`
- Accent: Warm gold `0xC8A020`

### Camera
```javascript
camera.position.set(0, 2.8, 9.0);
camera.lookAt(0, 1.6, -1.5);
```

### Architecture
- Floor: `PlaneGeometry(12, 11)` — slightly larger than bedroom
- Back wall: z=-5.0
- Left/right walls: x=±6.0
- Ceiling: y=4.8 — higher than bedroom, more imposing
- Skylight: circular opening in ceiling at center, canvas texture (moon + stars)

### THE HERO EFFECT: Moonbeam
The most important feature. Stacked translucent additive cylinders from skylight to floor.
```javascript
// 5 nested cylinders, each slightly wider + lower opacity = soft volumetric edge
[{r:0.60,op:0.048},{r:0.80,op:0.040},{r:1.00,op:0.032},{r:1.25,op:0.022},{r:1.55,op:0.014}]
.forEach(({r,op})=>{
  const beam = new THREE.Mesh(
    new THREE.CylinderGeometry(r*0.7, r, 5.2, 24, 1, true),
    new THREE.MeshBasicMaterial({color:0xC0CCFF,transparent:true,opacity:op,
      side:THREE.DoubleSide,depthWrite:false,blending:THREE.AdditiveBlending})
  );
  beam.position.set(0, 2.4, -2.2);
  scene.add(beam);
});
// Floor pool — soft radial glow
// Moon point light: new THREE.PointLight(0x7080FF, 2.0, 7) at (0, 3.6, -2.2)
// Dust motes: THREE.Points, ~120 particles drifting slowly through beam volume
// Render loop: beams[i].material.opacity = base + Math.sin(t*0.0006)*0.008 (breathing)
```

### All Light Sources
```javascript
scene.background = new THREE.Color(0x080A12);  // deep night
scene.fog = new THREE.Fog(0x080A12, 10, 24);   // linear, starts past back wall

// Low ambient — MUCH darker than bedroom. This is the crucial contrast.
new THREE.AmbientLight(0x202840, 0.22);   // cold blue-grey ambient
new THREE.HemisphereLight(0x303860, 0x1A1008, 0.30);  // cold sky / warm ground

// Moonbeam point light (the brightest cool source)
new THREE.PointLight(0x7080FF, 2.2, 7).position.set(0, 3.6, -2.2);

// Fireplace (left wall) — warm anchor
new THREE.PointLight(0xFF6018, 2.8, 10).position.set(-4.0, 1.2, -1.0);

// Potion rack (6 flasks, each unique color)
[0xFF2020, 0x2060FF, 0x20FF60, 0xA020FF, 0xFF8020, 0x20FFD8]
  .forEach((col, i) => {
    const fl = new THREE.PointLight(col, 0.55, 2.2);
    fl.position.set(-3.8 + i*0.38, 1.6, -3.2);  // along workbench
    scene.add(fl);
  });

// Desk reading lamp
new THREE.PointLight(0xFFCC60, 1.4, 4).position.set(2.5, 1.8, -3.5);

// Crystal sconces (3, on walls)
// Back wall sconces at x=-2, 0, +2, y=2.5, z=-4.8
// Each: new THREE.PointLight(0x80B0FF, 0.6, 3)

// Candelabra (writing desk area)
new THREE.PointLight(0xFFE880, 1.0, 4).position.set(2.0, 2.2, -3.8);
```

### Per-stuffie Rim Lights (study version — recolored for study atmosphere)
Same pattern as bedroom but rim positions adjusted for new SPLACE values.

### Furniture

**Floor-to-ceiling bookshelves (3 walls):**
Build with same `box()+sph()` pattern as bedroom bookshelf but 3× taller, darker wood, more books.
Back wall: 2 bookshelf units flanking center moonbeam area.
Left wall: 1 tall unit (floor to 4.2m).
All filled with dark-spined books + small trinkets between rows.

**Alchemical Workbench (`buildAlchWorkbench()`):**
Dark wood table, 6 potion flasks (sphere atop cylinder, each different color emissive), rack (cylinder rods), mortar + pestle, open grimoire.

**Chaise Lounge (`buildChaise()`):**
Long curved form, deep burgundy velvet, high one-sided back, 3 sphere puff cushions.

**Writing Desk (`buildWritingDesk()`):**
Heavy dark wood, open tome (PlaneGeometry, canvas-drawn page with arcane symbols), quill (thin tapering cone), inkwell.

**Celestial Globe (`buildGlobe()`):**
Large `SphereGeometry(0.35, 32, 24)` with canvas world map texture. Brass arm stand.
Slow rotation in render loop.

**Telescope (`buildTelescope()`):**
Long narrow cylinder (the tube), wider eyepiece, smaller lens end, tripod (3 thin cylinders). Aimed at skylight.

**Stone Fountain/Basin (`buildFountain()`):**
Low stone circle basin, still dark water plane (`metalness:0.8, roughness:0.02, color:0x101820`) — reflects moonbeam and potion lights as beautiful color streaks.

**Armchair (for Bear):**
High-backed, deep burgundy, two wide armrests, 3 cushion puffs on seat.

**Large Floor Cushion (for Capybara):**
`CircleGeometry(0.55, 24)` disk, thick sides, deep burgundy velvet.

### Stuffie Placements (study):
```javascript
const SPLACE = {
  bear:    [-4.0, 1.10, -1.0,  0.8 ],  // armchair by fireplace
  bunny:   [-0.5, 3.55,-4.80,  0.0 ],  // bookshelf crown, back wall
  cat:     [ 0.8, 1.10, -0.8, -0.4 ],  // chaise lounge
  fox:     [-3.5, 1.56, -3.2, -1.0 ],  // on workbench table
  dragon:  [ 2.0, 1.62, -3.5,  0.3 ],  // writing desk
  unicorn: [ 0.0, 0.706,-2.2,  0.0 ],  // moonbeam center floor
  moth:    [ 0.0, 2.40, -2.2,  0.0 ],  // elevated in moonbeam (floating)
  axolotl: [ 1.5, 0.706, 0.2, -0.5 ],  // near fountain
  capybara:[-3.5, 0.706, 0.2,  0.6 ],  // floor cushion by fireplace
  kirin:   [ 0.5, 0.706,-1.5,  0.0 ],  // moonbeam area, facing camera
};
```

---

## Phase 6: Room Navigation

```javascript
// Bedroom — door click:
function travelToStudy() {
  document.getElementById('overlay').style.transition = 'opacity 0.7s ease';
  document.getElementById('overlay').style.opacity = '1';
  setTimeout(() => window.location.href = 'study.html', 750);
}

// study.html — arch click:
function returnToBedroom() {
  // same pattern → 'index.html'
}
```

Fade overlay: `<div id="overlay" style="position:fixed;inset:0;background:#000;opacity:0;pointer-events:none;z-index:9999;transition:opacity 0.7s"></div>`

Shared G state: both pages read/write same `localStorage` key.

Stuffie split (upgradeable):
- Default: all stuffies appear in BOTH rooms (game shows in active room)
- "Study Residence" upgrade per stuffie (150 ✨ each): moves that stuffie to study permanently

---

## Phase 7: Expanded Upgrade Economy

### New Currency: Stardust ✦
Earned ONLY from expeditions. Separates room-cozy grind from expedition content.

### Bedroom Additions:
| Item | Cost | Type |
|------|------|------|
| Expedition Satchel | 800 ✨ | Unlock 2nd slot |
| Adventure Pack | 2500 ✨ | Unlock 3rd slot |
| Moonlit Study Key | 1200 ✨ | Unlock Study room |
| Cozy Cushion (×3) | 200 ✨ | Skip stuffie rest (consumable) |

### Study Upgrades (paid in Stardust ✦):
| Item | Cost | Effect |
|------|------|--------|
| Potion Rack | 60 ✦ | Workbench lit, +15% loot |
| Star Charts | 120 ✦ | Preview expedition zones |
| Enchanted Tome | 200 ✦ | Activate synergy bonuses |
| Moonbeam Crystal | 300 ✦ | Intensify moonbeam, +10% moth/kirin exp |
| Expedition Map Table | 500 ✦ | Unlock Tier 2 zones |
| Grand Astrolabe | 800 ✦ | Unlock Tier 3 zones |

### Expedition Zones:
**Tier 1 (Always):** Meadow (15m), Forest Edge (30m), Village Market (45m)  
**Tier 2 (Map Table):** Ancient Ruins (60m), Crystal Cavern (90m), Haunted Library (45m)  
**Tier 3 (Astrolabe):** Dragon's Peak (120m), Moonlit Sea (150m), The Wandering Patchwork (180m, story)

---

## Execution Order

| # | Phase | Files | Notes |
|---|-------|-------|-------|
| 1 | Rim lights + exposure | `index.html` | Done this session |
| 2 | 4 new Blender stuffies | `generate_stuffies.py` + `index.html` | Blender headless run |
| 3 | Multi-expedition system | `index.html` | Data model + UI rewrite |
| 4 | 5 new cosmetics | `index.html` | Geometry builders |
| 5 | Moonlit Study room | `study.html` (NEW) | Full new room file |
| 6 | Navigation system | `index.html` + `study.html` | Fade + localStorage |
| 7 | Upgrade economy | Both HTML files | Stardust currency |

---

## Anti-patterns to Avoid

- Do NOT add SubSurf to Blender export meshes (file size explodes)
- Do NOT create study.html as an iframe — separate page with shared localStorage
- Do NOT use default THREE.js gray ambient as main light in study — keep it very dark with isolated sources
- Do NOT make the study "cute pink" — it should feel like STRAY's Momo apartment meets a Victorian alchemist's den
- Do NOT put rim lights TOO close to stuffies — they should be 2-4 units away for wide, soft colored bloom
- Kirin flame hooves: animate emissiveIntensity in render loop (0.4 + sin(t*0.003)*0.6), not position
