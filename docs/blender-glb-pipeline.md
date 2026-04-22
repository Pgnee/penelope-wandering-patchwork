# Blender GLB Pipeline — Penelope Game

Headless Blender 5.1 approach for generating animation-ready 3D character GLBs.
This is the current approach for all 6 stuffie characters in the Three.js room.

## Run

```bash
blender --background --python /home/p/PenelopeGame/tools/generate_stuffies.py
```

Outputs to `threejs/models/*.glb`. The script is the source of truth — not a .blend file.

---

## Why Blender Headless vs Alternatives

| Approach | Verdict |
|---|---|
| ComfyUI portrait PNGs | 2D only, can't animate parts |
| Three.js procedural geometry | No UV mapping, no proper normals, hard to tune |
| Hand-modeled in Blender GUI | Not reproducible, can't batch, breaks on re-export |
| **Blender headless Python** | ✓ Reproducible, batchable, version-controlled |

---

## Coordinate System (most critical thing)

Blender is Z-up. GLTF/Three.js is Y-up. Export with `export_yup=True`:

| Blender | Three.js | Notes |
|---------|----------|-------|
| X | X | Same |
| Y | -Z | Flipped depth |
| Z | Y | Up becomes up |

**Face direction:** Build characters facing Blender **-Y** (front view in Blender). After export, they face Three.js **+Z** — directly toward a camera at `(0, 2, 8)`. `rotY = 0` = faces camera.

**Wall placement:**
- Left wall (x ≈ -4.7): `rotY = +Math.PI/2` (faces +X = into room)
- Right wall (x ≈ +4.5): `rotY = -Math.PI/2` (faces -X = into room)

---

## Named Parts Convention

All animated parts are **scene-level siblings** (not parent-child). Pivot = joint:

| Name | Contents | Pivot |
|------|----------|-------|
| `body` | torso + legs + static accessories | body center |
| `head` | head sphere + face details + ears (joined) | neck joint (NECK_Z = 0.38) |
| `lArm` | left arm + paw (joined) | left shoulder point |
| `rArm` | right arm + paw (joined) | right shoulder point |
| `tail` | tail sphere chain (cat/fox) | tail attachment on body |
| `lWing` | left wing (dragon) | left wing root |
| `rWing` | right wing (dragon) | right wing root |

```python
# Set pivot to joint using 3D cursor method
def set_origin_to(obj, world_pt):
    bpy.context.scene.cursor.location = world_pt
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
```

---

## Material Recipes

### Plush / Fabric

```python
def plush_mat(name, color_hex, roughness=0.92):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes; nodes.clear()
    out  = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    r = ((color_hex >> 16) & 0xFF) / 255
    g = ((color_hex >>  8) & 0xFF) / 255
    b = ((color_hex      ) & 0xFF) / 255
    bsdf.inputs['Base Color'].default_value        = (r, g, b, 1)
    bsdf.inputs['Roughness'].default_value         = roughness        # 0.90–0.95 for felt
    bsdf.inputs['Subsurface Weight'].default_value = 0.07             # soft glow through thin ears
    bsdf.inputs['Subsurface Radius'].default_value = (r*.4, g*.4, b*.4)
    bsdf.inputs['Sheen Weight'].default_value      = 0.40             # ← velvet micro-fuzz, key parameter
    bsdf.inputs['Sheen Roughness'].default_value   = 0.55
    return mat
```

**Most important parameter:** `Sheen Weight = 0.40` — this is what makes it read as "plush toy" vs any other material.

### Button Eyes (no raccoon socket rings)

```python
def button_eye(x, y, z, iris_col, r=0.040):
    """Flattened black sphere + iris disc in front + white highlight. NO deep socket."""
    parts = []
    # Flattened black base (not a deep socket)
    em_black = eye_mat("eblk", 0x080408, roughness=0.25)
    parts.append(SPH("eb", em_black, (x, y, z), (r, r*0.60, r)))  # Y scale 0.60 = flat
    # Iris disc — pushed toward viewer (more negative Blender Y = more positive Three.js Z)
    em_iris = eye_mat("eiris", iris_col, roughness=0.08)
    parts.append(CIRCLE("ei", em_iris, (x, y - r*0.42, z), r*0.62))
    # White highlight — offset to upper corner
    em_hi = eye_mat("ehi", 0xFFFFFF, roughness=0.04)
    parts.append(SPH("eh", em_hi, (x + r*.22, y - r*.44, z + r*.30), (r*.20, r*.15, r*.18)))
    return parts
```

**Anti-pattern:** large dark sphere socket = raccoon mask. Fix: flatten the black sphere (scale Y = 0.60).

---

## Export Settings

```python
bpy.ops.export_scene.gltf(
    filepath=path,
    export_format='GLB',
    export_apply=True,           # bake all transforms into mesh
    export_yup=True,             # Z-up → Y-up for GLTF/Three.js
    export_materials='EXPORT',
    export_image_format='NONE',  # no embedded textures needed for procedural mats
    export_normals=True,
    export_texcoords=False,
)
```

**Blender version note:** `export_image_format` parameter name may differ by version. If `TypeError: unexpected keyword`, query valid params:
```python
print(list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
```

