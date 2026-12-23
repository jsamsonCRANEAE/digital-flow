// Every handmade thing, cube by cube. COLOR = tint (a = how much ink it takes), UV.x = cube size, UV2.x = glow, UV2.y = how much snow settles.
// One light sample per cube face: that is what makes it read as pixels.
#include "res://shaders/rt.gdshaderinc"
uniform float fuzz = 0.5;
uniform float snowed = 0.0;
uniform vec3 tint : source_color = vec3(1.0);
varying vec3 lp;
varying vec3 ln;
varying float sunny;
void vertex() { lp = VERTEX; ln = NORMAL; }
void fragment() {
#ifdef VEIL
	if (PROJECTION_MATRIX[3][3] < 0.5 && rt_veil(VERTEX, (VIEW_MATRIX * vec4(g_focus.xyz, 1.0)).xyz, g_focus.w) <= grain(ivec2(FRAGCOORD.xy / 3.0))) { discard; }
#endif
	vec3 N = normalize(ln); float dist = length(VERTEX); float s = max(UV.x, 0.005);
	float ts = texel_for(s, dist / length(MODEL_MATRIX[1].xyz), PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(lp, N, ts); vec3 cell = floor(sp / s - N * 0.5 + 0.01);
	vec3 wp = (MODEL_MATRIX * vec4(sp, 1.0)).xyz; vec3 wn = normalize((MODEL_MATRIX * vec4(N, 0.0)).xyz);
	float h = hash3(cell); float b = grain(face_px(sp, N, ts));
	vec3 col = pow(COLOR.rgb, vec3(1.72)) * tint;
	col = mix(vec3(dot(col, vec3(0.3, 0.6, 0.1))), col, 1.02) * (0.965 + 0.07 * floor(h * 3.0) / 2.0);
	float sn = UV2.y > 0.05 ? step(h, wn.y > 0.5 ? 0.5 + 0.6 * UV2.y : 0.62 * UV2.y) : 0.0;
	sn = max(sn, step(hash3(cell + 7.0), snowed * (0.55 + 0.45 * wn.y)));
	col = mix(col, vec3(0.80, 0.84, 0.92) * (0.95 + 0.05 * h), sn);
	col *= 1.0 - 0.10 * cube_edge(lp, N, s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	sunny = rt_sun(wp, wn, b);
	vec3 gi = rt_gi(wp, wn, b, dist); vec3 lamps = rt_lamps(wp, wn, b);
	float pen = ink_reach(wp) * (1.0 - smoothstep(22.0, 46.0, dist)) * (1.0 - min(1.0, UV2.x * 4.0)) * COLOR.a;
	if (pen > 0.01) {
		float lit = clamp(sunny * max(dot(wn, g_sun_dir), 0.0) * 2.4 * smoothstep(0.02, 0.2, lum(g_sun.rgb)) + lum(lamps) * 1.6, 0.0, 1.0);
		float it = texel_for(s * 0.25, dist / length(MODEL_MATRIX[1].xyz), PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
		col = ink_on(col, pen * ink(lp, N, it, (1.0 - lit) * (0.52 + 0.55 * clamp(0.55 - 0.55 * wn.y + 0.25 * (1.0 - clamp(lum(gi) / (lum(g_ambient.rgb) + 0.05), 0.0, 1.0)), 0.0, 1.0)), 8));
	}
	ALBEDO = col; ROUGHNESS = 0.85; SPECULAR = 0.25;
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(wp + wn * 0.004, 1.0)).xyz;
	IRRADIANCE = vec4(gi, 1.0);
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.0);
	EMISSION = col * lamps + pow(col, vec3(1.25)) * UV2.x * (0.55 + 2.4 * g_night) + (col * 0.5 + 0.04) * gi * rim * fuzz;
}
void light() {
	float w = clamp((dot(NORMAL, LIGHT) + 0.12) / 1.12, 0.0, 1.0);
	DIFFUSE_LIGHT += w * sunny * ATTENUATION * LIGHT_COLOR / PI;
}
