extends Node
## Persistent character creator data — stores player's chosen appearance + stats.

signal character_created

var player_name: String = "Penelope"
var body_color: Color   = Color(0.95, 0.85, 0.75)   # warm cream
var eye_color:  Color   = Color(0.30, 0.60, 0.90)   # blue
var accessory:  String  = "bow"   # bow / hat / glasses / ribbon / crown / flower / none
var outfit:     String  = "cozy_default"  # unlocked outfits give stat bonuses
var character_created_flag: bool = false

## Unlocked cosmetics (keys: accessory names, value: true when unlocked)
var unlocked_accessories: Dictionary = {
	"bow": true, "hat": true, "glasses": true, "ribbon": true,
}
var unlocked_outfits: Dictionary = {
	"cozy_default": true,
}

## Stat bonuses per accessory (Charm / Vigor / Craft / Cozy)
const ACCESSORY_STATS: Dictionary = {
	"bow":    {"cozy":  1},
	"hat":    {"charm": 1},
	"glasses":{"craft": 1},
	"ribbon": {"vigor": 1},
	"crown":  {"charm": 2, "cozy": 1},
	"flower": {"cozy":  2},
	"scarf":  {"vigor": 1, "craft": 1},
	"cape":   {"charm": 1, "vigor": 1},
	"none":   {},
}

## Stat bonuses per outfit
const OUTFIT_STATS: Dictionary = {
	"cozy_default":   {"cozy":  1},
	"workshop_apron": {"craft": 2},
	"explorer_coat":  {"vigor": 2, "charm": 1},
	"party_dress":    {"charm": 3},
	"garden_smock":   {"cozy": 2, "craft": 1},
}


func get_stat_bonuses() -> Dictionary:
	var bonuses := {"charm": 0, "vigor": 0, "craft": 0, "cozy": 0}
	var acc := ACCESSORY_STATS.get(accessory, {}) as Dictionary
	for key: String in acc.keys():
		bonuses[key] = bonuses.get(key, 0) + int(acc[key])
	var out_stats := OUTFIT_STATS.get(outfit, {}) as Dictionary
	for key: String in out_stats.keys():
		bonuses[key] = bonuses.get(key, 0) + int(out_stats[key])
	return bonuses


func unlock_accessory(acc_name: String) -> void:
	unlocked_accessories[acc_name] = true

func unlock_outfit(outfit_name: String) -> void:
	unlocked_outfits[outfit_name] = true


func save() -> void:
	var d := {
		"player_name": player_name,
		"body_color": {"r": body_color.r, "g": body_color.g, "b": body_color.b},
		"eye_color":  {"r": eye_color.r,  "g": eye_color.g,  "b": eye_color.b},
		"accessory":  accessory,
		"outfit":     outfit,
		"character_created_flag": character_created_flag,
		"unlocked_accessories": unlocked_accessories,
		"unlocked_outfits":     unlocked_outfits,
	}
	var f := FileAccess.open("user://character.json", FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d))


func load_data() -> void:
	if not FileAccess.file_exists("user://character.json"):
		return
	var f := FileAccess.open("user://character.json", FileAccess.READ)
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if not parsed is Dictionary:
		return
	var d: Dictionary = parsed
	player_name = d.get("player_name", "Penelope")
	var bc: Dictionary = d.get("body_color", {})
	body_color = Color(float(bc.get("r", 0.95)), float(bc.get("g", 0.85)), float(bc.get("b", 0.75)))
	var ec: Dictionary = d.get("eye_color", {})
	eye_color = Color(float(ec.get("r", 0.3)), float(ec.get("g", 0.6)), float(ec.get("b", 0.9)))
	accessory = d.get("accessory", "bow")
	outfit    = d.get("outfit", "cozy_default")
	character_created_flag = bool(d.get("character_created_flag", false))
	var ua: Variant = d.get("unlocked_accessories", null)
	if ua is Dictionary:
		unlocked_accessories = ua
	var uo: Variant = d.get("unlocked_outfits", null)
	if uo is Dictionary:
		unlocked_outfits = uo
