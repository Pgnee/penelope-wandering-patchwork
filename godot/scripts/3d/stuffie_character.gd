extends CharacterBody3D

## Individual stuffie character controller.
## Handles 3D wandering AI, mood reactions, interaction responses, and animations.

signal clicked(stuffie_id: String)

const STUFFIE_GLBS := {
	"bear":     "res://models/char_stuffie_bear.glb",
	"cat":      "res://models/char_stuffie_cat.glb",
	"fox":      "res://models/char_stuffie_fox.glb",
	"rabbit":   "res://models/char_stuffie_rabbit.glb",
	"deer":     "res://models/char_stuffie_deer.glb",
	"wolf":     "res://models/char_stuffie_wolf.glb",
	"hamster":  "res://models/char_stuffie_hamster.glb",
	"frog":     "res://models/char_stuffie_frog.glb",
	"hedgehog": "res://models/char_stuffie_hedgehog.glb",
	"raccoon":  "res://models/char_stuffie_raccoon.glb",
	"squirrel": "res://models/char_stuffie_squirrel.glb",
	"lamb":     "res://models/char_stuffie_lamb.glb",
	"parrot":   "res://models/char_stuffie_parrot.glb",
	"swan":     "res://models/char_stuffie_swan.glb",
	"mouse":    "res://models/char_stuffie_mouse.glb",
	"turtle":   "res://models/char_stuffie_turtle.glb",
}

const WALK_SPEED     := 0.5
const WANDER_RADIUS  := 2.5
const WANDER_INTERVAL_MIN := 3.0
const WANDER_INTERVAL_MAX := 8.0
const GRAVITY        := -9.8
const TURN_SPEED     := 5.0

var stuffie_id: String = ""
var stuffie_data: Dictionary = {}
var _target_pos: Vector3 = Vector3.ZERO
var _wander_timer: float = 0.0
var _interacting: bool = false
var _home_pos: Vector3 = Vector3.ZERO
var _nav_agent: NavigationAgent3D = null
var _anim_player: AnimationPlayer = null
var _mesh: Node3D = null
var _interaction_area: Area3D = null
var _mood_label: Label3D = null


func _ready() -> void:
	_home_pos = global_position
	_target_pos = global_position
	_wander_timer = randf_range(2.0, 5.0)

	# Create NavigationAgent3D if not already present as a child
	if has_node("NavigationAgent3D"):
		_nav_agent = $NavigationAgent3D
	else:
		var agent := NavigationAgent3D.new()
		agent.path_desired_distance = 0.25
		agent.target_desired_distance = 0.30
		add_child(agent)
		_nav_agent = agent

	_anim_player = $AnimationPlayer if has_node("AnimationPlayer") else null
	_mesh = self
	_ensure_mesh()

	# Mood label
	_mood_label = Label3D.new()
	_mood_label.text = ""
	_mood_label.position = Vector3(0, 0.6, 0)
	_mood_label.font_size = 32
	_mood_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(_mood_label)

	# Interaction area
	_interaction_area = Area3D.new()
	var col := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.5
	col.shape = sphere
	_interaction_area.add_child(col)
	_interaction_area.input_ray_pickable = true
	_interaction_area.input_event.connect(_on_area_input)
	add_child(_interaction_area)

	# Connect to GameState signals
	GameState.stuffie_mood_changed.connect(_on_mood_changed)


func _ensure_mesh() -> void:
	## Build the stuffie's 3D body. Try GLB first, then procedural stuffie builder.
	if has_node("_StuffieBody"):
		return  # Already built

	# Remove any bare MeshInstance3D added by the scene/fallback (we'll replace it)
	var old_mesh := get_node_or_null("MeshInstance3D")
	if old_mesh != null:
		old_mesh.free()

	var stype: String = stuffie_data.get("type", "")
	if stype == "" and stuffie_id != "":
		stype = GameState.stuffie_roster.get(stuffie_id, {}).get("type", "bear")

	# Try GLB
	var glb_path: String = STUFFIE_GLBS.get(stype, "")
	if glb_path != "" and ResourceLoader.exists(glb_path):
		var inst: Node3D = (load(glb_path) as PackedScene).instantiate()
		inst.name = "_StuffieBody"
		add_child(inst)
		_mesh = inst
	else:
		# Procedural stuffie body
		const BODY_SCRIPT := "res://scripts/3d/stuffie_body.gd"
		if ResourceLoader.exists(BODY_SCRIPT):
			var body_node := Node3D.new()
			body_node.name = "_StuffieBody"
			body_node.set_script(load(BODY_SCRIPT))
			add_child(body_node)
			_mesh = body_node
		else:
			# Last resort: simple capsule
			var mi := MeshInstance3D.new()
			mi.name = "_StuffieBody"
			var cap := CapsuleMesh.new()
			cap.radius = 0.18; cap.height = 0.45
			mi.mesh = cap
			add_child(mi)
			_mesh = mi

	# CollisionShape3D
	var col: CollisionShape3D = get_node_or_null("CollisionShape3D")
	if col and col.shape == null:
		var s := CapsuleShape3D.new()
		s.radius = 0.22; s.height = 0.55
		col.shape = s

	# InteractionArea CollisionShape3D
	var ia_col: CollisionShape3D = get_node_or_null("InteractionArea/InteractShape")
	if ia_col and ia_col.shape == null:
		var s := SphereShape3D.new(); s.radius = 0.55
		ia_col.shape = s


