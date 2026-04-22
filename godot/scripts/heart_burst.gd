extends CPUParticles2D
## Big affection burst — soft puffy pink particles with a gentle fade-out ramp.


func _ready() -> void:
	emitting = false
	one_shot = true
	amount = 36
	lifetime = 1.1
	explosiveness = 0.85
	randomness = 0.35
	direction = Vector2(0, -1)
	spread = 75.0
	gravity = Vector2(0, -28)
	initial_velocity_min = 55.0
	initial_velocity_max = 140.0
	angular_velocity_min = -2.5
	angular_velocity_max = 2.5
	scale_amount_min = 3.5
	scale_amount_max = 7.0
	color = Color(1.0, 0.45, 0.62, 0.95)
	var grad := Gradient.new()
	grad.add_point(0.0, Color(1.0, 0.55, 0.72, 1.0))
	grad.add_point(0.45, Color(1.0, 0.35, 0.55, 0.85))
	grad.add_point(1.0, Color(1.0, 0.85, 0.92, 0.0))
	color_ramp = grad


func emit_burst() -> void:
	emitting = true
	await get_tree().create_timer(lifetime + 0.15).timeout
	queue_free()
