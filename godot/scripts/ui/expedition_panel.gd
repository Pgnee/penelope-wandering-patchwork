extends Control

## Expedition Planning Panel — shown when player interacts with the expedition board.
## Builds its own UI entirely in code; no separate .tscn required.

var _zone_list: VBoxContainer
var _stuffie_selector: GridContainer
var _send_button: Button
var _close_button: Button
var _success_label: Label
var _zone_desc: Label
var _active_list: VBoxContainer

var _selected_zone: String = ""
var _selected_stuffies: Array = []
var _list_refresh_timer: float = 0.0


func _ready() -> void:
	_build_ui()
	GameState.expedition_started.connect(_on_expedition_started)
	GameState.expedition_completed.connect(_on_expedition_completed)
	visible = false


func _build_ui() -> void:
	# Remove any nodes created by the .tscn file so we start fresh
	for c in get_children():
		c.free()
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(700, 560)

	var bg := PanelContainer.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var sty := StyleBoxFlat.new()
	sty.bg_color = Color(0.14, 0.09, 0.06, 0.96)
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

	# Header row
	var header := HBoxContainer.new()
	vbox.add_child(header)
	var title_lbl := Label.new()
	title_lbl.text = "✦ Expedition Board"
	title_lbl.add_theme_font_size_override("font_size", 22)
	title_lbl.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	title_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title_lbl)
	_close_button = Button.new()
	_close_button.text = "✕"
	_close_button.add_theme_font_size_override("font_size", 20)
	_close_button.pressed.connect(_close)
	header.add_child(_close_button)

	# Two-column layout
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 12)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(cols)

	# Left column — zones + active expeditions
	var left := VBoxContainer.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 6)
	cols.add_child(left)

	var zone_title := Label.new()
	zone_title.text = "Zones:"
	zone_title.add_theme_color_override("font_color", Color(0.9, 0.8, 0.5))
	left.add_child(zone_title)

	var zone_scroll := ScrollContainer.new()
	zone_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	zone_scroll.custom_minimum_size = Vector2(0, 160)
	left.add_child(zone_scroll)
	_zone_list = VBoxContainer.new()
	_zone_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	zone_scroll.add_child(_zone_list)

	_zone_desc = Label.new()
	_zone_desc.text = "Select a zone to see details."
	_zone_desc.autowrap_mode = TextServer.AUTOWRAP_WORD
	_zone_desc.add_theme_font_size_override("font_size", 13)
	_zone_desc.add_theme_color_override("font_color", Color(0.75, 0.72, 0.65))
	_zone_desc.custom_minimum_size = Vector2(0, 60)
	left.add_child(_zone_desc)

	var active_title := Label.new()
	active_title.text = "Active Expeditions:"
	active_title.add_theme_color_override("font_color", Color(0.6, 0.9, 0.6))
	left.add_child(active_title)

	var active_scroll := ScrollContainer.new()
	active_scroll.custom_minimum_size = Vector2(0, 80)
	left.add_child(active_scroll)
	_active_list = VBoxContainer.new()
	_active_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	active_scroll.add_child(_active_list)

	# Right column — stuffie selector
	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	cols.add_child(right)

	var stuffie_title := Label.new()
	stuffie_title.text = "Send Stuffies:"
	stuffie_title.add_theme_color_override("font_color", Color(0.9, 0.8, 0.5))
	right.add_child(stuffie_title)

	var stuffie_scroll := ScrollContainer.new()
	stuffie_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stuffie_scroll.custom_minimum_size = Vector2(0, 200)
	right.add_child(stuffie_scroll)
	_stuffie_selector = GridContainer.new()
	_stuffie_selector.columns = 1
	_stuffie_selector.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stuffie_scroll.add_child(_stuffie_selector)

	# Footer
	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 12)
	vbox.add_child(footer)

	_success_label = Label.new()
	_success_label.text = "Select a zone and stuffies."
	_success_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_success_label.add_theme_font_size_override("font_size", 14)
	footer.add_child(_success_label)

	_send_button = Button.new()
	_send_button.text = "Send on Expedition!"
	_send_button.add_theme_font_size_override("font_size", 15)
	_send_button.disabled = true
	_send_button.pressed.connect(_send_expedition)
	footer.add_child(_send_button)


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and visible:
		_rebuild()


