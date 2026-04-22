extends Control

var currency_label: Label
var comfort_bar: ProgressBar
var mood_bar: ProgressBar
var animal_name_label: Label
var building_label: Label
var outfit_label: Label
var missions_panel: PanelContainer
var missions_list: VBoxContainer
var decor_panel: PanelContainer
var decor_list: VBoxContainer
var outfits_panel: PanelContainer
var outfits_list: VBoxContainer
var chores_list: VBoxContainer
var interact_btn: Button
var build_btn: Button
var bg_far: TextureRect
var decor_layer: Control
var hearts_label: Label
var mood_tag_label: Label
var pet_penelope: Node2D
var pet_viewport: SubViewportContainer
var _bg_swap_tween: Tween

const SparkleEffect := preload("res://scripts/sparkle_effect.gd")
const Tutorial := preload("res://scripts/tutorial.gd")
const PenelopeUiTheme := preload("res://scripts/ui/penelope_ui_theme.gd")

const MAX_COTTAGE_BG_LEVEL := 12
const BG_COTTAGE_PATH := "res://textures/bg_cottage_lvl%02d_day.png"

## Save files may still reference legacy "rug" from decorations[].
const LEGACY_DECOR_PROP_ID := {
	"rug": "rug_woven",
}


func _ready() -> void:
	theme = PenelopeUiTheme.build()
	currency_label = $TopBar/CurrencyLabel
	comfort_bar = $TopBar/ComfortBar
	mood_bar = $TopBar/MoodBar
	animal_name_label = $GameArea/MainHBox/CenterColumn/AnimalName
	building_label = $GameArea/MainHBox/CenterColumn/BuildingLabel
	outfit_label = $GameArea/MainHBox/CenterColumn/OutfitLabel
	missions_panel = $MissionsPanel
	missions_list = $MissionsPanel/MarginContainer/MissionsVBox/MissionsList
	decor_panel = $DecorPanel
	decor_list = $DecorPanel/DecorMargin/DecorVBox/DecorScroll/DecorList
	outfits_panel = $OutfitsPanel
	outfits_list = $OutfitsPanel/OutfitsMargin/OutfitsVBox/OutfitsScroll/OutfitsList
	chores_list = $GameArea/MainHBox/ChoresCard/ChoresPanel/ChoresList
	interact_btn = $BottomDock/BottomCard/ActionBar/InteractButton
	build_btn = $BottomDock/BottomCard/ActionBar/BuildButton
	bg_far = $BgFar
	decor_layer = $GameArea/MainHBox/CenterColumn/PetStageCard/PetStageInner/PetStageStack/FloorDecorLayer
	hearts_label = $GameArea/MainHBox/CenterColumn/MoodOnPetRow/HeartsLabel
	mood_tag_label = $GameArea/MainHBox/CenterColumn/MoodOnPetRow/MoodTagLabel
	pet_penelope = $GameArea/MainHBox/CenterColumn/PetStageCard/PetStageInner/PetStageStack/PetViewportContainer/SubViewport/PetPenelope
	pet_viewport = $GameArea/MainHBox/CenterColumn/PetStageCard/PetStageInner/PetStageStack/PetViewportContainer
	pet_penelope.petting_requested.connect(_on_pet_penelope_tapped)

	GameState.snap_decor_to_stage_slots()

	GameState.currency_changed.connect(_on_currency_changed)
	GameState.mood_changed.connect(_on_mood_changed)
	GameState.comfort_changed.connect(_on_comfort_changed)
	GameState.mission_completed.connect(_on_mission_completed)
	GameState.building_upgraded.connect(_on_building_upgraded)
	GameState.outfit_changed.connect(_on_outfit_changed)
	GameState.decor_changed.connect(_on_decor_changed)

	_refresh_ui()
	_refresh_chore_buttons()
	_refresh_decor_shop()
	_refresh_outfits_shop()
	call_deferred("_refresh_decor_layer")

	var tut := CanvasLayer.new()
	tut.set_script(Tutorial)
	add_child(tut)


