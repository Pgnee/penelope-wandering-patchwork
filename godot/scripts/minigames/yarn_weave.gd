extends Node3D

## Minigame: Yarn Weave — Rhythm / Pattern Game
## A loom appears in the workshop. Colored threads approach on 4 lanes.
## Hit the correct key or click the lane to weave them in — miss and the
## thread falls. More complex patterns = better material yield.

const LANE_COUNT := 4
const TRACK_LENGTH := 8.0   # units of depth
const HIT_ZONE_Z   := 0.5   # z-position of the hit zone
const APPROACH_SPEED := 3.5
const HIT_WINDOW   := 0.35   # seconds of acceptable hit margin
const GAME_DURATION := 40.0

const LANE_COLORS := [
	Color(1.0, 0.45, 0.60),   # Pink — cotton
	Color(0.5, 0.75, 1.0),    # Blue — yarn
	Color(0.7, 1.0, 0.5),     # Green — button
	Color(1.0, 0.85, 0.3),    # Yellow — glitter
]

const LANE_KEYS  := [KEY_A, KEY_S, KEY_K, KEY_L]

const LANE_MATERIAL_REWARD := [
	GameState.MATERIAL_COTTON,
	GameState.MATERIAL_YARN,
	GameState.MATERIAL_BUTTON,
	GameState.MATERIAL_GLITTER,
]

@onready var _camera: Camera3D = $Camera3D
@onready var _timer_label: Label  = $HUD/Timer
@onready var _score_label: Label  = $HUD/Score
@onready var _streak_label: Label = $HUD/Streak
@onready var _feedback_label: Label = $HUD/Feedback
@onready var _result_panel: Control = $HUD/ResultPanel
@onready var _result_text: Label = $HUD/ResultPanel/ResultText
@onready var _lane_nodes: Array = []
@onready var _hit_zone_nodes: Array = []

var _time_left: float = GAME_DURATION
var _active_threads: Array = []   # {lane, node, progress, hit}
var _spawn_timer: float = 0.8
var _score: int = 0
var _streak: int = 0
var _max_streak: int = 0
var _missed: int = 0
var _hit_materials: Dictionary = {}
var _game_over: bool = false
var _pattern_complexity: int = 1


func _ready() -> void:
	_result_panel.visible = false
	_setup_lanes()
	for mat in LANE_MATERIAL_REWARD:
		_hit_materials[mat] = 0


func _setup_lanes() -> void:
	for i in range(LANE_COUNT):
		var lane_node := Node3D.new()
		lane_node.position = Vector3(i * 0.6 - 0.9, 0.0, 0.0)
		add_child(lane_node)
		_lane_nodes.append(lane_node)

		# Hit zone visual
		var hz: MeshInstance3D = MeshInstance3D.new()
		var box_mesh := BoxMesh.new()
		box_mesh.size = Vector3(0.5, 0.05, 0.15)
		hz.mesh = box_mesh
		var mat := StandardMaterial3D.new()
		mat.albedo_color = LANE_COLORS[i]
		mat.emission_enabled = true
		mat.emission = LANE_COLORS[i]
		mat.emission_energy_multiplier = 0.4
		hz.material_override = mat
		hz.position = Vector3(0, 0, HIT_ZONE_Z)
		add_child(hz)
		_hit_zone_nodes.append(hz)


func _process(delta: float) -> void:
	if _game_over:
		return

	_time_left -= delta
	_timer_label.text = "%.0f" % maxf(0.0, _time_left)

	if _time_left <= 0.0:
		_end_game()
		return

	# Update complexity
	var progress := 1.0 - (_time_left / GAME_DURATION)
	_pattern_complexity = 1 + int(progress * 3.0)

	# Spawn threads
	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		_spawn_thread()
		_spawn_timer = lerpf(0.8, 0.35, progress)

	# Move threads
	for td in _active_threads.duplicate():
		td["node"].position.z += APPROACH_SPEED * delta
		if td["node"].position.z > TRACK_LENGTH:
			if not td["hit"]:
				_register_miss(td["lane"])
			_active_threads.erase(td)
			td["node"].queue_free()


func _spawn_thread() -> void:
	# Spawn 1-N threads per spawn based on complexity
	var count := mini(_pattern_complexity, LANE_COUNT)
	var lanes := range(LANE_COUNT)
	(lanes as Array).shuffle()
	for i in range(count):
		var lane: int = lanes[i]
		var mesh_inst := MeshInstance3D.new()
		var box_mesh := BoxMesh.new()
		box_mesh.size = Vector3(0.45, 0.06, 0.25)
		mesh_inst.mesh = box_mesh
		var mat := StandardMaterial3D.new()
		mat.albedo_color = LANE_COLORS[lane]
		mat.emission_enabled = true
		mat.emission = LANE_COLORS[lane]
		mat.emission_energy_multiplier = 0.8
		mesh_inst.material_override = mat
		mesh_inst.position = _lane_nodes[lane].position + Vector3(0, 0, -TRACK_LENGTH)
		add_child(mesh_inst)
		_active_threads.append({"lane": lane, "node": mesh_inst, "hit": false})


