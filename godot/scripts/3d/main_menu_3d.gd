extends Node3D

## 3D Main Menu — animated cottage exterior.
## Penelope waves from the window. Warm ambient lighting.

@onready var _play_btn:     Button = $HUD/MenuPanel/VBox/PlayBtn
@onready var _settings_btn: Button = $HUD/MenuPanel/VBox/SettingsBtn
@onready var _quit_btn:     Button = $HUD/MenuPanel/VBox/QuitBtn
@onready var _settings_panel: Control = $HUD/SettingsPanel
@onready var _vol_sfx:     HSlider = $HUD/SettingsPanel/VBox/VolSFX
@onready var _vol_music:   HSlider = $HUD/SettingsPanel/VBox/VolMusic
@onready var _fullscreen:  CheckButton = $HUD/SettingsPanel/VBox/Fullscreen
@onready var _penelope_wave: AnimationPlayer = $CottageExterior/PenelopeWindow/AnimPlayer

const SETTINGS_PATH := "user://settings.cfg"


func _ready() -> void:
	_play_btn.pressed.connect(_start_game)
	_settings_btn.pressed.connect(_toggle_settings)
	_quit_btn.pressed.connect(get_tree().quit)
	_settings_panel.visible = false

	_load_settings()

	if _vol_sfx:
		_vol_sfx.value_changed.connect(func(v): SoundFx.set_sfx_volume(v))
	if _vol_music:
		_vol_music.value_changed.connect(func(v): SoundFx.set_music_volume(v))
	if _fullscreen:
		_fullscreen.toggled.connect(_set_fullscreen)

	SoundFx.play_music("home_evening")

	# Animate cottage exterior
	if _penelope_wave and _penelope_wave.has_animation("wave"):
		_penelope_wave.play("wave")


func _start_game() -> void:
	SoundFx.play("ui_click")
	CharacterData.load_data()
	if not CharacterData.character_created_flag:
		get_tree().change_scene_to_file("res://scenes/character_creator.tscn")
	else:
		get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")


func _toggle_settings() -> void:
	SoundFx.play("ui_click")
	_settings_panel.visible = not _settings_panel.visible


func _set_fullscreen(on: bool) -> void:
	DisplayServer.window_set_mode(
		DisplayServer.WINDOW_MODE_FULLSCREEN if on else DisplayServer.WINDOW_MODE_WINDOWED
	)
	_save_settings()


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	var sfx_vol := float(cfg.get_value("audio", "sfx_volume", 0.8))
	var music_vol := float(cfg.get_value("audio", "music_volume", 0.6))
	var fs: bool = cfg.get_value("display", "fullscreen", false)
	SoundFx.set_sfx_volume(sfx_vol)
	SoundFx.set_music_volume(music_vol)
	if _vol_sfx: _vol_sfx.value = sfx_vol
	if _vol_music: _vol_music.value = music_vol
	if _fullscreen: _fullscreen.button_pressed = fs
	if fs:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)


func _save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "sfx_volume", _vol_sfx.value if _vol_sfx else 0.8)
	cfg.set_value("audio", "music_volume", _vol_music.value if _vol_music else 0.6)
	cfg.set_value("display", "fullscreen", _fullscreen.button_pressed if _fullscreen else false)
	cfg.save(SETTINGS_PATH)
