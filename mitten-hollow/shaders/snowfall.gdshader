shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// Flakes live in a box that wraps around the camera, so it always snows where you are.
uniform float amount = 0.7;
uniform vec3 box = vec3(34.0, 16.0, 34.0);
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
varying float al;
void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	vec3 base = r.xyz * box;
	float sp = 0.55 + r.w * 0.6;
	base.y -= TIME * sp;
	base.x += TIME * 0.35 + sin(TIME * (0.5 + r.w) + r.x * 40.0) * 0.45;
	base.z += cos(TIME * (0.4 + r.w * 0.7) + r.z * 40.0) * 0.45;
	vec3 c = CAMERA_POSITION_WORLD;
	vec3 p = mod(base - c, box) - box * 0.5 + c;
	float d = length(p - c);
	float s = 0.016 + 0.022 * fract(r.w * 7.31);
	al = smoothstep(0.7, 2.5, d) * (1.0 - smoothstep(box.x * 0.36, box.x * 0.5, d)) * step(fract(r.w * 13.7), amount);
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0) + vec4(VERTEX.xy * s * 2.0, 0.0, 0.0));
}
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	ALBEDO = clamp(g_ambient.rgb * 0.9 + g_sun.rgb * 0.5, 0.0, 1.3);
	ALPHA = smoothstep(1.0, 0.25, r) * al * 0.85;
}
