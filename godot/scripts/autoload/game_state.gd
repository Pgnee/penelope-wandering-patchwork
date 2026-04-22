extends Node

## Central game-state singleton (autoloaded).
## Manages: currency, mood, comfort, buildings, chores, decor, outfits, missions,
##           stuffies, expeditions, materials, rooms, coziness score, save/load.

# ── Signals ──────────────────────────────────────────────────────────────────
signal currency_changed(new_amount: int)
signal mood_changed(new_mood: float)
signal comfort_changed(new_comfort: float)
signal mission_completed(mission_id: String)
signal building_upgraded(building_name: String, new_level: int)
signal outfit_changed(outfit_id: String)
signal decor_changed()
signal stuffie_added(stuffie_id: String)
signal stuffie_mood_changed(stuffie_id: String, mood: float)
signal expedition_started(expedition_id: String)
signal expedition_completed(expedition_id: String, outcome: Dictionary)
signal material_changed(material_type: String, new_amount: int)
signal room_unlocked(room_name: String)
signal coziness_changed(new_score: float)
signal lore_fragment_found(fragment_id: String)

# ── Save / Data Paths ─────────────────────────────────────────────────────────
const SAVE_PATH        := "user://penelope_save.json"
const MISSIONS_PATH    := "res://data/missions.json"
const CATALOG_PATH     := "res://data/catalog.json"
const ZONES_PATH       := "res://data/zones.json"
const STUFFIE_DEF_PATH := "res://data/stuffie_definitions.json"

# ── Penelope / Mood Constants ──────────────────────────────────────────────────
const MOOD_DECAY_BASE   := 0.05
const MOOD_MIN          := 0.0
const MOOD_MAX          := 100.0
const MOOD_EPSILON      := 0.02
const COMFORT_MIN       := 0.0
const COMFORT_MAX       := 100.0
const COMFORT_EPSILON   := 0.02
const CHORE_COOLDOWN_SEC := 8.0

# ── Stuffie Constants ─────────────────────────────────────────────────────────
const STUFFIE_MOOD_MIN   := 0.0
const STUFFIE_MOOD_MAX   := 100.0
const STUFFIE_ENERGY_MIN := 0.0
const STUFFIE_ENERGY_MAX := 100.0
## Energy cost per expedition hour
const EXPEDITION_ENERGY_COST_PER_HOUR := 8.0
## Mood drop on expedition return (tired)
const EXPEDITION_MOOD_COST := 20.0
## Recovery rate per second at home (energy)
const HOME_ENERGY_RECOVERY := 0.5
## Recovery rate per second at home (mood) - boosted by Penelope
const HOME_MOOD_RECOVERY   := 0.3

# ── Material Types ─────────────────────────────────────────────────────────────
const MATERIAL_COTTON  := "cotton_fluff"
const MATERIAL_YARN    := "yarn_skein"
const MATERIAL_BUTTON  := "button_common"
const MATERIAL_GLITTER := "glitter_dust"
const MATERIAL_STARDUST := "stardust"
const MATERIAL_GOLDEN_THREAD := "golden_thread"
const MATERIAL_OLD_BUTTON := "old_button"
# New materials
const MATERIAL_FELT_SCRAP    := "felt_scrap"
const MATERIAL_RIBBON        := "ribbon_curl"
const MATERIAL_MOONLIGHT     := "moonlight_thread"
const MATERIAL_DEWDROP       := "dewdrop_gem"
const MATERIAL_BLOOM_PETAL   := "bloom_petal"
const MATERIAL_ACORN_CAP     := "acorn_cap"
const MATERIAL_COPPER_NEEDLE := "copper_needle"
const MATERIAL_DREAM_DUST    := "dream_dust"
const MATERIAL_MEMORY_SHARD  := "memory_shard"
const MATERIAL_FRIEND_TOKEN  := "friendship_token"
const MATERIAL_PATCH_SQUARE  := "patchwork_square"

# ── Chore Unlock Levels ────────────────────────────────────────────────────────
const CHORE_UNLOCK_LEVEL := {
	"tidy_rug":      1,
	"open_curtains": 1,
	"fluff_bed":     1,
	"water_plant":   1,
	"dust_shelf":    2,
	"bake_treats":   1,
	"tend_garden":   2,
	"weave_yarn":    3,
}

const CHORE_LABELS := {
	"tidy_rug":      "Tidy rug",
	"open_curtains": "Open curtains",
	"fluff_bed":     "Fluff bed",
	"water_plant":   "Water plant",
	"dust_shelf":    "Dust shelf",
	"bake_treats":   "Bake treats",
	"tend_garden":   "Tend garden",
	"weave_yarn":    "Weave yarn",
}

# ── Room Unlock Cottage Levels ─────────────────────────────────────────────────
const ROOM_UNLOCK_LEVELS := {
	"living_room": 1,
	"kitchen":     2,
	"garden":      1,
	"workshop":    2,
	"library":     3,
	"guest_room":  3,
	"attic":       4,
	"tower":       2,
}

