extends Node3D

## PenelopeBody — procedurally builds a kawaii chibi character.
## Attach to the Player CharacterBody3D. Builds head/body/eyes/accessories
## and drives idle + walk animations via AnimationPlayer.
## Reads CharacterData.body_color, .eye_color, .accessory for appearance.

const IDLE_ANIM  := "idle"
const WALK_ANIM  := "walk"
const GREET_ANIM := "greet"

# Sub-node references (set during _build)
var _body: Node3D  = null   # body pivot
var _head: Node3D  = null   # head pivot (for nod/tilt)
var _arm_l: Node3D = null
var _arm_r: Node3D = null
var _anim: AnimationPlayer = null

var _is_walking := false


func _ready() -> void:
	position.y = -0.55  # Offset mesh down so shoes touch floor (CharacterBody3D sits at y=0.875)
	_build()
	if _anim:
		_anim.play(IDLE_ANIM)


func _build() -> void:
	var cd: Node = get_node_or_null("/root/CharacterData")
	var body_col := Color(0.95, 0.85, 0.75)
	var eye_col  := Color(0.30, 0.60, 0.90)
	var accessory := "bow"
	if cd:
		body_col  = cd.get("body_color") if cd.get("body_color") != null else body_col
		eye_col   = cd.get("eye_color")  if cd.get("eye_color")  != null else eye_col
		accessory = cd.get("accessory")  if cd.get("accessory")  != null else accessory

	var skin_mat := StandardMaterial3D.new()
	skin_mat.albedo_color = body_col
	skin_mat.roughness    = 0.82
	skin_mat.rim_enabled  = true
	skin_mat.rim          = 0.18
	skin_mat.rim_tint     = 0.4

	var dark_mat := StandardMaterial3D.new()
	dark_mat.albedo_color = body_col.darkened(0.30)
	dark_mat.roughness    = 0.88

	var eye_mat := StandardMaterial3D.new()
	eye_mat.albedo_color            = eye_col
	eye_mat.emission_enabled        = true
	eye_mat.emission                = eye_col
	eye_mat.emission_energy_multiplier = 0.55

	var white_mat := StandardMaterial3D.new()
	white_mat.albedo_color = Color(0.98, 0.96, 0.94)
	white_mat.roughness    = 0.75

	var blush_mat := StandardMaterial3D.new()
	blush_mat.albedo_color  = Color(1.0, 0.65, 0.68, 0.60)
	blush_mat.roughness     = 0.9
	blush_mat.transparency  = BaseMaterial3D.TRANSPARENCY_ALPHA

	# Outfit material — cozy rose-blush dress
	var dress_col := Color(0.92, 0.62, 0.68)  # rose pink dress
	# Tint from outfit type
	var cd_outfit: String = "cozy_default"
	if cd:
		cd_outfit = str(cd.get("outfit")) if cd.get("outfit") != null else cd_outfit
	match cd_outfit:
		"workshop_apron":  dress_col = Color(0.68, 0.55, 0.42)   # warm tan
		"explorer_coat":   dress_col = Color(0.38, 0.55, 0.70)   # dusty blue
		"party_dress":     dress_col = Color(0.92, 0.50, 0.72)   # party pink
		"garden_smock":    dress_col = Color(0.55, 0.78, 0.55)   # garden green

	var dress_mat := StandardMaterial3D.new()
	dress_mat.albedo_color = dress_col
	dress_mat.roughness    = 0.78
	dress_mat.rim_enabled  = true
	dress_mat.rim          = 0.22
	dress_mat.rim_tint     = 0.5

	var trim_mat := StandardMaterial3D.new()
	trim_mat.albedo_color = dress_col.lightened(0.20)
	trim_mat.roughness    = 0.70

	# ── Body pivot ─────────────────────────────────────────────────────────────
	_body = Node3D.new()
	_body.name = "Body"
	_body.position = Vector3(0, 0.22, 0)
	add_child(_body)

	# Upper torso — smaller sphere, mostly hidden by dress
	var body_mi := MeshInstance3D.new()
	var body_mesh := SphereMesh.new()
	body_mesh.radius = 0.18
	body_mesh.height = 0.28
	body_mi.mesh = body_mesh
	body_mi.material_override = skin_mat
	body_mi.position.y = 0.04
	_body.add_child(body_mi)

	# Dress — flared cone that gives chibi pear silhouette
	var dress := MeshInstance3D.new()
	var dress_mesh := CylinderMesh.new()
	dress_mesh.top_radius    = 0.16   # narrow at waist
	dress_mesh.bottom_radius = 0.30   # wide skirt flare
	dress_mesh.height        = 0.38
	dress.mesh = dress_mesh
	dress.material_override = dress_mat
	dress.position.y = -0.16
	_body.add_child(dress)

	# Dress hem trim — slightly lighter ring at bottom
	var hem := MeshInstance3D.new()
	var hem_mesh := CylinderMesh.new()
	hem_mesh.top_radius    = 0.295
	hem_mesh.bottom_radius = 0.310
	hem_mesh.height        = 0.045
	hem.mesh = hem_mesh
	hem.material_override = trim_mat
	hem.position.y = -0.33
	_body.add_child(hem)

	# Collar / neckline
	var collar := MeshInstance3D.new()
	var collar_mesh := CylinderMesh.new()
	collar_mesh.top_radius    = 0.10
	collar_mesh.bottom_radius = 0.13
	collar_mesh.height        = 0.06
	collar.mesh = collar_mesh
	collar.material_override = trim_mat
	collar.position.y = 0.16
	_body.add_child(collar)

	# Hair material — warm dark brown
	var hair_col := Color(0.32, 0.18, 0.08)
	var hair_mat := StandardMaterial3D.new()
	hair_mat.albedo_color = hair_col
	hair_mat.roughness    = 0.85
	hair_mat.rim_enabled  = true
	hair_mat.rim          = 0.15
	hair_mat.rim_tint     = 0.3

	# ── Head pivot ─────────────────────────────────────────────────────────────
	_head = Node3D.new()
	_head.name = "Head"
	_head.position = Vector3(0, 0.58, 0)
	add_child(_head)

	# Head sphere — slightly wider than tall (cute chibi roundness)
	var head_mi := MeshInstance3D.new()
	var head_mesh := SphereMesh.new()
	head_mesh.radius = 0.28
	head_mesh.height = 0.52
	head_mi.mesh = head_mesh
	head_mi.material_override = skin_mat
	head_mi.scale = Vector3(1.08, 1.0, 1.0)   # slightly wider
	_head.add_child(head_mi)

	# ── Hair — cluster of spheres forming a cute bob hairstyle ──────────────
	# Top crown
	var crown := MeshInstance3D.new()
	var crown_m := SphereMesh.new()
	crown_m.radius = 0.24; crown_m.height = 0.30
	crown.mesh = crown_m; crown.material_override = hair_mat
	crown.position = Vector3(0, 0.22, 0.02)
	crown.scale = Vector3(1.1, 0.85, 1.0)
	_head.add_child(crown)

	# Side hair clusters (full, rounded)
	for side: float in [-1.0, 1.0]:
		var side_h := MeshInstance3D.new()
		var side_m := SphereMesh.new()
		side_m.radius = 0.20; side_m.height = 0.32
		side_h.mesh = side_m; side_h.material_override = hair_mat
		side_h.position = Vector3(side * 0.24, 0.06, 0.02)
		side_h.scale = Vector3(0.75, 0.90, 0.85)
		_head.add_child(side_h)

	# Back hair (behind head)
	var back_h := MeshInstance3D.new()
	var back_m := SphereMesh.new()
	back_m.radius = 0.26; back_m.height = 0.38
	back_h.mesh = back_m; back_h.material_override = hair_mat
	back_h.position = Vector3(0, 0.08, 0.10)
	back_h.scale = Vector3(1.0, 0.90, 0.65)
	_head.add_child(back_h)

	# Front fringe/bangs — slightly lighter
	var bang_mat := StandardMaterial3D.new()
	bang_mat.albedo_color = hair_col.lightened(0.08)
	bang_mat.roughness = 0.85
	var bangs := MeshInstance3D.new()
	var bangs_m := SphereMesh.new()
	bangs_m.radius = 0.20; bangs_m.height = 0.18
	bangs.mesh = bangs_m; bangs.material_override = bang_mat
	bangs.position = Vector3(0, 0.22, -0.20)
	bangs.scale = Vector3(1.0, 0.55, 0.65)
	_head.add_child(bangs)

	# Ears
	for side: float in [-1.0, 1.0]:
		var ear_mi := MeshInstance3D.new()
		var ear_mesh := SphereMesh.new()
		ear_mesh.radius = 0.078
		ear_mesh.height = 0.11
		ear_mi.mesh = ear_mesh
		ear_mi.position = Vector3(side * 0.265, 0.12, 0.0)
		ear_mi.material_override = skin_mat
		_head.add_child(ear_mi)
		# Inner ear
		var inner := MeshInstance3D.new()
		var inner_mesh := SphereMesh.new()
		inner_mesh.radius = 0.038
		inner_mesh.height = 0.05
		inner.mesh = inner_mesh
		inner.position = Vector3(side * 0.276, 0.12, -0.04)
		var inner_mat := StandardMaterial3D.new()
		inner_mat.albedo_color = Color(1.0, 0.74, 0.74)
		inner.material_override = inner_mat
		_head.add_child(inner)

	# ── Nose — tiny cute button ────────────────────────────────────────────────
	var nose := MeshInstance3D.new()
	var nose_m := SphereMesh.new()
	nose_m.radius = 0.022; nose_m.height = 0.030
	nose.mesh = nose_m
	var nose_mat := StandardMaterial3D.new()
	nose_mat.albedo_color = body_col.darkened(0.18)
	nose_mat.roughness = 0.88
	nose.material_override = nose_mat
	nose.position = Vector3(0, -0.02, -0.278)
	_head.add_child(nose)

	# Eyes — white sclera + colored iris
	for side: float in [-1.0, 1.0]:
		var sclera := MeshInstance3D.new()
		var sclera_mesh := SphereMesh.new()
		sclera_mesh.radius = 0.075
		sclera_mesh.height = 0.11
		sclera.mesh = sclera_mesh
		sclera.position = Vector3(side * 0.12, 0.05, -0.24)
		sclera.material_override = white_mat
		_head.add_child(sclera)

		var iris := MeshInstance3D.new()
		var iris_mesh := SphereMesh.new()
		iris_mesh.radius = 0.052
		iris_mesh.height = 0.06
		iris.mesh = iris_mesh
		iris.position = Vector3(side * 0.12, 0.05, -0.285)
		iris.material_override = eye_mat
		_head.add_child(iris)

		# Highlight dot on eye
		var hi := MeshInstance3D.new()
		var hi_mesh := SphereMesh.new()
		hi_mesh.radius = 0.018
		hi_mesh.height = 0.022
		hi.mesh = hi_mesh
		hi.position = Vector3(side * 0.10, 0.075, -0.305)
		hi.material_override = white_mat
		_head.add_child(hi)

	# Blush marks
	for side: float in [-1.0, 1.0]:
		var blush := MeshInstance3D.new()
		var blush_mesh := SphereMesh.new()
		blush_mesh.radius = 0.060
		blush_mesh.height = 0.028
		blush.mesh = blush_mesh
		blush.position = Vector3(side * 0.20, -0.02, -0.20)
		blush.material_override = blush_mat
		_head.add_child(blush)

	# ── Arms ──────────────────────────────────────────────────────────────────
	_arm_l = _make_arm(_body, -1.0, skin_mat, dark_mat)
	_arm_r = _make_arm(_body, 1.0,  skin_mat, dark_mat)

	# ── Legs + shoes — peeking out from under the dress ───────────────────────
	var shoe_mat := StandardMaterial3D.new()
	shoe_mat.albedo_color = Color(0.25, 0.15, 0.08)   # dark brown shoes
	shoe_mat.roughness = 0.80

	var stocking_mat := StandardMaterial3D.new()
	stocking_mat.albedo_color = Color(0.95, 0.88, 0.82)  # cream stockings
	stocking_mat.roughness = 0.82

	for side: float in [-1.0, 1.0]:
		# Stocking leg (short, peeking below dress hem)
		var leg := MeshInstance3D.new()
		var leg_mesh := CylinderMesh.new()
		leg_mesh.top_radius    = 0.058
		leg_mesh.bottom_radius = 0.055
		leg_mesh.height        = 0.15
		leg.mesh = leg_mesh
		leg.position = Vector3(side * 0.09, -0.385, 0.0)
		leg.material_override = stocking_mat
		_body.add_child(leg)

		# Round cute shoe
		var foot := MeshInstance3D.new()
		var foot_mesh := SphereMesh.new()
		foot_mesh.radius = 0.072
		foot_mesh.height = 0.088
		foot.mesh = foot_mesh
		foot.position = Vector3(side * 0.09, -0.468, 0.028)
		foot.scale = Vector3(1.0, 0.88, 1.22)   # slightly elongated forward
		foot.material_override = shoe_mat
		_body.add_child(foot)

		# Shoe strap — tiny dark band
		var strap := MeshInstance3D.new()
		var strap_m := CylinderMesh.new()
		strap_m.top_radius = 0.068; strap_m.bottom_radius = 0.068; strap_m.height = 0.018
		strap.mesh = strap_m; strap.material_override = shoe_mat
		strap.position = Vector3(side * 0.09, -0.450, 0.028)
		strap.rotation.x = PI * 0.5
		_body.add_child(strap)

	# ── Accessory ─────────────────────────────────────────────────────────────
	_add_accessory(accessory, body_col)

	# ── Animations ────────────────────────────────────────────────────────────
	_anim = AnimationPlayer.new()
	_anim.name = "AnimPlayer"
	add_child(_anim)
	var lib := AnimationLibrary.new()
	lib.add_animation(IDLE_ANIM,  _make_idle_anim())
	lib.add_animation(WALK_ANIM,  _make_walk_anim())
	lib.add_animation(GREET_ANIM, _make_greet_anim())
	_anim.add_animation_library("", lib)


