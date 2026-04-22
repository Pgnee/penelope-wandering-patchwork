extends StaticBody3D

## Base class for all interactable objects in the cottage.
## Subclass or configure via exported vars for specific behaviors.

class_name Interactable

@export var interact_label: String = "Interact"
@export var interaction_type: String = "generic"  # "chore", "decor", "expedition_board", "door", "minigame", "stuffie_care"
@export var interaction_data: Dictionary = {}

var _hover_mat: StandardMaterial3D = null
var _original_mat: Material = null
var _mesh: MeshInstance3D = null

const HOVER_EMISSION := Color(1.0, 0.95, 0.7, 1.0)
const HOVER_ENERGY   := 0.4


func _ready() -> void:
	_mesh = _find_mesh()
	if _mesh and _mesh.material_override:
		_original_mat = _mesh.material_override
	elif _mesh and _mesh.mesh and _mesh.mesh.surface_get_count() > 0:
		_original_mat = _mesh.mesh.surface_get_material(0)


func _find_mesh() -> MeshInstance3D:
	for child in get_children():
		if child is MeshInstance3D:
			return child
	return null


func get_interact_label() -> String:
	if interaction_type == "upgrade":
		var cost: int = GameState.get_cottage_upgrade_cost()
		var lvl: int  = GameState.get_cottage_level()
		return "Upgrade Cottage  Lvl %d → %d  (💰%d)" % [lvl, lvl + 1, cost]
	return interact_label


func on_hover_enter() -> void:
	if _mesh == null:
		return
	_hover_mat = StandardMaterial3D.new()
	if _original_mat:
		_hover_mat.albedo_color = (_original_mat as StandardMaterial3D).albedo_color if _original_mat is StandardMaterial3D else Color.WHITE
	_hover_mat.emission_enabled = true
	_hover_mat.emission = HOVER_EMISSION
	_hover_mat.emission_energy_multiplier = HOVER_ENERGY
	_hover_mat.roughness = 0.8
	_mesh.material_override = _hover_mat


func on_hover_exit() -> void:
	if _mesh == null:
		return
	_mesh.material_override = _original_mat


func interact() -> void:
	match interaction_type:
		"chore":
			_do_chore()
		"expedition_board":
			_open_expedition_board()
		"door":
			_open_door()
		"minigame":
			_launch_minigame()
		"decor_slot":
			_open_decor_menu()
		"upgrade":
			_do_upgrade()
		_:
			pass


func _do_chore() -> void:
	var chore_id: String = interaction_data.get("chore_id", "")
	if chore_id.is_empty():
		return
	if GameState.can_do_chore(chore_id):
		GameState.do_chore(chore_id)
		SoundFx.play("chore_done")
		_play_sparkle()
	else:
		# Show cooldown feedback
		var remaining := GameState.get_chore_cooldown_remaining(chore_id)
		SoundFx.play("ui_denied")
		_show_floating_text("%.0fs" % remaining, Color(0.9, 0.5, 0.5))


func _open_expedition_board() -> void:
	# Signal to living room scene to open expedition UI
	get_tree().call_group("living_room_ui", "open_expedition_panel")


func _open_door() -> void:
	var target_room: String = interaction_data.get("target_room", "")
	if target_room.is_empty():
		return
	if not GameState.is_room_unlocked(target_room):
		_show_floating_text("Locked", Color(0.9, 0.5, 0.5))
		SoundFx.play("ui_denied")
		return
	get_tree().call_group("room_manager", "go_to_room", target_room)
	SoundFx.play("door_open")


func _launch_minigame() -> void:
	var minigame: String = interaction_data.get("minigame_scene", "")
	if minigame.is_empty():
		return
	get_tree().change_scene_to_file(minigame)


func _open_decor_menu() -> void:
	get_tree().call_group("living_room_ui", "open_decor_panel")


func _do_upgrade() -> void:
	var cost: int = GameState.get_cottage_upgrade_cost()
	var lvl: int  = GameState.get_cottage_level()
	if GameState.currency < cost:
		_show_floating_text("Need 💰%d" % cost, Color(0.95, 0.35, 0.35))
		SoundFx.play("ui_denied")
		return
	GameState.upgrade_building("Cottage", cost)
	SoundFx.play("ui_success")
	_show_floating_text("✦ Cottage Lvl %d!" % (lvl + 1), Color(1.0, 0.88, 0.22))
	_play_sparkle()
	_spawn_upgrade_burst()


func _spawn_upgrade_burst() -> void:
	## Shoot 8 golden star labels outward in a ring, then fade.
	const SYMBOLS := ["✦", "★", "♥", "✨", "🌟", "⭐", "✦", "★"]
	for i in range(8):
		var lbl := Label3D.new()
		lbl.text      = SYMBOLS[i]
		lbl.font_size = 44
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.modulate  = Color(1.0, 0.88 + randf() * 0.12, 0.15 + randf() * 0.2)
		get_parent().add_child(lbl)
		lbl.global_position = global_position + Vector3(0, 0.6, 0)
		var angle: float = (TAU / 8.0) * float(i) + randf() * 0.3
		var dist: float  = 0.9 + randf() * 0.5
		var dir  := Vector3(cos(angle) * dist, 0.7 + randf() * 0.5, sin(angle) * dist)
		var tween := lbl.create_tween()
		tween.tween_property(lbl, "position", lbl.position + dir, 0.9) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tween.parallel().tween_property(lbl, "modulate:a", 0.0, 0.9) \
			.set_delay(0.35)
		tween.tween_callback(lbl.queue_free)


func _play_sparkle() -> void:
	var sfx_path := "res://scenes/effects/sparkle_3d.tscn"
	if ResourceLoader.exists(sfx_path):
		var fx: Node3D = load(sfx_path).instantiate()
		get_parent().add_child(fx)
		fx.global_position = global_position + Vector3(0, 0.5, 0)


func _show_floating_text(text: String, col: Color = Color.WHITE) -> void:
	var label := Label3D.new()
	label.text = text
	label.modulate = col
	label.font_size = 48
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	get_parent().add_child(label)
	label.global_position = global_position + Vector3(0, 0.8, 0)
	var tween := create_tween()
	tween.tween_property(label, "position:y", label.position.y + 1.0, 1.2)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 1.0)
	tween.tween_callback(label.queue_free)
