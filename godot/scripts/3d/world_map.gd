extends Node3D

## World Map — Overhead diorama view of the patchwork world.
## Shows all 8 zones with animated markers.  Locked zones dim out.
## Camera orbits on mouse drag.  Zones pop in with staggered spring animation.

const ZONE_POSITIONS := {
	"felt_flats":         Vector3( 3.0,  0.2, -1.5),
	"yarn_forest":        Vector3( 1.0,  0.3,  2.5),
	"button_bog":         Vector3(-2.5,  0.1,  1.5),
	"cloud_peaks":        Vector3(-1.5,  0.8, -3.0),
	"sewing_ruins":       Vector3( 0.5,  0.4, -0.5),
	"moonlit_meadow":     Vector3( 2.8,  0.3,  3.8),
	"threadfall_cliffs":  Vector3(-3.2,  0.6, -2.8),
	"forgotten_wardrobe": Vector3( 0.0,  0.5, -4.8),
}

const ZONE_COLORS := {
	"felt_flats":         Color(0.85, 1.00, 0.70),
	"yarn_forest":        Color(0.60, 0.90, 0.60),
	"button_bog":         Color(0.40, 0.60, 0.45),
	"cloud_peaks":        Color(0.85, 0.90, 1.00),
	"sewing_ruins":       Color(0.55, 0.50, 0.50),
	"moonlit_meadow":     Color(0.72, 0.80, 1.00),
	"threadfall_cliffs":  Color(0.78, 0.58, 0.38),
	"forgotten_wardrobe": Color(0.82, 0.72, 0.92),
}

@onready var _camera: Camera3D             = $Camera3D
@onready var _zone_root: Node3D            = $ZoneMarkers
@onready var _zone_panel: Control          = $HUD/ZonePanel
@onready var _zone_name_label: Label       = $HUD/ZonePanel/Content/ZoneName
@onready var _zone_desc_label: Label       = $HUD/ZonePanel/Content/ZoneDesc
@onready var _expedition_btn: Button       = $HUD/ZonePanel/Content/ExpeditionBtn
@onready var _back_btn: Button             = $HUD/BackBtn
@onready var _available_label: Label       = $HUD/ZonePanel/Content/AvailableStuffies

var _selected_zone: String = ""
var _zone_nodes: Dictionary = {}   # zone_id -> Node3D marker

var _orbit_yaw: float   = 0.0
var _orbit_pitch: float = 0.6
var _dragging: bool     = false
var _last_mouse: Vector2 = Vector2.ZERO

const ORBIT_RADIUS := 12.0
const ORBIT_TARGET := Vector3.ZERO


func _ready() -> void:
	if _back_btn:
		_back_btn.pressed.connect(_go_back)
	if _expedition_btn:
		_expedition_btn.pressed.connect(_launch_from_map)
	if _zone_panel:
		_zone_panel.visible = false
	_build_zone_markers()
	_update_camera()
	SoundFx.play_music("world_map")
	GameState.room_unlocked.connect(_on_zone_unlocked)


func _on_zone_unlocked(room_name: String) -> void:
	# Map zone IDs to room names for cross-reference
	var zone_id := room_name.to_lower().replace(" ", "_")
	if not ZONE_POSITIONS.has(zone_id):
		# Try to find a matching zone by checking partial name
		for zid: String in ZONE_POSITIONS.keys():
			if room_name.to_lower() in zid or zid in room_name.to_lower():
				zone_id = zid
				break
	if not ZONE_POSITIONS.has(zone_id):
		return
	# Rebuild only this zone marker to show unlocked version, then play reveal anim
	var old_marker: Node = _zone_nodes.get(zone_id) as Node
	if old_marker:
		old_marker.queue_free()
	var zone: Dictionary = GameState.ZONE_DEFS.get(zone_id, {})
	var new_marker := _create_zone_marker(zone_id, zone, false)
	new_marker.position = ZONE_POSITIONS[zone_id]
	_zone_root.add_child(new_marker)
	_zone_nodes[zone_id] = new_marker
	_play_zone_reveal(new_marker, ZONE_COLORS.get(zone_id, Color.WHITE))


