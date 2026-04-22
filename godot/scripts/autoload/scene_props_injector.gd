extends Node

## ScenePropsInjector — runtime visual polish pass.
## After each scene loads, populates empty MeshInstance3D nodes with procedural
## meshes (or GLB sub-scenes) and fills blank CollisionShape3D nodes with shapes
## sized to the geometry.  Textures from res://textures/3d/ are applied to room
## surfaces.  This keeps .tscn files lean while the game still looks good.

# ── Texture catalogue ────────────────────────────────────────────────────────

const _TEX := {
	"wood_floor":     "res://textures/3d/tex_wood_floor_warm.png",
	"wall_warm":      "res://textures/3d/tex_felt_wall_warm.png",
	"wall_sage":      "res://textures/3d/tex_felt_wall_sage.png",
	"wall_lav":       "res://textures/3d/tex_felt_wall_lavender.png",
	"ceiling":        "res://textures/3d/tex_ceiling_plaster.png",
	"rug":            "res://textures/3d/tex_rug_woven.png",
	"felt_green":     "res://textures/3d/tex_felt_ground_green.png",
	"yarn_bark":      "res://textures/3d/tex_yarn_bark.png",
	"cloud":          "res://textures/3d/tex_cloud_fluff.png",
	"sewing":         "res://textures/3d/tex_sewing_metal.png",
	"brick":          "res://textures/3d/tex_brick_exterior.png",
	"button":         "res://textures/3d/tex_button_surface.png",
	"curtain":        "res://textures/3d/tex_fabric_curtain.png",
	"chalkboard":     "res://textures/3d/tex_ui_chalkboard.png",
	# New zone textures
	"wall_moonlit":   "res://textures/3d/tex_moonlit_wall.png",
	"floor_moonlit":  "res://textures/3d/tex_moonlit_meadow_ground.png",
	"wall_cliffs":    "res://textures/3d/tex_threadfall_rock.png",
	"wall_wardrobe":  "res://textures/3d/tex_forgotten_wall_patchwork.png",
	"floor_wardrobe": "res://textures/3d/tex_forgotten_wardrobe_wood.png",
}

# Per-scene wall texture override
const _WALL_TEX := {
	"kitchen":      "wall_sage",
	"workshop":     "sewing",
	"garden":       "felt_green",
	"library":      "wall_lav",
	"guest_room":   "wall_warm",
	"attic":        "wall_warm",
	"tower":        "wall_warm",
	"living_room":  "wall_warm",
}

# Per-scene floor texture override
const _FLOOR_TEX := {
	"garden":   "felt_green",
	"tower":    "wood_floor",
}

# ── GLB catalogue ────────────────────────────────────────────────────────────

const _CHAR_GLB := {
	"PenelopeMesh":   "res://models/char_penelope.glb",
}

# Prop mesh-node-name → GLB file (matched after stripping "Mesh" suffix)
const _PROP_GLB := {
	"Armchair":       "res://models/prop_armchair.glb",
	"ArmchairMesh":   "res://models/prop_armchair.glb",
	"Sofa":           "res://models/prop_sofa.glb",
	"CoffeeTable":    "res://models/prop_coffee_table.glb",
	"Rug":            "res://models/prop_rug_round.glb",
	"Cushion":        "res://models/prop_cushion_pile.glb",
	"CushionPile":    "res://models/prop_cushion_pile.glb",
	"Teapot":         "res://models/prop_teapot.glb",
	"Lamp":           "res://models/prop_lamp_floor.glb",
	"FloorLamp":      "res://models/prop_lamp_floor.glb",
	"TableLamp":      "res://models/prop_lamp_table.glb",
	"Bookshelf":      "res://models/prop_bookshelf_small.glb",
	"BookshelfMesh":  "res://models/prop_bookshelf_small.glb",
	"YarnBasket":     "res://models/prop_yarn_basket.glb",
	"Plant":          "res://models/prop_plant_pot.glb",
	"PlantPot":       "res://models/prop_plant_pot.glb",
	"Loom":           "res://models/prop_loom.glb",
	"LoomMesh":       "res://models/prop_loom.glb",
	"Chalkboard":     "res://models/prop_chalkboard.glb",
	"Fireplace":      "res://models/prop_fireplace.glb",
	"FireplaceMesh":  "res://models/prop_fireplace.glb",
}

# World-map zone decorations
const _ZONE_GLB := {
	"felt_flats":         "res://models/zone_felt_tree.glb",
	"yarn_forest":        "res://models/zone_yarn_boulder.glb",
	"button_bog":         "res://models/zone_button_lily.glb",
	"cloud_peaks":        "res://models/zone_needle_spire.glb",
	"sewing_ruins":       "res://models/zone_needle_spire.glb",
	"moonlit_meadow":     "res://models/zone_felt_tree.glb",      # reuse until new model exists
	"threadfall_cliffs":  "res://models/zone_needle_spire.glb",
	"forgotten_wardrobe": "res://models/zone_yarn_boulder.glb",
}


# ── Cache ────────────────────────────────────────────────────────────────────

var _tex_cache: Dictionary = {}
var _scene_cache: Dictionary = {}


# ── Bootstrap ────────────────────────────────────────────────────────────────

func _ready() -> void:
	get_tree().node_added.connect(_on_node_added)
	# Also inject any scene already loaded (e.g. when autoload initializes after scene)
	call_deferred("_inject_current_scene")


func _inject_current_scene() -> void:
	var root := get_tree().root
	for child in root.get_children():
		if child != self and child.get_parent() == root and child is Node3D:
			_inject(child)


func _on_node_added(node: Node) -> void:
	# Only care about the scene root being inserted directly under /root
	if node.get_parent() != get_tree().root:
		return
	if node is Node3D:
		# call_deferred ensures all children are in the tree before we inject
		call_deferred("_inject", node)


# ── Main injection entry point ───────────────────────────────────────────────

func _inject(root: Node3D) -> void:
	var scene_id: String = root.scene_file_path.get_file().get_basename()

	_inject_environment(root)
	_inject_room_surfaces(root, scene_id)
	_inject_navigation(root)
	_inject_characters(root)
	_inject_player_mesh(root)
	_tune_room_lights(root)
	_inject_prop_lights(root)
	_fill_all_mesh_nodes(root, scene_id)
	_fill_all_collision_nodes(root)
	_inject_world_map_base(root)
	_tag_furniture_nodes(root)
	_restore_furniture_positions(root, scene_id)
	_inject_tutorial_overlay(root, scene_id)
	_inject_furniture_placer(root, scene_id)
	_inject_window_geometry(root, scene_id)
	_inject_window_shafts(root, scene_id)
	_inject_room_particles(root, scene_id)


# ── WorldEnvironment — warm cozy ambient so there's no black void ────────────

func _inject_environment(root: Node3D) -> void:
	var we: WorldEnvironment = root.get_node_or_null("WorldEnvironment") as WorldEnvironment
	if we == null:
		return
	if we.environment != null:
		return

	# Deep dusk sky — indigo zenith, amber horizon
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color        = Color(0.22, 0.18, 0.28, 1)   # deep indigo
	sky_mat.sky_horizon_color    = Color(0.75, 0.52, 0.32, 1)   # amber dusk
	sky_mat.ground_horizon_color = Color(0.68, 0.46, 0.28, 1)   # warm earth
	sky_mat.ground_bottom_color  = Color(0.18, 0.14, 0.12, 1)   # dark ground
	sky_mat.sun_angle_max        = 10.0
	sky_mat.sun_curve            = 0.15

	var sky := Sky.new()
	sky.sky_material = sky_mat

	var env := Environment.new()
	env.background_mode          = Environment.BG_SKY
	env.sky                      = sky

	# Warm candlelight ambient — raised so upper walls/corners never go black
	env.ambient_light_source     = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color      = Color(0.96, 0.90, 0.80, 1)
	env.ambient_light_energy     = 0.38

	# Reinhard tonemapping — softer shadow roll-off than ACES, preserves corners
	env.tonemap_mode             = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure         = 1.10
	env.tonemap_white            = 6.0

	# SSAO — subtle contact shadow, not cave-darkening
	env.ssao_enabled             = true
	env.ssao_radius              = 0.6
	env.ssao_intensity           = 0.9
	env.ssao_power               = 0.7
	env.ssao_detail              = 0.4
	env.ssao_horizon             = 0.06
	env.ssao_sharpness           = 0.85

	# SSIL — light bounce, kept gentle
	env.ssil_enabled             = true
	env.ssil_radius              = 2.5
	env.ssil_intensity           = 0.20
	env.ssil_sharpness           = 0.8

	# Soft bloom — only halos on actual bright lamp cores
	env.glow_enabled             = true
	env.glow_normalized          = true
	env.glow_intensity           = 0.5
	env.glow_bloom               = 0.10
	env.glow_hdr_threshold       = 1.2
	env.glow_hdr_scale           = 2.0
	env.glow_hdr_luminance_cap   = 10.0

	# Very light indoor haze — just enough for depth, not muddying
	env.fog_enabled              = true
	env.fog_density              = 0.002
	env.fog_light_color          = Color(0.90, 0.80, 0.65, 1)
	env.fog_light_energy         = 0.08

	# Color grade: natural, warm, not crushing shadows
	env.adjustment_enabled       = true
	env.adjustment_brightness    = 1.0
	env.adjustment_contrast      = 1.06
	env.adjustment_saturation    = 1.05

	we.environment = env


