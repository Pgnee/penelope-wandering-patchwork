// Golden Thread Shader — for Penelope's special golden seam
// Pulsing warm glow that reacts to mood level

shader_type spatial;
render_mode unshaded, cull_disabled;

uniform float mood_level : hint_range(0.0, 1.0) = 0.75;
uniform vec4 thread_color : source_color = vec4(1.0, 0.88, 0.25, 1.0);
uniform float pulse_speed : hint_range(0.5, 5.0) = 1.8;
uniform float glow_intensity : hint_range(0.0, 3.0) = 1.5;

void fragment() {
	float pulse = 0.7 + 0.3 * sin(TIME * pulse_speed);
	float mood_glow = mix(0.3, 1.0, mood_level);
	float final_glow = pulse * mood_glow * glow_intensity;
	ALBEDO = thread_color.rgb * final_glow;
	ALPHA  = thread_color.a;
	EMISSION = thread_color.rgb * final_glow * 0.8;
}