func _play_zone_reveal(marker: Node3D, col: Color) -> void:
	## Candy-house reveal: scale up from zero with a spring bounce, particle burst.
	marker.scale = Vector3(0.001, 0.001, 0.001)

	# Spring-pop sequence: tiny → overshoot → settle
	var tw := create_tween()
	tw.tween_property(marker, "scale", Vector3(1.35, 1.60, 1.35), 0.55) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(marker, "scale", Vector3(0.88, 0.92, 0.88), 0.18) \
		.set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(marker, "scale", Vector3(1.06, 1.08, 1.06), 0.14)
	tw.tween_property(marker, "scale", Vector3.ONE, 0.10)

	# Flash of white light on reveal
	var flash := OmniLight3D.new()
	flash.light_color  = Color.WHITE
	flash.light_energy = 8.0
	flash.omni_range   = 5.0
	flash.position     = marker.position + Vector3(0, 0.8, 0)
	_zone_root.add_child(flash)
	var ft := create_tween()
	ft.tween_property(flash, "light_energy", 0.0, 0.70)
	ft.tween_callback(flash.queue_free)

	# Spinning confetti discs — coloured flat cylinders that fly outward
	for i in range(12):
		var confetti := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.06; cm.bottom_radius = 0.06; cm.height = 0.02
		confetti.mesh = cm
		var cmat := StandardMaterial3D.new()
		var hue := fmod(float(i) / 12.0 + col.h, 1.0)
		cmat.albedo_color = Color.from_hsv(hue, 0.8, 1.0)
		cmat.emission_enabled = true; cmat.emission = cmat.albedo_color * 2.0
		confetti.material_override = cmat
		confetti.position = marker.position + Vector3(0, 0.6, 0)
		_zone_root.add_child(confetti)
		var angle := i * TAU / 12.0
		var spread := Vector3(cos(angle) * 2.2, randf_range(0.5, 2.0), sin(angle) * 2.2)
		var ct := create_tween()
		ct.tween_property(confetti, "position",
			marker.position + Vector3(0, 0.6, 0) + spread, 0.65) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		ct.parallel().tween_property(confetti, "rotation",
			Vector3(randf_range(0, TAU), randf_range(0, TAU), 0), 0.65)
		ct.tween_property(confetti, "modulate:a", 0.0, 0.30)
		ct.tween_callback(confetti.queue_free)

	SoundFx.play("zone_unlock")


func _build_zone_markers() -> void:
	for child in _zone_root.get_children():
		child.queue_free()
	_zone_nodes.clear()

	var idx := 0
	for zone_id: String in ZONE_POSITIONS.keys():
		var zone: Dictionary = GameState.ZONE_DEFS.get(zone_id, {})
		var unlock_cond: String = zone.get("unlock_condition", "")
		var is_locked := false
		if unlock_cond.begins_with("lore_"):
			is_locked = GameState.lore_fragments.size() < int(unlock_cond.substr(5))
		elif unlock_cond.begins_with("level_"):
			is_locked = GameState.get_cottage_level() < int(unlock_cond.substr(6))

		var marker: Node3D = _create_zone_marker(zone_id, zone, is_locked)
		marker.position = ZONE_POSITIONS[zone_id]
		_zone_root.add_child(marker)
		_zone_nodes[zone_id] = marker

		# Staggered spring pop-in — start tiny (not zero) to avoid singular matrix
		marker.scale = Vector3(0.001, 0.001, 0.001)
		var tween := create_tween()
		tween.tween_interval(0.07 * idx)
		tween.tween_property(marker, "scale", Vector3.ONE, 0.42) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		idx += 1


