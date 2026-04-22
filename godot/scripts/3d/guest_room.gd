extends "res://scripts/3d/room_base.gd"

## Guest Room controller.
## Stuffies sleep here and recover energy faster.
## Shows roster of all stuffies with mood/energy bars.
## Energy recovery is 2x normal when stuffie is in guest room.

@onready var _roster_panel: Control = $HUD/RosterPanel
@onready var _roster_list: VBoxContainer = $HUD/RosterPanel/VBox/RosterList

const GUEST_ENERGY_MULT := 2.0


func _init_room() -> void:
	room_name_display = "Guest Room"
	music_track = "home_evening"
	_rebuild_roster()
	GameState.stuffie_added.connect(func(_id): _rebuild_roster())
	GameState.stuffie_mood_changed.connect(func(_id, _m): _rebuild_roster())


func _process(delta: float) -> void:
	# Boost energy recovery for all home stuffies
	for sid in GameState.stuffie_roster.keys():
		var s: Dictionary = GameState.stuffie_roster[sid]
		if not s.get("on_expedition", false):
			s["energy"] = minf(GameState.STUFFIE_ENERGY_MAX,
				float(s["energy"]) + GameState.HOME_ENERGY_RECOVERY * (GUEST_ENERGY_MULT - 1.0) * delta)
	# Rebuild display every 2 seconds (approx)
	if fmod(Time.get_ticks_msec() * 0.001, 2.0) < delta:
		_rebuild_roster()


func _rebuild_roster() -> void:
	if _roster_list == null:
		return
	for child in _roster_list.get_children():
		child.queue_free()
	if GameState.stuffie_roster.is_empty():
		var lbl := Label.new()
		lbl.text = "No stuffies yet. Send expeditions to find them!"
		_roster_list.add_child(lbl)
		return
	for sid in GameState.stuffie_roster.keys():
		var s: Dictionary = GameState.stuffie_roster[sid]
		var row := HBoxContainer.new()
		var name_lbl := Label.new()
		name_lbl.text = "%-12s  %s" % [s.get("name", "?"), s.get("type", "?").capitalize()]
		name_lbl.custom_minimum_size = Vector2(160, 0)
		row.add_child(name_lbl)
		var status_lbl := Label.new()
		var mood := float(s.get("mood", 50.0))
		var energy := float(s.get("energy", 100.0))
		var on_exp: bool = s.get("on_expedition", false)
		if on_exp:
			status_lbl.text = "  ✈ On expedition"
			status_lbl.modulate = Color(0.9, 0.85, 0.4)
		else:
			var mood_bar := "♥".repeat(int(mood / 34.0) + 1)
			var energy_bar := "█".repeat(int(energy / 20.0))
			status_lbl.text = "  %s  E:%s" % [mood_bar, energy_bar]
		row.add_child(status_lbl)
		_roster_list.add_child(row)
