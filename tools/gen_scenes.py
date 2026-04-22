#!/usr/bin/env python3
"""Generate all remaining .tscn scene files for the game."""
import os

BASE = "/home/p/PenelopeGame/godot"

def room_scene(name, script, room_label, extra_nodes=""):
    return f"""[gd_scene load_steps=3 format=3]

[ext_resource type="Script" path="res://scripts/3d/{script}.gd" id="1"]
[ext_resource type="Script" path="res://scripts/3d/player_controller.gd" id="2"]

[node name="{name}" type="Node3D"]
script = ExtResource("1")

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]

[node name="Lighting" type="Node3D" parent="."]
[node name="Sun" type="DirectionalLight3D" parent="Lighting"]
transform = Transform3D(0.866,-0.354,0.354,0,0.707,0.707,-0.5,-0.612,0.612,2,4,2)
light_energy = 1.2
shadow_enabled = true
[node name="AmbientFill" type="OmniLight3D" parent="Lighting"]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,2.5,0)
light_color = Color(0.95,0.88,0.75,1)
light_energy = 0.8
omni_range = 12.0

[node name="Room" type="Node3D" parent="."]
[node name="Floor" type="MeshInstance3D" parent="Room"]
[node name="FloorBody" type="StaticBody3D" parent="Room"]
[node name="FloorCol" type="CollisionShape3D" parent="Room/FloorBody"]
[node name="BackWall" type="MeshInstance3D" parent="Room"]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,2,-4)
[node name="LeftWall" type="MeshInstance3D" parent="Room"]
transform = Transform3D(0,0,1,0,1,0,-1,0,0,-4,2,0)
[node name="RightWall" type="MeshInstance3D" parent="Room"]
transform = Transform3D(0,0,1,0,1,0,-1,0,0,4,2,0)
[node name="Ceiling" type="MeshInstance3D" parent="Room"]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,4.05,0)

[node name="Props" type="Node3D" parent="."]
[node name="StuffieSpawn" type="Node3D" parent="."]
{extra_nodes}
[node name="Player" type="CharacterBody3D" parent="."]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,1,2.5)
script = ExtResource("2")
[node name="CameraArm" type="SpringArm3D" parent="Player"]
spring_length = 3.5
[node name="Camera3D" type="Camera3D" parent="Player/CameraArm"]
[node name="InteractRay" type="RayCast3D" parent="Player"]
target_position = Vector3(0,0,-5)
enabled = true

[node name="HUD" type="CanvasLayer" parent="."]
[node name="RoomLabel" type="Label" parent="HUD"]
text = "{room_label}"
anchors_preset = 5
anchor_left = 0.5
anchor_right = 0.5
offset_left = -100.0
offset_top = 10.0
offset_right = 100.0
offset_bottom = 40.0
horizontal_alignment = 1
[node name="BackBtn" type="Button" parent="HUD"]
anchors_preset = 7
anchor_left = 0.5
anchor_top = 1.0
anchor_right = 0.5
anchor_bottom = 1.0
offset_left = -60.0
offset_top = -110.0
offset_right = 60.0
offset_bottom = -75.0
text = "← Home"
"""

def minigame_scene(name, script, is_3d=True):
    node_type = "Node3D" if is_3d else "Control"
    return f"""[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/minigames/{script}.gd" id="1"]

[node name="{name}" type="{node_type}"]
script = ExtResource("1")

[node name="HUD" type="CanvasLayer" parent="."]
[node name="Timer" type="Label" parent="HUD"]
anchors_preset = 5
anchor_left = 0.5
anchor_right = 0.5
offset_left = -50.0
offset_top = 10.0
offset_right = 50.0
offset_bottom = 50.0
text = "30"
horizontal_alignment = 1
[node name="Score" type="Label" parent="HUD"]
offset_left = 10.0
offset_top = 10.0
offset_right = 200.0
offset_bottom = 50.0
text = "Score: 0"
[node name="ResultPanel" type="PanelContainer" parent="HUD"]
anchors_preset = 8
anchor_left = 0.25
anchor_top = 0.25
anchor_right = 0.75
anchor_bottom = 0.75
visible = false
[node name="ResultText" type="Label" parent="HUD/ResultPanel"]
anchors_preset = 15
horizontal_alignment = 1
vertical_alignment = 1
text = "Result"
"""

