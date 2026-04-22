extends Control

const PenelopeUiTheme := preload("res://scripts/ui/penelope_ui_theme.gd")


func _ready() -> void:
	theme = PenelopeUiTheme.build()


func _on_play_pressed() -> void:
	SoundFx.play_ui_click()
	get_tree().change_scene_to_file("res://scenes/home.tscn")


func _on_settings_pressed() -> void:
	SoundFx.play_ui_click()
	$SettingsPanel.visible = not $SettingsPanel.visible


func _on_quit_pressed() -> void:
	SoundFx.play_ui_click()
	get_tree().quit()


func _on_volume_slider_value_changed(value: float) -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(value))


func _on_fullscreen_toggle_toggled(toggled_on: bool) -> void:
	if toggled_on:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
