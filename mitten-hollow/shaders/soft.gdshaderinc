// Every handmade thing, cube by cube. COLOR = tint (a = how much ink it takes), UV.x = cube size, UV.y = what it is made of and which way is out,
// UV2.x = glow, UV2.y = how much snow settles. One light sample per cube face: that is what makes it read as pixels.
#include "res://shaders/matter.gdshaderinc"
#include "res://shaders/meadow.gdshaderinc"
uniform float fuzz = 0.5;
#ifdef CUT
uniform vec2 cut = vec2(-1e6, 1e6);      // from where to where it is drawn, in the world's metres (soft_cut.gdshader)
#endif
uniform float snowed = 0.0;
uniform vec3 tint : source_color = vec3(1.0);
// Things that stand outside all year (Season.coat): what comes out when their snow goes. 0 = it is not that kind of snow; 1 = a roof with grass on it, and boxes of
// flowers under the windows; 2 = whatever it lay on, `under`; 3 = the striped tent of the stable; 4 = snow that somebody has packed, rolled or built with: hay in
// summer, leaves in autumn (stuff.gd).
uniform int thaws = 0;
uniform vec3 under : source_color = vec3(0.5);
uniform int under_is = 1;
uniform vec4 pot = vec4(0.0, 0.0, -1.0, 99.0);          // a chimney: x, z, half as wide, and from how high up
uniform float sill = -9.0;                              // below this it is a window box
varying vec3 lp;
varying vec3 ln;
varying vec3 out_;               // the round shape the cubes stand for
varying flat int made;
varying float sunny;
varying float cast;              // 0 = no shadows, 1 = shadows
varying float thin;              // how much sun comes through from behind
varying vec4 shine;              // colour of the highlight, a = roughness
void vertex() {
	lp = VERTEX; ln = NORMAL; int q = int(UV.y + 0.5); made = (q >> 15) & 31; int k = q & 32767;
	out_ = k == 0 ? NORMAL : vec3(float(k & 31), float((k >> 5) & 31), float((k >> 10) & 31)) / 15.0 - 1.0;
}
// A cap of snow, cube by cube, when it is not one. Says what it is made of now.
vec3 bared(vec3 cell, vec3 at, vec3 wp, vec3 n, float h, out int is) {
	if (thaws == 1 && !(abs(at.x - pot.x) < pot.z && abs(at.z - pot.y) < pot.z && at.y > pot.w)) {
		float two = hash3(cell + 5.0); float k = season_new(wp.xz); bool box_ = at.y < sill; int now_ = season_now(k); is = 13;
		float many = box_ ? 0.48 : (now_ == 3 ? 0.10 : 0.02) + 0.20 * smoothstep(0.52, 0.72, nz2(wp.xz * 0.085 + 0.2)); float pick = hash3(cell + 11.0);
		if (two < many && n.y > -0.5 && (box_ || n.y > 0.5)) { is = 0; return now_ == 3 && !box_ ? leaf_col(pick) : bloom_col(1, floor(pick * 3.99), now_) * (box_ && pick > 0.55 ? vec3(1.0, 0.42, 0.42) : vec3(1.0)); }
		vec3 g = mix(season_tone(DEEP_, k), season_tone(LUSH, k), clamp(smoothstep(0.3, 0.7, nz(wp.xz * 0.045 + wp.y * 0.02)) * 0.6 + (h - 0.5) * 0.9 + 0.25, 0.0, 1.0)); g = mix(g, season_tone(DRY, k), step(1.0 - 0.22 * (box_ ? 0.0 : 1.0), pick));
		return n.y > 0.5 || box_ ? g : mix(g * 0.70, EARTH * 0.9, step(0.88, pick));
	}
	if (thaws == 3) { float a = floor(mod(atan(at.z, at.x) / 6.28318 * 16.0 + 16.0, 2.0)); is = 10; return (a < 0.5 ? vec3(0.700, 0.300, 0.440) : vec3(0.400, 0.300, 0.680)) * (0.95 + 0.1 * h); }
	if (thaws == 1) { is = 4; return vec3(0.300, 0.220, 0.205) * (0.86 + 0.28 * h); }
	is = under_is; return under * (0.90 + 0.2 * h);
}
void fragment() {
#ifdef VEIL
	vec4 me = FOCUS(CAMERA_VISIBLE_LAYERS); if (PROJECTION_MATRIX[3][3] < 0.5 && rt_veil(VERTEX, (VIEW_MATRIX * vec4(me.xyz, 1.0)).xyz, me.w) <= grain(ivec2(FRAGCOORD.xy / 3.0))) { discard; }
#endif
#ifdef CUT
	float along_ = (MODEL_MATRIX * vec4(lp, 1.0)).x; if (along_ < cut.x || along_ > cut.y) { discard; }
#endif
	vec3 N = normalize(ln); float dist = length(VERTEX); float s = max(UV.x, 0.005); float big = length(MODEL_MATRIX[1].xyz);
	float ts = texel_for(s, dist / big, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(lp, N, ts); vec3 cell = floor(sp / s - N * 0.5 + 0.01);
	vec3 wp = (MODEL_MATRIX * vec4(sp, 1.0)).xyz; vec3 wn = normalize((MODEL_MATRIX * vec4(N, 0.0)).xyz);
	float h = hash3(cell); float b = grain(face_px(sp, N, ts));
	vec3 col = pow(COLOR.rgb, vec3(1.72)) * tint;
	col = mix(vec3(dot(col, vec3(0.3, 0.6, 0.1))), col, 1.02) * (0.965 + 0.07 * floor(h * 3.0) / 2.0);
#ifdef FOOD
	col = cooked(col, cell, N, sp);
#endif
	bool lies = true; int stuff_ = made;      // is the snow that fell on this spot still there?
	if (thaws == 4) {
		if (!season_idle() && COLOR.r > 0.82 && COLOR.b > COLOR.r + 0.03 && tint.r + tint.g + tint.b > 2.9 && UV2.x < 0.05) {
			vec3 is = season_parts(wp.xz) * (1.0 - step(0.5, season_hill(wp.xz)));
			if (is.y > 0.5) { stuff_ = 6; lies = false; col = mix(vec3(0.46, 0.31, 0.08), vec3(0.80, 0.62, 0.22), clamp(h * 0.8 + 0.25 * hash3(cell + 5.0), 0.0, 1.0)); if (h > 0.93) { col = vec3(0.34, 0.42, 0.10); } }
			else if (is.z > 0.5) { stuff_ = 13; lies = false; col = leaf_col(h) * (0.80 + 0.35 * hash3(cell + 5.0)); }
		}
	}
	else if (thaws > 0 && !season_idle()) { float keeps = season_things(wp.xz); lies = keeps > 0.001 && smoothstep(0.2, 0.8, nz(wp.xz * 0.05 + vec2(wp.y * 0.05, 0.3))) + (h - 0.5) * 0.06 < keeps && !(lp.y < sill && keeps < 0.6); if (made == SNOWY && !lies) { col = bared(cell, lp, wp, wn, h, stuff_); } }
	float sn = UV2.y > 0.05 && lies ? step(h, wn.y > 0.5 ? 0.5 + 0.6 * UV2.y : 0.62 * UV2.y) : 0.0;
	if (snowed > 0.0) { sn = max(sn, step(hash3(cell + 7.0), snowed * (0.55 + 0.45 * wn.y))); }      // (without the question, a few cubes whose number is exactly 0 are white all year round)
	col = mix(col, vec3(0.80, 0.84, 0.92) * (0.95 + 0.05 * h), sn);
	cast = 0.0; thin = 0.0; shine = vec4(0.0, 0.0, 0.0, 1.0); sunny = 0.0;
	if (CAMERA_VISIBLE_LAYERS == uint(2)) { // your twin in the ice: the same cubes, more simply lit
		if (twin_hidden(CAMERA_POSITION_WORLD, wp)) { discard; }
		ALBEDO = vec3(0.0); IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0); EMISSION = twin_light(col, wp, wn, UV2.x);
	} else {
		int W = words_at(SCREEN_UV.x); int k = sn > 0.5 ? SNOWY : stuff_; vec4 na = NATURE[k];
		float it = texel_for(s * 0.25, dist / big, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
		float close = na.x + na.y > 0.0 && it < s * 0.75 ? smoothstep(2.5, 6.0, s * big * abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y * 0.5 / max(dist, 0.01)) : 0.0;
		vec3 mn = wn; vec3 fp = face_snap(lp, N, it); vec3 tx; vec3 ty; bool end; vec2 g = on_face(fp, N, k, tx, ty, end); float seed = hash3(vec3(floor(dot(fp, abs(N)) / s + 0.5), 1.0, float(k))) * 5.0; float up = 0.5;
		if (close > 0.0 && (W & (NOISE | BUMP)) != 0) {
			up = relief(k, g, it, end, seed);
			if ((W & NOISE) != 0) { col *= 1.0 + na.y * close * (up - 0.5) * 2.0; }
			if ((W & BUMP) != 0) {
				vec2 sl = vec2(relief(k, g + vec2(it, 0.0), it, end, seed), relief(k, g + vec2(0.0, it), it, end, seed)) - up;
				mn = normalize((MODEL_MATRIX * vec4(N - (tx * sl.x + ty * sl.y) * na.x * close, 0.0)).xyz);
			}
		}
		col *= 1.0 - 0.10 * cube_edge(lp, N, s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
		vec3 round_ = normalize((MODEL_MATRIX * vec4(out_, 0.0)).xyz); vec3 V = normalize(CAMERA_POSITION_WORLD - wp); cast = (W & CAST) != 0 ? 1.0 : 0.0;
		// a scarf, a flag, an ear: the side in shade asks for the sun behind it
		thin = (W & THROUGH) != 0 ? na.w : 0.0; bool away = dot(wn, g_sun_dir) < 0.0;
		sunny = cast < 0.5 ? 1.0 : (thin > 0.0 && away ? rt_sun(wp + g_sun_dir * 0.10, g_sun_dir, b) : rt_sun(wp, wn, b));
		vec3 gi = (W & GAPS) != 0 ? rt_gi(wp, wn, b, dist) : rt_flat(wn); vec3 lamps = rt_lamps(wp, mn, b);
		gi *= clamp(1.0 + 0.9 * (mn.y - wn.y) + 0.7 * dot(mn - wn, g_sun_dir), 0.3, 1.8);     // the grain shows in the shade too
		float pen = ink_reach(wp) * (1.0 - smoothstep(22.0, 46.0, dist)) * (1.0 - min(1.0, UV2.x * 4.0)) * COLOR.a * (rt_home(wp) ? 0.18 : 1.0);
		if (pen > 0.01) {
			float lit = clamp(sunny * max(dot(wn, g_sun_dir), 0.0) * 2.4 * smoothstep(0.02, 0.2, lum(g_sun.rgb)) + lum(lamps) * 1.6, 0.0, 1.0);
			col = ink_on(col, pen * ink(lp, N, it, (1.0 - lit) * (0.52 + 0.55 * clamp(0.55 - 0.55 * wn.y + 0.25 * (1.0 - clamp(lum(gi) / (lum(g_ambient.rgb) + 0.05), 0.0, 1.0)), 0.0, 1.0)), 8));
		}
		vec3 more = vec3(0.0);
		if ((W & ROUGH) != 0) { // smooth or rough, and not the same all over
			float r = na.z; bool metal = k == BRASS || k == IRON;
			if (metal || k == 9 || k == 11 || k == 15) {
				float worn = smoothstep(0.46, 0.66, nz2(g * 1.6 + seed + 0.3)); if (metal) { r = mix(r, 0.72, worn); col = mix(col, col * vec3(0.66, 0.60, 0.56), worn * 0.8); } else { r = mix(r, r + 0.22, worn); }
				mn = normalize(mix(mn, round_, 0.72)); vec3 R = reflect(-V, mn); vec3 F = metal ? col : vec3(0.04 + 0.5 * pow(1.0 - clamp(dot(mn, V), 0.0, 1.0), 5.0));
				vec3 seen = rt_home(wp) ? home_light(wp) * 1.2 : (R.y > 0.0 ? rt_sky(R) : g_ambient.rgb * 0.5 + g_sun.rgb * 0.25);
				if (metal && dist < 24.0 && g_rt.y > 0.5) { int id; vec3 hn; vec3 o = wp + round_ * 0.05; float t = rt_trace(o, R, 24.0, 36, id, hn); if (t > 0.0) { seen = rt_hit_light(o + R * t, hn, id, b); } }
				more = seen * F * (1.0 - 0.75 * r) * (metal ? 1.0 : 0.8) * mix(1.0, clamp(lum(gi) / (lum(rt_flat(wn)) + 0.02), 0.0, 1.0), 0.7);
				if (metal) { col *= 0.45; more *= 1.25; }
				shine = vec4(F, r);
			} else { shine = vec4(vec3(k == SNOWY ? 0.03 : 0.022), r); }
		}
		ALBEDO = col; ROUGHNESS = 0.85; SPECULAR = 0.25;
		NORMAL = normalize((VIEW_MATRIX * vec4(mn, 0.0)).xyz);
		LIGHT_VERTEX = (VIEW_MATRIX * vec4(wp + wn * 0.004 + (thin > 0.4 && away ? g_sun_dir * 0.12 : vec3(0.0)), 1.0)).xyz;
		IRRADIANCE = vec4(gi, 1.0);
		EMISSION = col * lamps + pow(col, vec3(1.25)) * UV2.x * (0.55 + 2.4 * g_night) + more;
#ifdef FOOD
		EMISSION += col * fireside * (0.4 + 0.6 * g_night);
#endif
		if ((W & EDGE) != 0 && fuzz > 0.0) { // light caught in the fluff along the edge, most of it when the sun is behind
			float edge = pow(1.0 - clamp(dot(round_, V), 0.0, 1.0), 3.0) * (k >= 7 && k <= 9 ? 0.2 : 1.0); vec3 pale = col * 0.6 + 0.10;
			float back = edge * smoothstep(-0.25, 0.75, -dot(V, g_sun_dir)); vec3 glow = gi * 0.9;
			if (back > 0.03 && g_sun.a > 0.01) { glow += g_sun.rgb * back * 1.7 * (cast < 0.5 ? 1.0 : (away ? rt_sun(wp + round_ * 0.05 + g_sun_dir * 0.10, g_sun_dir, b) : sunny)); }
			EMISSION += pale * glow * edge * fuzz;
		}
	}
}
void light() {
	float nl = dot(NORMAL, LIGHT); float a = sunny * mix(1.0, ATTENUATION, cast);
	float w = clamp((nl + 0.12) / 1.12, 0.0, 1.0);
	DIFFUSE_LIGHT += w * a * LIGHT_COLOR / PI;
	if (thin > 0.0) { DIFFUSE_LIGHT += thin * (0.30 * clamp(-nl, 0.0, 1.0) + 0.85 * pow(clamp(-dot(VIEW, LIGHT), 0.0, 1.0), 3.0) * clamp(0.6 - nl, 0.0, 1.0)) * a * LIGHT_COLOR / PI * mix(vec3(1.0), vec3(1.25, 0.95, 0.80), 0.6); }
	if (shine.a < 0.99) { SPECULAR_LIGHT += shine.rgb * gloss(NORMAL, VIEW, LIGHT, shine.a) * a * LIGHT_COLOR; }
}
