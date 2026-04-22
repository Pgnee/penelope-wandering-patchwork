export const ROOM_LAYOUT_KEY = 'pen_room_layout_v2';
export const ROOM_LAYOUT_VERSION = 'hozy-cleanroom-v10';
const ROTATE_15_DEG = Object.freeze(
  Array.from({ length: 25 }, (_, idx) => (idx - 12) * (Math.PI / 12)),
);
const ENFORCE_INTER_FURNITURE_COLLISION = false;
const WALL_GUARD_FACTOR = 0.75;

/** Order for GLB swap after parallel prefetch — keep in sync with index.html `FURN_LAYOUT_SOLVE_ORDER`. */
export const FURNITURE_GLTF_SWAP_ORDER = Object.freeze([
  'rug', 'bed', 'bookshelf', 'dresser', 'desk', 'nightstand', 'desk_chair', 'plant',
]);

export const FURNITURE_DEFS = {
  rug: {
    defaultPlacement: [0.12, 0.03, 0.94, 0],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 1.55,
    footprint: [5.0, 4.0],
    blocksPlacement: false,
    anchors: {
      center_display: [0, 0.03, 0],
    },
  },
  nightstand: {
    defaultPlacement: [0.42, 0, -2.52, 0],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.48,
    footprint: [0.60, 0.50],
    anchors: {
      surface_main: [0, 0.58, 0.02],
      lamp_socket: [0.05, 1.12, -0.03],
    },
  },
  plant: {
    // ry=0 — was a stylised 5° tilt that read as "off axis" beside the wall.
    defaultPlacement: [4.14, 0, 1.7, 0],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.42,
    footprint: [0.45, 0.45],
    anchors: {},
  },
  bed: {
    defaultPlacement: [2.2, 0, -2.64, Math.PI],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 1.45,
    footprint: [3.1, 2.2],
    anchors: {
      bedside_left: [-1.0, 0.7, 0.45],
      bedside_right: [1.05, 0.7, 0.45],
      canopy_center: [0, 2.75, 0],
    },
  },
  bookshelf: {
    // cleanroom-111: was Math.PI (faced back wall, shelf hidden). Flipped to
    // 0 so the shelf face points into the room. The applyValidatedFurniturePlacements
    // migration below snaps any saved Math.PI rotation to 0 on first load.
    defaultPlacement: [-3.5, 0, -3.62, 0],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.64,
    footprint: [1.1, 0.55],
    anchors: {
      top_left: [-0.2, 2.18, 0.02],
      top_right: [0.18, 2.18, 0.02],
    },
  },
  dresser: {
    // Face into the room from the +X wall (PI/2 read as “into the trim” on some GLB pivots).
    defaultPlacement: [4.02, 0, -1.22, -Math.PI / 2],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.66,
    footprint: [1.2, 0.65],
    anchors: {
      surface_main: [0, 1.32, -0.06],
      mirror_focus: [0, 1.68, -0.14],
      lamp_socket: [0.26, 1.32, 0.02],
    },
  },
  desk: {
    defaultPlacement: [-4.02, 0, -2.34, Math.PI / 2],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.62,
    footprint: [1.64, 0.74],
    anchors: {
      surface_left: [-0.4, 0.88, 0.02],
      surface_mid: [0, 0.88, -0.04],
      surface_right: [0.4, 0.88, 0.04],
    },
  },
  desk_chair: {
    defaultPlacement: [-3.46, 0.5, -1.84, Math.PI / 2],
    allowedZones: [{ x: [-4.9, 4.9], z: [-4.9, 2.9] }],
    allowedRotations: ROTATE_15_DEG,
    collisionRadius: 0.36,
    footprint: [0.70, 0.66],
    anchors: {},
  },
};

export const GLOBAL_ROOM_ANCHORS = {
  fairy_upgrade_wall: [4.82, 2.48, -0.9],
  star_mobile_ceiling: [-2.9, 3.58, -1.9],
  constellation_tap_wall: [-1.0, 1.92, -4.4],
};

