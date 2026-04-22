extends Control

## Expedition Memory Panel — illustrated storybook panel after stuffies return.
## Builds its UI entirely in code; no separate .tscn required.

var _title: Label
var _memory_text: RichTextLabel
var _rewards_box: VBoxContainer
var _new_stuffie_box: HBoxContainer
var _new_stuffie_name: Label
var _close_btn: Button
var _illustration: TextureRect
var _lore_box: Control
var _lore_text: RichTextLabel

const ZONE_ILLUSTRATIONS := {
	"felt_flats":         "res://textures/ui/illus_felt_flats.png",
	"yarn_forest":        "res://textures/ui/illus_yarn_forest.png",
	"button_bog":         "res://textures/ui/illus_button_bog.png",
	"cloud_peaks":        "res://textures/ui/illus_cloud_peaks.png",
	"sewing_ruins":       "res://textures/ui/illus_sewing_ruins.png",
	"moonlit_meadow":     "res://textures/ui/illus_moonlit_meadow.png",
	"threadfall_cliffs":  "res://textures/ui/illus_threadfall_cliffs.png",
	"forgotten_wardrobe": "res://textures/ui/illus_forgotten_wardrobe.png",
}

const MATERIAL_NAMES := {
	"cotton_fluff":    "Cotton Fluff",   "yarn_skein":       "Yarn Skein",
	"button_common":   "Button",          "glitter_dust":     "Glitter Dust",
	"stardust":        "Stardust",        "golden_thread":    "Golden Thread",
	"old_button":      "Old Button",      "felt_scrap":       "Felt Scrap",
	"ribbon_curl":     "Ribbon Curl",     "moonlight_thread": "Moonlight Thread",
	"dewdrop_gem":     "Dewdrop Gem",     "bloom_petal":      "Bloom Petal",
	"acorn_cap":       "Acorn Cap",       "copper_needle":    "Copper Needle",
	"dream_dust":      "Dream Dust",      "memory_shard":     "Memory Shard",
	"friendship_token":"Friendship Token","patchwork_square": "Patchwork Square",
}


func _ready() -> void:
	_build_ui()
	visible = false


func _build_ui() -> void:
	for c in get_children():
		c.free()
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	custom_minimum_size = Vector2(680, 540)

	var bg := PanelContainer.new()
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var sty := StyleBoxFlat.new()
	sty.bg_color = Color(0.10, 0.07, 0.06, 0.97)
	sty.corner_radius_top_left = 12; sty.corner_radius_top_right = 12
	sty.corner_radius_bottom_left = 12; sty.corner_radius_bottom_right = 12
	sty.border_width_top = 2; sty.border_width_bottom = 2
	sty.border_width_left = 2; sty.border_width_right = 2
	sty.border_color = Color(0.80, 0.60, 0.25)
	bg.add_theme_stylebox_override("panel", sty)
	add_child(bg)

	var vbox := VBoxContainer.new()
	vbox.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	vbox.add_theme_constant_override("separation", 10)
	bg.add_child(vbox)

	# Header
	var header := HBoxContainer.new()
	vbox.add_child(header)
	_title = Label.new()
	_title.add_theme_font_size_override("font_size", 22)
	_title.add_theme_color_override("font_color", Color(1.0, 0.88, 0.55))
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(_title)
	_close_btn = Button.new()
	_close_btn.text = "✕  Close"
	_close_btn.add_theme_font_size_override("font_size", 16)
	_close_btn.pressed.connect(_close)
	header.add_child(_close_btn)

	# Illustration
	_illustration = TextureRect.new()
	_illustration.expand_mode = TextureRect.EXPAND_FIT_WIDTH_PROPORTIONAL
	_illustration.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_illustration.custom_minimum_size = Vector2(0, 180)
	vbox.add_child(_illustration)

	# Memory text
	_memory_text = RichTextLabel.new()
	_memory_text.bbcode_enabled = true
	_memory_text.fit_content = true
	_memory_text.custom_minimum_size = Vector2(0, 60)
	_memory_text.add_theme_font_size_override("normal_font_size", 15)
	vbox.add_child(_memory_text)

	# Rewards
	var rewards_title := Label.new()
	rewards_title.text = "Rewards:"
	rewards_title.add_theme_color_override("font_color", Color(0.9, 0.8, 0.4))
	vbox.add_child(rewards_title)
	_rewards_box = VBoxContainer.new()
	_rewards_box.add_theme_constant_override("separation", 4)
	vbox.add_child(_rewards_box)

	# New stuffie banner
	_new_stuffie_box = HBoxContainer.new()
	_new_stuffie_box.visible = false
	vbox.add_child(_new_stuffie_box)
	var new_icon := Label.new()
	new_icon.text = "✨"
	new_icon.add_theme_font_size_override("font_size", 28)
	_new_stuffie_box.add_child(new_icon)
	_new_stuffie_name = Label.new()
	_new_stuffie_name.add_theme_font_size_override("font_size", 17)
	_new_stuffie_name.add_theme_color_override("font_color", Color(1.0, 0.90, 0.55))
	_new_stuffie_box.add_child(_new_stuffie_name)

	# Lore fragment box
	_lore_box = VBoxContainer.new()
	_lore_box.visible = false
	vbox.add_child(_lore_box)
	var lore_title := Label.new()
	lore_title.text = "✦ Lore Fragment Discovered"
	lore_title.add_theme_color_override("font_color", Color(0.7, 0.85, 1.0))
	_lore_box.add_child(lore_title)
	_lore_text = RichTextLabel.new()
	_lore_text.bbcode_enabled = true
	_lore_text.fit_content = true
	_lore_box.add_child(_lore_text)


