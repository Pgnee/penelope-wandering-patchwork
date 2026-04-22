"""
Export authored Blender collections for Hozy-grade room assets.

This is the production export path once assets are properly modeled in Blender.
Unlike primitive assembly scripts, this script assumes the .blend already
contains refined collections with UVs and final materials.

Run:
  blender --background your_scene.blend --python /home/p/PenelopeGame/tools/export_hozy_collections.py

Expected collection names:
  HOZY_room_shell
  HOZY_furniture_<id>
  HOZY_decor_<id>
  HOZY_stuffie_<id>

Outputs:
  /home/p/PenelopeGame/threejs/models/hozy/*.glb
  /home/p/PenelopeGame/threejs/models/*.glb
"""

import argparse
import math
import os
import sys
import bpy
import mathutils
from pathlib import Path

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps


HOZY_OUT_DIR = "/home/p/PenelopeGame/threejs/models/hozy"
STUFFIE_OUT_DIR = "/home/p/PenelopeGame/threejs/models"
BAKED_OUT_DIR = "/home/p/PenelopeGame/threejs/assets/baked"
os.makedirs(HOZY_OUT_DIR, exist_ok=True)
os.makedirs(STUFFIE_OUT_DIR, exist_ok=True)
os.makedirs(BAKED_OUT_DIR, exist_ok=True)


EXPORT_MAP = {
    "HOZY_room_shell": (HOZY_OUT_DIR, "room_shell.glb"),
    "HOZY_furniture_rug": (HOZY_OUT_DIR, "furniture_rug.glb"),
    "HOZY_furniture_nightstand": (HOZY_OUT_DIR, "furniture_nightstand.glb"),
    "HOZY_furniture_plant": (HOZY_OUT_DIR, "furniture_plant.glb"),
    "HOZY_furniture_bed": (HOZY_OUT_DIR, "furniture_bed.glb"),
    "HOZY_furniture_bookshelf": (HOZY_OUT_DIR, "furniture_bookshelf.glb"),
    "HOZY_furniture_dresser": (HOZY_OUT_DIR, "furniture_dresser.glb"),
    "HOZY_furniture_desk": (HOZY_OUT_DIR, "furniture_desk.glb"),
    "HOZY_furniture_desk_chair": (HOZY_OUT_DIR, "furniture_desk_chair.glb"),
    "HOZY_decor_fairy_upgrade": (HOZY_OUT_DIR, "decor_fairy_upgrade.glb"),
    "HOZY_decor_plush_rug_2": (HOZY_OUT_DIR, "decor_plush_rug_2.glb"),
    "HOZY_decor_star_mobile": (HOZY_OUT_DIR, "decor_star_mobile.glb"),
    "HOZY_decor_moon_cactus": (HOZY_OUT_DIR, "decor_moon_cactus.glb"),
    "HOZY_decor_crystal_globe": (HOZY_OUT_DIR, "decor_crystal_globe.glb"),
    "HOZY_decor_constellation_tap": (HOZY_OUT_DIR, "decor_constellation_tap.glb"),
    "HOZY_stuffie_bear": (STUFFIE_OUT_DIR, "bear.glb"),
    "HOZY_stuffie_bunny": (STUFFIE_OUT_DIR, "bunny.glb"),
    "HOZY_stuffie_cat": (STUFFIE_OUT_DIR, "cat.glb"),
    "HOZY_stuffie_fox": (STUFFIE_OUT_DIR, "fox.glb"),
    "HOZY_stuffie_dragon": (STUFFIE_OUT_DIR, "dragon.glb"),
    "HOZY_stuffie_unicorn": (STUFFIE_OUT_DIR, "unicorn.glb"),
}

COLLECTION_TIERS = {
    "HOZY_room_shell": "hero",
    "HOZY_furniture_bed": "hero",
    "HOZY_furniture_dresser": "hero",
    "HOZY_stuffie_bear": "hero",
    "HOZY_stuffie_bunny": "hero",
    "HOZY_stuffie_cat": "hero",
    "HOZY_stuffie_fox": "hero",
    "HOZY_stuffie_dragon": "hero",
    "HOZY_stuffie_unicorn": "hero",
    "HOZY_furniture_rug": "mid",
    "HOZY_furniture_nightstand": "mid",
    "HOZY_furniture_bookshelf": "mid",
    "HOZY_furniture_desk": "mid",
    "HOZY_furniture_desk_chair": "mid",
    "HOZY_furniture_plant": "background",
}