func init_stuffie(sid: String, data: Dictionary) -> void:
	stuffie_id = sid
	stuffie_data = data
	_ensure_mesh()  # Re-run now that type is known
	_update_mood_display()
	_apply_type_color()


func _physics_process(delta: float) -> void:
	if _interacting:
		return

	# Gravity
	if not is_on_floor():
		velocity.y += GRAVITY * delta

	_wander_timer -= delta
	if _wander_timer <= 0.0:
		_pick_wander_target()
		_wander_timer = randf_range(WANDER_INTERVAL_MIN, WANDER_INTERVAL_MAX)

	# Move toward target — use NavigationAgent3D when path is available
	var dist := global_position.distance_to(_target_pos)
	if dist > 0.15:
		var dir: Vector3
		if _nav_agent != null:
			_nav_agent.set_target_position(_target_pos)
			var next_pos := _nav_agent.get_next_path_position()
			dir = next_pos - global_position
			dir.y = 0.0
			# If nav returned no useful path, fall back to direct line
			if dir.length() < 0.05:
				dir = _target_pos - global_position
				dir.y = 0.0
		else:
			dir = _target_pos - global_position
			dir.y = 0.0
		if dir.length() > 0.01:
			dir = dir.normalized()
			velocity.x = dir.x * WALK_SPEED
			velocity.z = dir.z * WALK_SPEED
			var target_rot := atan2(-dir.x, -dir.z)
			rotation.y = lerp_angle(rotation.y, target_rot, TURN_SPEED * delta)
			_set_anim("walk")
		else:
			velocity.x = 0.0
			velocity.z = 0.0
			_set_anim("idle")
	else:
		velocity.x = 0.0
		velocity.z = 0.0
		_set_anim("idle")

	move_and_slide()

	# Sync data from GameState
	if GameState.stuffie_roster.has(stuffie_id):
		stuffie_data = GameState.stuffie_roster[stuffie_id]
		_update_mood_display()


func _pick_wander_target() -> void:
	var angle := randf() * TAU
	var radius := randf_range(0.3, WANDER_RADIUS)
	_target_pos = _home_pos + Vector3(cos(angle) * radius, 0.0, sin(angle) * radius)
	# Occasionally go look at Penelope
	if randf() < 0.25:
		var penelope_node := get_tree().get_first_node_in_group("penelope")
		if penelope_node != null:
			_target_pos = penelope_node.global_position + Vector3(randf_range(-0.5, 0.5), 0.0, randf_range(0.3, 0.8))


func _set_anim(anim_name: String) -> void:
	if _anim_player == null:
		return
	if _anim_player.current_animation == anim_name:
		return
	if _anim_player.has_animation(anim_name):
		_anim_player.play(anim_name)


func _on_area_input(_camera: Node, event: InputEvent, _pos: Vector3, _normal: Vector3, _shape_idx: int) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_do_pet_reaction()
		clicked.emit(stuffie_id)
		StuffieManager.handle_stuffie_clicked(stuffie_id)


func _do_pet_reaction() -> void:
	_interacting = true
	_set_anim("interact")
	# Bounce tween
	var tween := create_tween()
	tween.tween_property(_mesh, "scale", Vector3(1.3, 0.75, 1.3), 0.12)
	tween.tween_property(_mesh, "scale", Vector3(0.85, 1.25, 0.85), 0.12)
	tween.tween_property(_mesh, "scale", Vector3(1.0, 1.0, 1.0), 0.18)
	tween.tween_callback(func(): _interacting = false)
	# Spawn hearts
	_spawn_heart_particles()


