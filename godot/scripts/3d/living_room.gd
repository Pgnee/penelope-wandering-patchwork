extends Node3D

## Main 3D living room scene controller.
## The heart of the cottage — where Penelope lives, stuffies wander, and the
## expedition board hangs on the wall.

const ROOM_SCENES := {
	"kitchen":    "res://scenes/cottage/kitchen.tscn",
	"garden":     "res://scenes/cottage/garden.tscn",
	"workshop":   "res://scenes/cottage/workshop.tscn",
	"library":    "res://scenes/cottage/library.tscn",
	"guest_room": "res://scenes/cottage/guest_room.tscn",
	"attic":      "res://scenes/cottage/attic.tscn",
	"tower":      "res://scenes/cottage/tower.tscn",
}

@onready var _hud: CanvasLayer = $HUD
@onready var _penelope: CharacterBody3D = $Penelope
@onready var _stuffie_spawn: Node3D = $StuffieSpawn
@onready var _expedition_board_ui: Control = $HUD/ExpeditionPanel
@onready var _decor_panel: Control = $HUD/DecorPanel
@onready var _stuffie_panel: Control = $HUD/StuffiePanel
@onready var _mission_panel: Control = $HUD/MissionPanel
@onready var _memory_panel: Control = $HUD/MemoryPanel
@onready var _coziness_meter: Node3D = $Props/CozyMeter
@onready var _door_kitchen: Node3D = $Doors/DoorKitchen
@onready var _door_workshop: Node3D = $Doors/DoorWorkshop
@onready var _door_garden: Node3D = $Doors/DoorGarden
var _door_tower: Node3D = null
var _door_library: Node3D = null
var _door_guest_room: Node3D = null
var _door_attic: Node3D = null
@onready var _ambient_light: OmniLight3D = $Lighting/AmbientFill


func _ready() -> void:
	add_to_group("living_room_ui")
	add_to_group("room_manager")

	StuffieManager.set_spawn_parent(_stuffie_spawn)
	StuffieManager.spawn_all_home_stuffies()

	_connect_signals()
	_refresh_doors()
	_refresh_coziness_display()
	_play_home_music()

	if not GameState.has_flag("tutorial_shown"):
		GameState.set_flag("tutorial_shown", true)
		_show_tutorial()


func _show_tutorial() -> void:
	var lbl := Label.new()
	lbl.text = "Welcome home! Walk around with WASD.\nClick the Expedition Board on the wall to send stuffies on adventures.\nPet Penelope to boost her mood!"
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.add_theme_font_size_override("font_size", 18)
	var panel := PanelContainer.new()
	panel.add_child(lbl)
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.offset_left = -280.0
	panel.offset_right = 280.0
	panel.offset_top = -70.0
	panel.offset_bottom = 70.0
	_hud.add_child(panel)
	var timer := get_tree().create_timer(5.0)
	timer.timeout.connect(panel.queue_free)


func _connect_signals() -> void:
	GameState.expedition_completed.connect(_on_expedition_completed)
	GameState.stuffie_added.connect(_on_stuffie_added)
	GameState.room_unlocked.connect(_on_room_unlocked)
	GameState.coziness_changed.connect(_on_coziness_changed)
	GameState.mood_changed.connect(_on_penelope_mood_changed)


func _play_home_music() -> void:
	var hour: int = int(Time.get_datetime_dict_from_system().get("hour", 12))
	if hour >= 20 or hour < 6:
		SoundFx.play_music("home_evening")
	else:
		SoundFx.play_music("home_day")


func _refresh_doors() -> void:
	var all_doors := {
		"kitchen":    _door_kitchen,
		"workshop":   _door_workshop,
		"garden":     _door_garden,
		"tower":      _door_tower,
		"library":    _door_library,
		"guest_room": _door_guest_room,
		"attic":      _door_attic,
	}
	for room_name in all_doors:
		var door: Node3D = all_doors[room_name]
		if door:
			var locked := not GameState.is_room_unlocked(room_name)
			_set_door_locked(door, locked, room_name)


func _set_door_locked(door_node: Node3D, locked: bool, room: String) -> void:
	# The door node IS the Interactable
	if door_node.has_method("get_interact_label"):
		door_node.interaction_data["target_room"] = room
		door_node.interact_label = ("Locked — Upgrade Cottage" if locked else "Go to " + room.capitalize().replace("_", " "))


func _on_room_unlocked(room_name: String) -> void:
	_refresh_doors()
	_show_unlock_notification(room_name)


func _show_unlock_notification(room_name: String) -> void:
	var readable := room_name.capitalize().replace("_", " ")
	var notif_path := "res://scenes/ui/room_unlock_notif.tscn"
	if ResourceLoader.exists(notif_path):
		var notif: Node = load(notif_path).instantiate()
		_hud.add_child(notif)
		if notif.has_method("show_room"):
			notif.show_room(readable)


func _on_penelope_mood_changed(mood: float) -> void:
	# Adjust ambient light warmth based on Penelope's mood
	if _ambient_light:
		var t := mood / 100.0
		_ambient_light.light_color = Color(
			lerp(0.55, 1.0, t),
			lerp(0.40, 0.88, t),
			lerp(0.35, 0.75, t)
		)
		_ambient_light.light_energy = lerp(0.08, 0.22, t)


func _on_expedition_completed(eid: String, outcome: Dictionary) -> void:
	# Show memory panel
	if _memory_panel and _memory_panel.has_method("show_memory"):
		_memory_panel.show_memory(outcome)
	SoundFx.play_music("home_evening")


func _on_stuffie_added(stuffie_id: String) -> void:
	## New stuffie arrives — play arrival animation
	var arrival_path := "res://scenes/effects/stuffie_arrival.tscn"
	if ResourceLoader.exists(arrival_path):
		var fx: Node = load(arrival_path).instantiate()
		add_child(fx)
		if fx.has_method("play"):
			fx.play()


func _on_coziness_changed(score: float) -> void:
	_refresh_coziness_display()


func _refresh_coziness_display() -> void:
	if _coziness_meter and _coziness_meter.has_method("set_coziness"):
		_coziness_meter.set_coziness(GameState.get_coziness_score())


# ── Panel openers (called by interactables and HUD buttons) ──────────────────

func open_expedition_panel() -> void:
	if _expedition_board_ui:
		_expedition_board_ui.visible = true


func close_expedition_panel() -> void:
	if _expedition_board_ui:
		_expedition_board_ui.visible = false


func open_decor_panel() -> void:
	if _decor_panel:
		_decor_panel.visible = true


func open_stuffie_panel() -> void:
	if _stuffie_panel:
		_stuffie_panel.visible = true


func open_mission_panel() -> void:
	if _mission_panel:
		_mission_panel.visible = true


# ── Room Manager interface ────────────────────────────────────────────────────
func go_to_room(room_name: String) -> void:
	if not ROOM_SCENES.has(room_name):
		return
	if not GameState.is_room_unlocked(room_name):
		return
	StuffieManager.despawn_all()
	GameState.save_game()
	get_tree().change_scene_to_file(ROOM_SCENES[room_name])