# ── Zone Definitions (also in zones.json, mirrored here as fallback) ──────────
const ZONE_DEFS := {
	"felt_flats": {
		"name": "The Felt Flats",
		"stars": 1,
		"time_hours": 2.0,
		"min_stuffies": 1,
		"max_stuffies": 3,
		"base_success": 0.85,
		"rewards": [MATERIAL_COTTON],
		"bonus_trait": "gentle",
		"bonus_multiplier": 1.15,
	},
	"yarn_forest": {
		"name": "The Yarn Forest",
		"stars": 2,
		"time_hours": 3.0,
		"min_stuffies": 1,
		"max_stuffies": 3,
		"base_success": 0.70,
		"rewards": [MATERIAL_YARN, MATERIAL_GLITTER],
		"bonus_trait": "careful",
		"bonus_multiplier": 1.20,
	},
	"button_bog": {
		"name": "The Button Bog",
		"stars": 3,
		"time_hours": 4.0,
		"min_stuffies": 1,
		"max_stuffies": 3,
		"base_success": 0.55,
		"rewards": [MATERIAL_BUTTON, MATERIAL_GLITTER],
		"bonus_trait": "strong",
		"bonus_multiplier": 1.25,
		"hazard_trait": "strong",
	},
	"cloud_peaks": {
		"name": "The Cloud Puff Peaks",
		"stars": 4,
		"time_hours": 6.0,
		"min_stuffies": 2,
		"max_stuffies": 3,
		"base_success": 0.40,
		"rewards": [MATERIAL_STARDUST, MATERIAL_GLITTER],
		"bonus_trait": "brave",
		"bonus_multiplier": 1.30,
	},
	"sewing_ruins": {
		"name": "The Sewing Room Ruins",
		"stars": 5,
		"time_hours": 8.0,
		"min_stuffies": 2,
		"max_stuffies": 3,
		"base_success": 0.30,
		"rewards": [MATERIAL_OLD_BUTTON, MATERIAL_GOLDEN_THREAD, MATERIAL_STARDUST],
		"bonus_trait": "brave",
		"bonus_multiplier": 1.40,
		"story_zone": true,
	},
	"moonlit_meadow": {
		"name": "The Moonlit Meadow",
		"stars": 3,
		"time_hours": 2.5,
		"min_stuffies": 1,
		"max_stuffies": 3,
		"base_success": 0.60,
		"rewards": [MATERIAL_MOONLIGHT, MATERIAL_BLOOM_PETAL, MATERIAL_DEWDROP],
		"bonus_trait": "gentle",
		"bonus_multiplier": 1.22,
	},
	"threadfall_cliffs": {
		"name": "The Threadfall Cliffs",
		"stars": 4,
		"time_hours": 5.0,
		"min_stuffies": 2,
		"max_stuffies": 3,
		"base_success": 0.42,
		"rewards": [MATERIAL_COPPER_NEEDLE, MATERIAL_DREAM_DUST, MATERIAL_STARDUST],
		"bonus_trait": "clever",
		"bonus_multiplier": 1.32,
	},
	"forgotten_wardrobe": {
		"name": "The Forgotten Wardrobe",
		"stars": 5,
		"time_hours": 10.0,
		"min_stuffies": 2,
		"max_stuffies": 3,
		"base_success": 0.25,
		"rewards": [MATERIAL_MEMORY_SHARD, MATERIAL_PATCH_SQUARE, MATERIAL_GOLDEN_THREAD],
		"bonus_trait": "clever",
		"bonus_multiplier": 1.45,
		"story_zone": true,
		"unlock_condition": "lore_5",
	},
}

# ── Live State ─────────────────────────────────────────────────────────────────
var currency: int = 0
var comfort: float = 50.0
var chores_completed_total: int = 0

## Penelope's core data
var penelope: Dictionary = {
	"name": "Penelope",
	"mood": 75.0,
	"attributes": {"color": "brown", "size": "medium"},
}

var buildings: Dictionary = {}
var missions: Dictionary = {}
var completed_missions: Array = []
var interaction_count: int = 0
var minigames_played: int = 0
var equipped_outfit_id: String = ""
var owned_outfits: Array = []
var owned_decor: Array = []

## Unlocked cottage rooms — kitchen and workshop open from the start
var unlocked_rooms: Array = ["living_room", "kitchen", "workshop"]

## Materials inventory: material_type -> count
var materials: Dictionary = {
	MATERIAL_COTTON: 0,
	MATERIAL_YARN: 0,
	MATERIAL_BUTTON: 0,
	MATERIAL_GLITTER: 0,
	MATERIAL_STARDUST: 0,
	MATERIAL_GOLDEN_THREAD: 0,
	MATERIAL_OLD_BUTTON: 0,
	MATERIAL_FELT_SCRAP: 0,
	MATERIAL_RIBBON: 0,
	MATERIAL_MOONLIGHT: 0,
	MATERIAL_DEWDROP: 0,
	MATERIAL_BLOOM_PETAL: 0,
	MATERIAL_ACORN_CAP: 0,
	MATERIAL_COPPER_NEEDLE: 0,
	MATERIAL_DREAM_DUST: 0,
	MATERIAL_MEMORY_SHARD: 0,
	MATERIAL_FRIEND_TOKEN: 0,
	MATERIAL_PATCH_SQUARE: 0,
}

## Stuffie roster: stuffie_id -> stuffie data dict
var stuffie_roster: Dictionary = {}

## Active expeditions: expedition_id -> expedition data dict
var active_expeditions: Dictionary = {}
## Completed expedition count (for missions)
var expeditions_completed: int = 0

## Collected lore fragments
var lore_fragments: Array = []

## Cached coziness score
var _coziness_score: float = 0.0

var _chore_cooldown_left: Dictionary = {}
var _catalog: Dictionary = {}
var _last_emitted_mood: float = -999.0
var _last_emitted_comfort: float = -999.0
var _last_emitted_coziness: float = -999.0
var _flags: Dictionary = {}

## Dev tools
const DEV_TIME_SCALE_FAST := 200.0
var dev_mode: bool = false        # Toggle with F1 in player_controller

func get_time_mult() -> float:
	return DEV_TIME_SCALE_FAST if dev_mode else 1.0

func has_flag(f: String) -> bool: return _flags.get(f, false)
func set_flag(f: String, v: bool) -> void: _flags[f] = v

# ─────────────────────────────────────────────────────────────────────────────

func _ready() -> void:
	_load_catalog()
	load_game()


func _process(delta: float) -> void:
	# Penelope mood decay
	var decay := _mood_decay_per_second()
	penelope["mood"] = maxf(MOOD_MIN, float(penelope["mood"]) - decay * delta)
	_emit_mood_if_changed()

	# Stuffie home recovery
	for sid in stuffie_roster.keys():
		var s: Dictionary = stuffie_roster[sid]
		if s.get("on_expedition", false):
			continue
		var mood_mult := 1.0 + (float(penelope["mood"]) / 100.0) * 0.5
		s["mood"] = minf(STUFFIE_MOOD_MAX, float(s.get("mood", 50.0)) + HOME_MOOD_RECOVERY * mood_mult * delta)
		s["energy"] = minf(STUFFIE_ENERGY_MAX, float(s.get("energy", 100.0)) + HOME_ENERGY_RECOVERY * delta)

	# Expedition timers — sped up in dev_mode (F1)
	var time_mult := get_time_mult()
	for eid in active_expeditions.keys():
		var exp: Dictionary = active_expeditions[eid]
		exp["time_remaining"] -= delta * time_mult
		if exp["time_remaining"] <= 0.0:
			_complete_expedition(eid)

	# Chore cooldowns
	for id in _chore_cooldown_left.keys():
		var t: float = _chore_cooldown_left[id]
		if t > 0.0:
			_chore_cooldown_left[id] = maxf(0.0, t - delta)

	# Coziness recalc (every 2 sec approximation — just track delta)
	_recalc_coziness()


