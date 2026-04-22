import * as THREE from 'https://unpkg.com/three@0.160.0/build/three.module.js';
import { GLTFLoader } from 'https://unpkg.com/three@0.160.0/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'https://unpkg.com/three@0.160.0/examples/jsm/loaders/DRACOLoader.js';
import {
  AVAILABLE_BAKED_ASSET_STEMS,
  DECOR_ASSETS,
  FURNITURE_ASSETS,
  HOZY_BAKED_ASSET_ROOT,
  FURNITURE_MODEL_TRANSFORMS,
  FURNITURE_ROTATION_OFFSETS,
  HOZY_ACCEPTANCE_BY_TIER,
  getHozyAssetRevision,
  HOZY_DECOR_TIERS,
  HOZY_FURNITURE_TIERS,
  HOZY_SHIP_APPROVED_FURNITURE_IDS,
  ROOM_SHELL_ASSET,
  shouldDebugHozyAssets,
  shouldUseHozyAssets,
  shouldUseHozyShell,
} from './hozy_asset_manifest.js?v=2026-04-22-cleanroom-124';
import {
  DECOR_DEFS,
  FURNITURE_DEFS,
  FURNITURE_GLTF_SWAP_ORDER,
  GLOBAL_ROOM_ANCHORS,
  HOZY_PLACEMENT,
  MATERIAL_MANIFESTS,
} from './room_contracts.js?v=2026-04-22-cleanroom-124';

const dracoLoader = new DRACOLoader();
dracoLoader.setDecoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/draco/');
const loader = new GLTFLoader();
loader.setDRACOLoader(dracoLoader);
const textureLoader = new THREE.TextureLoader();
const GENERATED_TEXTURE_ROOT = 'assets/generated';
const textureCache = new Map();
const warnedContracts = new Set();
const HOZY_ASSET_REVISION = getHozyAssetRevision();
const URL_PARAMS = globalThis.window ? new URLSearchParams(window.location.search) : new URLSearchParams();
const CLEAN_SLATE_LAYOUT_MODE = URL_PARAMS.get('layoutPreset') === 'clean-slate-v1';
// MUST match index.html: default-on unless `?shipImports=0`. The old `=== '1'`
// defaulted to false here while index defaulted to true — clean-slate then
// skipped all GLB swaps while the HUD still showed shipImports=1.
const SHIP_IMPORTS_MODE = URL_PARAMS.get('shipImports') !== '0';
const HERO_IMPORTS = new Set(
  (URL_PARAMS.get('heroImports') || '')
    .split(',')
    .map((value) => value.trim())
    .filter(Boolean),
);
const DECOR_IMPORTS = new Set(
  (URL_PARAMS.get('decorImports') || '')
    .split(',')
    .map((value) => value.trim())
    .filter(Boolean),
);
const SHIP_IMPORT_STRICT =
  SHIP_IMPORTS_MODE && HOZY_SHIP_APPROVED_FURNITURE_IDS && HOZY_SHIP_APPROVED_FURNITURE_IDS.size > 0;

function collectWallpaperMaterials(root) {
  const mats = new Set();
  root?.traverse?.((obj) => {
    if (!obj?.isMesh) return;
    const name = obj.name?.toLowerCase?.() || '';
    if (!name.includes('wall')) return;
    if (name.includes('wainscot') || name.includes('window')) return;
    const list = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of list) {
      if (mat) mats.add(mat);
    }
  });
  return [...mats];
}

function assetUrl(path) {
  if (!path || /^https?:\/\//i.test(path)) return path;
  const joiner = path.includes('?') ? '&' : '?';
  return `${path}${joiner}v=${encodeURIComponent(HOZY_ASSET_REVISION)}`;
}

const HOZY_SINGLE_ASSET_TIMEOUT_MS = 90000;

async function tryLoad(path) {
  try {
    const loadPromise = loader.loadAsync(assetUrl(path));
    const timeoutPromise = new Promise((_, reject) => {
      setTimeout(
        () => reject(new Error(`Hozy load timeout (${HOZY_SINGLE_ASSET_TIMEOUT_MS / 1000}s): ${path}`)),
        HOZY_SINGLE_ASSET_TIMEOUT_MS,
      );
    });
    return await Promise.race([loadPromise, timeoutPromise]);
  } catch (error) {
    console.warn(`Hozy asset load failed for ${path}:`, error);
    return null;
  }
}

function hideRefs(refs) {
  for (const ref of Object.values(refs || {})) {
    if (ref) ref.visible = false;
  }
}

function setShadowMode(root, {
  cast = false,
  receive = true,
  filter = null,
} = {}) {
  if (!root) return;
  root.traverse((obj) => {
    if (!obj?.isMesh) return;
    if (filter && !filter(obj)) return;
    obj.castShadow = cast;
    obj.receiveShadow = receive;
  });
}

function setShadowModeInclusive(root, {
  cast = true,
  receive = true,
  excludeFilter = null,
} = {}) {
  if (!root) return;
  root.traverse((obj) => {
    if (!obj?.isMesh) return;
    if (excludeFilter && excludeFilter(obj)) {
      obj.castShadow = false;
      obj.receiveShadow = receive;
      return;
    }
    obj.castShadow = cast;
    obj.receiveShadow = receive;
  });
}

/** Skip shadow casting on thin/transparent hero pieces so the sun still grounds solid wood. */
function shadowCastExcludeMesh(obj) {
  const n = (obj.name || '').toLowerCase();
  if (n.includes('glass') || n.includes('sheer') || n.includes('mirror')) return true;
  if (n.includes('curtain') || n.includes('valance') || n.includes('drape')) return true;
  return false;
}

function applyFurnitureShadowPolicy(root, id) {
  if (!root) return;
  const heroCastIds = new Set(['bed', 'bookshelf', 'dresser', 'desk', 'nightstand', 'desk_chair', 'plant']);
  if (!heroCastIds.has(id)) return;
  setShadowModeInclusive(root, { cast: true, receive: true, excludeFilter: shadowCastExcludeMesh });
}

/** Base-color / emissive maps must be sRGB for correct shading with ACES tone mapping. */
function normalizeImportedMaterials(root) {
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      const colorKeys = ['map', 'emissiveMap', 'sheenColorMap', 'specularColorMap'];
      const linearKeys = ['normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'bumpMap'];
      for (const key of colorKeys) {
        const tex = mat[key];
        if (tex && tex.isTexture) {
          tex.colorSpace = THREE.SRGBColorSpace;
          tex.needsUpdate = true;
        }
      }
      for (const key of linearKeys) {
        const tex = mat[key];
        if (tex && tex.isTexture) {
          tex.colorSpace = THREE.NoColorSpace;
          tex.needsUpdate = true;
        }
      }
      mat.needsUpdate = true;
    }
  });
}

/** Trimesh-export GLBs often ship one `geometry_0` mesh with COLOR_0 and no materials — enable tinting. */
function enableVertexColorMaterials(root) {
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry?.getAttribute) return;
    if (!obj.geometry.getAttribute('color')) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      if (!mat.isMeshStandardMaterial && !mat.isMeshPhysicalMaterial) continue;
      mat.vertexColors = true;
      if (!mat.map) mat.color.set(0xffffff);
      mat.needsUpdate = true;
    }
  });
}

function ensureUv2(root) {
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const uv = obj.geometry.getAttribute('uv');
    const uv2 = obj.geometry.getAttribute('uv2');
    if (uv && !uv2) {
      obj.geometry.setAttribute('uv2', new THREE.BufferAttribute(uv.array.slice(), uv.itemSize));
    }
  });
}

function createCanvasNoiseMap(hex = 0xe8d5c4, w = 96, h = 96) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  const r = (hex >> 16) & 0xff;
  const g = (hex >> 8) & 0xff;
  const b = hex & 0xff;
  const img = ctx.createImageData(w, h);
  for (let i = 0; i < img.data.length; i += 4) {
    const n = (Math.random() - 0.5) * 18;
    img.data[i] = Math.max(0, Math.min(255, r + n));
    img.data[i + 1] = Math.max(0, Math.min(255, g + n * 0.85));
    img.data[i + 2] = Math.max(0, Math.min(255, b + n * 0.75));
    img.data[i + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(canvas);
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/** Flat sRGB fallback when a manifest map fails to load — avoids TV-static noise on TRELLIS props. */
function createSolidColorTexture(hex = 0xe8d5c4, w = 4, h = 4) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext('2d');
  const c = new THREE.Color(hex);
  ctx.fillStyle = `rgb(${Math.round(c.r * 255)},${Math.round(c.g * 255)},${Math.round(c.b * 255)})`;
  ctx.fillRect(0, 0, w, h);
  const tex = new THREE.CanvasTexture(canvas);
  tex.flipY = false;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

const HOZY_TEXTURE_LOAD_TIMEOUT_MS = 25000;

function loadMap(path, colorSpace) {
  const resolvedPath = assetUrl(path);
  const cacheKey = `${resolvedPath}:${colorSpace}`;
  if (!textureCache.has(cacheKey)) {
    textureCache.set(cacheKey, new Promise((resolve) => {
      let finished = false;
      const done = (v) => {
        if (finished) return;
        finished = true;
        resolve(v);
      };
      const tid = setTimeout(() => {
        console.warn('[hozy] Texture load timeout:', resolvedPath);
        done(null);
      }, HOZY_TEXTURE_LOAD_TIMEOUT_MS);
      textureLoader.load(
        resolvedPath,
        (tex) => {
          clearTimeout(tid);
          tex.flipY = false;
          tex.colorSpace = colorSpace;
          tex.needsUpdate = true;
          done(tex);
        },
        undefined,
        () => {
          clearTimeout(tid);
          done(null);
        },
      );
    }));
  }
  return textureCache.get(cacheKey);
}

async function applyBakedMaps(root, stem) {
  if (!AVAILABLE_BAKED_ASSET_STEMS.has(stem)) return;
  const [normalMap, aoMap, roughnessMap] = await Promise.all([
    loadMap(`${HOZY_BAKED_ASSET_ROOT}/${stem}_normal.png`, THREE.NoColorSpace),
    loadMap(`${HOZY_BAKED_ASSET_ROOT}/${stem}_ao.png`, THREE.NoColorSpace),
    loadMap(`${HOZY_BAKED_ASSET_ROOT}/${stem}_roughness.png`, THREE.NoColorSpace),
  ]);
  if (!normalMap && !aoMap && !roughnessMap) return;
  ensureUv2(root);
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    // Fringe/tassel geometry has incompatible UV layout — skip baked spatial maps
    // to avoid darkened or patchy fringe appearance.
    const nameL = (obj.name || '').toLowerCase();
    if (nameL.startsWith('fringe')) return;
    const hasVertexColorAttr = !!obj.geometry?.getAttribute?.('color');
    // TRELLIS hero props use COLOR_0 + generated triplanar UVs; baked maps were
    // authored for a different unwrap. Applying them yields muddy AO, wrong
    // normals, and "dirty" streaks under spot lights.
    if (hasVertexColorAttr) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      if (normalMap) {
        mat.normalMap = normalMap;
        if (mat.normalScale?.set) mat.normalScale.set(0.45, 0.45);
      }
      if (aoMap) {
        mat.aoMap = aoMap;
        mat.aoMapIntensity = 0.45;
      }
      if (roughnessMap) {
        mat.roughnessMap = roughnessMap;
      }
      mat.needsUpdate = true;
    }
  });
}

