extends RefCounted
## Cozy “storybook” UI — rounded panels, candy buttons, soft progress bars.
## Apply: `theme = PenelopeUiTheme.build()` on root Control (Home, MainMenu).


static func _sb_flat(
	bg: Color,
	radius: int = 14,
	border_w: int = 2,
	border: Color = Color(0.55, 0.28, 0.38, 0.55),
shadow_size: int = 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.set_corner_radius_all(radius)
	s.border_width_left = border_w
	s.border_width_top = border_w
	s.border_width_right = border_w
	s.border_width_bottom = border_w
	s.border_color = border
	s.shadow_color = Color(0.35, 0.12, 0.22, 0.22)
	s.shadow_size = shadow_size
	s.shadow_offset = Vector2(0, 2)
	s.content_margin_left = 14
	s.content_margin_top = 10
	s.content_margin_right = 14
	s.content_margin_bottom = 10
	return s


static func _sb_btn(bg: Color, hover: Color, pressed: Color) -> Array[StyleBoxFlat]:
	return [_sb_flat(bg, 18, 2, Color(0.5, 0.22, 0.35, 0.5), 3), _sb_flat(hover, 18, 2, Color(0.55, 0.28, 0.4, 0.65), 4), _sb_flat(pressed, 18, 2, Color(0.45, 0.18, 0.3, 0.7), 2)]


static func build() -> Theme:
	var th := Theme.new()
	var cream := Color(0.99, 0.96, 0.97, 1)
	var rose := Color(0.98, 0.82, 0.9, 1)
	var rose_hi := Color(1.0, 0.9, 0.96, 1)
	var rose_deep := Color(0.92, 0.62, 0.78, 1)
	var ink := Color(0.32, 0.14, 0.22, 1)
	var ink_soft := Color(0.42, 0.22, 0.32, 1)

	var btn_styles := _sb_btn(rose_hi, rose, rose_deep)
	th.set_stylebox("normal", "Button", btn_styles[0])
	th.set_stylebox("hover", "Button", btn_styles[1])
	th.set_stylebox("pressed", "Button", btn_styles[2])
	th.set_stylebox("disabled", "Button", _sb_flat(Color(0.88, 0.86, 0.9, 1), 18, 1, Color(0.7, 0.65, 0.72, 0.4), 0))
	th.set_color("font_color", "Button", ink)
	th.set_color("font_hover_color", "Button", ink)
	th.set_color("font_pressed_color", "Button", Color(0.25, 0.1, 0.15, 1))
	th.set_color("font_disabled_color", "Button", Color(0.55, 0.48, 0.52, 1))
	th.set_font_size("font_size", "Button", 17)

	th.set_stylebox("panel", "PanelContainer", _sb_flat(cream, 20, 2, Color(0.72, 0.45, 0.58, 0.35), 6))
	th.set_stylebox("panel", "Panel", _sb_flat(cream, 20, 2, Color(0.72, 0.45, 0.58, 0.35), 6))

	var track := StyleBoxFlat.new()
	track.bg_color = Color(0.88, 0.82, 0.9, 1)
	track.set_corner_radius_all(10)
	track.content_margin_top = 4
	track.content_margin_bottom = 4
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.95, 0.45, 0.62, 1)
	fill.set_corner_radius_all(10)
	fill.shadow_color = Color(0.85, 0.25, 0.45, 0.35)
	fill.shadow_size = 3
	th.set_stylebox("background", "ProgressBar", track)
	th.set_stylebox("fill", "ProgressBar", fill)

	th.set_color("font_color", "Label", ink_soft)
	th.set_font_size("font_size", "Label", 16)

	th.set_stylebox("normal", "LineEdit", _sb_flat(Color(1, 1, 1, 0.92), 12, 1, Color(0.75, 0.5, 0.62, 0.4), 0))

	var grab := StyleBoxFlat.new()
	grab.bg_color = rose_deep
	grab.set_corner_radius_all(8)
	var grab_pad := StyleBoxFlat.new()
	grab_pad.bg_color = Color(0, 0, 0, 0)
	grab_pad.content_margin_top = 8
	grab_pad.content_margin_bottom = 8
	th.set_stylebox("grabber_area", "HSlider", grab_pad)
	th.set_stylebox("grabber_area_highlight", "HSlider", grab_pad)
	th.set_stylebox("grabber", "HSlider", grab)
	var slider_bg := StyleBoxFlat.new()
	slider_bg.bg_color = Color(0.9, 0.85, 0.92, 1)
	slider_bg.set_corner_radius_all(6)
	th.set_stylebox("slider", "HSlider", slider_bg)

	th.set_stylebox("normal", "CheckButton", _sb_flat(Color(0.96, 0.9, 0.94, 1), 12, 1, Color(0.65, 0.4, 0.52, 0.35), 0))

	return th
