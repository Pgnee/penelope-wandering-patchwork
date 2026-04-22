// Coziness Warmth Shader — post-process style overlay
// Applied to the WorldEnvironment sky/ambient to tint the room warmer as coziness increases

shader_type canvas_item;

uniform float coziness : hint_range(0.0, 1.0) = 0.5;
uniform vec4 warm_tint : source_color = vec4(1.0, 0.88, 0.72, 1.0);

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	float warmth = coziness * 0.18;
	vec3 warmed = mix(base.rgb, base.rgb * warm_tint.rgb, warmth);
	COLOR = vec4(warmed, base.a);
}
