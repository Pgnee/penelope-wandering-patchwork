extends Node

## KawaiiTheme — applied globally at startup.
## Builds a soft pastel theme with rounded corners and warm brown text
## and pushes it to the root Window so every Control inherits it.

func _ready() -> void:
	get_tree().root.theme = _build_theme()


func _build_theme() -> Theme:
	var t := Theme.new()

	# ── Palette ─────────────────────────────────────────────────────────────
	var cream       := Color(0.99, 0.96, 0.90, 0.97)   # panel background
	var cream_solid := Color(0.99, 0.96, 0.90, 1.00)
	var tan_border  := Color(0.82, 0.68, 0.55, 1.00)   # warm tan edge
	var btn_pink    := Color(0.98, 0.84, 0.88, 1.00)   # button normal
	var btn_hover   := Color(0.95, 0.74, 0.80, 1.00)   # button hover
	var btn_press   := Color(0.88, 0.66, 0.76, 1.00)   # button pressed
	var sage_fill   := Color(0.80, 0.90, 0.82, 1.00)   # progress fill
	var text_brown  := Color(0.22, 0.15, 0.09, 1.00)   # primary text
	var text_mid    := Color(0.42, 0.28, 0.18, 1.00)   # secondary text
	var accent_lav  := Color(0.72, 0.62, 0.90, 1.00)   # focus / accent

	# ── Panel ────────────────────────────────────────────────────────────────
	var panel_style := _flat(cream, tan_border, 12, 2)
	t.set_stylebox("panel", "Panel", panel_style)
	t.set_stylebox("panel", "PanelContainer", panel_style)

	# ── Button ───────────────────────────────────────────────────────────────
	t.set_stylebox("normal",   "Button", _flat(btn_pink,  tan_border,  10, 2))
	t.set_stylebox("hover",    "Button", _flat(btn_hover,  tan_border, 10, 2))
	t.set_stylebox("pressed",  "Button", _flat(btn_press,  tan_border, 10, 2))
	t.set_stylebox("disabled", "Button", _flat(Color(0.88, 0.85, 0.82, 0.7), Color(0.75, 0.70, 0.65, 0.5), 10, 1))
	t.set_stylebox("focus",    "Button", _flat(btn_pink,  accent_lav, 10, 3))
	t.set_color("font_color",         "Button", text_brown)
	t.set_color("font_hover_color",   "Button", text_brown)
	t.set_color("font_pressed_color", "Button", text_brown)
	t.set_color("font_disabled_color","Button", text_mid)
	t.set_constant("outline_size",    "Button", 0)

	# ── Label ────────────────────────────────────────────────────────────────
	t.set_color("font_color",        "Label", text_brown)
	t.set_color("font_shadow_color", "Label", Color(1, 1, 1, 0.45))
	t.set_constant("shadow_offset_x","Label", 1)
	t.set_constant("shadow_offset_y","Label", 1)

	# ── RichTextLabel ────────────────────────────────────────────────────────
	t.set_color("default_color",     "RichTextLabel", text_brown)
	t.set_stylebox("normal", "RichTextLabel", _flat(cream, tan_border, 8, 1))

	# ── LineEdit ────────────────────────────────────────────────────────────
	var le_norm := _flat(cream_solid, tan_border, 8, 2)
	var le_focus := _flat(cream_solid, accent_lav, 8, 3)
	t.set_stylebox("normal", "LineEdit", le_norm)
	t.set_stylebox("focus",  "LineEdit", le_focus)
	t.set_color("font_color",       "LineEdit", text_brown)
	t.set_color("font_placeholder_color", "LineEdit", text_mid)
	t.set_color("caret_color",      "LineEdit", text_brown)
	t.set_color("selection_color",  "LineEdit", Color(0.90, 0.75, 0.85, 0.4))

	# ── ProgressBar ─────────────────────────────────────────────────────────
	var pb_bg   := _flat(Color(0.88, 0.84, 0.80, 1.0), tan_border, 8, 1)
	var pb_fill := _flat(sage_fill, Color(0.65, 0.80, 0.68, 1.0), 8, 0)
	t.set_stylebox("background", "ProgressBar", pb_bg)
	t.set_stylebox("fill",       "ProgressBar", pb_fill)
	t.set_color("font_color", "ProgressBar", text_brown)

	# ── HSlider ─────────────────────────────────────────────────────────────
	var slider_bg   := _flat(Color(0.88, 0.84, 0.80, 1.0), tan_border, 4, 1)
	var slider_fill := _flat(btn_hover, tan_border, 4, 0)
	var grabber     := _flat(btn_pink, tan_border, 12, 2)
	var grabber_h   := _flat(btn_hover, tan_border, 12, 2)
	t.set_stylebox("slider",       "HSlider", slider_bg)
	t.set_stylebox("grabber_area", "HSlider", slider_fill)
	t.set_icon("grabber",          "HSlider", _circle_grabber(14, btn_pink, tan_border))
	t.set_icon("grabber_highlight","HSlider", _circle_grabber(14, btn_hover, tan_border))

	# ── CheckButton / CheckBox ───────────────────────────────────────────────
	t.set_color("font_color",        "CheckButton", text_brown)
	t.set_color("font_hover_color",  "CheckButton", text_brown)
	t.set_color("font_color",        "CheckBox",    text_brown)

	# ── TabContainer ────────────────────────────────────────────────────────
	t.set_stylebox("panel",      "TabContainer", _flat(cream, tan_border, 0, 2))
	t.set_stylebox("tab_selected", "TabContainer", _flat(btn_pink, tan_border, 0, 2))
	t.set_stylebox("tab_unselected","TabContainer", _flat(Color(0.92, 0.88, 0.84, 1.0), tan_border, 0, 1))
	t.set_color("font_selected_color",   "TabContainer", text_brown)
	t.set_color("font_unselected_color", "TabContainer", text_mid)

	# ── ScrollContainer ──────────────────────────────────────────────────────
	t.set_stylebox("panel", "ScrollContainer", _flat(cream, tan_border, 8, 1))

	# ── PopupMenu ────────────────────────────────────────────────────────────
	t.set_stylebox("panel", "PopupPanel", _flat(cream, tan_border, 10, 2))

	return t


func _flat(bg: Color, border: Color, radius: int, bw: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color               = bg
	s.border_color           = border
	s.border_width_top       = bw
	s.border_width_bottom    = bw
	s.border_width_left      = bw
	s.border_width_right     = bw
	s.corner_radius_top_left     = radius
	s.corner_radius_top_right    = radius
	s.corner_radius_bottom_left  = radius
	s.corner_radius_bottom_right = radius
	s.anti_aliasing = true
	return s


func _circle_grabber(size: int, fill: Color, border: Color) -> ImageTexture:
	var img := Image.create(size, size, false, Image.FORMAT_RGBA8)
	var center := Vector2(size * 0.5, size * 0.5)
	var r := size * 0.5 - 1.5
	for y in size:
		for x in size:
			var d := Vector2(x + 0.5, y + 0.5).distance_to(center)
			if d <= r - 1.0:
				img.set_pixel(x, y, fill)
			elif d <= r:
				var a := 1.0 - (d - (r - 1.0))
				img.set_pixel(x, y, fill.lerp(Color(0,0,0,0), 1.0 - a))
			elif d <= r + 1.5:
				var a := 1.0 - (d - r) / 1.5
				img.set_pixel(x, y, border.lerp(Color(0,0,0,0), 1.0 - a))
	return ImageTexture.create_from_image(img)
