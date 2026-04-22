extends Node3D

## Minigame: Patch the Tear (3D)
## First-person view looking at a fabric wall. Tears appear as 3D rips in the cloth.
## Player aims with mouse and clicks to patch with the correct colored swatch.
## Color-matching mechanic: a current swatch color shown bottom-center — only patch
## tears that match it. Difficulty ramps by increasing spawn rate and tear count.

const GAME_DURATION  := 30.0
const TEAR_LIFETIME  := 3.0
const MAX_TEARS      := 12
const SPAWN_INTERVAL_START := 1.4
const SPAWN_INTERVAL_MIN   := 0.55

const PATCH_COLORS := [
	Color(1.0, 0.45, 0.60),  # Pink
	Color(0.5, 0.75, 1.0),   # Blue
	Color(0.7, 1.0, 0.5),    # Green
	Color(1.0, 0.85, 0.3),   # Yellow
	Color(0.85, 0.5, 1.0),   # Purple
]

@onready var _timer_label: Label   = $HUD/TimerLabel
@onready var _score_label: Label   = $HUD/ScoreLabel
@onready var _swatch_rect: ColorRect = $HUD/SwatchBox/CurrentSwatch
@onready var _next_swatch: ColorRect = $HUD/SwatchBox/NextSwatch
@onready var _result_panel: Control = $HUD/ResultPanel
@onready var _result_label: Label   = $HUD/ResultPanel/ResultText
@onready var _wall: Node3D = $FabricWall
@onready var _needle_cursor: Node3D = $NeedleCursor

var _time_left: float = GAME_DURATION
var _score: int = 0
var _spawn_timer: float = SPAWN_INTERVAL_START
var _current_color: Color = PATCH_COLORS[0]
var _next_color: Color = PATCH_COLORS[1]
var _active_tears: Array = []
var _game_over: bool = false
var _color_queue: Array = []


func _ready() -> void:
	_result_panel.visible = false
	_gen_color_queue()
	_current_color = _color_queue.pop_front()
	_next_color = _color_queue.pop_front()
	_swatch_rect.color = _current_color
	_next_swatch.color = _next_color
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _process(delta: float) -> void:
	if _game_over:
		return

	_time_left -= delta
	_timer_label.text = "%.0f" % maxf(0.0, _time_left)

	if _time_left <= 0.0:
		_end_game()
		return

	# Spawn tears
	_spawn_timer -= delta
	if _spawn_timer <= 0.0 and _active_tears.size() < MAX_TEARS:
		_spawn_tear()
		var progress := 1.0 - (_time_left / GAME_DURATION)
		_spawn_timer = lerpf(SPAWN_INTERVAL_START, SPAWN_INTERVAL_MIN, progress)

	# Age tears
	for tear_data in _active_tears.duplicate():
		tear_data["lifetime"] -= delta
		if tear_data["lifetime"] <= 0.0:
			_remove_tear(tear_data, false)

	# Cursor follows mouse in 3D (billboard effect on needle)
	_update_needle_cursor()


func _input(event: InputEvent) -> void:
	if _game_over:
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_try_patch()


func _spawn_tear() -> void:
	var col: Color = PATCH_COLORS[randi() % PATCH_COLORS.size()]
	var tear_scene_path := "res://scenes/minigames/tear_hole_3d.tscn"
	var tear_node: Node3D

	if ResourceLoader.exists(tear_scene_path):
		tear_node = load(tear_scene_path).instantiate()
	else:
		tear_node = _create_tear_node(col)

	_wall.add_child(tear_node)
	# Random position on wall face
	tear_node.position = Vector3(
		randf_range(-1.8, 1.8),
		randf_range(-0.8, 0.8),
		0.01
	)
	if tear_node.has_method("set_color"):
		tear_node.set_color(col)

	var tear_data := {"node": tear_node, "color": col, "lifetime": TEAR_LIFETIME}
	_active_tears.append(tear_data)

	# Scale-in animation
	tear_node.scale = Vector3.ZERO
	var tween := create_tween()
	tween.tween_property(tear_node, "scale", Vector3.ONE, 0.25).set_ease(Tween.EASE_OUT)


