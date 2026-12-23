shader_type spatial;
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec4 trail_rect = vec4(-64.0, -70.0, 128.0, 128.0);
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
global uniform float g_night;
uniform vec3 sky_low : source_color = vec3(0.9, 0.8, 0.75);
uniform vec3 sky_high : source_color = vec3(0.45, 0.6, 0.85);
varying vec3 wp;
vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float cracks(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	float a = 8.0; float b = 8.0;
	for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
		vec2 g = vec2(float(x), float(y));
		float d = length(g + h2(i + g) - f);
		if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
	}
	return smoothstep(0.035, 0.0, b - a);
}
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 nz = texture(noise_tex, wp.xz * 0.06).rg;
	vec2 w = wp.xz + (nz - 0.5) * 2.2;
	float c = cracks(w * 0.33) * 0.55 + cracks(w * 0.9 + 7.0) * 0.18;
	float frost = smoothstep(0.45, 0.8, texture(noise_tex, wp.xz * 0.11 + 0.3).r);
	float d = texture(trail, (wp.xz - trail_rect.xy) / trail_rect.zw).r;
	vec3 col = mix(vec3(0.16, 0.36, 0.52), vec3(0.34, 0.58, 0.72), nz.x);
	col = mix(col, vec3(0.80, 0.88, 0.95), clamp(c + frost * 0.5 + d * 0.75, 0.0, 0.95));
	ALBEDO = col * 0.85;
	ROUGHNESS = 0.35;
	SPECULAR = 0.5;
	vec3 wv = normalize(CAMERA_POSITION_WORLD - wp);
	float fr = pow(1.0 - clamp(wv.y, 0.0, 1.0), 3.0);
	vec3 refl = mix(sky_low, sky_high, clamp(wv.y * 1.6, 0.0, 1.0));
	EMISSION = refl * (0.05 + 0.55 * fr) * (1.0 - 0.6 * clamp(c + frost * 0.5 + d, 0.0, 1.0));
}