func _mood_decay_per_second() -> float:
	var c := clampf(comfort, COMFORT_MIN, COMFORT_MAX)
	var factor := 1.0 - 0.006 * c
	return MOOD_DECAY_BASE * maxf(0.25, factor)


func _emit_mood_if_changed() -> void:
	var m := float(penelope["mood"])
	if absf(m - _last_emitted_mood) >= MOOD_EPSILON:
		_last_emitted_mood = m
		mood_changed.emit(m)


func _emit_comfort_if_changed() -> void:
	var c := comfort
	if absf(c - _last_emitted_comfort) >= COMFORT_EPSILON:
		_last_emitted_comfort = c
		comfort_changed.emit(c)


func _recalc_coziness() -> void:
	var score := 0.0
	# Decoration comfort contribution
	score += comfort * 0.4
	# Penelope mood contribution
	score += float(penelope["mood"]) * 0.3
	# Active stuffies at home (each adds 3)
	var home_stuffies := 0
	for sid in stuffie_roster.keys():
		if not stuffie_roster[sid].get("on_expedition", false):
			home_stuffies += 1
	score += home_stuffies * 3.0
	# Room completion bonus
	score += unlocked_rooms.size() * 2.0
	# Clamp 0-100
	_coziness_score = clampf(score, 0.0, 100.0)
	if absf(_coziness_score - _last_emitted_coziness) >= 0.5:
		_last_emitted_coziness = _coziness_score
		coziness_changed.emit(_coziness_score)


func get_coziness_score() -> float:
	return _coziness_score


func get_expedition_success_bonus() -> float:
	# Returns additional % success chance from coziness (0.0 - 0.15)
	return (_coziness_score / 100.0) * 0.15

# ── Penelope / Mood ───────────────────────────────────────────────────────────
func add_mood(amount: float) -> void:
	penelope["mood"] = clampf(float(penelope["mood"]) + amount, MOOD_MIN, MOOD_MAX)
	_emit_mood_if_changed()
	_check_mission_progress()


func add_comfort(amount: float) -> void:
	comfort = clampf(comfort + amount, COMFORT_MIN, COMFORT_MAX)
	_emit_comfort_if_changed()
	_check_mission_progress()


func interact_with_penelope() -> void:
	var bonus := 10.0 * get_mood_pet_bonus_multiplier()
	penelope["mood"] = clampf(float(penelope["mood"]) + bonus, MOOD_MIN, MOOD_MAX)
	interaction_count += 1
	_emit_mood_if_changed()
	_check_mission_progress()


func get_mood() -> float:
	return float(penelope["mood"])


func get_comfort() -> float:
	return comfort


func get_mood_band() -> String:
	var m := get_mood()
	if m < 31.0:
		return "sad"
	if m < 71.0:
		return "neutral"
	return "happy"

# ── Currency ──────────────────────────────────────────────────────────────────
func earn_currency(amount: int) -> void:
	if amount <= 0:
		return
	currency += amount
	currency_changed.emit(currency)
	_check_mission_progress()


func spend_currency(amount: int) -> bool:
	if amount <= 0 or currency < amount:
		return false
	currency -= amount
	currency_changed.emit(currency)
	return true

# ── Materials ──────────────────────────────────────────────────────────────────
func add_material(mat_type: String, amount: int) -> void:
	if amount <= 0:
		return
	if not materials.has(mat_type):
		materials[mat_type] = 0
	materials[mat_type] += amount
	material_changed.emit(mat_type, materials[mat_type])


func spend_material(mat_type: String, amount: int) -> bool:
	if not materials.has(mat_type) or int(materials[mat_type]) < amount:
		return false
	materials[mat_type] = int(materials[mat_type]) - amount
	material_changed.emit(mat_type, materials[mat_type])
	return true


func get_material(mat_type: String) -> int:
	return int(materials.get(mat_type, 0))

# ── Stuffie System ────────────────────────────────────────────────────────────
func get_stuffie_capacity() -> int:
	var lvl := _get_cottage_level()
	if lvl >= 5:
		return 8
	if lvl >= 3:
		return 6
	if lvl >= 2:
		return 4
	return 2


func create_stuffie(stuffie_type: String, stuffie_name: String = "") -> String:
	var sid := "stuffie_" + str(Time.get_unix_time_from_system()) + "_" + str(randi() % 1000)
	var name_to_use := stuffie_name if stuffie_name != "" else _gen_stuffie_name(stuffie_type)
	stuffie_roster[sid] = {
		"id": sid,
		"name": name_to_use,
		"type": stuffie_type,
		"mood": 60.0,
		"energy": 100.0,
		"stuffie_trait": _random_trait(),
		"skill_level": 1,
		"bond_penelope": 1,
		"quirk": _random_quirk(),
		"on_expedition": false,
		"current_expedition": "",
		"expeditions_survived": 0,
	}
	stuffie_added.emit(sid)
	_check_mission_progress()
	return sid


func get_stuffie(sid: String) -> Dictionary:
	return stuffie_roster.get(sid, {})


func pet_stuffie(sid: String) -> void:
	if not stuffie_roster.has(sid):
		return
	stuffie_roster[sid]["mood"] = minf(STUFFIE_MOOD_MAX, float(stuffie_roster[sid]["mood"]) + 8.0)
	stuffie_mood_changed.emit(sid, stuffie_roster[sid]["mood"])


func feed_stuffie(sid: String) -> bool:
	if not stuffie_roster.has(sid):
		return false
	if not spend_material(MATERIAL_COTTON, 1):
		return false
	stuffie_roster[sid]["energy"] = minf(STUFFIE_ENERGY_MAX, float(stuffie_roster[sid]["energy"]) + 30.0)
	stuffie_roster[sid]["mood"] = minf(STUFFIE_MOOD_MAX, float(stuffie_roster[sid]["mood"]) + 5.0)
	return true