# ── Room surfaces (floor / walls / ceiling) ──────────────────────────────────

func _inject_room_surfaces(root: Node3D, scene_id: String) -> void:
	var room: Node3D = root.get_node_or_null("Room")
	if room == null:
		return

	var floor_tex: String = _FLOOR_TEX.get(scene_id, "wood_floor")
	var wall_tex: String  = _WALL_TEX.get(scene_id, "wall_warm")
	var ceil_tex: String  = "ceiling"

	# Garden has no ceiling — open air
	var has_ceiling: bool = scene_id != "garden"

	# ── Floor mesh — subdivided so vertex lighting is smooth ──
	var floor_mi: MeshInstance3D = room.get_node_or_null("Floor")
	if floor_mi and floor_mi.mesh == null:
		var m := PlaneMesh.new()
		m.size = Vector2(8.0, 8.0)
		m.subdivide_width  = 8
		m.subdivide_depth  = 8
		floor_mi.mesh = m
		floor_mi.material_override = _tex_mat(floor_tex)

	# ── Floor collision ── (two naming conventions used in scenes)
	var floor_col: CollisionShape3D = null
	if room.has_node("FloorBody/FloorCol"):
		floor_col = room.get_node("FloorBody/FloorCol")
	elif room.has_node("FloorCollision/FloorShape"):
		floor_col = room.get_node("FloorCollision/FloorShape")
	if floor_col and floor_col.shape == null:
		var s := BoxShape3D.new()
		s.size = Vector3(9.0, 0.2, 9.0)
		floor_col.shape = s

	# ── Guaranteed floor collision fallback ──
	if not room.has_node("_FloorFallback"):
		var fb := StaticBody3D.new()
		fb.name = "_FloorFallback"
		room.add_child(fb)
		fb.owner = room.owner
		var fc := CollisionShape3D.new()
		var fs := BoxShape3D.new()
		fs.size = Vector3(10.0, 0.2, 10.0)
		fc.shape = fs
		fb.add_child(fc)
		fb.position = Vector3(0.0, 0.0, 0.0)

	# ── Walls — PlaneMesh (single-face) for correct UV + best texture quality ──
	var wall_parent: Node3D = room.get_node_or_null("Walls") if room.has_node("Walls") else room
	# Wall data: node_name, offset_pos, rotation_y, uv_subdivide
	var wall_defs_surf: Array = [
		["BackWall",  Vector3( 0.0, 2.0, -4.0), 0.0],
		["LeftWall",  Vector3(-4.0, 2.0,  0.0), PI * 0.5],
		["RightWall", Vector3( 4.0, 2.0,  0.0), -PI * 0.5],
		["FrontWall", Vector3( 0.0, 2.0,  4.0), PI],
	]
	for wd: Array in wall_defs_surf:
		var wname: String = wd[0]
		var wpos: Vector3  = wd[1]
		var wyaw: float    = wd[2]
		var wall: MeshInstance3D = wall_parent.get_node_or_null(wname)
		if wall == null:
			wall = MeshInstance3D.new()
			wall.name = wname
			wall_parent.add_child(wall)
		if wall.mesh == null:
			var m := PlaneMesh.new()
			m.size = Vector2(8.0, 4.0)
			m.subdivide_width = 4
			m.subdivide_depth = 2
			m.orientation = PlaneMesh.FACE_Z
			wall.mesh = m
			wall.material_override = _tex_mat(wall_tex)
			wall.position = wpos
			wall.rotation.y = wyaw

	# ── Skirting board (baseboard) — warm dark wood strip at floor level ──
	if not room.has_node("_Baseboards"):
		var bb_root := Node3D.new()
		bb_root.name = "_Baseboards"
		room.add_child(bb_root)
		var board_mat := StandardMaterial3D.new()
		board_mat.albedo_color = Color(0.38, 0.26, 0.14)
		board_mat.roughness = 0.80
		board_mat.rim_enabled = true
		board_mat.rim = 0.15
		var board_defs: Array = [
			[Vector3( 0.0, 0.09, -3.98), Vector3(8.0, 0.18, 0.06)],
			[Vector3( 0.0, 0.09,  3.98), Vector3(8.0, 0.18, 0.06)],
			[Vector3(-3.98, 0.09, 0.0), Vector3(0.06, 0.18, 8.0)],
			[Vector3( 3.98, 0.09, 0.0), Vector3(0.06, 0.18, 8.0)],
		]
		for bd: Array in board_defs:
			var bmi := MeshInstance3D.new()
			var bm := BoxMesh.new(); bm.size = bd[1]
			bmi.mesh = bm
			bmi.material_override = board_mat
			bmi.position = bd[0]
			bb_root.add_child(bmi)

	# ── Crown molding — cream strip at ceiling/wall junction ──
	if has_ceiling and not room.has_node("_CrownMolding"):
		var cm_root := Node3D.new()
		cm_root.name = "_CrownMolding"
		room.add_child(cm_root)
		var mold_mat := StandardMaterial3D.new()
		mold_mat.albedo_color = Color(0.96, 0.93, 0.86)
		mold_mat.roughness = 0.72
		mold_mat.rim_enabled = true
		mold_mat.rim = 0.20
		var mold_defs: Array = [
			[Vector3( 0.0, 3.94, -3.94), Vector3(8.0, 0.12, 0.12)],
			[Vector3( 0.0, 3.94,  3.94), Vector3(8.0, 0.12, 0.12)],
			[Vector3(-3.94, 3.94, 0.0), Vector3(0.12, 0.12, 8.0)],
			[Vector3( 3.94, 3.94, 0.0), Vector3(0.12, 0.12, 8.0)],
		]
		for md: Array in mold_defs:
			var mmi := MeshInstance3D.new()
			var mm := BoxMesh.new(); mm.size = md[1]
			mmi.mesh = mm
			mmi.material_override = mold_mat
			mmi.position = md[0]
			cm_root.add_child(mmi)

	# ── Ceiling ──
	if has_ceiling:
		var ceil_mi: MeshInstance3D = room.get_node_or_null("Ceiling")
		if ceil_mi and ceil_mi.mesh == null:
			var m := PlaneMesh.new()
			m.size = Vector2(8.0, 8.0)
			m.subdivide_width = 4
			m.subdivide_depth = 4
			ceil_mi.mesh = m
			ceil_mi.material_override = _tex_mat(ceil_tex)
			ceil_mi.rotation.x = PI
		elif ceil_mi == null:
			# Auto-create ceiling if not in scene
			var new_ceil := MeshInstance3D.new()
			new_ceil.name = "Ceiling"
			room.add_child(new_ceil)
			var m := PlaneMesh.new()
			m.size = Vector2(8.0, 8.0)
			m.subdivide_width = 4
			m.subdivide_depth = 4
			new_ceil.mesh = m
			new_ceil.material_override = _tex_mat(ceil_tex)
			new_ceil.rotation.x = PI
			new_ceil.position.y = 4.0

	# ── Wall collision boxes (invisible StaticBodies so player can't walk out) ──
	if not room.has_node("_WallColliders"):
		var wc := Node3D.new()
		wc.name = "_WallColliders"
		room.add_child(wc)
		wc.owner = room.owner
		var wall_defs: Array = [
			# [position, box_size]
			[Vector3(0.0, 2.0, -4.15), Vector3(9.5, 4.5, 0.3)],   # back
			[Vector3(0.0, 2.0,  4.15), Vector3(9.5, 4.5, 0.3)],   # front
			[Vector3(-4.15, 2.0, 0.0), Vector3(0.3, 4.5, 9.5)],   # left
			[Vector3( 4.15, 2.0, 0.0), Vector3(0.3, 4.5, 9.5)],   # right
		]
		for wd: Array in wall_defs:
			var sb := StaticBody3D.new()
			sb.position = wd[0]
			wc.add_child(sb)
			var cs := CollisionShape3D.new()
			var box := BoxShape3D.new()
			box.size = wd[1]
			cs.shape = box
			sb.add_child(cs)