scenes = [
    ("workshop", "workshop", "Workshop",
     "[node name=\"Loom\" type=\"StaticBody3D\" parent=\"Props\"]\ntransform = Transform3D(1,0,0,0,1,0,0,0,1,-1,0,-2)\n"),
    ("garden", "garden", "Garden", ""),
    ("library", "library", "Library", ""),
    ("guest_room", "guest_room", "Guest Room", ""),
    ("attic", "attic", "Attic",
     "[node name=\"SewingKit\" type=\"Node3D\" parent=\"Props\"]\ntransform = Transform3D(1,0,0,0,1,0,0,0,1,0,0.5,-2)\nvisible = false\n"),
    ("tower", "tower", "Tower", ""),
]

for (scene_name, script_name, label, extra) in scenes:
    path = os.path.join(BASE, "scenes/cottage", f"{scene_name}.tscn")
    with open(path, "w") as f:
        f.write(room_scene(scene_name.replace("_"," ").title().replace(" ",""), script_name, label, extra))
    print(f"  Written: {path}")

# Minigame scenes
mg_scenes = [
    ("PatchTear3D", "patch_tear_3d", True),
    ("MatchPairsStuffie", "match_pairs_stuffie", False),
    ("YarnWeave", "yarn_weave", True),
    ("GardenHarvest", "garden_harvest", True),
    ("RescueRally", "rescue_rally", True),
]

os.makedirs(os.path.join(BASE, "scenes/minigames"), exist_ok=True)
for (scene_name, script_name, is_3d) in mg_scenes:
    path = os.path.join(BASE, "scenes/minigames", f"{script_name}.tscn")
    with open(path, "w") as f:
        content = minigame_scene(scene_name, script_name, is_3d)
        # Add extra nodes specific to each minigame
        if script_name == "patch_tear_3d":
            content += """
[node name="FabricWall" type="Node3D" parent="."]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,0,-3)
[node name="WallMesh" type="MeshInstance3D" parent="FabricWall"]
[node name="NeedleCursor" type="Node3D" parent="."]
[node name="HUD/SwatchBox" type="HBoxContainer" parent="HUD"]
anchors_preset = 7
anchor_left = 0.5
anchor_top = 1.0
anchor_right = 0.5
anchor_bottom = 1.0
offset_left = -100.0
offset_top = -80.0
offset_right = 100.0
offset_bottom = -10.0
[node name="CurrentSwatch" type="ColorRect" parent="HUD/SwatchBox"]
custom_minimum_size = Vector2(80,60)
[node name="NextSwatch" type="ColorRect" parent="HUD/SwatchBox"]
custom_minimum_size = Vector2(60,45)
color = Color(0.5,0.75,1,1)
"""
        elif script_name == "yarn_weave":
            content += """
[node name="HUD/Streak" type="Label" parent="HUD"]
offset_left = 10.0
offset_top = 50.0
offset_right = 200.0
offset_bottom = 80.0
text = "Streak: 0"
[node name="HUD/Feedback" type="Label" parent="HUD"]
anchors_preset = 5
anchor_left = 0.5
anchor_right = 0.5
offset_left = -100.0
offset_top = 50.0
offset_right = 100.0
offset_bottom = 80.0
horizontal_alignment = 1
[node name="ObstacleRoot" type="Node3D" parent="."]
[node name="StarRoot" type="Node3D" parent="."]
"""
        elif script_name == "rescue_rally":
            content += """
[node name="StuffieRunner" type="MeshInstance3D" parent="."]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,0.3,0)
[node name="ObstacleRoot" type="Node3D" parent="."]
[node name="StarRoot" type="Node3D" parent="."]
"""
        f.write(content)
    print(f"  Written: {path}")

