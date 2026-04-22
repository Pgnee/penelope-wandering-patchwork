"""
Legacy Hozy bedroom blockout generator for the Three.js room.

This script is intentionally kept as a scale / placeholder path only.
It emits primitive-led blockout GLBs that are useful for alignment tests,
but it is not the production authoring/export path for final Hozy assets.

Production path:
  1. Build or refine named HOZY_* collections in a Blender scene.
  2. Save the source scene (for this repo, see assets_source/hozy_authoring_scene.blend).
  3. Export with:
     blender --background assets_source/hozy_authoring_scene.blend \
       --python /home/p/PenelopeGame/tools/export_hozy_collections.py

Legacy blockout run:
  blender --background --python /home/p/PenelopeGame/tools/generate_hozy_bedroom.py

Legacy outputs:
  /home/p/PenelopeGame/threejs/models/hozy/room_shell.glb
  /home/p/PenelopeGame/threejs/models/hozy/furniture_*.glb
"""

import math
import os
import bpy


OUT_DIR = "/home/p/PenelopeGame/threejs/models/hozy"
ASSET_DIR = "/home/p/PenelopeGame/threejs/assets"
os.makedirs(OUT_DIR, exist_ok=True)

print(
    "[WARN] generate_hozy_bedroom.py is a blockout-only generator. "
    "Use assets_source/hozy_authoring_scene.blend + export_hozy_collections.py "
    "for final Hozy-quality exports.",
    flush=True,
)


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)


def set_scene_defaults():
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.render.engine = "BLENDER_EEVEE"


def make_mat(name, base, roughness=0.7, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base, alpha)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def make_textured_mat(name, base, texture_file, roughness=0.7, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes["Principled BSDF"]
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(ASSET_DIR, texture_file), check_existing=True)
    tex.interpolation = "Smart"
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    mix.inputs["Color2"].default_value = (*base, 1.0)
    links.new(tex.outputs["Color"], mix.inputs["Color1"])
    links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


MATS = {}


def mat(name):
    return MATS[name]


def init_materials():
    global MATS
    MATS = {
        "wallPaper": make_textured_mat("wallPaper", (0.98, 0.95, 0.92), "generated/wallpaper_pearl_stripe.png", 0.90),
        "trimCream": make_mat("trimCream", (0.96, 0.93, 0.88), 0.68),
        "warmWhite": make_mat("warmWhite", (0.985, 0.96, 0.92), 0.75),
        "ceiling": make_mat("ceiling", (0.98, 0.93, 0.88), 0.82),
        "floor": make_textured_mat("floor", (0.79, 0.56, 0.34), "generated/floor_planks.png", 0.58),
        "darkWood": make_textured_mat("darkWood", (0.70, 0.58, 0.48), "generated/wood_cream.png", 0.76),
        "midWood": make_textured_mat("midWood", (0.84, 0.73, 0.63), "generated/wood_cream.png", 0.72),
        "lightWood": make_textured_mat("lightWood", (0.94, 0.88, 0.81), "generated/wood_cream.png", 0.70),
        "paintedWood": make_textured_mat("paintedWood", (0.96, 0.92, 0.88), "generated/painted_cream.png", 0.78),
        "gold": make_mat("gold", (0.90, 0.74, 0.28), 0.28, 0.18),
        "fabricPink": make_textured_mat("fabricPink", (0.95, 0.77, 0.84), "generated/quilt_soft_pink.png", 0.92),
        "fabricRose": make_textured_mat("fabricRose", (0.92, 0.68, 0.78), "generated/quilt_soft_pink.png", 0.90),
        "fabricIvory": make_textured_mat("fabricIvory", (0.98, 0.95, 0.94), "generated/painted_cream.png", 0.94),
        "sheerPink": make_textured_mat("sheerPink", (0.99, 0.86, 0.92), "generated/sheer_pink.png", 0.35, 0.0, 0.42),
        "glass": make_mat("glass", (0.79, 0.88, 0.94), 0.08, 0.0, 0.30),
        "leaf": make_mat("leaf", (0.30, 0.62, 0.27), 0.80),
        "leafBright": make_mat("leafBright", (0.42, 0.74, 0.34), 0.82),
        "terracotta": make_mat("terracotta", (0.71, 0.34, 0.18), 0.88),
        "soil": make_mat("soil", (0.22, 0.12, 0.06), 0.98),
        "mirrorFrame": make_mat("mirrorFrame", (0.67, 0.58, 0.40), 0.50),
    }


