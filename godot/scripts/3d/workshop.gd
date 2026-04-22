extends "res://scripts/3d/room_base.gd"

## Workshop room controller.
## Crafting: combine materials to make decorations, sew new stuffies, repair gear.
## Hosts the Yarn Weave minigame on the loom.

const CRAFT_RECIPES := {
	# ── Basic decorations ─────────────────────────────────────────────────────
	"craft_rug": {
		"name": "Woven Rug",
		"type": "decor", "decor_id": "craft_rug_01",
		"ingredients": {GameState.MATERIAL_YARN: 3, GameState.MATERIAL_COTTON: 2},
		"comfort_bonus": 8.0,
		"description": "A soft woven rug for the living room floor.",
	},
	"craft_curtain": {
		"name": "Fabric Curtains",
		"type": "decor", "decor_id": "craft_curtain_01",
		"ingredients": {GameState.MATERIAL_COTTON: 4, GameState.MATERIAL_YARN: 1},
		"comfort_bonus": 6.0,
		"description": "Gentle curtains to soften the window light.",
	},
	"craft_cushion": {
		"name": "Embroidered Cushion",
		"type": "decor", "decor_id": "craft_cushion_01",
		"ingredients": {GameState.MATERIAL_COTTON: 3, GameState.MATERIAL_GLITTER: 1},
		"comfort_bonus": 7.0,
		"description": "A plump cushion with glittering thread patterns.",
	},
	"craft_lantern": {
		"name": "Glitter Lantern",
		"type": "decor", "decor_id": "craft_lantern_01",
		"ingredients": {GameState.MATERIAL_GLITTER: 2, GameState.MATERIAL_BUTTON: 2},
		"comfort_bonus": 9.0,
		"description": "A small glowing lantern of buttons and stardust.",
	},
	"craft_starmap": {
		"name": "Stardust Wall Map",
		"type": "decor", "decor_id": "craft_starmap_01",
		"ingredients": {GameState.MATERIAL_STARDUST: 2, GameState.MATERIAL_OLD_BUTTON: 1},
		"comfort_bonus": 12.0,
		"description": "A constellation map stitched in stardust. Shows the whole patchwork world.",
	},
	"craft_felt_banner": {
		"name": "Felt Banner",
		"type": "decor", "decor_id": "craft_felt_banner_01",
		"ingredients": {GameState.MATERIAL_FELT_SCRAP: 4},
		"comfort_bonus": 6.0,
		"description": "Colourful felt pennants to string across the ceiling.",
	},
	"craft_ribbon_bow": {
		"name": "Ribbon Bow Arrangement",
		"type": "decor", "decor_id": "craft_ribbon_bow_01",
		"ingredients": {GameState.MATERIAL_RIBBON: 3},
		"comfort_bonus": 5.0,
		"description": "Soft ribbon bows tied together into a charming display.",
	},
	"craft_bloom_garland": {
		"name": "Bloom Garland",
		"type": "decor", "decor_id": "craft_bloom_garland_01",
		"ingredients": {GameState.MATERIAL_BLOOM_PETAL: 4},
		"comfort_bonus": 8.0,
		"description": "A garland of pressed blooms that fills the room with sweetness.",
	},
	"craft_acorn_shelf": {
		"name": "Acorn Display Shelf",
		"type": "decor", "decor_id": "craft_acorn_shelf_01",
		"ingredients": {GameState.MATERIAL_ACORN_CAP: 3, GameState.MATERIAL_YARN: 2},
		"comfort_bonus": 9.0,
		"description": "A tiny wooden shelf decorated with acorn caps.",
	},
	"craft_lantern_string": {
		"name": "Lantern String",
		"type": "decor", "decor_id": "craft_lantern_string_01",
		"ingredients": {GameState.MATERIAL_GLITTER: 3, GameState.MATERIAL_RIBBON: 2},
		"comfort_bonus": 10.0,
		"description": "A string of tiny glitter lanterns, warm as starlight.",
	},
	# ── Rare / premium decorations ────────────────────────────────────────────
	"craft_patchwork_blanket": {
		"name": "Patchwork Blanket",
		"type": "decor", "decor_id": "craft_patchwork_blanket_01",
		"ingredients": {GameState.MATERIAL_COTTON: 4, GameState.MATERIAL_PATCH_SQUARE: 2},
		"comfort_bonus": 10.0,
		"description": "A cozy quilt stitched from expedition scraps. Every patch tells a story.",
	},
	"craft_star_mobile": {
		"name": "Star Mobile",
		"type": "decor", "decor_id": "craft_star_mobile_01",
		"ingredients": {GameState.MATERIAL_STARDUST: 2, GameState.MATERIAL_RIBBON: 2},
		"comfort_bonus": 11.0,
		"description": "Suspended stars that turn slowly in any breeze.",
	},
	"craft_moon_lamp": {
		"name": "Moon Lamp",
		"type": "decor", "decor_id": "craft_moon_lamp_01",
		"ingredients": {GameState.MATERIAL_MOONLIGHT: 2, GameState.MATERIAL_DEWDROP: 1},
		"comfort_bonus": 14.0,
		"description": "A soft glowing lamp that casts silvery moonlight.",
	},
	"craft_copper_frame": {
		"name": "Copper Memory Frame",
		"type": "decor", "decor_id": "craft_copper_frame_01",
		"ingredients": {GameState.MATERIAL_COPPER_NEEDLE: 2},
		"comfort_bonus": 7.0,
		"description": "A decorative frame for expedition mementos.",
	},
	"craft_dream_pillow": {
		"name": "Dream Pillow",
		"type": "decor", "decor_id": "craft_dream_pillow_01",
		"ingredients": {GameState.MATERIAL_DREAM_DUST: 2, GameState.MATERIAL_COTTON: 3},
		"comfort_bonus": 12.0,
		"description": "Filled with dream-dust. Stuffies who rest near it have wonderful dreams.",
	},
	"craft_memory_box": {
		"name": "Memory Keepsake Box",
		"type": "decor", "decor_id": "craft_memory_box_01",
		"ingredients": {GameState.MATERIAL_MEMORY_SHARD: 2, GameState.MATERIAL_OLD_BUTTON: 1},
		"comfort_bonus": 15.0,
		"description": "An ornate box that hums softly with stored memories.",
	},
	"craft_friendship_wreath": {
		"name": "Friendship Wreath",
		"type": "decor", "decor_id": "craft_friendship_wreath_01",
		"ingredients": {GameState.MATERIAL_FRIEND_TOKEN: 3, GameState.MATERIAL_BLOOM_PETAL: 2},
		"comfort_bonus": 13.0,
		"description": "A wreath woven from friendship tokens. Hangs at the front door.",
	},
	"craft_stardust_banner": {
		"name": "Stardust Banner",
		"type": "decor", "decor_id": "craft_stardust_banner_01",
		"ingredients": {GameState.MATERIAL_STARDUST: 3, GameState.MATERIAL_GLITTER: 1},
		"comfort_bonus": 14.0,
		"description": "A shimmering banner that scatters tiny stars across the ceiling at night.",
	},
	"craft_patchwork_map": {
		"name": "Patchwork World Map",
		"type": "decor", "decor_id": "craft_patchwork_map_01",
		"ingredients": {GameState.MATERIAL_PATCH_SQUARE: 3, GameState.MATERIAL_MEMORY_SHARD: 1},
		"comfort_bonus": 13.0,
		"description": "A map of the Patchwork world made from actual expedition scraps.",
	},
	"craft_golden_frame": {
		"name": "Golden Thread Frame",
		"type": "decor", "decor_id": "craft_golden_frame_01",
		"ingredients": {GameState.MATERIAL_GOLDEN_THREAD: 2, GameState.MATERIAL_BUTTON: 2},
		"comfort_bonus": 16.0,
		"description": "A frame of golden thread. Whatever you put in it seems precious.",
	},
	"craft_cozy_quilt": {
		"name": "Grand Cozy Quilt",
		"type": "decor", "decor_id": "craft_cozy_quilt_01",
		"ingredients": {
			GameState.MATERIAL_COTTON: 5,
			GameState.MATERIAL_FELT_SCRAP: 2,
			GameState.MATERIAL_PATCH_SQUARE: 1,
		},
		"comfort_bonus": 18.0,
		"description": "The most comforting thing you can make. A quilt big enough for everyone.",
	},
	# ── Utility ───────────────────────────────────────────────────────────────
	"craft_expedition_kit": {
		"name": "Expedition Kit",
		"type": "expedition_buff",
		"ingredients": {
			GameState.MATERIAL_COPPER_NEEDLE: 1,
			GameState.MATERIAL_ACORN_CAP: 2,
			GameState.MATERIAL_YARN: 2,
		},
		"buff_amount": 0.10,
		"description": "A packed kit that boosts the next expedition's success chance by 10%.",
	},
	# ── Stuffie companions ────────────────────────────────────────────────────
	"sew_companion": {
		"name": "Sew a Companion",
		"type": "stuffie",
		"ingredients": {
			GameState.MATERIAL_COTTON: 5,
			GameState.MATERIAL_YARN: 3,
			GameState.MATERIAL_BUTTON: 4,
		},
		"description": "Stitch together a brand new stuffie from scratch. The type is a surprise.",
	},
	"sew_mini_companion": {
		"name": "Sew a Mini Companion",
		"type": "stuffie",
		"ingredients": {GameState.MATERIAL_COTTON: 3, GameState.MATERIAL_YARN: 2},
		"description": "A smaller, simpler stuffie made with love and not much else.",
	},
}