# ── Player & Penelope ────────────────────────────────────────────────────────

func _inject_characters(root: Node3D) -> void:
	# ── Player collision ──
	var player: Node = root.get_node_or_null("Player")
	if player:
		var pcol: CollisionShape3D = _find_descendant_collision(player)
		if pcol and pcol.shape == null:
			var s := CapsuleShape3D.new()
			s.radius = 0.30
			s.height = 1.75
			pcol.shape = s

	# ── Penelope NPC ──
	var penelope: Node = root.get_node_or_null("Penelope")
	if penelope == null:
		return

	# Give Penelope NPC the same procedural ChibiBody as the player
	const BODY_SCRIPT := "res://scripts/3d/penelope_body.gd"
	if not penelope.has_node("ChibiBody") and ResourceLoader.exists(BODY_SCRIPT):
		var body_node := Node3D.new()
		body_node.name = "ChibiBody"
		body_node.set_script(load(BODY_SCRIPT))
		penelope.add_child(body_node)

	# Hide the blank PenelopeMesh placeholder so it doesn't double up
	var pen_mesh: MeshInstance3D = penelope.get_node_or_null("PenelopeMesh")
	if pen_mesh:
		pen_mesh.visible = false

	# CharacterBody collision
	var pen_col: CollisionShape3D = penelope.get_node_or_null("PenelopeCollision")
	if pen_col and pen_col.shape == null:
		var s := CapsuleShape3D.new()
		s.radius = 0.28
		s.height = 1.55
		pen_col.shape = s

	# Interaction area
	var interact_col: CollisionShape3D = penelope.get_node_or_null("InteractionArea/InteractShape")
	if interact_col and interact_col.shape == null:
		var s := SphereShape3D.new()
		s.radius = 1.20
		interact_col.shape = s


# ── Visible player mesh ──────────────────────────────────────────────────────

func _inject_player_mesh(root: Node3D) -> void:
	## Attach the kawaii chibi PenelopeBody script to the Player node.
	var player: Node = root.get_node_or_null("Player")
	if player == null:
		return
	if player.has_node("ChibiBody"):
		return
	const BODY_SCRIPT := "res://scripts/3d/penelope_body.gd"
	if not ResourceLoader.exists(BODY_SCRIPT):
		return
	var body_node := Node3D.new()
	body_node.name = "ChibiBody"
	body_node.set_script(load(BODY_SCRIPT))
	player.add_child(body_node)


# ── Room light tuning — dim directional + warm ambient fill ──────────────────

func _tune_room_lights(root: Node3D) -> void:
	## Dim any existing DirectionalLight3D and add a soft warm ceiling fill.
	if root.get_node_or_null("Room") == null:
		return
	if root.has_node("_RoomLights"):
		return

	# Reduce any over-bright directional light baked into the scene.
	# Only touch it if it's blindingly bright (> 0.5); let designer values stand.
	# Find all DirectionalLight3D nodes anywhere in the scene (may be under Lighting group)
	var scene_id: String = root.scene_file_path.get_file().get_basename()
	var is_outdoor: bool = scene_id in ["garden", "world_map", "main_menu"]
	var dir_lights: Array = []
	_collect_nodes_of_type(root, dir_lights, "DirectionalLight3D")
	for dl_node in dir_lights:
		var dl := dl_node as DirectionalLight3D
		if is_outdoor:
			# Outdoor: keep shadows but soften them; clamp blinding energy
			if dl.light_energy > 1.0:
				dl.light_energy = 0.85
		else:
			# Indoor: directional shadows cast harsh diagonal slashes on floors.
			# Ambient + prop OmniLights handle illumination; kill hard shadows.
			dl.shadow_enabled = false
			if dl.light_energy > 0.5:
				dl.light_energy = 0.18
			dl.light_color = Color(1.0, 0.94, 0.84)

	var rl := Node3D.new()
	rl.name = "_RoomLights"
	root.add_child(rl)

	# ── Ceiling fill — warm wash downward from centre, reaches all walls ──
	var fill := OmniLight3D.new()
	fill.name = "AmbientFill"
	fill.light_color = Color(1.0, 0.90, 0.72)
	fill.light_energy = 0.28
	fill.omni_range = 12.0
	fill.omni_attenuation = 1.8
	fill.shadow_enabled = false
	fill.position = Vector3(0.0, 3.8, 0.0)
	rl.add_child(fill)

	# ── Warm floor bounce — simulates candlelight bouncing off floor ──
	var bounce := OmniLight3D.new()
	bounce.name = "FloorBounce"
	bounce.light_color = Color(1.0, 0.80, 0.48)
	bounce.light_energy = 0.12
	bounce.omni_range = 5.5
	bounce.omni_attenuation = 2.2
	bounce.shadow_enabled = false
	bounce.position = Vector3(0.0, 0.15, 0.0)
	rl.add_child(bounce)

	# ── Upper wall fills — washes top half of all 4 walls, banishes black ceiling corners ──
	var upper_pos: Array = [
		Vector3( 0.0,  3.5, -3.5),  # back wall top
		Vector3( 0.0,  3.5,  3.5),  # front wall top
		Vector3(-3.5,  3.5,  0.0),  # left wall top
		Vector3( 3.5,  3.5,  0.0),  # right wall top
	]
	for ui: int in range(4):
		var uw := OmniLight3D.new()
		uw.name = "UpperWallFill%d" % ui
		uw.light_color  = Color(1.0, 0.90, 0.75)
		uw.light_energy = 0.18
		uw.omni_range   = 5.5
		uw.omni_attenuation = 1.8
		uw.shadow_enabled = false
		uw.position = upper_pos[ui]
		rl.add_child(uw)

	# ── Corner accent lights — 4 corners so all walls get some fill ──
	var corner_cols: Array = [
		Color(1.0, 0.85, 0.60),   # warm amber  back-left
		Color(0.90, 0.82, 1.00),  # cool lavender back-right
		Color(1.0, 0.88, 0.70),   # soft gold front-left
		Color(0.95, 0.85, 0.90),  # rosy cream front-right
	]
	var corner_pos: Array = [
		Vector3(-3.2, 2.0, -3.2),
		Vector3( 3.2, 2.0, -3.2),
		Vector3(-3.2, 2.0,  3.2),
		Vector3( 3.2, 2.0,  3.2),
	]
	for ci: int in range(4):
		var ca := OmniLight3D.new()
		ca.name = "CornerAccent%d" % ci
		ca.light_color  = corner_cols[ci]
		ca.light_energy = 0.22
		ca.omni_range   = 6.0
		ca.omni_attenuation = 1.8
		ca.shadow_enabled = false
		ca.position = corner_pos[ci]
		rl.add_child(ca)

	# ── Side wall fill — strong enough to light door frames and side columns ──
	var side_cols: Array = [Color(1.0, 0.88, 0.72), Color(1.0, 0.88, 0.72)]
	var side_pos: Array  = [Vector3(-3.6, 2.0, 0.0), Vector3(3.6, 2.0, 0.0)]
	for si: int in range(2):
		var sl := OmniLight3D.new()
		sl.name = "SideWallFill%d" % si
		sl.light_color  = side_cols[si]
		sl.light_energy = 0.28
		sl.omni_range   = 7.0
		sl.omni_attenuation = 1.8
		sl.shadow_enabled = false
		sl.position = side_pos[si]
		rl.add_child(sl)


# ── Prop-driven point lights — lamps, fireplace, cozy meter ──────────────────

func _inject_prop_lights(root: Node3D) -> void:
	## Walk the scene tree and add OmniLight3D to recognized lamp/fire props.
	if root.get_node_or_null("Room") == null:
		return
	_walk_prop_lights(root)


