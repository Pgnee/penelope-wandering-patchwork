extends "res://scripts/3d/room_base.gd"

## Library room controller.
## Bond activities: read to stuffies to increase their bond with Penelope.
## Lore archive: view all collected lore fragments.
## Requires a stuffie to be present at home.

@onready var _bond_panel: Control = $HUD/LibraryPanel
@onready var _stuffie_list: VBoxContainer = $HUD/LibraryPanel/VBox/StuffieList
@onready var _read_btn: Button = $HUD/LibraryPanel/VBox/ReadBtn
@onready var _lore_archive: RichTextLabel = $HUD/LoreArchive/Text
@onready var _lore_scroll: ScrollContainer = $HUD/LoreArchive

var _selected_stuffie: String = ""


func _init_room() -> void:
	room_name_display = "Library"
	music_track = "home_evening"
	if _read_btn:
		_read_btn.pressed.connect(_read_to_stuffie)
	_rebuild_stuffie_list()
	_rebuild_lore_archive()
	LoreSystem.fragment_collected.connect(func(_id): _rebuild_lore_archive())


func _rebuild_stuffie_list() -> void:
	if _stuffie_list == null:
		return
	for child in _stuffie_list.get_children():
		child.queue_free()
	var home_stuffies := []
	for sid in GameState.stuffie_roster.keys():
		if not GameState.stuffie_roster[sid].get("on_expedition", false):
			home_stuffies.append(sid)
	if home_stuffies.is_empty():
		var lbl := Label.new()
		lbl.text = "No stuffies at home to read to."
		_stuffie_list.add_child(lbl)
		return
	for sid in home_stuffies:
		var s: Dictionary = GameState.stuffie_roster[sid]
		var btn := Button.new()
		var bond := int(s.get("bond_penelope", 1))
		btn.text = "%s  Bond: %s" % [s.get("name", "?"), "♥".repeat(bond)]
		btn.pressed.connect(func(): _select_stuffie(sid))
		_stuffie_list.add_child(btn)


func _select_stuffie(sid: String) -> void:
	_selected_stuffie = sid
	if _read_btn:
		_read_btn.disabled = false
		var s: Dictionary = GameState.stuffie_roster.get(sid, {})
		_read_btn.text = "Read to %s" % s.get("name", "?")


func _read_to_stuffie() -> void:
	if _selected_stuffie.is_empty() or not GameState.stuffie_roster.has(_selected_stuffie):
		return
	var s: Dictionary = GameState.stuffie_roster[_selected_stuffie]
	# Bond boost
	s["bond_penelope"] = mini(5, int(s.get("bond_penelope", 1)) + 1)
	# Mood boosts for both
	GameState.pet_stuffie(_selected_stuffie)
	GameState.add_mood(3.0)
	SoundFx.play("ui_success")
	_rebuild_stuffie_list()
	GameState.save_game()


func _rebuild_lore_archive() -> void:
	if _lore_archive == null:
		return
	var all := LoreSystem.get_all_collected()
	if all.is_empty():
		_lore_archive.text = "[i]No lore fragments collected yet. Send stuffies on expeditions to learn the world's secrets.[/i]"
		return
	var text := "[b]Collected Lore Fragments[/b]\n\n"
	for entry in all:
		var frag: Dictionary = entry["data"]
		text += "[b]%s[/b]\n%s\n\n" % [frag.get("title", "?"), frag.get("text", "")]
	_lore_archive.text = text