func _on_decor_changed() -> void:
	_refresh_decor_layer()
	_refresh_decor_shop()


func _refresh_ui() -> void:
	currency_label.text = "\u2728 %d coins" % GameState.currency
	mood_bar.value = GameState.get_mood()
	comfort_bar.value = GameState.get_comfort()
	animal_name_label.text = GameState.stuffed_animal["name"]
	_update_mood_on_pet()
	_update_outfit_label()

	if GameState.buildings.has("Cottage"):
		var lv: int = int(GameState.buildings["Cottage"]["level"])
		building_label.text = "Cottage  Lvl %d" % lv
		var cost := GameState.get_cottage_upgrade_cost()
		build_btn.text = "Upgrade (%d)" % cost
		_apply_cottage_background(lv)
	else:
		building_label.text = "No building yet"
		build_btn.text = "Upgrade"
		_apply_cottage_background(1)

	_refresh_missions_list()
	_refresh_chore_buttons()


func _apply_cottage_background(level: int) -> void:
	var lv: int = clampi(level, 1, MAX_COTTAGE_BG_LEVEL)
	var bg_path: String = BG_COTTAGE_PATH % lv
	if not ResourceLoader.exists(bg_path):
		return
	var new_tex: Texture2D = load(bg_path) as Texture2D
	var target_mod := Color(1.0, 0.95 + 0.01 * float(lv - 1), 1.0, 1.0)
	if bg_far.texture == new_tex:
		bg_far.modulate = target_mod
		return
	if _bg_swap_tween and is_instance_valid(_bg_swap_tween):
		_bg_swap_tween.kill()
	_bg_swap_tween = create_tween()
	_bg_swap_tween.tween_property(bg_far, "modulate", Color(0.82, 0.78, 0.9, 0.85), 0.14)
	_bg_swap_tween.tween_callback(
		func() -> void:
			bg_far.texture = new_tex
	)
	_bg_swap_tween.tween_property(bg_far, "modulate", target_mod, 0.45).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_SINE)


func _decor_prop_texture_path(decor_id: String) -> String:
	var pid: String = String(LEGACY_DECOR_PROP_ID.get(decor_id, decor_id))
	return "res://textures/prop_%s_01.png" % pid


func _update_mood_on_pet() -> void:
	var m := GameState.get_mood()
	var band := GameState.get_mood_band()
	match band:
		"sad":
			hearts_label.text = "<3 · ·"
			mood_tag_label.text = "Needs hugs"
			mood_tag_label.modulate = Color(0.65, 0.55, 0.75, 1.0)
		"neutral":
			hearts_label.text = "<3 <3 ·"
			mood_tag_label.text = "Cozy"
			mood_tag_label.modulate = Color(0.45, 0.3, 0.4, 1.0)
		_:
			hearts_label.text = "<3 <3 <3"
			mood_tag_label.text = "Super happy!"
			mood_tag_label.modulate = Color(0.95, 0.4, 0.55, 1.0)


func _update_outfit_label() -> void:
	var e := GameState.equipped_outfit_id
	if e.is_empty():
		outfit_label.text = "Outfit: none"
		return
	var name := e
	for o in GameState.get_outfit_defs():
		if o.get("id", "") == e:
			name = String(o.get("name", e))
			break
	outfit_label.text = "Outfit: %s" % name


func _refresh_chore_buttons() -> void:
	for c in chores_list.get_children():
		c.queue_free()
	var ids: Array = GameState.get_chore_ids_unlocked()
	ids.sort()
	for chore_id in ids:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 4)
		var btn := Button.new()
		btn.text = GameState.get_chore_label(String(chore_id))
		btn.set_meta("chore_id", String(chore_id))
		btn.custom_minimum_size = Vector2(120, 32)
		btn.pressed.connect(_on_chore_pressed.bind(String(chore_id)))
		var cd := Label.new()
		cd.name = "CooldownLabel"
		cd.add_theme_font_size_override("font_size", 11)
		cd.add_theme_color_override("font_color", Color(0.5, 0.35, 0.4, 1.0))
		row.add_child(btn)
		row.add_child(cd)
		chores_list.add_child(row)
	_refresh_chore_cooldown_labels()


