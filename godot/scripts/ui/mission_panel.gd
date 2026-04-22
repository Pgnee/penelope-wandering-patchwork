extends Control

## Mission Panel — shows active and completed missions with progress.
## Builds its UI entirely in code; no separate .tscn required.

var _active_list: VBoxContainer
var _completed_list: VBoxContainer
var _close_btn: Button
var _coziness_hint: Label
var _tab_active: Button
var _tab_done: Button


func _ready() -> void:
	_build_ui()
	GameState.mission_completed.connect(func(_id): _rebuild())
	visible = false


func _build_ui() -> void:
	for c in get_children():
		c.free()
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(560, 480)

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
	title_lbl.text = "✦ Missions"
	title_lbl.add_theme_font_size_override("font_size", 22)
	title_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_lbl)
	_close_btn = Button.new()
	_close_btn.text = "✕"
	_close_btn.add_theme_font_size_override("font_size", 20)
	_close_btn.pressed.connect(func(): visible = false)
	header.add_child(_close_btn)

	# Tabs
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 4)
	vbox.add_child(tabs)
	_tab_active = Button.new()
	_tab_active.text = "Active"
	_tab_active.pressed.connect(func(): _show_tab("active"))
	tabs.add_child(_tab_active)
	_tab_done = Button.new()
	_tab_done.text = "Completed"
	_tab_done.pressed.connect(func(): _show_tab("done"))
	tabs.add_child(_tab_done)

	# Content area
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)

	var content := VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 6)
	scroll.add_child(content)

	_active_list = VBoxContainer.new()
	_active_list.add_theme_constant_override("separation", 4)
	content.add_child(_active_list)

	_completed_list = VBoxContainer.new()
	_completed_list.add_theme_constant_override("separation", 4)
	content.add_child(_completed_list)

	# Coziness hint
	_coziness_hint = Label.new()
	_coziness_hint.add_theme_font_size_override("font_size", 13)
	_coziness_hint.add_theme_color_override("font_color", Color(0.75, 0.88, 0.65))
	vbox.add_child(_coziness_hint)


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and visible:
		_rebuild()
		_show_tab("active")


func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			visible = false
			get_viewport().set_input_as_handled()


func _rebuild() -> void:
	_build_active()
	_build_completed()
	_update_cozy_hint()


func _build_active() -> void:
	if _active_list == null:
		return
	for child in _active_list.get_children():
		child.queue_free()
	var active := GameState.get_active_missions()
	if active.is_empty():
		var lbl := Label.new()
		lbl.text = "All missions complete! More coming soon."
		lbl.modulate = Color(0.7, 0.9, 0.7)
		_active_list.add_child(lbl)
		return
	for m in active:
		var data: Dictionary = m["data"]
		var row := HBoxContainer.new()
		var desc := Label.new()
		desc.text = data.get("description", "?")
		desc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		desc.autowrap_mode = TextServer.AUTOWRAP_WORD
		row.add_child(desc)
		var reward := Label.new()
		reward.text = "💰%d" % int(data.get("reward", 0))
		reward.modulate = Color(1.0, 0.85, 0.3)
		row.add_child(reward)
		_active_list.add_child(row)


func _build_completed() -> void:
	if _completed_list == null:
		return
	for child in _completed_list.get_children():
		child.queue_free()
	if GameState.completed_missions.is_empty():
		var lbl := Label.new()
		lbl.text = "Nothing completed yet."
		lbl.modulate = Color(0.6, 0.6, 0.6)
		_completed_list.add_child(lbl)
		return
	for mid in GameState.completed_missions:
		if GameState.missions.has(mid):
			var lbl := Label.new()
			lbl.text = "✓ " + GameState.missions[mid].get("description", mid)
			lbl.modulate = Color(0.7, 1.0, 0.7)
			_completed_list.add_child(lbl)


func _update_cozy_hint() -> void:
	if _coziness_hint == null:
		return
	var score := GameState.get_coziness_score()
	var bonus := GameState.get_expedition_success_bonus()
	_coziness_hint.text = "✦ Coziness: %.0f — Expedition bonus: +%.0f%%" % [score, bonus * 100.0]


func _show_tab(tab: String) -> void:
	if _active_list: _active_list.visible = tab == "active"
	if _completed_list: _completed_list.visible = tab == "done"
