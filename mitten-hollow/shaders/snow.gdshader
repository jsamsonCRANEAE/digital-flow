shader_type spatial;
// The snow blanket: footprints come from a live "trail" texture that the game paints into.
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec4 trail_rect = vec4(-64.0, -70.0, 128.0, 128.0);
uniform float trail_px = 0.00024414;
global uniform vec4 g_ambient;
global uniform float g_night;
global uniform vec4 g_sun;
varying vec3 wp;
varying vec3 wn;

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = NORMAL;
}
void fragment() {
	vec2 uv = (wp.xz - trail_rect.xy) / trail_rect.zw;
	float inside = step(0.001, uv.x) * step(uv.x, 0.999) * step(0.001, uv.y) * step(uv.y, 0.999);
	float dist = length(VERTEX);
	float px = trail_px * 1.25;
	float d = texture(trail, uv).r * inside;
	float dx = (texture(trail, uv + vec2(px, 0.0)).r - texture(trail, uv - vec2(px, 0.0)).r) * inside;
	float dz = (texture(trail, uv + vec2(0.0, px)).r - texture(trail, uv - vec2(0.0, px)).r) * inside;
	vec2 b1 = texture(noise_tex, wp.xz * 0.035).rg - 0.5;
	vec2 b2 = texture(noise_tex, wp.xz * 0.21).rg - 0.5;
	vec2 b3 = texture(noise_tex, wp.xz * 1.3).rg - 0.5;
	float near = 1.0 - smoothstep(10.0, 45.0, dist);
	vec3 n = wn;
	n.xz += b1 * 0.38 + b2 * 0.2 + b3 * 0.16 * near;
	n.xz += vec2(dx, dz) * 1.5 * (0.35 + 0.65 * near);
	n = normalize(n);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 col = mix(vec3(0.78, 0.83, 0.93), vec3(0.86, 0.885, 0.93), clamp(b1.x + 0.5, 0.0, 1.0));
	col = mix(col, vec3(0.46, 0.60, 0.88), smoothstep(0.0, 1.0, d) * 0.62);
	ALBEDO = col;
	ROUGHNESS = 0.95;
	SPECULAR = 0.1;
	// ice-crystal glints
	vec2 cell = floor(wp.xz * 34.0);
	float h = hash(cell);
	vec3 vdir = normalize(CAMERA_POSITION_WORLD - wp);
	float tw = fract(h * 17.0 + dot(vdir, vec3(3.1, 5.7, 4.3)) * (1.5 + h));
	vec2 f = fract(wp.xz * 34.0) - 0.5;
	float gl = step(0.982, h) * smoothstep(0.82, 1.0, tw) * smoothstep(0.42, 0.0, length(f));
	EMISSION = g_sun.rgb * gl * (1.0 - smoothstep(6.0, 22.0, dist)) * 0.85 * (1.0 - d);
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.28) / 1.28, 0.0, 1.0);
	DIFFUSE_LIGHT += w * ATTENUATION * LIGHT_COLOR / PI;
}
