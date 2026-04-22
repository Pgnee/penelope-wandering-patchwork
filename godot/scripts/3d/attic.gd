extends "res://scripts/3d/room_base.gd"

## Attic — storage and rare crafting.
## Shows material inventory. Allows crafting of premium decorations.
## Secret: contains the old sewing kit (story item) once Sewing Ruins zone reached.

@onready var _storage_label: RichTextLabel = $HUD/StoragePanel/VBox/StorageText
@onready var _rare_craft_list: VBoxContainer = $HUD/RareCraftPanel/VBox/RecipeList
@onready var _story_item: Node3D = $SewingKit

const RARE_RECIPES := {
	"heritage_clock": {
		"name": "Heritage Clock",
		"ingredients": {
			GameState.MATERIAL_OLD_BUTTON: 3,
			GameState.MATERIAL_GOLDEN_THREAD: 1,
			GameState.MATERIAL_STARDUST: 1,
		},
		"comfort_bonus": 15.0,
		"description": "An ancient clock from before the Great Unraveling. It remembers every tick.",
	},
	"constellation_mobile": {
		"name": "Constellation Mobile",
		"ingredients": {GameState.MATERIAL_STARDUST: 3, GameState.MATERIAL_GLITTER: 2},
		"comfort_bonus": 12.0,
		"description": "Stars on threads, slowly spinning. The stuffies love to watch it.",
	},
	"moonweave_tapestry": {
		"name": "Moonweave Tapestry",
		"ingredients": {GameState.MATERIAL_MOONLIGHT: 3, GameState.MATERIAL_DREAM_DUST: 2},
		"comfort_bonus": 20.0,
		"description": "A tapestry woven from moonlight thread. Changes pattern as the light shifts.",
	},
	"memory_lantern": {
		"name": "Memory Lantern",
		"ingredients": {GameState.MATERIAL_MEMORY_SHARD: 3, GameState.MATERIAL_COPPER_NEEDLE: 1},
		"comfort_bonus": 18.0,
		"description": "Glows softly with stored expedition memories. Never truly goes dark.",
	},
	"golden_loom_relic": {
		"name": "Golden Loom Relic",
		"ingredients": {
			GameState.MATERIAL_GOLDEN_THREAD: 3,
			GameState.MATERIAL_COPPER_NEEDLE: 2,
			GameState.MATERIAL_MEMORY_SHARD: 1,
		},
		"comfort_bonus": 25.0,
		"description": "A fragment of the original loom. Radiates warmth. The stuffies gather around it.",
	},
	"friendship_quilt": {
		"name": "Grand Friendship Quilt",
		"ingredients": {
			GameState.MATERIAL_FRIEND_TOKEN: 4,
			GameState.MATERIAL_PATCH_SQUARE: 3,
			GameState.MATERIAL_RIBBON: 2,
		},
		"comfort_bonus": 22.0,
		"description": "The largest quilt ever made here — a patch for every stuffie who has lived in this home.",
	},
}


func _init_room() -> void:
	room_name_display = "Attic"
	music_track = "tower_ambient"
	_rebuild_storage()
	_rebuild_rare_crafts()
	GameState.material_changed.connect(func(_t, _a): _rebuild_storage())
	# Show sewing kit only after reaching sewing ruins
	if _story_item:
		var beat := LoreSystem.get_current_story_beat()
		_story_item.visible = beat >= 4


func _rebuild_storage() -> void:
	if _storage_label == null:
		return
	var text := "[b]Material Storage[/b]\n\n"
	var mat_names := {
		GameState.MATERIAL_COTTON:        "Cotton Fluff",
		GameState.MATERIAL_YARN:          "Yarn Skein",
		GameState.MATERIAL_BUTTON:        "Button",
		GameState.MATERIAL_GLITTER:       "Glitter Dust",
		GameState.MATERIAL_STARDUST:      "Stardust",
		GameState.MATERIAL_GOLDEN_THREAD: "Golden Thread",
		GameState.MATERIAL_OLD_BUTTON:    "Old Button",
		GameState.MATERIAL_FELT_SCRAP:    "Felt Scrap",
		GameState.MATERIAL_RIBBON:        "Ribbon Curl",
		GameState.MATERIAL_MOONLIGHT:     "Moonlight Thread",
		GameState.MATERIAL_DEWDROP:       "Dewdrop Gem",
		GameState.MATERIAL_BLOOM_PETAL:   "Bloom Petal",
		GameState.MATERIAL_ACORN_CAP:     "Acorn Cap",
		GameState.MATERIAL_COPPER_NEEDLE: "Copper Needle",
		GameState.MATERIAL_DREAM_DUST:    "Dream Dust",
		GameState.MATERIAL_MEMORY_SHARD:  "Memory Shard",
		GameState.MATERIAL_FRIEND_TOKEN:  "Friendship Token",
		GameState.MATERIAL_PATCH_SQUARE:  "Patchwork Square",
	}
	for mat_type in mat_names.keys():
		var amount := GameState.get_material(mat_type)
		if amount > 0:
			text += "[color=wheat]✦[/color] %-20s: %d\n" % [mat_names[mat_type], amount]
		else:
			text += "  %-20s: —\n" % mat_names[mat_type]
	_storage_label.text = text


func _rebuild_rare_crafts() -> void:
	if _rare_craft_list == null:
		return
	for child in _rare_craft_list.get_children():
		child.queue_free()
	for recipe_id in RARE_RECIPES.keys():
		var recipe: Dictionary = RARE_RECIPES[recipe_id]
		var can_craft := _can_afford(recipe["ingredients"])
		var btn := Button.new()
		btn.text = "%s — needs: %s" % [recipe["name"], _ingredient_summary(recipe["ingredients"])]
		btn.disabled = not can_craft
		btn.pressed.connect(func(): _craft_rare(recipe_id))
		_rare_craft_list.add_child(btn)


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


func _craft_rare(recipe_id: String) -> void:
	var recipe: Dictionary = RARE_RECIPES[recipe_id]
	if not _can_afford(recipe["ingredients"]):
		return
	for mat_type in recipe["ingredients"].keys():
		GameState.spend_material(mat_type, int(recipe["ingredients"][mat_type]))
	var decor_id := recipe_id + "_crafted"
	if not decor_id in GameState.owned_decor:
		GameState.owned_decor.append(decor_id)
		GameState.add_comfort(float(recipe.get("comfort_bonus", 0.0)))
		GameState.decor_changed.emit()
	SoundFx.play("craft_complete")
	_rebuild_rare_crafts()
	GameState.save_game()
