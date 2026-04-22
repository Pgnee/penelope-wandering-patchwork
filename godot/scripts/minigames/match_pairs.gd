extends Control

## Match Pairs — memory card minigame.
## 4x3 grid of face-down cards (6 pairs). Flip two at a time; matched pairs
## stay revealed. Clear the board to win. Fewer moves = bigger payout.

const COLS := 4
const ROWS := 3
const PAIR_COUNT := 6  # COLS * ROWS / 2
const CARD_SIZE := Vector2(100, 120)
const CARD_GAP := 12.0
const FLIP_DELAY := 0.8
const BASE_REWARD := 120
const MOOD_BONUS := 8.0

const SYMBOLS := ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]

var cards: Array = []           # flat array of {btn, symbol, revealed, matched}
var first_pick: int = -1
var second_pick: int = -1
var moves: int = 0
var matches_found: int = 0
var input_locked: bool = false
var game_over: bool = false

var moves_label: Label
var grid_container: Control
var results_panel: PanelContainer
var results_label: Label


func _ready() -> void:
	moves_label = $HUD/MovesLabel
	grid_container = $GridArea
	results_panel = $ResultsPanel
	results_label = $ResultsPanel/VBox/ResultsLabel
	results_panel.visible = false
	_build_board()


func _build_board() -> void:
	# pick symbols and duplicate for pairs, then shuffle
	var symbols_pool: Array = SYMBOLS.slice(0, PAIR_COUNT)
	var deck: Array = []
	for s in symbols_pool:
		deck.append(s)
		deck.append(s)
	deck.shuffle()

	var total_w: float = COLS * CARD_SIZE.x + (COLS - 1) * CARD_GAP
	var total_h: float = ROWS * CARD_SIZE.y + (ROWS - 1) * CARD_GAP
	var origin := Vector2(
		(grid_container.size.x - total_w) / 2.0,
		(grid_container.size.y - total_h) / 2.0
	)
	# Vector2.max() is Godot 4.3+; use component-wise max for 4.2 compatibility.
	origin = Vector2(maxf(origin.x, 0.0), maxf(origin.y, 0.0))

	for i in range(deck.size()):
		var col: int = i % COLS
		var row: int = i / COLS
		var btn := Button.new()
		btn.custom_minimum_size = CARD_SIZE
		btn.size = CARD_SIZE
		btn.position = origin + Vector2(
			col * (CARD_SIZE.x + CARD_GAP),
			row * (CARD_SIZE.y + CARD_GAP)
		)
		btn.text = "?"
		btn.add_theme_font_size_override("font_size", 28)
		btn.pressed.connect(_on_card_pressed.bind(i))
		grid_container.add_child(btn)

		cards.append({
			"btn": btn,
			"symbol": deck[i],
			"revealed": false,
			"matched": false,
		})


func _on_card_pressed(index: int) -> void:
	if input_locked or game_over:
		return
	var card: Dictionary = cards[index]
	if card["revealed"] or card["matched"]:
		return

	_reveal(index)

	if first_pick == -1:
		first_pick = index
	elif second_pick == -1:
		second_pick = index
		moves += 1
		moves_label.text = "Moves: %d" % moves
		_evaluate_pair()


func _reveal(index: int) -> void:
	cards[index]["revealed"] = true
	cards[index]["btn"].text = cards[index]["symbol"]


func _hide(index: int) -> void:
	cards[index]["revealed"] = false
	cards[index]["btn"].text = "?"


func _evaluate_pair() -> void:
	if cards[first_pick]["symbol"] == cards[second_pick]["symbol"]:
		cards[first_pick]["matched"] = true
		cards[second_pick]["matched"] = true
		cards[first_pick]["btn"].disabled = true
		cards[second_pick]["btn"].disabled = true
		matches_found += 1
		first_pick = -1
		second_pick = -1
		if matches_found >= PAIR_COUNT:
			_end_game()
	else:
		input_locked = true
		var tw := create_tween()
		tw.tween_interval(FLIP_DELAY)
		tw.tween_callback(func():
			_hide(first_pick)
			_hide(second_pick)
			first_pick = -1
			second_pick = -1
			input_locked = false
		)


func _end_game() -> void:
	game_over = true
	var efficiency := clampf(1.0 - float(moves - PAIR_COUNT) / float(PAIR_COUNT * 3), 0.2, 1.0)
	var coins := int(ceilf(BASE_REWARD * efficiency * GameState.get_patch_coin_multiplier()))
	GameState.earn_currency(coins)
	GameState.add_mood(MOOD_BONUS)
	GameState.record_minigame_played()

	results_label.text = "All matched in %d moves!\nEarned %d coins." % [moves, coins]
	results_panel.visible = true
	SoundFx.play_ui_success()


func _on_back_pressed() -> void:
	SoundFx.play_ui_click()
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/home.tscn")
