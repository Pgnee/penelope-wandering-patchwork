extends Node2D

## Roaming pet with mood-driven motion, idle life (bob / tilt), tap-to-pet, and a juicy petting sequence.

signal petting_requested

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

const WANDER_MARGIN := 56.0
const SPEED_SLOW := 26.0
const SPEED_FAST := 50.0
const IDLE_REPICK := 2.4
const CLICK_RADIUS := 170.0
## Normalized viewport Y band (floor) — keep pet off the wallpaper zone.
const FLOOR_Y0_NORM := 0.58
const FLOOR_Y1_NORM := 0.78
const CENTER_PULL := 0.38

const HeartBurst := preload("res://scripts/heart_burst.gd")

var _viewport_size: Vector2 = Vector2(480, 280)
var _target: Vector2
var _repick_timer: float = 0.0
var _mood_sparkle_accum: float = 0.0
var _idle_phase: float = 0.0
var _petting_busy: bool = false
var _base_sprite_scale: Vector2 = Vector2.ONE
var _click_body: StaticBody2D
var _mood_tween: Tween
var _contact_shadow: Sprite2D


func _ready() -> void:
	var sv := get_viewport()
	if sv:
		_viewport_size = Vector2(sv.get_visible_rect().size)
	_base_sprite_scale = sprite.scale
	_setup_contact_shadow()
	_setup_click_body()
	_center_start()
	_pick_new_target()
	GameState.mood_changed.connect(_on_mood_changed)
	GameState.outfit_changed.connect(_on_outfit_refresh)
	_apply_mood_visual()


