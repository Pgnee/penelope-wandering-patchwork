"""
gen_new_stuffie_models.py
Generates chibi plush stuffie GLBs for the 12 new stuffie types.
Run with: blender --background --python tools/gen_new_stuffie_models.py
Blender 5.x compatible.
"""
import bpy, math, os, sys

OUT_DIR = "/home/p/PenelopeGame/godot/models"
ROUGHNESS = 0.92


def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def make_mat(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = ROUGHNESS
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    bsdf.inputs["Sheen Roughness"].default_value = 0.5
    return mat


def sphere(name, r, loc, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=20, ring_count=14)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return obj


def cylinder(name, r, depth, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=12)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def torus(name, maj_r, min_r, loc):
    bpy.ops.mesh.primitive_torus_add(major_radius=maj_r, minor_radius=min_r, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def export_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format='GLB',
        export_apply=True,
    )
    print(f"  -> {path}")


# ── Stuffie builder helpers ───────────────────────────────────────────────────

def build_base_stuffie(body_col, ear_col, eye_col=None, belly_col=None,
                        ear_scale=(0.3, 0.15, 0.25), body_scale=(1, 1, 1)):
    """Generic chibi body: body sphere + head sphere + ears + eyes."""
    eye_col = eye_col or (0.05, 0.03, 0.02, 1.0)
    belly_col = belly_col or (
        body_col[0] * 1.3, body_col[1] * 1.2, body_col[2] * 1.1, 1.0
    )
    m_body  = make_mat("body",  body_col)
    m_ear   = make_mat("ear",   ear_col)
    m_eye   = make_mat("eye",   eye_col)
    m_belly = make_mat("belly", belly_col)

    body = sphere("Body", 0.20, (0, 0, 0.15), scale=body_scale)
    assign_mat(body, m_body)
    head = sphere("Head", 0.17, (0, 0, 0.42))
    assign_mat(head, m_body)
    belly = sphere("Belly", 0.12, (0, 0.18, 0.15), scale=(1, 0.3, 1))
    assign_mat(belly, m_belly)
    # Eyes
    for sx in (-0.07, 0.07):
        e = sphere(f"Eye_{sx}", 0.025, (sx, -0.155, 0.45))
        assign_mat(e, m_eye)
    return m_body, m_ear, m_eye, m_belly


def round_ears(m_ear, positions=None):
    positions = positions or [(-0.09, -0.04, 0.60), (0.09, -0.04, 0.60)]
    for loc in positions:
        e = sphere("Ear", 0.07, loc)
        assign_mat(e, m_ear)


def pointed_ears(m_ear, positions=None):
    positions = positions or [(-0.09, -0.04, 0.62), (0.09, -0.04, 0.62)]
    for loc in positions:
        e = sphere("Ear", 0.05, loc, scale=(0.6, 0.4, 1.1))
        assign_mat(e, m_ear)


def floppy_ears(m_ear):
    for sx in (-1, 1):
        e = sphere("Ear", 0.06, (sx * 0.14, 0.06, 0.46), scale=(0.6, 0.4, 1.6))
        assign_mat(e, m_ear)


def tiny_legs(m_body, leg_col=None):
    m = m_body if leg_col is None else make_mat("leg", leg_col)
    for lx in (-0.08, 0.08):
        l = sphere("Leg", 0.07, (lx, 0, -0.06), scale=(1, 1, 0.8))
        assign_mat(l, m)


def stumpy_arms(m_body):
    for sx in (-1, 1):
        a = sphere("Arm", 0.06, (sx * 0.24, 0, 0.15), scale=(0.9, 0.6, 0.7))
        assign_mat(a, m_body)


# ── Individual stuffie builders ───────────────────────────────────────────────

def build_deer():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.72, 0.52, 0.32, 1.0),
        ear_col=(0.90, 0.80, 0.65, 1.0),
    )
    round_ears(m_ear)
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Tiny antler nubs
    m_ant = make_mat("antler", (0.55, 0.38, 0.20, 1.0))
    for sx in (-0.06, 0.06):
        a = cylinder("Antler", 0.018, 0.08, (sx, -0.02, 0.67), rot=(0.3, 0, sx * 0.4))
        assign_mat(a, m_ant)