export const DECOR_DEFS = {
  fairy_upgrade: {
    placementType: 'wall',
    defaultAnchor: { type: 'global', id: 'fairy_upgrade_wall' },
    allowedAnchors: [{ type: 'global', id: 'fairy_upgrade_wall' }],
  },
  plush_rug_2: {
    placementType: 'floor',
    defaultAnchor: { type: 'furniture', id: 'rug', anchor: 'center_display' },
    allowedAnchors: [{ type: 'furniture', id: 'rug', anchor: 'center_display' }],
  },
  star_mobile: {
    placementType: 'ceiling',
    defaultAnchor: { type: 'global', id: 'star_mobile_ceiling' },
    allowedAnchors: [{ type: 'global', id: 'star_mobile_ceiling' }],
  },
  moon_cactus: {
    placementType: 'surface',
    defaultAnchor: { type: 'furniture', id: 'desk', anchor: 'surface_left' },
    allowedAnchors: [
      { type: 'furniture', id: 'desk', anchor: 'surface_left' },
      { type: 'furniture', id: 'desk', anchor: 'surface_right' },
      { type: 'furniture', id: 'nightstand', anchor: 'surface_main' },
    ],
  },
  crystal_globe: {
    placementType: 'surface',
    defaultAnchor: { type: 'furniture', id: 'bookshelf', anchor: 'top_right' },
    allowedAnchors: [
      { type: 'furniture', id: 'bookshelf', anchor: 'top_right' },
      { type: 'furniture', id: 'bookshelf', anchor: 'top_left' },
      { type: 'furniture', id: 'dresser', anchor: 'surface_main' },
    ],
  },
  constellation_tap: {
    placementType: 'wall',
    defaultAnchor: { type: 'global', id: 'constellation_tap_wall' },
    allowedAnchors: [{ type: 'global', id: 'constellation_tap_wall' }],
  },
};

export const ATTACHMENT_ANCHORS = {
  nightstand: {
    nightstandCandle: 'surface_main',
    flowerVase: 'surface_main',
    nightstandLampLight: 'lamp_socket',
  },
  dresser: {
    dresserCandle: 'surface_main',
    mantleClock: 'surface_main',
    lavaLamp: 'lamp_socket',
    fireL: 'lamp_socket',
  },
  bookshelf: {
    bookshelfCandle: 'top_left',
  },
  desk: {
    deskCandle: 'surface_left',
  },
};

