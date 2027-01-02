shader_type spatial;
// The ground of a town: cobbles, flagstones, sand, grass, boards, gravel, rock, and the walls that hold the streets up. The mesh only knows steps of 25 cm
// (HarbourBuild.ground); the stones are drawn here, in squares of 3 cm, each lit like one little cube.
// UV.x = what it is made of (Harbour: COBBLE, SLAB ...), UV.y = how high the top of this wall is.
#include "res://shaders/matter.gdshaderinc"
uniform float snowed = 0.0;                                       // 0 summer, 1 a winter's morning
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;      // footprints in the sand, if the place has a canvas for them (see snow.gdshader)
uniform vec4 trail_rect = vec4(-64.0, -64.0, 128.0, 128.0);
varying vec3 lp;
varying vec3 ln;
varying flat int made;
varying float top_y;
varying float sunny;
varying float cast;
varying vec4 shine;
const float TX = 0.03125;
const int COBBLE = 0; const int SLAB = 1; const int SAND = 2; const int TURF = 3; const int PLANK = 4; const int PLANKX = 5; const int GRAVEL = 6; const int CRAG = 7; const int BED = 8; const int STEP = 9;
// Stones in rows, each row pushed along a little. bow > 0: the rows lie in arcs, the way pavers set them by hand. xy = which stone, z = how far inside it (metres; less than 0: the joint)
vec3 stones(vec2 p, vec2 size, float bow, float seam) {
	float arc = 0.0; if (bow > 0.0) { float a = p.x / 1.75; float u = fract(a) * 2.0 - 1.0; p.y += bow * (1.0 - u * u); arc = floor(a); }
	float row = floor(p.y / size.y); p.x += hash3(vec3(row, arc, 3.0)) * size.x; float i = floor(p.x / size.x);
	vec2 h = size * 0.5 - seam * (0.6 + 0.8 * hash3(vec3(i, row, arc + 9.0))); vec2 q = abs((fract(p / size) - 0.5) * size) - h + 0.03;
	return vec3(i + arc * 17.0, row, 0.03 - length(max(q, 0.0)) - min(max(q.x, q.y), 0.0));
}
// Colour of a little square, and how high it stands (0 to 1). fine = 0 where the squares are too big for the pattern.
float paint(int k, bool wall, vec2 g, float y, float ts, float fine, out vec3 col, out float wet) {
	float h = hash3(vec3(floor(g / ts + 0.01), 1.0)); float broad = nz(g * 0.021 + 0.3); float mid = nz2(g * 0.11); wet = 0.0; float up = 0.5; float below = top_y - y;
	if (wall && k != SAND && k != CRAG && k != BED && !(k == TURF && below < 0.58 + 0.25 * h)) {
		if (k == TURF) { col = mix(vec3(0.17, 0.115, 0.075), vec3(0.25, 0.18, 0.12), h * 0.6 + mid * 0.4); up = h; col = mix(col, vec3(0.13, 0.24, 0.07), step(0.55, mid + 0.25 * h)); return up; }
		if (k == STEP) { col = vec3(0.43, 0.405, 0.375) * (0.90 + 0.16 * h); return 0.5; }
		bool cap = below < 0.19; vec3 s = cap ? stones(vec2(g.x, 0.1), vec2(0.95, 0.5), 0.0, 0.012) : stones(g, vec2(0.66, 0.3125), 0.0, 0.014); float id = hash3(vec3(s.xy, 5.0));
		col = mix(vec3(0.36, 0.335, 0.31), vec3(0.50, 0.455, 0.40), id); col = mix(col, vec3(0.46, 0.36, 0.30), step(0.86, id)); if (cap) { col = vec3(0.56, 0.53, 0.485) * (0.95 + 0.1 * id); }
		float in_ = smoothstep(-0.004, 0.018, s.z); col *= mix(1.0, mix(0.42, 1.0, in_), fine) * (0.93 + 0.12 * h); up = mix(0.5, in_ * (0.72 + 0.28 * mid), fine);
		float moss = smoothstep(0.50, 0.66, nz(g * vec2(0.06, 0.09) + 0.13) + 0.10 * (h - 0.5)) * (cap ? 0.3 : 1.0); col = mix(col, vec3(0.145, 0.215, 0.075) * (0.8 + 0.4 * h), moss * 0.75);
		float tide = smoothstep(0.62, 0.30, y + (mid - 0.5) * 0.5); col = mix(col, vec3(0.085, 0.105, 0.065) * (0.75 + 0.5 * h), tide * 0.85); wet = tide; return up;
	}
	if (k == COBBLE || k == SLAB || k == STEP) {
		vec3 s = k == COBBLE ? stones(g, vec2(0.21, 0.17), 0.46, 0.016) : (k == SLAB ? stones(g, vec2(0.92, 0.625), 0.0, 0.013) : stones(g.yx * vec2(1.0) , vec2(50.0, 1.13), 0.0, 0.012)); float id = hash3(vec3(s.xy, 5.0)); float id2 = hash3(vec3(s.yx, 8.0));
		if (k == COBBLE) { col = mix(vec3(0.27, 0.265, 0.275), vec3(0.435, 0.405, 0.37), id); col = mix(col, vec3(0.40, 0.30, 0.255), step(0.88, id2)); col = mix(col, vec3(0.24, 0.27, 0.32), step(id2, 0.12)); }
		else { col = mix(vec3(0.43, 0.41, 0.385), vec3(0.55, 0.515, 0.46), id); col = mix(col, vec3(0.44, 0.42, 0.43), step(0.8, id2)); }
		float in_ = smoothstep(-0.004, k == COBBLE ? 0.040 : 0.016, s.z); up = mix(0.5, in_ * (0.75 + 0.25 * id), fine);
		vec3 joint = mix(vec3(0.20, 0.175, 0.14), vec3(0.115, 0.155, 0.055), smoothstep(0.50, 0.60, nz(g * 0.045 + 0.7))); col = mix(mix(col, col * 0.86, 1.0 - fine), joint, (1.0 - smoothstep(-0.004, 0.006, s.z)) * fine);
		col *= (0.94 + 0.10 * h) * (0.90 + 0.22 * broad); wet = k == COBBLE ? 0.16 * in_ : 0.06;      // polished by many boots
		float drown = smoothstep(0.50, 0.10, y + (mid - 0.5) * 0.3); col = mix(col, vec3(0.10, 0.125, 0.075) * (0.75 + 0.5 * h), drown * 0.8); wet = max(wet, drown); return up;
	}
	if (k == SAND || k == BED) {
		float a = dot(g, vec2(4.0, 10.5)) + (nz(g * 0.04) - 0.5) * 26.0; float rip = (0.5 + 0.5 * sin(a + 0.6 * sin(a))) * smoothstep(0.40, 0.60, nz2(g * 0.019 + 0.2));
		col = mix(vec3(0.66, 0.525, 0.335), vec3(0.755, 0.63, 0.435), broad) * (0.94 + 0.09 * h) * (0.95 + 0.09 * rip * fine); up = mix(0.5, 0.35 + 0.4 * rip + 0.25 * mid, fine);
		if (h > 0.9965) { col = mix(vec3(0.86, 0.80, 0.74), vec3(0.45, 0.38, 0.34), fract(h * 9000.0)); }      // shells and small stones
		float line = smoothstep(0.10, 0.0, abs(y - 0.37 - (nz(g * 0.05) - 0.5) * 0.25)) * step(0.66, h); col = mix(col, vec3(0.20, 0.21, 0.10), line * 0.8);      // what the last tide left
		wet = smoothstep(0.36, 0.12, y + (mid - 0.5) * 0.12); col *= mix(vec3(1.0), vec3(0.56, 0.58, 0.62), wet);
		if (k == BED || y < -0.3) { float d = k == BED ? 1.0 : smoothstep(-0.3, -1.6, y); col = mix(col, mix(vec3(0.13, 0.20, 0.17), vec3(0.24, 0.26, 0.19), step(0.5, mid + 0.3 * (h - 0.5))), d * 0.8); }
		return up;
	}
	if (k == PLANK || k == PLANKX) {
		vec2 q = (k == PLANK) == !wall ? g : g.yx; float i = floor(q.y / 0.25); float off = hash3(vec3(i, 2.0, 4.0)) * 2.4; float j = floor((q.x + off) / 2.4); float id = hash3(vec3(i, j, 6.0)); vec2 f = vec2(fract((q.x + off) / 2.4) * 2.4, fract(q.y / 0.25) * 0.25);
		float gap = min(min(f.y, 0.25 - f.y), min(f.x, 2.4 - f.x)); up = relief(1, q + vec2(id * 9.0, 0.0), ts, false, id * 5.0); col = mix(vec3(0.34, 0.235, 0.155), vec3(0.50, 0.385, 0.275), id) * (0.86 + 0.28 * mix(0.5, up, fine)) * (0.96 + 0.07 * h);
		col = mix(col, vec3(0.085, 0.06, 0.045), (1.0 - step(0.016, gap)) * fine * 0.85); if (fine > 0.5 && f.x > 0.05 && f.x < 0.09 && abs(abs(f.y - 0.125) - 0.06) < 0.017) { col = vec3(0.17, 0.16, 0.17); } up = mix(0.5, up * step(0.016, gap), fine); return up;
	}
	if (k == GRAVEL) { vec2 c = floor(g / max(0.0625, ts)); float s = hash3(vec3(c, 2.0)); col = mix(vec3(0.46, 0.385, 0.28), vec3(0.63, 0.555, 0.43), s) * (0.92 + 0.16 * broad) * (0.96 + 0.08 * h); if (s > 0.95) { col = vec3(0.37, 0.35, 0.35); } return mix(0.5, 0.3 + 0.7 * s, fine); }
	if (k == CRAG) {
		up = relief(4, g, ts, false, 2.0); float band = fract(y * 1.6 + nz(g * 0.03) * 1.7); col = mix(vec3(0.255, 0.235, 0.225), vec3(0.42, 0.375, 0.335), floor(band * 4.0) / 4.0) * (0.84 + 0.32 * mix(0.5, up, fine)) * (0.95 + 0.1 * h);
		float moss = smoothstep(0.52, 0.64, nz(g * 0.05 + 0.5) + (wall ? -0.06 : 0.05)) * smoothstep(0.6, 1.4, y); col = mix(col, vec3(0.16, 0.235, 0.085) * (0.8 + 0.4 * h), moss * 0.8);
		float tide = smoothstep(0.75, 0.25, y + (mid - 0.5) * 0.6); col = mix(col, mix(vec3(0.085, 0.10, 0.06), vec3(0.16, 0.20, 0.06), step(0.72, h)), tide * 0.75); wet = tide; return up;
	}
	// grass: four greens, mown in the park and wilder on the hill, and daisies here and there
	float tuft = hash3(vec3(floor(g / max(0.0625, ts)), 7.0)); col = mix(vec3(0.135, 0.245, 0.060), vec3(0.285, 0.395, 0.105), 0.45 * tuft + 0.25 * h + 0.45 * (broad - 0.3)); col = mix(col, vec3(0.43, 0.42, 0.17), smoothstep(0.54, 0.78, nz(g * 0.014 + 0.6)) * 0.55); up = mix(0.5, 0.25 + 0.5 * tuft + 0.25 * h, fine);
	if (!wall && fine > 0.5) { vec2 c = floor(g / 0.09375); float d = hash3(vec3(c, 11.0)); float where = nz2(g * 0.035 + 0.1); if (d > 0.985 && where > 0.53) { vec2 f = floor(fract(g / 0.09375) * 3.0); bool mid_ = f.x == 1.0 && f.y == 1.0; if (mid_ || f.x == 1.0 || f.y == 1.0) { col = mid_ ? vec3(0.80, 0.56, 0.10) : (where > 0.60 ? vec3(0.72, 0.46, 0.60) : vec3(0.84, 0.84, 0.80)); } } }
	return up;
}
void vertex() { lp = VERTEX; ln = NORMAL; made = int(UV.x + 0.5); top_y = UV.y; }
void fragment() {
	vec3 N = normalize(ln); float dist = length(VERTEX); float ts = texel_for(TX, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y); vec3 sp = face_snap(lp, N, ts); vec3 wp = (MODEL_MATRIX * vec4(sp, 1.0)).xyz; float b = grain(face_px(sp, N, ts));
	bool wall = N.y < 0.5; vec3 L = N; if (wall && top_y - lp.y < 0.26 && (made == TURF || made == SAND || made == GRAVEL || made == CRAG)) { L = normalize(N + vec3(0.0, 1.6, 0.0)); }      // little steps are lit like the slope they stand for, or every lawn is a map of itself
	 vec2 g = !wall ? sp.xz : (abs(N.x) > 0.5 ? vec2(sp.z, sp.y) : vec2(sp.x, sp.y)); float fine = 1.0 - smoothstep(0.045, 0.13, ts); int W = words_at(SCREEN_UV.x); cast = (W & CAST) != 0 ? 1.0 : 0.0;
	vec3 col; float wet; float up = paint(made, wall, g, sp.y, ts, fine, col, wet); vec3 mn = N; float pressed = 0.0;
	if (made == SAND && !wall) { pressed = textureLod(trail, (sp.xz - trail_rect.xy) / trail_rect.zw, 0.0).r; col *= 1.0 - 0.30 * floor(pressed * 3.0 + 0.4) / 3.0; }
	if ((W & BUMP) != 0 && fine > 0.05) { // each little square leans the way the stone under it does
		vec3 c2; float w2; vec2 sl = vec2(paint(made, wall, g + vec2(ts, 0.0), sp.y, ts, fine, c2, w2), paint(made, wall, g + vec2(0.0, ts), wall ? sp.y + ts : sp.y, ts, fine, c2, w2)) - up;
		float deep = made == COBBLE || wall ? 0.55 : (made == TURF ? 0.40 : 0.34); vec3 tx = !wall || abs(N.z) > 0.5 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, 1.0); vec3 ty = wall ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0); mn = normalize(N - (tx * sl.x + ty * sl.y) * deep * fine);
	}
	if (L != N) { mn = normalize(L + (mn - N)); }
	if ((W & NOISE) == 0) { vec3 c2; float w2; paint(made, wall, vec2(1.3, 1.1), sp.y, 0.5, 0.0, c2, w2); col = c2; }
	float sn = snowed > 0.0 ? step(hash3(floor(sp / 0.0625 - N * 0.5 + 0.01)), snowed * (wall ? 0.10 : 1.05)) * step(0.1, sp.y) : 0.0; col = mix(col, vec3(0.80, 0.84, 0.92), sn); wet *= 1.0 - sn;
	sunny = cast > 0.5 ? rt_sun(wp + (L - N) * 0.06, L, b) : 1.0; bool gaps = (W & GAPS) != 0; float near_ = gaps ? rt_dyn_shade(wp, N) : 1.0; vec3 gi = (gaps ? rt_gi(wp, L, b, dist) : rt_flat(L)) * near_; vec3 lamps = rt_lamps(wp, mn, b);
	gi *= clamp(1.0 + 0.9 * (mn.y - L.y) + 0.7 * dot(mn - L, g_sun_dir), 0.3, 1.8);
	float pen = ink_reach(wp) * (1.0 - smoothstep(22.0, 46.0, dist));
	if (pen > 0.01) { float lit = clamp(sunny * max(dot(N, g_sun_dir), 0.0) * 2.4 * smoothstep(0.02, 0.2, lum(g_sun.rgb)) + lum(lamps) * 1.6, 0.0, 1.0); col = ink_on(col, pen * 0.85 * ink(sp, N, ts, (1.0 - lit) * (0.50 + 0.4 * (1.0 - near_)), 8)); }
	vec3 V = normalize(CAMERA_POSITION_WORLD - wp); vec3 more = vec3(0.0); shine = vec4(0.022, 0.022, 0.022, 0.82);
	if ((W & ROUGH) != 0 && wet > 0.01) { // wet stone and polished cobbles show a little of the sky
		float fr = 0.03 + 0.55 * pow(1.0 - clamp(dot(mn, V), 0.0, 1.0), 5.0); vec3 R = reflect(-V, normalize(mix(N, mn, 0.5))); more = rt_sky(vec3(R.x, abs(R.y), R.z)) * fr * wet * clamp(lum(gi) / (lum(rt_flat(N)) + 0.02), 0.0, 1.0); shine = vec4(vec3(0.03 + 0.03 * wet), mix(0.74, 0.30, wet)); }
	ALBEDO = col; ROUGHNESS = 0.9; SPECULAR = 0.2; NORMAL = normalize((VIEW_MATRIX * vec4(mn, 0.0)).xyz); LIGHT_VERTEX = (VIEW_MATRIX * vec4(wp + N * 0.01, 1.0)).xyz; IRRADIANCE = vec4(gi, 1.0); EMISSION = col * lamps + more;
}
void light() {
	float a = sunny * mix(1.0, ATTENUATION, cast); float w = clamp((dot(NORMAL, LIGHT) + 0.10) / 1.10, 0.0, 1.0); DIFFUSE_LIGHT += w * a * LIGHT_COLOR / PI; SPECULAR_LIGHT += shine.rgb * gloss(NORMAL, VIEW, LIGHT, shine.a) * a * LIGHT_COLOR;
}
