shader_type spatial;
// The snow blanket. The mesh is made of 25 cm steps; the top 9 cm are finer still: 6 cm micro-cubes, pressed down
// wherever the live "trail" texture says someone walked. The eye ray is walked through them, so prints have real walls.
#include "res://shaders/matter.gdshaderinc"
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D slope : filter_linear, repeat_disable;
uniform vec4 slope_rect;
uniform vec4 trail_rect = vec4(-64.0, -70.0, 128.0, 128.0);
varying vec3 wp0;
varying vec3 wn0;
varying float sunny;
varying vec3 cast_ink;
varying float cast;
varying float soak;               // how much sun soaks through the snow
varying float crust;              // smooth, wind-polished patches: 0 powder, 1 polished
const float TX = 0.0625;
float press(vec2 c) {                                           // how deep this micro-cube has been pushed, in metres
	vec2 uv = ((c + 0.5) * TX - trail_rect.xy) / trail_rect.zw;
	float d = textureLod(trail, uv, 0.0).r;
	float speck = hash3(vec3(c, 4.0));
	return floor(clamp(d * 1.35 + (speck - 0.5) * 0.22 * step(0.05, d), 0.0, 1.0) * 3.0 + 0.25) * 0.03 + (speck > 0.992 ? 0.03 : 0.0);
}
// Wind has been over it: ripples about two hands apart, crooked, steeper on the lee side, and not everywhere.
float ripples(vec2 p) {
	float calm = smoothstep(0.44, 0.62, nz2(p * 0.017 + 0.37)); float a = dot(p, vec2(12.5, 5.0)) + (nz(p * 0.040) - 0.5) * 24.0;
	return calm * (0.5 + 0.5 * sin(a + 0.6 * sin(a))) * (0.55 + 0.9 * nz(p * vec2(0.06, 0.16) + 0.6)) + (nz2(p * vec2(0.30, 0.75)) - 0.5) * 0.35;
}
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn0 = NORMAL; }
void fragment() {
	vec3 N = normalize(wn0); float dist = length(VERTEX);
	float ts = texel_for(TX, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 p = wp0; float depth = 0.0;
	if (N.y > 0.5 && dist < 26.0) {
		vec3 rd = normalize(wp0 - CAMERA_POSITION_WORLD); rd.y = min(rd.y, -0.03);
		vec2 dir = rd.xz + vec2(1e-5); vec2 inv = TX / abs(dir); vec2 c = floor(wp0.xz / TX);
		vec2 sg = sign(dir); vec2 tn = (c + max(sg, 0.0) - wp0.xz / TX) * TX / dir; float t = 0.0;
		for (int i = 0; i < 14; i++) {
			float D = press(c);
			if (-rd.y * t > D + 0.0005) { depth = -rd.y * t; p = wp0 + rd * t; break; }   // met the wall of a higher cube
			float hitt = D / -rd.y; float te = min(tn.x, tn.y);
			if (hitt <= te) { depth = D; p = wp0 + rd * hitt; N = vec3(0.0, 1.0, 0.0); break; }
			t = te; depth = -rd.y * t; p = wp0 + rd * t;
			if (tn.x < tn.y) { c.x += sg.x; tn.x += inv.x; N = vec3(-sg.x, 0.0, 0.0); } else { c.y += sg.y; tn.y += inv.y; N = vec3(0.0, 0.0, -sg.y); }
		}
	}
	vec3 sp = face_snap(p, N, ts); float b = grain(face_px(sp, N, ts));
	float h = hash3(floor(sp / TX - N * 0.5 + 0.01));
	float d = clamp(depth / 0.09, 0.0, 1.0);
	int W = words_at(SCREEN_UV.x); cast = (W & CAST) != 0 ? 1.0 : 0.0; soak = (W & THROUGH) != 0 ? 1.0 : 0.0;
	vec3 col = vec3(0.81, 0.848, 0.925); float wave = 0.0; float far = smoothstep(20.0, 46.0, dist); float top_ = step(0.5, N.y) * (1.0 - d);
	if ((W & NOISE) != 0) {
		float broad = floor(nz(floor(sp.xz * 2.0) / 2.0 * 0.05) * 6.0) / 6.0; col = mix(vec3(0.76, 0.81, 0.92), vec3(0.86, 0.885, 0.93), broad) * (0.985 + 0.022 * floor(h * 3.0) / 2.0);
		wave = ripples(sp.xz); col *= 1.0 + (floor(clamp(wave, 0.0, 1.0) * 5.0 + h * 0.6) / 5.0 - 0.45) * vec3(0.10, 0.075, 0.034) * top_ * (1.0 - far);
	}
	col = mix(col, vec3(0.50, 0.63, 0.88), d * 0.55);
	col *= 1.0 - 0.04 * cube_edge(p, N, TX, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 lit_ = N; vec3 up = sp; up.y = wp0.y;                    // light it from the surface, so the shallow relief never shadows itself wrongly
	if (N.y > 0.5) { vec2 sl = texture(slope, (sp.xz - slope_rect.xy) / slope_rect.zw).rg; lit_ = normalize(vec3(sl.x, sqrt(max(0.05, 1.0 - dot(sl, sl))), sl.y)); }
	vec3 flat_ = lit_;
	if ((W & BUMP) != 0 && top_ > 0.0 && far < 1.0) { // each little square leans the way the ripple does
		float w0 = ripples(sp.xz); vec2 dw = vec2(ripples(sp.xz + vec2(ts, 0.0)), ripples(sp.xz + vec2(0.0, ts))) - w0;
		lit_ = normalize(lit_ - vec3(dw.x, 0.0, dw.y) * (0.026 / ts) * top_ * (1.0 - far));
	}
	crust = (W & ROUGH) != 0 ? smoothstep(0.50, 0.66, nz(sp.xz * 0.031 + 0.71) + (h - 0.5) * 0.10) * top_ : -1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(lit_, 0.0)).xyz);
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(up + N * 0.01, 1.0)).xyz;
	sunny = 1.0;
	if (cast > 0.5) { // the lee side of a drift: ask for the sun just beyond it, for the light that comes through
		sunny = soak > 0.5 && N.y < 0.5 && depth <= 0.0 && dot(N, g_sun_dir) < 0.0 ? rt_sun(up + g_sun_dir * 0.38, g_sun_dir, b) : rt_sun(up, vec3(0.0, 1.0, 0.0), b); }
	bool gaps = (W & GAPS) != 0; float pit = gaps ? 1.0 - 0.45 * d : 1.0; float near_ = gaps ? rt_dyn_shade(up, vec3(0.0, 1.0, 0.0)) : 1.0; vec3 gn = N.y > 0.5 ? N : normalize(N + vec3(0.0, 0.6, 0.0));
	vec3 gi = (gaps ? rt_gi(up, gn, b, dist) : rt_flat(gn)) * near_ * pit * clamp(1.0 + 1.1 * dot(lit_ - flat_, g_sun_dir), 0.5, 1.5); vec3 lamps = rt_lamps(up, N.y > 0.5 ? N : normalize(N + vec3(0.0, 0.5, 0.0)), b);
	float pen = ink_reach(up) * (1.0 - smoothstep(24.0, 60.0, dist));
	cast_ink = vec3(0.0);
	if (pen > 0.01) {
		float lit = clamp(sunny * max(dot(lit_, g_sun_dir) + 0.15, 0.0) * 3.0 * smoothstep(0.02, 0.2, lum(g_sun.rgb)) + lum(lamps) * 1.6, 0.0, 1.0);
		float it = texel_for(TX * 0.25, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
		col = ink_on(col, pen * 0.8 * ink(p, N, it, (1.0 - lit) * (0.46 + 0.5 * (1.0 - near_) + 0.22 * d) + 0.45 * (1.0 - near_), 8));
		cast_ink = gi * ink_ready(p, N, it) * pen * 0.42 * sunny;
	}
	ALBEDO = col; ROUGHNESS = 0.92; SPECULAR = 0.12;
	IRRADIANCE = vec4(gi, 1.0);
	EMISSION = col * lamps * pit;
	// light seeps through the walls of a print, a little blue
	EMISSION += vec3(0.10, 0.22, 0.42) * d * (1.0 - abs(N.y)) * (g_sun.rgb * 0.35 + gi * 0.3) * soak;
	// ice-crystal glints: single bright pixels that switch on as you move
	vec3 vd = normalize(CAMERA_POSITION_WORLD - wp0);
	float tw = fract(h * 57.0 + dot(vd, vec3(3.1, 5.7, 4.3)) * (1.5 + h));
	EMISSION += g_sun.rgb * step(0.975, h) * step(0.90, tw) * sunny * (1.0 - smoothstep(5.0, 14.0, dist)) * (1.0 - d) * 1.1;
}
void light() {
	float nl = dot(NORMAL, LIGHT); float a = sunny * mix(1.0, ATTENUATION, cast);
	vec3 wrap = mix(vec3(0.10), vec3(0.10, 0.15, 0.27), soak); vec3 w = clamp((vec3(nl) + wrap) / (1.0 + wrap), vec3(0.0), vec3(1.0));     // blue travels furthest through snow
	w += soak * vec3(0.16, 0.24, 0.36) * clamp(-nl, 0.0, 1.0);
	DIFFUSE_LIGHT += w * a * LIGHT_COLOR / PI - cast_ink * (1.0 - ATTENUATION) * cast;
	if (crust >= 0.0) { SPECULAR_LIGHT += mix(0.018, 0.045, crust) * gloss(NORMAL, VIEW, LIGHT, mix(0.80, 0.36, crust)) * a * LIGHT_COLOR; }
}
