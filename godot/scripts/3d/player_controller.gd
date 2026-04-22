extends CharacterBody3D

## Fixed over-the-shoulder third-person controller.
## Camera sits at a fixed pitch/yaw behind the player — no mouse-look.
## Player smoothly rotates to face the movement direction.
## Mouse stays visible; interact via Left Click or E.

const WALK_SPEED    := 4.0
const GRAVITY       := -9.8
const TURN_SPEED    := 10.0   # lerp factor for player rotation

# Camera arm settings — shallow behind-the-shoulder view so character is visible
const ARM_PITCH     := -0.22  # ~-12.6° below horizontal — arm tilts slightly down
const ARM_YAW       := 0.0
# Spring extends along arm's LOCAL +Z (~0.976 in world Z at this pitch).
# With player at z=-1.5: camera ends up at z = -1.5 + 5*0.976 = 3.38 (inside room)
const ARM_LENGTH    := 5.0
const ARM_HEIGHT    := 1.6    # offset above player origin
const CAM_FOV       := 65.0

@onready var _camera_arm: SpringArm3D = $CameraArm
@onready var _camera: Camera3D        = $CameraArm/Camera3D
@onready var _ray: RayCast3D          = $InteractRay

var _interact_prompt: Label = null
var _highlighted: Node      = null
var _target_yaw: float      = 0.0   # desired player facing yaw
var _chibi_body: Node       = null   # PenelopeBody reference
var _was_walking := false


func _ready() -> void:
	_setup_camera()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	call_deferred("_find_interact_prompt")
	call_deferred("_find_chibi_body")


func _find_interact_prompt() -> void:
	var hud := get_parent().get_node_or_null("HUD")
	if hud:
		_interact_prompt = hud.get_node_or_null("BottomCenter/InteractPrompt")


func _find_chibi_body() -> void:
	_chibi_body = get_node_or_null("ChibiBody")


func _setup_camera() -> void:
	# Arm is parented to player but its rotation is world-fixed (no yaw from player).
	if _camera_arm == null:
		_camera_arm = SpringArm3D.new()
		add_child(_camera_arm)
		_camera = Camera3D.new()
		_camera_arm.add_child(_camera)

	_camera_arm.position = Vector3(0.0, ARM_HEIGHT, 0.0)
	_camera_arm.spring_length = ARM_LENGTH
	# Fixed pitch, zero yaw — gives a stable over-the-shoulder look.
	_camera_arm.rotation = Vector3(ARM_PITCH, ARM_YAW, 0.0)
	# Prevent the arm from inheriting the player's yaw rotation.
	_camera_arm.set_as_top_level(true)
	# Don't let the spring arm shorten against room walls — camera stays at full length
	_camera_arm.collision_mask = 0

	if _camera:
		_camera.fov = CAM_FOV


func _input(event: InputEvent) -> void:
	# Left click interact
	if event is InputEventMouseButton:
		var mbe := event as InputEventMouseButton
		if mbe.pressed and mbe.button_index == MOUSE_BUTTON_LEFT:
			_try_interact()

	# E key interact
	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_E:
			_try_interact()
		# Tab: toggle decorate / furniture placement mode
		if ke.pressed and not ke.echo and ke.keycode == KEY_TAB:
			var placer: Node = get_parent().get_node_or_null("FurniturePlacer")
			if placer and placer.has_method("toggle"):
				placer.toggle()
		# F1: toggle dev time scale (200× expedition speed)
		if ke.pressed and not ke.echo and ke.keycode == KEY_F1:
			GameState.dev_mode = not GameState.dev_mode
			var msg := "DEV: Fast time %s" % ("ON (200×)" if GameState.dev_mode else "OFF")
			print(msg)
			_show_dev_toast(msg)


func _show_dev_toast(msg: String) -> void:
	var hud := get_parent().get_node_or_null("HUD")
	if hud == null:
		return
	var lbl := Label.new()
	lbl.text = msg
	lbl.modulate = Color(0.2, 1.0, 0.4)
	lbl.position = Vector2(10, 10)
	hud.add_child(lbl)
	var tw := create_tween()
	tw.tween_interval(2.0)
	tw.tween_callback(lbl.queue_free)


func _physics_process(delta: float) -> void:
	# Keep the camera arm anchored to the player position in world space.
	if _camera_arm:
		_camera_arm.global_position = global_position + Vector3(0.0, ARM_HEIGHT, 0.0)

	# Gravity
	if not is_on_floor():
		velocity.y += GRAVITY * delta

	# Read WASD in world space: forward = -Z, right = +X.
	var input_dir := Vector2.ZERO
	if Input.is_action_pressed("move_forward"):
		input_dir.y -= 1.0
	if Input.is_action_pressed("move_back"):
		input_dir.y += 1.0
	if Input.is_action_pressed("move_left"):
		input_dir.x -= 1.0
	if Input.is_action_pressed("move_right"):
		input_dir.x += 1.0

	var is_moving := input_dir.length_squared() > 0.0
	if is_moving:
		input_dir = input_dir.normalized()
		var move_dir := Vector3(input_dir.x, 0.0, input_dir.y)
		velocity.x = move_dir.x * WALK_SPEED
		velocity.z = move_dir.z * WALK_SPEED

		# Smooth-rotate player to face movement direction.
		_target_yaw = atan2(-move_dir.x, -move_dir.z)
		var current_yaw: float = rotation.y
		rotation.y = lerp_angle(current_yaw, _target_yaw, TURN_SPEED * delta)
	else:
		velocity.x = 0.0
		velocity.z = 0.0

	# Switch walk/idle animation on state change
	if is_moving != _was_walking:
		_was_walking = is_moving
		if _chibi_body == null:
			_chibi_body = get_node_or_null("ChibiBody")
		if _chibi_body and _chibi_body.has_method("set_walking"):
			_chibi_body.set_walking(is_moving)

	move_and_slide()
	_update_interact_highlight()


func _update_interact_highlight() -> void:
	if _ray == null:
		return
	_ray.force_raycast_update()
	var collider := _ray.get_collider()

	if collider != _highlighted:
		if _highlighted != null and _highlighted.has_method("on_hover_exit"):
			_highlighted.on_hover_exit()
		_highlighted = collider
		if _highlighted != null and _highlighted.has_method("on_hover_enter"):
			_highlighted.on_hover_enter()

	if _interact_prompt:
		if _highlighted != null and _highlighted.has_method("get_interact_label"):
			_interact_prompt.text = _highlighted.get_interact_label()
			_interact_prompt.visible = true
		else:
			_interact_prompt.visible = false


func _try_interact() -> void:
	if _highlighted != null and _highlighted.has_method("interact"):
		_highlighted.interact()
		SoundFx.play("ui_click")