func _create_zone_marker(zone_id: String, zone: Dictionary, is_locked: bool) -> Node3D:
	var root := Node3D.new()
	root.name = "Zone_" + zone_id

	var base_col: Color = ZONE_COLORS.get(zone_id, Color.WHITE)

	# Build themed mini-building depending on zone
	_build_zone_building(root, zone_id, base_col, is_locked)

	# ── Locked overlay — dark tint + vignette shroud ──────────────────────────
	if is_locked:
		# Grey shroud cylinder covering the building
		var shroud := MeshInstance3D.new()
		var sm := CylinderMesh.new()
		sm.top_radius = 0.85; sm.bottom_radius = 0.85; sm.height = 2.0
		shroud.mesh = sm
		var smat := StandardMaterial3D.new()
		smat.albedo_color = Color(0.12, 0.10, 0.15, 0.82)
		smat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		smat.cull_mode = BaseMaterial3D.CULL_DISABLED
		shroud.material_override = smat
		shroud.position.y = 0.6
		root.add_child(shroud)

	# ── Difficulty / lock label ───────────────────────────────────────────────
	var stars_label := Label3D.new()
	if is_locked:
		stars_label.text     = "🔒"
		stars_label.modulate = Color(0.55, 0.55, 0.58)
	else:
		stars_label.text     = "★".repeat(int(zone.get("stars", 1)))
		stars_label.modulate = Color(1.0, 0.88, 0.28)
	stars_label.position  = Vector3(0, 1.55, 0)
	stars_label.font_size = 22
	stars_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	root.add_child(stars_label)

	# ── Zone name ─────────────────────────────────────────────────────────────
	var name_label := Label3D.new()
	name_label.text     = zone.get("name", zone_id)
	name_label.position = Vector3(0, 1.82, 0)
	name_label.font_size = 18
	name_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	name_label.modulate  = Color(0.5, 0.5, 0.52) if is_locked else Color(1.0, 0.96, 0.85)
	root.add_child(name_label)

	# ── Ambient glow for unlocked zones ──────────────────────────────────────
	if not is_locked:
		var glow := OmniLight3D.new()
		glow.light_color  = base_col
		glow.light_energy = 1.2
		glow.omni_range   = 2.0
		glow.position     = Vector3(0, 0.6, 0)
		root.add_child(glow)

	# ── Active expedition pulse ───────────────────────────────────────────────
	var has_active: bool = GameState.active_expeditions.values().any(
		func(e: Dictionary) -> bool: return e.get("zone_id", "") == zone_id
	)
	if has_active:
		var pulse := OmniLight3D.new()
		pulse.light_color  = Color(1.0, 0.92, 0.35)
		pulse.light_energy = 2.5
		pulse.omni_range   = 1.6
		pulse.position     = Vector3(0, 1.0, 0)
		root.add_child(pulse)
		var pt := root.create_tween().set_loops()
		pt.tween_property(pulse, "light_energy", 0.8, 0.65).set_trans(Tween.TRANS_SINE)
		pt.tween_property(pulse, "light_energy", 2.5, 0.65).set_trans(Tween.TRANS_SINE)

	# ── Click area (unlocked only) ────────────────────────────────────────────
	if not is_locked:
		var area := Area3D.new()
		var col  := CollisionShape3D.new()
		var cs   := CylinderShape3D.new()
		cs.radius = 0.88
		cs.height = 2.0
		col.shape = cs
		col.position.y = 0.6
		area.add_child(col)
		area.input_event.connect(func(_c, ev, _p, _n, _s): _on_zone_clicked(zone_id, ev))
		root.add_child(area)

	return root