func _input(event: InputEvent) -> void:
	if _game_over:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		for i in range(LANE_KEYS.size()):
			if event.keycode == LANE_KEYS[i]:
				_try_hit_lane(i)
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var clicked_lane := _get_clicked_lane(event.position)
		if clicked_lane >= 0:
			_try_hit_lane(clicked_lane)


func _get_clicked_lane(screen_pos: Vector2) -> int:
	if _camera == null:
		return -1

	var best_lane := -1
	var best_dist := INF
	for lane in range(_lane_nodes.size()):
		var hit_zone_screen: Vector2 = _camera.unproject_position(_hit_zone_nodes[lane].global_position)
		var lane_dist := absf(screen_pos.x - hit_zone_screen.x)
		if lane_dist < best_dist:
			best_dist = lane_dist
			best_lane = lane

	# Ignore clicks that are clearly away from the loom lanes.
	return best_lane if best_dist <= 110.0 else -1


func _try_hit_lane(lane: int) -> void:
	# Find closest thread in lane near hit zone
	var best_dist := 999.0
	var best_thread: Dictionary = {}
	for td in _active_threads:
		if td["lane"] == lane and not td["hit"]:
			var dist := absf(td["node"].position.z - HIT_ZONE_Z)
			if dist < best_dist:
				best_dist = dist
				best_thread = td
	if best_thread.is_empty():
		_flash_hit_zone(lane, false)
		return
	if best_dist <= HIT_WINDOW * APPROACH_SPEED:
		_register_hit(best_thread)
	else:
		_flash_hit_zone(lane, false)


func _register_hit(td: Dictionary) -> void:
	td["hit"] = true
	_score += 10
	_streak += 1
	_max_streak = maxi(_max_streak, _streak)
	var mat_type: String = LANE_MATERIAL_REWARD[td["lane"]]
	_hit_materials[mat_type] = int(_hit_materials.get(mat_type, 0)) + 1
	_flash_hit_zone(td["lane"], true)
	_update_labels()
	# Scale bounce on hit zone
	var hz: Node3D = _hit_zone_nodes[td["lane"]]
	var tween := create_tween()
	tween.tween_property(hz, "scale", Vector3(1.0, 2.5, 1.0), 0.06)
	tween.tween_property(hz, "scale", Vector3.ONE, 0.12)
	SoundFx.play("weave_hit")


func _register_miss(lane: int) -> void:
	_missed += 1
	_streak = 0
	_flash_hit_zone(lane, false)
	_update_labels()
	SoundFx.play("weave_miss")


func _flash_hit_zone(lane: int, success: bool) -> void:
	var hz: Node3D = _hit_zone_nodes[lane]
	var flash_col: Color = LANE_COLORS[lane] * 1.8 if success else Color(1.0, 0.3, 0.3)
	var tween := create_tween()
	tween.tween_property(hz, "material_override:emission_energy_multiplier", 2.0, 0.05)
	tween.tween_property(hz, "material_override:emission_energy_multiplier", 0.4, 0.2)


func _update_labels() -> void:
	_score_label.text = "Score: %d" % _score
	_streak_label.text = "Streak: %d" % _streak
	var msg := ""
	if _streak >= 10:
		msg = "MASTERWORK!"
	elif _streak >= 5:
		msg = "Beautiful!"
	elif _streak >= 3:
		msg = "Flowing!"
	_feedback_label.text = msg


func _end_game() -> void:
	_game_over = true
	var coins := int(_score * 0.5)
	GameState.earn_currency(coins)
	GameState.add_mood(6.0)
	GameState.record_minigame_played()
	# Award materials based on hits
	for mat_type in _hit_materials.keys():
		var amt: int = _hit_materials[mat_type] / 3
		if amt > 0:
			GameState.add_material(mat_type, amt)
	GameState.save_game()
	_result_panel.visible = true
	var mat_summary := ""
	for mat_type in _hit_materials.keys():
		var amt: int = int(_hit_materials[mat_type]) / 3
		if amt > 0:
			mat_summary += "\n+%d %s" % [amt, mat_type]
	_result_text.text = "Score: %d\nMax Streak: %d\n+%d coins%s" % [_score, _max_streak, coins, mat_summary]
	SoundFx.play("ui_success")
	await get_tree().create_timer(3.5).timeout
	get_tree().change_scene_to_file("res://scenes/cottage/workshop.tscn")