function nameIncludes(value, needles) {
  const lower = value?.toLowerCase?.() || '';
  return needles.some((needle) => lower.includes(needle));
}

function setMaterialValue(mat, key, value) {
  if (!mat) return;
  if (key === 'color') {
    mat.color?.set?.(value);
    return;
  }
  mat[key] = value;
}

function applyGeneratedMap(mat, map, {
  transparent = false,
  opacity = 1,
  alphaTest = 0,
  depthWrite = true,
  side = THREE.FrontSide,
} = {}) {
  if (!mat || !map) return;
  mat.map = map;
  mat.color?.set?.(0xffffff);
  mat.transparent = transparent;
  mat.opacity = opacity;
  mat.alphaTest = alphaTest;
  mat.depthWrite = depthWrite;
  mat.side = side;
  mat.needsUpdate = true;
}

async function applyGeneratedTextures(root, id) {
  // Legacy texture heuristics were fighting the authored Hozy pipeline.
  // Keep the function for future fallback use, but do not override the
  // contract-driven materials on the production path.
  return;
  if (id === 'bed') {
    const [woodDark, quiltSoftPink, sheerPink, bowPrint] = await Promise.all([
      loadMap(`${GENERATED_TEXTURE_ROOT}/wood_dark.png`, THREE.SRGBColorSpace),
      loadMap(`${GENERATED_TEXTURE_ROOT}/quilt_soft_pink.png`, THREE.SRGBColorSpace),
      loadMap(`${GENERATED_TEXTURE_ROOT}/sheer_pink.png`, THREE.SRGBColorSpace),
      loadMap(`${GENERATED_TEXTURE_ROOT}/bow_print.png`, THREE.SRGBColorSpace),
    ]);
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const meshName = obj.name?.toLowerCase?.() || '';
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const mat of mats) {
        if (!mat) continue;
        const materialName = mat.name?.toLowerCase?.() || '';
        if (nameIncludes(meshName, ['glass', 'gold', 'finial', 'tie']) || nameIncludes(materialName, ['glass', 'gold'])) {
          continue;
        }
        if (nameIncludes(meshName, ['curtainleftinner', 'curtainrightinner', 'canopytop']) || nameIncludes(materialName, ['sheer'])) {
          applyGeneratedMap(mat, sheerPink, {
            transparent: true,
            opacity: 0.38,
            alphaTest: 0.05,
            depthWrite: false,
            side: THREE.DoubleSide,
          });
          continue;
        }
        if (nameIncludes(meshName, ['curtainleftouter', 'curtainrightouter', 'valance', 'quiltfold']) || nameIncludes(materialName, ['bow'])) {
          applyGeneratedMap(mat, bowPrint);
          continue;
        }
        if (nameIncludes(meshName, ['quilt', 'headinset', 'pillow']) || nameIncludes(materialName, ['quilt', 'cream'])) {
          applyGeneratedMap(mat, quiltSoftPink);
          continue;
        }
        if (nameIncludes(meshName, ['base', 'headboard', 'footboard', 'post', 'rail']) || nameIncludes(materialName, ['wood'])) {
          applyGeneratedMap(mat, woodDark);
        }
      }
    });
    return;
  }

  if (id === 'dresser') {
    const [paintedBlush, woodDark] = await Promise.all([
      loadMap(`${GENERATED_TEXTURE_ROOT}/painted_blush.png`, THREE.SRGBColorSpace),
      loadMap(`${GENERATED_TEXTURE_ROOT}/wood_dark.png`, THREE.SRGBColorSpace),
    ]);
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const meshName = obj.name?.toLowerCase?.() || '';
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const mat of mats) {
        if (!mat) continue;
        const materialName = mat.name?.toLowerCase?.() || '';
        if (nameIncludes(meshName, ['glass']) || nameIncludes(materialName, ['glass'])) {
          continue;
        }
        if (nameIncludes(meshName, ['body']) || nameIncludes(materialName, ['blush'])) {
          applyGeneratedMap(mat, paintedBlush);
          continue;
        }
        if (nameIncludes(meshName, ['drawer', 'leg', 'mirrorbase', 'mirrorsupport', 'mirrorframe', 'top']) || nameIncludes(materialName, ['wood', 'trim'])) {
          applyGeneratedMap(mat, woodDark);
        }
      }
    });
  }
}

function matchManifestSlot(obj, mat, slot) {
  const meshName = obj.name?.toLowerCase?.() || '';
  const materialName = mat.name?.toLowerCase?.() || '';
  return slot.match?.some((needle) => meshName.includes(needle) || materialName.includes(needle));
}

function logFurnitureMeshManifestCoverage(root, assetId) {
  if (!shouldDebugHozyAssets() || !root) return;
  const manifest = MATERIAL_MANIFESTS[assetId];
  if (!manifest?.slots?.length) return;
  const rows = [];
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    const meshName = obj.name || '(unnamed)';
    for (const mat of mats) {
      if (!mat) continue;
      const hits = [];
      for (const slot of manifest.slots) {
        if (matchManifestSlot(obj, mat, slot)) hits.push(slot.id);
      }
      rows.push({
        mesh: meshName,
        material: mat.name || '',
        matchedSlots: hits.length ? hits.join(',') : '—none—',
      });
    }
  });
  console.groupCollapsed(`[hozy-debug] mesh manifest coverage ${assetId}`);
  console.table(rows);
  console.groupEnd();
}

async function applyMaterialManifest(root, assetId) {
  const manifest = MATERIAL_MANIFESTS[assetId];
  if (!manifest?.slots?.length) return;
  const matchedSlots = new Set();

  for (const slot of manifest.slots) {
    const loadedTextures = {};
    if (slot.textures) {
      for (const [mapKey, path] of Object.entries(slot.textures)) {
        const colorSpace = mapKey === 'map' || mapKey === 'emissiveMap'
          ? THREE.SRGBColorSpace
          : THREE.NoColorSpace;
        let tex = await loadMap(path, colorSpace);
        if (!tex && mapKey === 'map') {
          const hex = slot.material?.color != null
            ? new THREE.Color(slot.material.color).getHex()
            : 0xe8d5c4;
          tex = manifest.materialContract === 'trellis-vertex-color'
            ? createSolidColorTexture(hex)
            : createCanvasNoiseMap(hex);
        }
        loadedTextures[mapKey] = tex;
      }
    }

    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const mat of mats) {
        if (!mat || !matchManifestSlot(obj, mat, slot)) continue;
        matchedSlots.add(slot.id);
        for (const [mapKey, tex] of Object.entries(loadedTextures)) {
          if (!tex) continue;
          mat[mapKey] = tex;
        }
        if (loadedTextures.map && (
          mat.isMeshStandardMaterial || mat.isMeshPhysicalMaterial
          || mat.isMeshLambertMaterial || mat.isMeshPhongMaterial
        )) {
          mat.vertexColors = false;
        }
        for (const [key, value] of Object.entries(slot.material || {})) {
          setMaterialValue(mat, key, value);
        }
        mat.needsUpdate = true;
      }
    });
  }

  if (manifest.requiredSlots?.length && manifest.materialContract !== 'trellis-vertex-color') {
    const missing = manifest.requiredSlots.filter((slotId) => !matchedSlots.has(slotId));
    if (missing.length) {
      console.warn(`[hozy-contract] ${assetId} missing material slots: ${missing.join(', ')}`);
    }
  } else if (manifest.requiredSlots?.length && manifest.materialContract === 'trellis-vertex-color' && shouldDebugHozyAssets()) {
    const missing = manifest.requiredSlots.filter((slotId) => !matchedSlots.has(slotId));
    if (missing.length) {
      console.warn(`[hozy-contract] ${assetId} missing material slots (trellis): ${missing.join(', ')}`);
    }
  }
}

function pickFallbackDiffuseMapPath(assetId) {
  const slots = MATERIAL_MANIFESTS[assetId]?.slots;
  if (!slots?.length) return `${GENERATED_TEXTURE_ROOT}/wood_cream.png`;
  let path = `${GENERATED_TEXTURE_ROOT}/wood_cream.png`;
  for (const slot of slots) {
    if (slot.textures?.map) path = slot.textures.map;
  }
  return path;
}