**Target file sizes:** 280–500 KB per character. Over 600 KB → accidentally applied subdivision modifier.
**Never add SubSurf modifiers.** With `export_apply=True`, they bake silently (20-seg sphere → 80-seg).

**Sphere segment counts:** `segments=20, ring_count=16` (not default 32). Halves file size.

---

## Three.js: Critical Importmap

GLTFLoader.js uses bare `import { ... } from 'three'`. Without an importmap the **entire module fails silently** — no console errors, buttons stop working:

```html
<!-- MUST appear before <script type="module"> -->
<script type="importmap">
{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js"}}
</script>
<script type="module">
import * as THREE from 'https://unpkg.com/three@0.160.0/build/three.module.js';
import { GLTFLoader } from 'https://unpkg.com/three@0.160.0/examples/jsm/loaders/GLTFLoader.js';
```

**Symptom of missing importmap:** UI buttons silently do nothing. No GLTF errors in console.

---

## Animation Axis Rules (after Y-up export)

| Part | Axis | Motion |
|------|------|--------|
| `lArm` / `rArm` | `rotation.z` | Up/down swing (shoulder abduction) |
| `lArm` / `rArm` | `rotation.x` | Forward/backward swing |
| `head` | `rotation.y` | Look left/right |
| `head` | `rotation.x` | Nod up/down |
| `tail` | `rotation.z` | Wag |
| `lWing`/`rWing` | `rotation.z` | Flap |

**Always add base droop offset — T-pose at rest looks wrong:**

```javascript
// -0.30 = arm droops ~17° below horizontal at rest
if (ud.lArm) ud.lArm.rotation.z = -0.30 + Math.sin(t * 0.00088) * armSwing;
if (ud.rArm) ud.rArm.rotation.z =  0.30 - Math.sin(t * 0.00088) * armSwing;

// Wing droop
if (ud.lWing) ud.lWing.rotation.z = -0.18 + Math.sin(t * 0.0016) * 0.12;
if (ud.rWing) ud.rWing.rotation.z =  0.18 - Math.sin(t * 0.0016) * 0.12;
```

Sign rule: for a left arm at -X, negative `rotation.z` = droops down.

---

## Placement Math

```
SPLACE.y = surfaceY + footOffset × preSc × baseS
```

Example (bear on floor):
```
surfaceY = 0.006 (floor level)
footOffset = 0.53 (distance from body center to bottom of feet in Blender units)
preSc = 0.60 (root.scale.setScalar value)
baseS = 2.2 (animation breathing scale)
→ y = 0.006 + 0.53 × 0.60 × 2.2 = 0.706
```

---

## Async Loading Pattern

Create placeholder Groups immediately (so SPLACE/event handlers work), load GLBs async, trigger post-load setup only after ALL loaded:

```javascript
// Placeholder Groups at setup time
for (const id of STUFFIE_IDS) {
    const g = new THREE.Group();
    g.position.set(...SPLACE[id].slice(0,3));
    g.rotation.y = SPLACE[id][3];
    g.visible = false;
    scene.add(g);
    S3D[id] = g;
}

// Load and wire named nodes
let loaded = 0;
const loader = new GLTFLoader();
for (const id of STUFFIE_IDS) {
    loader.load(`models/${id}.glb`, (gltf) => {
        const root = gltf.scene;
        root.scale.setScalar(0.60);
        S3D[id].add(root);
        root.traverse(c => {
            if (c.name === 'head')  S3D[id].userData.head  = c;
            if (c.name === 'lArm')  S3D[id].userData.lArm  = c;
            if (c.name === 'rArm')  S3D[id].userData.rArm  = c;
            if (c.name === 'tail')  S3D[id].userData.tail  = c;
            if (c.name === 'lWing') S3D[id].userData.lWing = c;
            if (c.name === 'rWing') S3D[id].userData.rWing = c;
        });
        if (++loaded === STUFFIE_IDS.length) {
            buildAccessories();   // cosmetics: call AFTER userData is populated
            refreshVisibility();
        }
    }, undefined, err => console.warn(`GLB ${id} error:`, err));
}
```

---

## Dev Tool: E-key Edit Mode

Fine-tuning positions and rotY values without code-reload cycles. Press **E** in the running game to enter edit mode:
- **Drag** a stuffie → moves on the floor plane
- **[ / ]** → rotates Y by 10°
- **ESC** → deselects
- **E again** → exits and `console.log`s updated SPLACE for copy-paste

---

## Anti-Pattern Table

| Anti-pattern | Problem | Fix |
|---|---|---|
| T-pose arms at rest | Arms stick out horizontal, look stiff | Base droop: `lArm.rotation.z = -0.30 + sway` |
| Deep socket eye spheres | Raccoon mask dark rings | Flatten Y to 0.60, iris disc in front |
| SubSurf modifier + export_apply | 300 KB → 19 MB silently | Never add SubSurf to export meshes |
| Missing importmap | Module fails silently, buttons broken | `<script type="importmap">` before module |
| Cosmetics before GLBs load | userData empty, accessories on wrong group | Call setup inside all-loaded callback |
| Default pivot from join_to | Part pivots from geometry center, not joint | Always `set_origin_to()` after joining |
| Parent-child hierarchy | Harder to animate independently | Use scene-level siblings |
| Characters facing Blender +Y | Face -Z in Three.js (away from camera) | Build facing Blender -Y |
