extends Node3D

## Minigame: Rescue Rally — Expedition Assist Runner
## An endless-runner-style game that boosts an active expedition mid-run.
## A stuffie runs through a zone environment. Dodge obstacles, collect stars.
## Completion adds up to +10% success to the linked expedition.

const TRACK_SPEED_BASE := 5.0
const TRACK_SPEED_MAX  := 12.0
const TRACK_WIDTH      := 3.0
const LANE_POSITIONS   := [-1.0, 0.0, 1.0]   # left, center, right
const GAME_DURATION    := 20.0
const OBSTACLE_SPAWN_INTERVAL := 1.2

@onready var _stuffie_mesh: MeshInstance3D = $StuffieRunner
@onready var _obstacle_spawn_root: Node3D = $ObstacleRoot
@onready var _star_root: Node3D = $StarRoot
@onready var _timer_label: Label = $HUD/Timer
@onready var _score_label: Label = $HUD/Score
@onready var _result_panel: Control = $HUD/ResultPanel
@onready var _result_text: Label = $HUD/ResultPanel/ResultText

var _current_lane: int = 1   # 0=left, 1=center, 2=right
var _target_lane: int = 1
var _time_left: float = GAME_DURATION
var _score: int = 0
var _obstacles: Array = []
var _stars: Array = []
var _obstacle_timer: float = OBSTACLE_SPAWN_INTERVAL
var _star_timer: float = 0.6
var _game_over: bool = false
var _linked_expedition_id: String = ""
var _stuffie_pos: float = LANE_POSITIONS[1]
var _alive: bool = true

# Currently active expedition to boost (set before launching scene)
static var target_expedition_id: String = ""


func _ready() -> void:
	_result_panel.visible = false
	_linked_expedition_id = target_expedition_id
	_setup_stuffie()
	SoundFx.play_music("minigame_rally")


func _setup_stuffie() -> void:
	if _stuffie_mesh == null:
		_stuffie_mesh = MeshInstance3D.new()
		var cap := CapsuleMesh.new()
		cap.radius = 0.18
		cap.height = 0.4
		_stuffie_mesh.mesh = cap
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.65, 0.42, 0.25)
		mat.roughness = 0.9
		_stuffie_mesh.material_override = mat
		add_child(_stuffie_mesh)
	_stuffie_mesh.position = Vector3(LANE_POSITIONS[_current_lane], 0.3, 0.0)


func _input(event: InputEvent) -> void:
	if _game_over or not _alive:
		return
	if event is InputEventKey and event.pressed:
		match event.keycode:
			KEY_LEFT, KEY_A:
				_target_lane = maxi(0, _current_lane - 1)
			KEY_RIGHT, KEY_D:
				_target_lane = mini(2, _current_lane + 1)
			KEY_UP, KEY_W:
				_jump()
	elif event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_LEFT:
				_target_lane = maxi(0, _current_lane - 1)
			MOUSE_BUTTON_RIGHT:
				_target_lane = mini(2, _current_lane + 1)


func _process(delta: float) -> void:
	if _game_over:
		return

	_time_left -= delta
	_timer_label.text = "%.0f" % maxf(0.0, _time_left)

	if _time_left <= 0.0 and _alive:
		_end_game()
		return

	if not _alive:
		return

	var progress := 1.0 - (_time_left / GAME_DURATION)
	var speed := lerpf(TRACK_SPEED_BASE, TRACK_SPEED_MAX, progress)

	# Lane lerp
	_current_lane = _target_lane
	var tx: float = LANE_POSITIONS[_current_lane]
	_stuffie_pos = lerpf(_stuffie_pos, tx, delta * 10.0)
	_stuffie_mesh.position.x = _stuffie_pos

	# Bob animation
	_stuffie_mesh.position.y = 0.3 + sin(Time.get_ticks_msec() * 0.01) * 0.04

	# Spawn obstacles
	_obstacle_timer -= delta
	if _obstacle_timer <= 0.0:
		_spawn_obstacle()
		_obstacle_timer = lerpf(OBSTACLE_SPAWN_INTERVAL, 0.55, progress)

	# Spawn stars
	_star_timer -= delta
	if _star_timer <= 0.0:
		_spawn_star()
		_star_timer = 0.5

	# Move obstacles toward player
	for obs in _obstacles.duplicate():
		obs["node"].position.z += speed * delta
		if obs["node"].position.z > 1.5:
			obs["node"].queue_free()
			_obstacles.erase(obs)
		elif obs["node"].position.z > -0.5:
			# Collision check
			if abs(obs["node"].position.x - _stuffie_pos) < 0.35:
				_hit_obstacle()

	# Move stars
	for star in _stars.duplicate():
		star["node"].position.z += speed * delta
		if star["node"].position.z > 1.5:
			star["node"].queue_free()
			_stars.erase(star)
		elif star["node"].position.z > -0.5:
			if abs(star["node"].position.x - _stuffie_pos) < 0.4:
				_collect_star(star)