## Build a themed 3D mini-building for the given zone.
func _build_zone_building(parent: Node3D, zone_id: String, col: Color, locked: bool) -> void:
	var tint := col if not locked else Color(col.r * 0.45, col.g * 0.45, col.b * 0.50)
	var dark  := Color(tint.r * 0.55, tint.g * 0.50, tint.b * 0.45)

	match zone_id:
		"felt_flats":
			# Cozy cottage — cream box body + pointed pastel roof
			_box(parent, Vector3(1.0, 0.7, 0.8), Vector3(0, 0.35, 0), Color(0.95, 0.90, 0.80))
			_box(parent, Vector3(1.14, 0.12, 0.94), Vector3(0, 0.72, 0), Color(0.75, 0.55, 0.38))  # eave
			_prism_roof(parent, 0.6, 1.14, 0.94, Vector3(0, 0.84, 0), tint)
			_cylinder(parent, 0.08, 0.08, 0.45, Vector3(-0.25, 1.05, 0.1), Color(0.60, 0.42, 0.30))  # chimney
			_cylinder(parent, 0.08, 0.08, 0.45, Vector3(-0.25, 1.25, 0.1), Color(0.70, 0.50, 0.38))
			# Door
			_box(parent, Vector3(0.18, 0.28, 0.06), Vector3(0.15, 0.14, -0.41), Color(0.58, 0.36, 0.18))
			# Windows
			_box(parent, Vector3(0.14, 0.14, 0.06), Vector3(-0.22, 0.40, -0.41), Color(0.72, 0.88, 0.98))
			_box(parent, Vector3(0.14, 0.14, 0.06), Vector3( 0.22, 0.40, -0.41), Color(0.72, 0.88, 0.98))
			# Ground patch
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.65, 0.82, 0.50))

		"yarn_forest":
			# Three tapered yarn towers + foliage cap
			_cylinder(parent, 0.12, 0.20, 1.10, Vector3(0.0, 0.55, 0.0), tint)
			_sphere(parent, 0.26, Vector3(0.0, 1.18, 0.0), Color(0.35, 0.68, 0.45))
			_cylinder(parent, 0.09, 0.14, 0.75, Vector3(0.35, 0.37, 0.12), tint * 0.9)
			_sphere(parent, 0.20, Vector3(0.35, 0.85, 0.12), Color(0.40, 0.72, 0.38))
			_cylinder(parent, 0.09, 0.14, 0.65, Vector3(-0.28, 0.32, -0.05), tint * 0.85)
			_sphere(parent, 0.18, Vector3(-0.28, 0.72, -0.05), Color(0.38, 0.65, 0.50))
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.45, 0.68, 0.35))

		"button_bog":
			# Giant mushroom house
			_cylinder(parent, 0.16, 0.22, 0.65, Vector3(0, 0.32, 0), Color(0.85, 0.78, 0.68))  # stem
			_sphere_cap(parent, 0.65, Vector3(0, 0.75, 0), tint)  # cap (hemisphere)
			# White spots on cap
			for i in range(5):
				var a := i * TAU / 5.0
				var spot_pos := Vector3(cos(a) * 0.35, 0.78, sin(a) * 0.35)
				_sphere(parent, 0.07, spot_pos, Color(1.0, 0.96, 0.90))
			_sphere(parent, 0.08, Vector3(0, 1.16, 0), Color(1.0, 0.96, 0.90))
			# Door
			_box(parent, Vector3(0.12, 0.18, 0.06), Vector3(0, 0.09, -0.18), Color(0.55, 0.35, 0.18))
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.45, 0.60, 0.38))

		"cloud_peaks":
			# Crystal ice palace — tall spires + icy walls
			_box(parent, Vector3(0.70, 0.55, 0.60), Vector3(0, 0.27, 0), Color(0.82, 0.90, 0.98))  # base
			_prism_roof(parent, 0.80, 0.72, 0.62, Vector3(0, 0.58, 0), Color(0.70, 0.82, 1.00))  # center roof
			_cylinder(parent, 0.06, 0.06, 0.90, Vector3(-0.38, 0.45, -0.30), Color(0.75, 0.85, 1.0))
			_cone_cap(parent, 0.12, 0.25, Vector3(-0.38, 0.92, -0.30), tint)  # spire
			_cylinder(parent, 0.06, 0.06, 0.80, Vector3( 0.38, 0.40, -0.28), Color(0.75, 0.85, 1.0))
			_cone_cap(parent, 0.12, 0.22, Vector3( 0.38, 0.82, -0.28), tint)
			_cylinder(parent, 0.05, 0.05, 0.65, Vector3( 0.00, 0.32, -0.35), Color(0.80, 0.90, 1.0))
			_cone_cap(parent, 0.10, 0.20, Vector3( 0.00, 0.64, -0.35), tint)
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.80, 0.90, 1.00))

		"sewing_ruins":
			# Ancient sewing ruins — crumbling stone columns + arched doorway
			_box(parent, Vector3(0.80, 0.18, 0.70), Vector3(0, 0.09, 0), Color(0.68, 0.62, 0.55))  # base slab
			_cylinder(parent, 0.09, 0.10, 0.72, Vector3(-0.30, 0.45, -0.25), Color(0.62, 0.56, 0.50))
			_cylinder(parent, 0.09, 0.10, 0.55, Vector3( 0.32, 0.36, -0.22), Color(0.58, 0.52, 0.48))
			_cylinder(parent, 0.09, 0.10, 0.88, Vector3(-0.28, 0.53, 0.25), Color(0.65, 0.59, 0.52))
			_cylinder(parent, 0.09, 0.10, 0.40, Vector3( 0.30, 0.28, 0.28), Color(0.60, 0.54, 0.50))
			# Ruined arch lintel
			_box(parent, Vector3(0.65, 0.10, 0.10), Vector3(0.01, 0.68, -0.25), Color(0.60, 0.54, 0.48))
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.55, 0.50, 0.45))

		"moonlit_meadow":
			# Open moonlit gazebo — delicate pillars + dome top
			var gazebo_col := Color(0.88, 0.88, 1.00)
			_cylinder(parent, 0.50, 0.50, 0.04, Vector3(0, 0.02, 0), gazebo_col)  # floor
			for i in range(6):
				var a := i * TAU / 6.0
				var pp := Vector3(cos(a) * 0.42, 0.40, sin(a) * 0.42)
				_cylinder(parent, 0.04, 0.04, 0.80, pp, gazebo_col)
			_sphere_cap(parent, 0.52, Vector3(0, 0.82, 0), tint * 0.92)  # dome
			# Moon disc inside
			_cylinder(parent, 0.18, 0.18, 0.04, Vector3(0, 0.62, 0), Color(1.0, 0.97, 0.82))
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.72, 0.78, 0.98))

		"threadfall_cliffs":
			# Cliff fortress — angular battlements + thick wall
			_box(parent, Vector3(0.85, 0.50, 0.65), Vector3(0, 0.25, 0), Color(0.68, 0.55, 0.40))  # base
			# Battlements
			for i in range(-1, 2):
				_box(parent, Vector3(0.14, 0.18, 0.10), Vector3(i * 0.28, 0.58, -0.30), dark)
			_box(parent, Vector3(0.88, 0.06, 0.68), Vector3(0, 0.52, 0), dark * 1.15)  # parapet
			# Corner towers
			_cylinder(parent, 0.12, 0.14, 0.72, Vector3(-0.40, 0.36, -0.28), dark)
			_cone_cap(parent, 0.16, 0.22, Vector3(-0.40, 0.76, -0.28), tint)
			_cylinder(parent, 0.12, 0.14, 0.60, Vector3( 0.40, 0.30, -0.28), dark)
			_cone_cap(parent, 0.16, 0.20, Vector3( 0.40, 0.64, -0.28), tint)
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.65, 0.52, 0.38))

		"forgotten_wardrobe":
			# Enormous ornate wardrobe door — tall cabinet with brass handles
			_box(parent, Vector3(0.80, 1.10, 0.30), Vector3(0, 0.55, 0), Color(0.58, 0.42, 0.28))  # body
			_box(parent, Vector3(0.82, 0.14, 0.34), Vector3(0, 1.14, 0), Color(0.72, 0.55, 0.35))  # crown
			# Door panels
			_box(parent, Vector3(0.30, 0.48, 0.06), Vector3(-0.18, 0.55, -0.16), Color(0.68, 0.50, 0.32))
			_box(parent, Vector3(0.30, 0.48, 0.06), Vector3( 0.18, 0.55, -0.16), Color(0.68, 0.50, 0.32))
			# Brass handles
			_sphere(parent, 0.04, Vector3(-0.04, 0.55, -0.18), Color(0.88, 0.72, 0.22))
			_sphere(parent, 0.04, Vector3( 0.04, 0.55, -0.18), Color(0.88, 0.72, 0.22))
			# Magic shimmer border
			_box(parent, Vector3(0.84, 1.14, 0.04), Vector3(0, 0.55, -0.18), tint * 0.5)
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.68, 0.55, 0.80))

		_:
			# Generic fallback — simple tower
			_cylinder(parent, 0.40, 0.55, 0.70, Vector3(0, 0.35, 0), tint)
			_cone_cap(parent, 0.52, 0.45, Vector3(0, 0.82, 0), tint * 0.85)
			_cylinder(parent, 0.78, 0.78, 0.08, Vector3(0, 0.0, 0), Color(0.55, 0.70, 0.45))