@onready var _recipe_list: VBoxContainer = $HUD/CraftPanel/VBox/RecipeList
@onready var _craft_btn: Button = $HUD/CraftPanel/VBox/CraftBtn
@onready var _desc_label: Label = $HUD/CraftPanel/VBox/DescLabel
@onready var _loom_interact: Node3D = $Props/Loom

var _selected_recipe: String = ""


func _init_room() -> void:
	room_name_display = "Workshop"
	music_track = "home_day"
	if _craft_btn:
		_craft_btn.pressed.connect(_do_craft)
	_refresh_recipe_list()
	# Loom interaction starts Yarn Weave minigame
	if _loom_interact and _loom_interact.has_method("set"):
		_loom_interact.set("interaction_data", {"minigame_scene": "res://scenes/minigames/yarn_weave.tscn"})
		_loom_interact.set("interaction_type", "minigame")
		_loom_interact.set("interact_label", "Weave yarn (minigame)")


func _refresh_recipe_list() -> void:
	if _recipe_list == null:
		return
	for child in _recipe_list.get_children():
		child.queue_free()
	for recipe_id in CRAFT_RECIPES.keys():
		var recipe: Dictionary = CRAFT_RECIPES[recipe_id]
		var can_craft := _can_afford(recipe["ingredients"])
		var btn := Button.new()
		btn.text = "%s — %s" % [recipe["name"], _ingredient_summary(recipe["ingredients"])]
		btn.disabled = not can_craft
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
	var recipe: Dictionary = CRAFT_RECIPES[recipe_id]
	if _desc_label:
		_desc_label.text = recipe.get("description", "")
	if _craft_btn:
		_craft_btn.disabled = false
		_craft_btn.text = "Craft: " + recipe["name"]