func _spawn_obstacle() -> void:
	# Random 1-2 lanes blocked
	var lanes_to_block: Array = [0, 1, 2]
	lanes_to_block.shuffle()
	var block_count := 1 + (randi() % 2)
	for i in range(block_count):
		var lane: int = lanes_to_block[i]
		var obs := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(0.55, 0.6, 0.4)
		obs.mesh = box
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.8, 0.3, 0.3)
		obs.material_override = mat
		obs.position = Vector3(LANE_POSITIONS[lane], 0.3, -12.0)
		_obstacle_spawn_root.add_child(obs)
		_obstacles.append({"node": obs, "lane": lane})


func _spawn_star() -> void:
	var lane := randi() % 3
	var star := MeshInstance3D.new()
	var sphere := SphereMesh.new()
	sphere.radius = 0.15
	star.mesh = sphere
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(1.0, 0.9, 0.3)
	mat.emission_enabled = true
	mat.emission = Color(1.0, 0.9, 0.0)
	mat.emission_energy_multiplier = 1.0
	star.material_override = mat
	star.position = Vector3(LANE_POSITIONS[lane], 0.4, -10.0)
	_star_root.add_child(star)
	_stars.append({"node": star})


func _collect_star(star: Dictionary) -> void:
	_stars.erase(star)
	star["node"].queue_free()
	_score += 10
	_score_label.text = "Stars: %d" % (_score / 10)
	SoundFx.play("star_collect")


func _hit_obstacle() -> void:
	if not _alive:
		return
	_alive = false
	SoundFx.play("obstacle_hit")
	# Tumble animation
	var tween := create_tween()
	tween.tween_property(_stuffie_mesh, "rotation_degrees:z", 90.0, 0.3)
	tween.tween_property(_stuffie_mesh, "position:y", -1.0, 0.5)
	tween.tween_callback(_end_game)


func _jump() -> void:
	var tween := create_tween()
	tween.tween_property(_stuffie_mesh, "position:y", 0.9, 0.2).set_ease(Tween.EASE_OUT)
	tween.tween_property(_stuffie_mesh, "position:y", 0.3, 0.2).set_ease(Tween.EASE_IN)


func _end_game() -> void:
	if _game_over:
		return
	_game_over = true
	var assist_bonus := 0.0
	if _alive:
		# Survived — full bonus scaled by score
		assist_bonus = clampf(float(_score) / 200.0 * 0.10, 0.01, 0.10)
	else:
		# Crashed — small partial bonus for effort
		assist_bonus = clampf(float(_score) / 400.0 * 0.05, 0.0, 0.04)

	if _linked_expedition_id != "" and GameState.active_expeditions.has(_linked_expedition_id):
		GameState.add_expedition_assist(_linked_expedition_id, assist_bonus)

	GameState.record_minigame_played()
	GameState.save_game()

	_result_panel.visible = true
	var status := "Rescued!" if _alive else "Tumbled!"
	_result_text.text = "%s\nStars: %d\nExpedition boost: +%.0f%%" % [status, _score / 10, assist_bonus * 100.0]
	SoundFx.play("ui_success" if _alive else "ui_denied")
	await get_tree().create_timer(3.0).timeout
	get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")