func _box(parent: Node3D, size: Vector3, pos: Vector3, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := BoxMesh.new(); m.size = size
	mi.mesh = m
	mi.position = pos
	mi.material_override = _zone_mat(col)
	parent.add_child(mi)
	return mi


func _cylinder(parent: Node3D, top_r: float, bot_r: float, height: float,
		pos: Vector3, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := CylinderMesh.new()
	m.top_radius = top_r; m.bottom_radius = bot_r; m.height = height
	mi.mesh = m; mi.position = pos
	mi.material_override = _zone_mat(col)
	parent.add_child(mi)
	return mi


func _sphere(parent: Node3D, radius: float, pos: Vector3, col: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := SphereMesh.new(); m.radius = radius; m.height = radius * 2.0
	mi.mesh = m; mi.position = pos
	mi.material_override = _zone_mat(col)
	parent.add_child(mi)
	return mi


func _sphere_cap(parent: Node3D, radius: float, pos: Vector3, col: Color) -> MeshInstance3D:
	# SphereMesh with only top half visible — approximate via full sphere offset down
	var mi := _sphere(parent, radius, pos + Vector3(0, -radius * 0.5, 0), col)
	return mi


func _prism_roof(parent: Node3D, height: float, w: float, d: float,
		pos: Vector3, col: Color) -> MeshInstance3D:
	# Approximated with a flattened PrismMesh (Godot 4 has PrismMesh)
	var mi := MeshInstance3D.new()
	var m := PrismMesh.new()
	m.size = Vector3(w, height, d)
	mi.mesh = m; mi.position = pos
	mi.material_override = _zone_mat(col)
	parent.add_child(mi)
	return mi


func _cone_cap(parent: Node3D, base_r: float, height: float,
		pos: Vector3, col: Color) -> MeshInstance3D:
	return _cylinder(parent, 0.001, base_r, height, pos, col)


func _zone_mat(col: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness    = 0.75
	mat.metallic     = 0.05
	mat.rim_enabled  = true
	mat.rim          = 0.30
	mat.rim_tint     = 0.6
	return mat


func _on_zone_clicked(zone_id: String, event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed
			and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT):
		return
	_select_zone(zone_id)


func _select_zone(zone_id: String) -> void:
	# Reset previous selection scale
	if _selected_zone != "" and _zone_nodes.has(_selected_zone):
		var prev: Node3D = _zone_nodes[_selected_zone]
		var rt := create_tween()
		rt.tween_property(prev, "scale", Vector3.ONE, 0.18)

	_selected_zone = zone_id

	# Bounce the newly selected marker
	if _zone_nodes.has(zone_id):
		var marker: Node3D = _zone_nodes[zone_id]
		var bt := create_tween()
		bt.tween_property(marker, "scale", Vector3(1.28, 1.45, 1.28), 0.20) \
			.set_trans(Tween.TRANS_BACK)
		bt.tween_property(marker, "scale", Vector3(1.10, 1.10, 1.10), 0.14)

	var zone: Dictionary = GameState.ZONE_DEFS.get(zone_id, {})
	if _zone_panel:
		_zone_panel.visible = true

	if _zone_name_label:
		var stars: String = "★".repeat(int(zone.get("stars", 1)))
		_zone_name_label.text = "%s  %s" % [zone.get("name", zone_id), stars]

	if _zone_desc_label:
		var hours: float  = float(zone.get("time_hours", 2.0))
		var bonus: String = zone.get("bonus_trait", "?").capitalize()
		var rewards: Array = zone.get("rewards", [])
		_zone_desc_label.text = "%.1fh  |  Bonus: %s\nRewards: %s\nMin team: %d" % [
			hours, bonus, ", ".join(rewards), int(zone.get("min_stuffies", 1))
		]

	if _available_label:
		var available: Array = GameState.get_available_stuffies()
		var names: Array = []
		for sid: String in available:
			names.append(GameState.stuffie_roster[sid].get("name", "?"))
		_available_label.text = "Team: " + (", ".join(names) if not names.is_empty() else "None available")

	if _expedition_btn:
		_expedition_btn.disabled = GameState.get_available_stuffies().is_empty()


func _launch_from_map() -> void:
	if _selected_zone.is_empty():
		return
	var available: Array = GameState.get_available_stuffies()
	if available.is_empty():
		return
	var zone: Dictionary = GameState.ZONE_DEFS.get(_selected_zone, {})
	var min_s: int = int(zone.get("min_stuffies", 1))
	var team: Array = available.slice(0, min(min_s, available.size()))
	var eid: String = GameState.start_expedition(_selected_zone, team)
	if eid != "":
		SoundFx.play("expedition_depart")
		# Bounce the marker to celebrate departure
		if _zone_nodes.has(_selected_zone):
			var marker: Node3D = _zone_nodes[_selected_zone]
			var bt := create_tween()
			bt.tween_property(marker, "position:y",
				ZONE_POSITIONS[_selected_zone].y + 1.4, 0.28).set_trans(Tween.TRANS_BACK)
			bt.tween_property(marker, "position:y",
				ZONE_POSITIONS[_selected_zone].y, 0.35).set_trans(Tween.TRANS_BOUNCE)
		# Rebuild after short delay so the bounce finishes first
		await get_tree().create_timer(0.7).timeout
		_build_zone_markers()
		if _zone_panel:
			_zone_panel.visible = false


func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
			_last_mouse = mb.position
	elif event is InputEventMouseMotion and _dragging:
		var delta: Vector2 = (event as InputEventMouseMotion).position - _last_mouse
		_last_mouse = (event as InputEventMouseMotion).position
		_orbit_yaw   += delta.x * 0.010
		_orbit_pitch  = clampf(_orbit_pitch - delta.y * 0.008, 0.15, 1.25)
		_update_camera()


func _update_camera() -> void:
	if _camera == null:
		return
	var x := ORBIT_RADIUS * cos(_orbit_pitch) * sin(_orbit_yaw)
	var y := ORBIT_RADIUS * sin(_orbit_pitch)
	var z := ORBIT_RADIUS * cos(_orbit_pitch) * cos(_orbit_yaw)
	_camera.global_position = ORBIT_TARGET + Vector3(x, y, z)
	_camera.look_at(ORBIT_TARGET, Vector3.UP)


func _go_back() -> void:
	GameState.save_game()
	get_tree().change_scene_to_file("res://scenes/cottage/tower.tscn")
