extends Node

## Manages live stuffie scene instances in the current room.
## Spawns, despawns, and routes interactions to stuffie nodes.

signal stuffie_spawned(stuffie_id: String, node: Node)
signal stuffie_interaction_requested(stuffie_id: String, interaction: String)

## Packed scenes for each stuffie type — all 20 types covered
const STUFFIE_SCENES := {
	"bear":     "res://scenes/characters/stuffie_bear.tscn",
	"rabbit":   "res://scenes/characters/stuffie_rabbit.tscn",
	"fox":      "res://scenes/characters/stuffie_fox.tscn",
	"cat":      "res://scenes/characters/stuffie_cat.tscn",
	"elephant": "res://scenes/characters/stuffie_elephant.tscn",
	"dragon":   "res://scenes/characters/stuffie_dragon.tscn",
	"penguin":  "res://scenes/characters/stuffie_penguin.tscn",
	"owl":      "res://scenes/characters/stuffie_owl.tscn",
	"deer":     "res://scenes/characters/stuffie_deer.tscn",
	"wolf":     "res://scenes/characters/stuffie_wolf.tscn",
	"hamster":  "res://scenes/characters/stuffie_hamster.tscn",
	"frog":     "res://scenes/characters/stuffie_frog.tscn",
	"hedgehog": "res://scenes/characters/stuffie_hedgehog.tscn",
	"raccoon":  "res://scenes/characters/stuffie_raccoon.tscn",
	"squirrel": "res://scenes/characters/stuffie_squirrel.tscn",
	"lamb":     "res://scenes/characters/stuffie_lamb.tscn",
	"parrot":   "res://scenes/characters/stuffie_parrot.tscn",
	"swan":     "res://scenes/characters/stuffie_swan.tscn",
	"mouse":    "res://scenes/characters/stuffie_mouse.tscn",
	"turtle":   "res://scenes/characters/stuffie_turtle.tscn",
}

## Currently live stuffie nodes keyed by stuffie_id
var _live_stuffies: Dictionary = {}
## Parent node to spawn stuffies into (set by room scenes)
var spawn_parent: Node3D = null

func _ready() -> void:
	GameState.stuffie_added.connect(_on_stuffie_added)


func set_spawn_parent(parent: Node3D) -> void:
	spawn_parent = parent


func spawn_all_home_stuffies() -> void:
	for sid in GameState.stuffie_roster.keys():
		var s: Dictionary = GameState.stuffie_roster[sid]
		if not s.get("on_expedition", false):
			_spawn_stuffie(sid)


func despawn_all() -> void:
	for sid in _live_stuffies.keys():
		if _live_stuffies[sid] != null and is_instance_valid(_live_stuffies[sid]):
			_live_stuffies[sid].queue_free()
	_live_stuffies.clear()


func _spawn_stuffie(stuffie_id: String) -> void:
	if _live_stuffies.has(stuffie_id):
		return
	if spawn_parent == null:
		return
	var s: Dictionary = GameState.stuffie_roster.get(stuffie_id, {})
	if s.is_empty():
		return
	var stype: String = s.get("type", "bear")
	var scene_path: String = STUFFIE_SCENES.get(stype, STUFFIE_SCENES["bear"])

	var packed: PackedScene
	if ResourceLoader.exists(scene_path):
		packed = load(scene_path)
	else:
		# Fallback: create a simple capsule stuffie
		packed = _create_fallback_stuffie_scene()

	if packed == null:
		return
	var node := packed.instantiate()
	node.name = "Stuffie_" + stuffie_id
	spawn_parent.add_child(node)

	# Set random spawn position — y=1.0 so they drop cleanly onto the floor
	# Spread across the room (walls at ±4) while staying clear of furniture zones
	var spawn_pos := Vector3(randf_range(-3.0, 3.0), 1.0, randf_range(-2.5, 2.0))
	node.global_position = spawn_pos

	# Initialize stuffie script if present
	if node.has_method("init_stuffie"):
		node.init_stuffie(stuffie_id, s)

	_live_stuffies[stuffie_id] = node
	stuffie_spawned.emit(stuffie_id, node)


func _create_fallback_stuffie_scene() -> PackedScene:
	## Creates a minimal in-memory stuffie scene when the real scene doesn't exist yet
	var scene := PackedScene.new()
	var root := CharacterBody3D.new()
	root.name = "StuffieFallback"

	var mesh_inst := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.18
	cap.height = 0.45
	mesh_inst.mesh = cap
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.8, 0.6, 0.4)
	mat.roughness = 0.9
	mesh_inst.material_override = mat
	root.add_child(mesh_inst)

	var col := CollisionShape3D.new()
	var col_shape := CapsuleShape3D.new()
	col_shape.radius = 0.18
	col_shape.height = 0.45
	col.shape = col_shape
	root.add_child(col)

	var script := load("res://scripts/3d/stuffie_character.gd") if ResourceLoader.exists("res://scripts/3d/stuffie_character.gd") else null
	if script:
		root.set_script(script)

	scene.pack(root)
	return scene


func get_live_stuffie(stuffie_id: String) -> Node:
	return _live_stuffies.get(stuffie_id, null)


func handle_stuffie_clicked(stuffie_id: String) -> void:
	stuffie_interaction_requested.emit(stuffie_id, "pet")
	GameState.pet_stuffie(stuffie_id)


func _on_stuffie_added(stuffie_id: String) -> void:
	if spawn_parent != null and not _live_stuffies.has(stuffie_id):
		_spawn_stuffie(stuffie_id)
