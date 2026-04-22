"""
Render turntable validation images for authored Hozy collections.

Purpose:
  Use the RTX 5090 for fast validation renders so low-quality geometry is rejected
  before it reaches the game.

Run:
  blender --background your_scene.blend --python /home/p/PenelopeGame/tools/render_hozy_turntables.py

This script renders a few still angles for each collection whose name starts with
`HOZY_`.
"""

import math
import os
import bpy
from mathutils import Vector


OUT_DIR = "/home/p/PenelopeGame/tmp/hozy_turntables"
os.makedirs(OUT_DIR, exist_ok=True)


def configure_cycles():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 128
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.render.resolution_x = 2048
    scene.render.resolution_y = 2048
    scene.render.image_settings.file_format = "PNG"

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
    scene.cycles.device = "GPU"


def ensure_camera():
    cam = bpy.data.objects.get("HozyTurntableCamera")
    if cam:
        return cam
    bpy.ops.object.camera_add(location=(3.4, -3.4, 2.2), rotation=(math.radians(70), 0.0, math.radians(45)))
    cam = bpy.context.active_object
    cam.name = "HozyTurntableCamera"
    bpy.context.scene.camera = cam
    return cam


def ensure_light():
    light = bpy.data.objects.get("HozyTurntableKey")
    if light:
        return light
    bpy.ops.object.light_add(type="AREA", location=(2.6, -2.4, 3.5))
    light = bpy.context.active_object
    light.name = "HozyTurntableKey"
    light.data.energy = 3500
    return light


def collection_center(collection):
    meshes = [obj for obj in collection.all_objects if obj.type == "MESH"]
    if not meshes:
        return (0.0, 0.0, 0.0)
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for obj in meshes:
        for corner in obj.bound_box:
            world = obj.matrix_world @ Vector(corner)
            for i in range(3):
                mins[i] = min(mins[i], world[i])
                maxs[i] = max(maxs[i], world[i])
    return tuple((mins[i] + maxs[i]) * 0.5 for i in range(3))


def render_collection(collection):
    center = collection_center(collection)
    cam = ensure_camera()
    cam.location = (center[0] + 3.4, center[1] - 3.4, center[2] + 2.2)
    bpy.context.scene.camera = cam

    target = bpy.data.objects.get("HozyTurntableTarget")
    if not target:
        target = bpy.data.objects.new("HozyTurntableTarget", None)
        bpy.context.collection.objects.link(target)
    target.location = center
    constraint = cam.constraints.get("Track To") or cam.constraints.new(type="TRACK_TO")
    constraint.target = target
    constraint.track_axis = "TRACK_NEGATIVE_Z"
    constraint.up_axis = "UP_Y"

    path = os.path.join(OUT_DIR, f"{collection.name}.png")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered {path}")


def main():
    configure_cycles()
    ensure_camera()
    ensure_light()
    for collection in bpy.data.collections:
        if collection.name.startswith("HOZY_"):
            render_collection(collection)


if __name__ == "__main__":
    main()