func get_available_stuffies() -> Array:
	var out := []
	for sid in stuffie_roster.keys():
		var s: Dictionary = stuffie_roster[sid]
		if not s.get("on_expedition", false) and float(s.get("mood", 0.0)) >= 30.0 and float(s.get("energy", 0.0)) >= 20.0:
			out.append(sid)
	return out


func _random_trait() -> String:
	var traits := ["brave", "careful", "clever", "strong", "gentle", "quick", "lucky",
		"cozy", "nimble", "perceptive", "resilient", "spirited"]
	return traits[randi() % traits.size()]


func _random_quirk() -> String:
	var quirks := [
		"loves_tea", "hates_rain", "brave_in_dark", "yarn_collector",
		"button_finder", "nap_enthusiast", "cloud_gazer", "book_lover",
		"sings_softly", "collects_petals", "moonlight_wanderer", "clumsy_but_determined",
		"remembers_everything", "afraid_of_scissors", "hums_old_songs", "loves_being_patched",
	]
	return quirks[randi() % quirks.size()]


func _gen_stuffie_name(stuffie_type: String) -> String:
	var names := {
		"bear":     ["Biscuit", "Coco", "Muffin", "Pudding", "Hazel", "Walnut"],
		"rabbit":   ["Clover", "Petal", "Sprout", "Daisy", "Pip", "Flop"],
		"fox":      ["Ember", "Rustle", "Ginger", "Saffron", "Flicker", "Sienna"],
		"cat":      ["Mochi", "Whisper", "Pebble", "Marble", "Dusk", "Toffee"],
		"elephant": ["Dumpling", "Cobble", "Sage", "Fern", "Thistle", "Morel"],
		"dragon":   ["Spark", "Cinder", "Wisp", "Fable", "Myth", "Lore"],
		"penguin":  ["Sleet", "Flurry", "Blizzard", "Drift", "Fjord", "Pebble"],
		"owl":      ["Hush", "Dusk", "Vigil", "Ember", "Quill", "Thistle"],
		"deer":     ["Fawn", "Mossy", "Dew", "Briar", "Birch", "Acorn"],
		"wolf":     ["Frost", "Howl", "Slate", "Dusk", "Midnight", "Tundra"],
		"hamster":  ["Chubbs", "Nugget", "Biscotti", "Pouch", "Nibble", "Fluff"],
		"frog":     ["Puddle", "Lily", "Croak", "Ripple", "Dewdrop", "Moss"],
		"hedgehog": ["Spike", "Bramble", "Nettle", "Thatch", "Burr", "Prickle"],
		"raccoon":  ["Bandit", "Patches", "Nimble", "Mask", "Rascal", "Trinket"],
		"squirrel": ["Hazel", "Acorn", "Chestnut", "Drey", "Jumper", "Walnut"],
		"lamb":     ["Fleece", "Snowdrop", "Baa", "Woolly", "Carded", "Bleat"],
		"parrot":   ["Prism", "Chroma", "Squawk", "Talon", "Feather", "Mosaic"],
		"swan":     ["Glide", "Silver", "Cygnet", "Ripple", "Grace", "Pearl"],
		"mouse":    ["Crumb", "Squeak", "Stitch", "Dust", "Nibble", "Pip"],
		"turtle":   ["Shell", "Patience", "Mossy", "Cobble", "Pebble", "Shore"],
	}
	var pool: Array = names.get(stuffie_type, ["Stuffie"])
	return pool[randi() % pool.size()]

# ── Expedition System ─────────────────────────────────────────────────────────
func can_start_expedition(zone_id: String, stuffie_ids: Array) -> Dictionary:
	## Returns {ok: bool, reason: String}
	if not ZONE_DEFS.has(zone_id):
		return {"ok": false, "reason": "Unknown zone."}
	var zone: Dictionary = ZONE_DEFS[zone_id]
	var min_s: int = int(zone.get("min_stuffies", 1))
	var max_s: int = int(zone.get("max_stuffies", 3))
	if stuffie_ids.size() < min_s:
		return {"ok": false, "reason": "Need at least %d stuffie(s) for this zone." % min_s}
	if stuffie_ids.size() > max_s:
		return {"ok": false, "reason": "Too many stuffies (max %d)." % max_s}
	for sid in stuffie_ids:
		if not stuffie_roster.has(sid):
			return {"ok": false, "reason": "Stuffie not found."}
		var s: Dictionary = stuffie_roster[sid]
		if s.get("on_expedition", false):
			return {"ok": false, "reason": s["name"] + " is already on an expedition."}
		if float(s.get("mood", 0.0)) < 30.0:
			return {"ok": false, "reason": s["name"] + " is too sad to go."}
		if float(s.get("energy", 0.0)) < 20.0:
			return {"ok": false, "reason": s["name"] + " is too tired."}
	return {"ok": true, "reason": ""}


func start_expedition(zone_id: String, stuffie_ids: Array) -> String:
	var check := can_start_expedition(zone_id, stuffie_ids)
	if not check["ok"]:
		return ""
	var zone: Dictionary = ZONE_DEFS[zone_id]
	var eid := "exp_" + str(Time.get_unix_time_from_system())
	active_expeditions[eid] = {
		"id": eid,
		"zone_id": zone_id,
		"stuffie_ids": stuffie_ids.duplicate(),
		"time_total": float(zone["time_hours"]) * 3600.0,
		"time_remaining": float(zone["time_hours"]) * 3600.0,
		"started_at": Time.get_unix_time_from_system(),
		"assist_bonus": 0.0,
	}
	for sid in stuffie_ids:
		stuffie_roster[sid]["on_expedition"] = true
		stuffie_roster[sid]["current_expedition"] = eid
	expedition_started.emit(eid)
	save_game()
	return eid


func add_expedition_assist(eid: String, bonus: float) -> void:
	if active_expeditions.has(eid):
		active_expeditions[eid]["assist_bonus"] = minf(0.20, float(active_expeditions[eid].get("assist_bonus", 0.0)) + bonus)


