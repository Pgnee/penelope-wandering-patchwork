extends Control

## Patch the Tear — timing / reflex minigame.
## Tears (colored circles) spawn randomly. Click them before time runs out.
## Score determines currency reward; mood always gets a small boost.

const GAME_DURATION := 30.0
const SPAWN_INTERVAL_START := 1.4
const SPAWN_INTERVAL_MIN := 0.6
const TEAR_LIFETIME := 3.0
const REWARD_PER_PATCH := 5
const MOOD_BONUS := 5.0

var time_left: float = GAME_DURATION
var score: int = 0
var spawn_timer: float = 0.0
var game_active: bool = true

var timer_label: Label
var score_label: Label
var game_area: Control
var results_panel: PanelContainer
var results_label: Label


func _ready() -> void:
	timer_label = $HUD/TimerLabel
	score_label = $HUD/ScoreLabel
	game_area = $GameArea
	results_panel = $ResultsPanel
	results_label = $ResultsPanel/VBox/ResultsLabel
	results_panel.visible = false
	_update_hud()


func _process(delta: float) -> void:
	if not game_active:
		return

	time_left -= delta
	spawn_timer -= delta

	if time_left <= 0.0:
		_end_game()
		return

	if spawn_timer <= 0.0:
		_spawn_tear()
		var progress := 1.0 - (time_left / GAME_DURATION)
		spawn_timer = lerpf(SPAWN_INTERVAL_START, SPAWN_INTERVAL_MIN, progress)

	_update_hud()


func _update_hud() -> void:
	timer_label.text = "Time: %d" % ceili(time_left)
	score_label.text = "Patched: %d" % score


func _spawn_tear() -> void:
	var area_size := game_area.size
	var tear := Button.new()
	tear.custom_minimum_size = Vector2(52, 52)
	tear.text = "!"
	tear.add_theme_font_size_override("font_size", 26)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.98, 0.45, 0.55, 1.0)
	sb.border_color = Color(1.0, 0.95, 0.75, 1.0)
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(10)
	tear.add_theme_stylebox_override("normal", sb)
	var sb_h := sb.duplicate()
	sb_h.bg_color = Color(1.0, 0.55, 0.65, 1.0)
	tear.add_theme_stylebox_override("hover", sb_h)
	var sb_p := sb.duplicate()
	sb_p.bg_color = Color(0.85, 0.35, 0.5, 1.0)
	tear.add_theme_stylebox_override("pressed", sb_p)
	tear.add_theme_color_override("font_color", Color(0.25, 0.08, 0.12, 1.0))
	tear.add_theme_color_override("font_hover_color", Color(0.15, 0.05, 0.1, 1.0))
	tear.add_theme_color_override("font_pressed_color", Color(0.1, 0.02, 0.06, 1.0))

	var x := randf_range(16.0, area_size.x - 64.0)
	var y := randf_range(16.0, area_size.y - 64.0)
	tear.position = Vector2(x, y)
	tear.size = Vector2(52, 52)

	tear.pressed.connect(_on_tear_pressed.bind(tear))
	game_area.add_child(tear)

	# auto-remove after lifetime
	var tw := create_tween()
	tw.tween_interval(TEAR_LIFETIME)
	tw.tween_callback(func():
		if is_instance_valid(tear) and tear.is_inside_tree():
			tear.queue_free()
	)


func _on_tear_pressed(tear: Button) -> void:
	if not game_active:
		return
	score += 1
	_update_hud()

	# satisfying scale-down before removal
	var tw := create_tween()
	tear.disabled = true
	tw.tween_property(tear, "scale", Vector2(0.0, 0.0), 0.12)
	tw.tween_callback(tear.queue_free)


func _end_game() -> void:
	game_active = false
	time_left = 0.0
	_update_hud()

	# clear remaining tears
	for child in game_area.get_children():
		if child is Button:
			child.queue_free()

	var coins := int(ceilf(float(score * REWARD_PER_PATCH) * GameState.get_patch_coin_multiplier()))
	GameState.earn_currency(coins)
	GameState.add_mood(MOOD_BONUS)
	GameState.record_minigame_played()

	results_label.text = "Patched %d tears!\nEarned %d coins." % [score, coins]
	results_panel.visible = true
	SoundFx.play_ui_success()


func _on_back_pressed() -> void:
	SoundFx.play_ui_click()
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/home.tscn")
