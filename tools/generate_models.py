"""
Penelope & the Wandering Patchwork — 3D Model Generator
Blender Python API script to generate all game assets as .glb files.
Run with: blender --background --python generate_models.py
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix, Euler

# ── Output directory ────────────────────────────────────────────────────────
OUTPUT_DIR = "/home/p/PenelopeGame/godot/models"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Helpers ──────────────────────────────────────────────────────────────────

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

def new_mesh_obj(name, mesh_data=None):
    if mesh_data is None:
        mesh_data = bpy.data.meshes.new(name + "_mesh")
    obj = bpy.data.objects.new(name, mesh_data)
    bpy.context.collection.objects.link(obj)
    return obj

def set_vertex_color(obj, color):
    """Paint all vertices of obj with a single RGBA color (0-1 floats)."""
    mesh = obj.data
    if not mesh.vertex_colors:
        mesh.vertex_colors.new(name="Col")
    vcol = mesh.vertex_colors.active
    for loop in mesh.loops:
        vcol.data[loop.index].color = color

def paint_verts_by_index(obj, index_color_map, default=(0.8, 0.8, 0.8, 1.0)):
    """Paint individual vertex indices with specific colors."""
    mesh = obj.data
    if not mesh.vertex_colors:
        mesh.vertex_colors.new(name="Col")
    vcol = mesh.vertex_colors.active
    for poly in mesh.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            vcol.data[li].color = index_color_map.get(vi, default)

def add_box(name, location, scale, color):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name + "_mesh"
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    set_vertex_color(obj, color)
    return obj

def add_cylinder(name, location, radius, depth, color, verts=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name + "_mesh"
    set_vertex_color(obj, color)
    return obj

def add_sphere(name, location, radius, color, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name + "_mesh"
    set_vertex_color(obj, color)
    return obj

def add_cone(name, location, radius1, radius2, depth, color, verts=8):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius1, radius2=radius2,
                                    depth=depth, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name + "_mesh"
    set_vertex_color(obj, color)
    return obj

def export_glb(filepath, selected_only=False):
    """Export current scene (or selection) as .glb"""
    kwargs = dict(
        filepath=filepath,
        export_format='GLB',
        export_animations=True,
        export_morph=True,
        export_skins=True,
        export_colors=True,
        use_selection=selected_only,
        export_yup=True,
    )
    # Try with newer API parameter names
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        # Fallback for older Blender versions
        kwargs2 = {k: v for k, v in kwargs.items()
                   if k not in ('export_morph', 'export_skins', 'export_colors')}
        kwargs2['export_apply'] = False
        bpy.ops.export_scene.gltf(**kwargs2)

CREATED = []

def save_scene(name):
    path = os.path.join(OUTPUT_DIR, name)
    export_glb(path)
    CREATED.append(path)
    print(f"[OK] Exported: {path}")

# ── Color palette ─────────────────────────────────────────────────────────────
C = {
    "cream":       (0.96, 0.93, 0.84, 1.0),
    "warm_white":  (0.98, 0.96, 0.90, 1.0),
    "warm_wood":   (0.55, 0.35, 0.18, 1.0),
    "light_wood":  (0.72, 0.52, 0.30, 1.0),
    "dark_wood":   (0.32, 0.18, 0.08, 1.0),
    "brick":       (0.72, 0.36, 0.24, 1.0),
    "stone":       (0.65, 0.62, 0.58, 1.0),
    "glass":       (0.70, 0.85, 0.95, 0.35),
    "green":       (0.28, 0.65, 0.28, 1.0),
    "dark_green":  (0.14, 0.42, 0.14, 1.0),
    "terracotta":  (0.75, 0.40, 0.22, 1.0),
    "soft_blue":   (0.50, 0.70, 0.90, 1.0),
    "soft_red":    (0.85, 0.35, 0.35, 1.0),
    "soft_yellow": (0.95, 0.88, 0.35, 1.0),
    "soft_purple": (0.65, 0.45, 0.85, 1.0),
    "soft_pink":   (0.95, 0.70, 0.75, 1.0),
    "gold":        (0.95, 0.78, 0.10, 1.0),
    "brown":       (0.50, 0.28, 0.12, 1.0),
    "med_brown":   (0.60, 0.38, 0.18, 1.0),
    "cream_bear":  (0.95, 0.88, 0.75, 1.0),
    "black":       (0.05, 0.05, 0.05, 1.0),
    "white":       (0.98, 0.98, 0.98, 1.0),
    "orange_red":  (0.85, 0.42, 0.15, 1.0),
    "grey":        (0.60, 0.60, 0.62, 1.0),
    "soil":        (0.35, 0.22, 0.10, 1.0),
    "grass":       (0.42, 0.72, 0.28, 1.0),
    "felt_green":  (0.45, 0.78, 0.45, 1.0),
    "felt_brown":  (0.60, 0.42, 0.22, 1.0),
    "soft_teal":   (0.30, 0.72, 0.65, 1.0),
    "chalkboard":  (0.18, 0.28, 0.22, 1.0),
    "chalk":       (0.90, 0.90, 0.88, 1.0),
    "wicker":      (0.72, 0.58, 0.32, 1.0),
}

# ════════════════════════════════════════════════════════════════════════════
# ROOMS
# ════════════════════════════════════════════════════════════════════════════

def make_room_box(w, d, h, wall_color, floor_color, ceiling_color):
    """Create floor, ceiling, and 4 walls as separate objects."""
    objs = []
    hw, hd, hh = w/2, d/2, h/2
    thickness = 0.1

    # Floor
    o = add_box("Floor", (0, 0, -thickness/2), (w, d, thickness), floor_color)
    objs.append(o)
    # Ceiling
    o = add_box("Ceiling", (0, 0, h + thickness/2), (w, d, thickness), ceiling_color)
    objs.append(o)
    # Back wall
    o = add_box("WallBack", (0, hd + thickness/2, hh), (w, thickness, h), wall_color)
    objs.append(o)
    # Front wall
    o = add_box("WallFront", (0, -hd - thickness/2, hh), (w, thickness, h), wall_color)
    objs.append(o)
    # Left wall
    o = add_box("WallLeft", (-hw - thickness/2, 0, hh), (thickness, d, h), wall_color)
    objs.append(o)
    # Right wall
    o = add_box("WallRight", (hw + thickness/2, 0, hh), (thickness, d, h), wall_color)
    objs.append(o)

    # Baseboard strip (front face only, symbolic)
    o = add_box("Baseboard_Back", (0, hd, 0.075), (w, 0.05, 0.15), C["light_wood"])
    objs.append(o)
    o = add_box("Baseboard_Left", (-hw, 0, 0.075), (0.05, d, 0.15), C["light_wood"])
    objs.append(o)
    o = add_box("Baseboard_Right", (hw, 0, 0.075), (0.05, d, 0.15), C["light_wood"])
    objs.append(o)

    # Crown molding
    o = add_box("Crown_Back", (0, hd, h - 0.075), (w, 0.06, 0.15), C["light_wood"])
    objs.append(o)
    o = add_box("Crown_Left", (-hw, 0, h - 0.075), (0.06, d, 0.15), C["light_wood"])
    objs.append(o)
    o = add_box("Crown_Right", (hw, 0, h - 0.075), (0.06, d, 0.15), C["light_wood"])
    objs.append(o)

    return objs

def make_fireplace(loc_x, loc_y, loc_z):
    objs = []
    # Hearth base
    o = add_box("Fireplace_Hearth", (loc_x, loc_y, loc_z + 0.2), (1.4, 0.5, 0.4), C["brick"])
    objs.append(o)
    # Left pillar
    o = add_box("Fireplace_PillarL", (loc_x - 0.55, loc_y, loc_z + 0.8), (0.3, 0.45, 1.2), C["brick"])
    objs.append(o)
    # Right pillar
    o = add_box("Fireplace_PillarR", (loc_x + 0.55, loc_y, loc_z + 0.8), (0.3, 0.45, 1.2), C["brick"])
    objs.append(o)
    # Arch top (approximated as a wide flat box)
    o = add_box("Fireplace_Arch", (loc_x, loc_y, loc_z + 1.45), (1.4, 0.45, 0.2), C["brick"])
    objs.append(o)
    # Mantelpiece
    o = add_box("Fireplace_Mantel", (loc_x, loc_y, loc_z + 1.6), (1.7, 0.55, 0.12), C["warm_wood"])
    objs.append(o)
    # Fire glow (orange box inside hearth)
    o = add_box("Fireplace_Fire", (loc_x, loc_y + 0.05, loc_z + 0.25), (0.6, 0.15, 0.3), (0.95, 0.50, 0.10, 1.0))
    objs.append(o)
    return objs

def make_window(loc_x, loc_y, loc_z, axis='y'):
    objs = []
    # Frame
    frame_color = C["light_wood"]
    if axis == 'y':
        o = add_box("Window_Frame", (loc_x, loc_y, loc_z), (1.0, 0.08, 1.2), frame_color)
        objs.append(o)
        # Glass pane
        o = add_box("Window_Glass", (loc_x, loc_y + 0.01, loc_z), (0.85, 0.02, 1.05), C["glass"])
        objs.append(o)
        # Cross bar
        o = add_box("Window_CrossH", (loc_x, loc_y, loc_z), (0.85, 0.06, 0.06), frame_color)
        objs.append(o)
        o = add_box("Window_CrossV", (loc_x, loc_y, loc_z), (0.06, 0.06, 1.05), frame_color)
        objs.append(o)
    else:
        o = add_box("Window_Frame", (loc_x, loc_y, loc_z), (0.08, 1.0, 1.2), frame_color)
        objs.append(o)
        o = add_box("Window_Glass", (loc_x + 0.01, loc_y, loc_z), (0.02, 0.85, 1.05), C["glass"])
        objs.append(o)
    return objs

def make_bookshelf_builtin(loc_x, loc_y, loc_z, w=2.0, h=3.0, d=0.4, shelves=4):
    objs = []
    # Back panel
    o = add_box("Shelf_Back", (loc_x, loc_y, loc_z + h/2), (w, 0.04, h), C["warm_wood"])
    objs.append(o)
    # Sides
    o = add_box("Shelf_SideL", (loc_x - w/2, loc_y, loc_z + h/2), (0.04, d, h), C["warm_wood"])
    objs.append(o)
    o = add_box("Shelf_SideR", (loc_x + w/2, loc_y, loc_z + h/2), (0.04, d, h), C["warm_wood"])
    objs.append(o)
    # Horizontal shelves
    for i in range(shelves + 1):
        z = loc_z + i * (h / shelves)
        o = add_box(f"Shelf_Plank{i}", (loc_x, loc_y, z), (w, d, 0.04), C["warm_wood"])
        objs.append(o)
    # Book blocks
    book_colors = [C["soft_blue"], C["soft_red"], C["soft_yellow"], C["soft_purple"], C["soft_pink"],
                   C["soft_teal"], C["green"], C["brown"]]
    for row in range(shelves):
        z_book = loc_z + row * (h / shelves) + 0.1
        bw = 0.12
        for bi in range(int(w / (bw + 0.02))):
            bx = loc_x - w/2 + bw/2 + bi * (bw + 0.02) + 0.05
            col = book_colors[bi % len(book_colors)]
            o = add_box(f"Book_{row}_{bi}", (bx, loc_y, z_book), (bw, d - 0.05, h/shelves - 0.12), col)
            objs.append(o)
    return objs

# ── Room 1: Living Room ───────────────────────────────────────────────────────
def make_room_living():
    clear_scene()
    objs = make_room_box(8, 6, 4, C["cream"], C["warm_wood"], C["warm_white"])
    objs += make_fireplace(0, 3.1, 0)
    objs += make_window(-2.5, -3.1, 1.8, axis='y')
    objs += make_bookshelf_builtin(-3.6, 0, 0, w=2.0, h=3.0, d=0.4)
    save_scene("room_living.glb")

# ── Room 2: Kitchen ───────────────────────────────────────────────────────────
def make_room_kitchen():
    clear_scene()
    make_room_box(8, 6, 4, C["warm_white"], C["stone"], C["warm_white"])

    # Counter tops (L-shape: two boxes)
    add_box("Counter_Back", (0, 2.4, 0.9), (5.0, 0.7, 0.08), C["cream"])
    add_box("CounterBase_Back", (0, 2.4, 0.45), (5.0, 0.65, 0.9), C["warm_wood"])
    add_box("Counter_Side", (-3.3, 0.5, 0.9), (0.7, 3.0, 0.08), C["cream"])
    add_box("CounterBase_Side", (-3.3, 0.5, 0.45), (0.65, 3.0, 0.9), C["warm_wood"])

    # Wall cabinets
    for i in range(3):
        x = -1.5 + i * 1.6
        add_box(f"Cabinet_{i}", (x, 2.75, 2.8), (1.4, 0.35, 0.7), C["warm_wood"])
        add_box(f"CabinetPanel_{i}", (x, 2.65, 2.8), (1.2, 0.05, 0.55), C["light_wood"])

    # Window over sink
    make_window(1.5, 3.1, 2.0, axis='y')

    # Hanging herb pots
    for i in range(3):
        x = -1.0 + i * 1.0
        add_cylinder(f"HerbPot_{i}", (x, 2.0, 3.4), 0.08, 0.12, C["terracotta"])
        add_sphere(f"HerbTop_{i}", (x, 2.0, 3.55), 0.12, C["green"], subdivisions=1)
        # thin string
        add_cylinder(f"HerbString_{i}", (x, 2.0, 3.75), 0.008, 0.45, C["dark_wood"])

    save_scene("room_kitchen.glb")

# ── Room 3: Garden ────────────────────────────────────────────────────────────
def make_room_garden():
    clear_scene()

    # Ground plane
    add_box("Ground", (0, 0, -0.1), (12, 12, 0.2), C["grass"])

    # Stone path (flagstones)
    stone_positions = [
        (-0.6, -4), (-0.6, -2.5), (-0.6, -1), (-0.6, 0.5),
        (-0.6, 2), (0.8, -4), (0.8, -2.5), (0.8, -1), (0.8, 0.5), (0.8, 2),
    ]
    for i, (px, py) in enumerate(stone_positions):
        rx = 0.8 + (i % 3) * 0.05
        ry = 0.65 + (i % 2) * 0.08
        add_box(f"Stone_{i}", (px, py, 0.02), (rx, ry, 0.04), C["stone"])

    # Garden bed borders
    for bx, by, bw, bd in [(-3, 1, 2.5, 1.5), (3, 1, 2.5, 1.5), (0, 4, 3.0, 1.2)]:
        add_box(f"BedBorderN_{bx}", (bx, by + bd/2, 0.1), (bw, 0.1, 0.2), C["warm_wood"])
        add_box(f"BedBorderS_{bx}", (bx, by - bd/2, 0.1), (bw, 0.1, 0.2), C["warm_wood"])
        add_box(f"BedBorderE_{bx}", (bx + bw/2, by, 0.1), (0.1, bd, 0.2), C["warm_wood"])
        add_box(f"BedBorderW_{bx}", (bx - bw/2, by, 0.1), (0.1, bd, 0.2), C["warm_wood"])
        add_box(f"BedSoil_{bx}", (bx, by, 0.01), (bw - 0.15, bd - 0.15, 0.05), C["soil"])

    # Picket fence sections
    fence_x = [-5.5, -4.5, -3.5, 3.5, 4.5, 5.5]
    for fx in fence_x:
        add_box(f"FencePost_{fx:.0f}", (fx, -5.5, 0.5), (0.1, 0.1, 1.0), C["warm_white"])
    for fi in range(len(fence_x) - 1):
        mx = (fence_x[fi] + fence_x[fi+1]) / 2
        add_box(f"FenceRailTop_{fi}", (mx, -5.5, 0.85), (fence_x[fi+1] - fence_x[fi], 0.08, 0.06), C["warm_white"])
        add_box(f"FenceRailBot_{fi}", (mx, -5.5, 0.35), (fence_x[fi+1] - fence_x[fi], 0.08, 0.06), C["warm_white"])

    # Archway
    add_box("Arch_PillarL", (-0.8, -5.5, 1.0), (0.2, 0.2, 2.0), C["stone"])
    add_box("Arch_PillarR", (0.8, -5.5, 1.0), (0.2, 0.2, 2.0), C["stone"])
    add_box("Arch_Span", (0, -5.5, 2.1), (1.8, 0.2, 0.25), C["stone"])

    # Some plants in beds
    for i in range(4):
        px = -3.8 + i * 0.7
        add_sphere(f"Plant_L{i}", (px, 1, 0.15), 0.18, C["dark_green"], subdivisions=1)
    for i in range(4):
        px = 2.2 + i * 0.7
        add_sphere(f"Plant_R{i}", (px, 1, 0.15), 0.18, C["dark_green"], subdivisions=1)

    save_scene("room_garden.glb")

# ── Room 4: Workshop ──────────────────────────────────────────────────────────
def make_room_workshop():
    clear_scene()
    make_room_box(8, 6, 4, C["cream"], C["warm_wood"], C["warm_white"])

    # Workbench
    add_box("Workbench_Top", (0, 1.5, 0.9), (3.0, 0.8, 0.12), C["dark_wood"])
    for lx in [-1.3, 1.3]:
        for ly in [1.2, 1.8]:
            add_box(f"WBLeg_{lx:.0f}_{ly:.0f}", (lx, ly, 0.45), (0.12, 0.12, 0.9), C["dark_wood"])

    # Tool pegboard
    add_box("Pegboard", (0, 2.95, 2.2), (3.0, 0.06, 1.5), C["light_wood"])
    for row in range(3):
        for col in range(6):
            px = -1.3 + col * 0.5
            pz = 1.6 + row * 0.4
            add_cylinder(f"Peg_{row}_{col}", (px, 2.95, pz), 0.015, 0.08, C["warm_wood"])

    # Loom frame
    loom_x = -2.5
    add_box("Loom_PostL", (loom_x - 0.6, 0, 1.2), (0.1, 0.1, 2.4), C["warm_wood"])
    add_box("Loom_PostR", (loom_x + 0.6, 0, 1.2), (0.1, 0.1, 2.4), C["warm_wood"])
    add_box("Loom_TopBeam", (loom_x, 0, 2.35), (1.3, 0.1, 0.1), C["warm_wood"])
    add_box("Loom_BotBeam", (loom_x, 0, 0.1), (1.3, 0.1, 0.1), C["warm_wood"])
    add_box("Loom_MidBeam", (loom_x, 0, 1.2), (1.3, 0.08, 0.08), C["warm_wood"])
    for wi in range(7):
        wx = loom_x - 0.5 + wi * 0.17
        add_cylinder(f"Warp_{wi}", (wx, 0, 1.2), 0.008, 2.2, C["cream"])

    # Storage shelves on right wall
    for si in range(3):
        sz = 0.6 + si * 1.0
        add_box(f"StorageShelf_{si}", (3.5, 0, sz), (0.6, 1.2, 0.05), C["warm_wood"])
    add_box("Storage_BackPanel", (3.85, 0, 1.6), (0.06, 1.2, 3.2), C["light_wood"])

    save_scene("room_workshop.glb")

# ── Room 5: Library ───────────────────────────────────────────────────────────
def make_room_library():
    clear_scene()
    make_room_box(8, 6, 4, C["cream"], C["warm_wood"], C["warm_white"])

    # Floor-to-ceiling bookshelves (back + two side walls)
    # Back wall shelves
    make_bookshelf_builtin(0, 2.9, 0, w=7.6, h=3.8, d=0.38, shelves=5)
    # Left wall shelves
    make_bookshelf_builtin(-3.6, 0, 0, w=5.6, h=3.8, d=0.38, shelves=5)
    # Right wall shelves (leave gap for reading nook)
    make_bookshelf_builtin(3.0, 0, 0, w=4.0, h=3.8, d=0.38, shelves=5)

    # Reading nook bay window (right side, front)
    add_box("Nook_WallL", (3.6, -2.5, 1.5), (0.1, 1.0, 3.0), C["cream"])
    add_box("Nook_WallR", (5.5, -2.5, 1.5), (0.1, 1.0, 3.0), C["cream"])
    add_box("Nook_Seat", (4.55, -2.8, 0.45), (1.8, 0.5, 0.9), C["soft_blue"])
    add_box("Nook_Cushion", (4.55, -2.8, 0.9), (1.6, 0.45, 0.12), C["soft_purple"])
    # Window in nook
    make_window(4.55, -3.1, 2.0, axis='y')

    # Ladder on rail
    add_box("Ladder_Rail", (0, 3.1, 3.7), (7.6, 0.06, 0.06), C["dark_wood"])
    # Ladder (tilted slightly)
    add_box("Ladder_SideL", (-1.5, 2.8, 1.8), (0.06, 0.06, 3.2), C["warm_wood"])
    add_box("Ladder_SideR", (-1.2, 2.8, 1.8), (0.06, 0.06, 3.2), C["warm_wood"])
    for ri in range(7):
        rz = 0.4 + ri * 0.45
        add_box(f"Rung_{ri}", (-1.35, 2.8, rz), (0.35, 0.06, 0.04), C["warm_wood"])

    save_scene("room_library.glb")

# ════════════════════════════════════════════════════════════════════════════
# CHARACTERS  (simple low-poly plush bodies with armatures)
# ════════════════════════════════════════════════════════════════════════════

def make_bear_body(name, height, body_color, belly_color, eye_color,
                   ear_scale=1.0, has_gold_thread=False, has_tail=False,
                   ear_shape='round', body_width=1.0):
    """Build a plush bear-style character and return list of objects."""
    objs = []
    h = height
    bw = body_width

    # Body (slightly squashed sphere)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=h * 0.30 * bw, location=(0, 0, h * 0.38))
    body = bpy.context.active_object
    body.name = name + "_Body"
    body.scale.z = 1.3
    bpy.ops.object.transform_apply(scale=True)
    set_vertex_color(body, body_color)
    objs.append(body)

    # Belly patch
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=h * 0.15, location=(0, h * 0.28, h * 0.38))
    belly = bpy.context.active_object
    belly.name = name + "_Belly"
    set_vertex_color(belly, belly_color)
    objs.append(belly)

    # Head (slightly bigger sphere)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=h * 0.26, location=(0, 0, h * 0.80))
    head = bpy.context.active_object
    head.name = name + "_Head"
    set_vertex_color(head, body_color)
    objs.append(head)

    # Muzzle
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.10, location=(0, h * 0.23, h * 0.76))
    muzzle = bpy.context.active_object
    muzzle.name = name + "_Muzzle"
    set_vertex_color(muzzle, belly_color)
    objs.append(muzzle)

    # Eyes
    for side, ex in [("L", -h * 0.10), ("R", h * 0.10)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=h * 0.028, location=(ex, h * 0.26, h * 0.84))
        eye = bpy.context.active_object
        eye.name = name + f"_Eye{side}"
        set_vertex_color(eye, eye_color)
        objs.append(eye)

    # Ears
    for side, ex in [("L", -h * 0.18 * ear_scale), ("R", h * 0.18 * ear_scale)]:
        if ear_shape == 'round':
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.09 * ear_scale,
                                                  location=(ex, 0, h * 1.04))
            ear = bpy.context.active_object
            ear.scale.z = 0.55
            bpy.ops.object.transform_apply(scale=True)
        elif ear_shape == 'long':
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.07,
                                                  location=(ex, 0, h * 1.1))
            ear = bpy.context.active_object
            ear.scale.z = 2.8
            bpy.ops.object.transform_apply(scale=True)
        elif ear_shape == 'pointed':
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=h * 0.08, radius2=0.01,
                                             depth=h * 0.18, location=(ex, 0, h * 1.08))
            ear = bpy.context.active_object
        ear.name = name + f"_Ear{side}"
        set_vertex_color(ear, body_color)
        objs.append(ear)

    # Arms
    for side, ax in [("L", -h * 0.35), ("R", h * 0.35)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.11, location=(ax, 0, h * 0.45))
        arm = bpy.context.active_object
        arm.name = name + f"_Arm{side}"
        arm.scale.z = 1.8
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(arm, body_color)
        objs.append(arm)

    # Legs
    for side, lx in [("L", -h * 0.18), ("R", h * 0.18)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.12, location=(lx, 0, h * 0.12))
        leg = bpy.context.active_object
        leg.name = name + f"_Leg{side}"
        leg.scale.z = 1.5
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(leg, body_color)
        objs.append(leg)

    # Cotton tail for rabbit
    if has_tail:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.09, location=(0, -h * 0.32, h * 0.35))
        tail = bpy.context.active_object
        tail.name = name + "_Tail"
        set_vertex_color(tail, (0.98, 0.98, 0.98, 1.0))
        objs.append(tail)

    # Fox bushy tail
    if has_tail and 'Fox' in name:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=h * 0.18,
                                              location=(0, -h * 0.42, h * 0.28))
        tail = bpy.context.active_object
        tail.name = name + "_BushyTail"
        tail.scale.x = 0.65
        tail.scale.z = 1.6
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(tail, body_color)
        objs.append(tail)

    # Golden thread accent for Penelope
    if has_gold_thread:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, h * 0.29, h * 0.55))
        thread = bpy.context.active_object
        thread.name = name + "_GoldThread"
        thread.scale = (0.03, 0.03, h * 0.45)
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(thread, C["gold"])
        objs.append(thread)

    return objs

def add_character_armature(name, height):
    """Create a simple named armature for a character."""
    h = height
    bpy.ops.object.armature_add(location=(0, 0, 0))
    arm = bpy.context.active_object
    arm.name = name + "_Rig"
    arm.data.name = name + "_Armature"

    bpy.ops.object.mode_set(mode='EDIT')
    bones = arm.data.edit_bones

    # Remove default bone
    for b in list(bones):
        bones.remove(b)

    # Root
    root = bones.new("Root")
    root.head = (0, 0, 0)
    root.tail = (0, 0, h * 0.1)

    # Spine
    spine = bones.new("Spine")
    spine.head = (0, 0, h * 0.1)
    spine.tail = (0, 0, h * 0.65)
    spine.parent = root

    # Head
    head_bone = bones.new("Head")
    head_bone.head = (0, 0, h * 0.65)
    head_bone.tail = (0, 0, h * 1.0)
    head_bone.parent = spine

    # Arms
    arm_l = bones.new("ArmL")
    arm_l.head = (-h * 0.28, 0, h * 0.50)
    arm_l.tail = (-h * 0.50, 0, h * 0.38)
    arm_l.parent = spine

    arm_r = bones.new("ArmR")
    arm_r.head = (h * 0.28, 0, h * 0.50)
    arm_r.tail = (h * 0.50, 0, h * 0.38)
    arm_r.parent = spine

    # Legs
    leg_l = bones.new("LegL")
    leg_l.head = (-h * 0.15, 0, h * 0.18)
    leg_l.tail = (-h * 0.15, 0, 0)
    leg_l.parent = spine

    leg_r = bones.new("LegR")
    leg_r.head = (h * 0.15, 0, h * 0.18)
    leg_r.tail = (h * 0.15, 0, 0)
    leg_r.parent = spine

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm

def add_shape_keys(body_obj):
    """Add 4 shape keys to the body mesh (idle_happy, idle_sad, interact, bounce)."""
    # Ensure we have a basis
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj

    mesh = body_obj.data

    # Add Basis
    sk_basis = body_obj.shape_key_add(name="Basis", from_mix=False)
    sk_basis.interpolation = 'KEY_LINEAR'

    # idle_happy: slight scale up in X
    sk_happy = body_obj.shape_key_add(name="idle_happy", from_mix=False)
    sk_happy.interpolation = 'KEY_LINEAR'
    for i, v in enumerate(sk_happy.data):
        orig = Vector(mesh.vertices[i].co)
        v.co = orig * Vector((1.05, 1.05, 1.02))

    # idle_sad: slight scale down Y
    sk_sad = body_obj.shape_key_add(name="idle_sad", from_mix=False)
    sk_sad.interpolation = 'KEY_LINEAR'
    for i, v in enumerate(sk_sad.data):
        orig = Vector(mesh.vertices[i].co)
        v.co = orig * Vector((0.97, 0.97, 0.95))

    # interact: squish (flatten Z, widen X)
    sk_interact = body_obj.shape_key_add(name="interact", from_mix=False)
    sk_interact.interpolation = 'KEY_LINEAR'
    for i, v in enumerate(sk_interact.data):
        orig = Vector(mesh.vertices[i].co)
        v.co = orig * Vector((1.15, 1.15, 0.80))

    # bounce: stretch tall
    sk_bounce = body_obj.shape_key_add(name="bounce", from_mix=False)
    sk_bounce.interpolation = 'KEY_LINEAR'
    for i, v in enumerate(sk_bounce.data):
        orig = Vector(mesh.vertices[i].co)
        v.co = orig * Vector((0.90, 0.90, 1.20))

def add_idle_animation(body_obj, frames=60):
    """Add simple idle breathing animation."""
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = frames

    for frame, sx, sz in [(1, 1.0, 1.0), (15, 1.03, 0.97), (30, 1.0, 1.0), (45, 0.98, 1.02), (60, 1.0, 1.0)]:
        sc.frame_set(frame)
        body_obj.scale = (sx, sx, sz)
        body_obj.keyframe_insert(data_path="scale", index=-1)

def make_character(char_name, height, body_color, belly_color, eye_color=(0.05,0.05,0.05,1),
                   ear_shape='round', has_gold_thread=False, has_tail=False, body_width=1.0,
                   chest_color=None, tail_color=None):
    clear_scene()

    objs = make_bear_body(
        char_name, height, body_color, belly_color, eye_color,
        has_gold_thread=has_gold_thread,
        has_tail=has_tail,
        ear_shape=ear_shape,
        body_width=body_width,
    )

    # White chest for fox
    if chest_color:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6,
                                              radius=height * 0.14,
                                              location=(0, height * 0.29, height * 0.42))
        chest = bpy.context.active_object
        chest.name = char_name + "_Chest"
        set_vertex_color(chest, chest_color)
        objs.append(chest)

    # Add armature
    rig = add_character_armature(char_name, height)

    # Add shape keys to body (first sphere in objs)
    body_obj = objs[0]
    add_shape_keys(body_obj)
    add_idle_animation(body_obj)

    save_scene(f"{char_name}.glb")

# ════════════════════════════════════════════════════════════════════════════
# PROPS
# ════════════════════════════════════════════════════════════════════════════

def make_prop_armchair():
    clear_scene()
    # Seat
    add_box("Seat", (0, 0, 0.35), (0.9, 0.85, 0.18), C["soft_blue"])
    # Seat cushion
    add_box("Cushion", (0, 0, 0.46), (0.82, 0.76, 0.12), C["soft_purple"])
    # Backrest
    add_box("Back", (0, -0.38, 0.78), (0.9, 0.16, 0.66), C["soft_blue"])
    # Armrests
    add_box("ArmL", (-0.5, -0.1, 0.52), (0.1, 0.82, 0.2), C["soft_blue"])
    add_box("ArmR", (0.5, -0.1, 0.52), (0.1, 0.82, 0.2), C["soft_blue"])
    # Legs
    for lx, ly in [(-0.38, 0.35), (0.38, 0.35), (-0.38, -0.35), (0.38, -0.35)]:
        add_box(f"Leg_{lx:.2f}_{ly:.2f}", (lx, ly, 0.12), (0.08, 0.08, 0.25), C["warm_wood"])
    save_scene("prop_armchair.glb")

def make_prop_sofa():
    clear_scene()
    add_box("SeatBase", (0, 0, 0.35), (1.8, 0.85, 0.18), C["soft_teal"])
    add_box("SeatCushionL", (-0.45, 0, 0.46), (0.80, 0.76, 0.14), C["soft_blue"])
    add_box("SeatCushionR", (0.45, 0, 0.46), (0.80, 0.76, 0.14), C["soft_blue"])
    add_box("Backrest", (0, -0.38, 0.82), (1.8, 0.16, 0.70), C["soft_teal"])
    add_box("ArmL", (-0.95, -0.08, 0.55), (0.1, 0.82, 0.36), C["soft_teal"])
    add_box("ArmR", (0.95, -0.08, 0.55), (0.1, 0.82, 0.36), C["soft_teal"])
    for lx, ly in [(-0.8, 0.38), (0.8, 0.38), (-0.8, -0.38), (0.8, -0.38)]:
        add_box(f"Leg_{lx:.2f}_{ly:.2f}", (lx, ly, 0.12), (0.08, 0.08, 0.25), C["warm_wood"])
    save_scene("prop_sofa.glb")

def make_prop_coffee_table():
    clear_scene()
    add_box("Top", (0, 0, 0.44), (1.2, 0.6, 0.06), C["light_wood"])
    for lx, ly in [(-0.52, 0.24), (0.52, 0.24), (-0.52, -0.24), (0.52, -0.24)]:
        # Tapered legs: slightly narrower at bottom
        add_box(f"Leg_{lx:.2f}_{ly:.2f}", (lx, ly, 0.22), (0.07, 0.07, 0.44), C["warm_wood"])
    save_scene("prop_coffee_table.glb")

def make_prop_bookshelf_small():
    clear_scene()
    w, h, d = 0.8, 1.2, 0.28
    add_box("Back", (0, -d/2, h/2), (w, 0.03, h), C["warm_wood"])
    add_box("SideL", (-w/2, 0, h/2), (0.03, d, h), C["warm_wood"])
    add_box("SideR", (w/2, 0, h/2), (0.03, d, h), C["warm_wood"])
    for si in range(4):
        sz = si * (h / 3)
        add_box(f"Shelf{si}", (0, 0, sz), (w, d, 0.03), C["warm_wood"])
    book_colors = [C["soft_red"], C["soft_blue"], C["soft_yellow"], C["soft_purple"],
                   C["soft_pink"], C["soft_teal"], C["green"]]
    for row in range(3):
        z = row * (h / 3) + 0.1
        for bi in range(5):
            bx = -0.3 + bi * 0.135
            col = book_colors[(row * 5 + bi) % len(book_colors)]
            add_box(f"Book_{row}_{bi}", (bx, 0, z), (0.11, d - 0.04, h/3 - 0.1), col)
    save_scene("prop_bookshelf_small.glb")

def make_prop_rug_round():
    clear_scene()
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.5, depth=0.04, location=(0, 0, 0.02))
    rug = bpy.context.active_object
    rug.name = "Rug_Base"
    # Vertex color bands based on distance from center
    mesh = rug.data
    if not mesh.vertex_colors:
        mesh.vertex_colors.new(name="Col")
    vcol = mesh.vertex_colors.active
    band_colors = [C["soft_red"], C["soft_yellow"], C["soft_pink"], C["cream"], C["soft_purple"]]
    for poly in mesh.polygons:
        center = poly.center
        dist = math.sqrt(center.x**2 + center.y**2)
        band = min(int(dist / 0.32), len(band_colors) - 1)
        col = band_colors[band]
        for li in poly.loop_indices:
            vcol.data[li].color = col
    save_scene("prop_rug_round.glb")

def make_prop_plant_pot():
    clear_scene()
    # Pot (truncated cone-ish cylinder)
    add_cone("Pot", (0, 0, 0.18), 0.18, 0.14, 0.36, C["terracotta"], verts=12)
    add_cylinder("Soil", (0, 0, 0.37), 0.13, 0.04, C["soil"])
    # Leaves (flat planes at angles)
    for i, angle in enumerate([0, 72, 144, 216, 288]):
        rad = math.radians(angle)
        lx = math.sin(rad) * 0.15
        ly = math.cos(rad) * 0.15
        lz = 0.55
        bpy.ops.mesh.primitive_plane_add(size=0.35, location=(lx, ly, lz))
        leaf = bpy.context.active_object
        leaf.name = f"Leaf_{i}"
        leaf.rotation_euler = (math.radians(-30), 0, rad)
        set_vertex_color(leaf, C["green"])
    save_scene("prop_plant_pot.glb")

def make_prop_lamp_floor():
    clear_scene()
    add_cylinder("Pole", (0, 0, 0.85), 0.025, 1.7, C["dark_wood"])
    add_cylinder("Base", (0, 0, 0.04), 0.22, 0.08, C["dark_wood"])
    add_cone("Shade", (0, 0, 1.78), 0.35, 0.05, 0.30, C["soft_yellow"], verts=16)
    add_cylinder("Bulb", (0, 0, 1.65), 0.06, 0.08, (0.98, 0.95, 0.70, 1.0))
    save_scene("prop_lamp_floor.glb")

def make_prop_lamp_table():
    clear_scene()
    add_cylinder("Base", (0, 0, 0.04), 0.14, 0.08, C["dark_wood"])
    add_cylinder("Pole", (0, 0, 0.28), 0.018, 0.48, C["dark_wood"])
    add_cone("Shade", (0, 0, 0.58), 0.22, 0.04, 0.22, C["soft_yellow"], verts=16)
    add_cylinder("Bulb", (0, 0, 0.50), 0.04, 0.06, (0.98, 0.95, 0.70, 1.0))
    save_scene("prop_lamp_table.glb")

def make_prop_fireplace():
    clear_scene()
    objs = make_fireplace(0, 0.1, 0)
    save_scene("prop_fireplace.glb")

def make_prop_chalkboard():
    clear_scene()
    # Frame
    add_box("Frame", (0, 0, 0), (1.6, 0.08, 1.0), C["warm_wood"])
    # Board surface
    add_box("Board", (0, 0.045, 0), (1.45, 0.02, 0.85), C["chalkboard"])
    # Simple chalk scribbles (white boxes)
    for i in range(5):
        x = -0.5 + i * 0.24
        add_box(f"Chalk_{i}", (x, 0.06, 0.08 + (i % 3) * 0.12), (0.18 + (i%2)*0.06, 0.012, 0.03), C["chalk"])
    # Tray at bottom
    add_box("Tray", (0, 0.05, -0.52), (1.45, 0.08, 0.06), C["warm_wood"])
    save_scene("prop_chalkboard.glb")

def make_prop_loom():
    clear_scene()
    # Posts
    add_box("PostL", (-0.8, 0, 1.1), (0.1, 0.1, 2.2), C["warm_wood"])
    add_box("PostR", (0.8, 0, 1.1), (0.1, 0.1, 2.2), C["warm_wood"])
    # Beams
    add_box("TopBeam", (0, 0, 2.15), (1.7, 0.1, 0.1), C["warm_wood"])
    add_box("BotBeam", (0, 0, 0.08), (1.7, 0.1, 0.1), C["warm_wood"])
    add_box("MidBeam", (0, 0, 1.1), (1.7, 0.08, 0.08), C["warm_wood"])
    add_box("CrossBrace", (0, 0.3, 0.5), (1.7, 0.08, 0.08), C["warm_wood"])
    # Warp strings
    for wi in range(10):
        wx = -0.65 + wi * 0.144
        add_cylinder(f"Warp_{wi}", (wx, 0, 1.1), 0.008, 2.0, C["cream"])
    # Heddle bar
    add_box("Heddle", (0, 0.2, 1.1), (1.5, 0.04, 0.04), C["light_wood"])
    save_scene("prop_loom.glb")

def make_prop_yarn_basket():
    clear_scene()
    # Basket body
    add_cone("Basket", (0, 0, 0.28), 0.35, 0.28, 0.56, C["wicker"], verts=16)
    add_cylinder("BasketBottom", (0, 0, 0.02), 0.28, 0.04, C["wicker"])
    # Rim
    add_cylinder("Rim", (0, 0, 0.565), 0.358, 0.04, C["dark_wood"], verts=16)
    # Yarn balls
    yarn_colors = [C["soft_red"], C["soft_blue"], C["soft_yellow"], C["soft_purple"], C["soft_pink"]]
    positions = [(0, 0, 0.55), (-0.15, 0.1, 0.58), (0.14, -0.08, 0.56), (-0.05, -0.15, 0.60), (0.12, 0.14, 0.60)]
    for i, (px, py, pz) in enumerate(positions):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.09 + (i%3)*0.015, location=(px, py, pz))
        ball = bpy.context.active_object
        ball.name = f"YarnBall_{i}"
        set_vertex_color(ball, yarn_colors[i % len(yarn_colors)])
    save_scene("prop_yarn_basket.glb")

def make_prop_teapot():
    clear_scene()
    # Body
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.22, location=(0, 0, 0.26))
    body = bpy.context.active_object
    body.name = "Teapot_Body"
    body.scale.z = 0.85
    bpy.ops.object.transform_apply(scale=True)
    set_vertex_color(body, C["soft_blue"])

    # Lid
    add_sphere("Lid", (0, 0, 0.44), 0.10, C["soft_blue"], subdivisions=2)
    add_sphere("LidKnob", (0, 0, 0.52), 0.03, C["warm_wood"])

    # Spout (angled cone+cylinder)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.045, depth=0.28, location=(0.28, 0, 0.30))
    spout = bpy.context.active_object
    spout.name = "Teapot_Spout"
    spout.rotation_euler = (0, math.radians(35), 0)
    set_vertex_color(spout, C["soft_blue"])

    # Handle (torus)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.03,
                                      major_segments=12, minor_segments=6,
                                      location=(-0.28, 0, 0.26))
    handle = bpy.context.active_object
    handle.name = "Teapot_Handle"
    handle.rotation_euler = (math.radians(90), 0, 0)
    set_vertex_color(handle, C["soft_blue"])

    # Base disc
    add_cylinder("Base", (0, 0, 0.03), 0.16, 0.06, C["soft_blue"])
    save_scene("prop_teapot.glb")

def make_prop_cushion_pile():
    clear_scene()
    for i in range(3):
        z = i * 0.13
        angle = math.radians(i * 12)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.10 + z))
        cushion = bpy.context.active_object
        cushion.name = f"Cushion_{i}"
        cushion.scale = (0.55 - i * 0.04, 0.48 - i * 0.04, 0.10)
        cushion.rotation_euler.z = angle
        bpy.ops.object.transform_apply(scale=True)
        col = [C["soft_pink"], C["soft_purple"], C["soft_blue"]][i]
        set_vertex_color(cushion, col)
        # Round the cushion by beveling edges
    save_scene("prop_cushion_pile.glb")

# ════════════════════════════════════════════════════════════════════════════
# ZONE ASSETS
# ════════════════════════════════════════════════════════════════════════════

def make_zone_felt_tree():
    clear_scene()
    add_cylinder("Trunk", (0, 0, 0.8), 0.18, 1.6, C["felt_brown"])
    # Blob canopy: icosphere deformed
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(0, 0, 2.2))
    canopy = bpy.context.active_object
    canopy.name = "Canopy"
    canopy.scale = (1.1, 1.0, 0.9)
    bpy.ops.object.transform_apply(scale=True)
    # Deform slightly
    bm = bmesh.new()
    bm.from_mesh(canopy.data)
    import random
    random.seed(42)
    for v in bm.verts:
        v.co.x += random.uniform(-0.08, 0.08)
        v.co.y += random.uniform(-0.08, 0.08)
        v.co.z += random.uniform(-0.05, 0.10)
    bm.to_mesh(canopy.data)
    bm.free()
    canopy.data.update()
    set_vertex_color(canopy, C["felt_green"])
    # Ground patch
    add_cylinder("GroundPatch", (0, 0, 0.02), 1.2, 0.04, C["grass"])
    save_scene("zone_felt_tree.glb")

def make_zone_button_lily():
    clear_scene()
    # Stem
    add_cylinder("Stem", (0, 0, 0.4), 0.018, 0.8, C["green"])
    # Button disc
    add_cylinder("Button", (0, 0, 0.82), 0.22, 0.04, C["soft_yellow"])
    # Button holes (tiny cylinders)
    for bh in [(-0.06, 0), (0.06, 0), (0, -0.06), (0, 0.06)]:
        add_cylinder(f"Hole_{bh}", (bh[0], bh[1], 0.84), 0.018, 0.05, C["dark_wood"])
    # Petals (flat planes around button)
    for pi, ang in enumerate(range(0, 360, 60)):
        rad = math.radians(ang)
        px = math.sin(rad) * 0.32
        py = math.cos(rad) * 0.32
        bpy.ops.mesh.primitive_plane_add(size=0.28, location=(px, py, 0.82))
        petal = bpy.context.active_object
        petal.name = f"Petal_{pi}"
        petal.rotation_euler = (math.radians(80), 0, rad)
        set_vertex_color(petal, C["soft_pink"])
    # Leaves
    for li, ang in enumerate([60, -60]):
        rad = math.radians(ang)
        lx = math.sin(rad) * 0.2
        ly = math.cos(rad) * 0.2
        bpy.ops.mesh.primitive_plane_add(size=0.3, location=(lx, ly, 0.4))
        leaf = bpy.context.active_object
        leaf.name = f"Leaf_{li}"
        leaf.rotation_euler = (math.radians(-45), 0, rad)
        set_vertex_color(leaf, C["green"])
    save_scene("zone_button_lily.glb")

def make_zone_yarn_boulder():
    clear_scene()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.8, location=(0, 0, 0.8))
    boulder = bpy.context.active_object
    boulder.name = "YarnBoulder"
    # Carve spiral groove (fake it with vertex color bands)
    mesh = boulder.data
    if not mesh.vertex_colors:
        mesh.vertex_colors.new(name="Col")
    vcol = mesh.vertex_colors.active
    groove_color = C["soft_blue"]
    base_color = C["soft_purple"]
    for poly in mesh.polygons:
        c = poly.center
        # Compute a swirling parameter
        lat = math.atan2(c.z, math.sqrt(c.x**2 + c.y**2))
        lon = math.atan2(c.y, c.x)
        swirl = (lat * 4 + lon * 2) % (2 * math.pi)
        if swirl < 0.5:
            col = groove_color
        else:
            col = base_color
        for li in poly.loop_indices:
            vcol.data[li].color = col
    save_scene("zone_yarn_boulder.glb")

def make_zone_needle_spire():
    clear_scene()
    add_cone("Spire", (0, 0, 1.5), 0.12, 0.01, 3.0, C["stone"], verts=6)
    add_cylinder("SpireBase", (0, 0, 0.08), 0.16, 0.16, C["stone"])
    # Eye of needle (oval hole - fake with a dark disc)
    add_cylinder("NeedleEye", (0, 0, 2.6), 0.04, 0.02, C["black"])
    save_scene("zone_needle_spire.glb")

# ════════════════════════════════════════════════════════════════════════════
# WORLD MAP
# ════════════════════════════════════════════════════════════════════════════

def make_world_map_base():
    clear_scene()

    # Hexagonal platform
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=10.0, depth=0.8, location=(0, 0, 0.4))
    base = bpy.context.active_object
    base.name = "MapBase"
    set_vertex_color(base, C["grass"])

    # Raised edge border
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=10.2, depth=0.3, location=(0, 0, 0.95))
    border = bpy.context.active_object
    border.name = "MapBorder"
    set_vertex_color(border, C["warm_wood"])

    # Hollow border (inner face - approx with thin ring)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=9.8, depth=0.32, location=(0, 0, 0.95))
    border_inner = bpy.context.active_object
    border_inner.name = "MapBorderInner"
    set_vertex_color(border_inner, C["grass"])

    # Terrain bumps for 5 zones
    zone_positions = [
        ("Zone_Living",   0.0,   0.0,  0.5),
        ("Zone_Kitchen",  5.0,   2.0,  0.4),
        ("Zone_Garden",  -5.0,   2.0,  0.4),
        ("Zone_Workshop", 3.5,  -4.5,  0.4),
        ("Zone_Library", -3.5,  -4.5,  0.4),
    ]
    bump_color = (0.38, 0.65, 0.28, 1.0)
    for zname, zx, zy, zh in zone_positions:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6,
                                              radius=2.2, location=(zx, zy, zh + 0.8))
        bump = bpy.context.active_object
        bump.name = f"TerrainBump_{zname}"
        bump.scale.z = 0.22
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(bump, bump_color)

        # Position marker (small cylinder)
        add_cylinder(f"Marker_{zname}", (zx, zy, 1.0 + zh), 0.22, 0.55, C["soft_yellow"])
        add_cylinder(f"MarkerTop_{zname}", (zx, zy, 1.3 + zh), 0.30, 0.08, C["soft_red"])

    # Decorative paths between zones
    path_points = [
        (0, 0, 5, 2),
        (0, 0, -5, 2),
        (0, 0, 3.5, -4.5),
        (0, 0, -3.5, -4.5),
    ]
    for i, (x1, y1, x2, y2) in enumerate(path_points):
        mx = (x1 + x2) / 2
        my = (y1 + y2) / 2
        length = math.sqrt((x2-x1)**2 + (y2-y1)**2)
        angle = math.atan2(y2-y1, x2-x1)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(mx, my, 0.82))
        path = bpy.context.active_object
        path.name = f"Path_{i}"
        path.scale = (length, 0.4, 1.0)
        path.rotation_euler.z = angle
        bpy.ops.object.transform_apply(scale=True)
        set_vertex_color(path, C["stone"])

    save_scene("world_map_base.glb")

# ════════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("Penelope & the Wandering Patchwork — Model Generator")
    print("=" * 60)

    # ── Rooms ──────────────────────────────────────────────────────────────
    print("\n[ROOMS]")
    make_room_living()
    make_room_kitchen()
    make_room_garden()
    make_room_workshop()
    make_room_library()

    # ── Characters ─────────────────────────────────────────────────────────
    print("\n[CHARACTERS]")
    make_character("char_penelope", 0.8,
                   body_color=C["brown"], belly_color=C["cream_bear"],
                   eye_color=C["black"], ear_shape='round',
                   has_gold_thread=True, body_width=1.05)

    make_character("char_stuffie_bear", 0.6,
                   body_color=C["med_brown"], belly_color=C["cream_bear"],
                   eye_color=C["black"], ear_shape='round', body_width=0.95)

    make_character("char_stuffie_rabbit", 0.6,
                   body_color=C["warm_white"], belly_color=C["cream"],
                   eye_color=C["soft_pink"], ear_shape='long',
                   has_tail=True, body_width=0.9)

    make_character("char_stuffie_fox", 0.6,
                   body_color=C["orange_red"], belly_color=C["warm_white"],
                   eye_color=C["black"], ear_shape='pointed',
                   has_tail=True, chest_color=C["warm_white"], body_width=0.85)

    make_character("char_stuffie_cat", 0.6,
                   body_color=C["grey"], belly_color=C["warm_white"],
                   eye_color=(0.35, 0.70, 0.35, 1.0), ear_shape='pointed', body_width=0.92)

    # ── Props ──────────────────────────────────────────────────────────────
    print("\n[PROPS]")
    make_prop_armchair()
    make_prop_sofa()
    make_prop_coffee_table()
    make_prop_bookshelf_small()
    make_prop_rug_round()
    make_prop_plant_pot()
    make_prop_lamp_floor()
    make_prop_lamp_table()
    make_prop_fireplace()
    make_prop_chalkboard()
    make_prop_loom()
    make_prop_yarn_basket()
    make_prop_teapot()
    make_prop_cushion_pile()

    # ── Zone Assets ────────────────────────────────────────────────────────
    print("\n[ZONE ASSETS]")
    make_zone_felt_tree()
    make_zone_button_lily()
    make_zone_yarn_boulder()
    make_zone_needle_spire()

    # ── World Map ──────────────────────────────────────────────────────────
    print("\n[WORLD MAP]")
    make_world_map_base()

    # ── Summary ────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print(f"DONE. {len(CREATED)} files exported:")
    for p in CREATED:
        size = os.path.getsize(p) if os.path.exists(p) else 0
        print(f"  {os.path.basename(p):40s}  {size:>8,} bytes")
    print("=" * 60)

main()