# World map scene (already written, skip)

# Effects scenes
effects_dir = os.path.join(BASE, "scenes/effects")
os.makedirs(effects_dir, exist_ok=True)

heart_burst = """[gd_scene format=3]

[node name="HeartBurst3D" type="GPUParticles3D"]
emitting = false
amount = 12
lifetime = 0.8
one_shot = true
explosiveness = 0.9
"""

sparkle = """[gd_scene format=3]

[node name="Sparkle3D" type="GPUParticles3D"]
emitting = true
amount = 20
lifetime = 1.0
one_shot = true
explosiveness = 0.7
"""

stuffie_arrival = """[gd_scene load_steps=1 format=3]

[node name="StuffieArrival" type="Node3D"]
"""

for fname, content in [("heart_burst_3d.tscn", heart_burst),
                        ("sparkle_3d.tscn", sparkle),
                        ("stuffie_arrival.tscn", stuffie_arrival)]:
    with open(os.path.join(effects_dir, fname), "w") as f:
        f.write(content)
    print(f"  Written: {fname}")

# Characters dir
chars_dir = os.path.join(BASE, "scenes/characters")
os.makedirs(chars_dir, exist_ok=True)

stuffie_types = ["bear","rabbit","fox","cat","elephant","dragon","penguin","owl"]
for stype in stuffie_types:
    path = os.path.join(chars_dir, f"stuffie_{stype}.tscn")
    colors = {
        "bear":"Color(0.65,0.42,0.25,1)",
        "rabbit":"Color(0.95,0.90,0.85,1)",
        "fox":"Color(0.85,0.45,0.15,1)",
        "cat":"Color(0.55,0.55,0.60,1)",
        "elephant":"Color(0.60,0.60,0.70,1)",
        "dragon":"Color(0.35,0.65,0.55,1)",
        "penguin":"Color(0.15,0.15,0.20,1)",
        "owl":"Color(0.70,0.60,0.45,1)",
    }
    col = colors.get(stype, "Color(0.8,0.6,0.4,1)")
    model_path = f"res://models/char_stuffie_{stype}.glb"
    content = f"""[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/3d/stuffie_character.gd" id="1"]

[node name="Stuffie_{stype.capitalize()}" type="CharacterBody3D"]
script = ExtResource("1")

[node name="MeshInstance3D" type="MeshInstance3D" parent="."]
[node name="CollisionShape3D" type="CollisionShape3D" parent="."]
[node name="NavigationAgent3D" type="NavigationAgent3D" parent="."]
[node name="AnimationPlayer" type="AnimationPlayer" parent="."]
[node name="InteractionArea" type="Area3D" parent="."]
[node name="InteractShape" type="CollisionShape3D" parent="./InteractionArea"]
"""
    with open(path, "w") as f:
        f.write(content)
    print(f"  Written: stuffie_{stype}.tscn")

# Penelope 3D scene
penelope_scene = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://scripts/3d/penelope_3d.gd" id="1"]

[node name="Penelope" type="CharacterBody3D"]
script = ExtResource("1")

[node name="Mesh" type="MeshInstance3D" parent="."]
[node name="CollisionShape3D" type="CollisionShape3D" parent="."]
[node name="InteractionArea" type="Area3D" parent="."]
[node name="InteractShape" type="CollisionShape3D" parent="./InteractionArea"]
[node name="GoldenGlow" type="OmniLight3D" parent="."]
transform = Transform3D(1,0,0,0,1,0,0,0,1,0,0.3,0)
light_color = Color(1.0,0.88,0.25,1)
light_energy = 1.2
omni_range = 2.0
[node name="Sparkles" type="GPUParticles3D" parent="."]
emitting = false
amount = 24
"""
with open(os.path.join(chars_dir, "penelope.tscn"), "w") as f:
    f.write(penelope_scene)
print("  Written: penelope.tscn")

print("\nAll scenes generated successfully.")
