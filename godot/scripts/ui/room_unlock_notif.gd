extends PanelContainer

## Animated room-unlock notification.
## Slides in from the top of the screen, pulses gold, then fades out.
## Usage: instantiate into a CanvasLayer, then call show_room(display_name).

@onready var _icon_label: Label  = $VBox/Icon
@onready var _room_label: Label  = $VBox/RoomName
@onready var _hint_label: Label  = $VBox/Hint


func _ready() -> void:
	modulate.a = 0.0


func show_room(room_display_name: String) -> void:
	_icon_label.text  = _room_icon(room_display_name)
	_room_label.text  = room_display_name + " Unlocked!"
	_hint_label.text  = "Walk to the door to explore."

	# Start above the viewport, centered horizontally
	var vp_size: Vector2 = get_viewport_rect().size
	position = Vector2((vp_size.x - 420.0) * 0.5, -120.0)
	modulate.a = 1.0

	# Slide down into view with spring bounce
	var tween := create_tween()
	tween.tween_property(self, "position:y", 18.0, 0.55) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	# Gold shimmer pulse × 3
	var glow := create_tween().set_loops(3)
	glow.tween_property(self, "modulate", Color(1.25, 1.12, 0.72, 1.0), 0.28)
	glow.tween_property(self, "modulate", Color(1.0,  1.0,  1.0,  1.0), 0.28)

	# Emit floating stars
	_burst_stars()

	# Hold then fade out
	await get_tree().create_timer(2.8).timeout
	var fade := create_tween()
	fade.tween_property(self, "modulate:a", 0.0, 0.45)
	fade.tween_callback(queue_free)


func _burst_stars() -> void:
	const SYMBOLS := ["✦", "★", "✦", "★", "✦", "★"]
	for i in range(6):
		var lbl := Label.new()
		lbl.text = SYMBOLS[i]
		lbl.add_theme_font_size_override("font_size", 24)
		lbl.modulate = Color(1.0, 0.88, 0.22, 1.0)
		lbl.position = Vector2(
			size.x * 0.5 + randf_range(-size.x * 0.4, size.x * 0.4),
			size.y * 0.5
		)
		add_child(lbl)
		var tween := lbl.create_tween()
		tween.tween_property(lbl, "position:y", lbl.position.y - randf_range(55.0, 110.0), 1.1) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tween.parallel().tween_property(lbl, "modulate:a", 0.0, 1.1).set_delay(0.3)
		tween.tween_callback(lbl.queue_free)


func _room_icon(room_name: String) -> String:
	var icons := {
		"Garden":     "🌿",
		"Kitchen":    "🍯",
		"Workshop":   "🪡",
		"Library":    "📚",
		"Guest Room": "🛋️",
		"Tower":      "🔭",
		"Attic":      "🪄",
	}
	for key: String in icons.keys():
		if room_name.contains(key):
			return icons[key]
	return "🏠"