func _process(_delta: float) -> void:
	if chores_list.get_child_count() > 0:
		_refresh_chore_cooldown_labels()


func _refresh_chore_cooldown_labels() -> void:
	for row in chores_list.get_children():
		if not row is HBoxContainer:
			continue
		var cd_lbl: Label = row.get_node_or_null("CooldownLabel") as Label
		if cd_lbl == null:
			continue
		var btn: Button = null
		for ch in row.get_children():
			if ch is Button:
				btn = ch
				break
		if btn == null or not btn.has_meta("chore_id"):
			continue
		var chore_id := String(btn.get_meta("chore_id"))
		var left := GameState.get_chore_cooldown_remaining(chore_id)
		if left > 0.0:
			cd_lbl.text = "%.0fs" % left
			btn.disabled = true
		else:
			cd_lbl.text = ""
			btn.disabled = not GameState.can_do_chore(chore_id)


func _on_chore_pressed(chore_id: String) -> void:
	SoundFx.play_ui_click()
	if GameState.do_chore(chore_id):
		_spawn_sparkle_at_pet()
		_refresh_ui()


func _refresh_decor_layer() -> void:
	for c in decor_layer.get_children():
		c.queue_free()
	if not GameState.buildings.has("Cottage"):
		return
	GameState.migrate_cottage_placements()
	var placements: Array = GameState.buildings["Cottage"]["placements"]
	var sz := decor_layer.size
	if sz.x < 1.0 or sz.y < 1.0:
		return
	var fallback_tex: Texture2D = load("res://textures/char_penelope_placeholder.svg") as Texture2D
	for p in placements:
		if not p is Dictionary:
			continue
		var d: Dictionary = p
		var did := String(d.get("id", ""))
		var path := _decor_prop_texture_path(did)
		var tex: Texture2D = fallback_tex
		if ResourceLoader.exists(path):
			tex = load(path) as Texture2D
		var layer: String = GameState.get_decor_layer(did)
		var prop_px := 102.0
		if layer == "floor" or did.contains("rug"):
			prop_px = 168.0
		elif layer == "wall":
			prop_px = 112.0
		elif did.contains("plant") or did.contains("lamp"):
			prop_px = 118.0
		elif did.contains("dollhouse") or did.contains("bunting"):
			prop_px = 128.0
		var wrap_w := prop_px
		var wrap_h := prop_px
		match layer:
			"floor":
				wrap_w = prop_px * 1.62
				wrap_h = prop_px * 0.74
			"wall":
				wrap_w = prop_px * 0.76
				wrap_h = prop_px * 1.28
		var nx := float(d.get("nx", 0.5))
		var ny := float(d.get("ny", 0.5))
		var wrap := Control.new()
		wrap.custom_minimum_size = Vector2(wrap_w, wrap_h)
		wrap.size = Vector2(wrap_w, wrap_h)
		wrap.position = Vector2(nx * sz.x - wrap_w * 0.5, ny * sz.y - wrap_h * 0.5)
		if layer != "wall":
			var grad := Gradient.new()
			grad.set_color(0, Color(0.08, 0.05, 0.12, 0.34))
			grad.set_color(1, Color(0.08, 0.05, 0.12, 0.0))
			var gtex := GradientTexture2D.new()
			gtex.gradient = grad
			gtex.width = 64
			gtex.height = 64
			gtex.fill_from = Vector2(0.5, 1.0)
			gtex.fill_to = Vector2(0.5, 0.0)
			var contact := TextureRect.new()
			contact.texture = gtex
			contact.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			contact.stretch_mode = TextureRect.STRETCH_SCALE
			var sh_w := wrap_w * 0.9
			var sh_h: float = maxf(12.0, wrap_h * 0.15)
			contact.custom_minimum_size = Vector2(sh_w, sh_h)
			contact.size = Vector2(sh_w, sh_h)
			contact.position = Vector2((wrap_w - sh_w) * 0.5, wrap_h - sh_h * 0.92)
			wrap.add_child(contact)
		var tr := TextureRect.new()
		tr.texture = tex
		tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tr.custom_minimum_size = Vector2(wrap_w, wrap_h)
		tr.size = Vector2(wrap_w, wrap_h)
		tr.position = Vector2.ZERO
		var depth := clampf((ny - 0.35) / 0.55, 0.0, 1.0)
		tr.modulate = Color(1.0, 0.98 - 0.04 * depth, 1.0, 0.97 - 0.06 * depth)
		wrap.add_child(tr)
		decor_layer.add_child(wrap)


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		call_deferred("_refresh_decor_layer")


