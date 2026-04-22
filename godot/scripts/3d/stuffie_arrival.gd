extends Node3D

## Stuffie arrival celebration effect.
## Call play() after positioning this node at the spawn location.
## Auto-queues free after animation completes.

const STAR_SYMBOLS := ["✦", "★", "♥", "✦", "★", "♥", "✨", "⭐"]


func _ready() -> void:
	play()


func play() -> void:
	# ── Rising glow sphere ────────────────────────────────────────────────────
	var sphere_inst := MeshInstance3D.new()
	var sphere_mesh := SphereMesh.new()
	sphere_mesh.radius = 0.18
	sphere_mesh.height = 0.36
	sphere_inst.mesh = sphere_mesh
	var glow_mat := StandardMaterial3D.new()
	glow_mat.albedo_color              = Color(1.0, 0.88, 0.35, 0.0)
	glow_mat.emission_enabled          = true
	glow_mat.emission                  = Color(1.0, 0.82, 0.25)
	glow_mat.emission_energy_multiplier = 2.5
	glow_mat.transparency              = BaseMaterial3D.TRANSPARENCY_ALPHA
	sphere_inst.material_override      = glow_mat
	add_child(sphere_inst)
	sphere_inst.scale = Vector3.ZERO

	var st := create_tween()
	st.tween_property(sphere_inst, "scale", Vector3(2.2, 2.2, 2.2), 0.35) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	st.tween_property(sphere_inst, "scale", Vector3(0.0, 0.0, 0.0), 0.55) \
		.set_trans(Tween.TRANS_CUBIC)
	st.parallel().tween_property(glow_mat, "albedo_color:a", 0.0, 0.55)

	# ── Spinning ring of stars ────────────────────────────────────────────────
	for i in range(8):
		var lbl := Label3D.new()
		lbl.text     = STAR_SYMBOLS[i]
		lbl.font_size = 36
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.modulate  = Color(
			0.95 + randf() * 0.05,
			0.70 + randf() * 0.28,
			0.15 + randf() * 0.25
		)
		add_child(lbl)
		lbl.position = Vector3.ZERO

		var angle: float = (TAU / 8.0) * float(i)
		var r: float     = 0.55 + randf() * 0.35
		var target_pos := Vector3(
			cos(angle) * r,
			0.55 + randf() * 0.45,
			sin(angle) * r
		)
		var lt := lbl.create_tween()
		lt.tween_property(lbl, "position", target_pos, 0.6) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		lt.parallel().tween_property(lbl, "rotation:y", TAU, 0.6)
		lt.tween_property(lbl, "modulate:a", 0.0, 0.45)
		lt.tween_callback(lbl.queue_free)

	# ── Bouncing height pulse (affects this node's position) ──────────────────
	var bt := create_tween()
	bt.tween_property(self, "position:y", position.y + 0.5, 0.28) \
		.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	bt.tween_property(self, "position:y", position.y, 0.22) \
		.set_trans(Tween.TRANS_BOUNCE)
	bt.tween_property(self, "position:y", position.y + 0.22, 0.18)
	bt.tween_property(self, "position:y", position.y, 0.14) \
		.set_trans(Tween.TRANS_BOUNCE)

	# ── Cascade of floating hearts ─────────────────────────────────────────────
	for j in range(5):
		await get_tree().create_timer(0.08 * float(j)).timeout
		var heart := Label3D.new()
		heart.text     = "♥"
		heart.font_size = 28 + randi() % 20
		heart.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		heart.modulate  = Color(1.0, 0.45 + randf() * 0.4, 0.55 + randf() * 0.3)
		get_parent().add_child(heart) if get_parent() else add_child(heart)
		heart.global_position = global_position + Vector3(
			randf_range(-0.4, 0.4), 0.3, randf_range(-0.4, 0.4)
		)
		var ht := heart.create_tween()
		ht.tween_property(heart, "position:y", heart.position.y + 1.4, 1.2) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		ht.parallel().tween_property(heart, "modulate:a", 0.0, 1.2).set_delay(0.5)
		ht.tween_callback(heart.queue_free)

	# ── Auto-free this effect node ─────────────────────────────────────────────
	await get_tree().create_timer(2.4).timeout
	queue_free()