func _walk_prop_lights(node: Node) -> void:
	var nname: String = node.name
	if node is Node3D and not (node as Node3D).has_node("_PropLight"):
		var n3d := node as Node3D
		if nname in ["FloorLamp", "Lamp"]:
			_add_prop_light(n3d, Color(1.0, 0.82, 0.50), 2.5, 3.5, true)
		elif nname == "TableLamp":
			_add_prop_light(n3d, Color(1.0, 0.85, 0.55), 1.8, 2.5, false)
		elif "Fireplace" in nname and not node is MeshInstance3D:
			_add_fireplace_light(n3d)
		elif "CozyMeter" in nname:
			_add_prop_light(n3d, Color(0.55, 0.75, 1.0), 0.8, 2.0, false)
	for child in node.get_children():
		_walk_prop_lights(child)


func _add_prop_light(parent: Node3D, col: Color, energy: float,
		range_m: float, cast_shadow: bool) -> void:
	var light := OmniLight3D.new()
	light.name = "_PropLight"
	light.light_color = col
	light.light_energy = energy
	light.omni_range = range_m
	light.omni_attenuation = 1.5
	light.shadow_enabled = cast_shadow
	light.position = Vector3(0.0, 1.2, 0.0)
	parent.add_child(light)


func _add_fireplace_light(parent: Node3D) -> void:
	# Main warm orange flame — cozy, not blinding
	var light := OmniLight3D.new()
	light.name = "_PropLight"
	light.light_color = Color(1.0, 0.55, 0.18)
	light.light_energy = 0.55
	light.omni_range = 4.5
	light.omni_attenuation = 1.8
	light.shadow_enabled = true
	light.position = Vector3(0.0, 0.65, 0.18)
	parent.add_child(light)

	# Warm accent core — just a hint of heat, stays small
	var core := OmniLight3D.new()
	core.name = "_FireCore"
	core.light_color = Color(1.0, 0.82, 0.45)
	core.light_energy = 0.22
	core.omni_range = 1.5
	core.omni_attenuation = 2.5
	core.shadow_enabled = false
	core.position = Vector3(0.0, 0.52, 0.14)
	parent.add_child(core)

	# Subtle cozy flicker — atmospheric not blinding
	var tw := parent.create_tween().set_loops()
	tw.tween_property(light, "light_energy", 0.48, 0.14).set_trans(Tween.TRANS_SINE)
	tw.tween_property(light, "light_energy", 0.62, 0.09)
	tw.tween_property(light, "light_energy", 0.52, 0.18).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(light, "light_energy", 0.58, 0.08)
	tw.tween_property(light, "light_energy", 0.46, 0.16)
	tw.tween_property(light, "light_energy", 0.55, 0.10)
	var tw2 := parent.create_tween().set_loops()
	tw2.tween_property(core, "light_energy", 0.16, 0.16).set_trans(Tween.TRANS_SINE)
	tw2.tween_property(core, "light_energy", 0.28, 0.11)
	tw2.tween_property(core, "light_energy", 0.20, 0.20)
	tw2.tween_property(core, "light_energy", 0.25, 0.10)


# ── Generic mesh-node population ─────────────────────────────────────────────

func _build_doorframe(mi: MeshInstance3D) -> void:
	## Replace blank door MeshInstance with a framed doorway archway.
	## The opening is empty (walkable). Frame has posts + lintel + arch cap.
	var door_w  := 0.90
	var door_h  := 2.10
	var depth   := 0.14
	var post_w  := 0.11

	# Dark wood frame material
	var frame_mat := StandardMaterial3D.new()
	frame_mat.albedo_color = Color(0.38, 0.25, 0.14)
	frame_mat.roughness    = 0.82

	# Door panel (warm wood, slightly recessed)
	var panel_m := BoxMesh.new()
	panel_m.size = Vector3(door_w - post_w * 2.0, door_h - 0.12, 0.06)
	mi.mesh = panel_m
	mi.material_override = _tex_mat("wood_floor")
	mi.position.z = -0.02

	var parent := mi.get_parent()
	if parent == null or parent.has_node("_DoorFrameL"):
		return

	# Left post
	var lp := MeshInstance3D.new(); lp.name = "_DoorFrameL"
	var lpm := BoxMesh.new(); lpm.size = Vector3(post_w, door_h, depth)
	lp.mesh = lpm; lp.material_override = frame_mat
	lp.position = Vector3(-(door_w * 0.5 - post_w * 0.3), 0.0, 0.0)
	parent.add_child(lp)

	# Right post
	var rp := MeshInstance3D.new(); rp.name = "_DoorFrameR"
	rp.mesh = lpm; rp.material_override = frame_mat
	rp.position = Vector3(door_w * 0.5 - post_w * 0.3, 0.0, 0.0)
	parent.add_child(rp)

	# Lintel (top beam)
	var lt := MeshInstance3D.new(); lt.name = "_DoorFrameTop"
	var ltm := BoxMesh.new(); ltm.size = Vector3(door_w + post_w, 0.12, depth)
	lt.mesh = ltm; lt.material_override = frame_mat
	lt.position = Vector3(0.0, door_h * 0.5 + 0.04, 0.0)
	parent.add_child(lt)

	# Arch cap (semi-circle suggestion using flattened cylinder)
	var arch := MeshInstance3D.new(); arch.name = "_DoorFrameArch"
	var arch_mesh := CylinderMesh.new()
	arch_mesh.top_radius = (door_w - post_w * 2.0) * 0.5 + 0.02
	arch_mesh.bottom_radius = arch_mesh.top_radius
	arch_mesh.height = 0.10
	arch_mesh.rings = 1
	arch.mesh = arch_mesh; arch.material_override = frame_mat
	arch.rotation.x = PI * 0.5
	arch.position = Vector3(0.0, door_h * 0.5 + 0.10, 0.0)
	parent.add_child(arch)

	# Warm glow above the doorway
	var glow := OmniLight3D.new(); glow.name = "_DoorGlow"
	glow.light_color   = Color(1.0, 0.85, 0.55)
	glow.light_energy  = 0.40
	glow.omni_range    = 1.8
	glow.position = Vector3(0.0, door_h * 0.5 + 0.15, 0.0)
	parent.add_child(glow)

	# Interaction prompt label above door
	var lbl := Label3D.new(); lbl.name = "_DoorLabel"
	lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lbl.font_size  = 18
	lbl.modulate   = Color(0.95, 0.88, 0.65, 0.85)
	lbl.position = Vector3(0.0, door_h * 0.5 + 0.35, 0.0)
	# Text set by interactable.gd's interact_label at runtime
	parent.add_child(lbl)


func _fill_all_mesh_nodes(root: Node3D, scene_id: String) -> void:
	# Recursively walk every MeshInstance3D; skip ones already filled above
	_walk_mesh_nodes(root, scene_id)


func _walk_mesh_nodes(node: Node, scene_id: String) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh == null and mi.get_child_count() == 0:
			_assign_mesh(mi, scene_id)

	for child in node.get_children():
		_walk_mesh_nodes(child, scene_id)


