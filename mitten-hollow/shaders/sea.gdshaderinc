// The sea. One sheet that follows each eye, bent by five long waves; on top of it the water is made of cubes, 25 cm wide and 3 cm tall.
// Everything is reckoned from the middle of the place (the node this hangs on), never from the middle of the world: two kilometres out, the
// numbers would be too coarse. The five waves are the same in scripts/sea.gd, so that a boat knows how high it floats.
//
// What a dot costs, at most:            High to Extreme                          Light
//   looking things up in a picture      4 everywhere, 7 in the shallows,         2
//                                       up to 5 more beside a quay
//   steps through the cubes             6, nearer than 30 m (each five sines)    none
//   a lamp at night                     one short sum, 12 lamps at most          the same, 6 at most
// Where the place has a light grid, and the setting is High or more, one ray of at most 40 steps looks for houses in it (traced): nearer than 70 m.
render_mode unshaded, fog_disabled, shadows_disabled;
#include "res://shaders/matter.gdshaderinc"

// kx, kz (radians a metre) | how fast (radians a second: whole turns in 600 s, so that the clock can begin again) | how high (metres)
const vec4 WAVE[5] = {
	vec4( 0.1106,  0.3527, 1.183333, 0.085),
	vec4(-0.2855,  0.4945, 1.476549, 0.100),
	vec4( 0.6180,  0.5990, 1.801180, 0.060),
	vec4(-1.1020,  0.9600, 2.345723, 0.034),
	vec4( 0.5100, -2.2710, 2.963569, 0.018) };
const float CUBE = 0.25; const float RISE = 0.03125; const float TURN = 0.01047197551;      // TURN: once round in 600 s

uniform float clock = 0.0;                     // seconds, begins again after 600
uniform float stir = 1.0;                      // how much wind there is
uniform float reach = 400.0;                   // as far as the eye goes: there the sea has become sky
uniform sampler2D shore : filter_linear, repeat_disable, hint_default_black;      // r how high the land is | g how far to the land | b how free the waves are | a how flat the beach
uniform vec4 shore_rect = vec4(-64.0, -64.0, 128.0, 128.0);
uniform vec3 low : source_color = vec3(1.0, 0.85, 0.7); uniform vec3 mid : source_color = vec3(0.8); uniform vec3 top : source_color = vec3(0.4, 0.6, 0.85); uniform vec3 orb : source_color = vec3(1.0, 0.9, 0.7);      // the sky, as sky.gdshader has it
uniform vec3 sand : source_color = vec3(0.86, 0.76, 0.58); uniform vec3 wall : source_color = vec3(0.50, 0.49, 0.53);
uniform vec3 deep : source_color = vec3(0.07, 0.29, 0.36); uniform vec3 shallow : source_color = vec3(0.30, 0.64, 0.62);
uniform int lamp_n = 0; uniform vec4 lamp_at[12]; uniform vec4 lamp_col[12];      // from the middle; w = how far it shines
uniform int ring_n = 0; uniform vec4 rings[10];      // x, z | how old | how strong
uniform int under_n = 0; uniform vec4 under[10];      // somebody swims below: x, z | which way | how long (metres)
uniform bool traced = false;                   // may a ray look for houses in the grid?
varying vec3 lp;

float wave(vec2 p) { float h = 0.0; for (int i = 0; i < 5; i++) { h += WAVE[i].w * sin(dot(p, WAVE[i].xy) + clock * WAVE[i].z); } return h * stir; }
vec2 lean(vec2 p) { vec2 s = vec2(0.0); for (int i = 0; i < 5; i++) { s += WAVE[i].xy * (WAVE[i].w * cos(dot(p, WAVE[i].xy) + clock * WAVE[i].z)); } return s * stir; }
// Beyond the edge of the map there is open water. (A texture would go on with its last row for ever, and with the foam in it.)
vec4 land(vec2 p) {
	vec2 u = (p - shore_rect.xy) / shore_rect.zw; vec2 o = max(-u, u - 1.0) * shore_rect.zw;
	return mix(textureLod(shore, u, 0.0), vec4(-4.6, 99.0, 1.0, 0.0), clamp(max(o.x, o.y) / 4.0, 0.0, 1.0));
}

