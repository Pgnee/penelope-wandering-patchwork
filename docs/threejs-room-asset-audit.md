# Three.js Bedroom Asset Audit

Source of truth: `/home/p/PenelopeGame/threejs/index.html`

This audit groups the current bedroom scene by module and notes the gameplay hooks
that must survive the GLB migration.

## Room shell

- Lighting rig:
  - `hemi`, `amb`, `sun`, `winL`, `winSpotA`, `winSpotB`, `ceilL`, `fireL`,
    `candleL`, `backL`, `bedL`
- Envelope:
  - `floorMesh`
  - `bwall`, `lwall`, `rwall`
  - `ceilMesh`
- Architectural detail:
  - ceiling beams + medallion
  - wainscoting, chair rail, molding, base trim
  - right wall window group
  - left wall art, wall shelf, hanging stars
  - door group + `_doorHit`
  - back wall painting
  - chandelier
  - ambient fairy light strings

Migration note:
These are currently built from planes, boxes, cylinders, spheres, and canvas
textures. The shell is the largest target for `room_shell.glb`.

## Furniture registry

Current runtime furniture ids:

- `rug`
- `nightstand`
- `plant`
- `bed`
- `bookshelf`
- `dresser`
- `desk`
- `desk_chair`

Supporting hooks:

- `FURNITURE`
- `FPLACE`
- `FURN_IDS`
- `FURN_CONSTRAINTS`
- `applyFurnConstraint()`
- `_fHitMesh`
- `FHIT`
- `FRING_SCALE`

Migration note:
New furniture GLBs must still register under the same ids so furniture edit mode,
selection rings, and saved transforms remain intact.

## Attached props

Current `ROOM_ATTACHMENTS` depend on furniture parenting:

- `fireL`
- `nightstandCandle`
- `dresserCandle`
- `bookshelfCandle`
- `flowerVase`
- `mantleClock`
- `nightstandLampLight`
- `lavaLamp`

Supporting hook:

- `attachRoomProps()`

Migration note:
Any furniture replacement must either export matching named anchors or keep the
current runtime re-parenting behavior.

## Decor and shop-visible room objects

`DECOR_MESHES` / `ROOM_DECOR_IDS`:

- `fairy_upgrade`
- `plush_rug_2`
- `star_mobile`
- `moon_cactus`
- `crystal_globe`
- `constellation_tap`

Supporting hooks:

- `buildDecorObjects()`
- `refreshDecor()`
- decor drag mode + `pen_decor_pos`

Migration note:
These can be moved to authored GLBs or grouped prop packs, but visibility toggles
must stay keyed to the same ids.

## Stuffies

Runtime ids:

- `bear`
- `bunny`
- `cat`
- `fox`
- `dragon`
- `unicorn`

Supporting hooks:

- `STUFFIE_IDS`
- `SPLACE`
- `SBASE_Y`
- `S3D`
- `SSHADOW`
- `SHALO`
- `GLTFLoader` load path: `models/${id}.glb`
- named animation parts on each GLB root:
  - `head`
  - `lArm`
  - `rArm`
  - `tail`
  - `lWing`
  - `rWing`

Migration note:
Replacement stuffie GLBs must preserve these node names or update the loader and
animation code together.

## Interaction and persistence hooks

- Door interaction:
  - `window._doorHit`
  - `clickDoor()`
- Lava interaction:
  - `lavaClick`
  - `clickLava()`
- Furniture persistence:
  - `pen_furn_pos`
  - `loadFurnPos()`
  - `saveFurnPos()`
- Decor persistence:
  - `pen_decor_pos`
  - `loadDecorPositions()`
  - `saveDecorPositions()`
- Furniture edit mode:
  - `toggleFurnEdit()`
  - `resetFurnToDefaults()`
- Stuffie edit mode:
  - `toggleStuffieEdit()`

## Immediate migration split

1. `room_shell.glb`
   - floor, walls, ceiling, trim, window, door opening, built-in wall art,
     beams, chandelier anchor
2. `furniture_<id>.glb`
   - one GLB per `FURN_IDS` entry
3. `decor_<id>.glb`
   - one GLB or packed set for each room decor id
4. existing stuffie GLBs
   - replaced in place under `/home/p/PenelopeGame/threejs/models/`