func _assign_mesh(mi: MeshInstance3D, scene_id: String) -> void:
	var nname: String = mi.name

	# ── Penelope handled separately ──
	if nname == "PenelopeMesh":
		return

	# ── Room surfaces — already handled, skip ──
	if nname in ["Floor", "BackWall", "LeftWall", "RightWall", "Ceiling"]:
		return

	# ── GLB props ──
	for key in _PROP_GLB.keys():
		if nname == key or nname == key + "Mesh":
			var path: String = _PROP_GLB[key]
			if _try_attach_glb(mi, path):
				return

	# ── Doors — proper door frame (posts + lintel + recessed panel) ──
	if "Door" in nname and "Frame" not in nname:
		_build_doorframe(mi)
		return

	# ── Expedition / mission board — try GLB, then chalkboard-textured box ──
	if "Board" in nname:
		if _try_attach_glb(mi, "res://models/prop_chalkboard.glb"):
			return
		var m := BoxMesh.new()
		m.size = Vector3(1.2, 0.8, 0.06)
		mi.mesh = m
		mi.material_override = _tex_mat("chalkboard")
		return

	# ── Kitchen counter / cabinet / workbench ──
	if nname in ["Counter", "CabinetUpper", "CabinetLower", "Stove", "Sink",
			"WorkbenchMesh", "Workbench"]:
		var m := BoxMesh.new()
		if "Cabinet" in nname:
			m.size = Vector3(1.6, 0.7, 0.5)
		elif "Workbench" in nname:
			m.size = Vector3(2.2, 0.85, 0.7)
		else:
			m.size = Vector3(1.8, 0.9, 0.6)
		mi.mesh = m
		mi.material_override = _tex_mat("sewing")
		return

	# ── Fireplace ──
	if "Fireplace" in nname:
		var m := BoxMesh.new()
		m.size = Vector3(1.2, 1.2, 0.5)
		mi.mesh = m
		mi.material_override = _tex_mat("brick")
		return

	# ── Rug — flat oval, not a box ──
	if "Rug" in nname:
		var m := CylinderMesh.new()
		m.top_radius    = 0.90
		m.bottom_radius = 0.90
		m.height        = 0.018
		m.radial_segments = 24
		m.rings = 1
		mi.mesh = m
		mi.material_override = _tex_mat("rug")
		mi.position.y = 0.009
		return

	# ── Plant — pot cylinder + leafy sphere crown ──
	if "Plant" in nname:
		var parent_node := mi.get_parent()
		if parent_node != null and not parent_node.has_node("_PlantPot"):
			var pot_mi := MeshInstance3D.new(); pot_mi.name = "_PlantPot"
			var pot_m := CylinderMesh.new()
			pot_m.top_radius = 0.12; pot_m.bottom_radius = 0.09; pot_m.height = 0.22
			pot_mi.mesh = pot_m
			var pot_mat := StandardMaterial3D.new()
			pot_mat.albedo_color = Color(0.72, 0.48, 0.32); pot_mat.roughness = 0.88
			pot_mi.material_override = pot_mat
			pot_mi.position.y = 0.11
			parent_node.add_child(pot_mi)
			var leaf_mi := MeshInstance3D.new(); leaf_mi.name = "_PlantLeaves"
			var leaf_m := SphereMesh.new()
			leaf_m.radius = 0.22; leaf_m.height = 0.30
			leaf_mi.mesh = leaf_m
			var leaf_mat := StandardMaterial3D.new()
			leaf_mat.albedo_color = Color(0.35, 0.72, 0.38); leaf_mat.roughness = 0.85
			leaf_mat.rim_enabled = true; leaf_mat.rim = 0.20
			leaf_mi.material_override = leaf_mat
			leaf_mi.position.y = 0.42
			leaf_mi.scale = Vector3(1.0, 0.85, 1.0)
			parent_node.add_child(leaf_mi)
		# Give the original MeshInstance3D a tiny invisible mesh so it's not flagged again
		var stub := SphereMesh.new(); stub.radius = 0.001
		mi.mesh = stub
		mi.visible = false
		return

	# ── Telescope ──
	if "Telescope" in nname:
		var m := CylinderMesh.new()
		m.top_radius = 0.1
		m.bottom_radius = 0.15
		m.height = 1.2
		mi.mesh = m
		mi.material_override = _color_mat(Color(0.5, 0.45, 0.3))
		return

	# ── Cozy meter liquid ──
	if "Liquid" in nname:
		var m := CylinderMesh.new()
		m.top_radius = 1.0
		m.bottom_radius = 1.0
		m.height = 1.0
		mi.mesh = m
		mi.material_override = _color_mat(Color(0.4, 0.7, 1.0, 0.8))
		return

	# ── World map diorama base ──
	if nname == "DioramaBase":
		var m := CylinderMesh.new()
		m.top_radius = 6.0
		m.bottom_radius = 6.5
		m.height = 0.3
		mi.mesh = m
		mi.material_override = _tex_mat("felt_green")
		return

	# ── Named fallback shapes with distinct pastel colors per prop ──
	var prop_colors: Dictionary = {
		"Armchair": Color(0.90, 0.72, 0.64),    # terracotta rose
		"Sofa":     Color(0.78, 0.82, 0.92),    # dusty blue
		"CoffeeTable": Color(0.80, 0.65, 0.50), # warm wood
		"Rug":      Color(0.94, 0.78, 0.85),    # pink
		"Cushion":  Color(0.88, 0.82, 0.96),    # lavender
		"Teapot":   Color(0.70, 0.88, 0.80),    # sage green
		"Lamp":     Color(0.98, 0.93, 0.72),    # warm yellow
		"Bookshelf": Color(0.72, 0.58, 0.44),   # book-brown
		"YarnBasket": Color(0.94, 0.78, 0.82),  # yarn pink
		"Plant":    Color(0.68, 0.88, 0.68),    # green
		"Loom":     Color(0.80, 0.70, 0.58),    # wood
		"Chalkboard": Color(0.38, 0.56, 0.50),  # teal
		"Bed":      Color(0.92, 0.82, 0.92),    # lilac
		"Desk":     Color(0.76, 0.64, 0.52),    # pine
		"Shelf":    Color(0.74, 0.62, 0.50),    # shelf brown
	}
	var prop_color := Color(0.82, 0.76, 0.70)  # default warm grey
	for k: String in prop_colors.keys():
		if k in nname:
			prop_color = prop_colors[k]
			break
	var m := BoxMesh.new()
	m.size = Vector3(0.7, 0.7, 0.7)
	mi.mesh = m
	mi.material_override = _color_mat(prop_color)


# ── Generic collision-shape population ───────────────────────────────────────

func _fill_all_collision_nodes(root: Node3D) -> void:
	_walk_collision_nodes(root)


func _walk_collision_nodes(node: Node) -> void:
	if node is CollisionShape3D:
		var col := node as CollisionShape3D
		if col.shape == null:
			_assign_shape(col)

	for child in node.get_children():
		_walk_collision_nodes(child)


func _assign_shape(col: CollisionShape3D) -> void:
	var parent: Node = col.get_parent()
	var parent_name: String = parent.name if parent else ""

	# Doors
	if "Door" in parent_name:
		var s := BoxShape3D.new()
		s.size = Vector3(0.9, 2.1, 0.2)
		col.shape = s
		return

	# Counter / cabinet / workbench
	if "Counter" in parent_name or "Cabinet" in parent_name or "Workbench" in parent_name:
		var s := BoxShape3D.new()
		s.size = Vector3(1.85, 0.95, 0.65)
		col.shape = s
		return

	# Expedition / mission board
	if "Board" in parent_name:
		var s := BoxShape3D.new()
		s.size = Vector3(1.25, 0.85, 0.12)
		col.shape = s
		return

	# Armchair / sofa / furniture
	if parent_name in ["Armchair", "ArmchairBody", "Sofa", "SofaBody"]:
		var s := BoxShape3D.new()
		s.size = Vector3(1.0, 1.0, 0.9)
		col.shape = s
		return

	# Loom
	if "Loom" in parent_name:
		var s := BoxShape3D.new()
		s.size = Vector3(1.2, 1.4, 0.6)
		col.shape = s
		return

	# Fireplace
	if "Fireplace" in parent_name:
		var s := BoxShape3D.new()
		s.size = Vector3(1.25, 1.25, 0.55)
		col.shape = s
		return

	# Default: small box
	var s := BoxShape3D.new()
	s.size = Vector3(0.75, 0.75, 0.75)
	col.shape = s


# ── Navigation mesh — flat 7.6×7.6 walkable quad for each room ───────────────

func _inject_navigation(root: Node3D) -> void:
	## Inject a NavigationRegion3D with a hand-crafted flat nav polygon.
	## This gives NavigationAgent3D stuffies a valid path map without baking.
	if root.get_node_or_null("Room") == null:
		return   # Only room scenes get nav
	if root.has_node("_NavRegion"):
		return   # Already injected
	# Build a simple convex polygon for the walkable floor area (±3.8 m square).
	var nav_mesh := NavigationMesh.new()
	var verts := PackedVector3Array([
		Vector3(-3.8, 0.12, -3.8),
		Vector3( 3.8, 0.12, -3.8),
		Vector3( 3.8, 0.12,  3.8),
		Vector3(-3.8, 0.12,  3.8),
	])
	nav_mesh.set_vertices(verts)
	nav_mesh.add_polygon(PackedInt32Array([0, 1, 2, 3]))
	# Agent geometry settings must match stuffie capsule
	nav_mesh.agent_height = 0.60
	nav_mesh.agent_radius = 0.22
	nav_mesh.agent_max_climb = 0.30
	nav_mesh.agent_max_slope = 45.0
	var nav_region := NavigationRegion3D.new()
	nav_region.name = "_NavRegion"
	nav_region.navigation_mesh = nav_mesh
	root.add_child(nav_region)


