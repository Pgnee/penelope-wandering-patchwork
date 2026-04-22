"""
gen_cat_model.py
Generates a chibi plush cat stuffie and exports as GLB.
Blender 5.x compatible.
"""
import bpy
import math

OUTPUT_PATH = "/home/p/PenelopeGame/godot/models/char_stuffie_cat.glb"

COLOR_BODY   = (0.62, 0.62, 0.64, 1.0)   # soft medium grey
COLOR_BELLY  = (0.90, 0.88, 0.86, 1.0)   # pale cream belly
COLOR_EAR    = (0.88, 0.70, 0.72, 1.0)   # pink inner ear
COLOR_EYE    = (0.05, 0.28, 0.08, 1.0)   # deep green eyes
COLOR_NOSE   = (0.82, 0.52, 0.55, 1.0)   # pink nose
COLOR_CHEEK  = (0.80, 0.80, 0.82, 1.0)   # lighter cheek patch
COLOR_STRIPE = (0.42, 0.42, 0.44, 1.0)   # darker grey stripes/markings

ROUGHNESS_PLUSH = 0.91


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
    bsdf.inputs["Sheen Weight"].default_value = 0.30
    bsdf.inputs["Sheen Roughness"].default_value = 0.5
    return mat


def add_uvsphere(name, radius, location, scale=(1, 1, 1), segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius, location=location,
        segments=segments, ring_count=rings)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    return obj


def add_cylinder(name, radius, depth, location, rotation=(0, 0, 0)):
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


