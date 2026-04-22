extends "res://scripts/3d/room_base.gd"

## Kitchen room controller.
## Cooking mechanic: select ingredients (materials) and cook meals.
## Meals give time-limited energy buffs to all stuffies.

const MEAL_RECIPES := {
	# ── Simple meals ──────────────────────────────────────────────────────────
	"honey_toast": {
		"name": "Honey Toast",
		"ingredients": {GameState.MATERIAL_COTTON: 2},
		"energy_boost": 30.0, "mood_boost": 5.0, "buff_duration": 300.0,
		"description": "A warm slice with golden honey. Everyone loves it.",
	},
	"berry_muffin": {
		"name": "Berry Muffin",
		"ingredients": {GameState.MATERIAL_COTTON: 1, GameState.MATERIAL_BUTTON: 1},
		"energy_boost": 40.0, "mood_boost": 8.0, "buff_duration": 480.0,
		"description": "Stuffed with wild berries. The kitchen smells wonderful.",
	},
	"acorn_bread": {
		"name": "Acorn Bread",
		"ingredients": {GameState.MATERIAL_ACORN_CAP: 2, GameState.MATERIAL_COTTON: 2},
		"energy_boost": 45.0, "mood_boost": 8.0, "buff_duration": 540.0,
		"description": "Dense and nutty, this bread keeps stuffies full on long expeditions.",
	},
	"berry_jam_toast": {
		"name": "Berry Jam Toast",
		"ingredients": {GameState.MATERIAL_BLOOM_PETAL: 2, GameState.MATERIAL_COTTON: 1},
		"energy_boost": 35.0, "mood_boost": 10.0, "buff_duration": 480.0,
		"description": "Toast slathered in bloom-petal jam. The colour is gorgeous.",
	},
	# ── Hearty meals ──────────────────────────────────────────────────────────
	"golden_porridge": {
		"name": "Golden Porridge",
		"ingredients": {GameState.MATERIAL_COTTON: 3, GameState.MATERIAL_YARN: 1},
		"energy_boost": 50.0, "mood_boost": 10.0, "buff_duration": 600.0,
		"description": "A thick, warm bowl. Perfect before a long expedition.",
	},
	"moonbloom_tea": {
		"name": "Moonbloom Tea",
		"ingredients": {GameState.MATERIAL_MOONLIGHT: 1, GameState.MATERIAL_BLOOM_PETAL: 1},
		"energy_boost": 40.0, "mood_boost": 15.0, "buff_duration": 600.0,
		"description": "Brewed under moonlight. Calms even the most anxious stuffie.",
	},
	"dewdrop_soup": {
		"name": "Dewdrop Soup",
		"ingredients": {GameState.MATERIAL_DEWDROP: 2},
		"energy_boost": 55.0, "mood_boost": 12.0, "buff_duration": 720.0,
		"description": "Clear as glass, warm as morning. Each drop caught at dawn.",
	},
	"patchwork_pie": {
		"name": "Patchwork Pie",
		"ingredients": {GameState.MATERIAL_PATCH_SQUARE: 1, GameState.MATERIAL_COTTON: 2, GameState.MATERIAL_BUTTON: 1},
		"energy_boost": 55.0, "mood_boost": 15.0, "buff_duration": 720.0,
		"description": "A pie as colourful as the world. Each slice is a surprise.",
	},
	# ── Special feasts ────────────────────────────────────────────────────────
	"stardust_cake": {
		"name": "Stardust Cake",
		"ingredients": {GameState.MATERIAL_COTTON: 2, GameState.MATERIAL_STARDUST: 1},
		"energy_boost": 60.0, "mood_boost": 15.0, "buff_duration": 900.0,
		"description": "A rare treat that sparkles. Stuffies remember this one for weeks.",
	},
	"dream_pudding": {
		"name": "Dream Pudding",
		"ingredients": {GameState.MATERIAL_DREAM_DUST: 1, GameState.MATERIAL_COTTON: 3},
		"energy_boost": 50.0, "mood_boost": 20.0, "buff_duration": 900.0,
		"description": "Shimmery and soft. Stuffies who eat it report excellent dreams that night.",
	},
	"friendship_soup": {
		"name": "Friendship Soup",
		"ingredients": {GameState.MATERIAL_FRIEND_TOKEN: 1, GameState.MATERIAL_COTTON: 2},
		"energy_boost": 45.0, "mood_boost": 25.0, "buff_duration": 900.0,
		"description": "Made to share. Everyone's mood goes up — including Penelope's.",
	},
	"starlight_stew": {
		"name": "Starlight Stew",
		"ingredients": {GameState.MATERIAL_STARDUST: 2, GameState.MATERIAL_YARN: 1},
		"energy_boost": 65.0, "mood_boost": 18.0, "buff_duration": 1200.0,
		"description": "A slow-cooked stew that glows gently in the dark. Extraordinary.",
	},
	"moonlight_broth": {
		"name": "Moonlight Broth",
		"ingredients": {GameState.MATERIAL_MOONLIGHT: 2, GameState.MATERIAL_DEWDROP: 1},
		"energy_boost": 70.0, "mood_boost": 20.0, "buff_duration": 1200.0,
		"description": "Reserved for the coldest nights and the longest expeditions. Deeply restorative.",
	},
	"golden_sunrise": {
		"name": "Golden Sunrise Drink",
		"ingredients": {GameState.MATERIAL_GOLDEN_THREAD: 1, GameState.MATERIAL_STARDUST: 1},
		"energy_boost": 80.0, "mood_boost": 30.0, "buff_duration": 1800.0,
		"description": "One small sip and the room brightens. Made from the rarest ingredients — serve only for special occasions.",
	},
}

