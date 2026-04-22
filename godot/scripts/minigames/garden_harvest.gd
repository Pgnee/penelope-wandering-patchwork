extends Node3D

## Minigame: Garden Harvest — Gentle Exploration
## Walk through the 3D garden and collect materials growing as plants.
## Some are visible, some are hidden under leaves. Generous timer. Cozy music.

const HARVEST_DURATION := 60.0
const PLANT_COUNT := 15

@onready var _timer_label: Label = $HUD/Timer
@onready var _collected_label: Label = $HUD/Collected
@onready var _result_panel: Control = $HUD/ResultPanel
@onready var _result_text: Label = $HUD/ResultPanel/ResultText
@onready var _done_btn: Button = $HUD/DoneBtn
@onready var _garden_root: Node3D = $GardenRoot

var _plants: Array = []
var _time_left: float = HARVEST_DURATION
var _collected: Dictionary = {}
var _game_over: bool = false
var _total_collected: int = 0

const PLANT_DEFS := [
	{"material": GameState.MATERIAL_COTTON,  "amount": 2, "color": Color(1.0, 1.0, 0.95), "size": 0.18, "hidden": false},
	{"material": GameState.MATERIAL_COTTON,  "amount": 1, "color": Color(0.95, 0.98, 1.0), "size": 0.14, "hidden": true},
	{"material": GameState.MATERIAL_YARN,    "amount": 2, "color": Color(0.7, 0.5, 1.0),  "size": 0.20, "hidden": false},
	{"material": GameState.MATERIAL_YARN,    "amount": 1, "color": Color(0.5, 0.75, 1.0), "size": 0.12, "hidden": true},
	{"material": GameState.MATERIAL_BUTTON,  "amount": 3, "color": Color(1.0, 0.7, 0.3),  "size": 0.10, "hidden": false},
	{"material": GameState.MATERIAL_BUTTON,  "amount": 2, "color": Color(0.9, 0.4, 0.6),  "size": 0.10, "hidden": true},
	{"material": GameState.MATERIAL_GLITTER, "amount": 1, "color": Color(1.0, 0.9, 0.3),  "size": 0.16, "hidden": false},
]


func _ready() -> void:
	_result_panel.visible = false
	_done_btn.pressed.connect(_finish_early)
	_spawn_plants()
	SoundFx.play_music("garden_ambient")


func _spawn_plants() -> void:
	for i in range(PLANT_COUNT):
		var def: Dictionary = PLANT_DEFS[i % PLANT_DEFS.size()].duplicate()
		# Random position in garden
		var pos := Vector3(randf_range(-4.0, 4.0), 0.0, randf_range(-4.0, 4.0))

		var plant := _create_plant_node(def)
		plant.position = pos
		_garden_root.add_child(plant)

		if def.get("hidden", false):
			# Hidden under a leaf — cover with a flat plane
			var cover := MeshInstance3D.new()
			var quad := QuadMesh.new()
			quad.size = Vector2(0.35, 0.35)
			cover.mesh = quad
			var mat := StandardMaterial3D.new()
			mat.albedo_color = Color(0.4, 0.75, 0.35)
			mat.roughness = 0.9
			cover.material_override = mat
			cover.rotation_degrees.x = -90.0
			cover.position = pos + Vector3(0, 0.02, 0)
			_garden_root.add_child(cover)
			plant.set_meta("cover", cover)

		_plants.append({"node": plant, "def": def, "collected": false})


func _create_plant_node(def: Dictionary) -> Node3D:
	var area := Area3D.new()
	area.name = "Plant"

	var mesh_inst := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	var sz: float = def.get("size", 0.15)
	sphere.radius = sz
	sphere.height = sz * 2.0
	mesh_inst.mesh = sphere
	var mat := StandardMaterial3D.new()
	mat.albedo_color = def["color"]
	mat.emission_enabled = true
	mat.emission = def["color"] * 0.5
	mat.emission_energy_multiplier = 0.5
	mesh_inst.material_override = mat
	area.add_child(mesh_inst)

	var col_shape := CollisionShape3D.new()
	var sphere_shape := SphereShape3D.new()
	sphere_shape.radius = sz * 1.5
	col_shape.shape = sphere_shape
	area.add_child(col_shape)

	area.input_event.connect(func(cam, ev, pos, norm, si): _on_plant_clicked(area, ev))
	return area


func _on_plant_clicked(plant_area: Area3D, event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		return
	for plant_data in _plants:
		if plant_data["node"] == plant_area and not plant_data["collected"]:
			_harvest_plant(plant_data)
			return


func _harvest_plant(plant_data: Dictionary) -> void:
	plant_data["collected"] = true
	var def: Dictionary = plant_data["def"]
	var mat_type: String = def["material"]
	var amount: int = def["amount"]

	if not _collected.has(mat_type):
		_collected[mat_type] = 0
	_collected[mat_type] += amount
	_total_collected += amount

	# Remove cover if hidden
	var cover = plant_data["node"].get_meta("cover") if plant_data["node"].has_meta("cover") else null
	if cover and is_instance_valid(cover):
		cover.queue_free()

	# Collect animation
	var node: Node3D = plant_data["node"]
	var tween := create_tween()
	tween.tween_property(node, "scale", Vector3(1.4, 1.4, 1.4), 0.1)
	tween.tween_property(node, "scale", Vector3.ZERO, 0.25)
	tween.tween_callback(node.queue_free)

	SoundFx.play("harvest")
	_update_collected_label()


func _update_collected_label() -> void:
	var parts := []
	for mat_type in _collected.keys():
		parts.append("%s×%d" % [mat_type, _collected[mat_type]])
	_collected_label.text = "Collected: " + ", ".join(parts)


func _process(delta: float) -> void:
	if _game_over:
		return
	_time_left -= delta
	_timer_label.text = "%.0f" % maxf(0.0, _time_left)
	if _time_left <= 0.0:
		_finish()


func _finish_early() -> void:
	_finish()


func _finish() -> void:
	if _game_over:
		return
	_game_over = true
	# Award collected materials
	for mat_type in _collected.keys():
		GameState.add_material(mat_type, _collected[mat_type])
	var coins := _total_collected * 3
	GameState.earn_currency(coins)
	GameState.add_mood(5.0)
	GameState.record_minigame_played()
	GameState.save_game()
	_result_panel.visible = true
	var parts := []
	for mat_type in _collected.keys():
		parts.append("+%d %s" % [_collected[mat_type], mat_type])
	_result_text.text = "Harvest complete!\n%s\n+%d coins" % ["\n".join(parts), coins]
	SoundFx.play("ui_success")
	await get_tree().create_timer(3.0).timeout
	get_tree().change_scene_to_file("res://scenes/cottage/garden.tscn")
