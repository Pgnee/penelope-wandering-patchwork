"""
Build the authored Hozy bedroom source scene with named HOZY_* collections.

This script creates a Blender source scene plus export-ready collection names
for the production path used by export_hozy_collections.py.

Run:
  python3 /home/p/PenelopeGame/tools/generate_hozy_textures.py
  blender --background --python /home/p/PenelopeGame/tools/build_hozy_authoring_scene.py
  blender --background /home/p/PenelopeGame/assets_source/hozy_authoring_scene.blend \
    --python /home/p/PenelopeGame/tools/export_hozy_collections.py
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import bpy


ROOT = Path("/home/p/PenelopeGame")
ASSET_DIR = ROOT / "threejs" / "assets"
GEN_ASSET_DIR = ASSET_DIR / "generated"
BLEND_OUT = ROOT / "assets_source" / "hozy_authoring_scene.blend"


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for obj in list(bpy.data.objects):
        if obj.type == "EMPTY":
            bpy.data.objects.remove(obj, do_unlink=True)
    for block_list in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.images,
        bpy.data.textures,
        bpy.data.curves,
    ):
        for block in list(block_list):
            if block.users == 0:
                block_list.remove(block)


def setup_scene() -> None:
    bpy.context.scene.render.engine = "CYCLES"
    bpy.context.scene.cycles.device = "GPU"
    bpy.context.scene.cycles.samples = 512
    bpy.context.scene.cycles.use_adaptive_sampling = True
    bpy.context.scene.cycles.adaptive_threshold = 0.01
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except Exception:
        try:
            prefs.compute_device_type = "CUDA"
        except Exception:
            pass
    for device in getattr(prefs, "devices", []):
        device.use = True
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.render.bake.use_pass_direct = False
    bpy.context.scene.render.bake.use_pass_indirect = False
    bpy.context.scene.render.bake.margin = 16
    bpy.context.scene.world.color = (0.018, 0.012, 0.024)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 48


def hozy_collection(name: str) -> bpy.types.Collection:
    coll = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(coll)
    return coll


def move_to_collection(obj: bpy.types.Object, coll: bpy.types.Collection) -> None:
    if obj.name not in coll.objects:
        coll.objects.link(obj)
    for owner in list(obj.users_collection):
        if owner != coll:
            owner.objects.unlink(obj)


def parent_and_link(obj: bpy.types.Object, parent: bpy.types.Object | None, coll: bpy.types.Collection) -> bpy.types.Object:
    move_to_collection(obj, coll)
    if parent:
        obj.parent = parent
    return obj


def root_empty(name: str, coll: bpy.types.Collection) -> bpy.types.Object:
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    move_to_collection(empty, coll)
    return empty


def apply_modifiers(obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except RuntimeError:
            pass


def apply_scale(obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def shade_smooth(obj: bpy.types.Object) -> None:
    if obj.type != "MESH":
        return
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()
    if hasattr(obj.data, "use_auto_smooth"):
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(45)


def smart_uv(obj: bpy.types.Object, island_margin: float = 0.02) -> None:
    if obj.type != "MESH":
        return
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=66, island_margin=island_margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def set_origin(obj: bpy.types.Object, point: tuple[float, float, float]) -> None:
    cursor = bpy.context.scene.cursor.location.copy()
    bpy.context.scene.cursor.location = point
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.scene.cursor.location = cursor


def ensure_material_slot(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    if obj.type != "MESH":
        return
    obj.data.materials.clear()
    obj.data.materials.append(material)


_IMAGE_CACHE: dict[str, bpy.types.Image] = {}
_MAT_CACHE: dict[str, bpy.types.Material] = {}


def load_image(relative_path: str) -> bpy.types.Image:
    path = str((ROOT / relative_path).resolve())
    if path in _IMAGE_CACHE:
        return _IMAGE_CACHE[path]
    image = bpy.data.images.load(path, check_existing=True)
    _IMAGE_CACHE[path] = image
    return image


def image_material(
    name: str,
    relative_path: str,
    *,
    repeat: tuple[float, float] = (1.0, 1.0),
    roughness: float = 0.78,
    metallic: float = 0.0,
    alpha: float = 1.0,
    transmission: float = 0.0,
) -> bpy.types.Material:
    cache_key = f"{name}:{relative_path}:{repeat}:{roughness}:{metallic}:{alpha}:{transmission}"
    if cache_key in _MAT_CACHE:
        return _MAT_CACHE[cache_key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Transmission Weight"].default_value = transmission

    texcoord = nodes.new("ShaderNodeTexCoord")
    texcoord.location = (-760, 0)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-540, 0)
    mapping.inputs["Scale"].default_value[0] = repeat[0]
    mapping.inputs["Scale"].default_value[1] = repeat[1]
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-280, 0)
    tex.image = load_image(relative_path)
    tex.interpolation = "Smart"

    links.new(texcoord.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if alpha < 0.999:
        mat.blend_method = "BLEND"
        if hasattr(mat, "shadow_method"):
            mat.shadow_method = "HASHED"
    _MAT_CACHE[cache_key] = mat
    return mat


def solid_material(
    name: str,
    rgba: tuple[float, float, float, float],
    *,
    roughness: float = 0.7,
    metallic: float = 0.0,
    transmission: float = 0.0,
) -> bpy.types.Material:
    cache_key = f"{name}:{rgba}:{roughness}:{metallic}:{transmission}"
    if cache_key in _MAT_CACHE:
        return _MAT_CACHE[cache_key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = rgba[3]
    bsdf.inputs["Transmission Weight"].default_value = transmission
    if rgba[3] < 0.999:
        mat.blend_method = "BLEND"
        if hasattr(mat, "shadow_method"):
            mat.shadow_method = "HASHED"
    _MAT_CACHE[cache_key] = mat
    return mat


def rounded_box(
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.03,
    subdiv: int = 2,
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0] / 2.0, size[1] / 2.0, size[2] / 2.0)
    apply_scale(obj)
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = bevel
    bev.segments = 4
    bev.limit_method = "ANGLE"
    if subdiv:
        sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        sub.levels = subdiv
        sub.render_levels = subdiv
    apply_modifiers(obj)
    ensure_material_slot(obj, material)
    smart_uv(obj)
    shade_smooth(obj)
    return parent_and_link(obj, parent, coll)


def cylinder_obj(
    name: str,
    radius: float,
    depth: float,
    loc: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    verts: int = 48,
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = min(radius * 0.24, 0.02)
    bev.segments = 3
    apply_modifiers(obj)
    ensure_material_slot(obj, material)
    smart_uv(obj)
    shade_smooth(obj)
    return parent_and_link(obj, parent, coll)


def sphere_obj(
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    apply_scale(obj)
    ensure_material_slot(obj, material)
    smart_uv(obj)
    shade_smooth(obj)
    return parent_and_link(obj, parent, coll)


def disc_obj(
    name: str,
    radius: float,
    loc: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    rot: tuple[float, float, float] = (math.pi / 2, 0.0, 0.0),
    thickness: float = 0.008,
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_circle_add(vertices=32, radius=radius, fill_type="NGON", location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    solid = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    solid.thickness = thickness
    apply_modifiers(obj)
    ensure_material_slot(obj, material)
    smart_uv(obj)
    shade_smooth(obj)
    return parent_and_link(obj, parent, coll)


def cloth_panel(
    name: str,
    width: float,
    height: float,
    loc: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    folds: int = 7,
    amplitude: float = 0.08,
    simulate: bool = True,
    pin_top: bool = True,
    quality: int = 20,
    x_subdivisions: int | None = None,
    y_subdivisions: int | None = None,
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_grid_add(
        x_subdivisions=x_subdivisions or (120 if simulate else 48),
        y_subdivisions=y_subdivisions or (80 if simulate else 36),
        size=1.0,
        location=(0, 0, 0),
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    obj.scale = (width / 2.0, height / 2.0, 1.0)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for v in obj.data.vertices:
        u = (v.co.x / (width / 2.0))
        vy = (v.co.z + height / 2.0) / height
        fold = math.sin((u * 0.5 + 0.5) * math.pi * folds) * amplitude
        v.co.x += fold * (0.25 + 0.75 * (1.0 - vy))
        v.co.y += math.cos((u * 0.5 + 0.5) * math.pi * folds * 0.65) * 0.03 * (1.0 - vy)
        if vy > 0.86:
            v.co.x *= 0.72
    if simulate:
        pin_group = obj.vertex_groups.new(name="PinTop")
        top_weight = []
        for v in obj.data.vertices:
            if v.co.z > (height * 0.44):
                top_weight.append(v.index)
        if top_weight and pin_top:
            pin_group.add(top_weight, 1.0, "REPLACE")
        cloth = obj.modifiers.new(name="Cloth", type="CLOTH")
        cloth.settings.quality = quality
        cloth.settings.mass = 0.3
        cloth.settings.tension_stiffness = 15
        cloth.settings.compression_stiffness = 10
        cloth.settings.shear_stiffness = 7
        cloth.settings.bending_stiffness = 0.5
        cloth.settings.vertex_group_mass = pin_group.name if pin_top else ""
        cloth.collision_settings.use_collision = False
        bpy.context.scene.frame_set(bpy.context.scene.frame_start)
        bpy.ops.ptcache.bake_all(bake=True)
        bpy.context.scene.frame_set(bpy.context.scene.frame_end)
    obj.location = loc
    solid = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    solid.thickness = 0.014 if simulate else 0.018
    sub = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 3 if simulate else 2
    sub.render_levels = 3 if simulate else 2
    apply_modifiers(obj)
    ensure_material_slot(obj, material)
    smart_uv(obj, island_margin=0.01)
    shade_smooth(obj)
    return parent_and_link(obj, parent, coll)


def organic_union(
    name: str,
    coll: bpy.types.Collection,
    parent: bpy.types.Object | None,
    material: bpy.types.Material,
    blobs: list[tuple[tuple[float, float, float], tuple[float, float, float]]],
    *,
    voxel: float = 0.018,
    subdiv: int = 1,
) -> bpy.types.Object:
    pieces: list[bpy.types.Object] = []
    for idx, (loc, scale) in enumerate(blobs):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=22, location=loc)
        obj = bpy.context.active_object
        obj.scale = scale
        apply_scale(obj)
        obj.name = f"{name}_blob_{idx}"
        pieces.append(obj)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in pieces:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    remesh = joined.modifiers.new(name="Remesh", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = voxel
    remesh.adaptivity = 0.0
    if subdiv:
        sub = joined.modifiers.new(name="Subsurf", type="SUBSURF")
        sub.levels = subdiv
        sub.render_levels = subdiv
    apply_modifiers(joined)
    ensure_material_slot(joined, material)
    smart_uv(joined, island_margin=0.01)
    shade_smooth(joined)
    return parent_and_link(joined, parent, coll)


def build_room_shell() -> None:
    coll = hozy_collection("HOZY_room_shell")
    root = root_empty("RoomShell", coll)
    wall = image_material("wallpaperHozy", "threejs/assets/generated/wallpaper_princess.png", repeat=(2.0, 1.6), roughness=0.92)
    floor = image_material("floorHozy", "threejs/assets/generated/floor_planks.png", repeat=(2.0, 1.4), roughness=0.6)
    dark_wood = image_material("woodDarkSolid", "threejs/assets/generated/wood_cream.png", repeat=(1.1, 1.1), roughness=0.66)
    cream_trim = image_material("paintedCreamTrim", "threejs/assets/generated/painted_cream.png", repeat=(1.4, 1.4), roughness=0.7)
    blush_panel = image_material("paintedBlushPanel", "threejs/assets/generated/painted_blush.png", repeat=(1.4, 1.6), roughness=0.78)
    warm_white = solid_material("warmWhite", (0.98, 0.95, 0.91, 1.0), roughness=0.82)
    glass = solid_material("shellGlass", (0.83, 0.91, 0.97, 0.30), roughness=0.06)
    sheer = image_material("shellSheer", "threejs/assets/generated/sheer_pink.png", repeat=(1.6, 1.2), roughness=0.95, alpha=0.55)
    bow = image_material("shellBow", "threejs/assets/generated/bow_print.png", repeat=(1.4, 1.4), roughness=0.88)

    rounded_box("Floor", (11.2, 10.2, 0.1), (0.0, -0.8, -0.05), floor, bevel=0.01, subdiv=1, coll=coll, parent=root)
    rounded_box("CeilingOuter", (11.0, 10.0, 0.08), (0.0, -0.8, 4.2), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("CeilingInset", (8.8, 7.8, 0.04), (0.0, -0.8, 4.13), warm_white, bevel=0.02, subdiv=0, coll=coll, parent=root)
    rounded_box("BackWall", (11.0, 0.08, 4.2), (0.0, -4.5, 2.1), wall, bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("LeftWall", (0.08, 10.0, 4.2), (-5.5, -0.8, 2.1), wall, bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("RightWall", (0.08, 10.0, 4.2), (5.5, -0.8, 2.1), wall, bevel=0.004, subdiv=0, coll=coll, parent=root)

    rounded_box("BackWainscot", (11.0, 0.09, 1.12), (0.0, -4.45, 0.56), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("LeftWainscot", (0.09, 10.0, 1.12), (-5.45, -0.8, 0.56), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("RightWainscot", (0.09, 10.0, 1.12), (5.45, -0.8, 0.56), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("BackRail", (11.1, 0.12, 0.10), (0.0, -4.42, 1.18), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("LeftRail", (0.12, 10.0, 0.10), (-5.42, -0.8, 1.18), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("RightRail", (0.12, 10.0, 0.10), (5.42, -0.8, 1.18), cream_trim, bevel=0.01, subdiv=0, coll=coll, parent=root)

    for bx in (-4.16, 4.16):
        rounded_box(f"Beam_{bx}", (0.09, 10.1, 0.11), (bx, -0.8, 4.04), dark_wood, bevel=0.012, subdiv=1, coll=coll, parent=root)
    cylinder_obj("CeilingMedallion", 0.52, 0.06, (0.0, -0.8, 4.08), cream_trim, rot=(math.pi / 2.0, 0.0, 0.0), coll=coll, parent=root)

    for x in (-3.0, 0.0, 3.0):
        rounded_box(f"BackPanelOuter_{x}", (2.2, 0.03, 2.0), (x, -4.43, 2.0), cream_trim, bevel=0.02, subdiv=0, coll=coll, parent=root)
        rounded_box(f"BackPanelInner_{x}", (1.84, 0.024, 1.60), (x, -4.40, 2.0), warm_white, bevel=0.01, subdiv=0, coll=coll, parent=root)

    rounded_box("WindowReveal", (1.2, 2.7, 2.1), (4.92, -0.2, 2.08), cream_trim, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.02, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowFrame", (0.12, 2.52, 1.86), (5.38, -0.2, 2.10), cream_trim, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.02, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowMullionV", (0.03, 2.1, 0.06), (5.35, -0.2, 2.10), cream_trim, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.008, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowMullionH", (0.03, 1.96, 0.06), (5.35, -0.2, 2.10), cream_trim, rot=(0.0, math.pi / 2.0, math.pi / 2.0), bevel=0.008, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowGlassA", (0.02, 0.95, 0.96), (5.33, -0.74, 2.56), glass, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowGlassB", (0.02, 0.95, 0.96), (5.33, 0.34, 2.56), glass, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowGlassC", (0.02, 0.95, 0.96), (5.33, -0.74, 1.64), glass, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowGlassD", (0.02, 0.95, 0.96), (5.33, 0.34, 1.64), glass, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("WindowSill", (0.92, 2.56, 0.08), (4.98, -0.2, 1.02), cream_trim, rot=(0.0, 0.0, math.pi / 2.0), bevel=0.014, subdiv=0, coll=coll, parent=root)
    cloth_panel("WindowCurtainOuter", 0.36, 2.12, (5.06, -1.34, 2.18), bow, folds=12, amplitude=0.06, simulate=False, x_subdivisions=80, y_subdivisions=64, coll=coll, parent=root)
    cloth_panel("WindowCurtainInner", 0.26, 2.06, (5.02, 0.94, 2.14), sheer, folds=13, amplitude=0.035, simulate=False, x_subdivisions=72, y_subdivisions=60, coll=coll, parent=root)
    cloth_panel("WindowValance", 0.40, 2.70, (5.10, -0.22, 3.12), bow, folds=16, amplitude=0.028, simulate=False, x_subdivisions=84, y_subdivisions=26, coll=coll, parent=root)


def build_rug() -> None:
    coll = hozy_collection("HOZY_furniture_rug")
    root = root_empty("FurnitureRoot", coll)
    rug_mat = image_material("rugFancy", "threejs/assets/generated/rug_medallion.png", repeat=(1.0, 1.0), roughness=0.92)
    edge_mat = solid_material("rugEdgeSolid", (0.86, 0.73, 0.50, 1.0), roughness=0.88)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=84, y_subdivisions=64, size=1.0, location=(0, 0, 0))
    rug = bpy.context.active_object
    rug.name = "RugBody"
    rug.scale = (2.34, 1.84, 1.0)
    apply_scale(rug)
    for v in rug.data.vertices:
        rx = abs(v.co.x) / 2.34
        ry = abs(v.co.y) / 1.84
        corner_push = max(0.0, (rx ** 4 + ry ** 4) - 1.0)
        if corner_push > 0.0:
            scale = 1.0 - min(0.18, corner_push * 0.24)
            v.co.x *= scale
            v.co.y *= scale
        edge = max(abs(v.co.x) / 2.34, abs(v.co.y) / 1.84)
        ripple = math.sin(v.co.x * 3.1) * math.cos(v.co.y * 2.5) * 0.004
        center_lift = 0.010 * (1.0 - min(edge, 1.0))
        edge_roll = max(0.0, edge - 0.82) * 0.018
        v.co.z = ripple + center_lift - edge_roll
    solid = rug.modifiers.new(name="Solidify", type="SOLIDIFY")
    solid.thickness = 0.024
    sub = rug.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 2
    apply_modifiers(rug)
    ensure_material_slot(rug, rug_mat)
    smart_uv(rug)
    shade_smooth(rug)
    parent_and_link(rug, root, coll)

    border = rounded_box("RugBorder", (4.70, 3.70, 0.012), (0.0, 0.0, 0.030), edge_mat, bevel=0.012, subdiv=0, coll=coll, parent=root)
    border.location.z = 0.016
    inset_mat = solid_material("rugInsetSoft", (0.95, 0.88, 0.76, 1.0), roughness=0.92)
    inset = rounded_box("RugInset", (4.34, 3.32, 0.006), (0.0, 0.0, 0.034), inset_mat, bevel=0.010, subdiv=0, coll=coll, parent=root)
    inset.location.z = 0.026
    fringe_mat = solid_material("fringeGold", (0.94, 0.83, 0.50, 1.0), roughness=0.9)
    for side in (-1, 1):
        x = side * 2.38
        for zi in range(-17, 18):
            z = zi * 0.098
            cylinder_obj(f"FringeX_{side}_{zi}", 0.006, 0.12, (x, z, 0.010), fringe_mat, rot=(0.0, math.pi / 2.0, 0.0), verts=8, coll=coll, parent=root)
    for side in (-1, 1):
        y = side * 1.88
        for xi in range(-22, 23):
            x = xi * 0.096
            cylinder_obj(f"FringeY_{side}_{xi}", 0.006, 0.10, (x, y, 0.010), fringe_mat, rot=(math.pi / 2.0, 0.0, 0.0), verts=8, coll=coll, parent=root)


def build_bed() -> None:
    coll = hozy_collection("HOZY_furniture_bed")
    root = root_empty("FurnitureRoot", coll)
    frame_wood = image_material("bedFrameWoodSoft", "threejs/assets/generated/wood_cream.png", repeat=(1.0, 1.0), roughness=0.7)
    painted_cream = image_material("bedPaintedCream", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.8)
    painted_blush = image_material("bedPaintedBlush", "threejs/assets/generated/painted_blush.png", repeat=(1.0, 1.0), roughness=0.82)
    quilt = image_material("bedQuilt", "threejs/assets/generated/quilt_soft_pink.png", repeat=(2.1, 1.5), roughness=0.92)
    cream = image_material("bedCream", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.9)
    sheer = image_material("bedSheerSoft", "threejs/assets/generated/sheer_pink.png", repeat=(1.2, 1.2), roughness=0.96, alpha=0.55, transmission=0.04)
    bow = image_material("bedBow", "threejs/assets/generated/bow_print.png", repeat=(1.2, 1.0), roughness=0.88)
    gold = solid_material("bedGold", (0.93, 0.77, 0.34, 1.0), roughness=0.34, metallic=0.06)

    rounded_box("Base", (2.60, 1.82, 0.18), (0.0, 0.0, 0.09), frame_wood, bevel=0.038, subdiv=1, coll=coll, parent=root)
    rounded_box("Headboard", (2.58, 0.10, 1.20), (0.0, -0.92, 0.82), painted_cream, bevel=0.05, subdiv=1, coll=coll, parent=root)
    sphere_obj("HeadboardCrest", 0.30, (0.0, -0.92, 1.48), painted_blush, scale=(3.0, 0.32, 0.82), coll=coll, parent=root)
    rounded_box("Footboard", (2.42, 0.08, 0.28), (0.0, 0.92, 0.18), painted_cream, bevel=0.03, subdiv=1, coll=coll, parent=root)
    rounded_box("HeadInset", (2.08, 0.045, 0.86), (0.0, -0.90, 0.84), quilt, bevel=0.03, subdiv=1, coll=coll, parent=root)
    rounded_box("Mattress", (2.38, 1.62, 0.26), (0.0, 0.0, 0.34), cream, bevel=0.06, subdiv=2, coll=coll, parent=root)
    rounded_box("Quilt", (2.46, 1.72, 0.13), (0.0, 0.02, 0.50), quilt, bevel=0.065, subdiv=2, coll=coll, parent=root)
    rounded_box("QuiltFold", (2.46, 0.42, 0.09), (0.0, 0.54, 0.56), bow, bevel=0.05, subdiv=2, coll=coll, parent=root)
    for px in (-0.58, 0.58):
        rounded_box("Pillow", (0.70, 0.44, 0.18), (px, -0.48, 0.62), cream, bevel=0.08, subdiv=2, coll=coll, parent=root)
    for sx, sy in ((-1.16, -0.84), (1.16, -0.84), (-1.16, 0.84), (1.16, 0.84)):
        cylinder_obj("Post", 0.034, 2.10, (sx, sy, 1.08), frame_wood, coll=coll, parent=root)
        sphere_obj("Finial", 0.06, (sx, sy, 2.13), gold, coll=coll, parent=root)
    rounded_box("RailL", (0.04, 1.68, 0.04), (-1.16, 0.0, 2.05), frame_wood, bevel=0.008, subdiv=1, coll=coll, parent=root)
    rounded_box("RailR", (0.04, 1.68, 0.04), (1.16, 0.0, 2.05), frame_wood, bevel=0.008, subdiv=1, coll=coll, parent=root)
    rounded_box("RailBack", (2.32, 0.04, 0.04), (0.0, -0.84, 2.05), frame_wood, bevel=0.008, subdiv=1, coll=coll, parent=root)
    rounded_box("RailFront", (2.32, 0.04, 0.04), (0.0, 0.84, 2.05), frame_wood, bevel=0.008, subdiv=1, coll=coll, parent=root)
    rounded_box("CanopyTop", (2.22, 1.62, 0.02), (0.0, 0.0, 2.07), sheer, bevel=0.006, subdiv=0, coll=coll, parent=root)
    cloth_panel("CurtainLeftOuter", 0.10, 1.20, (-1.04, -0.10, 1.46), bow, folds=9, amplitude=0.03, simulate=False, x_subdivisions=54, y_subdivisions=44, coll=coll, parent=root)
    cloth_panel("CurtainLeftInner", 0.08, 1.18, (-1.10, 0.06, 1.44), sheer, folds=10, amplitude=0.02, simulate=False, x_subdivisions=54, y_subdivisions=44, coll=coll, parent=root)
    cloth_panel("CurtainRightOuter", 0.10, 1.20, (1.04, -0.10, 1.46), bow, folds=9, amplitude=0.03, simulate=False, x_subdivisions=54, y_subdivisions=44, coll=coll, parent=root)
    cloth_panel("CurtainRightInner", 0.08, 1.18, (1.10, 0.06, 1.44), sheer, folds=10, amplitude=0.02, simulate=False, x_subdivisions=54, y_subdivisions=44, coll=coll, parent=root)
    cloth_panel("ValanceBack", 1.88, 0.14, (0.0, -0.82, 1.96), bow, folds=10, amplitude=0.014, simulate=False, x_subdivisions=58, y_subdivisions=16, coll=coll, parent=root)
    cloth_panel("ValanceFront", 1.88, 0.14, (0.0, 0.82, 1.96), bow, folds=10, amplitude=0.014, simulate=False, x_subdivisions=58, y_subdivisions=16, coll=coll, parent=root)
    rounded_box("TieLeftCenter", (0.024, 0.06, 0.11), (-1.04, -0.10, 1.12), gold, bevel=0.008, subdiv=0, coll=coll, parent=root)
    sphere_obj("TieLeftWingA", 0.03, (-1.04, -0.06, 1.12), gold, scale=(1.0, 0.5, 0.5), coll=coll, parent=root)
    sphere_obj("TieLeftWingB", 0.03, (-1.04, -0.14, 1.12), gold, scale=(1.0, 0.5, 0.5), coll=coll, parent=root)
    rounded_box("TieRightCenter", (0.024, 0.06, 0.11), (1.04, -0.10, 1.12), gold, bevel=0.008, subdiv=0, coll=coll, parent=root)
    sphere_obj("TieRightWingA", 0.03, (1.04, -0.06, 1.12), gold, scale=(1.0, 0.5, 0.5), coll=coll, parent=root)
    sphere_obj("TieRightWingB", 0.03, (1.04, -0.14, 1.12), gold, scale=(1.0, 0.5, 0.5), coll=coll, parent=root)


def build_nightstand() -> None:
    coll = hozy_collection("HOZY_furniture_nightstand")
    root = root_empty("FurnitureRoot", coll)
    cream_wood = image_material("nightstandCreamSolid", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.72)
    mid_wood = image_material("nightstandWoodSolid", "threejs/assets/generated/wood_mid.png", repeat=(1.0, 1.0), roughness=0.58)
    gold = solid_material("nightstandGold", (0.93, 0.77, 0.34, 1.0), roughness=0.32, metallic=0.06)
    rounded_box("Body", (0.62, 0.52, 0.54), (0.0, 0.0, 0.28), cream_wood, bevel=0.04, subdiv=1, coll=coll, parent=root)
    rounded_box("Top", (0.68, 0.58, 0.05), (0.0, 0.0, 0.56), cream_wood, bevel=0.02, subdiv=0, coll=coll, parent=root)
    rounded_box("Drawer", (0.42, 0.08, 0.18), (0.0, 0.24, 0.30), mid_wood, bevel=0.02, subdiv=0, coll=coll, parent=root)
    sphere_obj("Knob", 0.03, (0.0, 0.29, 0.30), gold, coll=coll, parent=root)
    for sx, sy in ((-0.23, -0.18), (0.23, -0.18), (-0.23, 0.18), (0.23, 0.18)):
        cylinder_obj("Leg", 0.028, 0.18, (sx, sy, 0.09), mid_wood, coll=coll, parent=root)


def build_plant() -> None:
    coll = hozy_collection("HOZY_furniture_plant")
    root = root_empty("FurnitureRoot", coll)
    pot = image_material("plantPot", "threejs/assets/generated/painted_blush.png", repeat=(1.0, 1.0), roughness=0.82)
    soil = solid_material("plantSoil", (0.22, 0.13, 0.08, 1.0), roughness=0.98)
    leaf = solid_material("plantLeaf", (0.36, 0.67, 0.38, 1.0), roughness=0.85)
    flower = solid_material("plantFlower", (0.99, 0.63, 0.78, 1.0), roughness=0.84)
    cylinder_obj("Pot", 0.17, 0.24, (0.0, 0.0, 0.12), pot, coll=coll, parent=root)
    cylinder_obj("Rim", 0.18, 0.05, (0.0, 0.0, 0.245), pot, coll=coll, parent=root)
    cylinder_obj("Soil", 0.155, 0.02, (0.0, 0.0, 0.27), soil, coll=coll, parent=root)
    organic_union("LeafCluster", coll, root, leaf, [
        ((0.0, 0.0, 0.42), (0.20, 0.12, 0.30)),
        ((-0.12, 0.02, 0.56), (0.09, 0.06, 0.22)),
        ((0.14, 0.03, 0.54), (0.10, 0.06, 0.20)),
        ((0.0, -0.04, 0.62), (0.08, 0.05, 0.18)),
        ((0.0, 0.10, 0.50), (0.08, 0.05, 0.18)),
    ], voxel=0.024, subdiv=1)
    sphere_obj("FlowerA", 0.03, (0.0, 0.11, 0.64), flower, coll=coll, parent=root)
    sphere_obj("FlowerB", 0.025, (-0.07, 0.12, 0.57), flower, coll=coll, parent=root)
    sphere_obj("FlowerC", 0.025, (0.09, 0.11, 0.58), flower, coll=coll, parent=root)


def build_bookshelf() -> None:
    coll = hozy_collection("HOZY_furniture_bookshelf")
    root = root_empty("FurnitureRoot", coll)
    mid_wood = image_material("shelfMidSolid", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.72)
    dark_wood = image_material("shelfDarkSolid", "threejs/assets/generated/wood_cream.png", repeat=(1.0, 1.0), roughness=0.66)
    rounded_box("SideL", (0.14, 0.48, 2.28), (-0.50, 0.0, 1.14), mid_wood, bevel=0.03, subdiv=1, coll=coll, parent=root)
    rounded_box("SideR", (0.14, 0.48, 2.28), (0.50, 0.0, 1.14), mid_wood, bevel=0.03, subdiv=1, coll=coll, parent=root)
    rounded_box("Top", (1.18, 0.48, 0.12), (0.0, 0.0, 2.24), mid_wood, bevel=0.02, subdiv=0, coll=coll, parent=root)
    sphere_obj("TopArch", 0.18, (0.0, -0.02, 2.38), mid_wood, scale=(3.8, 0.45, 1.0), coll=coll, parent=root)
    rounded_box("Bottom", (1.18, 0.48, 0.12), (0.0, 0.0, 0.10), mid_wood, bevel=0.02, subdiv=0, coll=coll, parent=root)
    rounded_box("Shelf1", (1.12, 0.44, 0.08), (0.0, 0.0, 0.80), dark_wood, bevel=0.015, subdiv=0, coll=coll, parent=root)
    rounded_box("Shelf2", (1.12, 0.44, 0.08), (0.0, 0.0, 1.52), dark_wood, bevel=0.015, subdiv=0, coll=coll, parent=root)
    rounded_box("Back", (1.04, 0.06, 2.16), (0.0, -0.22, 1.14), image_material("shelfBackBlush", "threejs/assets/generated/painted_blush.png", repeat=(1.0, 1.0), roughness=0.78), bevel=0.008, subdiv=0, coll=coll, parent=root)
    palette = [
        solid_material("bookRose", (0.78, 0.32, 0.42, 1.0), roughness=0.8),
        solid_material("bookBlue", (0.34, 0.46, 0.84, 1.0), roughness=0.8),
        solid_material("bookGreen", (0.38, 0.70, 0.45, 1.0), roughness=0.82),
        solid_material("bookGold", (0.86, 0.65, 0.24, 1.0), roughness=0.78),
    ]
    for shelf_i, z in enumerate((0.34, 1.04, 1.74)):
        x = -0.34
        for book_i in range(5):
            width = 0.08 + 0.02 * (book_i % 3)
            height = 0.34 + 0.07 * ((book_i + shelf_i) % 3)
            rounded_box("Book", (width, 0.22, height), (x, 0.06, z + height / 2.0 - 0.02), palette[(book_i + shelf_i) % len(palette)], bevel=0.006, subdiv=0, coll=coll, parent=root)
            x += width + 0.04


def build_dresser() -> None:
    coll = hozy_collection("HOZY_furniture_dresser")
    root = root_empty("FurnitureRoot", coll)
    cream_wood = image_material("dresserBlushSolid", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.76)
    dark_wood = image_material("dresserWoodSolid", "threejs/assets/generated/wood_cream.png", repeat=(1.0, 1.0), roughness=0.68)
    top_trim = image_material("dresserTopTrimSolid", "threejs/assets/generated/painted_blush.png", repeat=(1.0, 1.0), roughness=0.68)
    gold = solid_material("dresserGold", (0.93, 0.76, 0.34, 1.0), roughness=0.32, metallic=0.08)
    glass = solid_material("dresserGlass", (0.84, 0.92, 0.98, 0.36), roughness=0.08)
    rounded_box("Body", (1.06, 0.44, 0.90), (0.0, 0.0, 0.45), cream_wood, bevel=0.05, subdiv=1, coll=coll, parent=root)
    rounded_box("Top", (1.14, 0.50, 0.05), (0.0, 0.0, 0.94), top_trim, bevel=0.015, subdiv=0, coll=coll, parent=root)
    for z in (0.21, 0.46, 0.71):
        rounded_box("Drawer", (0.86, 0.07, 0.18), (0.0, 0.22, z), dark_wood, bevel=0.018, subdiv=0, coll=coll, parent=root)
        sphere_obj("KnobL", 0.022, (-0.14, 0.29, z), gold, coll=coll, parent=root)
        sphere_obj("KnobR", 0.022, (0.14, 0.29, z), gold, coll=coll, parent=root)
    for sx, sy in ((-0.39, -0.18), (0.39, -0.18), (-0.39, 0.18), (0.39, 0.18)):
        cylinder_obj("Leg", 0.028, 0.18, (sx, sy, 0.09), dark_wood, coll=coll, parent=root)
    rounded_box("MirrorBase", (0.34, 0.10, 0.05), (0.0, 0.02, 1.02), dark_wood, bevel=0.012, subdiv=0, coll=coll, parent=root)
    rounded_box("MirrorSupportL", (0.04, 0.04, 0.14), (-0.12, 0.00, 1.10), dark_wood, bevel=0.008, subdiv=0, coll=coll, parent=root)
    rounded_box("MirrorSupportR", (0.04, 0.04, 0.14), (0.12, 0.00, 1.10), dark_wood, bevel=0.008, subdiv=0, coll=coll, parent=root)
    rounded_box("MirrorFrame", (0.26, 0.038, 0.16), (0.0, -0.02, 1.20), dark_wood, rot=(-0.05, 0.0, 0.0), bevel=0.012, subdiv=1, coll=coll, parent=root)
    rounded_box("MirrorGlass", (0.20, 0.018, 0.10), (0.0, -0.01, 1.20), glass, rot=(-0.05, 0.0, 0.0), bevel=0.004, subdiv=0, coll=coll, parent=root)


def build_desk() -> None:
    coll = hozy_collection("HOZY_furniture_desk")
    root = root_empty("FurnitureRoot", coll)
    mid_wood = image_material("deskWoodSolid", "threejs/assets/generated/wood_mid.png", repeat=(1.0, 1.0), roughness=0.58)
    cream_wood = image_material("deskCreamSolid", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.7)
    rounded_box("Top", (1.56, 0.68, 0.07), (0.0, 0.0, 0.78), mid_wood, bevel=0.035, subdiv=1, coll=coll, parent=root)
    rounded_box("ApronFront", (1.34, 0.05, 0.10), (0.0, 0.31, 0.70), cream_wood, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("ApronBack", (1.34, 0.05, 0.10), (0.0, -0.31, 0.70), cream_wood, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("DrawerStack", (0.28, 0.56, 0.62), (0.52, 0.0, 0.31), cream_wood, bevel=0.03, subdiv=1, coll=coll, parent=root)
    for z in (0.18, 0.44):
        rounded_box("DeskDrawer", (0.22, 0.07, 0.16), (0.52, 0.245, z), mid_wood, bevel=0.012, subdiv=0, coll=coll, parent=root)
    for sx, sy in ((-0.62, -0.25), (-0.62, 0.25), (0.66, -0.25), (0.66, 0.25)):
        cylinder_obj("Leg", 0.026, 0.78, (sx, sy, 0.39), mid_wood, coll=coll, parent=root)
    rounded_box("Shelf", (0.76, 0.42, 0.04), (-0.12, 0.0, 0.34), cream_wood, bevel=0.008, subdiv=0, coll=coll, parent=root)
    rounded_box("Book", (0.20, 0.28, 0.05), (-0.26, 0.08, 0.83), image_material("deskBookTex", "threejs/assets/generated/bow_print.png", repeat=(1.0, 1.0), roughness=0.82), bevel=0.01, subdiv=0, coll=coll, parent=root)
    cylinder_obj("Cup", 0.07, 0.18, (-0.44, 0.14, 0.88), solid_material("deskCup", (0.76, 0.44, 0.58, 1.0), roughness=0.76), coll=coll, parent=root)


def build_desk_chair() -> None:
    coll = hozy_collection("HOZY_furniture_desk_chair")
    root = root_empty("FurnitureRoot", coll)
    wood = image_material("chairWoodSolid", "threejs/assets/generated/wood_cream.png", repeat=(1.0, 1.0), roughness=0.68)
    cushion = image_material("chairCushion", "threejs/assets/generated/quilt_soft_pink.png", repeat=(1.0, 1.0), roughness=0.9)
    rounded_box("Seat", (0.74, 0.68, 0.08), (0.0, 0.0, 0.0), wood, bevel=0.02, subdiv=1, coll=coll, parent=root)
    rounded_box("SeatCushion", (0.66, 0.58, 0.14), (0.0, 0.0, 0.12), cushion, bevel=0.05, subdiv=2, coll=coll, parent=root)
    rounded_box("BackRailLow", (0.70, 0.08, 0.08), (0.0, 0.32, 0.24), wood, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("BackRailHigh", (0.70, 0.08, 0.08), (0.0, 0.32, 0.82), wood, bevel=0.01, subdiv=0, coll=coll, parent=root)
    rounded_box("BackCushion", (0.52, 0.08, 0.42), (0.0, 0.29, 0.54), cushion, bevel=0.04, subdiv=2, coll=coll, parent=root)
    for x in (-0.26, 0.0, 0.26):
        cylinder_obj("Spindle", 0.022, 0.62, (x, 0.32, 0.52), wood, coll=coll, parent=root)
    for sx, sy in ((-0.28, -0.26), (0.28, -0.26), (-0.28, 0.26), (0.28, 0.26)):
        cylinder_obj("Leg", 0.026, 0.52, (sx, sy, -0.26), wood, coll=coll, parent=root)
    rounded_box("CrossA", (0.56, 0.03, 0.03), (0.0, 0.0, -0.30), wood, bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("CrossB", (0.03, 0.50, 0.03), (0.0, 0.0, -0.30), wood, bevel=0.004, subdiv=0, coll=coll, parent=root)


def build_decor_fairy_upgrade() -> None:
    coll = hozy_collection("HOZY_decor_fairy_upgrade")
    root = root_empty("DecorRoot", coll)
    gold = solid_material("fairyGold", (0.93, 0.77, 0.34, 1.0), roughness=0.28, metallic=0.08)
    crystal = solid_material("fairyCrystal", (0.94, 0.88, 1.0, 0.55), roughness=0.08, transmission=0.2)
    pink = image_material("fairyRibbon", "threejs/assets/generated/bow_print.png", repeat=(1.0, 1.0), roughness=0.82)
    sphere_obj("Core", 0.12, (0.0, 0.0, 0.22), crystal, coll=coll, parent=root)
    for ang in (0.0, math.pi / 2.0, math.pi / 4.0, -math.pi / 4.0):
        rounded_box("Wing", (0.42, 0.03, 0.14), (math.cos(ang) * 0.16, math.sin(ang) * 0.16, 0.22), pink, rot=(0.0, 0.0, ang), bevel=0.02, subdiv=1, coll=coll, parent=root)
    cylinder_obj("Stand", 0.02, 0.34, (0.0, 0.0, 0.09), gold, coll=coll, parent=root)
    cylinder_obj("Base", 0.14, 0.04, (0.0, 0.0, 0.02), gold, coll=coll, parent=root)


def build_decor_plush_rug_2() -> None:
    coll = hozy_collection("HOZY_decor_plush_rug_2")
    root = root_empty("DecorRoot", coll)
    plush = image_material("plushRugTwo", "threejs/assets/generated/quilt_soft_pink.png", repeat=(1.2, 1.2), roughness=0.94)
    trim = image_material("plushRugTwoTrim", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.82)
    rounded_box("MiniRug", (1.32, 0.92, 0.06), (0.0, 0.0, 0.03), plush, bevel=0.05, subdiv=2, coll=coll, parent=root)
    rounded_box("MiniRugInset", (1.04, 0.64, 0.03), (0.0, 0.0, 0.055), trim, bevel=0.03, subdiv=1, coll=coll, parent=root)


def build_decor_star_mobile() -> None:
    coll = hozy_collection("HOZY_decor_star_mobile")
    root = root_empty("DecorRoot", coll)
    gold = solid_material("mobileGold", (0.93, 0.77, 0.34, 1.0), roughness=0.3, metallic=0.06)
    pink = solid_material("mobilePink", (0.97, 0.70, 0.84, 1.0), roughness=0.78)
    cylinder_obj("MobileStem", 0.015, 0.52, (0.0, 0.0, -0.02), gold, coll=coll, parent=root)
    rounded_box("ArmA", (0.44, 0.02, 0.02), (0.0, 0.0, -0.20), gold, bevel=0.004, subdiv=0, coll=coll, parent=root)
    rounded_box("ArmB", (0.28, 0.02, 0.02), (0.08, 0.0, -0.34), gold, bevel=0.004, subdiv=0, coll=coll, parent=root)
    for x, z, scale in ((-0.18, -0.28, 1.0), (0.18, -0.28, 0.8), (-0.04, -0.44, 0.72), (0.22, -0.44, 0.62)):
        cylinder_obj("DropLine", 0.006, 0.16, (x, 0.0, z + 0.02), gold, coll=coll, parent=root)
        sphere_obj("StarCharm", 0.06 * scale, (x, 0.0, z - 0.08), pink, scale=(1.0, 0.34, 1.0), coll=coll, parent=root)


def build_decor_moon_cactus() -> None:
    coll = hozy_collection("HOZY_decor_moon_cactus")
    root = root_empty("DecorRoot", coll)
    pot = image_material("moonCactusPot", "threejs/assets/generated/painted_cream.png", repeat=(1.0, 1.0), roughness=0.76)
    green = solid_material("moonCactusGreen", (0.45, 0.74, 0.48, 1.0), roughness=0.84)
    bloom = solid_material("moonCactusBloom", (0.97, 0.63, 0.78, 1.0), roughness=0.82)
    cylinder_obj("Pot", 0.13, 0.16, (0.0, 0.0, 0.08), pot, coll=coll, parent=root)
    organic_union("CactusBody", coll, root, green, [
        ((0.0, 0.0, 0.24), (0.10, 0.10, 0.18)),
        ((-0.08, 0.02, 0.30), (0.05, 0.05, 0.12)),
        ((0.08, 0.02, 0.30), (0.05, 0.05, 0.12)),
    ], voxel=0.02, subdiv=1)
    sphere_obj("Bloom", 0.05, (0.0, 0.0, 0.42), bloom, scale=(1.0, 0.8, 0.7), coll=coll, parent=root)


def build_decor_crystal_globe() -> None:
    coll = hozy_collection("HOZY_decor_crystal_globe")
    root = root_empty("DecorRoot", coll)
    gold = solid_material("crystalGold", (0.93, 0.77, 0.34, 1.0), roughness=0.3, metallic=0.06)
    glass = solid_material("crystalGlass", (0.87, 0.95, 1.0, 0.42), roughness=0.06, transmission=0.22)
    star = solid_material("crystalStar", (0.98, 0.86, 0.54, 1.0), roughness=0.55)
    cylinder_obj("Base", 0.16, 0.08, (0.0, 0.0, 0.04), gold, coll=coll, parent=root)
    sphere_obj("Globe", 0.22, (0.0, 0.0, 0.28), glass, coll=coll, parent=root)
    sphere_obj("InnerStarA", 0.05, (0.0, 0.0, 0.32), star, scale=(1.0, 0.28, 1.0), coll=coll, parent=root)
    sphere_obj("InnerStarB", 0.05, (0.0, 0.0, 0.32), star, scale=(0.28, 1.0, 1.0), coll=coll, parent=root)


def build_decor_constellation_tap() -> None:
    coll = hozy_collection("HOZY_decor_constellation_tap")
    root = root_empty("DecorRoot", coll)
    gold = solid_material("tapGold", (0.93, 0.77, 0.34, 1.0), roughness=0.32, metallic=0.06)
    crystal = solid_material("tapCrystal", (0.88, 0.92, 1.0, 0.55), roughness=0.08, transmission=0.2)
    rounded_box("Pedestal", (0.34, 0.22, 0.08), (0.0, 0.0, 0.04), gold, bevel=0.02, subdiv=1, coll=coll, parent=root)
    cylinder_obj("Stem", 0.05, 0.24, (0.0, -0.04, 0.18), gold, rot=(math.pi / 2.0, 0.0, 0.0), coll=coll, parent=root)
    cylinder_obj("Spout", 0.03, 0.22, (0.10, 0.0, 0.24), gold, rot=(0.0, math.pi / 2.0, 0.0), coll=coll, parent=root)
    sphere_obj("Handle", 0.06, (-0.12, 0.0, 0.24), crystal, scale=(1.0, 0.36, 1.0), coll=coll, parent=root)


def build_soft_face(coll, parent, eye_color, blush_color, nose_color, *, eye_y=-0.25, eye_z=1.02, eye_sep=0.12) -> None:
    eye_mat = solid_material(f"eye_{eye_color}", eye_color, roughness=0.9)
    hi_mat = solid_material("eyeHighlight", (1.0, 0.98, 0.98, 1.0), roughness=0.3)
    blush_mat = solid_material("blush", blush_color, roughness=0.92)
    nose_mat = solid_material("nose", nose_color, roughness=0.84)
    for sx in (-1, 1):
        disc_obj("EyePatch", 0.050, (sx * eye_sep, eye_y, eye_z), eye_mat, thickness=0.008, coll=coll, parent=parent)
        disc_obj("EyeHighlight", 0.014, (sx * eye_sep + 0.016, eye_y - 0.004, eye_z + 0.012), hi_mat, thickness=0.004, coll=coll, parent=parent)
        disc_obj("Blush", 0.045, (sx * (eye_sep + 0.075), eye_y + 0.018, eye_z - 0.06), blush_mat, thickness=0.004, coll=coll, parent=parent)
    sphere_obj("Nose", 0.028, (0.0, eye_y - 0.05, eye_z - 0.02), nose_mat, scale=(1.1, 0.8, 0.9), coll=coll, parent=parent)
    rounded_box("Smile", (0.07, 0.015, 0.01), (0.0, eye_y - 0.08, eye_z - 0.08), nose_mat, bevel=0.004, subdiv=0, coll=coll, parent=parent)


def build_bear_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_bear")
    root = root_empty("BearRoot", coll)
    body_mat = image_material("bearPlush", "threejs/assets/generated/plush_bear.png", repeat=(1.0, 1.0), roughness=0.94)
    belly_mat = image_material("bearBelly", "threejs/assets/generated/plush_belly_cream.png", repeat=(1.0, 1.0), roughness=0.96)
    bow_mat = solid_material("bearBow", (0.95, 0.48, 0.64, 1.0), roughness=0.88)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.0, 0.34), (0.32, 0.26, 0.38)),
        ((0.0, 0.02, 0.12), (0.28, 0.24, 0.24)),
        ((-0.17, -0.02, -0.04), (0.12, 0.10, 0.16)),
        ((0.17, -0.02, -0.04), (0.12, 0.10, 0.16)),
    ], voxel=0.035, subdiv=1)
    sphere_obj("BellyPatch", 0.19, (0.0, -0.14, 0.26), belly_mat, scale=(0.95, 0.36, 1.15), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [
        ((-0.34, -0.02, 0.42), (0.11, 0.09, 0.20)),
        ((-0.47, -0.08, 0.30), (0.08, 0.07, 0.12)),
    ], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [
        ((0.34, -0.02, 0.42), (0.11, 0.09, 0.20)),
        ((0.47, -0.08, 0.30), (0.08, 0.07, 0.12)),
    ], voxel=0.03, subdiv=1)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.02), (0.31, 0.29, 0.29)),
        ((0.0, -0.18, 0.94), (0.18, 0.12, 0.14)),
        ((-0.24, -0.02, 1.28), (0.09, 0.07, 0.09)),
        ((0.24, -0.02, 1.28), (0.09, 0.07, 0.09)),
    ], voxel=0.03, subdiv=1)
    build_soft_face(coll, head, (0.27, 0.19, 0.25, 1.0), (0.98, 0.73, 0.78, 1.0), (0.58, 0.36, 0.22, 1.0))
    sphere_obj("MuzzlePatch", 0.17, (0.0, -0.18, 0.95), belly_mat, scale=(0.95, 0.55, 0.85), coll=coll, parent=head)
    sphere_obj("BowL", 0.07, (-0.08, -0.04, 1.33), bow_mat, scale=(1.2, 0.55, 0.8), coll=coll, parent=head)
    sphere_obj("BowR", 0.07, (0.08, -0.04, 1.33), bow_mat, scale=(1.2, 0.55, 0.8), coll=coll, parent=head)
    sphere_obj("BowC", 0.03, (0.0, -0.04, 1.33), bow_mat, coll=coll, parent=head)
    set_origin(head, (0.0, 0.0, 0.70))
    set_origin(l_arm, (-0.22, 0.0, 0.46))
    set_origin(r_arm, (0.22, 0.0, 0.46))


def build_bunny_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_bunny")
    root = root_empty("BunnyRoot", coll)
    body_mat = image_material("bunnyPlush", "threejs/assets/generated/plush_bunny.png", roughness=0.96)
    belly_mat = image_material("bunnyBelly", "threejs/assets/generated/plush_belly_cream.png", roughness=0.97)
    ear_mat = solid_material("bunnyEar", (0.97, 0.62, 0.76, 1.0), roughness=0.9)
    bow_mat = solid_material("bunnyBow", (0.94, 0.30, 0.60, 1.0), roughness=0.86)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.0, 0.34), (0.30, 0.24, 0.38)),
        ((0.0, 0.02, 0.10), (0.26, 0.22, 0.22)),
        ((0.0, 0.18, 0.08), (0.10, 0.10, 0.10)),
    ], voxel=0.034, subdiv=1)
    sphere_obj("BellyPatch", 0.18, (0.0, -0.14, 0.24), belly_mat, scale=(0.95, 0.34, 1.15), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [
        ((-0.32, -0.04, 0.42), (0.10, 0.08, 0.18)),
        ((-0.42, -0.12, 0.24), (0.07, 0.07, 0.11)),
    ], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [
        ((0.32, -0.04, 0.42), (0.10, 0.08, 0.18)),
        ((0.42, -0.12, 0.24), (0.07, 0.07, 0.11)),
    ], voxel=0.03, subdiv=1)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.00), (0.29, 0.27, 0.28)),
        ((0.0, -0.19, 0.94), (0.16, 0.12, 0.13)),
    ], voxel=0.03, subdiv=1)
    sphere_obj("EarL", 0.08, (-0.12, -0.02, 1.48), body_mat, scale=(0.55, 0.38, 2.2), coll=coll, parent=head)
    sphere_obj("EarR", 0.08, (0.12, -0.02, 1.48), body_mat, scale=(0.55, 0.38, 2.2), coll=coll, parent=head)
    sphere_obj("EarInnerL", 0.05, (-0.12, -0.08, 1.48), ear_mat, scale=(0.36, 0.20, 1.8), coll=coll, parent=head)
    sphere_obj("EarInnerR", 0.05, (0.12, -0.08, 1.48), ear_mat, scale=(0.36, 0.20, 1.8), coll=coll, parent=head)
    build_soft_face(coll, head, (0.35, 0.20, 0.30, 1.0), (0.98, 0.74, 0.82, 1.0), (0.90, 0.46, 0.62, 1.0), eye_sep=0.11)
    sphere_obj("MuzzlePatch", 0.15, (0.0, -0.18, 0.94), belly_mat, scale=(0.95, 0.55, 0.78), coll=coll, parent=head)
    sphere_obj("BowL", 0.07, (-0.08, -0.03, 1.24), bow_mat, scale=(1.1, 0.52, 0.72), coll=coll, parent=head)
    sphere_obj("BowR", 0.07, (0.08, -0.03, 1.24), bow_mat, scale=(1.1, 0.52, 0.72), coll=coll, parent=head)
    sphere_obj("BowC", 0.03, (0.0, -0.03, 1.24), bow_mat, coll=coll, parent=head)
    set_origin(head, (0.0, 0.0, 0.70))
    set_origin(l_arm, (-0.20, 0.0, 0.44))
    set_origin(r_arm, (0.20, 0.0, 0.44))


def build_cat_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_cat")
    root = root_empty("CatRoot", coll)
    body_mat = image_material("catPlush", "threejs/assets/generated/plush_cat.png", roughness=0.95)
    belly_mat = image_material("catBelly", "threejs/assets/generated/plush_belly_cream.png", roughness=0.97)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.0, 0.34), (0.30, 0.24, 0.38)),
        ((0.0, 0.02, 0.10), (0.24, 0.22, 0.22)),
    ], voxel=0.034, subdiv=1)
    sphere_obj("BellyPatch", 0.17, (0.0, -0.13, 0.24), belly_mat, scale=(0.92, 0.34, 1.06), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [((-0.32, -0.02, 0.42), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [((0.32, -0.02, 0.42), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    tail = organic_union("tail", coll, root, body_mat, [
        ((0.0, 0.22, 0.16), (0.06, 0.16, 0.06)),
        ((0.0, 0.36, 0.30), (0.05, 0.12, 0.05)),
    ], voxel=0.024, subdiv=1)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.00), (0.29, 0.27, 0.28)),
        ((0.0, -0.17, 0.94), (0.14, 0.11, 0.12)),
        ((-0.17, -0.02, 1.30), (0.06, 0.03, 0.12)),
        ((0.17, -0.02, 1.30), (0.06, 0.03, 0.12)),
    ], voxel=0.03, subdiv=1)
    build_soft_face(coll, head, (0.28, 0.18, 0.34, 1.0), (0.91, 0.74, 0.93, 1.0), (0.74, 0.44, 0.60, 1.0), eye_sep=0.10)
    sphere_obj("MuzzlePatch", 0.14, (0.0, -0.17, 0.94), belly_mat, scale=(0.92, 0.52, 0.72), coll=coll, parent=head)
    set_origin(head, (0.0, 0.0, 0.70))
    set_origin(l_arm, (-0.21, 0.0, 0.44))
    set_origin(r_arm, (0.21, 0.0, 0.44))
    set_origin(tail, (0.0, 0.18, 0.18))


def build_fox_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_fox")
    root = root_empty("FoxRoot", coll)
    body_mat = image_material("foxPlush", "threejs/assets/generated/plush_fox.png", roughness=0.94)
    belly_mat = image_material("foxBelly", "threejs/assets/generated/plush_belly_cream.png", roughness=0.97)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.0, 0.34), (0.30, 0.22, 0.38)),
        ((0.0, 0.02, 0.10), (0.24, 0.20, 0.22)),
    ], voxel=0.034, subdiv=1)
    sphere_obj("BellyPatch", 0.16, (0.0, -0.12, 0.23), belly_mat, scale=(0.90, 0.34, 1.04), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [((-0.32, -0.04, 0.40), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [((0.32, -0.04, 0.40), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    tail = organic_union("tail", coll, root, body_mat, [
        ((0.0, 0.22, 0.18), (0.07, 0.18, 0.07)),
        ((0.0, 0.40, 0.32), (0.09, 0.22, 0.09)),
        ((0.0, 0.55, 0.42), (0.10, 0.20, 0.10)),
    ], voxel=0.025, subdiv=1)
    sphere_obj("TailTip", 0.11, (0.0, 0.62, 0.48), belly_mat, scale=(1.0, 1.2, 1.0), coll=coll, parent=tail)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.00), (0.28, 0.25, 0.27)),
        ((0.0, -0.22, 0.92), (0.14, 0.12, 0.11)),
        ((-0.18, -0.02, 1.30), (0.06, 0.04, 0.12)),
        ((0.18, -0.02, 1.30), (0.06, 0.04, 0.12)),
    ], voxel=0.03, subdiv=1)
    build_soft_face(coll, head, (0.32, 0.16, 0.18, 1.0), (0.99, 0.74, 0.70, 1.0), (0.62, 0.32, 0.22, 1.0), eye_sep=0.10)
    sphere_obj("MuzzlePatch", 0.13, (0.0, -0.22, 0.92), belly_mat, scale=(0.92, 0.50, 0.68), coll=coll, parent=head)
    set_origin(head, (0.0, 0.0, 0.70))
    set_origin(l_arm, (-0.20, 0.0, 0.44))
    set_origin(r_arm, (0.20, 0.0, 0.44))
    set_origin(tail, (0.0, 0.18, 0.20))


def build_dragon_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_dragon")
    root = root_empty("DragonRoot", coll)
    body_mat = image_material("dragonPlush", "threejs/assets/generated/plush_dragon.png", roughness=0.95)
    belly_mat = image_material("dragonBelly", "threejs/assets/generated/plush_belly_cream.png", roughness=0.97)
    horn_mat = solid_material("dragonHorn", (0.96, 0.89, 0.70, 1.0), roughness=0.78)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.02, 0.38), (0.34, 0.24, 0.42)),
        ((0.0, 0.16, 0.18), (0.22, 0.18, 0.22)),
    ], voxel=0.034, subdiv=1)
    sphere_obj("BellyPatch", 0.18, (0.0, -0.12, 0.28), belly_mat, scale=(0.95, 0.34, 1.12), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [((-0.34, -0.04, 0.44), (0.11, 0.09, 0.18))], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [((0.34, -0.04, 0.44), (0.11, 0.09, 0.18))], voxel=0.03, subdiv=1)
    tail = organic_union("tail", coll, root, body_mat, [
        ((0.0, 0.20, 0.22), (0.06, 0.16, 0.06)),
        ((0.0, 0.36, 0.34), (0.05, 0.14, 0.05)),
    ], voxel=0.025, subdiv=1)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.04), (0.30, 0.27, 0.29)),
        ((0.0, -0.20, 0.98), (0.16, 0.12, 0.12)),
    ], voxel=0.03, subdiv=1)
    sphere_obj("HornL", 0.03, (-0.10, -0.04, 1.36), horn_mat, scale=(0.8, 0.8, 2.2), coll=coll, parent=head)
    sphere_obj("HornR", 0.03, (0.10, -0.04, 1.36), horn_mat, scale=(0.8, 0.8, 2.2), coll=coll, parent=head)
    build_soft_face(coll, head, (0.18, 0.34, 0.30, 1.0), (0.78, 0.93, 0.90, 1.0), (0.52, 0.80, 0.70, 1.0), eye_sep=0.11)
    sphere_obj("MuzzlePatch", 0.14, (0.0, -0.18, 0.98), belly_mat, scale=(0.94, 0.52, 0.72), coll=coll, parent=head)
    wing_mat = solid_material("wingMint", (0.78, 0.94, 0.88, 0.92), roughness=0.86)
    l_wing = cloth_panel("lWing", 0.44, 0.42, (-0.42, 0.10, 0.66), wing_mat, folds=4, amplitude=0.05, simulate=False, coll=coll, parent=root)
    r_wing = cloth_panel("rWing", 0.44, 0.42, (0.42, 0.10, 0.66), wing_mat, folds=4, amplitude=0.05, simulate=False, coll=coll, parent=root)
    l_wing.rotation_euler = (math.pi / 2.0, math.radians(12), math.radians(-18))
    r_wing.rotation_euler = (math.pi / 2.0, math.radians(-12), math.radians(18))
    set_origin(head, (0.0, 0.0, 0.74))
    set_origin(l_arm, (-0.22, 0.0, 0.48))
    set_origin(r_arm, (0.22, 0.0, 0.48))
    set_origin(tail, (0.0, 0.18, 0.22))
    set_origin(l_wing, (-0.24, 0.02, 0.66))
    set_origin(r_wing, (0.24, 0.02, 0.66))


def build_unicorn_stuffie() -> None:
    coll = hozy_collection("HOZY_stuffie_unicorn")
    root = root_empty("UnicornRoot", coll)
    body_mat = image_material("unicornPlush", "threejs/assets/generated/plush_unicorn.png", roughness=0.97)
    belly_mat = image_material("unicornBelly", "threejs/assets/generated/plush_belly_cream.png", roughness=0.98)
    mane_pink = solid_material("manePink", (0.97, 0.63, 0.83, 1.0), roughness=0.82)
    mane_mint = solid_material("maneMint", (0.67, 0.89, 0.84, 1.0), roughness=0.82)
    horn_mat = solid_material("unicornHorn", (0.97, 0.91, 0.72, 1.0), roughness=0.64)
    body = organic_union("body", coll, root, body_mat, [
        ((0.0, 0.0, 0.34), (0.30, 0.22, 0.38)),
        ((0.0, 0.02, 0.10), (0.24, 0.20, 0.22)),
    ], voxel=0.034, subdiv=1)
    sphere_obj("BellyPatch", 0.17, (0.0, -0.12, 0.24), belly_mat, scale=(0.94, 0.34, 1.08), coll=coll, parent=body)
    l_arm = organic_union("lArm", coll, root, body_mat, [((-0.31, -0.02, 0.42), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    r_arm = organic_union("rArm", coll, root, body_mat, [((0.31, -0.02, 0.42), (0.10, 0.08, 0.18))], voxel=0.03, subdiv=1)
    head = organic_union("head", coll, root, body_mat, [
        ((0.0, 0.0, 1.04), (0.30, 0.27, 0.30)),
        ((0.0, -0.18, 0.98), (0.15, 0.12, 0.12)),
        ((-0.20, -0.02, 1.26), (0.08, 0.04, 0.10)),
        ((0.20, -0.02, 1.26), (0.08, 0.04, 0.10)),
    ], voxel=0.03, subdiv=1)
    sphere_obj("Horn", 0.03, (0.0, -0.06, 1.38), horn_mat, scale=(0.8, 0.8, 2.5), coll=coll, parent=head)
    build_soft_face(coll, head, (0.42, 0.26, 0.44, 1.0), (0.97, 0.78, 0.88, 1.0), (0.86, 0.54, 0.76, 1.0), eye_sep=0.10)
    sphere_obj("MuzzlePatch", 0.14, (0.0, -0.18, 0.98), belly_mat, scale=(0.94, 0.52, 0.72), coll=coll, parent=head)
    sphere_obj("ManeA", 0.07, (-0.10, 0.02, 1.26), mane_pink, scale=(0.8, 0.6, 1.1), coll=coll, parent=head)
    sphere_obj("ManeB", 0.07, (0.0, 0.02, 1.16), mane_mint, scale=(0.8, 0.6, 1.1), coll=coll, parent=head)
    sphere_obj("ManeC", 0.07, (0.10, 0.02, 1.08), mane_pink, scale=(0.8, 0.6, 1.1), coll=coll, parent=head)
    set_origin(head, (0.0, 0.0, 0.74))
    set_origin(l_arm, (-0.20, 0.0, 0.44))
    set_origin(r_arm, (0.20, 0.0, 0.44))


def save_blend() -> None:
    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))


def main() -> None:
    clear_scene()
    setup_scene()
    build_room_shell()
    build_rug()
    build_nightstand()
    build_plant()
    build_bed()
    build_bookshelf()
    build_dresser()
    build_desk()
    build_desk_chair()
    build_decor_fairy_upgrade()
    build_decor_plush_rug_2()
    build_decor_star_mobile()
    build_decor_moon_cactus()
    build_decor_crystal_globe()
    build_decor_constellation_tap()
    build_bear_stuffie()
    build_bunny_stuffie()
    build_cat_stuffie()
    build_fox_stuffie()
    build_dragon_stuffie()
    build_unicorn_stuffie()
    save_blend()
    print(f"[OK] Saved authored scene to {BLEND_OUT}")


if __name__ == "__main__":
    main()