var _active_meal_buff: Dictionary = {}
var _buff_timer: float = 0.0

@onready var _recipe_panel: Control = $HUD/RecipePanel
@onready var _cook_btn: Button = $HUD/RecipePanel/VBox/CookBtn
@onready var _recipe_list: VBoxContainer = $HUD/RecipePanel/VBox/RecipeList
@onready var _buff_label: Label = $HUD/BuffStatus

var _selected_recipe: String = ""


func _init_room() -> void:
	room_name_display = "Kitchen"
	music_track = "home_day"
	if _cook_btn:
		_cook_btn.pressed.connect(_cook_meal)
	_refresh_recipe_list()
	_rebuild_buff_display()


func _process(delta: float) -> void:
	if _buff_timer > 0.0:
		_buff_timer -= delta
		_rebuild_buff_display()
		if _buff_timer <= 0.0:
			_active_meal_buff = {}
			_rebuild_buff_display()


func _refresh_recipe_list() -> void:
	if _recipe_list == null:
		return
	for child in _recipe_list.get_children():
		child.queue_free()
	for recipe_id in MEAL_RECIPES.keys():
		var recipe: Dictionary = MEAL_RECIPES[recipe_id]
		var can_cook := _can_afford(recipe["ingredients"])
		var btn := Button.new()
		btn.text = "%s%s — %s" % [
			recipe["name"],
			"" if can_cook else " (need more materials)",
			_ingredient_summary(recipe["ingredients"])
		]
		btn.disabled = not can_cook
		btn.pressed.connect(func(): _select_recipe(recipe_id))
		_recipe_list.add_child(btn)


func _can_afford(ingredients: Dictionary) -> bool:
	for mat_type in ingredients.keys():
		if GameState.get_material(mat_type) < int(ingredients[mat_type]):
			return false
	return true


func _ingredient_summary(ingredients: Dictionary) -> String:
	var parts := []
	for mat_type in ingredients.keys():
		parts.append("%s×%d" % [mat_type, int(ingredients[mat_type])])
	return ", ".join(parts)


func _select_recipe(recipe_id: String) -> void:
	_selected_recipe = recipe_id
	if _cook_btn:
		_cook_btn.disabled = false
		_cook_btn.text = "Cook %s" % MEAL_RECIPES[recipe_id]["name"]


func _cook_meal() -> void:
	if _selected_recipe.is_empty():
		return
	var recipe: Dictionary = MEAL_RECIPES[_selected_recipe]
	if not _can_afford(recipe["ingredients"]):
		return
	# Spend ingredients
	for mat_type in recipe["ingredients"].keys():
		GameState.spend_material(mat_type, int(recipe["ingredients"][mat_type]))
	# Apply buff to all stuffies
	for sid in GameState.stuffie_roster.keys():
		var s: Dictionary = GameState.stuffie_roster[sid]
		s["energy"] = minf(GameState.STUFFIE_ENERGY_MAX, float(s["energy"]) + float(recipe["energy_boost"]))
		s["mood"] = minf(GameState.STUFFIE_MOOD_MAX, float(s["mood"]) + float(recipe["mood_boost"]))
	# Apply coziness boost (time-limited)
	_active_meal_buff = recipe.duplicate()
	_buff_timer = float(recipe["buff_duration"])
	GameState.add_comfort(5.0)
	GameState.add_mood(3.0)
	SoundFx.play("cooking_complete")
	_rebuild_buff_display()
	_refresh_recipe_list()


func _rebuild_buff_display() -> void:
	if _buff_label == null:
		return
	if _active_meal_buff.is_empty() or _buff_timer <= 0.0:
		_buff_label.text = "No active meal buff."
		return
	_buff_label.text = "Active: %s (%.0fs remaining)" % [_active_meal_buff.get("name", "?"), _buff_timer]