def build_wolf():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.50, 0.52, 0.58, 1.0),
        ear_col=(0.78, 0.80, 0.85, 1.0),
    )
    pointed_ears(m_ear)
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Tail
    m_tail = make_mat("tail", (0.62, 0.64, 0.70, 1.0))
    t = sphere("Tail", 0.10, (0, 0.24, 0.08), scale=(0.8, 1.4, 0.8))
    assign_mat(t, m_tail)


def build_hamster():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.88, 0.72, 0.55, 1.0),
        ear_col=(0.98, 0.90, 0.80, 1.0),
        body_scale=(1.2, 1.1, 0.9),
    )
    round_ears(m_ear, [(-0.08, -0.02, 0.58), (0.08, -0.02, 0.58)])
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Chubby cheek puffs
    m_cheek = make_mat("cheek", (0.96, 0.86, 0.70, 1.0))
    for sx in (-1, 1):
        c = sphere("Cheek", 0.07, (sx * 0.13, -0.14, 0.40))
        assign_mat(c, m_cheek)


def build_frog():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.38, 0.72, 0.42, 1.0),
        ear_col=(0.30, 0.60, 0.35, 1.0),
        belly_col=(0.75, 0.94, 0.78, 1.0),
        body_scale=(1.1, 1.0, 0.85),
    )
    # No real ears — just eye bumps on top
    m_eye2 = make_mat("eye_bump", (0.32, 0.65, 0.38, 1.0))
    for sx in (-0.08, 0.08):
        e = sphere("EyeBump", 0.045, (sx, -0.05, 0.60))
        assign_mat(e, m_eye2)
    tiny_legs(m_body)
    stumpy_arms(m_body)


def build_hedgehog():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.55, 0.45, 0.35, 1.0),
        ear_col=(0.70, 0.58, 0.45, 1.0),
        body_scale=(1.0, 1.0, 0.85),
    )
    round_ears(m_ear, [(-0.07, -0.03, 0.56), (0.07, -0.03, 0.56)])
    tiny_legs(m_body)
    # Spine lumps on back
    m_spine = make_mat("spine", (0.38, 0.28, 0.20, 1.0))
    for i in range(5):
        angle = (i / 4.0) * math.pi
        sx = 0.0
        sz = 0.1 + (i * 0.04)
        s = sphere("Spine", 0.03, (math.cos(angle) * 0.08, 0.16, sz))
        assign_mat(s, m_spine)


def build_raccoon():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.50, 0.50, 0.52, 1.0),
        ear_col=(0.18, 0.18, 0.20, 1.0),
    )
    round_ears(m_ear)
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Mask patch
    m_mask = make_mat("mask", (0.20, 0.20, 0.22, 1.0))
    mask = sphere("Mask", 0.09, (0, -0.14, 0.44), scale=(1.6, 0.4, 0.5))
    assign_mat(mask, m_mask)
    # Striped tail
    m_tail = make_mat("tail_dark", (0.30, 0.30, 0.32, 1.0))
    t = sphere("Tail", 0.09, (0, 0.25, 0.10), scale=(0.7, 1.6, 0.7))
    assign_mat(t, m_tail)


def build_squirrel():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.75, 0.50, 0.28, 1.0),
        ear_col=(0.92, 0.80, 0.65, 1.0),
    )
    pointed_ears(m_ear)
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Big fluffy tail
    m_tail = make_mat("tail", (0.82, 0.60, 0.38, 1.0))
    t = sphere("Tail", 0.13, (0, 0.25, 0.25), scale=(0.8, 0.8, 1.8))
    assign_mat(t, m_tail)


def build_lamb():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.96, 0.94, 0.90, 1.0),
        ear_col=(0.88, 0.82, 0.78, 1.0),
        body_scale=(1.15, 1.0, 1.0),
    )
    floppy_ears(m_ear)
    tiny_legs(m_body)
    # Extra wool bumps
    m_wool = make_mat("wool", (0.98, 0.96, 0.92, 1.0))
    for wx, wz in [(-0.14, 0.22), (0.14, 0.22), (0, 0.28), (-0.10, 0.10), (0.10, 0.10)]:
        w = sphere("Wool", 0.07, (wx, -0.05, wz))
        assign_mat(w, m_wool)