/** GLB nodes whose names do not hit manifest slots still need a base map when UVs exist. */
async function applyUnmappedMeshDiffuseTextures(root, assetId) {
  if (!root || !assetId) return;
  const manifest = MATERIAL_MANIFESTS[assetId];
  if (!manifest?.slots?.length) return;
  // TRELLIS furniture uses COLOR_0 as albedo; triplanar UVs exist only for optional tooling.
  // Assigning a tiling map here replaces vertex colors → near-black / wrong silhouettes under PBR.
  if (manifest.materialContract === 'trellis-vertex-color') return;
  const path = pickFallbackDiffuseMapPath(assetId);
  let tex = await loadMap(path, THREE.SRGBColorSpace);
  if (!tex) tex = createSolidColorTexture(0xe8d5c4);
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    // Only apply a map when UV coordinates actually exist — without UVs the texture
    // renders as a single texel (UV 0,0) and overwrites functional vertex colors.
    const hasUV = !!obj.geometry.getAttribute?.('uv');
    if (!hasUV) return;
    const hasColorAttr = !!obj.geometry.getAttribute?.('color');
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      const isStd = mat.isMeshStandardMaterial || mat.isMeshPhysicalMaterial
        || mat.isMeshLambertMaterial || mat.isMeshPhongMaterial;
      if (!isStd) continue;
      if (mat.map) continue;
      if (mat.vertexColors && hasColorAttr && manifest?.materialContract !== 'trellis-vertex-color') {
        continue;
      }
      const n = (obj.name || '').toLowerCase();
      const mn = (mat.name || '').toLowerCase();
      if (n.includes('glass') || mn.includes('glass')) continue;
      if (mat.transparent && mat.opacity < 0.12) continue;
      const em = mat.emissive;
      const ei = Number(mat.emissiveIntensity) || 0;
      if (em && em.getHex && em.getHex() > 0x040404 && ei > 0.45) continue;
      mat.map = tex;
      mat.color?.set?.(0xffffff);
      mat.vertexColors = false;
      mat.needsUpdate = true;
    }
  });
}

/** TRELLIS vertex-colour meshes: matte them out and clamp metalness/IBL so the
 * room doesn't read as a glossy showroom (Phase 4). Roughness floor raised from
 * 0.76 -> 0.92, metalness clamped to <=0.02, envMapIntensity capped at 0.30. */
function applyTrellisVertexColorReadability(root, assetId) {
  const manifest = MATERIAL_MANIFESTS[assetId];
  if (manifest?.materialContract !== 'trellis-vertex-color' || !root) return;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      if (!mat.isMeshStandardMaterial && !mat.isMeshPhysicalMaterial
        && !mat.isMeshLambertMaterial && !mat.isMeshPhongMaterial) {
        continue;
      }
      mat.roughness = Math.max(Number(mat.roughness) || 0, 0.92);
      if (typeof mat.metalness === 'number') mat.metalness = Math.min(mat.metalness, 0.02);
      if (typeof mat.envMapIntensity === 'number') {
        mat.envMapIntensity = Math.min(Math.max(mat.envMapIntensity, 0.18), 0.30);
      }
      mat.needsUpdate = true;
    }
  });
}

function validateUvCoverage(root, assetId) {
  const manifest = MATERIAL_MANIFESTS[assetId];
  if (manifest?.materialContract === 'trellis-vertex-color') return;
  let missingUv = 0;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    if (!obj.geometry.getAttribute?.('uv')) missingUv++;
  });
  if (missingUv) {
    console.warn(`[hozy-contract] ${assetId} has ${missingUv} mesh(es) without UVs`);
  }
}

function ensureAnchor(root, anchorName, position) {
  let anchor = root.getObjectByName(anchorName);
  if (!anchor) {
    anchor = new THREE.Object3D();
    anchor.name = anchorName;
    root.add(anchor);
  }
  anchor.position.set(position[0], position[1], position[2]);
  anchor.userData.isHozyAnchor = true;
  return anchor;
}

function ensureContractAnchors(root, assetId, anchorDefs) {
  for (const [anchorName, position] of Object.entries(anchorDefs || {})) {
    ensureAnchor(root, anchorName, position);
  }
  if (assetId === 'room_shell') {
    for (const [anchorName, position] of Object.entries(GLOBAL_ROOM_ANCHORS)) {
      ensureAnchor(root, anchorName, position);
    }
  }
}

function pruneShellCameraBlockers(root) {
  const removePatterns = [
    'ceilingmedallion',
    'windowreveal',
    'windowcurtain',
    'windowvalance',
    'windowframe',
    'windowmullion',
    'windowglass',
    // Back-wall decorative wainscot panels that appear as "window panes" to the camera
    'backpanel',
    'backpanelinner',
    'backpanelouter',
    // Stray window-sill mesh that overlaps procedural geometry
    'windowsill',
  ];
  const doomed = [];
  root.traverse((obj) => {
    const name = obj?.name?.toLowerCase?.() || '';
    if (!name) return;
    if (removePatterns.some((pattern) => name.includes(pattern))) {
      doomed.push(obj);
    }
  });
  for (const obj of doomed) {
    if (obj?.parent) obj.parent.remove(obj);
  }
}

function applyHozyAdapter(id, root) {
  const adj = HOZY_PLACEMENT[id];
  if (!adj || !root) return;
  if (adj.position) {
    root.position.x += adj.position[0] || 0;
    root.position.y += adj.position[1] || 0;
    root.position.z += adj.position[2] || 0;
  }
  if (adj.rotation) {
    root.rotation.x += adj.rotation[0] || 0;
    root.rotation.y += adj.rotation[1] || 0;
    root.rotation.z += adj.rotation[2] || 0;
  }
  if (adj.scale != null && adj.scale !== 1) {
    root.scale.multiplyScalar(adj.scale);
  }
}

function pruneFurnitureCameraBlockers(root, id) {
  if (id !== 'bed' || !root) return;
  const removePatterns = [
    'curtainrightouter',
    'curtainrightinner',
    'tierightcenter',
    'tierightwing',
  ];
  const doomed = [];
  root.traverse((obj) => {
    const name = obj?.name?.toLowerCase?.() || '';
    if (!name) return;
    if (removePatterns.some((pattern) => name.includes(pattern))) {
      doomed.push(obj);
    }
  });
  for (const obj of doomed) {
    if (obj?.parent) obj.parent.remove(obj);
  }
}

function nameMatchesExportArtifact(lower, needles) {
  return needles.some((needle) => lower.includes(needle));
}

/**
 * Per-furniture optional geometry surgery. The Hozy hero meshes are exported as
 * a single `geometry_0` mesh with vertex colors, so we cannot prune unwanted
 * sub-objects (e.g. the stray vase baked into the dresser) by node name. As a
 * fallback we drop triangles whose centroid lies in any configured *local*
 * (pre-Z-up rotation) AABB.
 *
 * Boxes use the original GLB authoring space — Z-up where Z is height. Read
 * GLB bboxes via `tools/inspect_hozy_glbs.py` then narrow the box around the
 * unwanted region observed in-engine with `?hozyDebug=1`.
 */
const FURNITURE_GEOMETRY_PRUNE_BOXES = {
  // Boxes are in raw GLB authoring space (Z-up where Z is height for furniture).
  // Read GLB bboxes via `tools/inspect_hozy_glbs.py` and tighten with `?hozyDebug=1`.
  // Dresser bbox: x[-.50,.50], y[-.21,.21], z[-.43,.43].
  // The "extra vase / artifact at the corner" is a small bake bump beneath the
  // dresser's right side. We drop a thin slab along the bottom-right Y/Z corner
  // — narrow enough not to take legs, wide enough to catch the bump.
  dresser: [
    // Bottom-right corner bake bump.
    { min: [0.34, -0.21, -0.43], max: [0.51, -0.05, -0.18] },
    // Front-right small statuette / urn baked into the dresser body — visible
    // as a small cream blob beside the dresser in screenshot 1. Conservative
    // box around the front-right edge from mid-height down.
    { min: [0.36, -0.21, -0.30], max: [0.51, 0.00, 0.10] },
  ],
  // Plant bbox: x[-.5,.5], y[-.5,.5], z[-.5,.5] (cube; Z is height in authoring).
  // Trim the very-bottom slice that pokes through the floor as a stray scrap.
  plant: [
    { min: [-0.50, -0.50, -0.50], max: [0.50, 0.50, -0.46] },
  ],
};

/**
 * Drop disjoint geometry "islands" that are clearly Trellis billboard cards —
 * thin slabs floating beside a stuffie or behind a plant. The algorithm:
 *
 *   1. Build connected components by shared vertex index.
 *   2. Identify the largest component (the main body).
 *   3. For each non-main component compute its bbox: drop it if it's either
 *      THIN (min_dim/max_dim below `thinness`) or TINY (<10% of main tris).
 *   4. Hard cap the total fraction dropped via `maxFractionDropped` so a bad
 *      threshold can never gut the whole asset.
 *
 * Returns the number of triangles dropped, or `false` if it bailed.
 */
