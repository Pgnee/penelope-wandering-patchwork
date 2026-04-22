extends CanvasLayer
## First-play tutorial overlay — shown once, dismissed on any key/click.
## Teaches: movement, interact, stuffies, missions, decorate mode.

const SAVE_KEY := "tutorial_shown"

var _panel: PanelContainer
var _page: int = 0
var _pages: Array[Dictionary] = []

func _ready() -> void:
	# Don't show if already seen
	if _already_shown():
		queue_free()
		return
	_build_pages()
	_build_ui()
	_show_page(0)


func _already_shown() -> bool:
	if not FileAccess.file_exists("user://tutorial.json"):
		return false
	var f := FileAccess.open("user://tutorial.json", FileAccess.READ)
	if f == null:
		return false
	var d: Variant = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		return bool((d as Dictionary).get(SAVE_KEY, false))
	return false


func _mark_shown() -> void:
	var f := FileAccess.open("user://tutorial.json", FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify({SAVE_KEY: true}))


func _build_pages() -> void:
	_pages = [
		{
			"icon": "✦",
			"title": "Welcome to Penelope's Cottage!",
			"body": "This is your cozy home. Explore every room,\ncollect materials, and make it your own.",
		},
		{
			"icon": "🎮",
			"title": "Moving Around",
			"body": "WASD  –  Walk\nLeft Click or E  –  Interact with glowing objects\nYou can reach doors, chore spots, and furniture.",
		},
		{
			"icon": "🧸",
			"title": "Your Stuffie Friends",
			"body": "Stuffies live in your cottage!\nTap the Stuffies button to check on them.\nSend them on Expeditions to collect rare materials.",
		},
		{
			"icon": "📋",
			"title": "Missions & Upgrades",
			"body": "Complete missions to earn coins and materials.\nUpgrade your Cottage to unlock new rooms.\nEach room reveals new secrets and crafting options.",
		},
		{
			"icon": "🏠",
			"title": "Decorate Mode",
			"body": "Press Tab to enter Decorate Mode.\nClick any furniture to pick it up and move it.\nUnlock more furniture through missions and shops!",
		},
		{
			"icon": "✨",
			"title": "Cozy Score",
			"body": "Every decoration, completed chore, and happy stuffie\nraises your Cozy Score. A high score unlocks better\nexpedition zones and special story moments.",
		},
	]


