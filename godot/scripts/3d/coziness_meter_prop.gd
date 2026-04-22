extends Node3D

## The Coziness Meter — a decorative thermometer prop in the living room.
## Displays the current coziness score visually as a rising liquid column.
## The tube glows warmer as the score rises.

@onready var _liquid: MeshInstance3D = $Liquid
@onready var _glow: OmniLight3D = $Glow
@onready var _label: Label3D = $Label

const MAX_HEIGHT   := 0.8
const MIN_HEIGHT   := 0.02
const COOL_COLOR   := Color(0.4, 0.6, 1.0)
const WARM_COLOR   := Color(1.0, 0.65, 0.2)
const BASE_SCALE_X := 0.06
const BASE_SCALE_Z := 0.06

var _current_score: float = 0.0
var _target_score: float = 0.0


func _ready() -> void:
	GameState.coziness_changed.connect(set_coziness)
	set_coziness(GameState.get_coziness_score())


func set_coziness(score: float) -> void:
	_target_score = clampf(score, 0.0, 100.0)


func _process(delta: float) -> void:
	_current_score = lerpf(_current_score, _target_score, delta * 2.0)
	_update_visual(_current_score)


func _update_visual(score: float) -> void:
	var t := score / 100.0

	if _liquid:
		var h := lerpf(MIN_HEIGHT, MAX_HEIGHT, t)
		_liquid.scale = Vector3(BASE_SCALE_X, h, BASE_SCALE_Z)
		_liquid.position.y = h / 2.0
		var mat := _liquid.material_override as StandardMaterial3D
		if mat == null:
			mat = StandardMaterial3D.new()
			_liquid.material_override = mat
		mat.albedo_color = COOL_COLOR.lerp(WARM_COLOR, t)
		mat.emission_enabled = true
		mat.emission = mat.albedo_color
		mat.emission_energy_multiplier = 0.3 + t * 0.8

	if _glow:
		_glow.light_color = COOL_COLOR.lerp(WARM_COLOR, t)
		_glow.light_energy = 0.2 + t * 1.0

	if _label:
		_label.text = "Cozy\n%.0f%%" % score