function pruneFlatBillboardTriangles(geometry, opts = {}) {
  const thinness = opts.thinness ?? 0.06;
  const minTris = opts.minTris ?? 3;
  const maxFractionDropped = opts.maxFractionDropped ?? 0.35;
  if (!geometry) return false;
  const pos = geometry.getAttribute('position');
  if (!pos) return false;
  const idxAttr = geometry.getIndex();
  const triCount = idxAttr ? Math.floor(idxAttr.count / 3) : Math.floor(pos.count / 3);
  if (triCount < minTris * 2) return false;
  const getIdx = (t, v) => (idxAttr ? idxAttr.getX(t * 3 + v) : t * 3 + v);

  // Vertex index -> list of triangles using it.
  const v2t = new Map();
  for (let t = 0; t < triCount; t++) {
    for (let v = 0; v < 3; v++) {
      const vi = getIdx(t, v);
      let arr = v2t.get(vi);
      if (!arr) { arr = []; v2t.set(vi, arr); }
      arr.push(t);
    }
  }

  // BFS connected components by shared-vertex adjacency.
  const triGroup = new Int32Array(triCount).fill(-1);
  let groupId = 0;
  const stack = [];
  for (let t0 = 0; t0 < triCount; t0++) {
    if (triGroup[t0] !== -1) continue;
    triGroup[t0] = groupId;
    stack.length = 0;
    stack.push(t0);
    while (stack.length) {
      const cur = stack.pop();
      for (let v = 0; v < 3; v++) {
        const vi = getIdx(cur, v);
        const adj = v2t.get(vi);
        if (!adj) continue;
        for (let k = 0; k < adj.length; k++) {
          const at = adj[k];
          if (triGroup[at] === -1) { triGroup[at] = groupId; stack.push(at); }
        }
      }
    }
    groupId++;
  }
  if (groupId < 2) return false;

  // Compute per-group bbox + tri count.
  const groups = new Array(groupId);
  for (let i = 0; i < groupId; i++) {
    groups[i] = { mn: [Infinity, Infinity, Infinity], mx: [-Infinity, -Infinity, -Infinity], n: 0 };
  }
  for (let t = 0; t < triCount; t++) {
    const g = groups[triGroup[t]];
    g.n++;
    for (let v = 0; v < 3; v++) {
      const vi = getIdx(t, v);
      const x = pos.getX(vi), y = pos.getY(vi), z = pos.getZ(vi);
      if (x < g.mn[0]) g.mn[0] = x; if (y < g.mn[1]) g.mn[1] = y; if (z < g.mn[2]) g.mn[2] = z;
      if (x > g.mx[0]) g.mx[0] = x; if (y > g.mx[1]) g.mx[1] = y; if (z > g.mx[2]) g.mx[2] = z;
    }
  }

  // Largest group = main body.
  let mainSize = 0, mainGroup = -1;
  for (let i = 0; i < groupId; i++) {
    if (groups[i].n > mainSize) { mainSize = groups[i].n; mainGroup = i; }
  }

  // Decide which non-main groups to drop.
  const toDrop = new Set();
  for (let i = 0; i < groupId; i++) {
    if (i === mainGroup) continue;
    const g = groups[i];
    const sx = g.mx[0] - g.mn[0], sy = g.mx[1] - g.mn[1], sz = g.mx[2] - g.mn[2];
    const mx = Math.max(sx, sy, sz, 1e-6);
    const mn = Math.min(sx, sy, sz);
    const thin = mn / mx < thinness;
    const small = g.n < mainSize * 0.10;
    if (thin || small) toDrop.add(i);
  }
  if (!toDrop.size) return false;

  let droppedTris = 0;
  const keepIdx = [];
  for (let t = 0; t < triCount; t++) {
    if (toDrop.has(triGroup[t])) { droppedTris++; continue; }
    keepIdx.push(getIdx(t, 0), getIdx(t, 1), getIdx(t, 2));
  }
  if (droppedTris / triCount > maxFractionDropped) return false;
  const newIdx = pos.count > 65535 ? new Uint32Array(keepIdx) : new Uint16Array(keepIdx);
  geometry.setIndex(new THREE.BufferAttribute(newIdx, 1));
  geometry.computeVertexNormals();
  return droppedTris;
}

const BILLBOARD_PRUNE_OVERRIDES = {
  plant: { thinness: 0.07 },
  dresser: { thinness: 0.06 },
  desk: { thinness: 0.06 },
  bookshelf: { thinness: 0.06 },
  desk_chair: { thinness: 0.05 },
  nightstand: { thinness: 0.05 },
  // bed: intentionally omitted — connected-component billboard prune can
  // mis-classify thin headboard / rail geometry on the single-mesh Trellis bed
  // and strip most of the asset (reads as "missing bed" in-engine).
};

function applyBillboardPrune(root, id) {
  if (!root) return;
  const opts = BILLBOARD_PRUNE_OVERRIDES[id];
  if (!opts) return;
  let totalDropped = 0;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const dropped = pruneFlatBillboardTriangles(obj.geometry, opts);
    if (typeof dropped === 'number') totalDropped += dropped;
  });
  if (totalDropped && shouldDebugHozyAssets()) {
    console.info(`[hozy-billboard] ${id}: dropped ${totalDropped} triangles`);
  }
}

/**
 * Drop axis-aligned "billboard slab" triangles welded into the main mesh —
 * the kind that connected-component pruning misses. A triangle is dropped if:
 *
 *   - its centroid is far from the local bbox center on at least one axis
 *     (`> centerOffset * halfSize`), AND
 *   - its face normal is roughly axis-aligned (the dominant component of |n|
 *     exceeds `axisAlign`), AND
 *   - the dominant normal axis matches the centroid-far axis (i.e. a flat
 *     slab perpendicular to the offset direction — billboard signature).
 *
 * Tuned conservatively: `maxFractionDropped` caps damage so a bad threshold
 * can never gut the whole asset.
 */
function pruneSlabFar(geometry, opts = {}) {
  const centerOffset = opts.centerOffset ?? 0.55;
  const axisAlign = opts.axisAlign ?? 0.85;
  const maxFractionDropped = opts.maxFractionDropped ?? 0.30;
  if (!geometry) return false;
  const pos = geometry.getAttribute('position');
  if (!pos) return false;
  const idxAttr = geometry.getIndex();
  const triCount = idxAttr ? Math.floor(idxAttr.count / 3) : Math.floor(pos.count / 3);
  if (triCount < 6) return false;
  const getIdx = (t, v) => (idxAttr ? idxAttr.getX(t * 3 + v) : t * 3 + v);

  // Local bbox + center.
  let minX = Infinity, minY = Infinity, minZ = Infinity;
  let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    if (x < minX) minX = x; if (y < minY) minY = y; if (z < minZ) minZ = z;
    if (x > maxX) maxX = x; if (y > maxY) maxY = y; if (z > maxZ) maxZ = z;
  }
  const cx0 = (minX + maxX) / 2, cy0 = (minY + maxY) / 2, cz0 = (minZ + maxZ) / 2;
  const hx = Math.max((maxX - minX) / 2, 1e-6);
  const hy = Math.max((maxY - minY) / 2, 1e-6);
  const hz = Math.max((maxZ - minZ) / 2, 1e-6);

  const keepIdx = [];
  let droppedTris = 0;
  const ax = new Float32Array(3), bx = new Float32Array(3), cv = new Float32Array(3);
  for (let t = 0; t < triCount; t++) {
    const i0 = getIdx(t, 0), i1 = getIdx(t, 1), i2 = getIdx(t, 2);
    ax[0] = pos.getX(i0); ax[1] = pos.getY(i0); ax[2] = pos.getZ(i0);
    bx[0] = pos.getX(i1); bx[1] = pos.getY(i1); bx[2] = pos.getZ(i1);
    cv[0] = pos.getX(i2); cv[1] = pos.getY(i2); cv[2] = pos.getZ(i2);
    // Triangle centroid & face normal.
    const ccx = (ax[0] + bx[0] + cv[0]) / 3;
    const ccy = (ax[1] + bx[1] + cv[1]) / 3;
    const ccz = (ax[2] + bx[2] + cv[2]) / 3;
    const e1x = bx[0] - ax[0], e1y = bx[1] - ax[1], e1z = bx[2] - ax[2];
    const e2x = cv[0] - ax[0], e2y = cv[1] - ax[1], e2z = cv[2] - ax[2];
    let nx = e1y * e2z - e1z * e2y;
    let ny = e1z * e2x - e1x * e2z;
    let nz = e1x * e2y - e1y * e2x;
    const nlen = Math.hypot(nx, ny, nz) || 1;
    nx /= nlen; ny /= nlen; nz /= nlen;
    const anx = Math.abs(nx), any = Math.abs(ny), anz = Math.abs(nz);
    const dominantNormal = anx > any && anx > anz ? 'x' : (any > anz ? 'y' : 'z');
    const dominantMag = Math.max(anx, any, anz);
    if (dominantMag < axisAlign) { keepIdx.push(i0, i1, i2); continue; }
    // Centroid offset along the dominant normal axis (normalized to bbox half).
    const offsetNorm = dominantNormal === 'x' ? Math.abs(ccx - cx0) / hx
      : dominantNormal === 'y' ? Math.abs(ccy - cy0) / hy
      : Math.abs(ccz - cz0) / hz;
    if (offsetNorm < centerOffset) { keepIdx.push(i0, i1, i2); continue; }
    // Slab signature: axis-aligned face perpendicular to a far-from-center
    // direction. Drop it.
    droppedTris++;
  }
  if (!droppedTris) return false;
  if (droppedTris / triCount > maxFractionDropped) return false;
  const newIdx = pos.count > 65535 ? new Uint32Array(keepIdx) : new Uint16Array(keepIdx);
  geometry.setIndex(new THREE.BufferAttribute(newIdx, 1));
  geometry.computeVertexNormals();
  return droppedTris;
}

const SLAB_PRUNE_OVERRIDES = {
  plant: { centerOffset: 0.40, axisAlign: 0.70, maxFractionDropped: 0.45 },
  dresser: { centerOffset: 0.60, axisAlign: 0.85, maxFractionDropped: 0.25 },
  desk_chair: { centerOffset: 0.55, axisAlign: 0.85, maxFractionDropped: 0.30 },
};

/**
 * Sledgehammer last-resort: drop triangles whose centroid sits beyond an
 * `outlierMul × bbox-half` radius from the model's per-axis center on ALL
 * three axes. Catches welded billboard cards that aren't axis-aligned enough
 * for `pruneSlabFar`.
 */