func _build_ui() -> void:
	layer = 100  # Above everything

	# Dim background
	var dim := ColorRect.new()
	dim.color = Color(0.0, 0.0, 0.0, 0.55)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(dim)

	# Central panel
	_panel = PanelContainer.new()
	_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_panel.custom_minimum_size = Vector2(520.0, 380.0)
	# Offset to center
	_panel.position = Vector2(-260.0, -190.0)
	# Soft cream style
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.98, 0.95, 0.88, 0.97)
	style.corner_radius_top_left    = 24
	style.corner_radius_top_right   = 24
	style.corner_radius_bottom_left = 24
	style.corner_radius_bottom_right= 24
	style.border_color = Color(0.85, 0.68, 0.42, 1.0)
	style.border_width_left   = 3
	style.border_width_right  = 3
	style.border_width_top    = 3
	style.border_width_bottom = 3
	_panel.add_theme_stylebox_override("panel", style)
	add_child(_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 16)
	vbox.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_panel.add_child(vbox)

	# Spacer top
	var top_gap := Control.new()
	top_gap.custom_minimum_size = Vector2(0, 12)
	vbox.add_child(top_gap)

	# Icon label
	var icon_lbl := Label.new()
	icon_lbl.name = "IconLbl"
	icon_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	icon_lbl.add_theme_font_size_override("font_size", 52)
	vbox.add_child(icon_lbl)

	# Title
	var title_lbl := Label.new()
	title_lbl.name = "TitleLbl"
	title_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_lbl.add_theme_font_size_override("font_size", 22)
	title_lbl.add_theme_color_override("font_color", Color(0.45, 0.28, 0.12))
	title_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(title_lbl)

	# Body
	var body_lbl := Label.new()
	body_lbl.name = "BodyLbl"
	body_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	body_lbl.add_theme_font_size_override("font_size", 16)
	body_lbl.add_theme_color_override("font_color", Color(0.35, 0.25, 0.15))
	body_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vbox.add_child(body_lbl)

	# Spacer stretch
	var stretch := Control.new()
	stretch.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(stretch)

	# Dot indicators
	var dot_row := HBoxContainer.new()
	dot_row.name = "DotRow"
	dot_row.alignment = BoxContainer.ALIGNMENT_CENTER
	dot_row.add_theme_constant_override("separation", 10)
	vbox.add_child(dot_row)

	# Next / Done button
	var btn_row := HBoxContainer.new()
	btn_row.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_child(btn_row)

	var skip_btn := Button.new()
	skip_btn.name = "SkipBtn"
	skip_btn.text = "Skip"
	skip_btn.add_theme_font_size_override("font_size", 14)
	skip_btn.pressed.connect(_on_skip)
	btn_row.add_child(skip_btn)

	var spacer_btn := Control.new()
	spacer_btn.custom_minimum_size = Vector2(24, 0)
	btn_row.add_child(spacer_btn)

	var next_btn := Button.new()
	next_btn.name = "NextBtn"
	next_btn.text = "Next  ›"
	next_btn.add_theme_font_size_override("font_size", 16)
	next_btn.add_theme_color_override("font_color", Color(1, 1, 1))
	var btn_style := StyleBoxFlat.new()
	btn_style.bg_color = Color(0.75, 0.45, 0.20)
	btn_style.corner_radius_top_left     = 12
	btn_style.corner_radius_top_right    = 12
	btn_style.corner_radius_bottom_left  = 12
	btn_style.corner_radius_bottom_right = 12
	next_btn.add_theme_stylebox_override("normal", btn_style)
	next_btn.custom_minimum_size = Vector2(120, 40)
	next_btn.pressed.connect(_on_next)
	btn_row.add_child(next_btn)

	# Bottom spacer
	var bot_gap := Control.new()
	bot_gap.custom_minimum_size = Vector2(0, 16)
	vbox.add_child(bot_gap)


func _show_page(idx: int) -> void:
	_page = idx
	var data := _pages[idx]

	var vbox := _panel.get_child(0) as VBoxContainer
	(vbox.get_node("IconLbl") as Label).text = str(data["icon"])
	(vbox.get_node("TitleLbl") as Label).text = str(data["title"])
	(vbox.get_node("BodyLbl") as Label).text = str(data["body"])

	# Rebuild dots
	var dot_row := vbox.get_node("DotRow") as HBoxContainer
	for c in dot_row.get_children():
		c.queue_free()
	for i in _pages.size():
		var dot := Label.new()
		dot.text = "●" if i == idx else "○"
		dot.add_theme_font_size_override("font_size", 14)
		dot.add_theme_color_override("font_color",
			Color(0.75, 0.45, 0.20) if i == idx else Color(0.6, 0.5, 0.4))
		dot_row.add_child(dot)

	# Update button
	var next_btn := vbox.get_node("DotRow").get_parent().get_node_or_null("NextBtn")
	# find next_btn in btn_row
	for child in vbox.get_children():
		if child is HBoxContainer:
			var nb := child.get_node_or_null("NextBtn")
			if nb is Button:
				(nb as Button).text = "Done  ✓" if idx == _pages.size() - 1 else "Next  ›"
				break


func _on_next() -> void:
	if _page >= _pages.size() - 1:
		_dismiss()
	else:
		_show_page(_page + 1)


func _on_skip() -> void:
	_dismiss()


func _dismiss() -> void:
	_mark_shown()
	queue_free()


func _input(event: InputEvent) -> void:
	# Space or Enter also advances
	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo:
			if ke.keycode == KEY_SPACE or ke.keycode == KEY_ENTER:
				_on_next()
				get_viewport().set_input_as_handled()