func _setup_contact_shadow() -> void:
	_contact_shadow = Sprite2D.new()
	var g := Gradient.new()
	g.set_color(0, Color(0.1, 0.05, 0.12, 0.36))
	g.set_color(1, Color(0.1, 0.05, 0.12, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.width = 64
	gt.height = 64
	gt.fill_from = Vector2(0.5, 1.0)
	gt.fill_to = Vector2(0.5, 0.0)
	_contact_shadow.texture = gt
	_contact_shadow.z_index = -2
	_contact_shadow.position = Vector2(0, 32)
	_contact_shadow.scale = Vector2(1.2, 0.42)
	add_child(_contact_shadow)
	move_child(_contact_shadow, 0)


func _setup_click_body() -> void:
	_click_body = StaticBody2D.new()
	_click_body.collision_layer = 1
	_click_body.collision_mask = 0
	var col := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = CLICK_RADIUS
	col.shape = circle
	_click_body.add_child(col)
	add_child(_click_body)
	_click_body.input_ray_pickable = true
	_click_body.input_event.connect(_on_click_body_input)


func _on_click_body_input(_camera: Node, event: InputEvent, _shape: int) -> void:
	if _petting_busy:
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed:
			petting_requested.emit()


func _center_start() -> void:
	position = Vector2(_viewport_size.x * 0.5, _viewport_size.y * 0.62)
	_target = position


func _smooth_follow_rate() -> float:
	var band := GameState.get_mood_band()
	if band == "happy":
		return 6.8
	if band == "sad":
		return 3.2
	return 4.6


func _process(delta: float) -> void:
	_idle_phase += delta * (2.6 if GameState.get_mood_band() == "happy" else 2.0)

	var pulse: float = 1.0 + 0.02 * sin(_idle_phase * 1.8)
	if _contact_shadow and not _petting_busy:
		_contact_shadow.scale = Vector2(1.2 * pulse, 0.42 * pulse)
	elif _contact_shadow:
		_contact_shadow.scale = Vector2(1.2, 0.42)

	if not _petting_busy and sprite:
		var bob: float = sin(_idle_phase)
		var sway: float = sin(_idle_phase * 0.71 + 0.3) * 0.04
		sprite.offset = Vector2(sway * 12.0, bob * 5.5)
		sprite.rotation = sway
		sprite.scale = _base_sprite_scale * pulse

	_repick_timer -= delta
	if _petting_busy:
		return
	if _repick_timer <= 0.0:
		_pick_new_target()
		_repick_timer = IDLE_REPICK + randf_range(0.0, 1.6)

	var rate := _smooth_follow_rate()
	position = position.lerp(_target, 1.0 - exp(-rate * delta))

	if position.distance_to(_target) < 5.0:
		_pick_new_target()

	if sprite:
		sprite.flip_h = _target.x < position.x

	_mood_sparkle_accum += delta
	if GameState.get_mood_band() == "happy" and _mood_sparkle_accum > 2.0:
		_mood_sparkle_accum = 0.0
		_emit_mood_sparkle()


func _pick_new_target() -> void:
	var x0 := WANDER_MARGIN
	var x1 := _viewport_size.x - WANDER_MARGIN
	var y0 := _viewport_size.y * FLOOR_Y0_NORM
	var y1 := _viewport_size.y * FLOOR_Y1_NORM
	var cx := _viewport_size.x * 0.5
	var rx := randf_range(x0, x1)
	var x := lerpf(rx, cx + randf_range(-100.0, 100.0), CENTER_PULL)
	_target = Vector2(x, randf_range(y0, y1))


func _on_mood_changed(_m: float) -> void:
	_apply_mood_visual()


func _on_outfit_refresh(_id: String) -> void:
	_apply_mood_visual()


func _apply_mood_visual() -> void:
	if not sprite or _petting_busy:
		return
	var band := GameState.get_mood_band()
	var next_anim: StringName
	var target_mod: Color
	match band:
		"sad":
			next_anim = &"idle_sad"
			target_mod = Color(0.9, 0.84, 0.97, 1.0)
		"neutral":
			next_anim = &"idle_neutral"
			target_mod = Color(1.0, 0.97, 0.99, 1.0)
		_:
			next_anim = &"idle_happy"
			target_mod = Color(1.0, 0.94, 0.97, 1.0)
	sprite.play(next_anim)
	if _mood_tween and is_instance_valid(_mood_tween):
		_mood_tween.kill()
	_mood_tween = create_tween()
	var pop := target_mod * Color(1.14, 1.08, 1.06, 1.0)
	_mood_tween.tween_property(sprite, "modulate", pop, 0.07)
	_mood_tween.tween_property(sprite, "modulate", target_mod, 0.32).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)


func play_interact_reaction() -> void:
	if not sprite or _petting_busy:
		return
	if _mood_tween and is_instance_valid(_mood_tween):
		_mood_tween.kill()
	_petting_busy = true
	sprite.play("interact")
	sprite.flip_h = randf() > 0.5
	_spawn_love_burst()
	get_tree().create_timer(0.12).timeout.connect(func(): _spawn_love_burst())

	var tw := create_tween()
	tw.set_trans(Tween.TRANS_BACK)
	tw.set_ease(Tween.EASE_OUT)
	sprite.offset = Vector2.ZERO
	sprite.rotation = 0.0
	tw.tween_property(sprite, "scale", _base_sprite_scale * Vector2(1.18, 0.82), 0.07)
	tw.tween_property(sprite, "scale", _base_sprite_scale * Vector2(0.92, 1.12), 0.09)
	tw.tween_property(sprite, "scale", _base_sprite_scale * Vector2(1.08, 0.94), 0.08)
	tw.tween_property(sprite, "scale", _base_sprite_scale, 0.11)

	var hop := create_tween()
	var start_pos := position
	hop.tween_property(self, "position", start_pos + Vector2(0, -18), 0.08)
	hop.tween_property(self, "position", start_pos, 0.14)

	var rot := create_tween()
	rot.tween_property(sprite, "rotation", -0.12, 0.06)
	rot.tween_property(sprite, "rotation", 0.1, 0.07)
	rot.tween_property(sprite, "rotation", 0.0, 0.08)

	await tw.finished
	sprite.play("idle_happy")
	sprite.modulate = Color(1.0, 0.92, 0.97, 1.0)
	await get_tree().create_timer(0.35).timeout
	_petting_busy = false
	_apply_mood_visual()


func _spawn_love_burst() -> void:
	var h := CPUParticles2D.new()
	h.set_script(HeartBurst)
	add_child(h)
	h.global_position = global_position + Vector2(0, -30)
	h.emit_burst()


func _emit_mood_sparkle() -> void:
	var p := CPUParticles2D.new()
	p.emitting = false
	p.one_shot = true
	p.amount = 10
	p.lifetime = 0.55
	p.explosiveness = 0.88
	p.direction = Vector2(0, -1)
	p.spread = 110.0
	p.initial_velocity_min = 35.0
	p.initial_velocity_max = 75.0
	p.scale_amount_min = 2.0
	p.scale_amount_max = 4.0
	p.color = Color(1.0, 0.78, 0.92, 0.9)
	add_child(p)
	p.global_position = global_position + Vector2(0, -24)
	p.emitting = true
	get_tree().create_timer(p.lifetime + 0.2).timeout.connect(p.queue_free)


func set_sprite_scale_factor(f: float) -> void:
	_base_sprite_scale = Vector2(f, f)
	if sprite and not _petting_busy:
		sprite.scale = _base_sprite_scale