func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			_close()
			get_viewport().set_input_as_handled()


func _rebuild() -> void:
	_build_zone_list()
	_build_stuffie_selector()
	_build_active_list()
	_selected_zone = ""
	_selected_stuffies = []
	_update_send_button()


func _build_zone_list() -> void:
	for child in _zone_list.get_children():
		child.queue_free()
	for zone_id in GameState.ZONE_DEFS.keys():
		var zone: Dictionary = GameState.ZONE_DEFS[zone_id]
		var unlock_cond: String = zone.get("unlock_condition", "")
		if unlock_cond != "" and not _check_unlock_condition(unlock_cond):
			continue
		var btn := Button.new()
		var stars: String = "★".repeat(int(zone.get("stars", 1)))
		var hours: float = float(zone.get("time_hours", 2.0))
		btn.text = "%s  %s  (%.0fh)" % [zone.get("name", zone_id), stars, hours]
		btn.flat = false
		btn.pressed.connect(func(): _select_zone(zone_id))
		_zone_list.add_child(btn)


func _check_unlock_condition(cond: String) -> bool:
	if cond.begins_with("lore_"):
		return GameState.lore_fragments.size() >= int(cond.substr(5))
	if cond.begins_with("level_"):
		return GameState.get_cottage_level() >= int(cond.substr(6))
	return true


func _select_zone(zone_id: String) -> void:
	_selected_zone = zone_id
	var zone: Dictionary = GameState.ZONE_DEFS.get(zone_id, {})
	_zone_desc.text = _build_zone_desc(zone_id, zone)
	var keys := GameState.ZONE_DEFS.keys()
	var i := 0
	for child in _zone_list.get_children():
		if child is Button and i < keys.size():
			child.modulate = Color.WHITE if keys[i] != zone_id else Color(1.0, 0.95, 0.6)
			i += 1
	_update_send_button()


func _build_zone_desc(zone_id: String, zone: Dictionary) -> String:
	var bonus_trait: String = zone.get("bonus_trait", "")
	var rewards: Array = zone.get("rewards", [])
	return "Bonus: %s trait (+%d%%)\nRewards: %s\nMin team: %d" % [
		bonus_trait.capitalize(),
		int((float(zone.get("bonus_multiplier", 1.0)) - 1.0) * 100),
		", ".join(rewards),
		int(zone.get("min_stuffies", 1)),
	]


func _build_stuffie_selector() -> void:
	for child in _stuffie_selector.get_children():
		child.queue_free()
	var available := GameState.get_available_stuffies()
	if available.is_empty():
		var lbl := Label.new(); lbl.text = "No stuffies available yet."
		_stuffie_selector.add_child(lbl)
		return
	for sid in available:
		var s: Dictionary = GameState.get_stuffie(sid)
		var btn := CheckButton.new()
		var mood := float(s.get("mood", 50.0))
		var hearts := "♥".repeat(int(mood / 34.0) + 1)
		btn.text = "%s (%s)  %s  Lv%d  %s" % [
			s.get("name", "?"), s.get("type", "?").capitalize(),
			hearts, int(s.get("skill_level", 1)), s.get("stuffie_trait", "?").capitalize(),
		]
		btn.toggled.connect(func(on: bool): _toggle_stuffie(sid, on))
		_stuffie_selector.add_child(btn)


func _toggle_stuffie(sid: String, selected: bool) -> void:
	if selected and not sid in _selected_stuffies:
		_selected_stuffies.append(sid)
	elif not selected and sid in _selected_stuffies:
		_selected_stuffies.erase(sid)
	_update_send_button()


