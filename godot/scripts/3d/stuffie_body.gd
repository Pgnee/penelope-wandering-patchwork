extends Node3D

## StuffieBody — procedurally builds a cute plush stuffed-animal character.
## Each stuffie type has unique ears, snout, and features.
## Attach to the stuffie CharacterBody3D by stuffie_character.gd.

var stuffie_type: String = "bear"
var primary_color: Color = Color(0.65, 0.42, 0.25)
var secondary_color: Color = Color(0.78, 0.58, 0.38)


func _ready() -> void:
	pass  # Build happens in init() once type and colors are known


func init(stype: String, primary: Color, secondary: Color) -> void:
	stuffie_type = stype
	primary_color = primary
	secondary_color = secondary
	# Clear any previous build
	for c in get_children():
		c.free()
	_build()


func _build() -> void:
	var p := primary_color
	var s := secondary_color

	# ── Materials ────────────────────────────────────────────────────────────
	var body_mat := _felt_mat(p)
	var belly_mat := _felt_mat(s)
	var dark_mat := _felt_mat(p.darkened(0.45))

	var eye_mat := StandardMaterial3D.new()
	eye_mat.albedo_color = Color(0.05, 0.04, 0.04)
	eye_mat.roughness = 0.80
	eye_mat.emission_enabled = true
	eye_mat.emission = Color(0.05, 0.04, 0.04)

	var white_mat := StandardMaterial3D.new()
	white_mat.albedo_color = Color(0.98, 0.96, 0.94)
	white_mat.roughness = 0.75

	var nose_mat := StandardMaterial3D.new()
	nose_mat.albedo_color = p.darkened(0.55)
	nose_mat.roughness = 0.75
	nose_mat.emission_enabled = true
	nose_mat.emission = p.darkened(0.55)
	nose_mat.emission_energy_multiplier = 0.1

	# ── Body (main plump torso) ───────────────────────────────────────────────
	var body := MeshInstance3D.new()
	var bm := SphereMesh.new()
	bm.radius = 0.18; bm.height = 0.30
	body.mesh = bm; body.material_override = body_mat
	body.position.y = 0.10
	body.scale = Vector3(1.0, 0.95, 0.92)
	add_child(body)

	# Belly patch (lighter oval on front of body)
	var belly := MeshInstance3D.new()
	var bem := SphereMesh.new()
	bem.radius = 0.12; bem.height = 0.15
	belly.mesh = bem; belly.material_override = belly_mat
	belly.position = Vector3(0, 0.10, -0.14)
	belly.scale = Vector3(1.0, 0.9, 0.35)
	add_child(belly)

	# ── Head ─────────────────────────────────────────────────────────────────
	var head_pivot := Node3D.new()
	head_pivot.name = "HeadPivot"
	head_pivot.position.y = 0.32
	add_child(head_pivot)

	var head := MeshInstance3D.new()
	var hm := SphereMesh.new()
	hm.radius = 0.20; hm.height = 0.36
	head.mesh = hm; head.material_override = body_mat
	head.scale = Vector3(1.05, 1.0, 1.0)
	head_pivot.add_child(head)

	# Muzzle/snout — type-specific
	_add_snout(head_pivot, belly_mat, nose_mat, white_mat)

	# Eyes
	for side: float in [-1.0, 1.0]:
		var eye_w := MeshInstance3D.new()
		var ew := SphereMesh.new(); ew.radius = 0.038; ew.height = 0.05
		eye_w.mesh = ew; eye_w.material_override = white_mat
		eye_w.position = Vector3(side * 0.085, 0.04, -0.168)
		head_pivot.add_child(eye_w)

		var eye_p := MeshInstance3D.new()
		var ep := SphereMesh.new(); ep.radius = 0.028; ep.height = 0.035
		eye_p.mesh = ep; eye_p.material_override = eye_mat
		eye_p.position = Vector3(side * 0.085, 0.04, -0.192)
		head_pivot.add_child(eye_p)

		# Highlight sparkle
		var hi := MeshInstance3D.new()
		var him := SphereMesh.new(); him.radius = 0.009; him.height = 0.010
		hi.mesh = him; hi.material_override = white_mat
		hi.position = Vector3(side * 0.078, 0.052, -0.200)
		head_pivot.add_child(hi)

	# Ears (type-specific)
	_add_ears(head_pivot, body_mat, belly_mat, dark_mat)

	# ── Arms (tiny stubby paws) ───────────────────────────────────────────────
	for side: float in [-1.0, 1.0]:
		var arm := MeshInstance3D.new()
		var am := CapsuleMesh.new()
		am.radius = 0.055; am.height = 0.15
		arm.mesh = am; arm.material_override = body_mat
		arm.position = Vector3(side * 0.21, 0.10, 0.0)
		arm.rotation.z = side * 0.4
		add_child(arm)

		# Paw
		var paw := MeshInstance3D.new()
		var pwm := SphereMesh.new(); pwm.radius = 0.065; pwm.height = 0.070
		paw.mesh = pwm; paw.material_override = belly_mat
		paw.position = Vector3(side * 0.24, 0.02, 0.04)
		paw.scale = Vector3(0.90, 0.80, 1.10)
		add_child(paw)

	# ── Feet/base ────────────────────────────────────────────────────────────
	for side: float in [-1.0, 1.0]:
		var foot := MeshInstance3D.new()
		var fm := SphereMesh.new(); fm.radius = 0.075; fm.height = 0.080
		foot.mesh = fm; foot.material_override = belly_mat
		foot.position = Vector3(side * 0.10, -0.06, 0.055)
		foot.scale = Vector3(0.85, 0.75, 1.15)
		add_child(foot)

	# Type-specific extra features (tail, wings, etc.)
	_add_extras(body_mat, belly_mat, dark_mat)

	# ── Seam lines — cute stitch marks ───────────────────────────────────────
	# Omitted for performance, but seam texture on fabric mat helps