func _create_tear_node(col: Color) -> Node3D:
	var root := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 0.08
	mesh.height = 0.16
	root.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.emission_enabled = true
	mat.emission = col
	mat.emission_energy_multiplier = 0.6
	root.material_override = mat
	# Collision
	var area := Area3D.new()
	var col_shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.12
	col_shape.shape = sphere
	area.add_child(col_shape)
	root.add_child(area)
	root.set_meta("area", area)
	root.set_meta("tear_color", col)
	return root


func _try_patch() -> void:
	## Raycast from camera center to find the closest matching tear
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var space_state := get_world_3d().direct_space_state
	var from := camera.global_position
	var to   := from + (-camera.global_transform.basis.z * 10.0)
	var params := PhysicsRayQueryParameters3D.create(from, to)
	var result := space_state.intersect_ray(params)

	if result.is_empty():
		return

	for tear_data in _active_tears.duplicate():
		var node: Node3D = tear_data["node"]
		var area: Area3D = node.get_meta("area", null) if node.has_meta("area") else null
		if area == null:
			continue
		if result.get("collider") == area or result.get("collider_id") == area.get_instance_id():
			var tear_col: Color = tear_data["color"]
			if _colors_match(tear_col, _current_color):
				_remove_tear(tear_data, true)
			else:
				# Wrong color — flash red
				_flash_wrong()
			return


func _colors_match(a: Color, b: Color) -> bool:
	return a.is_equal_approx(b)


func _remove_tear(tear_data: Dictionary, patched: bool) -> void:
	if not tear_data in _active_tears:
		return
	_active_tears.erase(tear_data)
	var node: Node3D = tear_data["node"]
	if patched:
		_score += 1
		_score_label.text = "Patched: %d" % _score
		SoundFx.play("patch_success")
		# Advance color queue
		_current_color = _next_color
		if _color_queue.is_empty():
			_gen_color_queue()
		_next_color = _color_queue.pop_front()
		_swatch_rect.color = _current_color
		_next_swatch.color = _next_color
		# Burst particles
		var tween := create_tween()
		tween.tween_property(node, "scale", Vector3(1.5, 1.5, 1.5), 0.08)
		tween.tween_callback(node.queue_free)
	else:
		# Fade out
		var tween := create_tween()
		tween.tween_property(node, "scale", Vector3.ZERO, 0.2)
		tween.tween_callback(node.queue_free)


func _flash_wrong() -> void:
	SoundFx.play("patch_wrong")
	var tween := create_tween()
	tween.tween_property(_swatch_rect, "modulate", Color(1.0, 0.3, 0.3), 0.08)
	tween.tween_property(_swatch_rect, "modulate", Color.WHITE, 0.15)


func _update_needle_cursor() -> void:
	if _needle_cursor == null:
		return
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var viewport_center := get_viewport().get_visible_rect().size / 2.0
	var ray_origin := camera.project_ray_origin(viewport_center)
	var ray_dir := camera.project_ray_normal(viewport_center)
	_needle_cursor.global_position = ray_origin + ray_dir * 3.0
	_needle_cursor.look_at(camera.global_position, Vector3.UP)


func _gen_color_queue() -> void:
	_color_queue.clear()
	var pool := PATCH_COLORS.duplicate()
	pool.shuffle()
	_color_queue = pool


func _end_game() -> void:
	_game_over = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	# Award
	var coins := int(_score * 5 * GameState.get_patch_coin_multiplier())
	GameState.earn_currency(coins)
	GameState.add_mood(5.0)
	GameState.record_minigame_played()
	GameState.save_game()
	# Show result
	_result_panel.visible = true
	_result_label.text = "Patched: %d\n+%d coins!" % [_score, coins]
	SoundFx.play("ui_success")
	await get_tree().create_timer(3.0).timeout
	get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")
