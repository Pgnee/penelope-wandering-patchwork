extends CPUParticles2D

## Reusable "cozy sparkle" burst.
## Add as a child of any node, call emit_burst() to fire a short particle
## spray, then auto-frees.

func _ready() -> void:
	emitting = false
	one_shot = true
	amount = 12
	lifetime = 0.6
	explosiveness = 0.9
	direction = Vector2(0, -1)
	spread = 60.0
	gravity = Vector2(0, 40)
	initial_velocity_min = 40.0
	initial_velocity_max = 80.0
	scale_amount_min = 2.0
	scale_amount_max = 4.0
	color = Color(1.0, 0.9, 0.5, 0.9)


func emit_burst() -> void:
	# Caller sets `global_position` on this node before calling.
	emitting = true
	await get_tree().create_timer(lifetime + 0.1).timeout
	queue_free()