export const MATERIAL_MANIFESTS = {
  room_shell: {
    requiredSlots: ['floor', 'painted_trim', 'plaster', 'wallpaper', 'window'],
    slots: [
      {
        id: 'floor',
        match: ['floor'],
        textures: {
          map: 'assets/generated/floor_planks.png',
        },
        material: { roughness: 0.7, metalness: 0.02, envMapIntensity: 0.52 },
      },
      {
        id: 'beam',
        match: ['beam'],
        textures: {
          map: 'assets/generated/wood_cream.png',
        },
        material: { roughness: 0.8, metalness: 0.01 },
      },
      {
        id: 'painted_trim',
        match: ['trim', 'mould', 'molding', 'base', 'wainscot', 'panel', 'rail', 'ceil'],
        textures: {
          map: 'assets/generated/painted_cream.png',
        },
        material: { roughness: 0.76, metalness: 0.04, envMapIntensity: 0.4 },
      },
      {
        id: 'door',
        match: [
          'door', 'jamb', 'casing', 'entry', 'knob', 'handle', 'hinge', 'lintel', 'threshold',
          'doorframe', 'door_frame', 'closet', 'portal',
        ],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.82, metalness: 0.04, envMapIntensity: 0.3 },
      },
      {
        id: 'wallpaper',
        match: ['wallpaper', 'wall'],
        textures: {
          map: 'assets/generated/wallpaper_princess.png',
        },
        material: { roughness: 0.88, metalness: 0.0, envMapIntensity: 0.34 },
      },
      {
        id: 'plaster',
        match: ['ceiling', 'plaster', 'medallion'],
        material: { color: 0xfff1e1, roughness: 0.82, metalness: 0.01, envMapIntensity: 0.2 },
      },
      {
        id: 'window',
        match: ['window', 'curtain', 'frame'],
        material: { roughness: 0.4, metalness: 0.08, envMapIntensity: 0.45 },
      },
    ],
  },
  furniture_bed: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['frame_wood', 'painted_body', 'quilt', 'sheer', 'bow'],
    slots: [
      {
        id: 'frame_wood',
        // 'canopy' covers CanopyTop; 'finial' covers Finial posts
        match: ['post', 'rail', 'base', 'framewood', 'canopy', 'finial', 'beam', 'stalk', 'solid'],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.78, metalness: 0.03, envMapIntensity: 0.34 },
      },
      {
        id: 'painted_body',
        // 'inset' covers HeadInset
        match: ['headboard', 'footboard', 'headcrest', 'painted', 'inset', 'panel'],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.86, metalness: 0.01, envMapIntensity: 0.28 },
      },
      {
        id: 'quilt',
        match: ['quilt', 'pillow', 'mattress', 'cream', 'blanket', 'sheet'],
        textures: { map: 'assets/generated/quilt_soft_pink.png' },
        material: { roughness: 0.9, metalness: 0.0, sheen: 0.35, envMapIntensity: 0.22 },
      },
      {
        id: 'sheer',
        // 'valance' covers ValanceFront/ValanceBack; 'canopy' removed (now in frame_wood)
        match: ['sheer', 'curtain', 'valance'],
        textures: { map: 'assets/generated/sheer_pink.png' },
        material: { roughness: 0.28, transparent: true, opacity: 0.4, envMapIntensity: 0.18 },
      },
      {
        id: 'bow',
        // 'tie' covers TieLeftCenter/TieRightCenter/TieLeftWingA/B etc.
        match: ['tie', 'bow'],
        textures: { map: 'assets/generated/bow_print.png' },
        material: { roughness: 0.65, metalness: 0.0, envMapIntensity: 0.2 },
      },
      {
        id: 'trimesh_all',
        match: ['mesh', 'primitive', 'object', 'lod', 'trimesh', 'shape', 'instance'],
        textures: { map: 'assets/generated/quilt_soft_pink.png' },
        material: { roughness: 0.9, metalness: 0.0, sheen: 0.28, envMapIntensity: 0.22 },
      },
    ],
  },
  furniture_dresser: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['painted_body', 'wood_trim'],
    slots: [
      {
        id: 'painted_body',
        match: [
          'body', 'blush', 'panel', 'cabinet', 'carcass', 'case', 'shell', 'chest', 'dresser', 'bureau',
          'drawerface', 'drawer_face', 'front', 'painted',
        ],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.82, metalness: 0.02, envMapIntensity: 0.28 },
      },
      {
        id: 'wood_trim',
        match: [
          'trim', 'drawer', 'leg', 'top', 'mirror', 'frame', 'wood', 'handle', 'pull', 'knob', 'hardware', 'rail',
          'side', 'stile', 'plinth', 'base', 'apron', 'foot', 'toe', 'post', 'pedestal', 'stretcher', 'brace', 'feet',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { color: 0xffffff, roughness: 0.78, metalness: 0.02, envMapIntensity: 0.34 },
      },
      {
        id: 'trimesh_all',
        match: [
          'mesh', 'primitive', 'object', 'lod', 'trimesh', 'shape', 'instance',
          'vertex', 'cad', 'solid', 'part', 'export', 'mesh_', '_mesh', 'cube', 'cylinder',
        ],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.82, metalness: 0.02, envMapIntensity: 0.28 },
      },
    ],
  },
  furniture_bookshelf: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['frame_wood'],
    slots: [
      {
        id: 'frame_wood',
        match: ['side', 'top', 'bottom', 'shelf', 'back', 'crown', 'pot', 'stem', 'carcass', 'case', 'divider', 'stile', 'rail', 'plank', 'book', 'molding', 'panel'],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02, envMapIntensity: 0.32 },
      },
      {
        id: 'foliage',
        match: ['topiary', 'leaf'],
        material: { color: 0x7fb25b, roughness: 0.9, metalness: 0.0, envMapIntensity: 0.12 },
      },
      {
        id: 'trimesh_all',
        match: ['mesh', 'primitive', 'object', 'lod', 'trimesh', 'shape', 'instance'],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02, envMapIntensity: 0.32 },
      },
    ],
  },
  furniture_nightstand: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['painted_body', 'wood_trim'],
    slots: [
      {
        id: 'painted_body',
        match: ['body', 'painted', 'cabinet', 'carcass'],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.84, metalness: 0.01, envMapIntensity: 0.26 },
      },
      {
        id: 'wood_trim',
        match: [
          'top', 'drawer', 'leg', 'apron', 'lamp', 'shade', 'handle', 'knob', 'rail',
          'foot', 'toe', 'plinth', 'pedestal', 'post', 'stretcher', 'brace', 'feet', 'caster',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { color: 0xffffff, roughness: 0.8, metalness: 0.02, envMapIntensity: 0.32 },
      },
      {
        id: 'trimesh_all',
        match: ['mesh', 'primitive', 'object', 'lod', 'trimesh', 'shape', 'instance'],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.84, metalness: 0.01, envMapIntensity: 0.26 },
      },
    ],
  },
  furniture_plant: {
    // The plant ships as a single `geometry_0` mesh with vertex colors that
    // already encode the terracotta pot vs green foliage split. Replacing
    // those colors with a wood map (the previous behaviour) made the pot read
    // as flat untextured wood — explicitly what the player flagged. We keep
    // the slots defined for fallback/non-trellis exports but limit the match
    // tokens so the trellis path leaves vertex colors intact and we softly
    // tint via FURNITURE_TINTS.plant in room_assets.js.
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['pot', 'foliage'],
    slots: [
      {
        id: 'pot',
        match: ['pot', 'rim', 'soil', 'planter', 'terracotta'],
        material: { color: 0xC56A3D, roughness: 0.82, metalness: 0.02, envMapIntensity: 0.30 },
      },
      {
        id: 'foliage',
        match: ['leaf', 'bloom', 'foliage', 'petal', 'flower', 'stem', 'branch', 'stalk', 'topiary'],
        material: { color: 0x6FA75A, roughness: 0.86, metalness: 0.0, envMapIntensity: 0.18 },
      },
    ],
  },
  furniture_desk: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['wood_trim', 'painted_body'],
    slots: [
      {
        id: 'wood_trim',
        match: [
          'top', 'leg', 'apron', 'stretcher', 'rail', 'panel', 'knee', 'bracket', 'desk', 'table',
          'frame', 'support', 'trim', 'skirt', 'side', 'shelf',
          'rear', 'back', 'hind', 'foot', 'toe', 'upright', 'brace', 'post', 'pedestal', 'plinth',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { color: 0xffffff, roughness: 0.8, metalness: 0.02, envMapIntensity: 0.32 },
      },
      {
        id: 'painted_body',
        match: [
          'pedestal', 'body', 'drawer', 'cabinet', 'column', 'carcass', 'case', 'hutch', 'vanity',
          'painted', 'front', 'door',
          'desktop', 'tabletop', 'worktop', 'surface',
        ],
        textures: { map: 'assets/generated/painted_cream.png' },
        material: { roughness: 0.82, metalness: 0.01, envMapIntensity: 0.26 },
      },
      {
        id: 'trimesh_all',
        match: [
          'mesh', 'primitive', 'object', 'lod', 'trimesh', 'shape', 'instance',
          'vertex', 'cad', 'solid', 'part', 'export', 'mesh_', '_mesh', 'cube', 'cylinder',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02, envMapIntensity: 0.32 },
      },
    ],
  },
  furniture_desk_chair: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['chair_mesh'],
    slots: [
      {
        id: 'chair_mesh',
        match: [
          'seatboard', 'backrail', 'spindle', 'leg', 'apron', 'seatcushion', 'backcushion', 'geometry', 'mesh',
          'primitive', 'object', 'lod', 'frame', 'slat', 'chair', 'seat', 'back', 'cushion', 'rail', 'stretcher',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02, envMapIntensity: 0.3 },
      },
      {
        id: 'trimesh_all',
        match: [
          'trimesh', 'shape', 'instance', 'vertex', 'cad', 'solid', 'part', 'export', 'mesh_', '_mesh',
          'cube', 'cylinder', 'sphere',
        ],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02, envMapIntensity: 0.3 },
      },
    ],
  },
  furniture_rug: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['pile', 'border'],
    slots: [
      {
        id: 'pile',
        match: ['geometry_0', 'geometry', 'rugbody', 'pile', 'medallion'],
        // No texture override — the GLB has an authored embedded texture.
        // applyRoomStyles switches to generated textures for purchased styles.
        material: { roughness: 0.95, metalness: 0.0, transparent: false, envMapIntensity: 0.12 },
      },
      {
        id: 'border',
        match: ['ruginset', 'rugborder', 'edge', 'border', 'geometry'],
        material: { color: 0xf2e3cf, roughness: 0.96, metalness: 0.0, transparent: false, envMapIntensity: 0.08 },
      },
    ],
  },
  decor_fairy_upgrade: {
    // Mesh names vary across Trellis exports; slot materials still apply when they match.
    requiredSlots: [],
    slots: [
      {
        id: 'glow',
        match: ['bulb', 'glow'],
        material: { color: 0xf1cc7c, roughness: 0.35, metalness: 0.08, emissive: 0xffd48a, emissiveIntensity: 0.18 },
      },
      {
        id: 'wire',
        match: ['wire'],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.82, metalness: 0.0 },
      },
    ],
  },
  decor_plush_rug_2: {
    requiredSlots: [],
    slots: [
      {
        id: 'pile',
        match: ['ovalrug', 'ovalinset', 'rugcenter'],
        textures: { map: 'assets/generated/quilt_soft_pink.png' },
        material: { roughness: 0.94, metalness: 0.0, sheen: 0.2 },
      },
    ],
  },
  decor_star_mobile: {
    requiredSlots: [],
    slots: [
      {
        id: 'metal',
        match: ['spine', 'arm', 'star', 'crownorb', 'wire'],
        material: { color: 0xd7b465, roughness: 0.46, metalness: 0.22 },
      },
      {
        id: 'glow',
        match: ['glow'],
        material: { color: 0xf0b3d6, roughness: 0.4, metalness: 0.0, emissive: 0xffb8dc, emissiveIntensity: 0.12 },
      },
    ],
  },
  decor_moon_cactus: {
    materialContract: 'trellis-vertex-color',
    requiredSlots: ['pot', 'foliage'],
    slots: [
      {
        id: 'pot',
        match: ['pot', 'potrim'],
        material: { color: 0xb76a45, roughness: 0.9, metalness: 0.0 },
      },
      {
        id: 'foliage',
        match: ['trunk', 'arm', 'moontop'],
        material: { color: 0x74ad6c, roughness: 0.88, metalness: 0.0 },
      },
      {
        id: 'accent',
        match: ['bloom'],
        material: { color: 0xe4c97d, roughness: 0.45, metalness: 0.18 },
      },
    ],
  },
  decor_crystal_globe: {
    requiredSlots: [],
    slots: [
      {
        id: 'base',
        match: ['base', 'stem', 'starcore'],
        material: { color: 0xd7b465, roughness: 0.34, metalness: 0.26 },
      },
      {
        id: 'glass',
        match: ['globe', 'inner'],
        material: { color: 0xf4f0e7, roughness: 0.14, metalness: 0.08, transparent: true, opacity: 0.8 },
      },
    ],
  },
  decor_constellation_tap: {
    requiredSlots: [],
    slots: [
      {
        id: 'fabric',
        match: ['canvas'],
        material: { color: 0x1e1837, roughness: 0.94, metalness: 0.0 },
      },
      {
        id: 'frame',
        match: ['frame', 'star', 'moon'],
        textures: { map: 'assets/generated/wood_cream.png' },
        material: { roughness: 0.8, metalness: 0.02 },
      },
    ],
  },
  bear: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'paw', 'belly', 'muzzle', 'belly'],
      textures: { map: 'assets/generated/plush_bear.png' },
      material: { roughness: 0.91, metalness: 0.0, sheen: 0.44 },
    }],
  },
  bunny: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'paw', 'belly', 'muzzle', 'earinn'],
      textures: { map: 'assets/generated/plush_bunny.png' },
      material: { roughness: 0.88, metalness: 0.0, sheen: 0.52 },
    }],
  },
  cat: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'paw', 'tail', 'belly', 'muzzle'],
      textures: { map: 'assets/generated/plush_cat.png' },
      material: { roughness: 0.86, metalness: 0.0, sheen: 0.55 },
    }],
  },
  fox: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'paw', 'tail', 'belly', 'muzzle', 'tailtip'],
      textures: { map: 'assets/generated/plush_fox.png' },
      material: { roughness: 0.89, metalness: 0.0, sheen: 0.48 },
    }],
  },
  dragon: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'wing', 'tail', 'belly', 'muzzle', 'horn'],
      textures: { map: 'assets/generated/plush_dragon.png' },
      material: { roughness: 0.90, metalness: 0.0, sheen: 0.36 },
    }],
  },
  unicorn: {
    requiredSlots: ['plush'],
    slots: [{
      id: 'plush',
      match: ['body', 'head', 'arm', 'leg', 'ear', 'tail', 'mane', 'belly', 'muzzle', 'horn'],
      textures: { map: 'assets/generated/plush_unicorn.png' },
      material: { roughness: 0.87, metalness: 0.0, sheen: 0.58 },
    }],
  },
  // ── Reading stuffies (procedural; GLB will replace when authored) ──────────
  owl:      { requiredSlots:[], slots:[] },
  caterpillar:{ requiredSlots:[], slots:[] },
  frog:     { requiredSlots:[], slots:[] },
  rabbit:   { requiredSlots:[], slots:[] },
  deer:     { requiredSlots:[], slots:[] },
  fennec:   { requiredSlots:[], slots:[] },
};