def build_cat():
    clear_scene()

    mat_body   = make_material("mat_body",   COLOR_BODY)
    mat_belly  = make_material("mat_belly",  COLOR_BELLY)
    mat_ear    = make_material("mat_ear",    COLOR_EAR,   roughness=0.82)
    mat_eye    = make_material("mat_eye",    COLOR_EYE,   roughness=0.12)
    mat_nose   = make_material("mat_nose",   COLOR_NOSE,  roughness=0.55)
    mat_cheek  = make_material("mat_cheek",  COLOR_CHEEK)
    mat_stripe = make_material("mat_stripe", COLOR_STRIPE)

    parts = []

    body_r = 0.21
    body_y = body_r + 0.01
    head_r = 0.34
    head_y = body_y + body_r + head_r * 0.79

    # HEAD – slightly rounded square face
    head = add_uvsphere("head", head_r, (0, 0, head_y), scale=(1.02, 1.0, 0.97))
    assign_mat(head, mat_body); smooth_obj(head)
    parts.append(head)

    # BODY
    body = add_uvsphere("body", body_r, (0, 0, body_y), scale=(1.0, 1.0, 0.88))
    assign_mat(body, mat_body); smooth_obj(body)
    parts.append(body)

    # BELLY PATCH
    belly = add_uvsphere("belly", body_r * 0.68, (0, body_r * 0.88, body_y),
                          scale=(0.78, 0.20, 0.68))
    assign_mat(belly, mat_belly); smooth_obj(belly)
    parts.append(belly)

    # POINTED EARS – cats have triangular-ish ears; simulate with tall narrow spheres
    ear_r_base = 0.075
    ear_x      = head_r * 0.55
    ear_bot    = head_y + head_r * 0.52
    ear_tip_z  = ear_bot + 0.16

    for side in (+1, -1):
        # outer ear — tall narrow sphere
        ear = add_uvsphere(f"ear_{side}", ear_r_base,
                            (side * ear_x, 0, ear_tip_z),
                            scale=(0.7, 0.65, 1.8))
        assign_mat(ear, mat_body); smooth_obj(ear)
        parts.append(ear)

        # inner pink ear
        inner = add_uvsphere(f"inner_ear_{side}", ear_r_base * 0.52,
                              (side * ear_x, ear_r_base * 0.58, ear_tip_z),
                              scale=(0.55, 0.22, 1.5))
        assign_mat(inner, mat_ear); smooth_obj(inner)
        parts.append(inner)

    # EYES – large, almond/oval, slightly angled for catlike look
    eye_r   = 0.048
    eye_x   = head_r * 0.36
    eye_z   = head_y + head_r * 0.04
    eye_fwd = head_r * 0.88
    for side in (+1, -1):
        eye = add_uvsphere(f"eye_{side}", eye_r,
                            (side * eye_x, eye_fwd, eye_z),
                            scale=(1.25, 0.38, 1.0))
        assign_mat(eye, mat_eye); smooth_obj(eye)
        parts.append(eye)

    # NOSE – tiny cat nose (upside-down triangle shape → use a flattened sphere)
    nose_z = eye_z - head_r * 0.18
    nose   = add_uvsphere("nose", 0.028,
                           (0, head_r * 0.93, nose_z),
                           scale=(1.4, 0.42, 0.75))
    assign_mat(nose, mat_nose); smooth_obj(nose)
    parts.append(nose)

    # CHEEK PATCHES (lighter)
    for side in (+1, -1):
        cheek = add_uvsphere(f"cheek_{side}", 0.075,
                              (side * head_r * 0.52, head_r * 0.84, head_y - head_r * 0.14),
                              scale=(1.1, 0.16, 0.58))
        assign_mat(cheek, mat_cheek); smooth_obj(cheek)
        parts.append(cheek)

    # WHISKER DOT MARKINGS (dark spots on cheeks — tiny spheres)
    for side in (+1, -1):
        for row in range(3):
            dot = add_uvsphere(f"wdot_{side}_{row}", 0.012,
                                (side * (head_r * 0.45 + row * 0.025),
                                 head_r * 0.91,
                                 head_y - head_r * 0.12 + (row - 1) * 0.04),
                                scale=(1.0, 0.3, 1.0))
            assign_mat(dot, mat_stripe); smooth_obj(dot)
            parts.append(dot)

    # ARMS
    arm_r   = 0.052
    arm_dep = 0.16
    arm_z   = body_y + body_r * 0.30
    arm_x   = body_r + arm_r * 0.5
    for side in (+1, -1):
        arm = add_cylinder(f"arm_{side}", arm_r, arm_dep,
                           (side * arm_x, 0, arm_z),
                           rotation=(0, side * math.radians(80), 0))
        assign_mat(arm, mat_body); smooth_obj(arm)
        parts.append(arm)

        paw = add_uvsphere(f"paw_{side}", arm_r * 1.28,
                            (side * (arm_x + arm_dep * 0.48), 0, arm_z),
                            scale=(1.0, 1.0, 0.90))
        assign_mat(paw, mat_body); smooth_obj(paw)
        parts.append(paw)

    # LEGS
    leg_r   = 0.068
    leg_dep = 0.15
    leg_x   = body_r * 0.50
    leg_z   = body_y - body_r * 0.55
    for side in (+1, -1):
        leg = add_cylinder(f"leg_{side}", leg_r, leg_dep,
                           (side * leg_x, 0, leg_z),
                           rotation=(math.radians(15), 0, 0))
        assign_mat(leg, mat_body); smooth_obj(leg)
        parts.append(leg)

        foot = add_uvsphere(f"foot_{side}", leg_r * 1.30,
                             (side * leg_x, leg_r * 0.65, leg_z - leg_dep * 0.45),
                             scale=(1.1, 1.4, 0.72))
        assign_mat(foot, mat_body); smooth_obj(foot)
        parts.append(foot)

    # TAIL – long curled tail (series of spheres)
    tail_base_z = body_y + 0.0
    for i in range(5):
        t = i / 4.0
        tx = -body_r * 0.70 - t * 0.18
        ty = -body_r * (0.8 - t * 0.5)
        tz = tail_base_z + t * 0.22
        tr = 0.055 * (1.0 - t * 0.35)
        tail_seg = add_uvsphere(f"tail_{i}", tr, (tx, ty, tz))
        assign_mat(tail_seg, mat_body); smooth_obj(tail_seg)
        parts.append(tail_seg)

    # JOIN
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    final = bpy.context.active_object
    final.name = "StuffieCat"

    min_z = min((final.matrix_world @ v.co).z for v in final.data.vertices)
    final.location.z -= min_z
    bpy.ops.object.transform_apply(location=True)
    return final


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
    print(f"[gen_cat_model] Exported → {filepath}")


if __name__ == "__main__":
    build_cat()
    export_glb(OUTPUT_PATH)
    print("Done.")