func _complete_expedition(eid: String) -> void:
	if not active_expeditions.has(eid):
		return
	var exp: Dictionary = active_expeditions[eid]
	var zone_id: String = exp["zone_id"]
	var zone: Dictionary = ZONE_DEFS.get(zone_id, {})
	var stuffie_ids: Array = exp["stuffie_ids"]

	# Calculate success
	var base: float = float(zone.get("base_success", 0.5))
	var coziness_bonus := get_expedition_success_bonus()
	var trait_bonus := 0.0
	var bonus_trait: String = zone.get("bonus_trait", "")
	for sid in stuffie_ids:
		if stuffie_roster.has(sid) and stuffie_roster[sid].get("stuffie_trait", "") == bonus_trait:
			trait_bonus += 0.05
	var skill_bonus := 0.0
	for sid in stuffie_ids:
		if stuffie_roster.has(sid):
			skill_bonus += float(stuffie_roster[sid].get("skill_level", 1)) * 0.02
	var assist: float = float(exp.get("assist_bonus", 0.0))
	var total_chance := clampf(base + coziness_bonus + trait_bonus + skill_bonus + assist, 0.0, 0.98)
	var success := randf() < total_chance

	# Build outcome
	var outcome := {
		"success": success,
		"zone_id": zone_id,
		"zone_name": zone.get("name", zone_id),
		"stuffie_ids": stuffie_ids.duplicate(),
		"materials_found": {},
		"coins_found": 0,
		"new_stuffie": "",
		"lore_fragment": "",
		"memory_text": "",
	}

	if success:
		# Award materials
		var reward_types: Array = zone.get("rewards", [MATERIAL_COTTON])
		for rtype in reward_types:
			var amount := randi_range(2, 6)
			add_material(rtype, amount)
			outcome["materials_found"][rtype] = amount
		# Award coins
		var coins := randi_range(20, 60) * int(zone.get("stars", 1))
		earn_currency(coins)
		outcome["coins_found"] = coins
		# Chance to rescue new stuffie
		var rescue_chance := 0.15 + float(zone.get("stars", 1)) * 0.05
		if randf() < rescue_chance and stuffie_roster.size() < get_stuffie_capacity():
			var new_type := _random_stuffie_type()
			var new_sid := create_stuffie(new_type)
			outcome["new_stuffie"] = new_sid
		# Chance for lore fragment
		if randf() < 0.25:
			var frag := LoreSystem.get_next_fragment(zone_id)
			if frag != "":
				LoreSystem.collect_fragment(frag)
				outcome["lore_fragment"] = frag
		# Build memory text
		outcome["memory_text"] = _gen_memory_text(stuffie_ids, zone_id, success)
	else:
		outcome["memory_text"] = _gen_memory_text(stuffie_ids, zone_id, false)

	# Apply costs to stuffies
	for sid in stuffie_ids:
		if stuffie_roster.has(sid):
			var s: Dictionary = stuffie_roster[sid]
			s["on_expedition"] = false
			s["current_expedition"] = ""
			s["mood"] = maxf(STUFFIE_MOOD_MIN, float(s["mood"]) - EXPEDITION_MOOD_COST)
			var hours: float = float(zone.get("time_hours", 2.0))
			s["energy"] = maxf(STUFFIE_ENERGY_MIN, float(s["energy"]) - hours * EXPEDITION_ENERGY_COST_PER_HOUR)
			if success:
				s["expeditions_survived"] = int(s.get("expeditions_survived", 0)) + 1
				# Skill growth
				if int(s.get("expeditions_survived", 0)) % 3 == 0:
					s["skill_level"] = mini(10, int(s.get("skill_level", 1)) + 1)

	active_expeditions.erase(eid)
	expeditions_completed += 1
	expedition_completed.emit(eid, outcome)
	_check_mission_progress()
	save_game()


func _random_stuffie_type() -> String:
	var types := [
		"bear", "rabbit", "fox", "cat", "elephant", "dragon", "penguin", "owl",
		"deer", "wolf", "hamster", "frog", "hedgehog", "raccoon", "squirrel",
		"lamb", "parrot", "swan", "mouse", "turtle",
	]
	return types[randi() % types.size()]


func _gen_memory_text(stuffie_ids: Array, zone_id: String, success: bool) -> String:
	if stuffie_ids.is_empty():
		return ""
	var names := []
	for sid in stuffie_ids:
		if stuffie_roster.has(sid):
			names.append(stuffie_roster[sid].get("name", "Someone"))

	var memories_success := {
		"felt_flats": [
			"{0} found a tiny button half-buried in the felt and brought it home.",
			"{0} chased a ribbon butterfly across the flats and found cotton fluff underneath.",
			"The felt was warm under {0}'s paws. They found the path home with ease.",
		],
		"yarn_forest": [
			"{0} got tangled in the yarn trees — but found something glittering inside.",
			"Deep in the yarn forest, {0} heard another stuffie crying. They followed the sound.",
			"{0} wove through the tangled forest paths, arms full of colourful yarn.",
		],
		"button_bog": [
			"{0} sank to their elbows in the bog but surfaced with something wonderful.",
			"The buttons clinked underfoot as {0} crossed the bog carefully.",
			"{0} found a rare double-hole button in the deepest part of the bog.",
		],
		"cloud_peaks": [
			"High on the peaks, {0} found stardust frozen in the cloud-fluff.",
			"{0} reached the summit and saw the whole patchwork world below.",
			"The wind almost carried {0} away — but they held on and found treasure.",
		],
		"sewing_ruins": [
			"The ruins were quiet. {0} found old buttons in a forgotten tin.",
			"A thread of gold lay across the ruin floor. {0} gathered it carefully.",
			"{0} found a name stitched on a wall: someone who was here long ago.",
		],
		"moonlit_meadow": [
			"Under the silver light, {0} gathered moon-touched thread from the tall grass.",
			"{0} danced in the meadow until morning and came back glowing with bloom petals.",
			"The dewdrops were frozen just right — {0} gathered a pouch full.",
		],
		"threadfall_cliffs": [
			"{0} climbed the cliffs where old threads hang like waterfalls. Beautiful and eerie.",
			"At the top, {0} found copper needles wedged in the rock — ancient and still sharp.",
			"Dream-dust drifted from the cliff crevices. {0} bottled some and brought it home.",
		],
		"forgotten_wardrobe": [
			"Somewhere deep in the wardrobe, {0} found memories sewn into old fabric.",
			"{0} pieced together patchwork squares left by stuffies long forgotten.",
			"The wardrobe smelled of cedar and old love. {0} stayed as long as they dared.",
		],
	}

	var memories_fail := {
		"felt_flats": "{0} wandered the flats but came back empty-handed. Next time.",
		"yarn_forest": "{0} got too tangled and had to turn back. The forest waited.",
		"button_bog": "The bog was deeper than expected. {0} returned safely but exhausted.",
		"cloud_peaks": "A cloud rolled in and {0} couldn't find the peak. They came home safe.",
		"sewing_ruins": "The ruins were silent and strange. {0} came back without finding anything.",
		"moonlit_meadow": "The moon hid behind clouds. {0} came back without finding the meadow blooms.",
		"threadfall_cliffs": "The cliff winds were too strong. {0} turned back safely.",
		"forgotten_wardrobe": "The wardrobe's paths shifted. {0} found the way back but came home empty.",
	}

	var lead_name: String = names[0]
	if success:
		var pool: Array = memories_success.get(zone_id, ["{0} returned safely with treasures."])
		var template: String = pool[randi() % pool.size()]
		return template.format([lead_name])
	else:
		var template: String = memories_fail.get(zone_id, "{0} returned safely.")
		return template.format([lead_name])