function pruneOutlierTriangles(geometry, opts = {}) {
  const outlierMul = opts.outlierMul ?? 0.85;
  const maxFractionDropped = opts.maxFractionDropped ?? 0.20;
  if (!geometry) return false;
  const pos = geometry.getAttribute('position');
  if (!pos) return false;
  const idxAttr = geometry.getIndex();
  const triCount = idxAttr ? Math.floor(idxAttr.count / 3) : Math.floor(pos.count / 3);
  if (triCount < 6) return false;
  const getIdx = (t, v) => (idxAttr ? idxAttr.getX(t * 3 + v) : t * 3 + v);
  let minX = Infinity, minY = Infinity, minZ = Infinity;
  let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    if (x < minX) minX = x; if (y < minY) minY = y; if (z < minZ) minZ = z;
    if (x > maxX) maxX = x; if (y > maxY) maxY = y; if (z > maxZ) maxZ = z;
  }
  const cx0 = (minX + maxX) / 2, cy0 = (minY + maxY) / 2, cz0 = (minZ + maxZ) / 2;
  const hx = Math.max((maxX - minX) / 2, 1e-6);
  const hy = Math.max((maxY - minY) / 2, 1e-6);
  const hz = Math.max((maxZ - minZ) / 2, 1e-6);
  const keepIdx = [];
  let droppedTris = 0;
  for (let t = 0; t < triCount; t++) {
    const i0 = getIdx(t, 0), i1 = getIdx(t, 1), i2 = getIdx(t, 2);
    const ccx = (pos.getX(i0) + pos.getX(i1) + pos.getX(i2)) / 3;
    const ccy = (pos.getY(i0) + pos.getY(i1) + pos.getY(i2)) / 3;
    const ccz = (pos.getZ(i0) + pos.getZ(i1) + pos.getZ(i2)) / 3;
    const ox = Math.abs(ccx - cx0) / hx;
    const oy = Math.abs(ccy - cy0) / hy;
    const oz = Math.abs(ccz - cz0) / hz;
    // Outlier signature: triangle sits far from center on at least two axes
    // (i.e. it's a leaf card pushed to one corner of the bbox cube). Single-
    // axis outliers tend to be legitimate top/bottom geometry.
    let farAxes = 0;
    if (ox > outlierMul) farAxes++;
    if (oy > outlierMul) farAxes++;
    if (oz > outlierMul) farAxes++;
    if (farAxes >= 2) { droppedTris++; continue; }
    keepIdx.push(i0, i1, i2);
  }
  if (!droppedTris) return false;
  if (droppedTris / triCount > maxFractionDropped) return false;
  const newIdx = pos.count > 65535 ? new Uint32Array(keepIdx) : new Uint16Array(keepIdx);
  geometry.setIndex(new THREE.BufferAttribute(newIdx, 1));
  geometry.computeVertexNormals();
  return droppedTris;
}

const OUTLIER_PRUNE_OVERRIDES = {
  plant: { outlierMul: 0.80, maxFractionDropped: 0.30 },
};

function applyOutlierPrune(root, id) {
  const opts = OUTLIER_PRUNE_OVERRIDES[id];
  if (!opts || !root) return;
  let totalDropped = 0;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const dropped = pruneOutlierTriangles(obj.geometry, opts);
    if (typeof dropped === 'number') totalDropped += dropped;
  });
  if (totalDropped && shouldDebugHozyAssets()) {
    console.info(`[hozy-outlier] ${id}: dropped ${totalDropped} triangles`);
  }
}

function applySlabPrune(root, id) {
  if (!root) return;
  const opts = SLAB_PRUNE_OVERRIDES[id];
  if (!opts) return;
  let totalDropped = 0;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const dropped = pruneSlabFar(obj.geometry, opts);
    if (typeof dropped === 'number') totalDropped += dropped;
  });
  if (totalDropped && shouldDebugHozyAssets()) {
    console.info(`[hozy-slab] ${id}: dropped ${totalDropped} triangles`);
  }
}

function pruneGeometryByLocalBoxes(geometry, boxes) {
  if (!geometry || !boxes?.length) return false;
  const pos = geometry.getAttribute?.('position');
  if (!pos) return false;
  const idxAttr = geometry.getIndex();
  const triCount = idxAttr ? Math.floor(idxAttr.count / 3) : Math.floor(pos.count / 3);
  const keepIdx = [];
  let droppedTris = 0;
  const cx = (a, b, c) => (a + b + c) / 3;
  const inAnyBox = (x, y, z) => boxes.some((bx) => (
    x >= bx.min[0] && x <= bx.max[0]
    && y >= bx.min[1] && y <= bx.max[1]
    && z >= bx.min[2] && z <= bx.max[2]
  ));
  for (let t = 0; t < triCount; t++) {
    const i0 = idxAttr ? idxAttr.getX(t * 3) : t * 3;
    const i1 = idxAttr ? idxAttr.getX(t * 3 + 1) : t * 3 + 1;
    const i2 = idxAttr ? idxAttr.getX(t * 3 + 2) : t * 3 + 2;
    const x = cx(pos.getX(i0), pos.getX(i1), pos.getX(i2));
    const y = cx(pos.getY(i0), pos.getY(i1), pos.getY(i2));
    const z = cx(pos.getZ(i0), pos.getZ(i1), pos.getZ(i2));
    if (inAnyBox(x, y, z)) {
      droppedTris++;
      continue;
    }
    keepIdx.push(i0, i1, i2);
  }
  if (!droppedTris) return false;
  const newIdxArray = pos.count > 65535 ? new Uint32Array(keepIdx) : new Uint16Array(keepIdx);
  geometry.setIndex(new THREE.BufferAttribute(newIdxArray, 1));
  geometry.computeVertexNormals();
  return true;
}

function applyFurnitureGeometryPrune(root, id) {
  const boxes = FURNITURE_GEOMETRY_PRUNE_BOXES[id];
  if (!boxes?.length || !root) return;
  let totalDropped = 0;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    if (pruneGeometryByLocalBoxes(obj.geometry, boxes)) totalDropped++;
  });
  if (totalDropped && shouldDebugHozyAssets()) {
    console.info(`[hozy-prune] ${id}: dropped triangles in ${totalDropped} mesh(es)`);
  }
}

/**
 * Per-furniture cosmetic tint multiplied into mat.color so single-mesh GLBs
 * with garish vertex colors read as a coherent palette. Multiplicative — keep
 * values close to white to preserve underlying tone.
 */
const FURNITURE_TINTS = {
  // Dresser is force-flatted via FURNITURE_FORCE_FLAT (below); skip the tint.
  plant: 0xFFFFFF,
};

function applyFurnitureTint(root, id) {
  const hex = FURNITURE_TINTS[id];
  if (!hex || !root) return;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat || !mat.color) continue;
      mat.color.setHex(hex);
      mat.needsUpdate = true;
    }
  });
}

/**
 * Force a flat texture + color onto a single-mesh GLB whose authored vertex
 * colors look broken (e.g. dresser). This overrides COLOR_0 entirely so the
 * mesh reads as a uniformly-painted prop instead of fighting the bad bake.
 */
const FURNITURE_FORCE_FLAT = {
  dresser: { texture: 'assets/generated/painted_cream.png', color: 0xFFEFE0, roughness: 0.82, metalness: 0.02 },
  // Force-flat the chair too — its single-mesh GLB was rendering bare/grey
  // because the vertex colors carry no useful albedo. Wood_cream gives a
  // clean maple paint that the chairSkin tint then multiplies into.
  desk_chair: { texture: 'assets/generated/wood_cream.png', color: 0xE8C99E, roughness: 0.82, metalness: 0.02 },
  // Rug: previously rendered as a glowing white blob because the manifest
  // pile/border slots never matched geometry_0 and we wiped its vertex colors
  // without giving it a texture. Force-flat assigns the woven starter tex;
  // applyRugStyle later swaps mat.map to whichever rug_*.png the player has
  // equipped. wrapS/T set to repeat below so the texture tiles across the rug
  // surface instead of stretching across the whole UV.
  rug: { texture: 'assets/generated/rug_starter_woven.png', color: 0xFFFFFF, roughness: 0.92, metalness: 0.0 },
};

async function applyFurnitureForceFlat(root, id) {
  const cfg = FURNITURE_FORCE_FLAT[id];
  if (!cfg || !root) return;
  const tex = cfg.texture ? await loadMap(cfg.texture, THREE.SRGBColorSpace) : null;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      mat.vertexColors = false;
      if (tex) mat.map = tex;
      if (mat.color && cfg.color != null) mat.color.setHex(cfg.color);
      if (cfg.roughness != null) mat.roughness = cfg.roughness;
      if (cfg.metalness != null) mat.metalness = cfg.metalness;
      mat.needsUpdate = true;
    }
  });
}

/**
 * Recolor single-mesh furniture (e.g. plant) by mutating COLOR_0 per vertex
 * based on the vertex's local position. Each rule is `{ axis, gt|lt, color,
 * mix }` — vertices satisfying the predicate are blended toward the target
 * color by `mix` (0..1). Lets us push the pot region toward terracotta and
 * the foliage toward green even though the GLB ships as one mesh with one
 * material.
 */
const FURNITURE_VERTEX_REGION_RECOLOR = {
  // Plant ships in raw Z-up authoring space (Z is height, not Y). Splitting on
  // Z means the lower third of the model — the pot — gets a warm terracotta
  // wash, and the upper two thirds — the foliage — read green. We keep `mix`
  // high because the underlying bake colour is what made the pot look like an
  // untextured grey block in the first place.
  plant: [
    // Pot region — bottom third of the Z-up authoring cube. Mix kept high so
    // the pot reads terracotta even when the underlying bake was muddy.
    { axis: 'z', lt: -0.10, color: 0xC56A3D, mix: 0.90 },
    // Foliage region — upper two-thirds. Mix bumped to 0.85 (was 0.65) so
    // the leaves clearly read green instead of muddy brown.
    { axis: 'z', gt: -0.05, color: 0x6FA75A, mix: 0.85 },
  ],
};

function recolorVertexRegions(root, id) {
  const rules = FURNITURE_VERTEX_REGION_RECOLOR[id];
  if (!rules?.length || !root) return;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    const pos = obj.geometry.getAttribute('position');
    if (!pos) return;
    let col = obj.geometry.getAttribute('color');
    const count = pos.count;
    if (!col) {
      col = new THREE.BufferAttribute(new Float32Array(count * 3).fill(1), 3);
      obj.geometry.setAttribute('color', col);
    }
    const tmp = new THREE.Color();
    for (let i = 0; i < count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      for (const rule of rules) {
        const v = rule.axis === 'x' ? x : rule.axis === 'z' ? z : y;
        const passes = (rule.gt != null && v > rule.gt) || (rule.lt != null && v < rule.lt);
        if (!passes) continue;
        tmp.setHex(rule.color);
        const cr = col.getX(i), cg = col.getY(i), cb = col.getZ(i);
        const m = rule.mix;
        col.setXYZ(
          i,
          cr * (1 - m) + tmp.r * m,
          cg * (1 - m) + tmp.g * m,
          cb * (1 - m) + tmp.b * m,
        );
      }
    }
    col.needsUpdate = true;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat) continue;
      mat.vertexColors = true;
      if (mat.color) mat.color.setHex(0xFFFFFF);
      mat.needsUpdate = true;
    }
  });
}

