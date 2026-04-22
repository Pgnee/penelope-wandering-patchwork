extends Control

## Character creator — fully redesigned.
## Left panel: name, skin/eye swatches, accessory + outfit pickers, stat hint.
## Right panel: live 3D ChibiBody preview rebuilt on every selection change.

# ── Appearance data ──────────────────────────────────────────────────────────

const BODY_COLORS: Array[Color] = [
	Color(0.97, 0.88, 0.78),  # warm peach
	Color(0.94, 0.80, 0.70),  # sand
	Color(0.82, 0.68, 0.56),  # caramel
	Color(0.62, 0.46, 0.34),  # chestnut
	Color(0.38, 0.27, 0.18),  # deep umber
	Color(0.88, 0.80, 0.90),  # cool lilac skin
]

const BODY_NAMES: Array[String] = [
	"Peach", "Sand", "Caramel", "Chestnut", "Umber", "Lilac"
]

const EYE_COLORS: Array[Color] = [
	Color(0.30, 0.60, 0.90),  # sky blue
	Color(0.35, 0.72, 0.45),  # forest green
	Color(0.90, 0.65, 0.20),  # warm amber
	Color(0.65, 0.40, 0.90),  # violet
	Color(0.80, 0.35, 0.45),  # rose
	Color(0.20, 0.20, 0.22),  # onyx
]

const EYE_NAMES: Array[String] = [
	"Blue", "Green", "Amber", "Violet", "Rose", "Onyx"
]

const ACCESSORIES: Array[String]  = ["bow", "hat", "glasses", "ribbon"]
const ACC_LABELS:  Array[String]  = ["🎀 Bow", "🎩 Hat", "👓 Glasses", "🎗 Ribbon"]
const ACC_STAT_HINTS: Array[String] = [
	"+1 Cozy", "+1 Charm", "+1 Craft", "+1 Vigor"
]

const OUTFITS: Array[String] = [
	"cozy_default", "workshop_apron", "explorer_coat", "party_dress", "garden_smock"
]
const OUTFIT_LABELS: Array[String] = [
	"Cozy Dress", "Apron", "Explorer", "Party", "Garden"
]
const OUTFIT_STAT_HINTS: Array[String] = [
	"+1 Cozy", "+2 Craft", "+2 Vigor +1 Charm", "+3 Charm", "+2 Cozy +1 Craft"
]

# ── Node references ──────────────────────────────────────────────────────────

@onready var _name_edit:    LineEdit     = $MainLayout/LeftPanel/LeftPad/LeftContent/NameSect/NameInput
@onready var _skin_row:     HBoxContainer = $MainLayout/LeftPanel/LeftPad/LeftContent/SkinSect/SkinSwatches
@onready var _eye_row:      HBoxContainer = $MainLayout/LeftPanel/LeftPad/LeftContent/EyeSect/EyeSwatches
@onready var _acc_row:      HBoxContainer = $MainLayout/LeftPanel/LeftPad/LeftContent/AccSect/AccButtons
@onready var _outfit_grid:  GridContainer = $MainLayout/LeftPanel/LeftPad/LeftContent/OutfitSect/OutfitButtons
@onready var _stat_hint:    Label         = $MainLayout/LeftPanel/LeftPad/LeftContent/StatHint
@onready var _start_btn:    Button        = $MainLayout/LeftPanel/LeftPad/LeftContent/StartBtn
@onready var _preview_char: CharacterBody3D = $MainLayout/PreviewArea/PreviewViewport/SubViewport/PreviewScene/PreviewChar

# ── State ────────────────────────────────────────────────────────────────────

var _sel_body:   int = 0
var _sel_eye:    int = 0
var _sel_acc:    int = 0
var _sel_outfit: int = 0

var _skin_btns:   Array[Button] = []
var _eye_btns:    Array[Button] = []
var _acc_btns:    Array[Button] = []
var _outfit_btns: Array[Button] = []


# ── Bootstrap ────────────────────────────────────────────────────────────────