def build_parrot():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.25, 0.72, 0.40, 1.0),
        ear_col=(0.90, 0.75, 0.15, 1.0),
    )
    # Crest feather
    m_crest = make_mat("crest", (0.90, 0.75, 0.15, 1.0))
    c = sphere("Crest", 0.04, (0, -0.10, 0.65), scale=(0.5, 0.3, 1.4))
    assign_mat(c, m_crest)
    tiny_legs(m_body)
    # Wing blobs
    m_wing = make_mat("wing", (0.22, 0.65, 0.35, 1.0))
    for sx in (-1, 1):
        wing = sphere("Wing", 0.09, (sx * 0.24, 0.05, 0.18), scale=(0.7, 0.4, 1.1))
        assign_mat(wing, m_wing)


def build_swan():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.95, 0.94, 0.92, 1.0),
        ear_col=(0.85, 0.82, 0.80, 1.0),
        body_scale=(1.0, 1.1, 0.9),
    )
    # Long neck
    m_neck = make_mat("neck", (0.95, 0.94, 0.92, 1.0))
    neck = sphere("Neck", 0.08, (0, -0.08, 0.55), scale=(0.7, 0.7, 1.5))
    assign_mat(neck, m_neck)
    tiny_legs(m_body)
    # Wing blobs
    for sx in (-1, 1):
        w = sphere("Wing", 0.12, (sx * 0.22, 0.06, 0.15), scale=(0.6, 0.4, 1.0))
        assign_mat(w, m_neck)


def build_mouse():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.72, 0.68, 0.70, 1.0),
        ear_col=(0.88, 0.78, 0.80, 1.0),
    )
    # Big round ears
    round_ears(m_ear, [(-0.11, -0.03, 0.59), (0.11, -0.03, 0.59)])
    tiny_legs(m_body)
    stumpy_arms(m_body)
    # Thin tail
    m_tail = make_mat("tail", (0.68, 0.62, 0.65, 1.0))
    t = sphere("Tail", 0.03, (0, 0.22, 0.06), scale=(0.5, 3.0, 0.5))
    assign_mat(t, m_tail)


def build_turtle():
    m_body, m_ear, m_eye, m_belly = build_base_stuffie(
        body_col=(0.35, 0.58, 0.38, 1.0),
        ear_col=(0.28, 0.46, 0.30, 1.0),
        body_scale=(1.2, 1.0, 0.65),
    )
    # Shell dome
    m_shell = make_mat("shell", (0.28, 0.50, 0.32, 1.0))
    shell = sphere("Shell", 0.22, (0, -0.02, 0.22), scale=(1.0, 0.8, 0.6))
    assign_mat(shell, m_shell)
    # Shell hex pattern bumps
    m_hex = make_mat("hex", (0.22, 0.40, 0.25, 1.0))
    for hx, hz in [(0, 0.28), (-0.09, 0.24), (0.09, 0.24), (-0.09, 0.33), (0.09, 0.33)]:
        h = sphere("Hex", 0.035, (hx, -0.14, hz))
        assign_mat(h, m_hex)
    tiny_legs(m_body)


# ── Batch generation ──────────────────────────────────────────────────────────

STUFFIE_BUILDERS = {
    "deer":     (build_deer,     "char_stuffie_deer.glb"),
    "wolf":     (build_wolf,     "char_stuffie_wolf.glb"),
    "hamster":  (build_hamster,  "char_stuffie_hamster.glb"),
    "frog":     (build_frog,     "char_stuffie_frog.glb"),
    "hedgehog": (build_hedgehog, "char_stuffie_hedgehog.glb"),
    "raccoon":  (build_raccoon,  "char_stuffie_raccoon.glb"),
    "squirrel": (build_squirrel, "char_stuffie_squirrel.glb"),
    "lamb":     (build_lamb,     "char_stuffie_lamb.glb"),
    "parrot":   (build_parrot,   "char_stuffie_parrot.glb"),
    "swan":     (build_swan,     "char_stuffie_swan.glb"),
    "mouse":    (build_mouse,    "char_stuffie_mouse.glb"),
    "turtle":   (build_turtle,   "char_stuffie_turtle.glb"),
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    total = len(STUFFIE_BUILDERS)
    for i, (stype, (builder_fn, filename)) in enumerate(STUFFIE_BUILDERS.items(), 1):
        out_path = os.path.join(OUT_DIR, filename)
        print(f"[{i}/{total}] Building {stype} -> {filename}", flush=True)
        clear_scene()
        builder_fn()
        export_glb(out_path)
    print(f"\nDone! {total} stuffie GLBs generated in {OUT_DIR}")


if __name__ == "__main__":
    main()
