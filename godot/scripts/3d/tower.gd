extends "res://scripts/3d/room_base.gd"

## Tower room controller — the expedition planning hub.
## Has a telescope and the 3D world map diorama.
## Also shows expedition history and story beat progress.

@onready var _world_map_btn: Button = $HUD/WorldMapBtn
@onready var _telescope_interact: Node3D = $Props/Telescope
@onready var _story_label: RichTextLabel = $HUD/StoryPanel/VBox/StoryText
@onready var _beat_progress: ProgressBar = $HUD/StoryPanel/VBox/BeatProgress
@onready var _expedition_board: Node3D = $Props/ExpeditionBoard


func _init_room() -> void:
	room_name_display = "Tower"
	music_track = "tower_ambient"
	if _world_map_btn:
		_world_map_btn.pressed.connect(_open_world_map)
	_refresh_story_panel()
	LoreSystem.fragment_collected.connect(func(_id): _refresh_story_panel())


func _open_world_map() -> void:
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/world_map.tscn")


func _refresh_story_panel() -> void:
	var beat := LoreSystem.get_current_story_beat()
	if _story_label:
		if beat >= 0:
			_story_label.text = "[b]What you know:[/b]\n\n" + LoreSystem.get_story_beat_text(beat)
		else:
			_story_label.text = "[i]The patchwork world awaits. Send stuffies to learn its secrets.[/i]"
	if _beat_progress:
		_beat_progress.max_value = LoreSystem.STORY_BEATS.size()
		_beat_progress.value = beat + 1