// ------------------------------------------------------------------------------------------- the sheet
float sheet(vec2 p, vec2 eye) { return wave(p) * land(p).b * (1.0 - smoothstep(80.0, 124.0, length(p - eye))); }
void vertex() {
	vec3 eye = CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz; vec2 p = VERTEX.xz;
	if (length(eye) > 1400.0) { VERTEX = vec3(0.0); }      // this eye is somewhere else altogether: nothing is drawn for it
	else {
		p += floor(eye.xz / 4.0 + 0.5) * 4.0;
		// where small squares meet large ones, a corner in the middle of a side lies exactly between its neighbours, or sky would show through
		float h = UV.x + abs(UV.y) < 0.01 ? sheet(p, eye.xz) : 0.5 * (sheet(p - UV, eye.xz) + sheet(p + UV, eye.xz));
		VERTEX = vec3(p.x, h, p.y);
	}
	lp = VERTEX;
}

// ------------------------------------------------------------------------------------------- what there is to see in it
// The same sky as above, without clouds.
vec3 heaven(vec3 d) {
	float y = max(d.y, 0.0); vec3 c = mix(mix(low, mid, smoothstep(0.0, 0.22, y)), top, smoothstep(0.12, 0.75, y)); float a = clamp(dot(d, g_sun_dir), 0.0, 1.0);
	return c + orb * (pow(a, 9.0) * 0.16 + pow(a, 90.0) * 0.28) * (1.0 - g_night * 0.45);
}
// How many of the little mirrors at this spot lean just so that they throw the light of `l` into the eye. s: how this one leans, wide: how much they differ.
float glint(vec3 v, vec3 l, vec2 s, float wide) { vec3 h = normalize(v + l); vec2 e = -h.xz / max(h.y, 0.05) - s; return exp(-dot(e, e) / (2.0 * wide * wide)); }
// Light bent by the waves gathers in a net of bright lines on the sand: see ice.gdshader.
float net(vec2 p) {
	float a = textureLod(g_noise, p * 0.17 + vec2(3.0, 2.0) * clock / 600.0, 3.0).r; float b = textureLod(g_noise, p * 0.21 - vec2(2.0, -4.0) * clock / 600.0 + 0.37, 3.0).r;
	return pow(clamp(1.0 - abs(a - b) * 15.0, 0.0, 1.0), 1.5);
}