func _felt_mat(col: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col
	mat.roughness = 0.92
	# Rim light gives plush edge highlight — no sheen property (cross-version compat)
	mat.rim_enabled = true
	mat.rim = 0.35
	mat.rim_tint = 0.50
	return mat


func _add_snout(parent: Node3D, snout_mat: StandardMaterial3D,
		nose_mat: StandardMaterial3D, white_mat: StandardMaterial3D) -> void:
	match stuffie_type:
		"rabbit", "mouse":
			# Tiny round nose, no prominent snout
			var nose := MeshInstance3D.new()
			var nm := SphereMesh.new(); nm.radius = 0.022; nm.height = 0.028
			nose.mesh = nm; nose.material_override = nose_mat
			nose.position = Vector3(0, -0.04, -0.195)
			parent.add_child(nose)

		"elephant":
			# Trunk — tapered cylinder pointing down
			var trunk := MeshInstance3D.new()
			var tm := CylinderMesh.new()
			tm.top_radius = 0.045; tm.bottom_radius = 0.030; tm.height = 0.18
			trunk.mesh = tm; trunk.material_override = snout_mat
			trunk.position = Vector3(0, -0.06, -0.20)
			trunk.rotation.x = deg_to_rad(30)
			parent.add_child(trunk)

		"owl", "parrot":
			# Small beak — two triangular bumps (approximated as a short prism)
			var beak := MeshInstance3D.new()
			var bkm := PrismMesh.new()
			bkm.size = Vector3(0.06, 0.05, 0.08)
			beak.mesh = bkm; beak.material_override = _felt_mat(Color(0.85, 0.65, 0.10))
			beak.position = Vector3(0, -0.02, -0.20)
			beak.rotation.x = deg_to_rad(-20)
			parent.add_child(beak)

		_:
			# Default round muzzle (bear, fox, cat, etc.)
			var snout := MeshInstance3D.new()
			var sm := SphereMesh.new(); sm.radius = 0.085; sm.height = 0.085
			snout.mesh = sm; snout.material_override = snout_mat
			snout.position = Vector3(0, -0.04, -0.185)
			snout.scale = Vector3(1.0, 0.80, 0.65)
			parent.add_child(snout)

			var nose := MeshInstance3D.new()
			var nm := SphereMesh.new(); nm.radius = 0.025; nm.height = 0.028
			nose.mesh = nm; nose.material_override = nose_mat
			nose.position = Vector3(0, -0.02, -0.215)
			parent.add_child(nose)


func _add_ears(parent: Node3D, body_mat: StandardMaterial3D,
		inner_mat: StandardMaterial3D, _dark: StandardMaterial3D) -> void:
	match stuffie_type:
		"rabbit":
			# Long floppy rabbit ears
			for side: float in [-1.0, 1.0]:
				var ear := MeshInstance3D.new()
				var em := CapsuleMesh.new(); em.radius = 0.042; em.height = 0.28
				ear.mesh = em; ear.material_override = body_mat
				ear.position = Vector3(side * 0.10, 0.23, 0.02)
				ear.rotation.z = side * deg_to_rad(10)
				parent.add_child(ear)
				var inner := MeshInstance3D.new()
				var im := CapsuleMesh.new(); im.radius = 0.022; im.height = 0.22
				inner.mesh = im; inner.material_override = inner_mat
				inner.position = Vector3(side * 0.10, 0.23, -0.018)
				inner.rotation.z = side * deg_to_rad(10)
				parent.add_child(inner)

		"cat", "fox", "wolf":
			# Pointed triangle ears
			for side: float in [-1.0, 1.0]:
				var ear := MeshInstance3D.new()
				var em := PrismMesh.new(); em.size = Vector3(0.12, 0.18, 0.06)
				ear.mesh = em; ear.material_override = body_mat
				ear.position = Vector3(side * 0.13, 0.22, 0.02)
				ear.rotation.z = side * deg_to_rad(-12)
				parent.add_child(ear)
				# Inner ear
				var inner := MeshInstance3D.new()
				var im := PrismMesh.new(); im.size = Vector3(0.065, 0.11, 0.04)
				inner.mesh = im; inner.material_override = inner_mat
				inner.position = Vector3(side * 0.13, 0.21, -0.015)
				inner.rotation.z = side * deg_to_rad(-12)
				parent.add_child(inner)

		"bear", "hamster", "squirrel", "raccoon", "hedgehog":
			# Small round ears
			for side: float in [-1.0, 1.0]:
				var ear := MeshInstance3D.new()
				var em := SphereMesh.new(); em.radius = 0.078; em.height = 0.090
				ear.mesh = em; ear.material_override = body_mat
				ear.position = Vector3(side * 0.165, 0.22, 0.02)
				ear.scale = Vector3(1.0, 0.80, 0.70)
				parent.add_child(ear)
				var inner := MeshInstance3D.new()
				var im := SphereMesh.new(); im.radius = 0.040; im.height = 0.045
				inner.mesh = im; inner.material_override = inner_mat
				inner.position = Vector3(side * 0.166, 0.22, -0.04)
				inner.scale = Vector3(1.0, 0.80, 0.55)
				parent.add_child(inner)

		"elephant":
			# Large floppy elephant ears
			for side: float in [-1.0, 1.0]:
				var ear := MeshInstance3D.new()
				var em := SphereMesh.new(); em.radius = 0.145; em.height = 0.20
				ear.mesh = em; ear.material_override = body_mat
				ear.position = Vector3(side * 0.23, 0.06, 0.08)
				ear.scale = Vector3(0.55, 0.90, 0.55)
				parent.add_child(ear)

		"owl":
			# Round tufted ear bumps
			for side: float in [-1.0, 1.0]:
				for ti: int in range(2):
					var tuft := MeshInstance3D.new()
					var tm := SphereMesh.new(); tm.radius = 0.042; tm.height = 0.070
					tuft.mesh = tm; tuft.material_override = body_mat
					tuft.position = Vector3(side * 0.125, 0.26 + ti * 0.04, 0.0)
					parent.add_child(tuft)

		"deer":
			# Antler suggestions (branching cylinders)
			for side: float in [-1.0, 1.0]:
				var base := MeshInstance3D.new()
				var bm := CylinderMesh.new()
				bm.top_radius = 0.015; bm.bottom_radius = 0.022; bm.height = 0.16
				base.mesh = bm; base.material_override = _dark
				base.position = Vector3(side * 0.12, 0.28, 0.02)
				base.rotation.z = side * deg_to_rad(-20)
				parent.add_child(base)
				# Branch
				var branch := MeshInstance3D.new()
				var brc := CylinderMesh.new()
				brc.top_radius = 0.010; brc.bottom_radius = 0.016; brc.height = 0.10
				branch.mesh = brc; branch.material_override = _dark
				branch.position = Vector3(side * 0.155, 0.36, 0.02)
				branch.rotation.z = side * deg_to_rad(40)
				parent.add_child(branch)

		"frog":
			# Big round frog eyes on top of head
			for side: float in [-1.0, 1.0]:
				var bulge := MeshInstance3D.new()
				var bm := SphereMesh.new(); bm.radius = 0.065; bm.height = 0.08
				bulge.mesh = bm; bulge.material_override = body_mat
				bulge.position = Vector3(side * 0.10, 0.22, -0.05)
				parent.add_child(bulge)

		"dragon":
			# Small horn nubs
			for side: float in [-1.0, 1.0]:
				var horn := MeshInstance3D.new()
				var hm := CylinderMesh.new()
				hm.top_radius = 0.008; hm.bottom_radius = 0.025; hm.height = 0.12
				horn.mesh = hm; horn.material_override = _dark
				horn.position = Vector3(side * 0.10, 0.28, 0.04)
				horn.rotation.z = side * deg_to_rad(-15)
				parent.add_child(horn)

		_:
			# Generic small round ears
			for side: float in [-1.0, 1.0]:
				var ear := MeshInstance3D.new()
				var em := SphereMesh.new(); em.radius = 0.068; em.height = 0.080
				ear.mesh = em; ear.material_override = body_mat
				ear.position = Vector3(side * 0.155, 0.215, 0.02)
				ear.scale = Vector3(1.0, 0.80, 0.70)
				parent.add_child(ear)


func _add_extras(body_mat: StandardMaterial3D, belly_mat: StandardMaterial3D,
		dark_mat: StandardMaterial3D) -> void:
	match stuffie_type:
		"fox", "squirrel":
			# Fluffy tail — tapered cylinder with sphere tip
			var tail_pivot := Node3D.new()
			tail_pivot.position = Vector3(0, 0.08, 0.18)
			tail_pivot.rotation.x = deg_to_rad(35)
			add_child(tail_pivot)
			var tail := MeshInstance3D.new()
			var tm := CylinderMesh.new()
			tm.top_radius = 0.06; tm.bottom_radius = 0.035; tm.height = 0.20
			tail.mesh = tm; tail.material_override = body_mat
			tail.position.y = 0.10
			tail_pivot.add_child(tail)
			var tail_tip := MeshInstance3D.new()
			var ttm := SphereMesh.new(); ttm.radius = 0.075; ttm.height = 0.090
			tail_tip.mesh = ttm; tail_tip.material_override = belly_mat
			tail_tip.position.y = 0.22
			tail_pivot.add_child(tail_tip)

		"cat":
			# Thin curved cat tail
			var tail := MeshInstance3D.new()
			var tm := CylinderMesh.new()
			tm.top_radius = 0.020; tm.bottom_radius = 0.032; tm.height = 0.25
			tail.mesh = tm; tail.material_override = body_mat
			tail.position = Vector3(0.05, 0.08, 0.20)
			tail.rotation.x = deg_to_rad(50)
			tail.rotation.z = deg_to_rad(-15)
			add_child(tail)

		"dragon":
			# Small wing stubs
			for side: float in [-1.0, 1.0]:
				var wing := MeshInstance3D.new()
				var wm := PrismMesh.new(); wm.size = Vector3(0.12, 0.15, 0.05)
				wing.mesh = wm; wing.material_override = dark_mat
				wing.position = Vector3(side * 0.22, 0.18, 0.08)
				wing.rotation.z = side * deg_to_rad(50)
				add_child(wing)

		"turtle":
			# Shell dome
			var shell := MeshInstance3D.new()
			var sm := SphereMesh.new(); sm.radius = 0.20; sm.height = 0.22
			shell.mesh = sm; shell.material_override = _felt_mat(Color(0.30, 0.52, 0.28))
			shell.position = Vector3(0, 0.15, 0.08)
			shell.scale = Vector3(1.0, 0.72, 0.88)
			add_child(shell)

		"penguin":
			# White tummy patch
			var tummy := MeshInstance3D.new()
			var tm := SphereMesh.new(); tm.radius = 0.13; tm.height = 0.22
			tummy.mesh = tm; tummy.material_override = belly_mat
			tummy.position = Vector3(0, 0.12, -0.155)
			tummy.scale = Vector3(0.9, 1.0, 0.35)
			add_child(tummy)

		"lamb":
			# Fluffy cloud body texture — add extra white spheres around body
			for fi: int in range(8):
				var fluff := MeshInstance3D.new()
				var fm := SphereMesh.new(); fm.radius = 0.085; fm.height = 0.095
				fluff.mesh = fm; fluff.material_override = body_mat
				var angle := fi * TAU / 8.0
				fluff.position = Vector3(cos(angle) * 0.14, 0.10 + sin(float(fi)) * 0.03, sin(angle) * 0.13)
				add_child(fluff)
