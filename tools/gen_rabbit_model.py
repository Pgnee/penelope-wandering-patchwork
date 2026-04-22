"""
gen_rabbit_model.py
Generates a chibi plush rabbit stuffie character and exports as GLB.
Blender 5.x compatible.
"""
import bpy
import math

OUTPUT_PATH = "/home/p/PenelopeGame/godot/models/char_stuffie_rabbit.glb"

COLOR_BODY   = (0.93, 0.90, 0.84, 1.0)   # soft cream-white
COLOR_EAR    = (0.95, 0.75, 0.80, 1.0)   # pink inner ear
COLOR_EYE    = (0.12, 0.05, 0.18, 1.0)   # deep violet-black
COLOR_NOSE   = (0.90, 0.50, 0.55, 1.0)   # pink nose
COLOR_BELLY  = (1.00, 0.97, 0.92, 1.0)   # pure cream belly
COLOR_CHEEK  = (0.97, 0.80, 0.82, 1.0)   # blush cheeks

ROUGHNESS_PLUSH = 0.92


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
    bsdf.inputs["Sheen Weight"].default_value = 0.35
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


def add_cylinder(name, radius, depth, location, rotation=(0,0,0)):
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


def build_rabbit():
    clear_scene()

    mat_body  = make_material("mat_body",  COLOR_BODY)
    mat_ear   = make_material("mat_ear",   COLOR_EAR,   roughness=0.8)
    mat_eye   = make_material("mat_eye",   COLOR_EYE,   roughness=0.15)
    mat_nose  = make_material("mat_nose",  COLOR_NOSE,  roughness=0.6)
    mat_belly = make_material("mat_belly", COLOR_BELLY)
    mat_cheek = make_material("mat_cheek", COLOR_CHEEK, roughness=0.95)

    parts = []

    body_r  = 0.21
    body_y  = body_r + 0.01
    head_r  = 0.34
    head_y  = body_y + body_r + head_r * 0.78

    # HEAD – slightly taller for rabbit face
    head = add_uvsphere("head", head_r, (0, 0, head_y),
                         scale=(1.0, 1.0, 1.05))
    assign_mat(head, mat_body); smooth_obj(head)
    parts.append(head)

    # BODY
    body = add_uvsphere("body", body_r, (0, 0, body_y),
                         scale=(1.0, 1.0, 0.90))
    assign_mat(body, mat_body); smooth_obj(body)
    parts.append(body)

    # BELLY PATCH
    belly = add_uvsphere("belly", body_r * 0.70, (0, body_r * 0.88, body_y),
                          scale=(0.75, 0.22, 0.70))
    assign_mat(belly, mat_belly); smooth_obj(belly)
    parts.append(belly)

    # LONG EARS – tall ellipsoid capsule shape
    ear_r_base = 0.065
    ear_height = 0.38
    ear_x      = head_r * 0.38
    ear_bottom = head_y + head_r * 0.55
    ear_top_z  = ear_bottom + ear_height * 0.5

    for side in (+1, -1):
        # Outer ear shell
        ear = add_uvsphere(f"ear_{side}", ear_r_base,
                            (side * ear_x, -0.01, ear_top_z),
                            scale=(1.0, 0.85, ear_height / ear_r_base * 0.5))
        assign_mat(ear, mat_body); smooth_obj(ear)
        parts.append(ear)

        # Inner pink stripe
        inner = add_uvsphere(f"inner_ear_{side}", ear_r_base * 0.60,
                              (side * ear_x, ear_r_base * 0.65, ear_top_z),
                              scale=(0.7, 0.25, ear_height / ear_r_base * 0.42))
        assign_mat(inner, mat_ear); smooth_obj(inner)
        parts.append(inner)

    # EYES – large oval, very low on face for kawaii look
    eye_r  = 0.048
    eye_x  = head_r * 0.36
    eye_z  = head_y + head_r * 0.02
    eye_fwd = head_r * 0.88
    for side in (+1, -1):
        eye = add_uvsphere(f"eye_{side}", eye_r,
                            (side * eye_x, eye_fwd, eye_z),
                            scale=(1.0, 0.4, 1.15))
        assign_mat(eye, mat_eye); smooth_obj(eye)
        parts.append(eye)

    # BLUSH CHEEKS
    for side in (+1, -1):
        cheek = add_uvsphere(f"cheek_{side}", 0.07,
                              (side * head_r * 0.58, head_r * 0.85, head_y - head_r * 0.12),
                              scale=(1.0, 0.18, 0.65))
        assign_mat(cheek, mat_cheek); smooth_obj(cheek)
        parts.append(cheek)

    # NOSE – pink heart-ish, tiny
    nose = add_uvsphere("nose", 0.030,
                         (0, head_r * 0.93, eye_z - head_r * 0.18),
                         scale=(1.3, 0.45, 0.85))
    assign_mat(nose, mat_nose); smooth_obj(nose)
    parts.append(nose)

    # ARMS
    arm_r   = 0.052
    arm_dep = 0.17
    arm_z   = body_y + body_r * 0.30
    arm_x   = body_r + arm_r * 0.5
    for side in (+1, -1):
        arm = add_cylinder(f"arm_{side}", arm_r, arm_dep,
                           (side * arm_x, 0, arm_z),
                           rotation=(0, side * math.radians(80), 0))
        assign_mat(arm, mat_body); smooth_obj(arm)
        parts.append(arm)

        paw = add_uvsphere(f"paw_{side}", arm_r * 1.3,
                            (side * (arm_x + arm_dep * 0.48), 0, arm_z),
                            scale=(1.0, 1.0, 0.88))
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

        foot = add_uvsphere(f"foot_{side}", leg_r * 1.35,
                             (side * leg_x, leg_r * 0.7, leg_z - leg_dep * 0.45),
                             scale=(1.1, 1.5, 0.72))
        assign_mat(foot, mat_body); smooth_obj(foot)
        parts.append(foot)

    # FLUFFY TAIL
    tail = add_uvsphere("tail", 0.09,
                          (0, -body_r * 0.85, body_y + body_r * 0.0),
                          scale=(1.0, 0.8, 1.0))
    assign_mat(tail, mat_belly); smooth_obj(tail)
    parts.append(tail)

    # JOIN
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    final = bpy.context.active_object
    final.name = "StuffieRabbit"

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
    print(f"[gen_rabbit_model] Exported → {filepath}")


if __name__ == "__main__":
    build_rabbit()
    export_glb(OUTPUT_PATH)
    print("Done.")