func _make_arm(parent: Node3D, side: float, skin: StandardMaterial3D,
		dark: StandardMaterial3D) -> Node3D:
	var pivot := Node3D.new()
	pivot.name = "ArmL" if side < 0 else "ArmR"
	pivot.position = Vector3(side * 0.24, 0.06, 0.0)
	parent.add_child(pivot)

	var arm_mi := MeshInstance3D.new()
	var arm_mesh := CapsuleMesh.new()
	arm_mesh.radius = 0.058
	arm_mesh.height = 0.26
	arm_mi.mesh = arm_mesh
	arm_mi.position = Vector3(0, -0.10, 0)
	arm_mi.rotation_degrees.z = side * -18.0  # slight outward tilt
	arm_mi.material_override = skin
	pivot.add_child(arm_mi)

	var hand := MeshInstance3D.new()
	var hand_mesh := SphereMesh.new()
	hand_mesh.radius = 0.065
	hand_mesh.height = 0.09
	hand.mesh = hand_mesh
	hand.position = Vector3(0, -0.245, 0)
	hand.material_override = dark
	pivot.add_child(hand)
	return pivot


func _add_accessory(acc: String, body_col: Color) -> void:
	match acc:
		"bow":
			var bow_col := Color(0.95, 0.35, 0.50)   # rose pink
			# Left lobe
			var l := MeshInstance3D.new()
			var lm := SphereMesh.new()
			lm.radius = 0.07; lm.height = 0.05
			l.mesh = lm; l.material_override = _solid(bow_col)
			l.position = Vector3(-0.09, 0.26, -0.10)
			l.scale = Vector3(1.3, 0.8, 0.7)
			_head.add_child(l)
			# Right lobe
			var r := MeshInstance3D.new()
			r.mesh = lm; r.material_override = _solid(bow_col)
			r.position = Vector3(0.09, 0.26, -0.10)
			r.scale = Vector3(1.3, 0.8, 0.7)
			_head.add_child(r)
			# Center knot
			var c := MeshInstance3D.new()
			var cm := SphereMesh.new()
			cm.radius = 0.040; cm.height = 0.055
			c.mesh = cm; c.material_override = _solid(bow_col.darkened(0.15))
			c.position = Vector3(0, 0.26, -0.12)
			_head.add_child(c)

		"hat":
			var hat_col := Color(0.35, 0.25, 0.55)   # deep purple
			var brim := MeshInstance3D.new()
			var brim_mesh := CylinderMesh.new()
			brim_mesh.top_radius = 0.28; brim_mesh.bottom_radius = 0.30; brim_mesh.height = 0.04
			brim.mesh = brim_mesh; brim.material_override = _solid(hat_col)
			brim.position = Vector3(0, 0.25, 0)
			_head.add_child(brim)
			var crown := MeshInstance3D.new()
			var crown_mesh := CylinderMesh.new()
			crown_mesh.top_radius = 0.18; crown_mesh.bottom_radius = 0.22; crown_mesh.height = 0.26
			crown.mesh = crown_mesh; crown.material_override = _solid(hat_col)
			crown.position = Vector3(0, 0.38, 0)
			_head.add_child(crown)
			# Hat band
			var band := MeshInstance3D.new()
			var band_mesh := CylinderMesh.new()
			band_mesh.top_radius = 0.225; band_mesh.bottom_radius = 0.225; band_mesh.height = 0.04
			band.mesh = band_mesh
			band.material_override = _solid(Color(1.0, 0.88, 0.30))
			band.position = Vector3(0, 0.27, 0)
			_head.add_child(band)

		"glasses":
			var glass_col := Color(0.40, 0.28, 0.18)
			for side: float in [-1.0, 1.0]:
				var frame := MeshInstance3D.new()
				var frame_mesh := TorusMesh.new()
				frame_mesh.inner_radius = 0.055; frame_mesh.outer_radius = 0.075
				frame.mesh = frame_mesh
				frame.material_override = _solid(glass_col)
				frame.position = Vector3(side * 0.11, 0.04, -0.27)
				frame.rotation.x = PI / 2.0
				_head.add_child(frame)
				# Lens tint
				var lens := MeshInstance3D.new()
				var lens_mesh := SphereMesh.new()
				lens_mesh.radius = 0.058; lens_mesh.height = 0.025
				lens.mesh = lens_mesh
				var l_mat := StandardMaterial3D.new()
				l_mat.albedo_color = Color(0.60, 0.85, 1.0, 0.25)
				l_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				lens.material_override = l_mat
				lens.position = Vector3(side * 0.11, 0.04, -0.285)
				_head.add_child(lens)
			# Bridge
			var bridge := MeshInstance3D.new()
			var br_mesh := CylinderMesh.new()
			br_mesh.top_radius = 0.012; br_mesh.bottom_radius = 0.012; br_mesh.height = 0.085
			bridge.mesh = br_mesh; bridge.material_override = _solid(glass_col)
			bridge.rotation.z = PI / 2.0
			bridge.position = Vector3(0, 0.04, -0.27)
			_head.add_child(bridge)

		"ribbon":
			var rib_col := Color(0.70, 0.88, 0.55)   # soft green
			# Ribbon tails
			for side: float in [-1.0, 1.0]:
				var tail := MeshInstance3D.new()
				var tail_mesh := BoxMesh.new()
				tail_mesh.size = Vector3(0.06, 0.18, 0.02)
				tail.mesh = tail_mesh; tail.material_override = _solid(rib_col)
				tail.position = Vector3(side * 0.06, 0.18, -0.26)
				tail.rotation_degrees.z = side * 15.0
				_head.add_child(tail)
			var knot := MeshInstance3D.new()
			var knot_mesh := SphereMesh.new()
			knot_mesh.radius = 0.035; knot_mesh.height = 0.045
			knot.mesh = knot_mesh; knot.material_override = _solid(rib_col.darkened(0.1))
			knot.position = Vector3(0, 0.23, -0.27)
			_head.add_child(knot)