/** Extra root offsets after a Hozy GLB clones the procedural furniture/decor pose. */
export const HOZY_PLACEMENT = {
  nightstand: { position: [0, 0, 0], rotation: [0, 0, 0] },
  plant: { position: [0, 0, 0], rotation: [0, -0.08, 0] },
  bed: { position: [0, 0.012, 0], rotation: [0, 0, 0] },
  bookshelf: { position: [0, 0, 0], rotation: [0, 0, 0] },
  dresser: { position: [0, 0, 0], rotation: [0, 0, 0] },
  desk: { position: [0, 0, 0], rotation: [0, 0, 0] },
  desk_chair: { position: [0, 0, 0], rotation: [0, 0.04, 0] },
  rug: { position: [0, 0.008, 0], rotation: [0, 0, 0] },
};

export function snapAngleToAllowed(angle, allowedRotations = []) {
  if (!allowedRotations.length) return angle;
  let best = allowedRotations[0];
  let bestDistance = Math.abs(normalizeAngle(angle - best));
  for (const candidate of allowedRotations) {
    const distance = Math.abs(normalizeAngle(angle - candidate));
    if (distance < bestDistance) {
      bestDistance = distance;
      best = candidate;
    }
  }
  return best;
}

export function normalizeAngle(angle) {
  let value = angle;
  while (value > Math.PI) value -= Math.PI * 2;
  while (value < -Math.PI) value += Math.PI * 2;
  return value;
}

