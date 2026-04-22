extends CharacterBody3D

## Penelope — the golden-thread teddy bear.
## Always stays home. Wanders the living room. Reacts to mood. Player can click to pet.
## Her mood state drives the whole home atmosphere.

class_name Penelope3D

signal petted

const WALK_SPEED     := 0.4
const WANDER_RADIUS  := 1.8
const WANDER_INTERVAL_MIN := 4.0
const WANDER_INTERVAL_MAX := 10.0
const GRAVITY        := -9.8
const TURN_SPEED     := 4.0

var _target_pos: Vector3 = Vector3.ZERO
var _home_pos: Vector3 = Vector3.ZERO
var _wander_timer: float = 0.0
var _petting_busy: bool = false
var _current_anim: String = "idle_neutral"

@onready var _mesh: Node3D = $Mesh if has_node("Mesh") else self
@onready var _anim_player: AnimationPlayer = $AnimationPlayer if has_node("AnimationPlayer") else null
@onready var _sparkles: GPUParticles3D = $Sparkles if has_node("Sparkles") else null
@onready var _interaction_area: Area3D = $InteractionArea if has_node("InteractionArea") else null
@onready var _golden_glow: OmniLight3D = $GoldenGlow if has_node("GoldenGlow") else null


func _ready() -> void:
	add_to_group("penelope")
	_home_pos = global_position
	_target_pos = global_position
	_wander_timer = randf_range(1.0, 3.0)

	# Connect interaction area
	if _interaction_area:
		_interaction_area.input_event.connect(_on_area_input)

	# Connect GameState signals
	GameState.mood_changed.connect(_on_mood_changed)

	# Initial mood-based setup
	_update_for_mood(GameState.get_mood())


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y += GRAVITY * delta

	if not _petting_busy:
		_wander_timer -= delta
		if _wander_timer <= 0.0:
			_pick_wander_target()
			_wander_timer = randf_range(WANDER_INTERVAL_MIN, WANDER_INTERVAL_MAX)

		var dist := global_position.distance_to(_target_pos)
		if dist > 0.12:
			var dir := (_target_pos - global_position).normalized()
			dir.y = 0.0
			var speed := _get_mood_speed()
			velocity.x = dir.x * speed
			velocity.z = dir.z * speed
			var target_rot := atan2(-dir.x, -dir.z)
			rotation.y = lerp_angle(rotation.y, target_rot, TURN_SPEED * delta)
		else:
			velocity.x = 0.0
			velocity.z = 0.0

	move_and_slide()


func _get_mood_speed() -> float:
	match GameState.get_mood_band():
		"happy":  return WALK_SPEED * 1.4
		"sad":    return WALK_SPEED * 0.5
		_:        return WALK_SPEED


func _pick_wander_target() -> void:
	var angle := randf() * TAU
	var radius := randf_range(0.3, WANDER_RADIUS)
	_target_pos = _home_pos + Vector3(cos(angle) * radius, 0.0, sin(angle) * radius)


func _on_area_input(_camera: Node, event: InputEvent, _pos: Vector3, _normal: Vector3, _shape_idx: int) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if not _petting_busy:
			_do_pet_interaction()


func _do_pet_interaction() -> void:
	_petting_busy = true
	GameState.interact_with_penelope()
	petted.emit()

	# Squish-bounce tween
	var tween := create_tween()
	tween.tween_property(_mesh, "scale", Vector3(1.25, 0.78, 1.25), 0.10)
	tween.tween_property(_mesh, "scale", Vector3(0.88, 1.28, 0.88), 0.10)
	tween.tween_property(_mesh, "scale", Vector3(1.05, 0.95, 1.05), 0.12)
	tween.tween_property(_mesh, "scale", Vector3(1.0, 1.0, 1.0), 0.15)
	tween.tween_callback(func(): _petting_busy = false)

	# Hop
	var hop_tween := create_tween()
	hop_tween.tween_property(self, "position:y", position.y + 0.12, 0.18).set_ease(Tween.EASE_OUT)
	hop_tween.tween_property(self, "position:y", position.y, 0.22).set_ease(Tween.EASE_IN)

	# Particles
	if _sparkles:
		_sparkles.restart()
		_sparkles.emitting = true

	_play_anim("interact")
	SoundFx.play("pet_penelope")


func _on_mood_changed(new_mood: float) -> void:
	_update_for_mood(new_mood)


func _update_for_mood(mood: float) -> void:
	if mood < 31.0:
		_play_anim("idle_sad")
		if _sparkles:
			_sparkles.emitting = false
		if _golden_glow:
			_golden_glow.light_energy = 0.3
	elif mood < 71.0:
		_play_anim("idle_neutral")
		if _golden_glow:
			_golden_glow.light_energy = 0.8
	else:
		_play_anim("idle_happy")
		if _sparkles:
			_sparkles.emitting = true
		if _golden_glow:
			_golden_glow.light_energy = 1.5


func _play_anim(anim_name: String) -> void:
	if _current_anim == anim_name:
		return
	_current_anim = anim_name
	if _anim_player and _anim_player.has_animation(anim_name):
		_anim_player.play(anim_name)
