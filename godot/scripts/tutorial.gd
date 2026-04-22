extends CanvasLayer

## Simple step-by-step tutorial overlay.
## Attach to the Home scene. Shows numbered tips on first play, then hides
## permanently via a save flag.

const STEPS: Array[String] = [
	"Welcome! Your goal is to keep Penelope happy and her cottage cozy.\nThis is your pink cottage home.",
	"Tap Penelope to pet her — watch the hearts above her head.\nHappy pets earn a little more over time!",
	"Do Chores on the left for Comfort.\nHigher comfort slows mood from dropping.",
	"Earn coins in Patch and Match minigames.\nSome outfits boost coins or petting mood.",
	"Spend coins on Upgrade, Decor, and Outfits.\nCheck Missions for bonus goals. Have fun!",
]

var current_step: int = 0
var panel: PanelContainer
var label: Label
var next_btn: Button


func _ready() -> void:
	if _tutorial_already_seen():
		queue_free()
		return
	_build_ui()
	_show_step()


func _build_ui() -> void:
	panel = PanelContainer.new()
	panel.anchors_preset = Control.PRESET_CENTER
	panel.anchor_left = 0.5
	panel.anchor_top = 0.5
	panel.anchor_right = 0.5
	panel.anchor_bottom = 0.5
	panel.offset_left = -220.0
	panel.offset_top = -80.0
	panel.offset_right = 220.0
	panel.offset_bottom = 80.0
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	panel.grow_vertical = Control.GROW_DIRECTION_BOTH

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 12)
	panel.add_child(vbox)

	label = Label.new()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 18)
	vbox.add_child(label)

	next_btn = Button.new()
	next_btn.text = "Next"
	next_btn.pressed.connect(_advance)
	vbox.add_child(next_btn)

	# darken background
	var dimmer := ColorRect.new()
	dimmer.color = Color(0, 0, 0, 0.4)
	dimmer.anchors_preset = Control.PRESET_FULL_RECT
	dimmer.anchor_right = 1.0
	dimmer.anchor_bottom = 1.0
	dimmer.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dimmer)
	add_child(panel)


func _show_step() -> void:
	label.text = "(%d/%d)\n%s" % [current_step + 1, STEPS.size(), STEPS[current_step]]
	if current_step == STEPS.size() - 1:
		next_btn.text = "Got it!"


func _advance() -> void:
	current_step += 1
	if current_step >= STEPS.size():
		_mark_seen()
		queue_free()
		return
	_show_step()


func _tutorial_already_seen() -> bool:
	var cfg := ConfigFile.new()
	if cfg.load("user://settings.cfg") != OK:
		return false
	return cfg.get_value("tutorial", "seen", false)


func _mark_seen() -> void:
	SoundFx.play_ui_success()
	var cfg := ConfigFile.new()
	cfg.load("user://settings.cfg")
	cfg.set_value("tutorial", "seen", true)
	cfg.save("user://settings.cfg")
