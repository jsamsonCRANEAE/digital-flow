// Shared by the pines you can shake (tree) and by everything planted in bulk (plant).
#include "res://shaders/matter.gdshaderinc"
#include "res://shaders/meadow.gdshaderinc"
// snow left, shake, phase, tint
#ifdef PER_TREE
instance uniform vec4 inst = vec4(1.0, 0.0, 0.0, 0.5);
#else
const vec4 inst = vec4(0.82, 0.0, 0.0, 0.5);
#endif
uniform float still = 0.0;
uniform float springy = 0.0;
uniform float grows = 0.0;       // the season these are the flowers of (meadow.gd): they come up with it, and go down with it
varying vec3 wp0;
varying vec3 wn0;
varying float sunny;
varying float cast;
varying flat float laden;        // how much snow this one carries today: all it can hold in winter, a little of it in a thaw
varying flat float dice;         // no two are quite the same
varying flat vec3 green;         // how much of a spring, a summer and an autumn it is where it stands
varying vec3 stem;               // from the trunk outwards: the round shape the needles stand for
void vertex() {
	wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn0 = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
	stem = wp0 - MODEL_MATRIX[3].xyz; stem.y = 0.35 * length(stem.xz) + 0.02;
	laden = 1.0; green = vec3(0.0); dice = 0.5;
	if (!season_idle()) {
		vec2 o = MODEL_MATRIX[3].xz; dice = hash3(vec3(floor(o * 4.0), 5.0)); float hill = season_hill(o); float stays = clamp(season_place(o).g * 0.9 + (dice - 0.62) * 0.55, 0.0, 1.0);
		laden = mix(season_white(g_season.x, stays, hill), season_white(g_season.y, stays, hill), season_new(o)); green = season_parts(o) * (1.0 - hill);
	}
	if (grows > 0.5) { float up = smoothstep(0.35, 1.0, grows < 1.5 ? green.x : (grows < 2.5 ? green.y : green.z)); VERTEX *= vec3(0.25 + 0.75 * up, up * (1.0 + 0.9 * (1.0 - up)), 0.25 + 0.75 * up) * step(0.001, up); }
	if (springy > 0.5) { // small plants lean out of the way of boots, paws and rolling snowballs
		vec3 push = vec3(sin(TIME * 1.3 + MODEL_MATRIX[3].x), 0.0, cos(TIME * 1.1 + MODEL_MATRIX[3].z)) * VERTEX.y * VERTEX.y * 0.05;
		for (int i = 0; i < 16; i++) {
			vec4 s = texelFetch(g_dyn, ivec2(i, 0), 0); if (s.w <= 0.0) { break; }
			vec2 d = MODEL_MATRIX[3].xz - s.xz; float l = length(d); float k = max(0.0, 0.55 - l) * max(VERTEX.y, 0.0) * step(s.y - 1.2, wp0.y);
			push += vec3(d.x, -0.5 * l, d.y) / max(l, 0.05) * k * 1.6;
		}
		VERTEX += (inverse(MODEL_MATRIX) * vec4(push, 0.0)).xyz;
	} else if (still < 0.5) {
		float ph = inst.z * 6.28; float bend = VERTEX.y * VERTEX.y * 0.0018;
		VERTEX.x += sin(TIME * 0.9 + ph) * bend + sin(TIME * 23.0) * inst.y * VERTEX.y * 0.018;
		VERTEX.z += cos(TIME * 0.7 + ph * 1.7) * bend;
	}
}
// Out of its winter coat: light green tips on the pines, green grass and reeds, blossom where the berries were.
vec3 dressed(vec3 col, vec3 raw, float h, float h2, vec3 cell) {
	float much = green.x + green.y + green.z;
	if (raw.r > 0.55 && raw.g > 0.42 && raw.b < 0.52) { // straw
		vec3 new_ = green.x * mix(DEEP_[1], LUSH[1], h) + green.y * mix(DEEP_[2], LUSH[2], h) + green.z * mix(DRY[3], LUSH[3], h); return mix(col, new_ * (0.9 + 0.5 * h2), much * (hash3(vec3(cell.xz, 3.0)) < 0.2 ? 0.15 : 0.9)); }
	if (raw.r > 0.70 && raw.g < 0.30) { return mix(col, mix(vec3(0.90, 0.48, 0.64), vec3(0.94, 0.84, 0.88), step(0.5, h)), green.x * (springy > 0.5 ? 1.0 : 0.0)); }      // berries
	if (raw.g > raw.r && raw.g > raw.b) {
		float tip = step(0.62, h2); col = mix(col, col * mix(vec3(1.12, 1.12, 0.80), vec3(0.0), tip) + vec3(0.165, 0.275, 0.050) * tip * (0.8 + 0.5 * h), green.x);
		col = mix(col, col * vec3(1.02, 1.06, 0.84), green.y); col = mix(col, col * vec3(1.14, 0.98, 0.74), green.z);
		float larch = smoothstep(0.60, 0.72, dice); col = mix(col, mix(vec3(0.62, 0.25, 0.03), vec3(0.95, 0.62, 0.09), clamp(h * 0.7 + h2 * 0.5 + (dice - 0.85) * 1.4, 0.0, 1.0)) * (0.55 + 1.6 * dot(col, vec3(0.3, 0.6, 0.1)) + 0.2), green.z * larch * (springy > 0.5 ? 0.0 : 1.0));      // larches turn to gold
	}
	return col;
}
void fragment() {
#ifdef VEIL
	vec4 me = FOCUS(CAMERA_VISIBLE_LAYERS); if (PROJECTION_MATRIX[3][3] < 0.5 && rt_veil(VERTEX, (VIEW_MATRIX * vec4(me.xyz, 1.0)).xyz, me.w) <= grain(ivec2(FRAGCOORD.xy / 3.0))) { discard; }
#endif
	vec3 N = normalize(wn0); float dist = length(VERTEX); float s = UV.x;
	float ts = texel_for(s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(wp0, N, ts); vec3 cell = floor(sp / s - N * 0.5 + 0.01);
	float h = hash3(cell); float h2 = hash3(floor(cell / 3.0) + 3.0) * 0.6 + hash3(cell + 3.0) * 0.4; float b = grain(face_px(sp, N, ts));
	vec3 col = pow(COLOR.rgb, vec3(1.72)) * mix(vec3(0.82, 0.95, 1.05), vec3(1.15, 1.08, 0.85), inst.w) * (0.88 + 0.26 * floor(h * 4.0) / 3.0);
	float blade = 0.0; if (green.x + green.y + green.z > 0.0) { blade = grows < 0.5 && COLOR.r > 0.55 && COLOR.g > 0.42 && COLOR.b < 0.52 ? green.x + green.y + green.z : 0.0; if (grows < 0.5) col = dressed(col, COLOR.rgb, h, h2, cell); }
	float want = UV2.y > 0.05 ? (N.y > 0.5 ? 0.92 : 0.36) * inst.x * UV2.y * laden : 0.0;
	float far = smoothstep(14.0, 40.0, dist);                    // average the speckle out before it can shimmer
	float sn = mix(step(h2, want), smoothstep(0.15, 0.85, want), far); h = mix(h, 0.5, far);
	int W = words_at(SCREEN_UV.x); cast = 0.0; sunny = 0.0;
	if (CAMERA_VISIBLE_LAYERS == uint(2)) { // reeds and twigs, mirrored in the ice
		if (twin_hidden(CAMERA_POSITION_WORLD, sp)) { discard; }
		ALBEDO = vec3(0.0); IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0); EMISSION = twin_light(mix(col, vec3(0.78, 0.82, 0.90), sn), sp, N, 0.0);
	} else {
	vec3 mn = N;
	if (still < 0.5 && (W & (NOISE | BUMP)) != 0) {
		if ((W & NOISE) != 0) { col *= mix(vec3(0.80, 0.86, 0.92), vec3(1.16, 1.10, 1.02), nz(vec2(wp0.x + wp0.z * 0.6, wp0.y * 1.6 + wp0.z * 0.5) * 0.16)); }      // no two boughs quite the same green
		float it = texel_for(s * 0.25, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y); float close = it < s * 0.75 ? smoothstep(3.0, 8.0, s * abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y * 0.5 / max(dist, 0.01)) : 0.0;
		if (close > 0.0 && sn < 0.5) {
			vec3 fp = face_snap(wp0, N, it); vec3 tx; vec3 ty; bool end; vec2 g = on_face(fp, N, 13, tx, ty, end); float seed = h * 5.0; float up = relief(13, g, it, end, seed);
			if ((W & NOISE) != 0) { col *= 1.0 + 0.22 * close * (up - 0.5) * 2.0; }
			if ((W & BUMP) != 0) { vec2 sl = vec2(relief(13, g + vec2(it, 0.0), it, end, seed), relief(13, g + vec2(0.0, it), it, end, seed)) - up; mn = normalize(N - (tx * sl.x + ty * sl.y) * 0.7 * close); }
		}
	}
	col = mix(col, vec3(0.80, 0.84, 0.92) * (0.93 + 0.07 * h), sn);
	col *= 1.0 - 0.14 * cube_edge(wp0, N, s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	cast = (W & CAST) != 0 ? 1.0 : 0.0; sunny = still > 0.5 || cast < 0.5 ? 1.0 : rt_sun(sp, N, b);
	float pen = still > 0.5 ? 0.0 : ink_reach(wp0) * (1.0 - smoothstep(16.0, 34.0, dist)) * 0.7;
	if (pen > 0.01) { col = ink_on(col, pen * ink(wp0, N, texel_for(s * 0.125, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y), (1.0 - clamp(sunny * max(dot(N, g_sun_dir), 0.0) * 2.4, 0.0, 1.0)) * (0.55 - 0.2 * N.y), 8)); }
	ALBEDO = col; ROUGHNESS = 0.9; SPECULAR = 0.15; NORMAL = normalize((VIEW_MATRIX * vec4(mn, 0.0)).xyz);
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(sp + N * 0.004, 1.0)).xyz;
	IRRADIANCE = vec4(still > 0.5 ? mix(g_ambient.rgb * 0.6, rt_sky(vec3(0.0, 0.8, 0.6)), 0.5 + 0.5 * N.y) : ((W & GAPS) != 0 ? rt_gi(sp, N, b, dist) : rt_flat(N)) * clamp(1.0 + 0.9 * (mn.y - N.y), 0.4, 1.7), 1.0);
	EMISSION = still > 0.5 ? vec3(0.0) : col * rt_lamps(sp, mn, b);
	vec3 V = normalize(CAMERA_POSITION_WORLD - wp0); float behind = clamp(-dot(V, g_sun_dir), 0.0, 1.0);
	// thin needles let a little low sun through
	if ((W & THROUGH) != 0) { EMISSION += col * vec3(1.15, 1.10, 0.70) * g_sun.rgb * sunny * pow(behind, 4.0) * 0.30; }
	// and every needle along the edge catches it
	if ((W & EDGE) != 0) {
		float edge = pow(1.0 - clamp(dot(normalize(stem), V), 0.0, 1.0), 3.0); float back = edge * smoothstep(0.0, 0.8, behind); vec3 glow = IRRADIANCE.rgb * 0.35;
		if (back > 0.04 && g_sun.a > 0.01) { glow += g_sun.rgb * back * 1.3 * (still > 0.5 || cast < 0.5 ? 1.0 : (dot(N, g_sun_dir) < 0.0 ? rt_sun(sp + g_sun_dir * 0.2, g_sun_dir, b) : sunny)); }
		EMISSION += mix(col, vec3(0.62, 0.68, 0.74), 0.45) * glow * edge * (still > 0.5 ? 0.6 : 1.0) * (1.0 - 0.8 * blade);
	}
	}
}
void light() {
	float w = clamp((dot(NORMAL, LIGHT) + 0.18) / 1.18, 0.0, 1.0);
	DIFFUSE_LIGHT += w * sunny * mix(1.0, ATTENUATION, cast) * LIGHT_COLOR / PI;
}
