"""
gen_fox_model.py
Generates a chibi plush fox stuffie and exports as GLB.
Blender 5.x compatible.
"""
import bpy
import math

OUTPUT_PATH = "/home/p/PenelopeGame/godot/models/char_stuffie_fox.glb"

COLOR_BODY   = (0.85, 0.42, 0.12, 1.0)   # vibrant orange
COLOR_WHITE  = (0.95, 0.93, 0.88, 1.0)   # white cheeks/belly/ear tips
COLOR_DARK   = (0.18, 0.10, 0.05, 1.0)   # dark brown feet/ear backs
COLOR_EAR    = (0.92, 0.68, 0.62, 1.0)   # inner ear salmon pink
COLOR_EYE    = (0.12, 0.08, 0.02, 1.0)   # amber-black
COLOR_NOSE   = (0.10, 0.06, 0.03, 1.0)   # dark nose
COLOR_CHEEK  = (0.95, 0.90, 0.84, 1.0)   # white cheek muzzle

ROUGHNESS_PLUSH = 0.90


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
    bsdf.inputs["Sheen Weight"].default_value = 0.28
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


def build_fox():
    clear_scene()

    mat_body  = make_material("mat_body",  COLOR_BODY)
    mat_white = make_material("mat_white", COLOR_WHITE)
    mat_dark  = make_material("mat_dark",  COLOR_DARK,  roughness=0.85)
    mat_ear   = make_material("mat_ear",   COLOR_EAR,   roughness=0.80)
    mat_eye   = make_material("mat_eye",   COLOR_EYE,   roughness=0.12)
    mat_nose  = make_material("mat_nose",  COLOR_NOSE,  roughness=0.45)
    mat_cheek = make_material("mat_cheek", COLOR_CHEEK)

    parts = []

    body_r = 0.20
    body_y = body_r + 0.01
    head_r = 0.33
    head_y = body_y + body_r + head_r * 0.80

    # HEAD – slightly longer snout shape, so head is slightly wide
    head = add_uvsphere("head", head_r, (0, 0, head_y), scale=(1.04, 1.0, 0.97))
    assign_mat(head, mat_body); smooth_obj(head)
    parts.append(head)

    # MUZZLE – white rounded protrusion
    muzzle = add_uvsphere("muzzle", head_r * 0.40,
                           (0, head_r * 0.82, head_y - head_r * 0.15),
                           scale=(1.15, 0.55, 0.80))
    assign_mat(muzzle, mat_cheek); smooth_obj(muzzle)
    parts.append(muzzle)

    # BODY
    body = add_uvsphere("body", body_r, (0, 0, body_y), scale=(1.0, 1.0, 0.87))
    assign_mat(body, mat_body); smooth_obj(body)
    parts.append(body)

    # BELLY – white
    belly = add_uvsphere("belly", body_r * 0.70, (0, body_r * 0.88, body_y),
                          scale=(0.78, 0.20, 0.70))
    assign_mat(belly, mat_white); smooth_obj(belly)
    parts.append(belly)

    # POINTED EARS with orange base, dark back, pink inner
    ear_base_r = 0.078
    ear_x      = head_r * 0.52
    ear_bot    = head_y + head_r * 0.50
    ear_tip_z  = ear_bot + 0.18

    for side in (+1, -1):
        # dark back of ear
        ear_back = add_uvsphere(f"ear_back_{side}", ear_base_r,
                                 (side * ear_x, -0.015, ear_tip_z),
                                 scale=(0.72, 0.68, 1.95))
        assign_mat(ear_back, mat_dark); smooth_obj(ear_back)
        parts.append(ear_back)

        # orange ear front
        ear_front = add_uvsphere(f"ear_front_{side}", ear_base_r * 0.88,
                                  (side * ear_x, 0.005, ear_tip_z),
                                  scale=(0.65, 0.60, 1.80))
        assign_mat(ear_front, mat_body); smooth_obj(ear_front)
        parts.append(ear_front)

        # inner pink ear
        inner = add_uvsphere(f"inner_ear_{side}", ear_base_r * 0.50,
                              (side * ear_x, ear_base_r * 0.58, ear_tip_z),
                              scale=(0.50, 0.22, 1.55))
        assign_mat(inner, mat_ear); smooth_obj(inner)
        parts.append(inner)

        # white ear tip dot
        ear_tip = add_uvsphere(f"ear_tip_{side}", ear_base_r * 0.30,
                                (side * ear_x, 0, ear_tip_z + 0.14),
                                scale=(1.0, 0.75, 0.5))
        assign_mat(ear_tip, mat_white); smooth_obj(ear_tip)
        parts.append(ear_tip)

    # EYES
    eye_r   = 0.046
    eye_x   = head_r * 0.36
    eye_z   = head_y + head_r * 0.06
    eye_fwd = head_r * 0.88
    for side in (+1, -1):
        eye = add_uvsphere(f"eye_{side}", eye_r,
                            (side * eye_x, eye_fwd, eye_z),
                            scale=(1.1, 0.40, 1.15))
        assign_mat(eye, mat_eye); smooth_obj(eye)
        parts.append(eye)

    # NOSE – on top of muzzle
    nose_z = head_y - head_r * 0.10
    nose   = add_uvsphere("nose", 0.030,
                           (0, head_r * 0.92, nose_z),
                           scale=(1.3, 0.45, 0.80))
    assign_mat(nose, mat_nose); smooth_obj(nose)
    parts.append(nose)

    # WHITE CHEEK PATCHES – foxes have white on cheeks below eyes
    for side in (+1, -1):
        cheek = add_uvsphere(f"cheek_{side}", 0.072,
                              (side * head_r * 0.50, head_r * 0.82, head_y - head_r * 0.16),
                              scale=(1.0, 0.18, 0.60))
        assign_mat(cheek, mat_white); smooth_obj(cheek)
        parts.append(cheek)

    # ARMS
    arm_r   = 0.050
    arm_dep = 0.15
    arm_z   = body_y + body_r * 0.28
    arm_x   = body_r + arm_r * 0.5
    for side in (+1, -1):
        arm = add_cylinder(f"arm_{side}", arm_r, arm_dep,
                           (side * arm_x, 0, arm_z),
                           rotation=(0, side * math.radians(80), 0))
        assign_mat(arm, mat_body); smooth_obj(arm)
        parts.append(arm)

        paw = add_uvsphere(f"paw_{side}", arm_r * 1.25,
                            (side * (arm_x + arm_dep * 0.48), 0, arm_z),
                            scale=(1.0, 1.0, 0.88))
        assign_mat(paw, mat_dark); smooth_obj(paw)
        parts.append(paw)

    # LEGS with dark feet
    leg_r   = 0.066
    leg_dep = 0.14
    leg_x   = body_r * 0.50
    leg_z   = body_y - body_r * 0.55
    for side in (+1, -1):
        leg = add_cylinder(f"leg_{side}", leg_r, leg_dep,
                           (side * leg_x, 0, leg_z),
                           rotation=(math.radians(15), 0, 0))
        assign_mat(leg, mat_body); smooth_obj(leg)
        parts.append(leg)

        foot = add_uvsphere(f"foot_{side}", leg_r * 1.28,
                             (side * leg_x, leg_r * 0.65, leg_z - leg_dep * 0.45),
                             scale=(1.1, 1.4, 0.70))
        assign_mat(foot, mat_dark); smooth_obj(foot)
        parts.append(foot)

    # BUSHY TAIL – large fluffy tail, white tip
    for i in range(6):
        t = i / 5.0
        tx = -body_r * 0.65 - t * 0.20
        ty = -body_r * (0.75 - t * 0.40)
        tz = body_y + t * 0.25
        tr = 0.075 * (1.0 - t * 0.28)
        tail_color = mat_white if t > 0.75 else mat_body
        tail_seg = add_uvsphere(f"tail_{i}", tr, (tx, ty, tz),
                                 scale=(1.0, 0.9, 1.0))
        assign_mat(tail_seg, tail_color); smooth_obj(tail_seg)
        parts.append(tail_seg)

    # JOIN
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    final = bpy.context.active_object
    final.name = "StuffieFox"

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
    print(f"[gen_fox_model] Exported → {filepath}")


if __name__ == "__main__":
    build_fox()
    export_glb(OUTPUT_PATH)
    print("Done.")
