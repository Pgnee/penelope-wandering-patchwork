extends Control

## Stuffie Roster Panel — view all recruited stuffies, their stats, care actions.
## Builds its UI entirely in code; no separate .tscn required.

var _list: VBoxContainer
var _detail_box: PanelContainer
var _detail_name: Label
var _detail_stats: RichTextLabel
var _pet_btn: Button
var _feed_btn: Button
var _close_btn: Button

var _selected_sid: String = ""


func _ready() -> void:
	_build_ui()
	GameState.stuffie_added.connect(func(_id): _rebuild())
	GameState.stuffie_mood_changed.connect(func(_id, _m): _rebuild())
	visible = false


func _build_ui() -> void:
	for c in get_children():
		c.free()
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(600, 500)

	var bg := PanelContainer.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var sty := StyleBoxFlat.new()
	sty.bg_color = Color(0.12, 0.09, 0.06, 0.96)
	sty.corner_radius_top_left = 10; sty.corner_radius_top_right = 10
	sty.corner_radius_bottom_left = 10; sty.corner_radius_bottom_right = 10
	sty.border_width_top = 2; sty.border_width_bottom = 2
	sty.border_width_left = 2; sty.border_width_right = 2
	sty.border_color = Color(0.72, 0.55, 0.25)
	bg.add_theme_stylebox_override("panel", sty)
	add_child(bg)

	var vbox := VBoxContainer.new()
	vbox.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vbox.add_theme_constant_override("separation", 8)
	bg.add_child(vbox)

	# Header
	var header := HBoxContainer.new()
	vbox.add_child(header)
	var title_lbl := Label.new()
	title_lbl.text = "🧸 Stuffie Family"
	title_lbl.add_theme_font_size_override("font_size", 22)
	title_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_lbl)
	_close_btn = Button.new()
	_close_btn.text = "✕"
	_close_btn.add_theme_font_size_override("font_size", 20)
	_close_btn.pressed.connect(func(): visible = false)
	header.add_child(_close_btn)

	# Two-column layout
	var cols := HBoxContainer.new()
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cols.add_theme_constant_override("separation", 12)
	vbox.add_child(cols)

	# Left — stuffie list
	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cols.add_child(scroll)
	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list.add_theme_constant_override("separation", 4)
	scroll.add_child(_list)

	# Right — detail box
	_detail_box = PanelContainer.new()
	_detail_box.custom_minimum_size = Vector2(240, 0)
	_detail_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_detail_box.visible = false
	cols.add_child(_detail_box)

	var detail_vbox := VBoxContainer.new()
	detail_vbox.add_theme_constant_override("separation", 8)
	_detail_box.add_child(detail_vbox)

	_detail_name = Label.new()
	_detail_name.add_theme_font_size_override("font_size", 16)
	_detail_name.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	_detail_name.autowrap_mode = TextServer.AUTOWRAP_WORD
	detail_vbox.add_child(_detail_name)

	_detail_stats = RichTextLabel.new()
	_detail_stats.bbcode_enabled = true
	_detail_stats.fit_content = true
	_detail_stats.size_flags_vertical = Control.SIZE_EXPAND_FILL
	detail_vbox.add_child(_detail_stats)

	var btn_row := HBoxContainer.new()
	detail_vbox.add_child(btn_row)

	_pet_btn = Button.new()
	_pet_btn.text = "Pet ♥"
	_pet_btn.pressed.connect(_pet_selected)
	btn_row.add_child(_pet_btn)

	_feed_btn = Button.new()
	_feed_btn.text = "Feed"
	_feed_btn.pressed.connect(_feed_selected)
	btn_row.add_child(_feed_btn)


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and visible:
		_rebuild()


func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			visible = false
			get_viewport().set_input_as_handled()


func _rebuild() -> void:
	for child in _list.get_children():
		child.queue_free()
	if GameState.stuffie_roster.is_empty():
		var lbl := Label.new()
		lbl.text = "No stuffies yet!\nComplete expeditions to rescue them."
		lbl.modulate = Color(0.75, 0.72, 0.65)
		_list.add_child(lbl)
		_detail_box.visible = false
		return
	for sid in GameState.stuffie_roster.keys():
		var s: Dictionary = GameState.stuffie_roster[sid]
		var btn := Button.new()
		var mood := float(s.get("mood", 50.0))
		var hearts := "♥".repeat(int(mood / 34.0) + 1)
		var on_exp: bool = s.get("on_expedition", false)
		btn.text = "%s  %s  %s  %s" % [
			s.get("name", "?"), s.get("type", "?").capitalize(),
			hearts, "✈ Away" if on_exp else "🏠 Home",
		]
		btn.pressed.connect(func(): _select_stuffie(sid))
		_list.add_child(btn)


func _select_stuffie(sid: String) -> void:
	_selected_sid = sid
	_detail_box.visible = true
	_refresh_detail()


func _refresh_detail() -> void:
	if _selected_sid.is_empty() or not GameState.stuffie_roster.has(_selected_sid):
		return
	var s: Dictionary = GameState.stuffie_roster[_selected_sid]
	_detail_name.text = "%s the %s" % [s.get("name", "?"), s.get("type", "?").capitalize()]
	var mood := float(s.get("mood", 50.0))
	var energy := float(s.get("energy", 100.0))
	var bond := int(s.get("bond_penelope", 1))
	var skill := int(s.get("skill_level", 1))
	var exps := int(s.get("expeditions_survived", 0))
	_detail_stats.text = (
		"[b]Trait:[/b] %s\n[b]Quirk:[/b] %s\n" +
		"[b]Mood:[/b] %.0f  [b]Energy:[/b] %.0f\n" +
		"[b]Bond:[/b] %s\n[b]Skill:[/b] %d  [b]Expeditions:[/b] %d"
	) % [
		s.get("stuffie_trait", "?").capitalize(),
		s.get("quirk", "curious").replace("_", " ").capitalize(),
		mood, energy, "♥".repeat(bond), skill, exps,
	]
	var on_exp: bool = s.get("on_expedition", false)
	if _pet_btn: _pet_btn.disabled = on_exp
	if _feed_btn:
		_feed_btn.disabled = on_exp or GameState.get_material(GameState.MATERIAL_COTTON) < 1
		_feed_btn.text = "Feed (%d cotton)" % GameState.get_material(GameState.MATERIAL_COTTON)


func _pet_selected() -> void:
	GameState.pet_stuffie(_selected_sid)
	SoundFx.play("pet_penelope")
	_refresh_detail()


func _feed_selected() -> void:
	if GameState.feed_stuffie(_selected_sid):
		SoundFx.play("chore_done")
	_refresh_detail()
