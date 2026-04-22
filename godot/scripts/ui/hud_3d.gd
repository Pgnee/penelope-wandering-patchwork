extends CanvasLayer

## Main 3D game HUD — always-visible overlay.
## Coin counter, material icons, Penelope mood hearts, expedition status, room name.
## StuffieBtn and PauseBtn connect via call_group to living_room_ui.

@onready var _coin_label: Label           = $TopLeft/Coins
@onready var _mood_hearts: HBoxContainer  = $TopRight/MoodHearts
@onready var _comfort_bar: ProgressBar    = $TopRight/ComfortBar
@onready var _cozy_label: Label           = $TopRight/CozyScore
@onready var _expedition_status: HBoxContainer = $BottomRight/ExpeditionStatus
@onready var _interact_prompt: Label      = $BottomCenter/InteractPrompt
@onready var _room_label: Label           = $TopCenter/RoomLabel
@onready var _material_bar: HBoxContainer = $TopLeft/Materials
@onready var _pause_btn: Button           = $TopLeft/PauseBtn
var _stuffie_btn: Button = null

const HEART_FULL  := "♥"
const HEART_EMPTY := "♡"

const MAT_ICONS := {
	"cotton_fluff":     "🪶",
	"yarn_skein":       "🧶",
	"button_common":    "🔘",
	"glitter_dust":     "✨",
	"stardust":         "⭐",
	"golden_thread":    "🌟",
	"old_button":       "🔵",
	"felt_scrap":       "🟫",
	"ribbon_curl":      "🎀",
	"moonlight_thread": "🌙",
	"dewdrop_gem":      "💧",
	"bloom_petal":      "🌸",
	"acorn_cap":        "🌰",
	"copper_needle":    "🪡",
	"dream_dust":       "💭",
	"memory_shard":     "💎",
	"friendship_token": "🤝",
	"patchwork_square": "🎨",
}

const STUFFIE_ICONS := {
	"bear":     "🐻",
	"rabbit":   "🐰",
	"fox":      "🦊",
	"cat":      "🐱",
	"elephant": "🐘",
	"dragon":   "🐉",
	"penguin":  "🐧",
	"owl":      "🦉",
	"deer":     "🦌",
	"wolf":     "🐺",
	"hamster":  "🐹",
	"frog":     "🐸",
	"hedgehog": "🦔",
	"raccoon":  "🦝",
	"squirrel": "🐿️",
	"lamb":     "🐑",
	"parrot":   "🦜",
	"swan":     "🦢",
	"mouse":    "🐭",
	"turtle":   "🐢",
}

var _current_room: String = "Living Room"
var _exp_rebuild_timer: float = 0.0


func _ready() -> void:
	GameState.currency_changed.connect(_on_currency_changed)
	GameState.mood_changed.connect(_on_mood_changed)
	GameState.comfort_changed.connect(_on_comfort_changed)
	GameState.coziness_changed.connect(_on_coziness_changed)
	GameState.material_changed.connect(_on_material_changed)
	GameState.expedition_started.connect(_on_expedition_started)
	GameState.expedition_completed.connect(_on_expedition_completed)

	_stuffie_btn = get_node_or_null("TopLeft/StuffieBtn")
	if _pause_btn:
		_pause_btn.pressed.connect(_open_missions)
	if _stuffie_btn:
		_stuffie_btn.pressed.connect(_open_stuffies)

	# Init display values
	_on_currency_changed(GameState.currency)
	_on_mood_changed(GameState.get_mood())
	_on_comfort_changed(GameState.get_comfort())
	_on_coziness_changed(GameState.get_coziness_score())
	_rebuild_materials()
	_rebuild_expedition_status()


func _on_currency_changed(amount: int) -> void:
	if _coin_label:
		_coin_label.text = "💰 %d" % amount


func _on_mood_changed(mood: float) -> void:
	if _mood_hearts == null:
		return
	for child in _mood_hearts.get_children():
		child.queue_free()
	var filled := 3 if mood >= 71.0 else (2 if mood >= 31.0 else 1)
	for i in range(3):
		var lbl := Label.new()
		lbl.text = HEART_FULL if i < filled else HEART_EMPTY
		lbl.modulate = Color(1.0, 0.40, 0.55) if i < filled else Color(0.5, 0.4, 0.5)
		lbl.add_theme_font_size_override("font_size", 28)
		_mood_hearts.add_child(lbl)


func _on_comfort_changed(comfort: float) -> void:
	if _comfort_bar:
		_comfort_bar.value = comfort