func _input(event: InputEvent) -> void:
	if visible and event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			_close()
			get_viewport().set_input_as_handled()


func show_memory(outcome: Dictionary) -> void:
	visible = true
	_build_content(outcome)
	modulate.a = 0.0
	var tween := create_tween()
	tween.tween_property(self, "modulate:a", 1.0, 0.6)


func _build_content(outcome: Dictionary) -> void:
	var success: bool = outcome.get("success", false)
	var zone_id: String = outcome.get("zone_id", "")
	var stuffie_ids: Array = outcome.get("stuffie_ids", [])
	var materials_found: Dictionary = outcome.get("materials_found", {})
	var coins: int = int(outcome.get("coins_found", 0))
	var new_stuffie_id: String = outcome.get("new_stuffie", "")
	var lore_fragment_id: String = outcome.get("lore_fragment", "")

	var lead_name := _get_stuffie_names(stuffie_ids)
	_title.text = "%s Return%s" % [lead_name, "ed" if stuffie_ids.size() == 1 else ""]
	_title.modulate = Color(0.4, 0.9, 0.4) if success else Color(0.9, 0.5, 0.4)

	var memory_text: String = outcome.get("memory_text", "They returned home safely.")
	_memory_text.text = "[i]" + memory_text + "[/i]"

	var illus_path: String = ZONE_ILLUSTRATIONS.get(zone_id, "")
	if illus_path != "" and ResourceLoader.exists(illus_path):
		_illustration.texture = load(illus_path)
		_illustration.visible = true
	else:
		_illustration.visible = false

	for child in _rewards_box.get_children():
		child.queue_free()
	if success:
		if coins > 0:
			var lbl := Label.new(); lbl.text = "💰 +%d coins" % coins
			_rewards_box.add_child(lbl)
		for mat_type in materials_found.keys():
			var lbl := Label.new()
			lbl.text = "✦ +%d %s" % [int(materials_found[mat_type]), MATERIAL_NAMES.get(mat_type, mat_type)]
			_rewards_box.add_child(lbl)
	else:
		var lbl := Label.new(); lbl.text = "They came home safely."
		lbl.modulate = Color(0.7, 0.7, 0.7)
		_rewards_box.add_child(lbl)

	_new_stuffie_box.visible = new_stuffie_id != ""
	if new_stuffie_id != "":
		var ns: Dictionary = GameState.get_stuffie(new_stuffie_id)
		_new_stuffie_name.text = "%s joined the family!" % ns.get("name", "A new friend")

	_lore_box.visible = lore_fragment_id != ""
	if lore_fragment_id != "":
		var lore_sys := get_node_or_null("/root/LoreSystem")
		if lore_sys and lore_sys.has_method("get_fragment"):
			var frag: Dictionary = lore_sys.get_fragment(lore_fragment_id)
			_lore_text.text = "[b]%s[/b]\n\n%s" % [frag.get("title", "Fragment"), frag.get("text", "")]


func _get_stuffie_names(ids: Array) -> String:
	if ids.is_empty(): return "Someone"
	var names := []
	for sid in ids:
		if GameState.stuffie_roster.has(sid):
			names.append(GameState.stuffie_roster[sid].get("name", "?"))
	return " & ".join(names)


func _close() -> void:
	var tween := create_tween()
	tween.tween_property(self, "modulate:a", 0.0, 0.3)
	tween.tween_callback(func(): visible = false)