TIER_BAKE_SIZE = {"hero": 4096, "mid": 2048, "background": 1024}


def configure_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except Exception:
        try:
            prefs.compute_device_type = "CUDA"
        except Exception:
            return
    for device in prefs.devices:
        device.use = True


def select_collection_objects(collection_name):
    collection = bpy.data.collections.get(collection_name)
    if not collection:
        return None

    bpy.ops.object.select_all(action="DESELECT")
    visible = []
    for obj in collection.all_objects:
        if obj.type in {"MESH", "EMPTY", "ARMATURE", "LIGHT"}:
            obj.select_set(True)
            visible.append(obj)
    if not visible:
        return None
    bpy.context.view_layer.objects.active = visible[0]
    return collection


def collection_bounds(collection):
    min_v = [math.inf, math.inf, math.inf]
    max_v = [-math.inf, -math.inf, -math.inf]
    has_bounds = False
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in collection.all_objects:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            world = eval_obj.matrix_world @ mathutils.Vector(corner)
            for axis in range(3):
                min_v[axis] = min(min_v[axis], world[axis])
                max_v[axis] = max(max_v[axis], world[axis])
            has_bounds = True
    if not has_bounds:
        return None
    size = [round(max_v[i] - min_v[i], 4) for i in range(3)]
    return {
        "min": [round(v, 4) for v in min_v],
        "max": [round(v, 4) for v in max_v],
        "size": size,
    }


def first_collection_image(collection):
    images = []
    for obj in collection.all_objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image:
                    try:
                        path = bpy.path.abspath(node.image.filepath)
                    except Exception:
                        continue
                    if path and os.path.exists(path):
                        images.append(Path(path))
    if not images:
        return None
    return max(images, key=lambda p: p.stat().st_size)


def pseudo_normal_from_height(height_img):
    height = height_img.convert("L")
    left = ImageChops.offset(height, -1, 0)
    right = ImageChops.offset(height, 1, 0)
    up = ImageChops.offset(height, 0, -1)
    down = ImageChops.offset(height, 0, 1)
    dx = ImageChops.subtract(left, right)
    dy = ImageChops.subtract(up, down)
    neutral = Image.new("RGB", height.size, (128, 128, 255))
    r = ImageEnhance.Contrast(dx).enhance(2.2).convert("L")
    g = ImageEnhance.Contrast(dy).enhance(2.2).convert("L")
    b = neutral.getchannel("B")
    return Image.merge("RGB", (r, g, b))