# ── Room System ───────────────────────────────────────────────────────────────
func unlock_room(room_name: String) -> bool:
	if room_name in unlocked_rooms:
		return false
	var required_level: int = ROOM_UNLOCK_LEVELS.get(room_name, 99)
	if _get_cottage_level() < required_level:
		return false
	unlocked_rooms.append(room_name)
	room_unlocked.emit(room_name)
	return true


func is_room_unlocked(room_name: String) -> bool:
	return room_name in unlocked_rooms


func _check_room_unlocks() -> void:
	for room in ROOM_UNLOCK_LEVELS.keys():
		if not room in unlocked_rooms:
			var req: int = ROOM_UNLOCK_LEVELS[room]
			if _get_cottage_level() >= req:
				unlock_room(room)

# ── Outfits / Catalog ─────────────────────────────────────────────────────────
func _load_catalog() -> void:
	if not FileAccess.file_exists(CATALOG_PATH):
		return
	var f := FileAccess.open(CATALOG_PATH, FileAccess.READ)
	if not f:
		return
	var j := JSON.new()
	if j.parse(f.get_as_text()) != OK:
		return
	_catalog = j.data


func get_outfit_defs() -> Array:
	return _catalog.get("outfits", [])


func get_decor_defs() -> Array:
	return _catalog.get("decor", [])


func _find_outfit_def(oid: String) -> Dictionary:
	for o in get_outfit_defs():
		if o.get("id", "") == oid:
			return o
	return {}


func get_patch_coin_multiplier() -> float:
	if equipped_outfit_id.is_empty():
		return 1.0
	var d := _find_outfit_def(equipped_outfit_id)
	return 1.0 + float(d.get("patch_coin_pct", 0)) / 100.0


func get_mood_pet_bonus_multiplier() -> float:
	if equipped_outfit_id.is_empty():
		return 1.0
	var d := _find_outfit_def(equipped_outfit_id)
	return 1.0 + float(d.get("mood_pet_pct", 0)) / 100.0


func buy_outfit(outfit_id: String) -> bool:
	var def: Dictionary = {}
	for o in get_outfit_defs():
		if o.get("id", "") == outfit_id:
			def = o
			break
	if def.is_empty() or outfit_id in owned_outfits:
		return false
	if not spend_currency(int(def.get("cost", 9999))):
		return false
	owned_outfits.append(outfit_id)
	_check_mission_progress()
	return true


func equip_outfit(outfit_id: String) -> void:
	if outfit_id != "" and not outfit_id in owned_outfits:
		return
	equipped_outfit_id = outfit_id
	outfit_changed.emit(equipped_outfit_id)


func buy_and_place_decor(decor_id: String) -> bool:
	var def: Dictionary = {}
	for d in get_decor_defs():
		if d.get("id", "") == decor_id:
			def = d
			break
	if def.is_empty() or decor_id in owned_decor:
		return false
	var max_slots := get_decor_slot_cap()
	if not buildings.has("Cottage"):
		return false
	_migrate_building_placements("Cottage")
	var placements: Array = buildings["Cottage"]["placements"]
	if placements.size() >= max_slots:
		return false
	if not spend_currency(int(def.get("cost", 9999))):
		return false
	owned_decor.append(decor_id)
	placements.append({"id": decor_id, "placed": true})
	add_comfort(float(def.get("comfort_bonus", 0)))
	decor_changed.emit()
	_check_mission_progress()
	return true


func get_decor_slot_cap() -> int:
	return mini(2 + _get_cottage_level(), 16)


func count_placed_decor() -> int:
	if not buildings.has("Cottage"):
		return 0
	_migrate_building_placements("Cottage")
	return buildings["Cottage"]["placements"].size()

# ── Buildings ──────────────────────────────────────────────────────────────────
func _get_cottage_level() -> int:
	if buildings.has("Cottage"):
		return int(buildings["Cottage"]["level"])
	return 1


func get_cottage_level() -> int:
	return _get_cottage_level()


## ── Player Stat System ────────────────────────────────────────────────────────
## Stats: charm (expedition success), vigor (move speed bonus),
##        craft (recipe quality), cozy (stuffie happiness).
## Values come from: CharacterData cosmetics + cottage level + missions.

func get_player_stats() -> Dictionary:
	var stats := {"charm": 0, "vigor": 0, "craft": 0, "cozy": 0}
	# Cottage level adds 1 cozy per level above 1
	var lvl := _get_cottage_level()
	stats["cozy"] += max(0, lvl - 1)
	# Cosmetics/outfit bonuses from CharacterData
	var cd: Node = get_node_or_null("/root/CharacterData")
	if cd and cd.has_method("get_stat_bonuses"):
		var bonuses := cd.get_stat_bonuses() as Dictionary
		for key: String in bonuses.keys():
			if stats.has(key):
				stats[key] += int(bonuses.get(key, 0))
	# Each completed expedition adds +1 charm (cap 10)
	stats["charm"] += mini(10, int(expeditions_completed / 3))
	return stats


func get_stat(stat_name: String) -> int:
	return get_player_stats().get(stat_name, 0)


## ── Furniture Placement System ────────────────────────────────────────────────
## Stores custom furniture positions per room so players can rearrange.

