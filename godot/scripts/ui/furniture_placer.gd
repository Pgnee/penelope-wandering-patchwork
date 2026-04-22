extends CanvasLayer
## Furniture placement / decorate mode overlay.
## Tab toggles decorate mode. In decorate mode:
##   - Hovering furniture shows a highlight ring.
##   - Left-click picks up a piece; it follows the cursor projected onto the floor.
##   - Left-click again to place; Right-click or Escape cancels.
##   - Positions saved per room to GameState.

signal decorate_mode_changed(active: bool)

const FLOOR_Y    := 0.0   # Y where furniture rests
const GRID_SIZE  := 0.25  # snap grid in metres
const ROOM_HALF  := 3.6   # floor half-extent for clamping

var active: bool = false
var _held: Node3D = null          # furniture node being dragged
var _held_origin: Vector3         # where it was before pick-up
var _held_room_id: String = ""
var _bar: PanelContainer          # HUD bar shown while in decorate mode
var _status_lbl: Label

## Call once from living_room or any room scene that has furniture.
## room_id identifies the room for save slots (e.g. "living_room").
func setup(room_id: String) -> void:
	_held_room_id = room_id
	_build_bar()
	set_process(false)  # only process when active
	set_process_input(false)


func _build_bar() -> void:
	layer = 50

	_bar = PanelContainer.new()
	_bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_bar.offset_top    = 0.0
	_bar.offset_bottom = 48.0
	_bar.visible = false

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.18, 0.10, 0.06, 0.88)
	_bar.add_theme_stylebox_override("panel", style)
	add_child(_bar)

	var hbox := HBoxContainer.new()
	hbox.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 24)
	_bar.add_child(hbox)

	_status_lbl = Label.new()
	_status_lbl.text = "✦ Decorate Mode — Click furniture to move it  |  Tab to exit"
	_status_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	_status_lbl.add_theme_font_size_override("font_size", 15)
	hbox.add_child(_status_lbl)

	var done_btn := Button.new()
	done_btn.text = "Done"
	done_btn.add_theme_font_size_override("font_size", 14)
	done_btn.pressed.connect(_exit_decorate)
	hbox.add_child(done_btn)


func _toggle_decorate() -> void:
	if active:
		_exit_decorate()
	else:
		_enter_decorate()


func _enter_decorate() -> void:
	active = true
	_bar.visible = true
	set_process(true)
	set_process_input(true)
	decorate_mode_changed.emit(true)
	# Pause player controller so WASD doesn't move character
	var player := get_tree().get_first_node_in_group("player")
	if player:
		player.set_physics_process(false)


func _exit_decorate() -> void:
	if _held != null:
		_cancel_drag()
	active = false
	_bar.visible = false
	set_process(false)
	set_process_input(false)
	decorate_mode_changed.emit(false)
	var player := get_tree().get_first_node_in_group("player")
	if player:
		player.set_physics_process(true)


func _input(event: InputEvent) -> void:
	if not active:
		return

	# Tab exits
	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_TAB:
			_exit_decorate()
			return
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			if _held != null:
				_cancel_drag()
			else:
				_exit_decorate()
			return

	# Mouse buttons
	if event is InputEventMouseButton:
		var mbe := event as InputEventMouseButton
		if mbe.pressed:
			if mbe.button_index == MOUSE_BUTTON_LEFT:
				if _held == null:
					_try_pick_up(mbe.position)
				else:
					_place_held()
			elif mbe.button_index == MOUSE_BUTTON_RIGHT:
				if _held != null:
					_cancel_drag()


func _process(_delta: float) -> void:
	if _held == null:
		return
	# Project mouse onto floor plane
	var cam := _get_camera()
	if cam == null:
		return
	var mouse_pos := get_viewport().get_mouse_position()
	var from := cam.project_ray_origin(mouse_pos)
	var dir  := cam.project_ray_normal(mouse_pos)
	if dir.y == 0.0:
		return
	var t := (FLOOR_Y - from.y) / dir.y
	var hit := from + dir * t
	# Snap to grid
	hit.x = snappedf(hit.x, GRID_SIZE)
	hit.z = snappedf(hit.z, GRID_SIZE)
	# Clamp inside room
	hit.x = clampf(hit.x, -ROOM_HALF, ROOM_HALF)
	hit.z = clampf(hit.z, -ROOM_HALF, ROOM_HALF)
	hit.y = FLOOR_Y
	_held.global_position = hit
	_status_lbl.text = "Moving: %s  |  Click to place  |  Right-click to cancel" % _held.name


func _try_pick_up(screen_pos: Vector2) -> void:
	var cam := _get_camera()
	if cam == null:
		return
	var space := _get_space()
	if space == null:
		return

	var from := cam.project_ray_origin(screen_pos)
	var to   := from + cam.project_ray_normal(screen_pos) * 20.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collide_with_areas = false
	query.collide_with_bodies = true
	var result := space.intersect_ray(query)
	if result.is_empty():
		return
	var body: Object = result.get("collider")
	if body == null:
		return
	# Walk up to find a furniture node (tagged in group "furniture")
	var node: Node = body as Node
	while node != null:
		if node.is_in_group("furniture"):
			_start_drag(node as Node3D)
			return
		node = node.get_parent()


func _start_drag(node: Node3D) -> void:
	_held = node
	_held_origin = node.global_position
	_status_lbl.text = "Moving: %s  |  Click to place  |  Right-click to cancel" % node.name
	# Visual: slight float up and tint
	var tw := create_tween()
	tw.tween_property(_held, "position:y", _held_origin.y + 0.12, 0.12)


func _place_held() -> void:
	var pos := _held.global_position
	# Animate snap to floor
	var tw := create_tween()
	tw.tween_property(_held, "position:y", FLOOR_Y, 0.10)
	# Save
	GameState.save_furniture_position(_held_room_id, _held.name, pos)
	_held = null
	_status_lbl.text = "✦ Decorate Mode — Click furniture to move it  |  Tab to exit"


func _cancel_drag() -> void:
	if _held == null:
		return
	var tw := create_tween()
	tw.tween_property(_held, "global_position", _held_origin, 0.15)
	_held = null
	_status_lbl.text = "✦ Decorate Mode — Click furniture to move it  |  Tab to exit"


func _get_camera() -> Camera3D:
	var vp := get_viewport()
	if vp == null:
		return null
	return vp.get_camera_3d()


func _get_space() -> PhysicsDirectSpaceState3D:
	# CanvasLayer.get_viewport() may not have a World3D; walk up to find it.
	var scene_root := get_tree().get_current_scene()
	if scene_root == null:
		return null
	var vp := scene_root.get_viewport()
	if vp == null:
		return null
	var world := vp.find_world_3d()
	if world == null:
		return null
	return world.direct_space_state


## Called by the room's HUD / input handler when Tab is pressed.
## Can also be wired to a button.
func toggle() -> void:
	_toggle_decorate()