# ── signal handlers ────────────────────────────────────────────────────────────
func _on_currency_changed(amount: int) -> void:
	currency_label.text = "\u2728 %d coins" % amount


func _on_mood_changed(mood: float) -> void:
	mood_bar.value = mood
	_update_mood_on_pet()


func _on_comfort_changed(c: float) -> void:
	comfort_bar.value = c


func _on_mission_completed(_id: String) -> void:
	SoundFx.play_ui_success()
	_refresh_missions_list()


func _on_building_upgraded(_bname: String, _level: int) -> void:
	GameState.snap_decor_to_stage_slots()
	_refresh_ui()
	_spawn_sparkle_at_pet()
	call_deferred("_refresh_decor_layer")


func _on_outfit_changed(_id: String) -> void:
	_update_outfit_label()


# ── button callbacks ──────────────────────────────────────────────────────────
func _on_interact_pressed() -> void:
	_perform_pet_penelope_interaction()


func _on_pet_penelope_tapped() -> void:
	_perform_pet_penelope_interaction()


func _perform_pet_penelope_interaction() -> void:
	SoundFx.play_ui_click()
	GameState.interact_with_animal()
	if pet_penelope and pet_penelope.has_method("play_interact_reaction"):
		pet_penelope.play_interact_reaction()
	_spawn_sparkle_at_pet()


func _on_build_pressed() -> void:
	SoundFx.play_ui_click()
	var cost := GameState.get_cottage_upgrade_cost()
	if GameState.upgrade_building("Cottage", cost):
		_refresh_ui()
		_spawn_sparkle_at_pet()


func _on_missions_pressed() -> void:
	SoundFx.play_ui_click()
	missions_panel.visible = not missions_panel.visible
	if missions_panel.visible:
		_refresh_missions_list()


func _on_decor_pressed() -> void:
	SoundFx.play_ui_click()
	decor_panel.visible = not decor_panel.visible
	if decor_panel.visible:
		_refresh_decor_shop()


func _on_outfits_pressed() -> void:
	SoundFx.play_ui_click()
	outfits_panel.visible = not outfits_panel.visible
	if outfits_panel.visible:
		_refresh_outfits_shop()


func _on_minigame1_pressed() -> void:
	SoundFx.play_ui_click()
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/minigames/patch_the_tear.tscn")


func _on_minigame2_pressed() -> void:
	SoundFx.play_ui_click()
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/minigames/match_pairs.tscn")


func _on_menu_pressed() -> void:
	SoundFx.play_ui_click()
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func _refresh_missions_list() -> void:
	for child in missions_list.get_children():
		child.queue_free()

	var active: Array = GameState.get_active_missions()
	if active.is_empty():
		var lbl := Label.new()
		lbl.text = "All missions complete!"
		missions_list.add_child(lbl)
		return

	for entry in active:
		var lbl := Label.new()
		lbl.text = "%s  (+%d coins)" % [entry["data"]["description"], entry["data"]["reward"]]
		missions_list.add_child(lbl)