func _update_send_button() -> void:
	if _selected_zone.is_empty() or _selected_stuffies.is_empty():
		_send_button.disabled = true
		_success_label.text = "Select a zone and stuffies."
		_success_label.modulate = Color.WHITE
		return
	var check := GameState.can_start_expedition(_selected_zone, _selected_stuffies)
	_send_button.disabled = not check["ok"]
	if check["ok"]:
		var pct := _estimate_success()
		_success_label.text = "Success chance: ~%d%%" % int(pct * 100)
		_success_label.modulate = _chance_color(pct)
	else:
		_success_label.text = check["reason"]
		_success_label.modulate = Color(1.0, 0.4, 0.4)


func _estimate_success() -> float:
	var zone: Dictionary = GameState.ZONE_DEFS.get(_selected_zone, {})
	var base: float = float(zone.get("base_success", 0.5))
	var coziness_bonus := GameState.get_expedition_success_bonus()
	var bonus_trait: String = zone.get("bonus_trait", "")
	var trait_bonus := 0.0
	var skill_bonus := 0.0
	for sid in _selected_stuffies:
		if GameState.stuffie_roster.has(sid):
			var sr: Dictionary = GameState.stuffie_roster[sid]
			if sr.get("stuffie_trait", "") == bonus_trait:
				trait_bonus += 0.05
			skill_bonus += float(sr.get("skill_level", 1)) * 0.02
	return clampf(base + coziness_bonus + trait_bonus + skill_bonus, 0.0, 0.98)


func _chance_color(pct: float) -> Color:
	if pct >= 0.75: return Color(0.4, 0.9, 0.4)
	if pct >= 0.50: return Color(0.95, 0.85, 0.3)
	return Color(0.95, 0.4, 0.4)


func _send_expedition() -> void:
	if _selected_zone.is_empty() or _selected_stuffies.is_empty():
		return
	var eid := GameState.start_expedition(_selected_zone, _selected_stuffies.duplicate())
	if eid.is_empty():
		return
	_rebuild()
	SoundFx.play("expedition_depart")
	get_tree().call_group("living_room_ui", "close_expedition_panel")


func _build_active_list() -> void:
	for child in _active_list.get_children():
		child.queue_free()
	if GameState.active_expeditions.is_empty():
		var lbl := Label.new(); lbl.text = "No active expeditions."
		lbl.modulate = Color(0.6, 0.6, 0.6)
		_active_list.add_child(lbl)
		return
	for eid in GameState.active_expeditions.keys():
		var exp: Dictionary = GameState.active_expeditions[eid]
		var zone: Dictionary = GameState.ZONE_DEFS.get(exp.get("zone_id", ""), {})
		var remaining: float = float(exp.get("time_remaining", 0.0))
		var total: float = float(exp.get("time_total", 1.0))
		var progress: float = clampf(1.0 - remaining / maxf(total, 1.0), 0.0, 1.0)
		var names := []
		for sid in exp.get("stuffie_ids", []):
			if GameState.stuffie_roster.has(sid):
				names.append(GameState.stuffie_roster[sid].get("name", "?"))
		var time_str := "%02d:%02d" % [int(remaining) / 60, int(remaining) % 60]
		var vbox := VBoxContainer.new()
		_active_list.add_child(vbox)
		var row := Label.new()
		row.text = "%s → %s  (%s left)" % [", ".join(names), zone.get("name", "?"), time_str]
		row.modulate = Color(0.4, 1.0, 0.5) if progress >= 0.85 else (Color(1.0, 0.95, 0.4) if progress >= 0.5 else Color(1.0, 0.78, 0.4))
		vbox.add_child(row)
		var pbar := ProgressBar.new()
		pbar.max_value = 1.0; pbar.value = progress
		pbar.custom_minimum_size = Vector2(0, 10); pbar.show_percentage = false
		vbox.add_child(pbar)


func _process(delta: float) -> void:
	if not visible or GameState.active_expeditions.is_empty():
		return
	_list_refresh_timer -= delta
	if _list_refresh_timer <= 0.0:
		_list_refresh_timer = 1.0
		_build_active_list()


func _on_expedition_started(_eid: String) -> void:
	if visible: _build_active_list()


func _on_expedition_completed(_eid: String, _outcome: Dictionary) -> void:
	if visible:
		_build_active_list()
		_build_stuffie_selector()


func _close() -> void:
	visible = false