void fragment() {
	int W = words_at(SCREEN_UV.x); vec3 eye = CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz; vec3 to = lp - eye; float dist = length(to); vec3 rd = to / dist;
	float vh = VIEWPORT_SIZE.y; float pr = PROJECTION_MATRIX[1][1]; vec4 M = land(lp.xz); float free = M.b; float depth = max(-M.r, 0.0); if (M.g < 1.0) { depth = mix(max(depth, 2.6), depth, max(M.a, M.g)); }      // straight down at a quay, whatever lies between two squares of the map
	vec3 p = lp; vec3 N = vec3(0.0, 1.0, 0.0); float near = 1.0 - smoothstep(16.0, 30.0, dist); float high = 0.0;

	// 1. Cubes. From a little above the sheet the ray is walked from column to column, until it is lower than one of them.
#ifndef LIGHT
	if (near > 0.0) {
		vec3 r = vec3(rd.x, min(rd.y, -0.03), rd.z); float back = min(RISE * 1.1 / -r.y, 0.9); vec3 o = lp - r * back; vec2 dir = r.xz + vec2(1e-5); vec2 inv = CUBE / abs(dir); vec2 c = floor(o.xz / CUBE);
		vec2 sg = sign(dir); vec2 tn = (c + max(sg, 0.0) - o.xz / CUBE) * CUBE / dir; float t = 0.0;
		for (int i = 0; i < 6; i++) {
			float h = floor(wave((c + 0.5) * CUBE) * free / RISE + 0.5) * RISE; float y = o.y + r.y * t;
			if (y < h - 0.001 && i > 0) { p = o + r * t; break; }                      // the side of a higher one
			float down = (y - h) / -r.y; float te = min(tn.x, tn.y) - t; N = vec3(0.0, 1.0, 0.0); p = o + r * (t + clamp(down, 0.0, te)); high = h;
			if (down <= te) { break; }                                                 // its top
			t += te; if (tn.x < tn.y) { c.x += sg.x; tn.x += inv.x; N = vec3(-sg.x, 0.0, 0.0); } else { c.y += sg.y; tn.y += inv.y; N = vec3(0.0, 0.0, -sg.y); }
		}
	}
#endif
	float side = (1.0 - N.y) * near; float ts = texel_for(0.0625, dist, pr, vh); vec3 sp = face_snap(p, N, ts); vec2 q = sp.xz; float h = hash3(vec3(floor(q / ts), floor(sp.y / ts)) + 0.5);
	vec2 cell = (floor(p.xz / max(CUBE, ts) - N.xz * 0.5) + 0.5) * max(CUBE, ts);

	// 2. How this little square leans: the long waves, a cube at a time, and the wind's fine ripples, two hands wide. Farther off they become too small to see one by one.
	float fine = 1.0 - smoothstep(25.0, 110.0, dist); float coarse = 1.0 - smoothstep(70.0, 260.0, dist);
	vec2 drift = vec2(9.0, 17.0) * clock / 600.0; float tr = max(ts, CUBE * 0.5); vec2 qr = (floor(q / tr) + 0.5) * tr; vec4 rip = vec4(textureLod(g_noise, qr * 0.085 + drift, fine < 0.5 ? 2.0 : 0.0).rg, 0.5, 0.5);
#ifndef LIGHT
	rip.zw = textureLod(g_noise, qr * 0.300 - vec2(31.0, 20.0) * clock / 600.0 + 0.41, 0.0).gr;
#endif
	float gust = smoothstep(0.35, 0.70, textureLod(g_noise, lp.xz * 0.0045 + vec2(2.0, 3.0) * clock / 600.0, 0.0).g);      // the wind touches down here and there
	float ruffle = mix(0.35, 1.0, free) * mix(0.55, 1.25, gust); vec2 s = lean(cell) * free * coarse + mix(rip.xy + rip.zw - 1.0, floor((rip.xy + rip.zw - 1.0) * 9.0 + 0.5) / 9.0, 0.75) * 0.62 * ruffle * fine;
	float wide = mix(0.050, 0.155 * mix(0.6, 1.0, ruffle), 1.0 - fine * 0.85);
	vec3 L = g_sun.rgb; float noon = clamp(g_sun_dir.y * 1.9, 0.0, 1.0); vec3 day = g_ambient.rgb * 0.62 + L * (0.10 + 0.42 * noon);      // how much light falls on it
	vec3 v = -rd; float graze = pow(1.0 - clamp(v.y, 0.0, 1.0), 3.0); vec3 n = normalize(vec3(-s.x, 1.0, -s.y) * vec3(1.0 - 0.45 * graze, 1.0, 1.0 - 0.45 * graze)); n = normalize(mix(n, N, side * 0.8));
	float fr = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.10 + wide * 0.8), 5.0);

	// 3. What lies in it: green and dark with depth, and in the shallows the sand
	vec3 body = mix(shallow, deep, 1.0 - exp(-depth * 0.34)) * mix(vec3(1.0), vec3(0.62, 0.80, 0.84), smoothstep(5.0, 16.0, depth)); body *= 0.86 + 0.14 * floor(h * 3.0) / 2.0 * fine + clamp(high / 0.25, -1.0, 1.0) * 0.22 * near; vec3 col = body * day * 0.60;
	float clear = 0.0;
#ifndef LIGHT
	if (depth < 3.2 && dist < 60.0) {
		vec3 T = refract(rd, normalize(vec3(-s.x * 0.5, 1.0, -s.y * 0.5)), 0.75); float way = depth / -T.y; vec2 b = p.xz + T.xz * way; float D = clamp(-land(b).r, 0.02, 3.5); b = p.xz + T.xz / -T.y * D; way = D / -T.y;
		vec2 bq = (floor(b / max(ts, 0.0625)) + 0.5) * max(ts, 0.0625); float grit = hash3(vec3(floor(bq / 0.0625), 3.0)); float rib = 0.5 + 0.5 * sin(bq.x * 3.0 + bq.y * 14.0 + 5.0 * textureLod(g_noise, bq * 0.05, 0.0).r);
		vec3 floor_ = mix(wall * 0.45, sand, max(M.a, smoothstep(0.8, 3.0, M.g))) * (0.80 + 0.14 * grit + 0.14 * rib); if (grit > 0.985) { floor_ = vec3(0.30, 0.30, 0.34); }
		float bright = (W & CAUSTIC) != 0 ? net(bq + g_sun_dir.xz * D * 0.6) * smoothstep(0.05, 0.5, D) : 0.25;
		vec3 seen = floor_ * (g_ambient.rgb * 0.45 + L * noon * (0.22 + 1.15 * bright)) * exp(-way * vec3(1.15, 0.30, 0.34)); clear = exp(-way * 0.62) * near; col = mix(col, seen, clear);
	}
