extends Node3D

## Base class for all cottage rooms.
## Handles: back-to-living-room navigation, room name display, stuffie spawning,
##          ambient lighting from Penelope mood, door management.

class_name RoomBase

@export var room_name_display: String = "Room"
@export var music_track: String = "home_day"

@onready var _hud: CanvasLayer = $HUD if has_node("HUD") else null


func _ready() -> void:
	add_to_group("room_manager")
	_init_room()
	_update_ambient_for_mood(GameState.get_mood())
	GameState.mood_changed.connect(_update_ambient_for_mood)
	if _hud and _hud.has_method("set_room_name"):
		_hud.set_room_name(room_name_display)
	SoundFx.play_music(music_track)
	# Wire back button (present in all room HUDs)
	var back_btn := get_node_or_null("HUD/BackBtn")
	if back_btn:
		back_btn.pressed.connect(func(): go_to_room("living_room"))


func _init_room() -> void:
	pass  # Override in subclass for room-specific setup


func _update_ambient_for_mood(mood: float) -> void:
	var light := get_node_or_null("Lighting/AmbientFill")
	if light and light is OmniLight3D:
		var t := mood / 100.0
		light.light_color = Color(
			lerp(0.55, 1.0, t),
			lerp(0.40, 0.88, t),
			lerp(0.35, 0.75, t)
		)
		light.light_energy = lerp(0.5, 1.2, t)


func go_to_room(target_room: String) -> void:
	if target_room == "living_room":
		GameState.save_game()
		StuffieManager.despawn_all()
		get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")
		return
	var room_scenes := {
		"kitchen":    "res://scenes/cottage/kitchen.tscn",
		"garden":     "res://scenes/cottage/garden.tscn",
		"workshop":   "res://scenes/cottage/workshop.tscn",
		"library":    "res://scenes/cottage/library.tscn",
		"guest_room": "res://scenes/cottage/guest_room.tscn",
		"attic":      "res://scenes/cottage/attic.tscn",
		"tower":      "res://scenes/cottage/tower.tscn",
	}
	if room_scenes.has(target_room) and GameState.is_room_unlocked(target_room):
		GameState.save_game()
		StuffieManager.despawn_all()
		get_tree().change_scene_to_file(room_scenes[target_room])