/** Remove marketing / blockout / reference geometry accidentally merged into furniture GLBs. */
function pruneFurnitureExportArtifacts(root, id) {
  if (!root || !id) return;
  const doomed = [];
  const push = (obj) => {
    if (obj && doomed.indexOf(obj) === -1) doomed.push(obj);
  };

  if (id === 'desk') {
    const needles = [
      'bunny', 'rabbit', 'hare', 'bear', 'plush', 'stuffie', 'stuffies', 'mascot', 'toy',
      'chibi', 'showcase', 'preview', 'render', 'marketing', 'sample', 'catalog', 'display',
      'deco_', 'prop_', 'hero_', 'cute',
      'logo', 'crest', 'seal', 'emblem', 'badge', 'watermark', 'card', 'thumbnail',
      'bird', 'owl', 'hawk', 'eagle', 'falcon', 'raven',
    ];
    root.traverse((obj) => {
      if (!obj.isMesh && !obj.isGroup) return;
      const n = (obj.name || '').toLowerCase().replace(/\.\d+$/, '');
      if (!n) return;
      if (nameMatchesExportArtifact(n, needles)) push(obj);
    });
  } else if (id === 'dresser') {
    const needles = [
      'backdrop', 'blockout', 'block_out', 'cutter', 'floorref', 'floor_ref', 'shadowcatcher',
      'shadow_catcher', 'groundplane', 'ground_plane', 'bgplane', 'bg_plane', 'roomblock',
      'scene_bg', 'export_block', 'wallstrip', 'wall_strip', 'straywall', 'dividerwall',
    ];
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const n = (obj.name || '').toLowerCase().replace(/\.\d+$/, '');
      if (!n) return;
      if (nameMatchesExportArtifact(n, needles)) push(obj);
      if ((n.includes('wall') || n.includes('room')) && (n.includes('plane') || n.includes('panel') || n.includes('slab'))) {
        push(obj);
      }
      const g = obj.geometry;
      if (g?.type === 'PlaneGeometry' && (n.includes('wall') || n.includes('back') || n.includes('plane'))) {
        push(obj);
      }
    });
  } else if (id === 'bookshelf') {
    const needles = [
      'backdrop', 'blockout', 'wallstrip', 'wall_strip', 'straywall', 'dividerwall', 'roomblock',
      'scene_bg', 'bgplane', 'bg_plane', 'shadowcatcher', 'groundplane', 'slab', 'grey', 'gray',
      'floorref', 'floor_ref', 'capture', 'scanplane', 'cutter',
      'logo', 'crest', 'seal', 'emblem', 'badge', 'watermark', 'thumbnail',
      'bird', 'owl', 'hawk', 'eagle',
    ];
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const n = (obj.name || '').toLowerCase().replace(/\.\d+$/, '');
      if (!n) return;
      if (nameMatchesExportArtifact(n, needles)) push(obj);
      if ((n.includes('wall') || n.includes('slab')) && (n.includes('plane') || n.includes('panel') || n.includes('block'))) {
        push(obj);
      }
      const g = obj.geometry;
      if (g?.type === 'PlaneGeometry' && (n.includes('wall') || n.includes('back') || n.includes('slab') || n.includes('side'))) {
        push(obj);
      }
    });
  } else if (id === 'desk_chair' || id === 'plant') {
    const needles = [
      'groundref', 'ground_ref', 'refplane', 'ref_plane', 'shadowplane', 'shadow_plane',
      'backdrop', 'bgplane', 'scanplane', 'scan_plane', 'floorref', 'captureplane',
    ];
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const n = (obj.name || '').toLowerCase().replace(/\.\d+$/, '');
      if (!n) return;
      if (nameMatchesExportArtifact(n, needles)) push(obj);
      const g = obj.geometry;
      if (g?.type === 'PlaneGeometry' && (n === 'plane' || n.startsWith('plane') || n.includes('ref'))) {
        push(obj);
      }
      if (g?.type === 'PlaneGeometry' && (n.includes('floor') || n.includes('ground'))) {
        push(obj);
      }
    });
  }

  for (const obj of doomed) {
    if (obj?.parent) obj.parent.remove(obj);
  }
}

function validateAssetContract(root, assetId, anchorDefs) {
  validateUvCoverage(root, assetId);
  if (!anchorDefs || warnedContracts.has(`${assetId}:anchors`)) return;
  warnedContracts.add(`${assetId}:anchors`);
  const missing = Object.keys(anchorDefs).filter((anchorName) => !root.getObjectByName(anchorName));
  if (missing.length) {
    console.warn(`[hozy-contract] ${assetId} missing anchors: ${missing.join(', ')}`);
  }
}

// Detect room-GLB meshes whose local position is suspiciously far from their parent's origin,
// which typically indicates a Blender "parent without keep transform" export bug.
// Warnings are always emitted; only call under shouldDebugHozyAssets() for detailed logs.
function checkRoomGlbSanity(root, assetId) {
  if (warnedContracts.has(`${assetId}:sanity`)) return;
  const orphans = [];
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    // Large local position (>5 units in any axis) relative to direct parent is suspicious
    const p = obj.position;
    if (Math.abs(p.x) > 5 || Math.abs(p.y) > 5 || Math.abs(p.z) > 5) {
      orphans.push({ name: obj.name, pos: p.toArray().map((v) => +v.toFixed(3)) });
    }
  });
  if (orphans.length) {
    warnedContracts.add(`${assetId}:sanity`);
    console.warn(`[hozy-sanity] ${assetId}: ${orphans.length} mesh(es) with large local position (possible export-transform bug):`,
      orphans.map((o) => `${o.name}@[${o.pos}]`).join(', '));
  }
}

function triangleCount(root) {
  let count = 0;
  root.traverse((obj) => {
    if (!obj.isMesh) return;
    const geometries = [obj.geometry].filter(Boolean);
    for (const geometry of geometries) {
      const pos = geometry.getAttribute?.('position');
      if (!pos) continue;
      count += geometry.index ? geometry.index.count / 3 : pos.count / 3;
    }
  });
  return Math.round(count);
}

function worldBounds(root) {
  const box = new THREE.Box3().setFromObject(root);
  return {
    min: box.min.toArray().map((v) => Number(v.toFixed(3))),
    max: box.max.toArray().map((v) => Number(v.toFixed(3))),
    size: box.getSize(new THREE.Vector3()).toArray().map((v) => Number(v.toFixed(3))),
  };
}

function stashDebugBucket(bucketName, key, payload) {
  if (!globalThis.window) return;
  if (!window[bucketName]) window[bucketName] = {};
  window[bucketName][key] = payload;
}

function logAssetDebug(kind, id, tier, root) {
  const payload = {
    kind,
    id,
    tier,
    position: root.position.toArray().map((v) => Number(v.toFixed(3))),
    triangles: triangleCount(root),
    bounds: worldBounds(root),
    acceptance: HOZY_ACCEPTANCE_BY_TIER[tier] || [],
  };
  stashDebugBucket('__HOZY_ASSET_DEBUG__', id, payload);
  if (!shouldDebugHozyAssets()) return;
  console.groupCollapsed(`[hozy-debug] ${kind}:${id}`);
  console.warn(JSON.stringify(payload));
  console.groupEnd();
}

/** After Z-up rotation + scale, adjust furniture root Y so the GLB's lowest point clears world floor (y≈0). */
function snapHozyFurnitureToFloor(id, newRoot, gltfScene, scene) {
  if (!newRoot || !gltfScene || id === 'rug' || !scene) return;
  if (!newRoot.parent) scene.add(newRoot);
  newRoot.updateMatrixWorld(true);
  const bb = new THREE.Box3().setFromObject(gltfScene);
  if (!bb || !Number.isFinite(bb.min.y)) return;
  const floorEps = 0.012;
  const dy = floorEps - bb.min.y;
  if (Math.abs(dy) < 1e-5) return;
  newRoot.position.y += dy;
}

/** Compute vertex normals for geometries missing them (e.g. bare TRELLIS exports with only POSITION+COLOR_0). */
function ensureMeshNormals(root) {
  if (!root) return;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    if (!obj.geometry.attributes.normal) obj.geometry.computeVertexNormals();
  });
}

/**
 * Generate box-projected (triplanar) UV coordinates for geometries that have no TEXCOORD_0.
 * Each vertex's UV is derived from its local position projected along the dominant normal axis.
 * scale controls how many metres map to one texture repeat (0.45 ≈ one repeat per ~half-metre).
 * Must be called AFTER ensureMeshNormals so normal data is present.
 */
function generateTriplanarUVs(root, scale = 0.45) {
  if (!root) return;
  root.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry) return;
    if (obj.geometry.attributes.uv) return;
    const nrm = obj.geometry.attributes.normal;
    if (!nrm) return;
    const pos = obj.geometry.attributes.position;
    const count = pos.count;
    const uvArr = new Float32Array(count * 2);
    for (let i = 0; i < count; i++) {
      const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
      const ax = Math.abs(nrm.getX(i)), ay = Math.abs(nrm.getY(i)), az = Math.abs(nrm.getZ(i));
      let u, v;
      if (ax >= ay && ax >= az) { u = -z; v = y; }
      else if (ay >= ax && ay >= az) { u = x; v = -z; }
      else { u = x; v = y; }
      uvArr[i * 2]     = ((u / scale) % 1 + 1) % 1;
      uvArr[i * 2 + 1] = ((v / scale) % 1 + 1) % 1;
    }
    obj.geometry.setAttribute('uv', new THREE.BufferAttribute(uvArr, 2));
    obj.geometry.attributes.uv.needsUpdate = true;
  });
}