func _on_coziness_changed(score: float) -> void:
	if _cozy_label:
		_cozy_label.text = "✦ Cozy: %.0f%%" % score


func _on_material_changed(_mat_type: String, _amount: int) -> void:
	_rebuild_materials()


func _rebuild_materials() -> void:
	if _material_bar == null:
		return
	for child in _material_bar.get_children():
		child.queue_free()
	for mat_type: String in MAT_ICONS.keys():
		var amount: int = GameState.get_material(mat_type)
		if amount > 0:
			var lbl := Label.new()
			lbl.text = "%s×%d" % [MAT_ICONS[mat_type], amount]
			lbl.add_theme_font_size_override("font_size", 16)
			_material_bar.add_child(lbl)


func _rebuild_expedition_status() -> void:
	if _expedition_status == null:
		return
	for child in _expedition_status.get_children():
		child.queue_free()
	for eid: String in GameState.active_expeditions.keys():
		var exp: Dictionary     = GameState.active_expeditions[eid]
		var remaining: float    = float(exp.get("time_remaining", 0.0))
		var total: float        = float(exp.get("time_total", 1.0))
		var progress: float     = clampf(1.0 - remaining / maxf(total, 1.0), 0.0, 1.0)
		var stuffie_ids: Array  = exp.get("stuffie_ids", [])
		var container := HBoxContainer.new()
		for sid: String in stuffie_ids:
			var icon := Label.new()
			var stype: String = GameState.stuffie_roster.get(sid, {}).get("type", "bear")
			icon.text = STUFFIE_ICONS.get(stype, "🧸")
			icon.add_theme_font_size_override("font_size", 20)
			container.add_child(icon)
		var time_str: String
		if remaining >= 3600.0:
			var hrs := int(remaining) / 3600
			var mins := (int(remaining) % 3600) / 60
			time_str = " %dh%02dm" % [hrs, mins]
		elif remaining >= 60.0:
			var mins := int(remaining) / 60
			var secs := int(remaining) % 60
			time_str = " %d:%02d" % [mins, secs]
		else:
			time_str = " %ds" % int(remaining)
		var timer_lbl := Label.new()
		timer_lbl.text = time_str
		timer_lbl.add_theme_font_size_override("font_size", 14)
		if progress >= 0.85:
			timer_lbl.modulate = Color(0.40, 1.00, 0.50)
		elif progress >= 0.50:
			timer_lbl.modulate = Color(1.00, 0.95, 0.40)
		else:
			timer_lbl.modulate = Color(1.00, 0.78, 0.40)
		container.add_child(timer_lbl)
		_expedition_status.add_child(container)


func _on_expedition_started(_eid: String) -> void:
	_rebuild_expedition_status()


func _on_expedition_completed(_eid: String, outcome: Dictionary) -> void:
	_rebuild_expedition_status()
	_flash_expedition_complete(outcome)


func _flash_expedition_complete(outcome: Dictionary) -> void:
	var success: bool = outcome.get("success", false)
	var notif := Label.new()
	notif.text = "✦ Stuffies returned!  " + ("Great success!" if success else "Safe but empty-handed.")
	notif.add_theme_font_size_override("font_size", 22)
	notif.modulate = Color(0.40, 1.00, 0.55) if success else Color(1.00, 0.78, 0.40)
	notif.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	notif.set_anchors_preset(Control.PRESET_CENTER_TOP)
	notif.offset_left  = -240.0
	notif.offset_right = 240.0
	notif.offset_top   = 60.0
	notif.offset_bottom = 95.0
	add_child(notif)
	var tween := create_tween()
	tween.tween_property(notif, "position:y", notif.position.y - 55.0, 1.8)
	tween.parallel().tween_property(notif, "modulate:a", 0.0, 1.8)
	tween.tween_callback(notif.queue_free)


func _process(delta: float) -> void:
	# Rebuild expedition status at 1 Hz to avoid per-frame GC churn
	if not GameState.active_expeditions.is_empty():
		_exp_rebuild_timer -= delta
		if _exp_rebuild_timer <= 0.0:
			_exp_rebuild_timer = 1.0
			_rebuild_expedition_status()


func set_room_name(name: String) -> void:
	_current_room = name
	if _room_label:
		_room_label.text = name


func _open_missions() -> void:
	get_tree().call_group("living_room_ui", "open_mission_panel")


func _open_stuffies() -> void:
	get_tree().call_group("living_room_ui", "open_stuffie_panel")
