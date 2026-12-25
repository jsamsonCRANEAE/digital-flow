shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, depth_draw_never;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float seed = 0.0;
global uniform float g_night;
global uniform float g_salt;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 toc = normalize(vec3(CAMERA_POSITION_WORLD.x - o.x, 0.0, CAMERA_POSITION_WORLD.z - o.z));
	vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), toc));
	float sc = length(MODEL_MATRIX[0].xyz); float sy = length(MODEL_MATRIX[1].xyz);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(o + r * VERTEX.x * sc + vec3(0.0, VERTEX.y * sy, 0.0), 1.0);
}
void fragment() {
	vec2 uv = (floor(vec2(UV.x, 1.0 - UV.y) * vec2(20.0, 26.0)) + 0.5) / vec2(20.0, 26.0);
	float n = texture(noise_tex, vec2(uv.x * 0.35 + seed, uv.y * 0.3 - TIME * 0.55)).r;
	float n2 = texture(noise_tex, vec2(uv.x * 0.9 - seed, uv.y * 0.6 - TIME * 0.95)).g;
	float x = (uv.x - 0.5) * 2.0 + (n - 0.5) * 0.9 * uv.y;
	float shape = 1.0 - abs(x) / max(0.02, 0.72 * (1.0 - uv.y) + 0.05) ;
	float f = clamp(shape * 1.5 - uv.y * 0.55 + (n2 - 0.5) * 0.95, 0.0, 1.0) * smoothstep(0.0, 0.1, uv.y) * smoothstep(1.0, 0.7, uv.y);
	vec3 col = mix(vec3(0.95, 0.20, 0.03), vec3(1.0, 0.62, 0.14), smoothstep(0.1, 0.55, f));
	col = mix(col, vec3(1.0, 0.92, 0.62), smoothstep(0.55, 1.0, f));
	col = mix(col, mix(vec3(0.05, 0.35, 0.75), mix(vec3(0.10, 0.85, 0.45), vec3(0.75, 1.0, 0.85), smoothstep(0.55, 1.0, f)), smoothstep(0.1, 0.55, f)), g_salt);
	f = floor(f * 5.0 + 0.4) / 5.0; ALBEDO = col * f * mix(1.15, 0.55, g_night);
}