/**
 * Footprint clamping uses conservative AABBs that are often smaller than the real GLB
 * mesh after Z-up rotation + per-asset scale. That lets scaled hero pieces (desk /
 * bookshelf) extend past the procedural wall planes (e.g. x = ±5.5, z ≈ -4.5) even
 * when the saved pivot is "legal". Nudge the root using the mesh world bbox.
 */
function nudgeHozyFurnitureInsideRoomWalls(id, newRoot, gltfScene) {
  if (!newRoot || !gltfScene || id === 'rug') return;
  // Interior half-space margins inside the procedural room box (see index.html lwall/rwall/bwall).
  const PAD = { minX: -5.43, maxX: 5.43, minZ: -4.47, maxZ: 2.92 };
  for (let iter = 0; iter < 16; iter++) {
    newRoot.updateMatrixWorld(true);
    const bb = new THREE.Box3().setFromObject(gltfScene);
    if (!bb || !Number.isFinite(bb.min.x)) break;
    let moved = false;
    if (bb.min.x < PAD.minX) {
      newRoot.position.x += PAD.minX - bb.min.x;
      moved = true;
    }
    if (bb.max.x > PAD.maxX) {
      newRoot.position.x -= bb.max.x - PAD.maxX;
      moved = true;
    }
    if (bb.min.z < PAD.minZ) {
      newRoot.position.z += PAD.minZ - bb.min.z;
      moved = true;
    }
    if (bb.max.z > PAD.maxZ) {
      newRoot.position.z -= bb.max.z - PAD.maxZ;
      moved = true;
    }
    if (!moved) break;
  }
}

async function swapFurnitureAsset({
  id,
  gltf,
  scene,
  FURNITURE,
  hitMeshes,
  attachRoomProps,
  deferVisible = false,
}) {
  const oldRoot = FURNITURE[id];
  if (!oldRoot || !gltf?.scene) return false;
  const transform = FURNITURE_MODEL_TRANSFORMS[id] || {};
  const newRoot = oldRoot.clone(false);
  newRoot.name = `hozy_${id}`;
  // clone(false) copies procedural userData — including hozyFallbackOnly /
  // fallbackFurnitureId. applyHozyProceduralCleanup would then hide this
  // real GLB root once that furniture id is in furnitureLoaded.
  if (newRoot.userData) {
    delete newRoot.userData.hozyFallbackOnly;
    delete newRoot.userData.fallbackFurnitureId;
  }
  newRoot.position.copy(oldRoot.position);
  newRoot.rotation.copy(oldRoot.rotation);
  newRoot.rotation.y += FURNITURE_ROTATION_OFFSETS[id] || 0;
  newRoot.scale.copy(oldRoot.scale);
  if (transform.scale) {
    newRoot.scale.multiply(new THREE.Vector3(...transform.scale));
  }
  if (transform.position) {
    newRoot.position.x += transform.position[0] || 0;
    newRoot.position.y += transform.position[1] || 0;
    newRoot.position.z += transform.position[2] || 0;
  }
  newRoot.visible = !deferVisible;
  // Trimesh / scan exports: many props are authored Z-up or lie in XY with a thin Z;
  // rotate into Three's Y-up floor space before materials and scaling read correctly.
  // Bed is the same ~1m trimesh export as other hero props: long axis is not world-up until corrected.
  // 'plant' is a Z-up authored cube — without an explicit entry the auto-detect
  // below can't tell (the bbox is symmetric), so it lands sideways on the floor.
  const _zUpIds = new Set(['rug', 'nightstand', 'bookshelf', 'desk_chair', 'dresser', 'desk', 'bed', 'plant']);
  if (_zUpIds.has(id)) {
    gltf.scene.rotation.x = -Math.PI / 2;
  } else {
    const bb = new THREE.Box3().setFromObject(gltf.scene);
    const sz = bb.getSize(new THREE.Vector3());
    const mx = Math.max(sz.x, sz.y, sz.z);
    const mn = Math.min(sz.x, sz.y, sz.z);
    if (mx > 1e-6 && mn / mx < 0.12) gltf.scene.rotation.x = -Math.PI / 2;
  }
  // TRELLIS exports ship bare vertex-color meshes: no normals, no UVs.
  // Compute normals so PBR shading works, then generate triplanar UVs so textures can be applied.
  ensureMeshNormals(gltf.scene);
  const triplanarScale = (id === 'desk' || id === 'desk_chair') ? 0.62 : 0.45;
  generateTriplanarUVs(gltf.scene, triplanarScale);
  normalizeImportedMaterials(gltf.scene);
  enableVertexColorMaterials(gltf.scene);
  pruneFurnitureExportArtifacts(gltf.scene, id);
  pruneFurnitureCameraBlockers(gltf.scene, id);
  applyFurnitureGeometryPrune(gltf.scene, id);
  applyBillboardPrune(gltf.scene, id);
  applySlabPrune(gltf.scene, id);
  applyOutlierPrune(gltf.scene, id);
  ensureContractAnchors(gltf.scene, id, FURNITURE_DEFS[id]?.anchors);
  if (transform.rotation) {
    newRoot.rotation.x += transform.rotation[0] || 0;
    newRoot.rotation.y += transform.rotation[1] || 0;
    newRoot.rotation.z += transform.rotation[2] || 0;
  }
  applyHozyAdapter(id, newRoot);
  await applyGeneratedTextures(gltf.scene, id);
  await applyMaterialManifest(gltf.scene, `furniture_${id}`);
  await applyUnmappedMeshDiffuseTextures(gltf.scene, `furniture_${id}`);
  await applyBakedMaps(gltf.scene, `furniture_${id}`);
  applyTrellisVertexColorReadability(gltf.scene, `furniture_${id}`);
  recolorVertexRegions(gltf.scene, id);
  await applyFurnitureForceFlat(gltf.scene, id);
  applyFurnitureTint(gltf.scene, id);
  applyFurnitureShadowPolicy(gltf.scene, id);
  validateAssetContract(gltf.scene, `furniture_${id}`, FURNITURE_DEFS[id]?.anchors);
  checkRoomGlbSanity(gltf.scene, `furniture_${id}`);
  logFurnitureMeshManifestCoverage(gltf.scene, `furniture_${id}`);

  // For the rug: store the GLB-embedded base colour texture so applyRoomStyles
  // can revert to it when the player selects the default (starter_woven) style.
  if (id === 'rug') {
    gltf.scene.traverse(obj => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      mats.forEach(m => {
        if (!m) return;
        // Hard clamp AO/IBL so the rug body never reads near-black, drop the
        // emissive that was making it glow white in candle mode, and tile the
        // rug texture so the woven pattern doesn't stretch across the whole
        // mesh. force-flat (FURNITURE_FORCE_FLAT.rug) above already assigned
        // mat.map = rug_starter_woven.png and disabled vertex colors.
        m.aoMapIntensity = 0.10;
        m.envMapIntensity = 0.32;
        if (m.emissive) {
          m.emissive.setHex(0x000000);
          m.emissiveIntensity = 0;
        }
        if (m.map) {
          m.map.wrapS = m.map.wrapT = THREE.RepeatWrapping;
          m.map.repeat.set(2.4, 2.4);
          m.map.needsUpdate = true;
          // Stash the force-flat texture so applyRugStyle can swap it for
          // rug_velvet_oval / rug_pearl_lattice / etc when the player upgrades.
          if (!newRoot.userData.rugFlatTexture) newRoot.userData.rugFlatTexture = m.map;
        }
        m.needsUpdate = true;
      });
    });
    // Aux warm point light parented to the rug so it stays readable in
    // chandelier-OFF mode. Distance kept small so it doesn't bleed onto walls.
    if (!newRoot.userData.rugFillLight) {
      const fill = new THREE.PointLight(0xFFE6CC, 0.20, 2.0, 1.6);
      fill.position.set(0, 0.6, 0);
      newRoot.add(fill);
      newRoot.userData.rugFillLight = fill;
    }
  }

  // Build tier-switching refs for the GLB bed. Hand-authored beds shipped with
  // a node tree (posts/finials/canopytop/etc) so applyBedTier could toggle
  // mesh visibility per tier. The current TRELLIS export is a single
  // `geometry_0` mesh with vertex colors, so none of those tokens hit. When
  // that happens we leave styleRefs OFF entirely, which makes applyBedTier
  // fall through to the GLB_BED_TINTS path and at least give visible color
  // shifts per tier.
  if (id === 'bed') {
    const groups = {
      posts:    ['post', 'canopytop'],
      rails:    ['railback', 'railfront', 'raill', 'railr'],
      finials:  ['finial'],
      valances: ['valancefront', 'valanceback'],
      bows:     ['tieleft'],
      drapes:   ['curtainleft'],
      skirt:    ['skirt'],
      wings:    ['wing'],
      crest:    ['headboardcrest', 'crest'],
    };
    const refs = { posts: [], rails: [], finials: [], valances: [], bows: [], drapes: [], skirt: [], wings: [], crest: [], quiltMats: [], pillowMats: [] };
    let matchedAny = false;
    gltf.scene.traverse(obj => {
      if (!obj.isMesh) return;
      const n = (obj.name || '').toLowerCase().replace(/\.\d+$/, '');
      for (const [key, tokens] of Object.entries(groups)) {
        if (tokens.some(t => n.includes(t))) { refs[key].push(obj); matchedAny = true; break; }
      }
      if (n.includes('quilt') || n.includes('mattress')) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        mats.forEach(m => { if (m) { refs.quiltMats.push(m); matchedAny = true; } });
      }
      if (n.includes('pillow')) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        mats.forEach(m => { if (m) { refs.pillowMats.push(m); matchedAny = true; } });
      }
    });
    if (matchedAny) {
      newRoot.userData.styleRefs = refs;
    } else if (shouldDebugHozyAssets()) {
      console.info('[hozy bed] single-mesh GLB — applyBedTier will use tint-only path');
    }
    newRoot.userData.isHozyBed = true;
  }

  newRoot.add(gltf.scene);
  scene.add(newRoot);
  oldRoot.visible = false;

  if (hitMeshes?.[id]) {
    newRoot.attach(hitMeshes[id]);
  }

  FURNITURE[id] = newRoot;
  snapHozyFurnitureToFloor(id, newRoot, gltf.scene, scene);
  nudgeHozyFurnitureInsideRoomWalls(id, newRoot, gltf.scene);
  attachRoomProps?.();
  // cleanroom-121: applyRoomStyles ran at page-init against the procedural
  // fallback meshes, BEFORE the GLBs finished fetching. After the swap the
  // newRoot has no tier tint applied. Call back into the per-id apply
  // functions exposed on `window.__hozyApplyTier` so the player's saved tier
  // re-applies to the freshly loaded GLB.
  try {
    const reapply = globalThis.window?.__hozyApplyTier;
    if (typeof reapply === 'function') reapply(id);
  } catch (_) {}
  logAssetDebug('furniture', id, HOZY_FURNITURE_TIERS[id] || 'background', newRoot);
  return true;
}