export function clampFurniturePlacement(id, x, z) {
  const def = FURNITURE_DEFS[id];
  if (!def?.allowedZones?.length) return { x, z };
  const zone = def.allowedZones[0];
  return {
    x: Math.max(zone.x[0], Math.min(zone.x[1], x)),
    z: Math.max(zone.z[0], Math.min(zone.z[1], z)),
  };
}

function rotatedHalfExtents(footprint = [0, 0], angle = 0) {
  const [width, depth] = footprint;
  const halfW = width / 2;
  const halfD = depth / 2;
  const c = Math.abs(Math.cos(angle));
  const s = Math.abs(Math.sin(angle));
  return {
    x: c * halfW + s * halfD,
    z: s * halfW + c * halfD,
  };
}

function clampPlacementToZones(id, placement, angle = 0) {
  const def = FURNITURE_DEFS[id];
  if (!def?.allowedZones?.length) return { x: placement.x, z: placement.z };
  const ext = rotatedHalfExtents(def.footprint, angle);
  let best = null;
  let bestDistance = Infinity;
  for (const zone of def.allowedZones) {
    const minX = zone.x[0] + ext.x * WALL_GUARD_FACTOR;
    const maxX = zone.x[1] - ext.x * WALL_GUARD_FACTOR;
    const minZ = zone.z[0] + ext.z * WALL_GUARD_FACTOR;
    const maxZ = zone.z[1] - ext.z * WALL_GUARD_FACTOR;
    const rangeX = minX <= maxX ? [minX, maxX] : [zone.x[0], zone.x[1]];
    const rangeZ = minZ <= maxZ ? [minZ, maxZ] : [zone.z[0], zone.z[1]];
    const clamped = {
      x: Math.max(rangeX[0], Math.min(rangeX[1], placement.x)),
      z: Math.max(rangeZ[0], Math.min(rangeZ[1], placement.z)),
    };
    const dx = clamped.x - placement.x;
    const dz = clamped.z - placement.z;
    const dist = dx * dx + dz * dz;
    if (dist < bestDistance) {
      bestDistance = dist;
      best = clamped;
    }
  }
  return best || { x: placement.x, z: placement.z };
}