#endif
	if (side > 0.0) { col = mix(col, mix(body, shallow, 0.38) * (L * 0.34 * (0.5 + max(dot(-N, g_sun_dir), 0.0)) + g_ambient.rgb * 0.30), side); }      // light comes through the edge of a wave

	// 4. Somebody below, and rings where somebody was
	float foam = 0.0;
	for (int i = 0; i < under_n; i++) {
		vec2 e = q + rd.xz / max(-rd.y, 0.25) * 0.35 - under[i].xy; float l = under[i].w; if (dot(e, e) > l * l) { continue; }
		vec2 f = vec2(-sin(under[i].z), -cos(under[i].z)); float a = dot(e, f) / l; float c = dot(e, vec2(f.y, -f.x)) / l + 0.05 * sin(a * 9.0 + clock * TURN * 573.0) * smoothstep(0.1, -0.5, a);
		float w = a > -0.34 ? 0.135 * sqrt(max(0.0, 1.0 - pow((a - 0.06) / 0.44, 2.0))) : 0.13 * smoothstep(-0.32, -0.48, a) * step(-0.5, a); if (abs(c) < w) { col *= vec3(0.34, 0.42, 0.46); clear *= 0.3; }
	}
	for (int i = 0; i < ring_n; i++) {
		float r = length(q - rings[i].xy); float age = rings[i].z; float k = rings[i].w * (1.0 - smoothstep(0.35, 1.0, age / (1.6 + rings[i].w)));
		for (int j = 0; j < 2; j++) { float at = (0.12 + age * 0.95) * (1.0 - 0.45 * float(j)) * (0.7 + 0.3 * rings[i].w); foam = max(foam, k * step(abs(r - at), 0.032 + 0.030 * k) * (0.62 - 0.22 * float(j))); }
		foam = max(foam, step(r, 0.45 * rings[i].w) * step(h, k * 1.2 * (1.0 - age * 1.6)));
	}

	// 5. Foam: a thin lace along walls and rocks, wider where the sea is rough; on a flat beach it runs up in lines; and outside, on the highest crests
	float bub = textureLod(g_noise, q * 0.30 + vec2(-3.0, 2.0) * clock / 600.0, 0.0).r; float d = abs(M.g); float speck = (bub - 0.5) * 1.5 + 0.5 + (h - 0.5) * 0.30;
	if (d < 9.0) {
		float breath = 0.5 + 0.5 * sin(clock * TURN * 130.0 + dot(lp.xz, vec2(0.31, 0.23)));
		float lace = d / (mix(0.16, 0.95, free * free) * (0.55 + 0.65 * breath)); foam = max(foam, (1.0 - smoothstep(0.35, 1.0, lace + (speck - 0.5) * 1.1)) * (1.0 - M.a * 0.5));
		float run = fract(d * 0.27 + clock * 48.0 / 600.0 + (bub - 0.5) * 0.55 + 0.06 * sin(lp.x * 0.7)); float line = smoothstep(0.80, 0.98, run) * smoothstep(7.0, 1.2, d);
		foam = max(foam, M.a * step(speck, line * 0.95)); foam = max(foam, M.a * step(d, 0.10 + 0.25 * breath + 0.3 * speck) * 0.9);
	}
	float crest = wave(cell) / 0.297; foam = max(foam, step(0.78 - 0.16 * gust, crest * (0.72 + 0.56 * speck)) * smoothstep(0.55, 0.95, free) * (0.35 + 0.65 * coarse) * 0.9);
	foam = clamp(foam, 0.0, 1.0);

	// 6. What it mirrors: the sky, and close to a quay the quay
	vec3 R = reflect(rd, n); R.y = abs(R.y) + 0.01; R = normalize(R); vec3 seen = heaven(R);