var furniture_placements: Dictionary = {}  # { "room_id/node_name": Vector3 }


func save_furniture_position(room_id: String, node_name: String, pos: Vector3) -> void:
	furniture_placements[room_id + "/" + node_name] = pos


func get_furniture_position(room_id: String, node_name: String, default_pos: Vector3) -> Vector3:
	var key := room_id + "/" + node_name
	var stored: Variant = furniture_placements.get(key, null)
	if stored is Vector3:
		return stored
	return default_pos


func add_building(bname: String, btype: String) -> void:
	buildings[bname] = {"type": btype, "level": 1, "decorations": [], "placements": []}


func get_cottage_upgrade_cost() -> int:
	var lv := _get_cottage_level()
	return int(50.0 * pow(1.38, float(lv - 1)))


func upgrade_building(bname: String, cost: int) -> bool:
	if not buildings.has(bname):
		return false
	if not spend_currency(cost):
		return false
	buildings[bname]["level"] = int(buildings[bname]["level"]) + 1
	building_upgraded.emit(bname, buildings[bname]["level"])
	_check_room_unlocks()
	_check_mission_progress()
	return true


func _migrate_building_placements(bname: String) -> void:
	if not buildings.has(bname):
		return
	var b: Dictionary = buildings[bname]
	if not b.has("placements"):
		b["placements"] = []

# ── Chores ─────────────────────────────────────────────────────────────────────
func get_chore_ids_unlocked() -> Array:
	var lvl := _get_cottage_level()
	var out: Array = []
	for id in CHORE_UNLOCK_LEVEL.keys():
		if int(CHORE_UNLOCK_LEVEL[id]) <= lvl:
			out.append(id)
	return out


func get_chore_cooldown_remaining(chore_id: String) -> float:
	return float(_chore_cooldown_left.get(chore_id, 0.0))


func can_do_chore(chore_id: String) -> bool:
	if not chore_id in get_chore_ids_unlocked():
		return false
	return get_chore_cooldown_remaining(chore_id) <= 0.0


func do_chore(chore_id: String) -> bool:
	if not can_do_chore(chore_id):
		return false
	_chore_cooldown_left[chore_id] = CHORE_COOLDOWN_SEC
	add_comfort(4.0)
	add_mood(3.0)
	chores_completed_total += 1
	# Chores sometimes yield materials
	if randf() < 0.3:
		add_material(MATERIAL_COTTON, 1)
	_check_mission_progress()
	return true


func get_chore_label(chore_id: String) -> String:
	return String(CHORE_LABELS.get(chore_id, chore_id))

# ── Missions ───────────────────────────────────────────────────────────────────
func add_mission(id: String, description: String, reward: int, requirements: Dictionary) -> void:
	missions[id] = {
		"description": description,
		"reward": reward,
		"requirements": requirements,
		"is_completed": false,
	}


func complete_mission(mission_id: String) -> bool:
	if not missions.has(mission_id) or missions[mission_id]["is_completed"]:
		return false
	missions[mission_id]["is_completed"] = true
	earn_currency(missions[mission_id]["reward"])
	completed_missions.append(mission_id)
	mission_completed.emit(mission_id)
	return true


func get_active_missions() -> Array:
	var active: Array = []
	for id in missions:
		if not missions[id]["is_completed"]:
			active.append({"id": id, "data": missions[id]})
	return active


func record_minigame_played() -> void:
	minigames_played += 1
	_check_mission_progress()


func _check_mission_progress() -> void:
	for id in missions:
		if missions[id]["is_completed"]:
			continue
		var reqs: Dictionary = missions[id]["requirements"]
		var met := true

		if reqs.has("interactions") and interaction_count < int(reqs["interactions"]):
			met = false
		if reqs.has("minigames_played") and minigames_played < int(reqs["minigames_played"]):
			met = false
		if reqs.has("building_level") and reqs.has("building_name"):
			var bn: String = String(reqs["building_name"])
			if not buildings.has(bn) or int(buildings[bn]["level"]) < int(reqs["building_level"]):
				met = false
		if reqs.has("chores_completed") and chores_completed_total < int(reqs["chores_completed"]):
			met = false
		if reqs.has("comfort_reached") and comfort < float(reqs["comfort_reached"]):
			met = false
		if reqs.has("outfit_count_min") and owned_outfits.size() < int(reqs["outfit_count_min"]):
			met = false
		if reqs.has("decoration_placed") and count_placed_decor() < int(reqs["decoration_placed"]):
			met = false
		if reqs.has("currency_min") and currency < int(reqs["currency_min"]):
			met = false
		if reqs.has("stuffie_count") and stuffie_roster.size() < int(reqs["stuffie_count"]):
			met = false
		if reqs.has("expeditions_completed") and expeditions_completed < int(reqs["expeditions_completed"]):
			met = false

		if met:
			complete_mission(id)


func _load_missions_from_file() -> void:
	if not FileAccess.file_exists(MISSIONS_PATH):
		return
	var f := FileAccess.open(MISSIONS_PATH, FileAccess.READ)
	if not f:
		return
	var j := JSON.new()
	if j.parse(f.get_as_text()) != OK:
		return
	for item in j.data:
		if not item is Dictionary:
			continue
		var d: Dictionary = item
		var mid: String = String(d.get("id", ""))
		if mid.is_empty():
			continue
		add_mission(mid, String(d.get("description", "")), int(d.get("reward", 0)), d.get("requirements", {}))

# ── Save / Load ────────────────────────────────────────────────────────────────
func save_game() -> void:
	var data := {
		"currency": currency,
		"comfort": comfort,
		"chores_completed_total": chores_completed_total,
		"penelope": penelope,
		"buildings": buildings,
		"missions": missions,
		"completed_missions": completed_missions,
		"interaction_count": interaction_count,
		"minigames_played": minigames_played,
		"equipped_outfit_id": equipped_outfit_id,
		"owned_outfits": owned_outfits,
		"owned_decor": owned_decor,
		"_chore_cooldown_left": _chore_cooldown_left,
		"materials": materials,
		"stuffie_roster": stuffie_roster,
		"active_expeditions": active_expeditions,
		"expeditions_completed": expeditions_completed,
		"unlocked_rooms": unlocked_rooms,
		"lore_fragments": lore_fragments,
	}
	var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if not file:
		return
	file.store_string(JSON.stringify(data, "\t"))