func _ready() -> void:
	CharacterData.load_data()

	# Sync state from saved data
	_sel_body   = _closest_color_idx(BODY_COLORS, CharacterData.body_color)
	_sel_eye    = _closest_color_idx(EYE_COLORS,  CharacterData.eye_color)
	_sel_acc    = max(0, ACCESSORIES.find(CharacterData.accessory))
	_sel_outfit = max(0, OUTFITS.find(CharacterData.outfit))

	_name_edit.text = CharacterData.player_name
	_name_edit.text_changed.connect(_on_name_changed)

	_build_skin_swatches()
	_build_eye_swatches()
	_build_acc_buttons()
	_build_outfit_buttons()

	_start_btn.pressed.connect(_on_start_pressed)

	_rebuild_preview()
	_update_stat_hint()


# ── Swatch builders ──────────────────────────────────────────────────────────

func _build_skin_swatches() -> void:
	for i: int in range(BODY_COLORS.size()):
		var btn := _make_swatch(BODY_COLORS[i], i == _sel_body, BODY_NAMES[i])
		btn.pressed.connect(func() -> void: _on_body_selected(i))
		_skin_row.add_child(btn)
		_skin_btns.append(btn)


func _build_eye_swatches() -> void:
	for i: int in range(EYE_COLORS.size()):
		var btn := _make_swatch(EYE_COLORS[i], i == _sel_eye, EYE_NAMES[i])
		btn.pressed.connect(func() -> void: _on_eye_selected(i))
		_eye_row.add_child(btn)
		_eye_btns.append(btn)


func _build_acc_buttons() -> void:
	for i: int in range(ACCESSORIES.size()):
		var btn := Button.new()
		btn.text = ACC_LABELS[i]
		btn.tooltip_text = ACC_STAT_HINTS[i]
		btn.custom_minimum_size = Vector2(72, 38)
		_style_toggle_btn(btn, i == _sel_acc)
		btn.pressed.connect(func() -> void: _on_acc_selected(i))
		_acc_row.add_child(btn)
		_acc_btns.append(btn)


func _build_outfit_buttons() -> void:
	for i: int in range(OUTFITS.size()):
		var btn := Button.new()
		btn.text = OUTFIT_LABELS[i]
		btn.tooltip_text = OUTFIT_STAT_HINTS[i]
		btn.custom_minimum_size = Vector2(130, 34)
		btn.size_flags_horizontal = SIZE_EXPAND_FILL
		_style_toggle_btn(btn, i == _sel_outfit)
		btn.pressed.connect(func() -> void: _on_outfit_selected(i))
		_outfit_grid.add_child(btn)
		_outfit_btns.append(btn)


# ── Selection handlers ───────────────────────────────────────────────────────

func _on_name_changed(new_text: String) -> void:
	CharacterData.player_name = new_text


func _on_body_selected(idx: int) -> void:
	_sel_body = idx
	_refresh_swatch_styles(_skin_btns, BODY_COLORS, idx)
	_rebuild_preview()


func _on_eye_selected(idx: int) -> void:
	_sel_eye = idx
	_refresh_swatch_styles(_eye_btns, EYE_COLORS, idx)
	_rebuild_preview()


func _on_acc_selected(idx: int) -> void:
	_sel_acc = idx
	for i: int in range(_acc_btns.size()):
		_style_toggle_btn(_acc_btns[i], i == idx)
	_rebuild_preview()
	_update_stat_hint()


func _on_outfit_selected(idx: int) -> void:
	_sel_outfit = idx
	for i: int in range(_outfit_btns.size()):
		_style_toggle_btn(_outfit_btns[i], i == idx)
	_rebuild_preview()
	_update_stat_hint()


# ── Live preview ─────────────────────────────────────────────────────────────

func _rebuild_preview() -> void:
	# Push selections into CharacterData (PenelopeBody reads from it)
	CharacterData.body_color = BODY_COLORS[_sel_body]
	CharacterData.eye_color  = EYE_COLORS[_sel_eye]
	CharacterData.accessory  = ACCESSORIES[_sel_acc]
	CharacterData.outfit     = OUTFITS[_sel_outfit]

	# Remove old body
	var old := _preview_char.get_node_or_null("ChibiBody")
	if old:
		old.free()

	# Attach a fresh ChibiBody — its _ready() calls _build() which reads CharacterData
	const BODY_SCRIPT := "res://scripts/3d/penelope_body.gd"
	if not ResourceLoader.exists(BODY_SCRIPT):
		return
	var body := Node3D.new()
	body.name = "ChibiBody"
	body.set_script(load(BODY_SCRIPT))
	_preview_char.add_child(body)
	# Face toward the camera (+Z side)
	_preview_char.rotation.y = PI