def beveled_cube(name, loc, dims, material, rot=(0.0, 0.0, 0.0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (dims[0] / 2.0, dims[1] / 2.0, dims[2] / 2.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = bevel
    mod.segments = 2
    mod.limit_method = "ANGLE"
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return obj


def cylinder(name, loc, radius, depth, material, verts=20, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return obj


def sphere(name, loc, radius, material, scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return obj


def plane(name, loc, size, material, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0] / 2.0, size[1] / 2.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    return obj


def parent_many(parent, objects):
    for obj in objects:
        obj.parent = parent


def root(name):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    return obj


def export_root(root_obj, filename):
    bpy.ops.object.select_all(action="DESELECT")
    root_obj.select_set(True)
    for child in root_obj.children_recursive:
        child.select_set(True)
    bpy.context.view_layer.objects.active = root_obj
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_normals=True,
    )
    print(f"[OK] {path}")


def build_room_shell():
    clear_scene()
    set_scene_defaults()
    init_materials()

    shell = root("RoomShell")
    parts = []

    parts.append(beveled_cube("Floor", (0.0, -0.8, -0.05), (11.2, 10.2, 0.10), mat("floor"), bevel=0.018))
    parts.append(beveled_cube("CeilingOuter", (0.0, -0.8, 4.2), (11.0, 10.0, 0.08), mat("trimCream"), bevel=0.012))
    parts.append(beveled_cube("CeilingInset", (0.0, -0.8, 4.13), (8.9, 7.9, 0.04), mat("ceiling"), bevel=0.020))

    parts.append(beveled_cube("BackWall", (0.0, -4.5, 2.1), (11.0, 0.08, 4.2), mat("wallPaper"), bevel=0.008))
    parts.append(beveled_cube("LeftWall", (-5.5, -0.8, 2.1), (0.08, 10.0, 4.2), mat("wallPaper"), bevel=0.008))
    parts.append(beveled_cube("RightWall", (5.5, -0.8, 2.1), (0.08, 10.0, 4.2), mat("wallPaper"), bevel=0.008))

    for bx in (-4.16, 4.16):
        parts.append(beveled_cube("Beam", (bx, -0.8, 4.05), (0.08, 10.08, 0.10), mat("midWood"), bevel=0.012))
    parts.append(cylinder("CeilingMedallion", (0.0, -0.8, 4.08), 0.40, 0.05, mat("trimCream"), verts=32, rot=(math.pi / 2.0, 0.0, 0.0)))
    parts.append(cylinder("CeilingMedallionInner", (0.0, -0.8, 4.09), 0.24, 0.025, mat("warmWhite"), verts=32, rot=(math.pi / 2.0, 0.0, 0.0)))

    parts.append(beveled_cube("BackWainscot", (0.0, -4.45, 0.56), (11.0, 0.09, 1.12), mat("trimCream"), bevel=0.012))
    parts.append(beveled_cube("LeftWainscot", (-5.45, -0.8, 0.56), (0.09, 10.0, 1.12), mat("trimCream"), bevel=0.012))
    parts.append(beveled_cube("RightWainscot", (5.45, -0.8, 0.56), (0.09, 10.0, 1.12), mat("trimCream"), bevel=0.012))
    parts.append(beveled_cube("BackRail", (0.0, -4.42, 1.18), (11.1, 0.12, 0.10), mat("trimCream"), bevel=0.010))
    parts.append(beveled_cube("LeftRail", (-5.42, -0.8, 1.18), (0.12, 10.0, 0.10), mat("trimCream"), bevel=0.010))
    parts.append(beveled_cube("RightRail", (5.42, -0.8, 1.18), (0.12, 10.0, 0.10), mat("trimCream"), bevel=0.010))

    for x in (-3.0, 0.0, 3.0):
        parts.append(beveled_cube(f"BackPanelOuter_{int(x)}", (x, -4.43, 2.0), (2.2, 0.03, 2.0), mat("trimCream"), bevel=0.018))
        parts.append(beveled_cube(f"BackPanelInner_{int(x)}", (x, -4.40, 2.0), (1.84, 0.024, 1.60), mat("warmWhite"), bevel=0.012))

    parts.append(beveled_cube("WindowReveal", (4.92, -0.2, 2.08), (1.08, 2.48, 1.98), mat("trimCream"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.020))
    parts.append(beveled_cube("WindowFrame", (5.38, -0.2, 2.10), (0.10, 2.32, 1.72), mat("trimCream"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.018))
    parts.append(beveled_cube("WindowMullionV", (5.35, -0.2, 2.10), (0.025, 1.96, 0.05), mat("trimCream"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.006))
    parts.append(beveled_cube("WindowMullionH", (5.35, -0.2, 2.10), (0.025, 1.84, 0.05), mat("trimCream"), rot=(0.0, math.pi / 2.0, math.pi / 2.0), bevel=0.006))
    parts.append(beveled_cube("WindowGlassA", (5.33, -0.74, 2.56), (0.02, 0.95, 0.96), mat("glass"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004))
    parts.append(beveled_cube("WindowGlassB", (5.33, 0.34, 2.56), (0.02, 0.95, 0.96), mat("glass"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004))
    parts.append(beveled_cube("WindowGlassC", (5.33, -0.74, 1.64), (0.02, 0.95, 0.96), mat("glass"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004))
    parts.append(beveled_cube("WindowGlassD", (5.33, 0.34, 1.64), (0.02, 0.95, 0.96), mat("glass"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.004))
    parts.append(beveled_cube("WindowSill", (4.98, -0.2, 1.06), (0.76, 2.32, 0.08), mat("trimCream"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.014))
    parts.append(beveled_cube("WindowValance", (5.08, -0.20, 3.12), (0.22, 2.42, 0.16), mat("fabricPink"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.014))
    parts.append(beveled_cube("WindowSheerLeft", (5.05, -1.00, 2.04), (0.16, 0.08, 1.74), mat("sheerPink"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.010))
    parts.append(beveled_cube("WindowSheerRight", (5.05, 0.84, 2.04), (0.16, 0.08, 1.74), mat("sheerPink"), rot=(0.0, 0.0, math.pi / 2.0), bevel=0.010))

    parent_many(shell, parts)
    export_root(shell, "room_shell.glb")


def build_rug():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    border = beveled_cube("RugBorder", (0.0, 0.0, 0.010), (4.88, 3.88, 0.020), mat("fabricIvory"), bevel=0.060)
    top = beveled_cube("RugBody", (0.0, 0.0, 0.026), (4.54, 3.54, 0.026), mat("fabricRose"), bevel=0.085)
    inset = beveled_cube("RugInset", (0.0, 0.0, 0.034), (4.16, 3.16, 0.008), mat("fabricIvory"), bevel=0.070)
    medallion = cylinder("RugMedallion", (0.0, 0.0, 0.038), 0.48, 0.008, mat("gold"))
    medallion.scale = (1.0, 0.82, 1.0)
    parent_many(g, [border, top, inset, medallion])
    export_root(g, "furniture_rug.glb")


def build_nightstand():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("Body", (0.0, 0.0, 0.25), (0.58, 0.46, 0.50), mat("paintedWood"), bevel=0.018),
        beveled_cube("Top", (0.0, 0.0, 0.53), (0.62, 0.50, 0.05), mat("warmWhite"), bevel=0.012),
        beveled_cube("Drawer", (0.0, 0.21, 0.27), (0.40, 0.06, 0.18), mat("trimCream"), bevel=0.010),
        beveled_cube("Apron", (0.0, 0.18, 0.09), (0.44, 0.05, 0.08), mat("midWood"), bevel=0.010),
    ]
    parts += [
        cylinder("LegFL", (-0.22, -0.16, 0.08), 0.025, 0.16, mat("midWood")),
        cylinder("LegFR", (0.22, -0.16, 0.08), 0.025, 0.16, mat("midWood")),
        cylinder("LegBL", (-0.22, 0.16, 0.08), 0.025, 0.16, mat("midWood")),
        cylinder("LegBR", (0.22, 0.16, 0.08), 0.025, 0.16, mat("midWood")),
        sphere("Knob", (0.0, 0.25, 0.27), 0.022, mat("gold")),
        cylinder("LampStem", (0.0, 0.0, 0.82), 0.018, 0.28, mat("gold")),
        cylinder("LampShade", (0.0, 0.0, 1.02), 0.13, 0.16, mat("fabricIvory"), verts=16),
    ]
    parent_many(g, parts)
    export_root(g, "furniture_nightstand.glb")


def build_plant():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        cylinder("Pot", (0.0, 0.0, 0.12), 0.16, 0.24, mat("terracotta")),
        cylinder("Rim", (0.0, 0.0, 0.25), 0.17, 0.04, mat("terracotta")),
        cylinder("Soil", (0.0, 0.0, 0.265), 0.15, 0.02, mat("soil")),
        sphere("LeafA", (0.0, 0.0, 0.45), 0.18, mat("leaf"), scale=(1.0, 0.7, 1.0)),
        sphere("LeafB", (-0.12, 0.0, 0.52), 0.13, mat("leafBright"), scale=(1.0, 1.2, 0.8)),
        sphere("LeafC", (0.14, 0.02, 0.50), 0.13, mat("leafBright"), scale=(1.0, 1.2, 0.8)),
        sphere("LeafD", (0.0, 0.0, 0.60), 0.11, mat("leaf"), scale=(0.9, 1.2, 0.9)),
        sphere("Bloom", (0.0, 0.02, 0.66), 0.035, mat("fabricPink")),
    ]
    parent_many(g, parts)
    export_root(g, "furniture_plant.glb")


def build_bed():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("Base", (0.0, 0.0, 0.11), (2.72, 1.90, 0.22), mat("paintedWood"), bevel=0.030),
        beveled_cube("Headboard", (0.0, -0.94, 0.84), (2.62, 0.12, 1.18), mat("paintedWood"), bevel=0.026),
        beveled_cube("Footboard", (0.0, 0.94, 0.34), (2.62, 0.10, 0.34), mat("paintedWood"), bevel=0.018),
        beveled_cube("HeadWingL", (-1.02, -0.91, 0.80), (0.22, 0.08, 0.86), mat("fabricIvory"), bevel=0.022),
        beveled_cube("HeadWingR", (1.02, -0.91, 0.80), (0.22, 0.08, 0.86), mat("fabricIvory"), bevel=0.022),
        beveled_cube("HeadCrest", (0.0, -0.90, 1.10), (2.04, 0.06, 0.14), mat("trimCream"), bevel=0.018),
        beveled_cube("Mattress", (0.0, 0.0, 0.44), (2.60, 1.76, 0.34), mat("fabricIvory"), bevel=0.030),
        beveled_cube("Topper", (0.0, 0.0, 0.62), (2.58, 1.68, 0.12), mat("fabricIvory"), bevel=0.030),
        beveled_cube("Quilt", (0.0, 0.10, 0.63), (2.68, 1.84, 0.10), mat("fabricPink"), bevel=0.025),
        beveled_cube("FootPanel", (0.0, 0.90, 0.40), (2.10, 0.06, 0.20), mat("fabricPink"), bevel=0.018),
    ]
    for px in (-0.64, 0.64):
        parts.append(beveled_cube("Pillow", (px, -0.58, 0.74), (0.72, 0.48, 0.18), mat("fabricIvory"), bevel=0.025))
    for sx, sy in ((-1.38, -0.97), (1.38, -0.97), (-1.38, 0.97), (1.38, 0.97)):
        parts.append(cylinder("Post", (sx, sy, 1.26), 0.052, 2.52, mat("midWood")))
        parts.append(sphere("Finial", (sx, sy, 2.54), 0.07, mat("gold")))
    parts += [
        beveled_cube("RailL", (-1.38, 0.0, 2.50), (0.05, 1.88, 0.05), mat("midWood"), bevel=0.006),
        beveled_cube("RailR", (1.38, 0.0, 2.50), (0.05, 1.88, 0.05), mat("midWood"), bevel=0.006),
        beveled_cube("RailBack", (0.0, -0.97, 2.50), (2.72, 0.05, 0.05), mat("midWood"), bevel=0.006),
        beveled_cube("RailFront", (0.0, 0.97, 2.50), (2.72, 0.05, 0.05), mat("midWood"), bevel=0.006),
        beveled_cube("Canopy", (0.0, 0.0, 2.52), (2.68, 1.88, 0.03), mat("fabricIvory"), bevel=0.004),
        beveled_cube("ValanceBack", (0.0, -0.95, 2.26), (2.34, 0.06, 0.18), mat("fabricPink"), bevel=0.012),
        beveled_cube("ValanceFront", (0.0, 0.95, 2.26), (2.34, 0.06, 0.18), mat("fabricPink"), bevel=0.012),
    ]
    for sx in (-1, 1):
        parts.append(beveled_cube("CurtainOuter", (sx * 1.18, 0.0, 1.82), (0.10, 1.30, 0.82), mat("sheerPink"), bevel=0.010))
        parts.append(beveled_cube("CurtainInner", (sx * 1.24, 0.02, 1.80), (0.07, 1.20, 0.58), mat("fabricIvory"), bevel=0.008))
    parent_many(g, parts)
    export_root(g, "furniture_bed.glb")


def build_bookshelf():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("SideL", (-0.49, 0.0, 1.10), (0.12, 0.40, 2.20), mat("paintedWood"), bevel=0.020),
        beveled_cube("SideR", (0.49, 0.0, 1.10), (0.12, 0.40, 2.20), mat("paintedWood"), bevel=0.020),
        beveled_cube("Top", (0.0, 0.0, 2.18), (1.10, 0.40, 0.12), mat("midWood"), bevel=0.018),
        beveled_cube("Bottom", (0.0, 0.0, 0.10), (1.10, 0.40, 0.12), mat("midWood"), bevel=0.018),
        beveled_cube("Crown", (0.0, 0.0, 2.34), (1.26, 0.44, 0.08), mat("trimCream"), bevel=0.018),
        beveled_cube("CrownCap", (0.0, 0.10, 2.45), (0.92, 0.10, 0.12), mat("warmWhite"), bevel=0.014),
        beveled_cube("Shelf1", (0.0, 0.0, 0.76), (1.10, 0.38, 0.08), mat("lightWood"), bevel=0.012),
        beveled_cube("Shelf2", (0.0, 0.0, 1.48), (1.10, 0.38, 0.08), mat("lightWood"), bevel=0.012),
        beveled_cube("Back", (0.0, -0.18, 1.10), (1.02, 0.03, 2.10), mat("warmWhite"), bevel=0.004),
    ]
    palette = ((0.77, 0.23, 0.25), (0.20, 0.42, 0.82), (0.21, 0.63, 0.35), (0.84, 0.60, 0.12))
    z_levels = (0.34, 1.04, 1.74)
    for shelf_i, z in enumerate(z_levels):
        x = -0.32
        for book_i in range(4):
            bw = 0.10 + 0.02 * (book_i % 2)
            bh = 0.36 + 0.08 * ((book_i + shelf_i) % 3)
            book_mat = make_mat(f"book_{shelf_i}_{book_i}", palette[(shelf_i + book_i) % len(palette)], 0.72)
            parts.append(beveled_cube("Book", (x, 0.04, z + bh / 2.0 - 0.02), (bw, 0.26, bh), book_mat, bevel=0.006))
            x += bw + 0.05
    parts.append(sphere("TopiaryBall", (0.0, 0.06, 2.34), 0.08, mat("leafBright")))
    parts.append(cylinder("TopiaryStem", (0.0, 0.06, 2.23), 0.012, 0.10, mat("midWood")))
    parts.append(cylinder("TopiaryPot", (0.0, 0.06, 2.15), 0.05, 0.05, mat("terracotta")))
    parent_many(g, parts)
    export_root(g, "furniture_bookshelf.glb")


def build_dresser():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("Body", (0.0, 0.0, 0.65), (1.08, 0.54, 1.30), mat("paintedWood"), bevel=0.025),
        beveled_cube("Top", (0.0, 0.0, 1.33), (1.16, 0.62, 0.05), mat("warmWhite"), bevel=0.010),
        beveled_cube("PilasterL", (-0.48, 0.18, 0.64), (0.08, 0.08, 1.04), mat("trimCream"), bevel=0.016),
        beveled_cube("PilasterR", (0.48, 0.18, 0.64), (0.08, 0.08, 1.04), mat("trimCream"), bevel=0.016),
        beveled_cube("Apron", (0.0, 0.22, 0.14), (0.82, 0.05, 0.08), mat("midWood"), bevel=0.010),
    ]
    drawer_specs = [(0.18, -0.22), (0.56, 0.0), (0.94, 0.22)]
    for z, y in drawer_specs:
        parts.append(beveled_cube("Drawer", (0.0, y + 0.20, z), (0.90, 0.07, 0.24), mat("trimCream"), rot=(0.0, 0.0, 0.0), bevel=0.010))
        parts.append(sphere("KnobL", (-0.18, 0.30, z), 0.024, mat("gold")))
        parts.append(sphere("KnobR", (0.18, 0.30, z), 0.024, mat("gold")))
    parts += [
        cylinder("LegFL", (-0.46, -0.20, 0.07), 0.028, 0.14, mat("midWood")),
        cylinder("LegFR", (0.46, -0.20, 0.07), 0.028, 0.14, mat("midWood")),
        cylinder("LegBL", (-0.46, 0.20, 0.07), 0.028, 0.14, mat("midWood")),
        cylinder("LegBR", (0.46, 0.20, 0.07), 0.028, 0.14, mat("midWood")),
        beveled_cube("MirrorBase", (0.0, -0.12, 1.36), (0.50, 0.08, 0.05), mat("mirrorFrame"), bevel=0.010),
        beveled_cube("MirrorSupportL", (-0.20, -0.13, 1.48), (0.06, 0.06, 0.20), mat("midWood"), bevel=0.008),
        beveled_cube("MirrorSupportR", (0.20, -0.13, 1.48), (0.06, 0.06, 0.20), mat("midWood"), bevel=0.008),
        beveled_cube("MirrorFrame", (0.0, -0.16, 1.66), (0.52, 0.04, 0.30), mat("mirrorFrame"), rot=(-0.04, 0.0, 0.0), bevel=0.010),
        beveled_cube("MirrorGlass", (0.0, -0.14, 1.66), (0.42, 0.02, 0.22), mat("glass"), rot=(-0.04, 0.0, 0.0), bevel=0.004),
        beveled_cube("MirrorCrown", (0.0, -0.16, 1.84), (0.22, 0.04, 0.05), mat("mirrorFrame"), rot=(-0.04, 0.0, 0.0), bevel=0.008),
    ]
    parent_many(g, parts)
    export_root(g, "furniture_dresser.glb")


def build_desk():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("Top", (0.0, 0.0, 0.82), (1.64, 0.76, 0.08), mat("lightWood"), bevel=0.018),
        beveled_cube("Pedestal", (0.50, 0.0, 0.47), (0.38, 0.64, 0.40), mat("paintedWood"), bevel=0.018),
        beveled_cube("ApronFront", (0.0, 0.31, 0.72), (1.28, 0.05, 0.10), mat("midWood"), bevel=0.010),
        beveled_cube("ApronBack", (0.0, -0.31, 0.72), (1.28, 0.05, 0.10), mat("midWood"), bevel=0.010),
        beveled_cube("Book", (-0.40, 0.08, 0.87), (0.22, 0.35, 0.05), make_mat("deskBook", (0.27, 0.41, 0.76), 0.76), bevel=0.004),
        cylinder("Cup", (-0.60, 0.15, 0.92), 0.08, 0.20, make_mat("deskCup", (0.75, 0.37, 0.50), 0.72)),
    ]
    for sx, sy in ((-0.78, -0.37), (0.78, -0.37), (-0.78, 0.37), (0.78, 0.37)):
        parts.append(cylinder("Leg", (sx, sy, 0.41), 0.035, 0.82, mat("midWood")))
    parent_many(g, parts)
    export_root(g, "furniture_desk.glb")


def build_desk_chair():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("SeatBoard", (0.0, 0.0, 0.0), (0.72, 0.66, 0.07), mat("midWood"), bevel=0.016),
        beveled_cube("SeatCushion", (0.0, 0.0, 0.11), (0.62, 0.56, 0.14), mat("fabricPink"), bevel=0.030),
        beveled_cube("BackRailLow", (0.0, 0.32, 0.24), (0.68, 0.07, 0.08), mat("midWood"), bevel=0.008),
        beveled_cube("BackRailHigh", (0.0, 0.32, 0.80), (0.68, 0.07, 0.08), mat("midWood"), bevel=0.008),
        cylinder("SpindleL", (-0.26, 0.32, 0.52), 0.022, 0.62, mat("midWood")),
        cylinder("SpindleC", (0.0, 0.32, 0.52), 0.022, 0.62, mat("midWood")),
        cylinder("SpindleR", (0.26, 0.32, 0.52), 0.022, 0.62, mat("midWood")),
        beveled_cube("BackCushion", (0.0, 0.30, 0.52), (0.56, 0.14, 0.42), mat("fabricPink"), bevel=0.020),
        beveled_cube("SeatApronFront", (0.0, 0.25, -0.10), (0.54, 0.04, 0.08), mat("midWood"), bevel=0.008),
        beveled_cube("SeatApronBack", (0.0, -0.25, -0.10), (0.54, 0.04, 0.08), mat("midWood"), bevel=0.008),
    ]
    for sx, sy in ((-0.28, -0.26), (0.28, -0.26), (-0.28, 0.26), (0.28, 0.26)):
        parts.append(cylinder("Leg", (sx, sy, -0.25), 0.026, 0.50, mat("midWood")))
    parent_many(g, parts)
    export_root(g, "furniture_desk_chair.glb")


def build_fairy_upgrade():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = []
    for py, wobble in ((2.60, 0.30), (2.20, 0.25)):
        for i in range(18):
            t = i / 17.0
            z = -4.0 + t * 7.2
            y = py + math.sin(t * math.pi) * 0.08 + math.sin(t * math.pi * 7.0) * wobble * 0.12
            parts.append(cylinder("Wire", (0.0, z, y + 0.012), 0.004, 0.12, mat("midWood"), rot=(math.pi / 2.0, 0.0, 0.0)))
            parts.append(sphere("Bulb", (0.0, z, y), 0.04, mat("gold"), scale=(1.0, 0.7, 1.0)))
    parent_many(g, parts)
    export_root(g, "decor_fairy_upgrade.glb")


def build_plush_rug_2():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    body = beveled_cube("OvalRug", (0.0, 0.5, 0.02), (4.2, 3.2, 0.04), mat("fabricRose"), bevel=0.060)
    inset = beveled_cube("OvalInset", (0.0, 0.5, 0.032), (3.86, 2.86, 0.010), mat("fabricPink"), bevel=0.080)
    glow = cylinder("RugCenter", (0.0, 0.5, 0.036), 0.78, 0.008, mat("fabricIvory"))
    parent_many(g, [body, inset, glow])
    export_root(g, "decor_plush_rug_2.glb")


def build_star_mobile():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        cylinder("Spine", (0.0, 0.0, -0.30), 0.006, 0.60, mat("lightWood")),
        cylinder("ArmTop", (0.0, 0.0, -0.15), 0.004, 0.56, mat("gold"), rot=(0.0, math.pi / 2.0, 0.0)),
        cylinder("ArmBottom", (0.0, 0.0, -0.42), 0.004, 0.56, mat("gold"), rot=(0.0, math.pi / 2.0, 0.0)),
        sphere("CrownOrb", (0.0, 0.0, 0.02), 0.03, mat("gold")),
    ]
    star_positions = ((-0.28, -0.06), (0.28, -0.06), (-0.20, -0.42), (0.20, -0.42), (0.0, -0.06), (0.0, -0.38))
    for sx, sy in star_positions:
        parts.append(cylinder("Wire", (sx, 0.0, sy / 2.0), 0.003, abs(sy), mat("trimCream")))
        parts.append(sphere("Star", (sx, 0.0, sy), 0.05, mat("gold"), scale=(1.2, 0.18, 1.2)))
        parts.append(sphere("Glow", (sx, 0.0, sy), 0.028, mat("fabricPink")))
    parent_many(g, parts)
    export_root(g, "decor_star_mobile.glb")


def build_moon_cactus():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        cylinder("Pot", (0.0, 0.0, 0.05), 0.072, 0.10, mat("terracotta")),
        cylinder("PotRim", (0.0, 0.0, 0.105), 0.082, 0.02, mat("terracotta")),
        cylinder("Trunk", (0.0, 0.0, 0.16), 0.05, 0.32, mat("leaf")),
        cylinder("ArmL", (-0.08, 0.0, 0.20), 0.03, 0.14, mat("leaf"), rot=(0.0, 0.0, 0.68)),
        cylinder("ArmR", (0.08, 0.0, 0.20), 0.03, 0.14, mat("leaf"), rot=(0.0, 0.0, -0.68)),
        sphere("MoonTop", (0.0, 0.0, 0.345), 0.062, mat("fabricRose")),
        sphere("Bloom", (0.0, 0.02, 0.39), 0.018, mat("gold")),
    ]
    parent_many(g, parts)
    export_root(g, "decor_moon_cactus.glb")


def build_crystal_globe():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        cylinder("Base", (0.0, 0.0, 0.03), 0.06, 0.06, mat("gold")),
        cylinder("Stem", (0.0, 0.0, 0.075), 0.022, 0.05, mat("gold")),
        sphere("Globe", (0.0, 0.0, 0.148), 0.086, mat("glass")),
        sphere("Inner", (0.0, 0.0, 0.148), 0.058, mat("fabricIvory"), scale=(1.0, 1.0, 1.0)),
        sphere("StarCore", (0.0, 0.0, 0.148), 0.024, mat("gold")),
    ]
    parent_many(g, parts)
    export_root(g, "decor_crystal_globe.glb")


def build_constellation_tap():
    clear_scene()
    set_scene_defaults()
    init_materials()
    g = root("FurnitureRoot")
    parts = [
        beveled_cube("Canvas", (0.0, 0.0, 0.0), (3.2, 0.03, 2.2), make_mat("tapestry", (0.09, 0.08, 0.22), 0.92), bevel=0.008),
        beveled_cube("FrameTop", (0.0, 0.0, 1.11), (3.22, 0.12, 0.04), mat("lightWood"), bevel=0.004),
        beveled_cube("FrameBottom", (0.0, 0.0, -1.11), (3.22, 0.12, 0.04), mat("lightWood"), bevel=0.004),
        beveled_cube("FrameLeft", (-1.63, 0.0, 0.0), (0.04, 0.12, 2.22), mat("lightWood"), bevel=0.004),
        beveled_cube("FrameRight", (1.63, 0.0, 0.0), (0.04, 0.12, 2.22), mat("lightWood"), bevel=0.004),
        sphere("Moon", (0.78, 0.02, 0.48), 0.10, mat("gold"), scale=(1.0, 0.18, 1.0)),
    ]
    for sx, sy in ((-0.8, 0.5), (-0.3, 0.8), (0.2, 0.6), (0.7, 0.9), (1.0, 0.4)):
        parts.append(sphere("Star", (sx, 0.02, sy), 0.03, mat("gold"), scale=(1.0, 0.2, 1.0)))
    parent_many(g, parts)
    export_root(g, "decor_constellation_tap.glb")


def main():
    build_room_shell()
    build_rug()
    build_nightstand()
    build_plant()
    build_bed()
    build_bookshelf()
    build_dresser()
    build_desk()
    build_desk_chair()
    build_fairy_upgrade()
    build_plush_rug_2()
    build_star_mobile()
    build_moon_cactus()
    build_crystal_globe()
    build_constellation_tap()
    print("[DONE] Hozy bedroom assets exported.")


if __name__ == "__main__":
    main()
