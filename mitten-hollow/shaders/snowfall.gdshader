shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// Flakes live in a box that wraps around the camera, so it always snows where you are. `close` = the soft ones right by the lens.
uniform float amount = 0.7;
uniform float close = 0.0;
uniform float wind = 0.0;
uniform float big = 1.0;
uniform vec3 box = vec3(34.0, 16.0, 34.0);
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
varying flat float al;
void vertex() {
	vec4 r = INSTANCE_CUSTOM; vec3 base = r.xyz * box; float sp = (0.55 + r.w * 0.6) * mix(1.0, 0.7, close);
	base.y -= TIME * sp;
	base.x += TIME * (0.35 + wind) + sin(TIME * (0.5 + r.w) + r.x * 40.0) * 0.45;
	base.z += cos(TIME * (0.4 + r.w * 0.7) + r.z * 40.0) * 0.45;
	vec3 c = CAMERA_POSITION_WORLD; vec3 p = mod(base - c, box) - box * 0.5 + c; float d = length(p - c);
	float s = mix(0.018 + 0.022 * fract(r.w * 7.31), 0.016 + 0.020 * fract(r.w * 7.31), close);
	s *= big;
	al = close > 0.5 ? smoothstep(0.35, 0.7, d) * smoothstep(1.7, 1.0, d) * 0.30 : smoothstep(0.7, 2.5, d) * (1.0 - smoothstep(box.x * 0.36, box.x * 0.5, d)) * step(fract(r.w * 13.7), amount) * 0.9;
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0) + vec4(VERTEX.xy * s * 2.0, 0.0, 0.0));
}
void fragment() {
	vec2 q = abs(UV - 0.5) * 2.0; float a;
	if (close > 0.5) { a = smoothstep(1.0, 0.72, max(max(q.x, q.y), (q.x + q.y) * 0.72)); }
	else { vec2 g = floor(q * 2.5); a = 1.0 - step(2.5, g.x + g.y); }
	ALBEDO = clamp(g_ambient.rgb * 0.9 + g_sun.rgb * 0.45, 0.0, 1.8); ALPHA = a * al;
}
