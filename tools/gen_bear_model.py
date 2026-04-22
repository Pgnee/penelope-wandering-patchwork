"""
gen_bear_model.py
Generates a chibi plush bear stuffie character and exports as GLB.
Blender 5.x compatible.
"""
import bpy
import math

OUTPUT_PATH = "/home/p/PenelopeGame/godot/models/char_stuffie_bear.glb"

# ---------------------------------------------------------------------------
# Config – tweak colours here only
# ---------------------------------------------------------------------------
COLOR_BODY   = (0.72, 0.48, 0.25, 1.0)   # warm honey brown
COLOR_EAR    = (0.95, 0.75, 0.75, 1.0)   # soft pink inner ear
COLOR_EYE    = (0.08, 0.05, 0.03, 1.0)   # near-black
COLOR_NOSE   = (0.15, 0.08, 0.04, 1.0)   # dark brown
COLOR_BELLY  = (0.88, 0.72, 0.52, 1.0)   # cream belly patch

ROUGHNESS_PLUSH = 0.92

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def make_material(name, color, roughness=ROUGHNESS_PLUSH):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    # slight sheen for plush feel
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    bsdf.inputs["Sheen Roughness"].default_value = 0.5
    return mat


def add_uvsphere(name, radius, location, scale=(1,1,1), segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=location,
        segments=segments, ring_count=rings)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return obj


def add_cylinder(name, radius, depth, location, rotation=(0,0,0), cap_type='NGON'):
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, depth=depth,
        location=location, rotation=rotation,
        vertices=16)
    obj = bpy.context.active_object
    obj.name = name
    return obj


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def smooth_obj(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()


# ---------------------------------------------------------------------------
# Build character
# ---------------------------------------------------------------------------

def build_bear(body_color=COLOR_BODY, name="StuffieBear"):
    clear_scene()

    mat_body  = make_material("mat_body",  body_color)
    mat_ear   = make_material("mat_ear",   COLOR_EAR,   roughness=0.85)
    mat_eye   = make_material("mat_eye",   COLOR_EYE,   roughness=0.2)
    mat_nose  = make_material("mat_nose",  COLOR_NOSE,  roughness=0.5)
    mat_belly = make_material("mat_belly", COLOR_BELLY)

    parts = []

    # --- Layout constants ------------------------------------------------
    # Total height ~1.0.  Feet at y=0.
    # Body centre at y=0.23, Head centre at y=0.62
    body_r   = 0.22
    body_y   = body_r + 0.01          # sit just above ground
    head_r   = 0.35
    head_y   = body_y + body_r + head_r * 0.80  # overlapping slightly

    # HEAD
    head = add_uvsphere("head", head_r, (0, 0, head_y),
                         scale=(1.0, 1.0, 0.92))        # very slight vertical squish
    assign_mat(head, mat_body); smooth_obj(head)
    parts.append(head)

    # BODY
    body = add_uvsphere("body", body_r, (0, 0, body_y),
                         scale=(1.0, 1.0, 0.88))
    assign_mat(body, mat_body); smooth_obj(body)
    parts.append(body)

    # BELLY PATCH – flat ellipsoid on front of body
    belly = add_uvsphere("belly", body_r * 0.72, (0, body_r * 0.88, body_y),
                          scale=(0.75, 0.25, 0.72))
    assign_mat(belly, mat_belly); smooth_obj(belly)
    parts.append(belly)

    # EARS  (left = +X side, right = -X side)
    ear_r    = 0.10
    ear_x    = head_r * 0.70
    ear_top  = head_y + head_r * 0.60
    for side in (+1, -1):
        ear = add_uvsphere(f"ear_{side}", ear_r,
                            (side * ear_x, 0, ear_top),
                            scale=(1.0, 1.0, 0.9))
        assign_mat(ear, mat_body); smooth_obj(ear)
        parts.append(ear)

        # Inner ear disc
        inner = add_uvsphere(f"inner_ear_{side}", 0.065,
                              (side * ear_x, ear_r * 0.55, ear_top),
                              scale=(0.9, 0.22, 0.85))
        assign_mat(inner, mat_ear); smooth_obj(inner)
        parts.append(inner)

    # EYES – large-ish, placed LOW on face (kawaii), pushed forward
    eye_r  = 0.045
    eye_x  = head_r * 0.38
    eye_z  = head_y + head_r * 0.05   # low on face
    eye_y_fwd = head_r * 0.88
    for side in (+1, -1):
        eye = add_uvsphere(f"eye_{side}", eye_r,
                            (side * eye_x, eye_y_fwd, eye_z),
                            scale=(1.0, 0.45, 1.1))
        assign_mat(eye, mat_eye); smooth_obj(eye)
        parts.append(eye)

    # NOSE – tiny, slightly below and between eyes
    nose_z = eye_z - head_r * 0.17
    nose   = add_uvsphere("nose", 0.028,
                           (0, head_r * 0.94, nose_z),
                           scale=(1.2, 0.5, 0.8))
    assign_mat(nose, mat_nose); smooth_obj(nose)
    parts.append(nose)

    # ARMS – short stubby cylinders tilted outward
    arm_r   = 0.055
    arm_dep = 0.18
    arm_z   = body_y + body_r * 0.35
    arm_x   = body_r + arm_r * 0.6
    for side in (+1, -1):
        arm = add_cylinder(f"arm_{side}", arm_r, arm_dep,
                           (side * arm_x, 0, arm_z),
                           rotation=(0, side * math.radians(80), 0))
        assign_mat(arm, mat_body); smooth_obj(arm)
        parts.append(arm)

        # Paw – small sphere at end of arm
        paw_x = side * (arm_x + arm_dep * 0.48)
        paw = add_uvsphere(f"paw_{side}", arm_r * 1.25,
                            (paw_x, 0, arm_z),
                            scale=(1.0, 1.0, 0.9))
        assign_mat(paw, mat_body); smooth_obj(paw)
        parts.append(paw)

    # LEGS – short, at bottom of body
    leg_r   = 0.07
    leg_dep = 0.16
    leg_x   = body_r * 0.52
    leg_z   = body_y - body_r * 0.55
    for side in (+1, -1):
        leg = add_cylinder(f"leg_{side}", leg_r, leg_dep,
                           (side * leg_x, 0, leg_z),
                           rotation=(math.radians(15), 0, 0))
        assign_mat(leg, mat_body); smooth_obj(leg)
        parts.append(leg)

        # Foot
        foot = add_uvsphere(f"foot_{side}", leg_r * 1.3,
                             (side * leg_x, leg_r * 0.6, leg_z - leg_dep * 0.45),
                             scale=(1.1, 1.4, 0.75))
        assign_mat(foot, mat_body); smooth_obj(foot)
        parts.append(foot)

    # --- JOIN ALL PARTS --------------------------------------------------
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    final = bpy.context.active_object
    final.name = name

    # Centre origin at bottom (feet level)
    bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
    # move so bounding box bottom is at z=0
    min_z = min((final.matrix_world @ v.co).z for v in final.data.vertices)
    final.location.z -= min_z
    bpy.ops.object.transform_apply(location=True)

    return final


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

def export_glb(filepath):
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        export_apply=True,
        export_materials='EXPORT',
        export_normals=True,
        export_texcoords=True,
        export_yup=True,
        use_selection=False,
    )
    print(f"[gen_bear_model] Exported → {filepath}")


if __name__ == "__main__":
    build_bear()
    export_glb(OUTPUT_PATH)
    print("Done.")