function placementsOverlap(activeId, placement, activeAngle, otherId, otherPlacement) {
  const activeDef = FURNITURE_DEFS[activeId];
  const otherDef = FURNITURE_DEFS[otherId];
  if (activeDef?.blocksPlacement === false || otherDef?.blocksPlacement === false) return false;
  if (!activeDef?.footprint || !otherDef?.footprint) return false;
  const a = rotatedHalfExtents(activeDef.footprint, activeAngle);
  const b = rotatedHalfExtents(otherDef.footprint, otherPlacement.ry || 0);
  // Keep furniture placement permissive so editing feels responsive.
  // We only block strong interpenetration; slight clipping is acceptable.
  const clipAllowance = 0.24;
  const overlapX = (a.x + b.x) - clipAllowance;
  const overlapZ = (a.z + b.z) - clipAllowance;
  if (overlapX <= 0 || overlapZ <= 0) return false;
  return Math.abs(placement.x - otherPlacement.x) < overlapX &&
    Math.abs(placement.z - otherPlacement.z) < overlapZ;
}

function isPlacementValid(activeId, placement, angle, placements) {
  const clamped = clampPlacementToZones(activeId, placement, angle);
  if (Math.abs(clamped.x - placement.x) > 0.001 || Math.abs(clamped.z - placement.z) > 0.001) return false;
  if (!ENFORCE_INTER_FURNITURE_COLLISION) return true;
  for (const [id, other] of Object.entries(placements || {})) {
    if (id === activeId || !other) continue;
    if (placementsOverlap(activeId, placement, angle, id, other)) return false;
  }
  return true;
}

