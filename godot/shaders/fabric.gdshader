// Fabric / Felt Surface Shader
// Creates the look of handcrafted felt/plush fabric with:
//  - Visible fiber detail (normal map simulation)
//  - Soft anisotropic lighting
//  - Slight color variation (weave pattern)
//  - Subsurface-scatter-like softness

shader_type spatial;
render_mode diffuse_burley, specular_toon;

uniform vec4 base_color : source_color = vec4(0.9, 0.85, 0.80, 1.0);
uniform vec4 secondary_color : source_color = vec4(0.82, 0.76, 0.70, 1.0);
uniform float fiber_scale : hint_range(1.0, 80.0) = 30.0;
uniform float fiber_strength : hint_range(0.0, 1.0) = 0.35;
uniform float roughness : hint_range(0.0, 1.0) = 0.92;
uniform float softness : hint_range(0.0, 1.0) = 0.6;
uniform sampler2D texture_albedo : source_color, hint_default_white;
uniform sampler2D texture_normal : hint_normal;

// Simple hash for procedural fiber
float hash(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 19.19);
	return fract(p.x * p.y);
}

// Soft fabric normal perturbation
vec3 fabric_normal(vec2 uv, float scale) {
	float h0 = hash(floor(uv * scale));
	float h1 = hash(floor(uv * scale + vec2(1.0, 0.0)));
	float h2 = hash(floor(uv * scale + vec2(0.0, 1.0)));
	float dx = h1 - h0;
	float dy = h2 - h0;
	return normalize(vec3(-dx * fiber_strength, -dy * fiber_strength, 1.0));
}

void fragment() {
	vec2 uv = UV;

	// Sample textures
	vec4 tex_color = texture(texture_albedo, uv);
	vec3 tex_normal = texture(texture_normal, uv).rgb * 2.0 - 1.0;

	// Weave pattern — alternating subtle color bands
	float weave_x = step(0.5, fract(uv.x * fiber_scale * 0.5));
	float weave_y = step(0.5, fract(uv.y * fiber_scale * 0.5));
	float weave = mod(weave_x + weave_y, 2.0);
	vec3 woven_color = mix(base_color.rgb, secondary_color.rgb, weave * 0.25);
	woven_color *= tex_color.rgb;

	// Fiber normal perturbation
	vec3 fiber_n = fabric_normal(uv, fiber_scale);
	vec3 combined_normal = normalize(tex_normal + fiber_n * 0.5);

	// Soft edge darkening (plush edge falloff)
	float edge_factor = 1.0 - pow(abs(dot(NORMAL, VIEW)), 0.4) * softness * 0.5;

	ALBEDO    = woven_color * edge_factor;
	ROUGHNESS = roughness;
	NORMAL_MAP = combined_normal * 0.5 + 0.5;
	SPECULAR  = 0.05;
}