# ── Stat hint ────────────────────────────────────────────────────────────────

func _update_stat_hint() -> void:
	CharacterData.accessory = ACCESSORIES[_sel_acc]
	CharacterData.outfit    = OUTFITS[_sel_outfit]
	var bonuses := CharacterData.get_stat_bonuses()
	var parts: Array[String] = []
	for k: String in ["charm", "vigor", "craft", "cozy"]:
		var v: int = bonuses.get(k, 0)
		if v > 0:
			parts.append("+%d %s" % [v, k.capitalize()])
	if parts.is_empty():
		_stat_hint.text = ""
	else:
		_stat_hint.text = "Bonuses: " + "  ".join(parts)


# ── Confirm ──────────────────────────────────────────────────────────────────

func _on_start_pressed() -> void:
	CharacterData.player_name          = _name_edit.text if not _name_edit.text.is_empty() else "Penelope"
	CharacterData.body_color           = BODY_COLORS[_sel_body]
	CharacterData.eye_color            = EYE_COLORS[_sel_eye]
	CharacterData.accessory            = ACCESSORIES[_sel_acc]
	CharacterData.outfit               = OUTFITS[_sel_outfit]
	CharacterData.character_created_flag = true
	CharacterData.save()
	CharacterData.character_created.emit()
	get_tree().change_scene_to_file("res://scenes/cottage/living_room.tscn")


# ── Style helpers ─────────────────────────────────────────────────────────────

func _make_swatch(color: Color, selected: bool, tip: String) -> Button:
	var btn := Button.new()
	btn.custom_minimum_size = Vector2(44, 44)
	btn.tooltip_text = tip
	_apply_swatch_style(btn, color, selected)
	return btn


func _apply_swatch_style(btn: Button, color: Color, selected: bool) -> void:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(10)
	if selected:
		s.border_color = Color(0.18, 0.10, 0.06)
		s.set_border_width_all(3)
		s.set_expand_margin_all(2)
	else:
		s.border_color = Color(0.60, 0.48, 0.36, 0.55)
		s.set_border_width_all(1)
	var h := s.duplicate() as StyleBoxFlat
	h.bg_color = color.lightened(0.12)
	btn.add_theme_stylebox_override("normal",  s)
	btn.add_theme_stylebox_override("hover",   h)
	btn.add_theme_stylebox_override("pressed", s)
	btn.add_theme_stylebox_override("focus",   s)


func _refresh_swatch_styles(btns: Array[Button], colors: Array[Color], sel: int) -> void:
	for i: int in range(btns.size()):
		_apply_swatch_style(btns[i], colors[i], i == sel)


func _style_toggle_btn(btn: Button, selected: bool) -> void:
	if selected:
		var s := StyleBoxFlat.new()
		s.bg_color     = Color(0.95, 0.74, 0.80)
		s.border_color = Color(0.72, 0.40, 0.50)
		s.set_border_width_all(2)
		s.set_corner_radius_all(10)
		btn.add_theme_stylebox_override("normal",  s)
		btn.add_theme_stylebox_override("hover",   s)
		btn.add_theme_stylebox_override("pressed", s)
	else:
		btn.remove_theme_stylebox_override("normal")
		btn.remove_theme_stylebox_override("hover")
		btn.remove_theme_stylebox_override("pressed")


# ── Utility ──────────────────────────────────────────────────────────────────

func _closest_color_idx(palette: Array[Color], target: Color) -> int:
	var best := 0
	var best_dist := INF
	for i: int in range(palette.size()):
		var dr: float = palette[i].r - target.r
		var dg: float = palette[i].g - target.g
		var db: float = palette[i].b - target.b
		var d: float = dr * dr + dg * dg + db * db
		if d < best_dist:
			best_dist = d
			best = i
	return best