export function placementIsLegal(activeId, placement, angle, placements) {
  return isPlacementValid(activeId, placement, angle, placements);
}

function candidatePlacements(activeId, placement, angle, placements) {
  const def = FURNITURE_DEFS[activeId];
  const candidates = [];
  const pushGap = 0.03;
  const edgeInset = 0.01;
  candidates.push({ x: placement.x, z: placement.z });
  if (def?.defaultPlacement) candidates.push({ x: def.defaultPlacement[0], z: def.defaultPlacement[2] });
  for (const [id, other] of Object.entries(placements || {})) {
    if (id === activeId || !other) continue;
    const otherDef = FURNITURE_DEFS[id];
    if (!otherDef?.footprint) continue;
    const otherExt = rotatedHalfExtents(otherDef.footprint, other.ry || 0);
    const activeExt = rotatedHalfExtents(def?.footprint, angle);
    const softGap = -0.12;
    candidates.push({ x: other.x + otherExt.x + activeExt.x + pushGap + softGap, z: placement.z });
    candidates.push({ x: other.x - otherExt.x - activeExt.x - pushGap - softGap, z: placement.z });
    candidates.push({ x: placement.x, z: other.z + otherExt.z + activeExt.z + pushGap + softGap });
    candidates.push({ x: placement.x, z: other.z - otherExt.z - activeExt.z - pushGap - softGap });
    candidates.push({ x: other.x + otherExt.x + activeExt.x + pushGap + softGap, z: other.z + otherExt.z + activeExt.z + pushGap + softGap });
    candidates.push({ x: other.x + otherExt.x + activeExt.x + pushGap + softGap, z: other.z - otherExt.z - activeExt.z - pushGap - softGap });
    candidates.push({ x: other.x - otherExt.x - activeExt.x - pushGap - softGap, z: other.z + otherExt.z + activeExt.z + pushGap + softGap });
    candidates.push({ x: other.x - otherExt.x - activeExt.x - pushGap - softGap, z: other.z - otherExt.z - activeExt.z - pushGap - softGap });
  }
  for (const zone of def?.allowedZones || []) {
    const ext = rotatedHalfExtents(def?.footprint, angle);
    const guardMinX = zone.x[0] + ext.x * WALL_GUARD_FACTOR;
    const guardMaxX = zone.x[1] - ext.x * WALL_GUARD_FACTOR;
    const guardMinZ = zone.z[0] + ext.z * WALL_GUARD_FACTOR;
    const guardMaxZ = zone.z[1] - ext.z * WALL_GUARD_FACTOR;
    const minX = guardMinX <= guardMaxX ? guardMinX : zone.x[0];
    const maxX = guardMinX <= guardMaxX ? guardMaxX : zone.x[1];
    const minZ = guardMinZ <= guardMaxZ ? guardMinZ : zone.z[0];
    const maxZ = guardMinZ <= guardMaxZ ? guardMaxZ : zone.z[1];
    candidates.push({ x: minX + edgeInset, z: minZ + edgeInset });
    candidates.push({ x: minX + edgeInset, z: maxZ - edgeInset });
    candidates.push({ x: maxX - edgeInset, z: minZ + edgeInset });
    candidates.push({ x: maxX - edgeInset, z: maxZ - edgeInset });
    candidates.push({ x: minX + edgeInset, z: placement.z });
    candidates.push({ x: maxX - edgeInset, z: placement.z });
    candidates.push({ x: placement.x, z: minZ + edgeInset });
    candidates.push({ x: placement.x, z: maxZ - edgeInset });
    const step = 0.12;
    for (let x = minX; x <= maxX + 0.001; x += step) {
      for (let z = minZ; z <= maxZ + 0.001; z += step) {
        candidates.push({ x, z });
      }
    }
    const fineStep = 0.08;
    for (let x = minX; x <= maxX + 0.001; x += fineStep) {
      candidates.push({ x, z: minZ + edgeInset });
      candidates.push({ x, z: maxZ - edgeInset });
    }
    for (let z = minZ; z <= maxZ + 0.001; z += fineStep) {
      candidates.push({ x: minX + edgeInset, z });
      candidates.push({ x: maxX - edgeInset, z });
    }
  }
  return candidates;
}

export function resolveFurnitureCollisions(activeId, placement, placements, angle = 0) {
  const desired = clampPlacementToZones(activeId, placement, angle);
  if (isPlacementValid(activeId, desired, angle, placements)) return desired;
  const tried = new Set();
  let best = clampPlacementToZones(activeId, desired, angle);
  let bestDistance = Infinity;
  for (const candidate of candidatePlacements(activeId, desired, angle, placements)) {
    const clamped = clampPlacementToZones(activeId, candidate, angle);
    const key = `${clamped.x.toFixed(3)}:${clamped.z.toFixed(3)}`;
    if (tried.has(key)) continue;
    tried.add(key);
    if (!isPlacementValid(activeId, clamped, angle, placements)) continue;
    const dx = clamped.x - placement.x;
    const dz = clamped.z - placement.z;
    const dist = dx * dx + dz * dz;
    if (dist < bestDistance) {
      bestDistance = dist;
      best = clamped;
    }
  }
  return best;
}