export { pruneFlatBillboardTriangles, pruneSlabFar, pruneOutlierTriangles };

export async function loadHozyRoomAssets({
  scene,
  FURNITURE,
  hitMeshes,
  attachRoomProps,
  shellVisibilityRefs,
}) {
  if (!shouldUseHozyAssets()) {
    return { enabled: false, shellLoaded: false, furnitureLoaded: [] };
  }

  let shellLoaded = false;
  let shellRoot = null;
  if (shouldUseHozyShell()) {
    const shell = await tryLoad(ROOM_SHELL_ASSET);
    if (shell?.scene) {
      shell.scene.name = 'hozy_room_shell';
      shell.scene.rotation.y = Math.PI;
      normalizeImportedMaterials(shell.scene);
      enableVertexColorMaterials(shell.scene);
      pruneShellCameraBlockers(shell.scene);
      ensureContractAnchors(shell.scene, 'room_shell', GLOBAL_ROOM_ANCHORS);
      await applyMaterialManifest(shell.scene, 'room_shell');
      await applyBakedMaps(shell.scene, 'room_shell');
      setShadowMode(shell.scene, { cast: false, receive: true });
      validateAssetContract(shell.scene, 'room_shell', GLOBAL_ROOM_ANCHORS);
      checkRoomGlbSanity(shell.scene, 'room_shell');
      shell.scene.userData.hozyWallpaperMaterials = collectWallpaperMaterials(shell.scene);
      scene.add(shell.scene);
      shellRoot = shell.scene;
      hideRefs(shellVisibilityRefs);
      logAssetDebug('shell', 'room_shell', 'hero', shell.scene);
      shellLoaded = true;
    }
  }

  const furnitureLoaded = [];
  if (CLEAN_SLATE_LAYOUT_MODE && !SHIP_IMPORTS_MODE && HERO_IMPORTS.size === 0) {
    return {
      enabled: true,
      shellLoaded,
      shellRoot,
      furnitureLoaded,
      proceduralOnly: true,
      mode: 'base-cleanroom',
      shipImports: false,
    };
  }

  // Pre-hide procedural furniture that will be replaced by a GLB.
  // This prevents the visible procedural→GLB swap flash (~1–2 s after load).
  // If a GLB fails, swapFurnitureAsset restores visibility on the procedural fallback.
  const shouldPrefetchFurnitureId = (id) => {
    if (SHIP_IMPORT_STRICT && !HOZY_SHIP_APPROVED_FURNITURE_IDS.has(id)) return false;
    if (CLEAN_SLATE_LAYOUT_MODE && HERO_IMPORTS.size && !HERO_IMPORTS.has(id)) return false;
    return true;
  };

  for (const [id] of Object.entries(FURNITURE_ASSETS)) {
    if (!shouldPrefetchFurnitureId(id)) continue;
    if (FURNITURE[id]) FURNITURE[id].visible = false;
  }

  const prefetchIds = Object.keys(FURNITURE_ASSETS).filter(shouldPrefetchFurnitureId);
  const prefetchedGltfs = await Promise.all(prefetchIds.map((fid) => tryLoad(FURNITURE_ASSETS[fid])));
  const gltfByFurnitureId = Object.fromEntries(prefetchIds.map((fid, i) => [fid, prefetchedGltfs[i]]));

  const swapOrder = [
    ...FURNITURE_GLTF_SWAP_ORDER.filter((fid) => gltfByFurnitureId[fid]),
    ...prefetchIds.filter((fid) => !FURNITURE_GLTF_SWAP_ORDER.includes(fid)),
  ];

  const deferBatchReveal = prefetchIds.length > 1;
  for (const id of swapOrder) {
    const gltf = gltfByFurnitureId[id];
    if (
      await swapFurnitureAsset({
        id,
        gltf,
        scene,
        FURNITURE,
        hitMeshes,
        attachRoomProps,
        deferVisible: deferBatchReveal,
      })
    ) {
      furnitureLoaded.push(id);
    } else if (FURNITURE[id]) {
      FURNITURE[id].visible = true;
    }
  }
  // Prefetch hid every procedural root before swaps. IDs whose GLB failed to
  // load are omitted from swapOrder (filter drops falsy gltf), so they never
  // hit the else-branch above — leaving e.g. the bed permanently invisible.
  for (const id of prefetchIds) {
    if (furnitureLoaded.includes(id)) continue;
    if (FURNITURE[id]) FURNITURE[id].visible = true;
  }
  if (deferBatchReveal) {
    for (const id of furnitureLoaded) {
      if (FURNITURE[id]) FURNITURE[id].visible = true;
    }
  }

  return {
    enabled: true,
    shellLoaded,
    shellRoot,
    furnitureLoaded,
    proceduralOnly: false,
    mode: SHIP_IMPORTS_MODE ? 'ship-imports' : 'selective-imports',
    shipImports: SHIP_IMPORTS_MODE,
  };
}

export async function applyHozyShellWallpaperStyle(shellRoot, styleId = 'princess') {
  if (!shellRoot?.userData?.hozyWallpaperMaterials?.length) return false;
  const fileMap = {
    princess: 'wallpaper_princess.png',
    rose_lattice: 'wallpaper_rose_lattice.png',
    moonlace: 'wallpaper_moonlace.png',
    royal_stripe: 'wallpaper_royal_stripe.png',
    blossom_panel: 'wallpaper_blossom_panel.png',
    crown_bloom: 'wallpaper_crown_bloom.png',
    pearl_stripe: 'wallpaper_pearl_stripe.png',
    bow_parlor: 'wallpaper_bow_parlor.png',
  };
  const file = fileMap[styleId] || fileMap.princess;
  const tex = await loadMap(`${GENERATED_TEXTURE_ROOT}/${file}`, THREE.SRGBColorSpace);
  if (!tex) return false;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(5.2, 2.0);
  tex.needsUpdate = true;
  for (const mat of shellRoot.userData.hozyWallpaperMaterials) {
    if (!mat) continue;
    mat.map = tex;
    mat.needsUpdate = true;
  }
  return true;
}

export async function loadHozyDecorAssets({ scene, DECOR_MESHES }) {
  if (!shouldUseHozyAssets()) {
    return { enabled: false, decorLoaded: [] };
  }

  const decorLoaded = [];
  if (CLEAN_SLATE_LAYOUT_MODE && !SHIP_IMPORTS_MODE && DECOR_IMPORTS.size === 0) {
    return { enabled: true, decorLoaded, proceduralOnly: true, mode: 'base-cleanroom', shipImports: false };
  }

  const decorPrefetchIds = Object.keys(DECOR_ASSETS).filter((did) => {
    if (CLEAN_SLATE_LAYOUT_MODE && DECOR_IMPORTS.size && !DECOR_IMPORTS.has(did)) return false;
    return true;
  });
  const decorGltfList = await Promise.all(decorPrefetchIds.map((did) => tryLoad(DECOR_ASSETS[did])));
  const gltfByDecorId = Object.fromEntries(decorPrefetchIds.map((did, i) => [did, decorGltfList[i]]));

  for (const id of decorPrefetchIds) {
    const gltf = gltfByDecorId[id];
    const oldRoot = DECOR_MESHES[id];
    if (!oldRoot || !gltf?.scene) continue;

    const newRoot = oldRoot.clone(false);
    newRoot.name = `hozy_${id}`;
    newRoot.position.copy(oldRoot.position);
    newRoot.rotation.copy(oldRoot.rotation);
    newRoot.scale.copy(oldRoot.scale);
    newRoot.visible = oldRoot.visible;
    applyHozyAdapter(id, newRoot);
    normalizeImportedMaterials(gltf.scene);
    enableVertexColorMaterials(gltf.scene);
    ensureMeshNormals(gltf.scene);
    generateTriplanarUVs(gltf.scene);
    const decorAnchorDefs = DECOR_DEFS[id]?.allowedAnchors?.length ? { decor_root: [0, 0, 0] } : null;
    ensureContractAnchors(gltf.scene, id, decorAnchorDefs);
    await applyMaterialManifest(gltf.scene, `decor_${id}`);
    await applyUnmappedMeshDiffuseTextures(gltf.scene, `decor_${id}`);
    await applyBakedMaps(gltf.scene, `decor_${id}`);
    applyTrellisVertexColorReadability(gltf.scene, `decor_${id}`);
    setShadowMode(gltf.scene, { cast: false, receive: true });
    validateAssetContract(gltf.scene, `decor_${id}`, decorAnchorDefs);
    newRoot.add(gltf.scene);
    scene.add(newRoot);
    oldRoot.visible = false;
    DECOR_MESHES[id] = newRoot;
    logAssetDebug('decor', id, HOZY_DECOR_TIERS[id] || 'background', newRoot);
    decorLoaded.push(id);
  }

  return { enabled: true, decorLoaded, proceduralOnly: false, mode: SHIP_IMPORTS_MODE ? 'ship-imports' : 'selective-imports', shipImports: SHIP_IMPORTS_MODE };
}
