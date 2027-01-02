shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// In spring they are petals, in autumn leaves, wherever that season has got to. On the hill it goes on snowing.
// Flakes live in a box that wraps around the camera, so it always snows where you are. `close` = the soft ones right by the lens.
#include "res://shaders/season.gdshaderinc"
uniform float amount = 0.7;
uniform float close = 0.0;
uniform float wind = 0.0;
uniform float big = 1.0;
uniform vec3 box = vec3(34.0, 16.0, 34.0);
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
varying flat float al;
varying flat vec4 kind;         // the colour of a petal or a leaf, and whether it is one
void vertex() {
	vec4 r = INSTANCE_CUSTOM; vec3 base = r.xyz * box; float sp = (0.55 + r.w * 0.6) * mix(1.0, 0.7, close);
	base.y -= TIME * sp;
	base.x += TIME * (0.35 + wind) + sin(TIME * (0.5 + r.w) + r.x * 40.0) * 0.45;
	base.z += cos(TIME * (0.4 + r.w * 0.7) + r.z * 40.0) * 0.45;
	vec3 c = CAMERA_POSITION_WORLD; vec3 p = mod(base - c, box) - box * 0.5 + c; float d = length(p - c);
	kind = vec4(0.0); float turn_ = 0.0;
	if (!season_idle()) {
		vec3 is = season_parts(p.xz) * (1.0 - step(0.5, season_hill(p.xz)));
		if (is.x + is.y + is.z > 0.5) { // lighter than snow: it sways, and turns over, and takes its time
			base = r.xyz * box; base.y -= TIME * sp * (is.z > 0.5 ? 0.85 : (is.y > 0.5 ? 0.16 : 0.55)); float w = TIME * (0.9 + r.w * 0.8) + r.x * 40.0; base.x += TIME * (0.25 + wind) + sin(w) * 0.55; base.z += cos(w * 0.8 + r.z * 9.0) * 0.55; p = mod(base - c, box) - box * 0.5 + c; d = length(p - c);
			float dice = fract(r.w * 29.0); turn_ = w * 1.3;
			kind = vec4(is.x * mix(vec3(0.96, 0.46, 0.62), vec3(1.00, 0.84, 0.90), dice) + is.y * vec3(1.00, 0.93, 0.62) + is.z * mix(vec3(0.80, 0.24, 0.05), vec3(0.95, 0.62, 0.10), dice), 1.0);
		}
	}
	float s = mix(0.018 + 0.022 * fract(r.w * 7.31), 0.016 + 0.020 * fract(r.w * 7.31), close);
	s *= big; if (kind.a > 0.5) { s *= mix(1.9, 1.3, close) * (kind.b < 0.63 && kind.g > 0.92 ? 0.5 : 1.0); }
	al = close > 0.5 ? smoothstep(0.35, 0.7, d) * smoothstep(1.7, 1.0, d) * 0.30 : smoothstep(0.7, 2.5, d) * (1.0 - smoothstep(box.x * 0.36, box.x * 0.5, d)) * step(fract(r.w * 13.7), amount) * 0.9;
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(p, 1.0) + vec4(mat2(vec2(cos(turn_), sin(turn_)), vec2(-sin(turn_), cos(turn_))) * (VERTEX.xy * vec2(1.0, mix(1.0, 0.35 + 0.5 * abs(sin(turn_ * 0.7)), kind.a))) * s * 2.0, 0.0, 0.0));
}
void fragment() {
	vec2 q = abs(UV - 0.5) * 2.0; float a;
	if (close > 0.5) { a = smoothstep(1.0, 0.72, max(max(q.x, q.y), (q.x + q.y) * 0.72)); }
	else { vec2 g = floor(q * 2.5); a = 1.0 - step(2.5, g.x + g.y); }
	ALBEDO = clamp(g_ambient.rgb * 0.9 + g_sun.rgb * 0.45, 0.0, 1.8); ALPHA = a * al;
	if (kind.a > 0.5) { ALBEDO *= kind.rgb; }
}