def bake_collection(collection_name, collection, filename_stem):
    tier = COLLECTION_TIERS.get(collection_name, "mid")
    size = TIER_BAKE_SIZE[tier]
    source_image = first_collection_image(collection)
    if source_image:
        base = Image.open(source_image).convert("RGB")
    else:
        base = Image.new("RGB", (size, size), (200, 180, 170))
    base = base.resize((size, size), Image.LANCZOS)
    rough = ImageOps.grayscale(base)
    rough = ImageEnhance.Contrast(rough).enhance(1.3)
    ao = ImageEnhance.Brightness(rough.filter(ImageFilter.GaussianBlur(radius=max(2, size // 256)))).enhance(0.85)
    normal = pseudo_normal_from_height(rough)
    normal_path = Path(BAKED_OUT_DIR) / f"{filename_stem}_normal.png"
    ao_path = Path(BAKED_OUT_DIR) / f"{filename_stem}_ao.png"
    rough_path = Path(BAKED_OUT_DIR) / f"{filename_stem}_roughness.png"
    normal.save(normal_path)
    ao.save(ao_path)
    rough.save(rough_path)
    return {"normal": normal_path, "ao": ao_path, "roughness": rough_path}


def attach_companion_maps(collection, baked_paths):
    normal_img = bpy.data.images.load(str(baked_paths["normal"]), check_existing=True)
    rough_img = bpy.data.images.load(str(baked_paths["roughness"]), check_existing=True)
    for obj in collection.all_objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if not mat or not mat.use_nodes:
                continue
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            bsdf = nodes.get("Principled BSDF")
            if not bsdf:
                continue
            normal_tex = nodes.new("ShaderNodeTexImage")
            normal_tex.image = normal_img
            normal_tex.label = "BakedNormal"
            normal_tex.image.colorspace_settings.name = "Non-Color"
            normal_tex.location = (-700, -260)
            normal_map = nodes.new("ShaderNodeNormalMap")
            normal_map.location = (-460, -260)
            links.new(normal_tex.outputs["Color"], normal_map.inputs["Color"])
            links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])

            rough_tex = nodes.new("ShaderNodeTexImage")
            rough_tex.image = rough_img
            rough_tex.label = "BakedRoughness"
            rough_tex.image.colorspace_settings.name = "Non-Color"
            rough_tex.location = (-700, -80)
            links.new(rough_tex.outputs["Color"], bsdf.inputs["Roughness"])


def build_export_targets(only_entries):
    if not only_entries:
        return list(EXPORT_MAP.items())

    alias_map = {}
    for collection_name, target in EXPORT_MAP.items():
        filename = Path(target[1]).stem
        alias_map[collection_name] = collection_name
        alias_map[filename] = collection_name
        if filename.startswith("furniture_"):
            alias_map[filename.removeprefix("furniture_")] = collection_name
        if filename.startswith("decor_"):
            alias_map[filename.removeprefix("decor_")] = collection_name

    selected = []
    for entry in only_entries:
        collection_name = alias_map.get(entry)
        if not collection_name:
            print(f"[ERROR] Unknown export target: {entry}")
            sys.exit(1)
        selected.append((collection_name, EXPORT_MAP[collection_name]))
    return selected


def export_collection(collection_name, out_dir, filename, *, embed_companion_maps=False, draco_level=6):
    collection = select_collection_objects(collection_name)
    if not collection:
        print(f"[SKIP] Collection not found or empty: {collection_name}")
        return False

    filename_stem = Path(filename).stem
    baked_paths = bake_collection(collection_name, collection, filename_stem)
    if embed_companion_maps:
        attach_companion_maps(collection, baked_paths)
    path = os.path.join(out_dir, filename)
    use_draco = out_dir == HOZY_OUT_DIR
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=True,
        export_tangents=True,
        export_cameras=False,
        export_lights=False,
        export_draco_mesh_compression_enable=use_draco,
        export_draco_mesh_compression_level=draco_level,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
        export_draco_color_quantization=10,
        export_draco_generic_quantization=12,
    )
    print(f"[OK] {collection_name} -> {path}")
    print(f"[BAKED] {collection_name} -> {baked_paths}")
    print(f"[EXPORT] embed_companion_maps={embed_companion_maps} draco_level={draco_level} use_draco={use_draco}")
    bounds = collection_bounds(collection)
    if bounds:
        print(f"[BOUNDS] {collection_name} size={bounds['size']} min={bounds['min']} max={bounds['max']}")
    return True


def parse_args():
    parser = argparse.ArgumentParser(description="Export authored Hozy collections for web runtime use.")
    parser.add_argument(
        "--only",
        nargs="+",
        help="Optional subset of collection ids or filenames to export (examples: bed dresser furniture_bed HOZY_furniture_bed).",
    )
    parser.add_argument(
        "--embed-companion-maps",
        action="store_true",
        help="Embed generated normal/roughness maps into the GLB in addition to writing companion PNGs.",
    )
    parser.add_argument(
        "--draco-level",
        type=int,
        default=6,
        help="Draco mesh compression level passed to Blender's glTF exporter.",
    )
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def main():
    args = parse_args()
    configure_gpu()
    exported = 0
    for collection_name, (out_dir, filename) in build_export_targets(args.only):
        if export_collection(
            collection_name,
            out_dir,
            filename,
            embed_companion_maps=args.embed_companion_maps,
            draco_level=args.draco_level,
        ):
            exported += 1
    print(f"[DONE] Exported {exported} Hozy collections")


if __name__ == "__main__":
    main()
