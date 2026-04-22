// Production path: GLB assets are the canonical base when approved.
// HOZY_SHIP_APPROVED_FURNITURE_IDS controls which ids use GLB (empty = all, non-empty = strict).
// No URL flag needed for normal play — the best available asset loads by default.
export const HOZY_ASSET_MODE_DEFAULT = true;
export const LEGACY_QUERY_PARAM = 'legacy';
export const HOZY_QUERY_PARAM = 'hozy';
export const HOZY_SHELL_QUERY_PARAM = 'hozyShell';
export const HOZY_DEBUG_QUERY_PARAM = 'hozyDebug';
export const HOZY_ASSET_REV_QUERY_PARAM = 'assetRev';
export const HOZY_ASSET_ROOT = 'models/hozy';
export const HOZY_BAKED_ASSET_ROOT = 'assets/baked';
export const HOZY_ASSET_REVISION = '2026-04-22-cleanroom-124';
export const AVAILABLE_BAKED_ASSET_STEMS = new Set([
  'room_shell',
  'furniture_rug',
  'furniture_nightstand',
  'furniture_plant',
  'furniture_bed',
  'furniture_bookshelf',
  'furniture_dresser',
  'furniture_desk',
  'furniture_desk_chair',
]);

export function shouldUseHozyAssets() {
  const params = new URLSearchParams(window.location.search);
  if (params.get(LEGACY_QUERY_PARAM) === '1') return false;
  if (params.get(HOZY_QUERY_PARAM) === '1') return true;
  return HOZY_ASSET_MODE_DEFAULT;
}

export function shouldUseHozyShell() {
  const params = new URLSearchParams(window.location.search);
  const value = params.get(HOZY_SHELL_QUERY_PARAM);
  if (value === '0') return false;
  return value === '1';
}

export function shouldDebugHozyAssets() {
  const params = new URLSearchParams(window.location.search);
  return params.get(HOZY_DEBUG_QUERY_PARAM) === '1';
}

export function getHozyAssetRevision() {
  const params = new URLSearchParams(window.location.search);
  return params.get(HOZY_ASSET_REV_QUERY_PARAM) || HOZY_ASSET_REVISION;
}

export const HOZY_ACCEPTANCE_BY_TIER = {
  hero: [
    'Silhouette must read from the gameplay camera without relying on post effects.',
    'Requires authored UVs and visible material breakup with base color, normal/AO, and roughness variation.',
    'Pivot must sit on the floor or support surface with no floating or wall clipping.',
  ],
  mid: [
    'Silhouette and proportions must feel authored, not primitive or box-derived.',
    'Needs consistent texel density and at least one non-flat material breakup source.',
    'Support-surface contact and room-facing orientation must be validated in-engine.',
  ],
  background: [
    'Can be simpler than hero props, but must still match palette, bevel language, and lighting response.',
    'No obvious stretching, z-fighting, or placeholder topology from the gameplay camera.',
  ],
};

export const HOZY_FURNITURE_TIERS = {
  rug: 'mid',
  nightstand: 'mid',
  plant: 'background',
  bed: 'hero',
  bookshelf: 'mid',
  dresser: 'hero',
  desk: 'mid',
  desk_chair: 'mid',
};

// When this set is non-empty, only listed furniture ids swap to GLB.
// All furniture GLBs have been reviewed and their contracts fixed — promote all.
// NOTE: 'rug' is handled by the procedural path (GLB rug texture unreliable).
export const HOZY_SHIP_APPROVED_FURNITURE_IDS = new Set([
  'nightstand',
  'plant',
  'bed',
  'dresser',
  'desk',
  'desk_chair',
  'bookshelf',
]);

export const HOZY_DECOR_TIERS = {
  fairy_upgrade: 'background',
  plush_rug_2: 'mid',
  star_mobile: 'background',
  moon_cactus: 'background',
  crystal_globe: 'background',
  constellation_tap: 'background',
};

export const ROOM_SHELL_ASSET = `${HOZY_ASSET_ROOT}/room_shell.glb`;

export const FURNITURE_ASSETS = {
  rug: `${HOZY_ASSET_ROOT}/furniture_rug.glb`,
  nightstand: `${HOZY_ASSET_ROOT}/furniture_nightstand.glb`,
  plant: `${HOZY_ASSET_ROOT}/furniture_plant.glb`,
  bed: `${HOZY_ASSET_ROOT}/furniture_bed.glb`,
  bookshelf: `${HOZY_ASSET_ROOT}/furniture_bookshelf.glb`,
  dresser: `${HOZY_ASSET_ROOT}/furniture_dresser.glb`,
  desk: `${HOZY_ASSET_ROOT}/furniture_desk.glb`,
  desk_chair: `${HOZY_ASSET_ROOT}/furniture_desk_chair.glb`,
};

// Extra Y rotation applied on top of each procedural group's rotation.
// Default placements in FURNITURE_DEFS now match procedural facing; offsets stay 0.
export const FURNITURE_ROTATION_OFFSETS = {
  rug: 0,
  nightstand: 0,
  plant: 0,
  bed: 0,
  bookshelf: 0,
  dresser: 0,
  desk: 0,
  desk_chair: 0,
};

// Scales multiply the procedural root (usually 1,1,1). Tuned vs ~1m trimesh GLB bounds + room_contracts footprints.
export const FURNITURE_MODEL_TRANSFORMS = {
  nightstand: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [1.12, 1.12, 1.12] },
  plant: { position: [0, -0.02, 0], rotation: [0, 0, 0], scale: [0.44, 0.44, 0.44] },
  // Extra Y: GLB headboard faces into the room vs procedural baseline — flip 180°.
  bed: { position: [0, 0, 0], rotation: [0, Math.PI, 0], scale: [2.95, 2.95, 2.95] },
  bookshelf: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [1.38, 2.28, 1.02] },
  dresser: { position: [-0.04, 0, 0.02], rotation: [0, 0, 0], scale: [1.25, 1.38, 1.08] },
  desk: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [1.58, 1.52, 1.42] },
  desk_chair: { position: [0, -0.02, 0.04], rotation: [0, 0, 0], scale: [0.76, 0.76, 0.76] },
  rug: { position: [0, 0, 0], rotation: [0, 0, 0], scale: [5.05, 1, 4.12] },
};

export const DECOR_ASSETS = {
  fairy_upgrade: `${HOZY_ASSET_ROOT}/decor_fairy_upgrade.glb`,
  plush_rug_2: `${HOZY_ASSET_ROOT}/decor_plush_rug_2.glb`,
  star_mobile: `${HOZY_ASSET_ROOT}/decor_star_mobile.glb`,
  moon_cactus: `${HOZY_ASSET_ROOT}/decor_moon_cactus.glb`,
  crystal_globe: `${HOZY_ASSET_ROOT}/decor_crystal_globe.glb`,
  constellation_tap: `${HOZY_ASSET_ROOT}/decor_constellation_tap.glb`,
};

export const HOZY_ANCHOR_NAMES = {
  furnitureRoot: 'FurnitureRoot',
  roomShell: 'RoomShell',
  hitProxySuffix: '_hit',
};