#ifndef LIGHT
	if ((W & MIRROR) != 0 && dist < 70.0) {
		if (d < 9.0 && side < 0.5) { // how far the land is, is also how far a ray may safely go: four strides are enough
			vec2 rn = normalize(R.xz + vec2(1e-4)); float up = R.y / max(length(R.xz), 0.05); float t = max(d, 0.05);
			for (int i = 0; i < 4; i++) { float e = land(p.xz + rn * t).g; if (e < 0.06 || t > 12.0) { break; } t += max(e, 0.08); }
			vec4 m = land(p.xz + rn * (t + 0.35)); float y = p.y + up * t;
			if (t < 12.0 && m.r > y) { vec3 stone = mix(wall, sand, M.a) * (0.80 + 0.25 * step(0.5, fract(y * 2.0 + hash3(vec3(floor((p.xz + rn * t) * 1.5), 1.0))))); seen = stone * (g_ambient.rgb * 0.50 + L * 0.75 * max(dot(vec3(-rn.x, 0.15, -rn.y), g_sun_dir), 0.0)); }
		}
		if (traced && g_rt.y > 0.5) { int id; vec3 hn; vec3 ro = MODEL_MATRIX[3].xyz + vec3(p.x, max(p.y, 0.0) + 0.05, p.z); float t = rt_trace(ro, R, 50.0, 40, id, hn); if (t > 0.0) { seen = rt_hit_light(ro + R * t, hn, id, 0.5); } }
	}
#endif
	col = mix(col, seen, fr * (1.0 - 0.45 * side));

	// 7. Glitter. Near by, single squares flash up; far away they run together into a path of light
	float hq = hash3(vec3(floor(qr / tr), 7.5)); vec2 jit = (vec2(hq, fract(hq * 57.3)) - 0.5) * (0.16 + 0.10 * ruffle) * (0.3 + 0.7 * fine); float tw = 0.5 + 0.5 * sin(clock * TURN * float(600 + int(hq * 9.0) * 91) + hq * 40.0); vec2 si = s + jit * (0.6 + 0.8 * tw);
	float g = glint(v, g_sun_dir, si, wide); float flash = smoothstep(0.35, 0.75, g); g = mix(g * 0.75, flash, fine * 0.75);
	col += L * (orb * 0.5 + 0.5) * g * (0.30 + 1.9 * fr) * (1.0 - side) * mix(1.5, 1.1, g_night) * smoothstep(0.0, 0.06, g_sun_dir.y);
	col = mix(col, vec3(0.86, 0.91, 0.93) * (day * (1.05 - 0.50 * g_night) + 0.01) * (0.90 + 0.10 * h), foam * (0.92 - 0.25 * side));
	int lamps = lamp_n;
#ifdef LIGHT
	lamps = min(lamps, 6);
#endif
	if (g_night > 0.15) { for (int i = 0; i < lamps; i++) { // each lamp a pillar of light, broken by the ripples
		vec3 e = lamp_at[i].xyz - p; float l = length(e); vec3 ld = e / l; float k = glint(v, ld, si * vec2(0.9), 0.085) * smoothstep(lamp_at[i].w * 3.0, 4.0, l); k = mix(k, step(0.42, k) * (0.6 + 0.4 * tw), 0.55 * fine);
		col += lamp_col[i].rgb * (k * (0.10 + 1.1 * fr) + (body * 0.25 + foam * 0.5) * max(ld.y, 0.0) / (1.0 + 0.6 * l * l)) * smoothstep(0.15, 0.7, g_night);
	} }

	// 8. Far out it pales into haze, and where the eye ends it is the sky itself, in the colour the sky has in just this direction: there is no edge.
	// The last stretch is a thin strip however long it is, so it goes by how flat you look across it and not only by metres
	float far = clamp(dist / reach, 0.0, 1.0); col = mix(col, heaven(vec3(rd.x, 0.0, rd.z)), (1.0 - exp(-far * 2.0)) * 0.62);
	float flat_ = 1.0 - clamp((-rd.y - 0.006) / 0.085, 0.0, 1.0); col = mix(col, heaven(rd), max(smoothstep(0.45, 0.90, far), flat_ * (0.35 + 0.65 * flat_) * smoothstep(40.0, 220.0, dist)));
	ALBEDO = col;
}