func _solid(col: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = 0.80
	return m


# ── Animation builders ────────────────────────────────────────────────────────

func _make_idle_anim() -> Animation:
	var a := Animation.new()
	a.length = 1.6
	a.loop_mode = Animation.LOOP_LINEAR

	# Body gentle bob
	var bt := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(bt, "Body:position:y")
	a.track_insert_key(bt, 0.0, 0.20)
	a.track_insert_key(bt, 0.8, 0.225)
	a.track_insert_key(bt, 1.6, 0.20)
	a.track_set_interpolation_type(bt, Animation.INTERPOLATION_CUBIC)

	# Head gentle tilt
	var ht := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(ht, "Head:rotation:z")
	a.track_insert_key(ht, 0.0,  0.0)
	a.track_insert_key(ht, 0.55, deg_to_rad(2.5))
	a.track_insert_key(ht, 1.1, deg_to_rad(-1.8))
	a.track_insert_key(ht, 1.6,  0.0)
	a.track_set_interpolation_type(ht, Animation.INTERPOLATION_CUBIC)

	# Head position bob (slightly delayed from body)
	var hp := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(hp, "Head:position:y")
	a.track_insert_key(hp, 0.0,  0.58)
	a.track_insert_key(hp, 0.85, 0.605)
	a.track_insert_key(hp, 1.6,  0.58)
	a.track_set_interpolation_type(hp, Animation.INTERPOLATION_CUBIC)

	# Arms gentle sway
	for arm_path: String in ["Body/ArmL:rotation:z", "Body/ArmR:rotation:z"]:
		var sign: float = -1.0 if "ArmL" in arm_path else 1.0
		var at := a.add_track(Animation.TYPE_VALUE)
		a.track_set_path(at, arm_path)
		a.track_insert_key(at, 0.0, deg_to_rad(sign * 5.0))
		a.track_insert_key(at, 0.9, deg_to_rad(sign * 10.0))
		a.track_insert_key(at, 1.6, deg_to_rad(sign * 5.0))
		a.track_set_interpolation_type(at, Animation.INTERPOLATION_CUBIC)
	return a


func _make_walk_anim() -> Animation:
	var a := Animation.new()
	a.length = 0.55
	a.loop_mode = Animation.LOOP_LINEAR

	# Fast body bob
	var bt := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(bt, "Body:position:y")
	a.track_insert_key(bt, 0.0,  0.20)
	a.track_insert_key(bt, 0.275, 0.23)
	a.track_insert_key(bt, 0.55, 0.20)
	a.track_set_interpolation_type(bt, Animation.INTERPOLATION_CUBIC)

	# Body sway side-to-side
	var bs := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(bs, "Body:rotation:z")
	a.track_insert_key(bs, 0.0,   deg_to_rad( 4.0))
	a.track_insert_key(bs, 0.275, deg_to_rad(-4.0))
	a.track_insert_key(bs, 0.55,  deg_to_rad( 4.0))
	a.track_set_interpolation_type(bs, Animation.INTERPOLATION_CUBIC)

	# Head bob
	var hp := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(hp, "Head:position:y")
	a.track_insert_key(hp, 0.0,   0.58)
	a.track_insert_key(hp, 0.275, 0.608)
	a.track_insert_key(hp, 0.55,  0.58)
	a.track_set_interpolation_type(hp, Animation.INTERPOLATION_CUBIC)

	# Arm swing (opposite phase)
	var al := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(al, "Body/ArmL:rotation:x")
	a.track_insert_key(al, 0.0,   deg_to_rad( 22.0))
	a.track_insert_key(al, 0.275, deg_to_rad(-22.0))
	a.track_insert_key(al, 0.55,  deg_to_rad( 22.0))
	a.track_set_interpolation_type(al, Animation.INTERPOLATION_CUBIC)

	var ar := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(ar, "Body/ArmR:rotation:x")
	a.track_insert_key(ar, 0.0,   deg_to_rad(-22.0))
	a.track_insert_key(ar, 0.275, deg_to_rad( 22.0))
	a.track_insert_key(ar, 0.55,  deg_to_rad(-22.0))
	a.track_set_interpolation_type(ar, Animation.INTERPOLATION_CUBIC)

	return a


func _make_greet_anim() -> Animation:
	var a := Animation.new()
	a.length = 1.2
	a.loop_mode = Animation.LOOP_NONE

	# Arm wave (right arm)
	var ar := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(ar, "Body/ArmR:rotation:x")
	a.track_insert_key(ar, 0.0,  0.0)
	a.track_insert_key(ar, 0.20, deg_to_rad(-110.0))
	a.track_insert_key(ar, 0.40, deg_to_rad(-90.0))
	a.track_insert_key(ar, 0.60, deg_to_rad(-115.0))
	a.track_insert_key(ar, 0.80, deg_to_rad(-90.0))
	a.track_insert_key(ar, 1.2,  0.0)
	a.track_set_interpolation_type(ar, Animation.INTERPOLATION_CUBIC)

	# Head happy bounce
	var hp := a.add_track(Animation.TYPE_VALUE)
	a.track_set_path(hp, "Head:position:y")
	a.track_insert_key(hp, 0.0,  0.58)
	a.track_insert_key(hp, 0.30, 0.66)
	a.track_insert_key(hp, 0.60, 0.58)
	a.track_insert_key(hp, 0.90, 0.64)
	a.track_insert_key(hp, 1.2,  0.58)
	a.track_set_interpolation_type(hp, Animation.INTERPOLATION_CUBIC)
	return a


# ── Public API (called by player_controller) ──────────────────────────────────

func set_walking(walking: bool) -> void:
	if _anim == null:
		return
	if walking == _is_walking:
		return
	_is_walking = walking
	_anim.play(WALK_ANIM if walking else IDLE_ANIM)


func play_greet() -> void:
	if _anim:
		_anim.play(GREET_ANIM)