# ── World-map diorama base ────────────────────────────────────────────────────

func _inject_world_map_base(root: Node3D) -> void:
	var scene_id: String = root.scene_file_path.get_file().get_basename()
	if scene_id != "world_map":
		return

	var base: MeshInstance3D = root.get_node_or_null("DioramaBase")
	if base and base.mesh == null and base.get_child_count() == 0:
		# Use the generated world map GLB if present
		if not _try_attach_glb(base, "res://models/world_map_base.glb"):
			var m := CylinderMesh.new()
			m.top_radius = 6.0
			m.bottom_radius = 6.5
			m.height = 0.3
			base.mesh = m
			base.material_override = _tex_mat("felt_green")


# ── Helpers ───────────────────────────────────────────────────────────────────

func _try_attach_glb(mi: MeshInstance3D, glb_path: String) -> bool:
	if not ResourceLoader.exists(glb_path):
		return false
	if not glb_path in _scene_cache:
		_scene_cache[glb_path] = load(glb_path)
	var packed: PackedScene = _scene_cache[glb_path]
	if packed == null:
		return false
	var inst: Node3D = packed.instantiate()
	mi.add_child(inst)
	return true


func _attach_glb_or_capsule(mi: MeshInstance3D, glb_path: String,
		fallback_color: Color, cap_radius: float, cap_height: float) -> void:
	if not _try_attach_glb(mi, glb_path):
		var m := CapsuleMesh.new()
		m.radius = cap_radius
		m.height = cap_height
		mi.mesh = m
		mi.material_override = _color_mat(fallback_color)


## UV tiling per texture key — tuned so 1024×1024 textures look sharp at room scale.
## Floor (8×8 m plane): 4 tiles → each tile = 2 m of floor = realistic plank width.
## Walls (8×4 m box): 2 horizontal × 1 vertical → large fabric panels.
const _UV_SCALE := {
	"wood_floor":  Vector3(4.0, 4.0, 1.0),
	"felt_green":  Vector3(4.0, 4.0, 1.0),
	"rug":         Vector3(1.0, 1.0, 1.0),   # single centred tile for the rug
	"wall_warm":   Vector3(2.0, 1.5, 1.0),
	"wall_sage":   Vector3(2.0, 1.5, 1.0),
	"wall_lav":    Vector3(2.0, 1.5, 1.0),
	"wall_moonlit":Vector3(2.0, 1.5, 1.0),
	"wall_wardrobe":Vector3(2.0, 1.5, 1.0),
	"wall_cliffs": Vector3(2.0, 1.5, 1.0),
	"ceiling":     Vector3(3.0, 3.0, 1.0),
	"brick":       Vector3(3.0, 2.0, 1.0),
	"curtain":     Vector3(1.5, 1.0, 1.0),
	"sewing":      Vector3(3.0, 2.0, 1.0),
	"button":      Vector3(3.0, 3.0, 1.0),
	"yarn_bark":   Vector3(2.0, 2.0, 1.0),
	"cloud":       Vector3(2.5, 2.5, 1.0),
	"chalkboard":  Vector3(1.0, 1.0, 1.0),
}

func _tex_mat(tex_key: String) -> StandardMaterial3D:
	if tex_key in _tex_cache:
		return _tex_cache[tex_key]
	var mat := StandardMaterial3D.new()
	mat.roughness = 0.86
	mat.metallic  = 0.02
	mat.rim_enabled = true
	mat.rim        = 0.20
	mat.rim_tint   = 0.55
	# Per-texture tiling — default 3×2 for anything not listed
	mat.uv1_scale = _UV_SCALE.get(tex_key, Vector3(3.0, 2.0, 1.0))
	var tex_path: String = _TEX.get(tex_key, "")
	if tex_path != "" and ResourceLoader.exists(tex_path):
		var tex: Texture2D = load(tex_path)
		mat.albedo_texture = tex
		# Enable trilinear filtering + anisotropic x16 for crisp detail at oblique angles
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_tex_cache[tex_key] = mat
	return mat