func load_game() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		_init_default_state()
		return
	var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if not file:
		_init_default_state()
		return
	var json := JSON.new()
	if json.parse(file.get_as_text()) != OK:
		_init_default_state()
		return
	var data: Dictionary = json.data

	currency = int(data.get("currency", 0))
	comfort = float(data.get("comfort", 50.0))
	chores_completed_total = int(data.get("chores_completed_total", 0))
	penelope = data.get("penelope", penelope)
	buildings = data.get("buildings", {})
	missions = data.get("missions", {})
	completed_missions = data.get("completed_missions", [])
	interaction_count = int(data.get("interaction_count", 0))
	minigames_played = int(data.get("minigames_played", 0))
	equipped_outfit_id = String(data.get("equipped_outfit_id", ""))
	owned_outfits = data.get("owned_outfits", []) if data.get("owned_outfits") != null else []
	owned_decor = data.get("owned_decor", []) if data.get("owned_decor") != null else []
	_chore_cooldown_left = data.get("_chore_cooldown_left", {}) if data.get("_chore_cooldown_left") != null else {}
	# Merge loaded materials into defaults so new material keys always exist
	var loaded_mats: Dictionary = data.get("materials", {})
	for key in loaded_mats.keys():
		materials[String(key)] = int(loaded_mats[key])
	stuffie_roster = data.get("stuffie_roster", {})
	active_expeditions = data.get("active_expeditions", {})
	expeditions_completed = int(data.get("expeditions_completed", 0))
	unlocked_rooms = data.get("unlocked_rooms", ["living_room", "kitchen", "workshop"])
	lore_fragments = data.get("lore_fragments", [])

	penelope["mood"] = clampf(float(penelope.get("mood", 75.0)), MOOD_MIN, MOOD_MAX)
	comfort = clampf(comfort, COMFORT_MIN, COMFORT_MAX)

	for bname in buildings.keys():
		_migrate_building_placements(String(bname))

	if missions.is_empty():
		_load_missions_from_file()
	if missions.is_empty():
		_seed_fallback_missions()

	_last_emitted_mood = float(penelope["mood"])
	_last_emitted_comfort = comfort
	currency_changed.emit(currency)
	mood_changed.emit(float(penelope["mood"]))
	comfort_changed.emit(comfort)


func _add_starter_stuffie(sid: String, sname: String, stype: String, stuffie_trait: String) -> void:
	stuffie_roster[sid] = {
		"id": sid, "name": sname, "type": stype, "stuffie_trait": stuffie_trait,
		"mood": 80.0, "energy": 90.0, "skill_level": 1,
		"on_expedition": false, "current_expedition": "",
		"personality": "friendly", "backstory": sname + " was waiting by your door.",
	}
	stuffie_added.emit(sid)


func _seed_fallback_missions() -> void:
	add_mission("welcome_1", "Pet Penelope 3 times", 50, {"interactions": 3})
	add_mission("build_1", "Upgrade the Cottage to level 2", 100, {"building_level": 2, "building_name": "Cottage"})
	add_mission("play_1", "Play a minigame", 75, {"minigames_played": 1})
	add_mission("first_stuffie", "Recruit your first stuffie companion", 80, {"stuffie_count": 1})
	add_mission("first_expedition", "Send a stuffie on their first expedition", 100, {"expeditions_completed": 1})
	add_mission("cozy_home", "Reach 70 Comfort — make the cottage warm", 80, {"comfort_reached": 70})
	add_mission("explore_yarn", "Send a team to the Yarn Forest", 120, {"expeditions_completed": 2})


func _init_default_state() -> void:
	currency = 100
	comfort = 50.0
	chores_completed_total = 0
	penelope = {"name": "Penelope", "mood": 75.0, "attributes": {"color": "brown", "size": "medium"}}
	buildings = {"Cottage": {"type": "House", "level": 1, "decorations": [], "placements": []}}
	interaction_count = 0
	minigames_played = 0
	equipped_outfit_id = ""
	owned_outfits = []
	owned_decor = []
	_chore_cooldown_left = {}
	materials = {
		MATERIAL_COTTON: 3,
		MATERIAL_YARN: 0,
		MATERIAL_BUTTON: 0,
		MATERIAL_GLITTER: 0,
		MATERIAL_STARDUST: 0,
		MATERIAL_GOLDEN_THREAD: 0,
		MATERIAL_OLD_BUTTON: 0,
		MATERIAL_FELT_SCRAP: 0,
		MATERIAL_RIBBON: 0,
		MATERIAL_MOONLIGHT: 0,
		MATERIAL_DEWDROP: 0,
		MATERIAL_BLOOM_PETAL: 0,
		MATERIAL_ACORN_CAP: 0,
		MATERIAL_COPPER_NEEDLE: 0,
		MATERIAL_DREAM_DUST: 0,
		MATERIAL_MEMORY_SHARD: 0,
		MATERIAL_FRIEND_TOKEN: 0,
		MATERIAL_PATCH_SQUARE: 0,
	}
	stuffie_roster = {}
	active_expeditions = {}
	expeditions_completed = 0
	unlocked_rooms = ["living_room", "kitchen", "workshop", "garden"]
	lore_fragments = []
	missions.clear()
	completed_missions.clear()
	_load_missions_from_file()
	if missions.is_empty():
		_seed_fallback_missions()
	# Starter stuffies — every new game begins with two companions at home
	_add_starter_stuffie("stuffie_biscuit", "Biscuit", "bear", "gentle")
	_add_starter_stuffie("stuffie_clover", "Clover", "rabbit", "careful")
	# Give some starting materials + a few new-content hints
	materials[MATERIAL_COTTON] = 5
	materials[MATERIAL_YARN] = 2
	materials[MATERIAL_FELT_SCRAP] = 2
	materials[MATERIAL_RIBBON] = 1
	materials[MATERIAL_BLOOM_PETAL] = 1
	# Unlock rooms based on starting cottage level
	_check_room_unlocks()
	_last_emitted_mood = float(penelope["mood"])
	_last_emitted_comfort = comfort
	currency_changed.emit(currency)
	mood_changed.emit(float(penelope["mood"]))
	comfort_changed.emit(comfort)