func _spawn_heart_particles() -> void:
	var hearts_scene_path := "res://scenes/effects/heart_burst_3d.tscn"
	if ResourceLoader.exists(hearts_scene_path):
		var hearts: Node3D = load(hearts_scene_path).instantiate()
		get_parent().add_child(hearts)
		hearts.global_position = global_position + Vector3(0, 0.5, 0)
		if hearts.has_method("burst"):
			hearts.burst()


func _update_mood_display() -> void:
	if _mood_label == null:
		return
	var mood := float(stuffie_data.get("mood", 50.0))
	if mood >= 70.0:
		_mood_label.text = "♥♥♥"
	elif mood >= 30.0:
		_mood_label.text = "♥♥"
	else:
		_mood_label.text = "♥"


func _apply_type_color() -> void:
	# Primary and secondary colours per stuffie type — used by the fabric shader
	var type_colors := {
		"bear":     [Color(0.65, 0.42, 0.25), Color(0.78, 0.58, 0.38)],
		"rabbit":   [Color(0.95, 0.90, 0.85), Color(0.88, 0.80, 0.78)],
		"fox":      [Color(0.85, 0.45, 0.15), Color(0.70, 0.30, 0.10)],
		"cat":      [Color(0.55, 0.55, 0.60), Color(0.70, 0.68, 0.72)],
		"elephant": [Color(0.60, 0.60, 0.70), Color(0.72, 0.72, 0.82)],
		"dragon":   [Color(0.35, 0.65, 0.55), Color(0.20, 0.50, 0.40)],
		"penguin":  [Color(0.15, 0.15, 0.20), Color(0.90, 0.88, 0.85)],
		"owl":      [Color(0.70, 0.60, 0.45), Color(0.88, 0.78, 0.62)],
		"deer":     [Color(0.72, 0.52, 0.32), Color(0.90, 0.80, 0.65)],
		"wolf":     [Color(0.50, 0.52, 0.58), Color(0.78, 0.80, 0.85)],
		"hamster":  [Color(0.88, 0.72, 0.55), Color(0.98, 0.90, 0.80)],
		"frog":     [Color(0.38, 0.72, 0.42), Color(0.25, 0.55, 0.30)],
		"hedgehog": [Color(0.55, 0.45, 0.35), Color(0.80, 0.72, 0.60)],
		"raccoon":  [Color(0.50, 0.50, 0.52), Color(0.20, 0.20, 0.22)],
		"squirrel": [Color(0.75, 0.50, 0.28), Color(0.92, 0.80, 0.65)],
		"lamb":     [Color(0.96, 0.94, 0.90), Color(0.80, 0.78, 0.75)],
		"parrot":   [Color(0.25, 0.72, 0.40), Color(0.90, 0.75, 0.15)],
		"swan":     [Color(0.95, 0.94, 0.92), Color(0.80, 0.78, 0.78)],
		"mouse":    [Color(0.72, 0.68, 0.70), Color(0.90, 0.86, 0.88)],
		"turtle":   [Color(0.35, 0.58, 0.38), Color(0.22, 0.40, 0.25)],
	}
	var stype: String = stuffie_data.get("type", "bear")
	var pair: Array = type_colors.get(stype, [Color.WHITE, Color(0.85, 0.85, 0.85)])
	var primary_col: Color = pair[0]
	var secondary_col: Color = pair[1]

	# If we have a StuffieBody node, call init() on it to apply colors
	var body_node := get_node_or_null("_StuffieBody")
	if body_node and body_node.has_method("init"):
		body_node.call("init", stype, primary_col, secondary_col)
		return

	# Fallback for GLB or old-style mesh
	var mesh_inst: MeshInstance3D = null
	if has_node("MeshInstance3D"):
		mesh_inst = $MeshInstance3D
	if mesh_inst == null:
		for child in get_children():
			if child is MeshInstance3D:
				mesh_inst = child as MeshInstance3D
				break
	if mesh_inst == null:
		return
	var mat := StandardMaterial3D.new()
	mat.albedo_color = primary_col
	mat.roughness = 0.90
	mat.rim_enabled = true; mat.rim = 0.25; mat.rim_tint = 0.5
	mesh_inst.material_override = mat


func _on_mood_changed(sid: String, mood: float) -> void:
	if sid == stuffie_id:
		stuffie_data["mood"] = mood
		_update_mood_display()


func set_home_position(pos: Vector3) -> void:
	_home_pos = pos
	global_position = pos
	_target_pos = pos