func _refresh_decor_shop() -> void:
	for c in decor_list.get_children():
		c.queue_free()
	var cap := GameState.get_decor_slot_cap()
	var placed := GameState.count_placed_decor()
	var placed_ids: Dictionary = {}
	if GameState.buildings.has("Cottage"):
		GameState.migrate_cottage_placements()
		for p in GameState.buildings["Cottage"]["placements"]:
			placed_ids[String(p.get("id", ""))] = true
	for d in GameState.get_decor_defs():
		var did := String(d.get("id", ""))
		var row := HBoxContainer.new()
		var lbl := Label.new()
		lbl.text = "%s — %d coins (+Comfort %d)" % [
			String(d.get("name", did)),
			int(d.get("cost", 0)),
			int(d.get("comfort_bonus", 0)),
		]
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var btn := Button.new()
		if placed_ids.has(did):
			btn.text = "Placed"
			btn.disabled = true
		elif did in GameState.owned_decor:
			btn.text = "Owned"
			btn.disabled = true
		elif placed >= cap:
			btn.text = "No room"
			btn.disabled = true
		else:
			btn.text = "Buy"
			btn.pressed.connect(_on_buy_decor.bind(did))
		row.add_child(lbl)
		row.add_child(btn)
		decor_list.add_child(row)


func _on_buy_decor(decor_id: String) -> void:
	SoundFx.play_ui_click()
	if GameState.buy_and_place_decor(decor_id):
		SoundFx.play_ui_success()
		GameState.snap_decor_to_stage_slots()
	_refresh_ui()
	_refresh_decor_shop()
	_refresh_decor_layer()


func _refresh_outfits_shop() -> void:
	for c in outfits_list.get_children():
		c.queue_free()
	for o in GameState.get_outfit_defs():
		var oid := String(o.get("id", ""))
		var row := HBoxContainer.new()
		var lbl := Label.new()
		var pct1 := int(o.get("patch_coin_pct", 0))
		var pct2 := int(o.get("mood_pet_pct", 0))
		lbl.text = "%s — %d coins (+%d%% patch / +%d%% pet mood)" % [
			String(o.get("name", oid)),
			int(o.get("cost", 0)),
			pct1,
			pct2,
		]
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var buy := Button.new()
		var eq := Button.new()
		if oid in GameState.owned_outfits:
			buy.text = "Owned"
			buy.disabled = true
			eq.text = "Equip" if GameState.equipped_outfit_id != oid else "Equipped"
			eq.disabled = GameState.equipped_outfit_id == oid
			eq.pressed.connect(_on_equip_outfit.bind(oid))
		else:
			buy.text = "Buy"
			buy.pressed.connect(_on_buy_outfit.bind(oid))
			eq.text = "Equip"
			eq.disabled = true
		row.add_child(lbl)
		row.add_child(buy)
		row.add_child(eq)
		outfits_list.add_child(row)


func _on_buy_outfit(outfit_id: String) -> void:
	SoundFx.play_ui_click()
	if GameState.buy_outfit(outfit_id):
		SoundFx.play_ui_success()
	_refresh_outfits_shop()
	_refresh_ui()


func _on_equip_outfit(outfit_id: String) -> void:
	SoundFx.play_ui_click()
	GameState.equip_outfit(outfit_id)
	_refresh_outfits_shop()
	_update_outfit_label()


func _spawn_sparkle_at_pet() -> void:
	var host: Node2D = $FxLayer/ParticlesHost
	var sparkle := CPUParticles2D.new()
	sparkle.set_script(SparkleEffect)
	host.add_child(sparkle)
	var center := pet_viewport.get_global_rect().get_center()
	sparkle.global_position = center
	sparkle.emit_burst()