func _do_craft() -> void:
	if _selected_recipe.is_empty():
		return
	var recipe: Dictionary = CRAFT_RECIPES[_selected_recipe]
	if not _can_afford(recipe["ingredients"]):
		SoundFx.play("ui_denied")
		return
	for mat_type in recipe["ingredients"].keys():
		GameState.spend_material(mat_type, int(recipe["ingredients"][mat_type]))
	match recipe.get("type", ""):
		"decor":
			var decor_id: String = recipe.get("decor_id", "")
			if decor_id.is_empty():
				return
			if not decor_id in GameState.owned_decor:
				GameState.owned_decor.append(decor_id)
				GameState.add_comfort(float(recipe.get("comfort_bonus", 0.0)))
				GameState.decor_changed.emit()
			SoundFx.play("craft_complete")
		"stuffie":
			if GameState.stuffie_roster.size() < GameState.get_stuffie_capacity():
				var stype := GameState._random_stuffie_type()
				GameState.create_stuffie(stype)
				SoundFx.play("new_stuffie")
			else:
				if _desc_label:
					_desc_label.text = "No room! Upgrade cottage to welcome more stuffies."
				SoundFx.play("ui_denied")
				return
		"expedition_buff":
			var bonus: float = float(recipe.get("buff_amount", 0.10))
			# Apply to all active expeditions as assist bonus
			for eid in GameState.active_expeditions.keys():
				GameState.add_expedition_assist(eid, bonus)
			if _desc_label:
				_desc_label.text = "Expedition kit prepared! +%.0f%% success on active expeditions." % (bonus * 100.0)
			SoundFx.play("craft_complete")
	_selected_recipe = ""
	_refresh_recipe_list()
	GameState.save_game()