func _color_mat(col: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness = 0.85
	mat.rim_enabled = true
	mat.rim = 0.20
	mat.rim_tint = 0.5
	return mat


## Restore saved furniture positions from GameState after scene builds.
func _restore_furniture_positions(root: Node3D, scene_id: String) -> void:
	_walk_restore_furniture(root, scene_id)


func _walk_restore_furniture(node: Node, scene_id: String) -> void:
	if node.is_in_group("furniture") and node is Node3D:
		var saved := GameState.get_furniture_position(scene_id, node.name, Vector3.INF)
		if saved != Vector3.INF:
			(node as Node3D).global_position = saved
	for child in node.get_children():
		_walk_restore_furniture(child, scene_id)


## Tag moveable furniture props with the "furniture" group (on their StaticBody3D).
func _tag_furniture_nodes(root: Node3D) -> void:
	const FURNITURE_NAMES := ["Armchair", "Sofa", "CoffeeTable", "Rug", "Cushion",
		"FloorLamp", "Lamp", "TableLamp", "Bookshelf", "YarnBasket", "Plant",
		"PlantPot", "Loom", "Chalkboard", "Bed", "Desk", "Shelf", "Teapot"]
	_walk_tag_furniture(root, FURNITURE_NAMES)


func _walk_tag_furniture(node: Node, names: Array) -> void:
	if node is StaticBody3D or node is RigidBody3D:
		var nname: String = node.name
		for fname: String in names:
			if fname in nname and not node.is_in_group("furniture"):
				node.add_to_group("furniture")
				break
	for child in node.get_children():
		_walk_tag_furniture(child, names)


## Inject tutorial overlay into room scenes (first-play only).
func _inject_tutorial_overlay(root: Node3D, scene_id: String) -> void:
	const ROOM_SCENES := ["living_room", "kitchen", "garden", "workshop",
		"library", "guest_room", "attic", "tower"]
	if scene_id not in ROOM_SCENES:
		return
	if root.has_node("TutorialOverlay"):
		return
	const TSCN := "res://scenes/ui/tutorial_overlay.tscn"
	if not ResourceLoader.exists(TSCN):
		return
	var packed: PackedScene = load(TSCN)
	if packed == null:
		return
	var overlay := packed.instantiate()
	root.add_child(overlay)


## Inject furniture placer CanvasLayer into room scenes.
func _inject_furniture_placer(root: Node3D, scene_id: String) -> void:
	const ROOM_SCENES := ["living_room", "kitchen", "garden", "workshop",
		"library", "guest_room", "attic", "tower"]
	if scene_id not in ROOM_SCENES:
		return
	if root.has_node("FurniturePlacer"):
		return
	const SCRIPT := "res://scripts/ui/furniture_placer.gd"
	if not ResourceLoader.exists(SCRIPT):
		return
	var placer := CanvasLayer.new()
	placer.name = "FurniturePlacer"
	placer.set_script(load(SCRIPT))
	root.add_child(placer)
	# Deferred setup so scene_id is available
	placer.call_deferred("setup", scene_id)


func _find_descendant_collision(node: Node) -> CollisionShape3D:
	for child in node.get_children():
		if child is CollisionShape3D:
			return child
	return null


# ── Window geometry — frame + curtains so the light shaft has a source ───────

func _inject_window_geometry(root: Node3D, scene_id: String) -> void:
	## Place a window opening + curtain panels on the right wall of each room.
	## The window is a bright warm rectangle (simulates daylight); curtains flank it.
	const ROOM_SCENES := ["living_room", "kitchen", "workshop", "library",
		"guest_room", "attic", "tower"]
	if scene_id not in ROOM_SCENES:
		return
	if root.has_node("_WindowGeometry"):
		return

	var wg := Node3D.new()
	wg.name = "_WindowGeometry"
	root.add_child(wg)

	# ── Window opening — bright warm rect set slightly proud of the right wall ──
	var win_glow := MeshInstance3D.new()
	win_glow.name = "WindowGlow"
	var win_mesh := PlaneMesh.new()
	win_mesh.size = Vector2(1.1, 1.1)     # window pane
	win_mesh.orientation = PlaneMesh.FACE_Z
	win_glow.mesh = win_mesh
	var win_mat := StandardMaterial3D.new()
	# Sky colour varies per room — daytime vs dusk vs night
	var sky_colours: Dictionary = {
		"living_room": Color(0.95, 0.88, 0.65, 0.9),
		"kitchen":     Color(0.80, 0.92, 0.80, 0.9),
		"workshop":    Color(0.92, 0.88, 0.72, 0.9),
		"library":     Color(0.75, 0.80, 0.98, 0.9),
		"guest_room":  Color(0.95, 0.82, 0.88, 0.9),
		"attic":       Color(0.98, 0.90, 0.60, 0.9),
		"tower":       Color(0.68, 0.62, 0.95, 0.9),
	}
	win_mat.albedo_color   = sky_colours.get(scene_id, Color(0.90, 0.90, 0.80, 0.9))
	win_mat.emission_enabled = true
	win_mat.emission        = win_mat.albedo_color * 0.8
	win_mat.emission_energy_multiplier = 1.5
	win_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	win_mat.transparency    = BaseMaterial3D.TRANSPARENCY_ALPHA
	win_glow.material_override = win_mat
	win_glow.position = Vector3(3.95, 2.4, -1.5)   # right wall, mid-height, toward back
	win_glow.rotation.y = -PI * 0.5                 # face into room
	wg.add_child(win_glow)

	# ── Window frame — thin dark wood surround ──
	var frame_mat := StandardMaterial3D.new()
	frame_mat.albedo_color = Color(0.28, 0.18, 0.10)
	frame_mat.roughness    = 0.82
	# Horizontal bars
	for fi: int in range(2):
		var bar := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.06, 1.28, 0.06)
		bar.mesh = bm
		bar.material_override = frame_mat
		bar.position = Vector3(3.92, 2.4, -1.5 + (fi * 1.22 - 0.61))
		wg.add_child(bar)
	# Vertical bars
	for fi: int in range(2):
		var bar := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(0.06, 0.06, 1.22)
		bar.mesh = bm
		bar.material_override = frame_mat
		bar.position = Vector3(3.92, 2.4 + (fi * 1.16 - 0.58), -1.5)
		wg.add_child(bar)

	# ── Curtain panels — two draped fabric panels flanking the window ──
	var curtain_col := Color(0.85, 0.70, 0.55, 0.88)  # warm linen default
	var curtain_colours: Dictionary = {
		"living_room": Color(0.82, 0.68, 0.48, 0.88),  # warm amber
		"kitchen":     Color(0.78, 0.88, 0.70, 0.88),  # sage green
		"workshop":    Color(0.72, 0.60, 0.48, 0.88),  # earthy brown
		"library":     Color(0.62, 0.60, 0.80, 0.88),  # dusty purple
		"guest_room":  Color(0.88, 0.72, 0.76, 0.88),  # dusty rose
		"attic":       Color(0.78, 0.72, 0.58, 0.88),  # sepia
		"tower":       Color(0.55, 0.48, 0.72, 0.88),  # deep purple
	}
	curtain_col = curtain_colours.get(scene_id, curtain_col)

	var c_mat := StandardMaterial3D.new()
	c_mat.albedo_color = curtain_col
	c_mat.roughness    = 0.88
	c_mat.rim_enabled  = true
	c_mat.rim          = 0.25
	c_mat.rim_tint     = 0.4
	c_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if ResourceLoader.exists(_TEX["curtain"]):
		c_mat.albedo_texture = load(_TEX["curtain"])
		c_mat.uv1_scale      = Vector3(1.0, 1.8, 1.0)

	# Left curtain panel
	var cl := MeshInstance3D.new()
	var clm := BoxMesh.new()
	clm.size = Vector3(0.06, 1.60, 0.45)
	cl.mesh  = clm
	cl.material_override = c_mat
	cl.position = Vector3(3.90, 2.55, -1.5 - 0.78)  # left of window
	wg.add_child(cl)

	# Right curtain panel
	var cr := MeshInstance3D.new()
	var crm := BoxMesh.new()
	crm.size = Vector3(0.06, 1.60, 0.45)
	cr.mesh  = crm
	cr.material_override = c_mat
	cr.position = Vector3(3.90, 2.55, -1.5 + 0.78)  # right of window
	wg.add_child(cr)

	# Curtain rod
	var rod := MeshInstance3D.new()
	var rm := CylinderMesh.new()
	rm.top_radius    = 0.025
	rm.bottom_radius = 0.025
	rm.height        = 1.80
	rm.rings         = 1
	rod.mesh = rm
	var rod_mat := StandardMaterial3D.new()
	rod_mat.albedo_color = Color(0.55, 0.42, 0.28)
	rod_mat.roughness    = 0.60
	rod_mat.metallic     = 0.3
	rod.material_override = rod_mat
	rod.position = Vector3(3.92, 3.28, -1.5)
	rod.rotation.x = PI * 0.5        # horizontal rod along Z
	wg.add_child(rod)


# ── Window light shafts — Hozy-style diagonal light pools ────────────────────

func _inject_window_shafts(root: Node3D, scene_id: String) -> void:
	## Add 1–2 SpotLight3D per room that simulate daylight coming through a window.
	## The pool of light on the floor and subtle fog scatter give the Hozy atmosphere.
	const ROOM_SCENES := ["living_room", "kitchen", "workshop", "library",
		"guest_room", "attic", "tower"]
	if scene_id not in ROOM_SCENES:
		return
	if root.has_node("_WindowShafts"):
		return

	var ws := Node3D.new()
	ws.name = "_WindowShafts"
	root.add_child(ws)

	# Per-room shaft colour and secondary shaft flag
	# Format: [primary_colour, secondary_colour_or_null, angle_deg, energy]
	var shaft_cfg: Dictionary = {
		"living_room":  [Color(1.00, 0.88, 0.62), Color(1.00, 0.80, 0.50), 28.0, 1.6],
		"kitchen":      [Color(0.85, 0.95, 0.80), null,                     24.0, 1.4],
		"workshop":     [Color(1.00, 0.90, 0.70), null,                     22.0, 1.2],
		"library":      [Color(0.82, 0.85, 1.00), null,                     20.0, 1.0],
		"guest_room":   [Color(1.00, 0.85, 0.90), null,                     26.0, 1.1],
		"attic":        [Color(1.00, 0.92, 0.65), null,                     18.0, 1.3],
		"tower":        [Color(0.78, 0.70, 1.00), null,                     22.0, 0.9],
	}
	var cfg: Array = shaft_cfg.get(scene_id, [Color(1, 0.9, 0.8), null, 24.0, 1.2])
	var primary_col: Color  = cfg[0]
	var secondary_col       = cfg[1]   # may be null
	var spot_angle: float   = cfg[2]
	var energy: float       = cfg[3]

	# Primary shaft — comes from the right-wall window, angled down and across the room
	var sl := SpotLight3D.new()
	sl.name = "WindowShaftPrimary"
	sl.light_color    = primary_col
	sl.light_energy   = energy
	sl.spot_range     = 9.0
	sl.spot_angle     = spot_angle
	sl.spot_angle_attenuation = 0.4  # softer falloff at edge of cone
	sl.shadow_enabled = true
	sl.shadow_blur    = 0.15
	# Position near the right wall, high up (window height) angled into the room
	sl.position = Vector3(3.6, 3.2, -1.5)
	# Look toward the floor centre — tilt 65° down, rotated 30° toward -Z
	sl.rotation = Vector3(deg_to_rad(-62.0), deg_to_rad(-110.0), 0.0)
	ws.add_child(sl)

	if secondary_col != null:
		# Living room gets a second, softer shaft from a slightly different angle
		var sl2 := SpotLight3D.new()
		sl2.name = "WindowShaftSecondary"
		sl2.light_color    = secondary_col as Color
		sl2.light_energy   = energy * 0.55
		sl2.spot_range     = 7.0
		sl2.spot_angle     = spot_angle - 4.0
		sl2.spot_angle_attenuation = 0.5
		sl2.shadow_enabled = false
		sl2.position = Vector3(3.6, 2.8, 1.2)
		sl2.rotation = Vector3(deg_to_rad(-58.0), deg_to_rad(-100.0), 0.0)
		ws.add_child(sl2)


# ── Atmospheric particles — dust, embers, pollen, steam ──────────────────────

