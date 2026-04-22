extends "res://scripts/3d/room_base.gd"

## Garden room controller.
## Plants grow passively (1 material per real-time minute).
## Hosts the Garden Harvest minigame at the harvest mound.
## Also has a chore: tend_garden.

@onready var _harvest_btn: Button = $HUD/GardenPanel/VBox/HarvestBtn
@onready var _passive_label: Label = $HUD/GardenPanel/VBox/PassiveLabel
@onready var _timed_label: Label = $HUD/GardenPanel/VBox/TimedLabel

var _passive_timer: float = 0.0
const PASSIVE_INTERVAL := 60.0  # 1 material per minute


func _init_room() -> void:
	room_name_display = "Garden"
	music_track = "garden_ambient"
	if _harvest_btn:
		_harvest_btn.pressed.connect(_launch_harvest_minigame)
	_update_passive_label()


func _process(delta: float) -> void:
	_passive_timer += delta
	if _passive_timer >= PASSIVE_INTERVAL:
		_passive_timer -= PASSIVE_INTERVAL
		_passive_yield()
	_timed_label.text = "Next yield: %.0fs" % (PASSIVE_INTERVAL - _passive_timer)


func _passive_yield() -> void:
	# Passive yield: cotton fluff and occasional yarn
	GameState.add_material(GameState.MATERIAL_COTTON, 1)
	if randf() < 0.35:
		GameState.add_material(GameState.MATERIAL_YARN, 1)
	if randf() < 0.15:
		GameState.add_material(GameState.MATERIAL_BUTTON, 1)
	_update_passive_label()


func _update_passive_label() -> void:
	if _passive_label:
		_passive_label.text = "Garden yields cotton & yarn over time.\nTend it for bonus materials."


func _launch_harvest_minigame() -> void:
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/minigames/garden_harvest.tscn")
