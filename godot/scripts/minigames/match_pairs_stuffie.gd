extends Control

## Minigame: Match Pairs — Stuffie Edition
## Instead of plain cards, each card shows a stuffie asking a question.
## Two stuffies are twins if they give matching answers. Memory game heart.

const GRID_COLS := 4
const GRID_ROWS := 3
const NUM_PAIRS := 6

const STUFFIE_PAIRS := [
	{
		"type": "bear",
		"question": "What do you dream about?",
		"answer": "Honey and warm blankets.",
		"color": Color(0.65, 0.42, 0.25),
	},
	{
		"type": "rabbit",
		"question": "What makes you happiest?",
		"answer": "Finding clover in the morning.",
		"color": Color(0.95, 0.90, 0.85),
	},
	{
		"type": "fox",
		"question": "What are you looking for?",
		"answer": "A warm fire and someone to talk to.",
		"color": Color(0.85, 0.45, 0.15),
	},
	{
		"type": "cat",
		"question": "What is your secret?",
		"answer": "I pretend to be napping but I'm listening.",
		"color": Color(0.55, 0.55, 0.60),
	},
	{
		"type": "elephant",
		"question": "What do you remember most?",
		"answer": "The sound of a child laughing.",
		"color": Color(0.60, 0.60, 0.70),
	},
	{
		"type": "owl",
		"question": "What do you know?",
		"answer": "That the night is not as dark as it seems.",
		"color": Color(0.70, 0.60, 0.45),
	},
]

@onready var _grid: GridContainer = $BG/VBox/Grid
@onready var _move_label: Label = $BG/VBox/Header/MoveLabel
@onready var _result_panel: Control = $BG/ResultPanel
@onready var _result_label: Label = $BG/ResultPanel/ResultText
@onready var _dialogue_box: Panel = $BG/DialogueBox
@onready var _dialogue_text: RichTextLabel = $BG/DialogueBox/Text

var _cards: Array = []
var _face_up: Array = []
var _matched: int = 0
var _moves: int = 0
var _can_flip: bool = true
var _flip_timer: float = 0.0
var _pending_hide: Array = []


func _ready() -> void:
	_result_panel.visible = false
	_dialogue_box.visible = false
	_build_grid()


func _build_grid() -> void:
	_grid.columns = GRID_COLS
	for child in _grid.get_children():
		child.queue_free()
	_cards.clear()
	_face_up.clear()
	_matched = 0
	_moves = 0
	_move_label.text = "Moves: 0"

	# Build shuffled card list
	var card_defs := []
	for pair in STUFFIE_PAIRS:
		card_defs.append(pair.duplicate())
		card_defs.append(pair.duplicate())
	card_defs.shuffle()

	for i in range(GRID_COLS * GRID_ROWS):
		if i >= card_defs.size():
			break
		var def: Dictionary = card_defs[i]
		var card := _create_card(i, def)
		_grid.add_child(card)
		_cards.append({"index": i, "def": def, "node": card, "face_up": false, "matched": false})


func _create_card(idx: int, def: Dictionary) -> Panel:
	var panel := Panel.new()
	panel.custom_minimum_size = Vector2(140, 160)

	var bg := ColorRect.new()
	bg.color = Color(0.25, 0.22, 0.30)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	panel.add_child(bg)

	var type_label := Label.new()
	type_label.text = def.get("type", "?").capitalize()
	type_label.add_theme_font_size_override("font_size", 14)
	type_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	type_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	type_label.visible = false
	type_label.name = "TypeLabel"
	panel.add_child(type_label)

	var back_label := Label.new()
	back_label.text = "?"
	back_label.add_theme_font_size_override("font_size", 48)
	back_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	back_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	back_label.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	back_label.name = "BackLabel"
	panel.add_child(back_label)

	panel.gui_input.connect(func(event: InputEvent): _on_card_input(idx, event))
	return panel


func _on_card_input(idx: int, event: InputEvent) -> void:
	if not _can_flip:
		return
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		return
	var card_data: Dictionary = _cards[idx]
	if card_data["face_up"] or card_data["matched"]:
		return
	if _face_up.size() >= 2:
		return
	_flip_card(idx, true)
	_face_up.append(idx)
	if _face_up.size() == 2:
		_moves += 1
		_move_label.text = "Moves: %d" % _moves
		_check_match()


func _flip_card(idx: int, face_up: bool) -> void:
	var card_data: Dictionary = _cards[idx]
	card_data["face_up"] = face_up
	var panel: Panel = card_data["node"]
	var back_label: Label = panel.get_node("BackLabel")
	var type_label: Label = panel.get_node("TypeLabel")
	var bg: ColorRect = panel.get_node_or_null("ColorRect") if panel.has_node("ColorRect") else null

	if face_up:
		back_label.visible = false
		type_label.visible = true
		type_label.text = card_data["def"]["type"].capitalize() + "\n\n\"" + card_data["def"]["question"] + "\""
		if bg:
			bg.color = card_data["def"]["color"]
		# Show dialogue box with answer
		_show_dialogue(card_data["def"]["question"], card_data["def"]["answer"])
	else:
		back_label.visible = true
		type_label.visible = false
		if bg:
			bg.color = Color(0.25, 0.22, 0.30)


func _show_dialogue(question: String, answer: String) -> void:
	_dialogue_box.visible = true
	_dialogue_text.text = "[b]%s[/b]\n\n[i]\"%s\"[/i]" % [question, answer]
	var tween := create_tween()
	tween.tween_property(_dialogue_box, "modulate:a", 1.0, 0.3)


func _check_match() -> void:
	_can_flip = false
	var idx_a: int = _face_up[0]
	var idx_b: int = _face_up[1]
	var def_a: Dictionary = _cards[idx_a]["def"]
	var def_b: Dictionary = _cards[idx_b]["def"]

	if def_a["type"] == def_b["type"] and def_a["answer"] == def_b["answer"]:
		# Match!
		_cards[idx_a]["matched"] = true
		_cards[idx_b]["matched"] = true
		_matched += 1
		SoundFx.play("match_success")
		_flash_matched(idx_a)
		_flash_matched(idx_b)
		_face_up.clear()
		_can_flip = true
		_dialogue_box.visible = false
		if _matched == NUM_PAIRS:
			await get_tree().create_timer(0.5).timeout
			_end_game()
	else:
		# No match — flip back after delay
		SoundFx.play("match_fail")
		_pending_hide = [idx_a, idx_b]
		await get_tree().create_timer(0.9).timeout
		_flip_card(_pending_hide[0], false)
		_flip_card(_pending_hide[1], false)
		_face_up.clear()
		_can_flip = true
		_dialogue_box.visible = false


func _flash_matched(idx: int) -> void:
	var panel: Panel = _cards[idx]["node"]
	var tween := create_tween()
	tween.tween_property(panel, "modulate", Color(1.0, 1.0, 0.5), 0.15)
	tween.tween_property(panel, "modulate", Color(0.8, 1.0, 0.8), 0.25)


func _end_game() -> void:
	var efficiency := clampf(1.0 - float(_moves - NUM_PAIRS) / 18.0, 0.2, 1.0)
	var coins := int(120.0 * efficiency * GameState.get_patch_coin_multiplier())
	GameState.earn_currency(coins)
	GameState.add_mood(8.0)
	GameState.record_minigame_played()
	GameState.save_game()
	_result_panel.visible = true
	_result_label.text = "All matched!\nMoves: %d\nEfficiency: %.0f%%\n+%d coins!" % [_moves, efficiency * 100.0, coins]
	SoundFx.play("ui_success")
	await get_tree().create_timer(3.5).timeout
	get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")