func _inject_room_particles(root: Node3D, scene_id: String) -> void:
	## Add GPUParticles3D to every room for atmosphere.
	## Dust motes everywhere; extras per-room (embers, steam, pollen).
	const ROOM_SCENES := ["living_room", "kitchen", "workshop", "library",
		"guest_room", "attic", "tower", "garden"]
	if scene_id not in ROOM_SCENES:
		return
	if root.has_node("_RoomParticles"):
		return

	var rp := Node3D.new()
	rp.name = "_RoomParticles"
	root.add_child(rp)

	# ── Dust motes — all indoor rooms ──
	if scene_id != "garden":
		var dust := _make_dust_particles()
		dust.name = "DustMotes"
		rp.add_child(dust)

	# ── Per-room extras ──
	match scene_id:
		"living_room":
			# Fireplace embers — rise from fireplace position (back wall centre)
			var embers := _make_ember_particles()
			embers.name = "FireplaceEmbers"
			embers.position = Vector3(0.0, 0.3, -3.2)
			rp.add_child(embers)

		"kitchen":
			# Steam rising from stove/counter area
			var steam := _make_steam_particles()
			steam.name = "KitchenSteam"
			steam.position = Vector3(-1.5, 0.9, -2.0)
			rp.add_child(steam)

		"garden":
			# Pollen / sparkle floating in open air
			var pollen := _make_pollen_particles()
			pollen.name = "GardenPollen"
			pollen.position = Vector3(0.0, 0.5, 0.0)
			rp.add_child(pollen)
			# Butterflies (larger, slow)
			var butterflies := _make_butterfly_particles()
			butterflies.name = "Butterflies"
			butterflies.position = Vector3(1.0, 1.2, 0.5)
			rp.add_child(butterflies)

		"attic":
			# Extra dust — attics are dusty
			var extra_dust := _make_dust_particles()
			extra_dust.name = "AtticDust2"
			extra_dust.position = Vector3(1.5, 1.0, 0.0)
			rp.add_child(extra_dust)

		"library":
			# Gentle book-dust — tiny specks in cool tones
			var book_dust := _make_dust_particles(Color(0.80, 0.82, 1.0, 0.22))
			book_dust.name = "LibraryDust"
			rp.add_child(book_dust)

		"tower":
			# Magical sparkles — slow rising embers in cool purple
			var sparkles := _make_ember_particles(Color(0.75, 0.55, 1.0, 0.55), 0.06, 0.14)
			sparkles.name = "TowerSparkles"
			sparkles.position = Vector3(0.0, 0.2, 0.0)
			rp.add_child(sparkles)


func _make_dust_particles(col: Color = Color(1.0, 0.92, 0.75, 0.18)) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount    = 40
	p.lifetime  = 12.0
	p.preprocess = 10.0
	p.visibility_aabb = AABB(Vector3(-5, -0.5, -5), Vector3(10, 6, 10))

	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(3.5, 2.0, 3.5)
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread    = 180.0
	pm.gravity   = Vector3(0.0, 0.01, 0.0)
	pm.set_param_min(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.01)
	pm.set_param_max(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.04)
	pm.set_param_min(ParticleProcessMaterial.PARAM_SCALE, 0.015)
	pm.set_param_max(ParticleProcessMaterial.PARAM_SCALE, 0.035)
	pm.color = col
	p.process_material = pm

	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color   = col
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency   = BaseMaterial3D.TRANSPARENCY_ALPHA
	mesh.material = mat
	p.draw_pass_1 = mesh
	return p


func _make_ember_particles(col: Color = Color(1.0, 0.60, 0.20, 0.70),
		vel_min: float = 0.12, vel_max: float = 0.28) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount    = 20
	p.lifetime  = 3.5
	p.preprocess = 1.0
	p.visibility_aabb = AABB(Vector3(-2, 0, -2), Vector3(4, 5, 4))

	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.25
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread    = 45.0
	pm.gravity   = Vector3(0.0, 0.08, 0.0)
	pm.set_param_min(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, vel_min)
	pm.set_param_max(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, vel_max)
	pm.set_param_min(ParticleProcessMaterial.PARAM_SCALE, 0.020)
	pm.set_param_max(ParticleProcessMaterial.PARAM_SCALE, 0.055)
	pm.set_param_min(ParticleProcessMaterial.PARAM_ANGULAR_VELOCITY, -90.0)
	pm.set_param_max(ParticleProcessMaterial.PARAM_ANGULAR_VELOCITY,  90.0)
	pm.color = col
	p.process_material = pm

	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color   = col
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency   = BaseMaterial3D.TRANSPARENCY_ALPHA
	mesh.material = mat
	p.draw_pass_1 = mesh
	return p


func _make_steam_particles() -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount    = 18
	p.lifetime  = 2.5
	p.preprocess = 1.0
	p.visibility_aabb = AABB(Vector3(-1.5, 0, -1.5), Vector3(3, 3, 3))

	var col := Color(0.95, 0.96, 1.00, 0.25)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(0.18, 0.02, 0.18)
	pm.direction = Vector3(0.0, 1.0, 0.0)
	pm.spread    = 20.0
	pm.gravity   = Vector3(0.0, 0.15, 0.0)
	pm.set_param_min(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.06)
	pm.set_param_max(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.14)
	pm.set_param_min(ParticleProcessMaterial.PARAM_SCALE, 0.04)
	pm.set_param_max(ParticleProcessMaterial.PARAM_SCALE, 0.12)
	pm.color = col
	p.process_material = pm

	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color   = col
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency   = BaseMaterial3D.TRANSPARENCY_ALPHA
	mesh.material = mat
	p.draw_pass_1 = mesh
	return p


func _make_pollen_particles() -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount    = 35
	p.lifetime  = 8.0
	p.preprocess = 5.0
	p.visibility_aabb = AABB(Vector3(-6, -0.5, -6), Vector3(12, 8, 12))

	var col := Color(1.0, 0.95, 0.60, 0.40)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(5.0, 2.0, 5.0)
	pm.direction = Vector3(0.2, 1.0, 0.1)
	pm.spread    = 180.0
	pm.gravity   = Vector3(0.0, 0.008, 0.0)
	pm.set_param_min(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.02)
	pm.set_param_max(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.08)
	pm.set_param_min(ParticleProcessMaterial.PARAM_SCALE, 0.02)
	pm.set_param_max(ParticleProcessMaterial.PARAM_SCALE, 0.05)
	pm.color = col
	p.process_material = pm

	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color   = col
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency   = BaseMaterial3D.TRANSPARENCY_ALPHA
	mesh.material = mat
	p.draw_pass_1 = mesh
	return p


func _make_butterfly_particles() -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount    = 6
	p.lifetime  = 12.0
	p.preprocess = 6.0
	p.visibility_aabb = AABB(Vector3(-6, -0.5, -6), Vector3(12, 6, 12))

	var col := Color(0.60, 0.85, 1.00, 0.75)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(4.0, 1.5, 4.0)
	pm.direction = Vector3(1.0, 0.2, 0.0)
	pm.spread    = 90.0
	pm.gravity   = Vector3(0.0, 0.002, 0.0)
	pm.set_param_min(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.10)
	pm.set_param_max(ParticleProcessMaterial.PARAM_INITIAL_LINEAR_VELOCITY, 0.22)
	pm.set_param_min(ParticleProcessMaterial.PARAM_SCALE, 0.08)
	pm.set_param_max(ParticleProcessMaterial.PARAM_SCALE, 0.14)
	pm.set_param_min(ParticleProcessMaterial.PARAM_ANGULAR_VELOCITY, -60.0)
	pm.set_param_max(ParticleProcessMaterial.PARAM_ANGULAR_VELOCITY,  60.0)
	pm.color = col
	p.process_material = pm

	var mesh := SphereMesh.new()
	mesh.radius = 0.5
	mesh.height = 1.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color   = col
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency   = BaseMaterial3D.TRANSPARENCY_ALPHA
	mesh.material = mat
	p.draw_pass_1 = mesh
	return p


func _collect_nodes_of_type(node: Node, result: Array, type_name: String) -> void:
	## Recursively collect all nodes whose class name matches type_name.
	if node.get_class() == type_name:
		result.append(node)
	for child in node.get_children():
		_collect_nodes_of_type(child, result, type_name)
