shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// The way from the hollow to the sea, as it goes by outside the carriage (carriage.gd). It began as the "Night train" on the television (telly.gdshader)
// and has room in it now: every ray walks over a small country of its own, so that what is near rushes, and what is far hardly moves.
// One number says where the train is: `along`, metres round the ring. The hollow is at 0, the sea at SEA, and from there on it goes home the same way back.
// Where the rails end at the sea the train backs out again, turns round in the long tunnel and comes home forwards; `along` simply runs the other way for a while.
// The sea and the platforms are always on the side of -z, where the sun stands. Everything is measured from the floor of the carriage.
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float along = 0.0;
uniform vec3 room = vec3(0.0);            // where the carriage stands while all this goes by
uniform float glass = 1.0;                // 1 through a window, 0 out on the little platform at the end
uniform float smear = 0.0;                // how far the train moves while the picture is taken: what is near is drawn that much softer
uniform float flakes = 0.5;
uniform float steam = 0.0;
uniform float sway = 0.0;
uniform float white = 1.0;                // how much of the land is under snow
uniform vec4 folk[6];                     // who stands on the platform: metres along it, metres from the rails, how tall, whether they wave
uniform vec4 coats[6];
global uniform vec4 g_sky_top;
global uniform vec4 g_sky_low;
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
global uniform vec3 g_sun_dir;
global uniform float g_night;
global uniform vec4 g_rt;
varying vec3 wp;

// where things are along the way: the same numbers as in line.gd
const float SEA = 1122.0; const float GAP0 = 430.0; const float GAP1 = 590.0; const float TUN0 = 640.0; const float TUN1 = 840.0; const float TOWN = 1020.0; const float HILL0 = 1060.0; const float HILL1 = 1097.0;
const float BED = -1.25; const float WET = -11.0;       // the gravel under the sleepers, and the water

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float h1(float x) { return fract(sin(x * 91.7) * 4317.3); }
float h2(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float ring(float w) { float m = mod(w, SEA * 2.0); return m < SEA ? m : SEA * 2.0 - m; }      // the way there and the way back are the same way
float nz(vec2 p) { return textureLod(noise_tex, p, 0.0).r; }
// Metres from the middle of the platform that is nearest: the carriage you sit in stands a little behind it.
float plat(float w) { return w - floor(w / SEA + 0.5) * SEA - 6.25; }
// In a tunnel? The long one, and a short one on either side of the hollow: the two mouths beside its platform (station.gd).
// And one behind the harbour, whose mouth you see from its platform.
float dug(float w) { float q = ring(w); if (q > TUN0 && q < TUN1) { return min(q - TUN0, TUN1 - q); } if (q > HILL0 && q < HILL1) { return min(q - HILL0, HILL1 - q); } float s = mod(w + SEA, SEA * 2.0) - SEA; return max(min(s - 31.0, 62.0 - s), min(s + 50.0, -16.0 - s)); }
float band(float a, float b, float soft, float x) { return smoothstep(a - soft, a + soft, x) * (1.0 - smoothstep(b - soft, b + soft, x)); }

// How high the land is, so far along and so far from the rails.
float land(float w, float z) {
	float q = ring(w); float a = abs(z); float n = nz(vec2(w, z) * 0.0061); float n2 = nz(vec2(w, z) * 0.021 + 0.37);
	float side = z > 0.0 ? 1.0 : 0.0; float off = smoothstep(3.2, 16.0, a);
	float h = BED + off * ((n - 0.46) * 9.0 + (n2 - 0.5) * 2.2);
	h += side * (smoothstep(5.0, 42.0, a) * 6.0 + smoothstep(40.0, 190.0, a) * 34.0 * (0.5 + n)) + (1.0 - side) * (smoothstep(34.0, 210.0, a) * 26.0 * (0.4 + n) - off * 1.0);
	float v = clamp(1.0 - abs(q - 510.0) / 80.0, 0.0, 1.0); // the valley, with a river in the middle
	if (v > 0.0 && a > 2.7) { float d = smoothstep(0.0, 0.80, v) * (1.0 - 0.35 * smoothstep(160.0, 420.0, a)); h = mix(h, -52.0 + (n - 0.5) * 5.0 + 6.0 * smoothstep(0.92, 0.80, v), d); }
	float m = band(TUN0, TUN1, 1.0, q); if (m > 0.0) { h = mix(h, 17.0 + n * 20.0 - 6.0 * smoothstep(20.0, 120.0, a), m); } // the mountain the tunnel goes through
	h += smoothstep(604.0, 640.0, q) * (1.0 - step(TUN0, q)) * smoothstep(3.0, 9.0, a) * 8.0 * (0.4 + n2);      // rocks in front of it
	if (q > TUN1 - 1.0) { // the coast
		float c = step(TUN1, q);
		if (side < 0.5) {
			float s = BED - 8.6 * smoothstep(4.2, 17.0 + 9.0 * n, a) - 3.4 * smoothstep(20.0 + 12.0 * n2, 44.0 + 14.0 * n2, a) + (n2 - 0.5) * 1.6 * off;
			float cape = smoothstep(46.0, 20.0, abs(q - TUN1)) * smoothstep(4.0, 9.0, a) * (1.0 - smoothstep(60.0, 90.0, a)); // rocks at first, with the sea between them
			float gap = step(0.44, abs(fract((q - TUN1) * 0.066 + 0.18) - 0.5) + 0.20 * (n2 - 0.5)); s += cape * (13.0 * (1.0 - gap) + 2.0) * smoothstep(TUN1 + 44.0, TUN1 + 8.0, q);
			float tn = smoothstep(TOWN - 24.0, TOWN + 4.0, q); s = mix(s, a < 14.0 ? BED - 0.2 * smoothstep(8.0, 14.0, a) : (a < 31.0 ? -4.6 : (a < 44.0 ? -7.0 : (a < 58.0 ? -9.2 : -14.0))), tn);
			h = mix(h, s, c);
		} else { h = mix(h, BED + smoothstep(4.0, 15.0, a) * (5.0 + 5.0 * n2) + smoothstep(15.0, 90.0, a) * 16.0 * n, c); }
	}
	if (q < 70.0 || q > SEA - 70.0) {
		float l = plat(w); float k = abs(l); if (z < -2.0 && z > -6.2 && (q < 70.0 ? k < 9.5 : l > -26.2 && l < 15.7)) { return -0.5; } if (q > 70.0) { k = max(0.0, k - 12.0); } h = mix(h, BED - 0.3, (1.0 - smoothstep(10.0, 22.0, k)) * (1.0 - smoothstep(7.0, 30.0, a)) * (z < 0.0 ? 1.0 : 0.6)); { float u = dug(w); if (u > 0.0) { h = max(h, 3.4 + 7.0 * n + 3.0 * n2); } }
	}
	return h;
}

vec3 heaven(vec3 d) {
	float y = max(d.y, 0.0); vec3 mid = mix(g_sky_low.rgb, g_sky_top.rgb, 0.45); vec3 c = mix(g_sky_low.rgb, mid, smoothstep(0.0, 0.20, y)); c = mix(c, g_sky_top.rgb, smoothstep(0.10, 0.70, y));
	float a = clamp(dot(d, g_sun_dir), 0.0, 1.0); vec3 orb = g_night > 0.6 ? vec3(0.92, 0.95, 1.0) : min(g_sun.rgb * 0.5 + 0.35, vec3(1.3));
	c += g_sun.rgb * (pow(a, 9.0) * 0.16 + pow(a, 90.0) * 0.30) * (1.0 - g_night * 0.45); c = mix(c, orb * 1.35, smoothstep(0.9984, 0.9988, a));
	vec2 u = d.xz / (d.y + 0.22); float cl = nz(u * 0.055 + vec2(TIME * 0.0012, 0.0)) * 0.65 + nz(u * 0.15 - vec2(TIME * 0.002, 0.3)) * 0.35; c = mix(c, mix(g_sky_low.rgb, vec3(1.0), 0.25) * mix(1.0, 0.35, g_night), smoothstep(0.52, 0.78, cl) * smoothstep(0.02, 0.22, y) * 0.45 * (1.0 - 0.7 * g_night));
	if (g_night > 0.05) { vec2 s = floor(vec2(atan(d.x, -d.z), d.y) * 170.0); c += vec3(0.85, 0.9, 1.0) * step(0.9955, h2(s)) * smoothstep(0.04, 0.25, d.y) * smoothstep(0.35, 0.9, g_night) * (0.6 + 0.4 * sin(TIME * 2.0 + s.x)); }
	return c;
}
// Mountains a day's walk away. Out at sea there are none, only a headland on either hand.
vec3 far_land(vec3 d, float q, vec3 sky) {
	float az = atan(d.x, -d.z); float open = smoothstep(TUN1 - 10.0, TUN1 + 30.0, q) * smoothstep(1.45, 1.05, abs(az));
	for (int i = 0; i < 2; i++) {
		float k = float(i); float h = (0.19 - 0.08 * k) * (0.35 + 1.1 * nz(vec2(az * (0.10 + 0.07 * k) + along * (0.00002 + 0.00005 * k), 0.2 + 0.3 * k))) * (1.0 - open); h = floor(h * 190.0) / 190.0;
		if (d.y < h) { vec3 c = mix(g_ambient.rgb * 0.5 + g_sky_top.rgb * 0.25, g_sky_low.rgb, 0.60 - 0.24 * k); c = mix(c, c * 1.18 + 0.03, white * step(h * (0.55 + 0.3 * nz(vec2(az * 2.3, 0.6))), d.y)); sky = c; }
	}
	return sky;
}

// What the sun sees of a place: the train throws a shadow of its own over the snow, and the viaduct one into the valley.
float sunlit(vec3 p) {
	if (g_sun_dir.z > -0.05) { return 1.0; }
	float t = (p.z - 1.3) / -g_sun_dir.z; if (t < 0.0) { return 1.0; }
	vec3 s = p + g_sun_dir * t; float q = ring(s.x);
	if (s.y > -0.95 && s.y < 2.35 && abs(s.x - along - 9.0) < 15.5) { float u = s.x - along; return s.y > 0.55 && s.y < 1.75 && abs(fract(u / 2.1 + 0.5) - 0.5) < 0.36 && u < 16.0 ? 0.75 : 0.0; }
	if (q > GAP0 && q < GAP1 && s.y < -0.95) { float u = mod(q - GAP0, 13.0) - 6.5; float arch = -3.2 - (1.0 - sqrt(max(0.0, 1.0 - pow(u / 4.9, 2.0)))) * 4.9; return abs(u) < 4.9 && s.y < arch ? 1.0 : 0.0; }
	return 1.0;
}
// Warm light from the carriage windows, running along beside you.
vec3 glow(vec3 p) {
	float u = p.x - along; float a = abs(p.z); float k = smoothstep(9.5, 2.4, a) * smoothstep(-6.0, -1.2, p.y) * step(abs(u - 2.0), 15.0); float w = smoothstep(0.50, 0.30, abs(fract(u / 2.1 + 0.5) - 0.5) - 0.02 * a);
	return vec3(1.0, 0.62, 0.28) * k * k * w * (0.02 + 0.34 * g_night);
}
vec3 lit(vec3 alb, vec3 n, vec3 p, float sh) { return alb * (g_ambient.rgb * 0.30 + mix(g_sky_low.rgb, g_sky_top.rgb, n.y * 0.5 + 0.5) * 0.34 + g_sun.rgb * max(dot(n, g_sun_dir), 0.0) * 0.46 * sh + glow(p)); }

// A pine as the television draws it, but standing in the round: how wide it is so high up, in steps.
float tier(float y, float tall) { float u = y / tall; if (u < 0.12 || u > 1.0) { return u < 0.12 && u > 0.0 ? 0.10 : 0.0; } return (1.0 - u) * (0.72 + 0.34 * (1.0 - fract(u * 4.6))) * 0.30 * tall * 0.5 + 0.06; }

float town_z(int i) { return -22.0 - 13.0 * float(i); }
vec3 houses(vec2 p, float n, float low, float seed, vec3 back, out float hit) { // a row of little houses, as flat as scenery: wall, roof, lit windows
	float id = floor(p.x / n); float u = fract(p.x / n) * n - n * 0.5; float r = h1(id + seed); hit = 0.0; if (r < 0.14) { return back; }
	float hw = n * (0.34 + 0.10 * h1(id + seed + 3.0)); float top = low + 2.6 + 2.4 * r; float ridge = top + 1.5 + h1(id + 5.0 + seed); float y = p.y; float slope = ridge - (ridge - top) * abs(u) / hw;
	if (abs(u) > hw + 0.3 || y > slope + 0.25 || y < low) { float c = step(abs(u - hw * 0.45), 0.32) * step(y, ridge + 0.5) * step(top, y); hit = c; return mix(back, vec3(0.42, 0.30, 0.27) * (g_ambient.rgb * 0.6 + g_sun.rgb * 0.10), c); }
	hit = 1.0; vec3 wall = mix(mix(vec3(0.66, 0.24, 0.20), vec3(0.84, 0.66, 0.38), step(0.35, r)), mix(vec3(0.34, 0.47, 0.56), vec3(0.86, 0.82, 0.74), step(0.82, r)), step(0.6, r)); if (abs(u) > hw) { return back; }
	vec3 c = wall * (g_ambient.rgb * 0.5 + g_sky_low.rgb * 0.30 + g_sun.rgb * 0.06); if (y > slope - 0.35 && y > top - 0.3) { return mix(vec3(0.30, 0.20, 0.20), vec3(0.95), white) * (g_ambient.rgb * 0.55 + g_sky_low.rgb * 0.30); }
	vec2 g = vec2(abs(fract(u / 1.5) - 0.5) * 1.5, abs(fract((y - low) / 1.9) - 0.55) * 1.9); if (g.x < 0.33 && g.y < 0.45 && y < top - 0.2 && y > low + 0.2) { c = mix(vec3(0.20, 0.24, 0.34) + g_sky_low.rgb * 0.15, vec3(1.0, 0.72, 0.34) * 1.25, step(0.32, h2(vec2(floor(u / 1.5) + id * 7.0, floor((y - low) / 1.9)))) * smoothstep(0.15, 0.5, g_night + 0.2)); }
	return c;
}

vec3 sea(vec3 ro, vec3 d, float t, vec3 sky0) {
	vec3 p = ro + d * t; float c = exp2(floor(log2(max(t * 0.012, 0.25)) + 0.5)); vec2 g = floor(p.xz / vec2(c * 2.2, c)) * vec2(c * 2.2, c);      // little squares, larger further out
	float a = TIME * 0.9; float s = nz(g * 0.013 + vec2(a * 0.010, a * 0.006)) + 0.6 * nz(g * 0.041 - vec2(a * 0.016, -a * 0.011)) - 0.75; float s2 = h2(g + floor(TIME * 3.0 + h2(g) * 3.0)) - 0.5;
	vec3 n = normalize(vec3(s * 0.34 + s2 * 0.13, 1.0, s * 0.26 + s2 * 0.16 - 0.03)); vec3 r = reflect(d, n); r.y = abs(r.y); float f = 0.05 + 0.95 * pow(1.0 - clamp(dot(-d, n), 0.0, 1.0), 4.0);
	vec3 deep = mix(vec3(0.030, 0.15, 0.26), vec3(0.05, 0.28, 0.36), clamp(s + 0.5, 0.0, 1.0)) * (g_ambient.rgb * 0.8 + g_sun.rgb * 0.16) * mix(1.0, 0.55, g_night); vec3 up = mix(g_sky_low.rgb, g_sky_top.rgb, smoothstep(0.0, 0.5, r.y)); vec3 col = mix(deep, up, clamp(f, 0.0, 0.92));
	float gl = clamp(dot(r, g_sun_dir), 0.0, 1.0); col += g_sun.rgb * (step(0.958, gl) * 0.9 + pow(gl, 14.0) * 0.28) * mix(1.0, 0.75, g_night);      // the road of light
	float shore = land(p.x, p.z) - WET; col = mix(col, g_ambient.rgb * 0.45 + g_sky_low.rgb * 0.45, step(-0.55 + 0.35 * sin(TIME * 0.8 + p.x * 0.11) + s * 0.8, shore) * step(t, 260.0)); return col;
}

// A flat figure standing at `at`, facing us: u sideways, y up from its feet.
vec2 card(vec3 ro, vec3 d, vec3 at, out float t) { vec2 e = at.xz - ro.xz; float l = length(d.xz); vec2 f = d.xz / l; t = dot(e, f) / l; vec3 p = ro + d * t; return vec2(f.x * e.y - f.y * e.x, p.y - at.y) * vec2(-1.0, 1.0); }

// The station of the harbour town (harbour.gd): two rooms of brick with an archway between them, through which you see the sea, and a canopy on thin posts.
vec3 harbour(vec3 ro, vec3 d, vec3 inv, float mid, vec3 col, inout float T) {
	vec3 dim_ = g_ambient.rgb * 0.5 + g_sky_low.rgb * 0.30; vec3 warm = vec3(1.0, 0.62, 0.30); float tz = (-5.8 - ro.z) * inv.z; vec3 w = ro + d * tz; w.x -= mid; float a = abs(w.x); float y = w.y + 0.5;
	if (tz < T + 2.0 && a < 7.0 && y > 0.0 && y < 4.6) {
		bool arch = a < 1.75 && y < 3.0 || y >= 3.0 && length(vec2(a / 1.75, (y - 3.0) / 0.85)) < 1.0; float roof_ = 4.55 - 0.0 * a; vec3 o = vec3(-1.0);
		if (!arch && a < 6.6 && y < 3.1) {
			vec2 b = vec2(w.x / 0.42 + 0.5 * mod(floor(y / 0.16), 2.0), y / 0.16); o = mix(vec3(0.52, 0.22, 0.17), vec3(0.62, 0.29, 0.22), h2(floor(b))) * (0.90 + 0.10 * step(0.08, min(fract(b.x), fract(b.y)))); if (y < 0.4 || abs(y - 3.02) < 0.08 || a < 2.24) { o = vec3(0.80, 0.74, 0.64); }
			float win = min(abs(a - 3.0), abs(a - 5.55)); if (win < 0.50 && abs(y - 1.78) < 0.82) { o = vec3(0.90, 0.88, 0.84); if (win < 0.42 && abs(y - 1.78) < 0.74 && win > 0.03 && abs(y - 1.95) > 0.03) { o = mix(vec3(0.35, 0.40, 0.48), vec3(2.4, 1.5, 0.7), 0.25 + 0.75 * g_night); } } if (abs(a - 4.28) < 0.46 && y > 0.4 && y < 2.5) { o = vec3(0.16, 0.34, 0.30) * (abs(a - 4.28) > 0.40 ? 2.2 : 1.0); }
		} else if (!arch && y >= 3.1 && a < 6.9) { o = mix(vec3(0.24, 0.34, 0.32), vec3(0.95), white * step(3.3, y)) * (0.92 + 0.08 * step(0.1, fract(y / 0.22))); }
		if (o.x > -0.5) { col = o * dim_ * 1.15 + o * warm * (0.04 + 0.45 * g_night) * smoothstep(5.0, 1.0, abs(abs(w.x) - 4.0) + abs(y - 1.9)); T = tz; }
	}
	if (tz < T + 1.5 && a < 1.3 && y > 4.4 && y < 8.4) { float top = 7.9 - a * 0.9; if (y < top) { col = vec3(0.62, 0.29, 0.22) * dim_ * 1.1; float r = length(vec2(a, y - 7.0 + 0.6)); if (r < 0.62) { col = r > 0.53 ? vec3(0.85, 0.62, 0.25) * dim_ * 1.3 : vec3(0.95, 0.92, 0.85) * (dim_ * 1.2 + 0.35 * g_night); } } } // the little tower with the clock
	tz = (-2.9 - ro.z) * inv.z; w = ro + d * tz; w.x -= mid; a = abs(w.x); y = w.y + 0.5;
	if (tz < T && a < 12.5) { float u = abs(mod(a + 2.0, 4.0) - 2.0); vec3 g = vec3(0.13, 0.32, 0.28) * dim_ * 1.4; if (a < 12.2 && y > 0.0 && y < 2.95 && (u < (y < 0.4 ? 0.12 : 0.065) || y > 2.1 && length(vec2(u - 1.1, y - 2.1) / vec2(1.1, 0.85)) > 0.93 && length(vec2(u - 1.1, y - 2.1) / vec2(1.1, 0.85)) < 1.08 && u < 1.1)) { col = g; T = tz; } }
	tz = (-2.0 - ro.z) * inv.z; w = ro + d * tz; w.x -= mid; a = abs(w.x); y = w.y + 0.5; // its edge, striped, with teeth of wood
	if (tz > 0.0 && tz < T && a < 12.4 && y > 2.60 + 0.13 * step(0.5, fract(w.x / 0.26)) && y < 3.04) { col = mix(vec3(0.94, 0.90, 0.80), vec3(0.36, 0.52, 0.49), step(0.5, fract(w.x / 1.6))) * dim_ * 1.25; T = tz; }
	if (d.y > 0.0) { float ty = (2.62 + 0.0 - ro.y) * inv.y; vec3 p = ro + d * ty; p.x -= mid; if (ty < T && abs(p.x) < 12.4 && p.z < -2.0 && p.z > -5.9) { col = mix(vec3(0.94, 0.90, 0.80), vec3(0.36, 0.52, 0.49), step(0.5, fract(p.x / 1.6))) * (dim_ * 0.75 + warm * 0.35 * g_night * smoothstep(3.0, 0.3, abs(mod(p.x + 4.0, 8.0) - 4.0))); T = ty; } }
	for (int i = -1; i < 2; i++) { vec3 l = vec3(mid + 8.0 * float(i), 1.95, -3.7); float k = dot(normalize(l - ro), d); float m = length(l - ro); if (m < T + 1.0) { col += warm * (smoothstep(cos(0.16 / m), cos(0.11 / m), k) * 1.4 + exp(-(1.0 - k) * m * m * 1.6) * (0.05 + 0.40 * g_night)); } }
	return col;
}
vec3 scene(vec3 ro, vec3 d, float soft_) {
	float q0 = ring(along); vec3 inv = 1.0 / mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5))); ro.x += along;
	// ---- in the tunnel there is nothing but the tunnel, and the light at the end of it
	float tw = min((3.0 * sign(d.z) - ro.z) * inv.z, d.y > 0.0 ? (3.5 - ro.y) * inv.y : (BED - ro.y) * inv.y); float du = dug(ro.x + d.x * tw);
	if (du > 0.0 && dug(ro.x) > 0.0) {
		vec3 p = ro + d * tw; float sm = smear * 0.5 * soft_; p.x += sm; vec3 c = floor(vec3(p.x / 0.8 + 0.5 * mod(floor(p.y / 0.42), 2.0), p.y / 0.42, p.z / 0.5)); c.x = mod(c.x, 20.0); float h = h2(c.xy + c.z * 17.0); /* the same twenty bricks between one lamp and the next */ float ends = smoothstep(18.0, 0.0, du) * 0.8;
		float u = mod(p.x + 8.0, 16.0) - 8.0; float lamp = exp(-(u * u + pow(p.y - 2.3, 2.0) * 1.6) * 0.10); vec3 st = mix(vec3(0.16, 0.14, 0.17), vec3(0.26, 0.23, 0.24), h) * (1.0 - 0.35 * step(0.86, max(fract(p.x / 0.8 + 0.5 * mod(floor(p.y / 0.42), 2.0)), fract(p.y / 0.42))));
		vec3 o = st * (vec3(1.0, 0.56, 0.22) * lamp * 1.9 + vec3(1.0, 0.62, 0.30) * 0.34 * smoothstep(0.46, 0.25, abs(fract((p.x - along) / 2.1 + 0.5) - 0.5)) * smoothstep(-1.2, 0.4, p.y) + 0.035 + ends * (g_sky_low.rgb * 0.5 + g_ambient.rgb * 0.5)); // a lamp every sixteen metres, and the light of our own windows
		if (abs(u) < 0.16 && abs(p.y - 2.3) < 0.20 && abs(p.z) > 2.9) { o = vec3(1.9, 1.25, 0.60); }
		if (abs(u - 4.0) < 0.8 && p.y < 1.5 && abs(p.z) > 2.9) { o *= 0.25; }      // places to step aside
		return o;
	}
	// ---- the land, step by step, every one a little longer
	float t = 1.9; float hit = -1.0; float far = 430.0; int steps = g_rt.x > 1.5 ? 46 : 34; float grow = pow(far / t, 1.0 / float(steps)); float was = t; vec3 p;
	float tb = d.y < 0.0 ? (BED - ro.y) * inv.y : 1e5; if (abs(ro.z + d.z * tb) < 2.72 && tb < far) { if (dug(ro.x + d.x * tb) < 0.0) { hit = tb; } }
	for (int i = 0; i < steps && hit < 0.0; i++) {
		p = ro + d * t; if (d.y > 0.0 && p.y > 46.0) { break; }
		if (p.y < max(land(p.x, p.z), WET)) { float a = was; float b = t; for (int k = 0; k < 5; k++) { float m = (a + b) * 0.5; p = ro + d * m; if (p.y < max(land(p.x, p.z), WET)) { b = m; } else { a = m; } } hit = b; break; }
		was = t; t *= grow;
	}
	vec3 sky = heaven(d); vec3 back = far_land(d, q0, sky); vec3 col = back; vec3 haze = mix(g_sky_low.rgb, g_sky_top.rgb, 0.18); float T = 1e5; float at_sea = smoothstep(TUN1 - 4.0, TUN1, q0);
	if (hit < 0.0 && d.y < -0.0004 && d.z < 0.0 && at_sea > 0.5) { hit = (WET - ro.y) * inv.y; if (hit > far * 0.8) { T = hit; col = mix(sea(ro, d, hit, sky), haze, smoothstep(300.0, 2600.0, hit) * 0.75); hit = -1.0; } }
	if (hit > 0.0) {
		T = hit; p = ro + d * hit; float q = ring(p.x); float h = land(p.x, p.z); float a = abs(p.z);
		if (h < WET && at_sea > 0.5) { T = (WET - ro.y) * inv.y; col = sea(ro, d, T, sky); }
		else {
			float e = max(0.25, hit * 0.012); vec3 n = normalize(vec3(land(p.x - e, p.z) - land(p.x + e, p.z), 2.0 * e, land(p.x, p.z - e) - land(p.x, p.z + e))); float s = exp2(floor(log2(max(0.10, hit * 0.006)) + 0.5)); vec3 c = floor(p / s); float r = h2(c.xz + c.y * 31.0); float sh = sunlit(p + n * 0.1); float sm = clamp(1.0 - smear * 2.2 / max(1.0, a - 1.0), 0.15, 1.0);
			vec3 snow = mix(vec3(0.34, 0.44, 0.24), vec3(0.93, 0.95, 1.0), white) * (0.965 + 0.05 * r * sm); vec3 rock = mix(vec3(0.34, 0.31, 0.34), vec3(0.47, 0.43, 0.43), r * sm); vec3 alb = mix(rock, snow, smoothstep(0.50, 0.66, n.y + 0.10 * (r - 0.5)));
			if (q > TUN1 && p.z < 0.0 && h < WET + 1.6) { alb = mix(vec3(0.70, 0.60, 0.47), vec3(0.50, 0.43, 0.36), smoothstep(WET + 0.9, WET, h)) * (0.94 + 0.10 * r); } // sand, where the waves have been
			if (a < 2.6 && h < BED + 0.6) { alb = mix(vec3(0.44, 0.41, 0.42), alb, 0.45) * (0.9 + 0.2 * r * sm); if (abs(fract(p.x / 0.72) - 0.5) < 0.18 && a < 1.25) { alb = mix(vec3(0.27, 0.19, 0.15), alb, smoothstep(0.0, 0.5, smear)); } if (abs(a - 0.62) < 0.05) { alb = vec3(0.62, 0.66, 0.74); } } // gravel, sleepers and rails: all you see of them is from the end of the train
			if (abs(q - 510.0 - 9.0 * sin(p.z * 0.021)) < 9.0 + 3.0 * nz(p.xz * 0.02) && a > 3.0 && q > GAP0 && q < GAP1) { float ice = step(0.60, nz(p.xz * 0.02)); alb = mix(vec3(0.05, 0.13, 0.20), vec3(0.62, 0.76, 0.86), ice); alb += g_sky_low.rgb * 0.16 * (1.0 - ice); n = vec3(0.0, 1.0, 0.0); } // the river
			float pl = plat(p.x); bool town_ = q > 600.0; bool deck = (town_ ? pl > -26.2 && pl < 15.7 : abs(pl) < 9.5) && (q < 30.0 || q > SEA - 40.0) && p.z < -2.0 && p.z > -6.2; if (deck && town_) { vec2 g = vec2(p.x + 0.5 * mod(floor(p.z), 2.0), p.z); float e = step(0.05, min(fract(g.x), fract(g.y))); alb = mix(vec3(0.52, 0.49, 0.48), vec3(0.66, 0.62, 0.59), h2(floor(g))) * (0.86 + 0.14 * e); sh *= step(12.3, abs(pl + 4.25)); if (p.z > -2.35) { alb = vec3(0.90, 0.86, 0.74); } n = vec3(0.0, 1.0, 0.0); } else if (deck) { alb = mix(vec3(0.50, 0.35, 0.23), vec3(0.60, 0.43, 0.29), h1(floor(p.x / 0.3))) * (0.9 + 0.1 * step(0.08, fract(p.x / 0.3))); alb = mix(alb, vec3(0.92), white * step(0.45, nz(p.xz * 0.09)) * step(p.z, -4.3)); sh *= step(5.6, abs(plat(p.x))); if (p.z > -2.35) { alb = vec3(0.90, 0.80, 0.52); } n = vec3(0.0, 1.0, 0.0); }
			col = lit(alb, n, p, sh);
			if (dug(p.x) > -3.0 && a > 0.0 && p.y > BED + 0.3 && a < 4.0) { float y = p.y - BED; float in_ = max(a / 2.9, (y - 2.0) > 0.0 ? length(vec2(a / 2.9, (y - 2.0) / 2.6)) : 0.0); if (in_ < 1.0) { col = vec3(0.015, 0.013, 0.02) + vec3(0.9, 0.5, 0.2) * 0.05; } else if (in_ < 1.28) { col = lit(mix(vec3(0.52, 0.48, 0.50), vec3(0.64, 0.60, 0.60), r), n, p, sh); } } // the mouth of the tunnel
			if (g_night > 0.05 && q < 40.0) { float u = abs(plat(p.x)) - 8.7; vec3 l = vec3(u, p.y - 2.2, p.z + 5.7); float m = dot(l, l); col += alb * vec3(1.0, 0.62, 0.28) * 1.6 / (1.0 + m * 0.35) * smoothstep(0.1, 0.6, g_night) * step(m, 190.0); }
			col = mix(col, haze, 1.0 - exp(-hit / 380.0));
		}
	}
	// ---- pines, from cell to cell
	float cell = 5.2; vec2 dir = normalize(d.xz); float fl = length(d.xz); vec2 o2 = ro.xz; vec2 id = floor(o2 / cell); vec2 st = sign(dir); vec2 dl = abs(cell / max(abs(dir), vec2(1e-4))); vec2 nx = (id + max(st, 0.0)) * cell; vec2 tm = (nx - o2) / mix(dir, vec2(1e-4), lessThan(abs(dir), vec2(1e-4))); float lim = min(T * fl, q0 > GAP0 - 20.0 && q0 < GAP1 + 20.0 ? 215.0 : 120.0); float tc = 0.0;
	for (int i = 0; i < (g_rt.x > 1.5 ? 46 : 24); i++) {
		float r = h2(id + 11.0); vec2 c = (id + 0.5 + 0.34 * (vec2(h2(id + 3.0), h2(id + 7.0)) - 0.5) * 2.0) * cell; float q = ring(c.x); float a = abs(c.y);
		float wood = q < GAP0 ? mix(0.30, 0.80, smoothstep(0.42, 0.56, nz(c * 0.0042 + 0.2))) * smoothstep(14.0, 40.0, q) : (q < TUN0 ? 0.55 : (q > TUN1 && c.y > 0.0 ? 0.42 * smoothstep(8.0, 20.0, a) : 0.0)); if (q < 40.0 && a > 14.0) { wood = max(wood, 0.5); } if (q > SEA - 90.0 && a < 46.0) { wood = 0.0; }
		if (r < wood && a > 6.4) {
			vec2 e = c - o2; float s = dot(e, dir); float u = dir.x * e.y - dir.y * e.x; float tall = 4.6 + 5.4 * h2(id + 23.0);
			if (s > 1.5 && s < lim && abs(u) < 1.9) {
				float y = ro.y + d.y * s / fl; float g = land(c.x, c.y) - 0.3; float px = max(0.16, s * 0.006); float yy = (floor((y - g) / px) + 0.5) * px; u += smear * soft_ * abs(dir.y) * 0.5; float uu = (floor(u / px) + 0.5) * px; float w = tier(yy, tall);
				if (abs(uu) < w && (q > TUN1 ? g > WET + 1.5 : g > -50.0 || abs(q - 510.0 - 9.0 * sin(c.y * 0.021)) > 17.0)) {
					float k = uu / w; vec3 n = normalize(vec3(-dir.x, 0.45, -dir.y) * sqrt(max(0.05, 1.0 - k * k)) + vec3(dir.y, 0.0, -dir.x) * k); float v = yy / tall; float sn = white * step(0.60 - 0.25 * h2(vec2(floor(uu / px), floor(yy / px)) + id), fract(v * 4.6)) * step(0.12, v) * step(h2(vec2(floor(uu / px) + 5.0, floor(yy / px)) + id * 3.0), 0.80); vec3 alb = mix(v < 0.12 ? vec3(0.27, 0.19, 0.15) : mix(vec3(0.10, 0.20, 0.15), vec3(0.16, 0.30, 0.21), v + 0.25 * r), vec3(0.88, 0.91, 0.98), sn);
					vec3 at = vec3(ro.x + dir.x * s, y, ro.z + dir.y * s); T = s / fl; col = mix(lit(alb, n, at, sunlit(at)), haze, 1.0 - exp(-T / 330.0)); break;
				}
			}
		}
		if (tc > lim) { break; }
		if (tm.x < tm.y) { tc = tm.x; tm.x += dl.x; id.x += st.x; } else { tc = tm.y; tm.y += dl.y; id.y += st.y; }
	}
	// ---- poles and wires, which rise and fall
	float side = sign(d.z);
	if (side > 0.0) {
		float tz = (4.1 - ro.z) * inv.z; vec3 w = ro + d * tz; float q = ring(w.x);
		if (tz < T && dug(w.x) < -4.0 && abs(plat(w.x)) > 17.0) {
			w.x += smear * soft_ * 0.5; float u = mod(w.x, 34.0) - 17.0; float a = abs(u); float sag = 3.3 - 0.95 * (1.0 - pow(a / 17.0, 2.0)); float th = max(0.016, tz * 0.0024); vec3 dark = vec3(0.16, 0.13, 0.14) * (g_ambient.rgb * 0.7 + g_sun.rgb * 0.1);
			if (abs(w.y - sag) < th || abs(w.y - sag + 0.34) < th) { col = mix(col, dark, 0.8); }
			if (a > 16.88 && w.y < 3.7 || a > 16.2 && abs(w.y - 3.32) < 0.06) { col = dark + glow(w) * 0.2; T = tz; }
		}
	}
	// ---- the wall along the viaduct
	if (abs(d.z) > 1e-4) {
		float tz = (2.75 * side - ro.z) * inv.z; vec3 w = ro + d * tz; float q = ring(w.x);
		if (tz > 0.0 && tz < T && q > GAP0 + 6.0 && q < GAP1 - 6.0) { w.x += smear * soft_; float u = mod(w.x, 6.5); float top = u < 0.7 ? -0.10 : -0.42; if (w.y < top) { vec3 n = vec3(0.0, 0.0, -side); float r = h2(floor(vec2(w.x / 0.7 + 0.5 * mod(floor(w.y / 0.3), 2.0), w.y / 0.3))); vec3 alb = w.y > top - 0.14 ? mix(vec3(0.6), vec3(0.95), white) : mix(vec3(0.50, 0.44, 0.43), vec3(0.62, 0.56, 0.53), r * clamp(1.0 - smear, 0.2, 1.0)); col = lit(alb, w.y > top - 0.14 ? vec3(0.0, 1.0, 0.0) : n, w, 1.0); T = tz; } }
	}
	// ---- houses: a village by the hollow, a town by the sea
	if (d.z < 0.0) {
		for (int i = 2; i >= 0; i--) {
			float z = town_z(i); float tz = (z - ro.z) * inv.z; vec3 w = ro + d * tz; float q = ring(w.x); float town = q > TOWN - 6.0 * float(i) ? 1.0 : 0.0; if (!(town > 0.5 || q < 66.0 && i == 2) || tz > T + 1.0) { continue; }
			float hh; float low = town > 0.5 ? -4.6 - 2.3 * float(i) : land(w.x, z) - 0.2; vec3 c = houses(vec2(w.x, w.y), town > 0.5 ? 7.4 : 15.0, low, 3.0 + 9.0 * float(i), col, hh); if (hh > 0.5) { col = mix(c, haze, 1.0 - exp(-tz / 240.0)); T = min(T, tz); }
		}
	}
	// ---- on the way: two cabins with the lamp lit, a snowman somebody has built, a deer that looks up
	if (q0 < GAP0 - 10.0 && T > 6.0) {
		float way = mod(along, SEA * 2.0) > SEA ? -1.0 : 1.0; float base = along - way * q0;      // the same things on the way back, in the other order
		for (int i = 0; i < 4; i++) {
			vec2 at = i == 0 ? vec2(182.0, -21.0) : (i == 1 ? vec2(318.0, 22.0) : (i == 2 ? vec2(118.0, -8.6) : vec2(262.0, -11.5))); if (at.y * d.z < 0.0 || abs(at.x - q0) > 90.0) { continue; } float tt; vec3 w = vec3(base + way * at.x, 0.0, at.y); w.y = land(w.x, w.z) - 0.1; vec2 u = card(ro, d, w, tt); if (tt > T + 0.6 || tt < 0.0) { continue; }
			if (i < 2) { float hh; vec3 c = houses(vec2(u.x + 9.0 * 15.0 + 7.5, u.y), 15.0, 0.0, 2.0 + float(i) * 5.0, col, hh); if (hh > 0.5 && abs(u.x) < 7.4) { col = mix(c, haze, 1.0 - exp(-tt / 330.0)); T = tt; } float sx = u.x - 2.6 - 0.10 * (u.y - 6.0) - 0.5 * sin(u.y * 0.6 - TIME * 0.7); float sm = smoothstep(0.35 + 0.10 * (u.y - 6.0), 0.0, abs(sx)) * step(6.2, u.y) * smoothstep(15.0, 7.0, u.y); col = mix(col, g_ambient.rgb * 0.45 + g_sky_low.rgb * 0.45, sm * 0.5); }
			else if (i == 2) { u = (floor(u / 0.06) + 0.5) * 0.06; float b = min(min(length(u - vec2(0.0, 0.42)) / 0.50, length(u - vec2(0.0, 1.05)) / 0.36), length(u - vec2(0.0, 1.55)) / 0.26); vec3 o = vec3(-1.0); if (b < 1.0) { o = vec3(0.90, 0.93, 1.0); if (abs(abs(u.x) - 0.09) < 0.035 && abs(u.y - 1.62) < 0.04 || abs(u.x) < 0.04 && (abs(u.y - 1.16) < 0.04 || abs(u.y - 0.98) < 0.04)) { o = vec3(0.12); } if (abs(u.y - 1.52) < 0.035 && u.x > -0.02 && u.x < 0.22) { o = vec3(0.95, 0.48, 0.15); } if (abs(u.y - 1.32) < 0.05) { o = vec3(0.75, 0.22, 0.20); } } if (abs(u.x) < 0.30 && abs(u.y - 1.78) < 0.03 || abs(u.x) < 0.19 && u.y > 1.78 && u.y < 2.08) { o = vec3(0.16, 0.15, 0.20); } if (o.x > -0.5) { col = lit(o, normalize(vec3(u.x, 0.4, -0.7)), vec3(w.x, 0.0, w.z), 1.0); T = tt; } }
			else { u = (floor(u / 0.055) + 0.5) * 0.055; u.x *= way; vec3 o = vec3(-1.0); float l = abs(u.x) < 0.52 ? min(abs(abs(u.x) - 0.40), abs(abs(u.x) - 0.28)) : 1.0; if (length((u - vec2(0.0, 1.0)) / vec2(0.58, 0.28)) < 1.0) { o = vec3(0.50, 0.34, 0.23); } else if (u.y > 0.0 && u.y < 0.9 && l < 0.045) { o = vec3(0.36, 0.24, 0.17); } else if (u.x > 0.36 && u.x < 0.66 && u.y > 1.0 && abs(u.x - 0.44 - (u.y - 1.0) * 0.28) < 0.11 && u.y < 1.62) { o = vec3(0.50, 0.34, 0.23); } else if (length((u - vec2(0.70, 1.70)) / vec2(0.20, 0.13)) < 1.0) { o = vec3(0.47, 0.31, 0.21); } else if (abs(u.x - 0.58 - 0.10 * sin(u.y * 9.0)) < 0.035 && u.y > 1.78 && u.y < 2.22 || abs(u.x - 0.72 + 0.10 * sin(u.y * 9.0)) < 0.035 && u.y > 1.78 && u.y < 2.22) { o = vec3(0.70, 0.60, 0.45); } else if (length(u - vec2(-0.58, 1.08)) < 0.10) { o = vec3(0.92); } if (o.x > -0.5) { col = lit(o, normalize(vec3(0.0, 0.5, -0.6)), vec3(w.x, 0.0, w.z), 1.0) * 1.15; T = tt; } }
		}
	}
	// ---- out at sea: the lighthouse, two boats
	if (at_sea > 0.5 && d.z < 0.0) {
		float turn = floor(along / (SEA * 2.0)) * SEA * 2.0 + SEA; float tl; vec2 c = card(ro, d, vec3(turn + 95.0, WET, -190.0), tl); // on its rock
		float rk = 7.0 * (1.0 - pow(c.x / (21.0 + 5.0 * nz(vec2(c.x * 0.03, 0.1))), 2.0)) + 2.0 * nz(vec2(c.x * 0.02, 0.5)); if (tl < T && c.y > 0.0 && c.y < rk) { col = mix(lit(mix(vec3(0.36, 0.33, 0.36), vec3(0.9), white * step(rk - 2.0, c.y)), vec3(0.0, 0.6, 0.3), vec3(0.0, 0.0, -99.0), 1.0), haze, 0.35); }
		float y = c.y - 5.0; float tw2 = 2.6 - 0.045 * y; if (tl < T + 60.0 && y > 0.0 && y < 26.0 && abs(c.x) < (y > 20.5 ? 1.5 : tw2)) { vec3 alb = fract(y / 10.5) < 0.5 ? vec3(0.92, 0.90, 0.86) : vec3(0.78, 0.22, 0.20); col = y > 21.0 && y < 24.2 ? vec3(1.2, 0.95, 0.55) : mix(lit(y > 24.2 ? vec3(0.45, 0.16, 0.16) : alb, normalize(vec3(c.x * 0.3, 0.1, 0.9)), vec3(0.0, 0.0, -99.0), 1.0), haze, 0.28); }
		float beam = pow(max(0.0, cos(TIME * 0.7)), 24.0); vec2 lp = vec2(c.x, y - 22.5); col += vec3(1.0, 0.86, 0.55) * (exp(-dot(lp, lp) * 0.02) * (0.25 + 1.6 * beam) + exp(-abs(lp.y) * 0.5) * exp(-abs(lp.x) * 0.012) * 0.10 * beam) * smoothstep(0.2, 0.7, g_night) * step(tl, T + 60.0);
		for (int i = 0; i < 2; i++) {
			float k = float(i); vec3 b = vec3(turn - 95.0 - 75.0 * k + 6.0 * sin(TIME * 0.05 + k), WET + 0.15 * sin(TIME * 0.9 + k * 2.0), -82.0 - 60.0 * k); float tb; vec2 u = card(ro, d, b, tb); if (tb > T) { continue; } u.x *= k < 0.5 ? 1.0 : -1.0; vec3 o = vec3(-1.0);
			if (u.y > 0.0 && u.y < 1.5 + 0.10 * abs(u.x) && abs(u.x) < 3.4 + 0.5 * u.y) { o = u.y > 1.15 ? vec3(0.9, 0.86, 0.78) : (k < 0.5 ? vec3(0.20, 0.42, 0.55) : vec3(0.70, 0.22, 0.20)); } else if (u.y > 1.0 && u.y < 3.6 && abs(u.x + 0.8) < 1.0) { o = abs(u.y - 2.7) < 0.35 && abs(u.x + 0.8) < 0.7 ? vec3(-2.0) : vec3(0.92, 0.89, 0.82); } else if (abs(u.x - 1.3) < 0.10 && u.y > 0.0 && u.y < 6.4) { o = vec3(0.35, 0.25, 0.20); }
			if (o.x > -0.5) { col = mix(lit(o, vec3(0.0, 0.5, 0.5), vec3(0.0, 0.0, -99.0), 1.0), haze, 0.15 + 0.1 * k); } else if (o.x < -1.5) { col = mix(vec3(0.3, 0.38, 0.48), vec3(1.5, 1.0, 0.5), smoothstep(0.1, 0.5, g_night)); } col += vec3(1.0, 0.75, 0.40) * exp(-dot(u - vec2(1.3, 6.6), u - vec2(1.3, 6.6)) * 1.6) * (0.3 + 1.2 * g_night);
		}
	}
	// ---- the platform as it stands there (station.gd): the wall with its windows, posts, the roof, two lamps, and whoever waves
	if (d.z < 0.0 && q0 > SEA - 90.0) { col = harbour(ro, d, inv, floor(along / SEA + 0.5) * SEA + 6.25 - 4.25, col, T); }
	if (d.z < 0.0 && (q0 < 90.0 || q0 > SEA - 90.0)) {
		bool wood_ = q0 < 90.0; float mid = floor(along / SEA + 0.5) * SEA + 6.25; vec3 dim_ = g_ambient.rgb * 0.5 + g_sky_low.rgb * 0.30;
		float tz = (-6.15 - ro.z) * inv.z; vec3 w = ro + d * tz; w.x -= mid; float a = abs(w.x);
		if (wood_ && tz < T + 2.0 && a < 5.4 && w.y > -0.5 && w.y < 1.95) {
			float u = abs(a - 3.4); bool hole = u < 0.84 && w.y > 0.50 && w.y < 1.52; vec3 o = mix(vec3(0.20, 0.38, 0.35), vec3(0.26, 0.46, 0.42), h1(floor(w.x / 0.49))) * (0.92 + 0.08 * step(0.06, fract(w.x / 0.49)));
			if (u < 0.95 && w.y > 0.40 && w.y < 1.62) { o = vec3(0.90, 0.84, 0.72); } if (hole && u > 0.05 && abs(w.y - 1.0) > 0.03) { o = vec3(-1.0); }
			if (abs(w.x + 2.3) < 0.75 && w.y > 0.33 && w.y < 1.56) { o = abs(w.x + 2.3) < 0.66 && w.y > 0.42 && w.y < 1.48 ? vec3(0.95, 0.92, 0.84) * (fract(w.y / 0.12) < 0.35 && abs(w.x + 2.3) < 0.55 && w.y < 1.25 ? 0.5 : 1.0) : vec3(0.28, 0.20, 0.15); }
			if (w.x > 1.1 && w.x < 3.5 && (abs(w.y + 0.07) < 0.04 || abs(w.y - 0.17) < 0.06 || abs(w.y - 0.33) < 0.06)) { o = vec3(0.52, 0.36, 0.25); }
			if (o.x > -0.5) { col = o * dim_ + o * vec3(1.0, 0.62, 0.30) * (0.06 + 0.55 * g_night) * smoothstep(5.0, 0.5, length(vec2(w.x, w.y - 1.7))); T = tz; }
		}
		for (int i = 0; i < 6; i++) { // friends who stay behind
			vec4 f = folk[i]; if (f.z < 0.1) { continue; } float tf; vec2 u = card(ro, d, vec3(mid + f.x, -0.5, -f.y), tf) / f.z; if (tf > T || u.y < 0.0 || u.y > 1.35) { continue; } u = (floor(u * 26.0) + 0.5) / 26.0; vec3 o = vec3(-1.0); vec3 coat = coats[i].rgb; float wv = 0.5 * sin(TIME * 9.0 + float(i));
			if (u.y < 0.20) { if (abs(abs(u.x) - 0.09) < 0.07) { o = vec3(0.16, 0.12, 0.13); } } else if (u.y < 0.68) { if (abs(u.x) < 0.26 - 0.24 * (u.y - 0.20)) { o = u.y > 0.60 ? coat * 0.5 + 0.35 : coat; } } else if (length(u - vec2(0.0, 0.86)) < 0.22) { o = u.y > 0.94 ? coat * 0.7 + 0.18 : vec3(0.90, 0.66, 0.50); if (u.y > 0.82 && u.y < 0.90 && abs(abs(u.x) - 0.09) < 0.035) { o = vec3(0.06); } }
			if (f.w > 0.5 && u.y > 0.54 && u.y < 1.18 && abs(u.x - 0.24 - (u.y - 0.54) * (0.45 + wv)) < 0.06) { o = u.y > 1.06 ? vec3(0.75) : coat * 0.9; }
			if (o.x > -0.5) { col = o * (g_ambient.rgb * 0.5 + g_sky_low.rgb * 0.34) + o * vec3(1.0, 0.6, 0.3) * (0.10 + 0.40 * g_night); T = tf; }
		}
		tz = (-3.2 - ro.z) * inv.z; w = ro + d * tz; w.x -= mid; a = abs(w.x); if (wood_ && tz < T + 1.0) {
			vec3 wood = vec3(0.34, 0.22, 0.14) * dim_; float u = abs(mod(a + 2.1, 4.2) - 2.1);
			if (a < 5.5 && w.y > 2.02 && w.y < 2.24) { col = wood; } if (a < 5.8 && w.y >= 2.24 && w.y < 2.58 + 0.04 * sin(w.x * 1.7)) { col = mix(vec3(0.42, 0.14, 0.13), vec3(0.95), white) * dim_ * 1.15; }
			if (a < 4.4 && w.y > -0.5 && w.y < 2.1 && (u < 0.085 || w.y > 1.45 && abs(u - (w.y - 1.45) * 0.95) < 0.07)) { col = wood; }
			if (abs(w.x + 4.9) < 0.07 && w.y > -0.5 && w.y < 1.45) { col = vec3(0.45, 0.08, 0.07) * dim_ * 1.5; } if (length((w.xy - vec2(-4.55, 1.05)) * vec2(1.0, 0.75)) < 0.14) { col = vec3(0.95, 0.66, 0.22) * dim_ * 1.6; } // the bell on its post
		}
		tz = (-5.7 - ro.z) * inv.z; w = ro + d * tz; float lu = abs(w.x - mid) - 8.7; if (wood_ && tz < T + 2.0) {
			if (abs(lu) < 0.05 && w.y > -0.5 && w.y < 2.0) { col = vec3(0.06, 0.07, 0.11) * dim_ * 2.0; } if (abs(lu) < 0.16 && w.y >= 2.0 && w.y < 2.36) { col = vec3(1.5, 1.05, 0.55) * mix(0.75, 1.0, g_night); } else if (abs(lu) < 0.25 && w.y >= 2.36 && w.y < 2.62) { col = mix(vec3(0.05, 0.06, 0.09), vec3(0.95), white) * dim_; } col += vec3(1.0, 0.60, 0.26) * exp(-(lu * lu + pow(w.y - 2.18, 2.0)) * 1.1) * (0.06 + 0.50 * g_night);
		}
	}
	// ---- gulls that keep up with the train
	if (at_sea > 0.5 && d.z < 0.0) {
		float on = smoothstep(TUN1 + 50.0, TUN1 + 90.0, q0) * (1.0 - smoothstep(SEA - 40.0, SEA - 10.0, q0));
		for (int i = 0; i < 5; i++) {
			float k = float(i); vec3 at = vec3(along - 5.0 + 3.3 * k + 2.2 * sin(TIME * 0.31 + k * 1.9) + 40.0 * (1.0 - on), 1.7 + 0.9 * sin(TIME * 0.5 + k * 2.3) + 0.5 * k, -8.0 - 3.0 * h1(k + 2.0) - 1.5 * sin(TIME * 0.23 + k)); float tg; vec2 u = card(ro, d, at, tg); if (tg > T || dot(u, u) > 0.9) { continue; } float px = 0.032; u = (floor(u / px) + 0.5) * px; float fl2 = sin(TIME * (5.0 + k) + k * 3.0) * smoothstep(-0.2, 0.5, sin(TIME * 0.7 + k * 1.7)); float ax = abs(u.x); float wing = ax < 0.30 ? ax * (0.50 + 0.55 * fl2) : 0.30 * (0.50 + 0.55 * fl2) - (ax - 0.30) * (0.32 - 0.30 * fl2);
			if (ax < 0.66 && abs(u.y - wing) < 0.050 * (1.25 - ax)) { col = mix(vec3(0.95, 0.96, 1.0), vec3(0.42, 0.45, 0.52), step(0.46, ax)) * (g_ambient.rgb * 0.45 + g_sky_low.rgb * 0.35 + g_sun.rgb * 0.12); } else if (length(u * vec2(1.0, 2.3) - vec2(0.0, 0.0)) < 0.13) { col = vec3(0.96) * (g_ambient.rgb * 0.45 + g_sky_low.rgb * 0.4); }
		}
	}
	// ---- our own steam, and snow that flies the other way
	if (steam > 0.01 && abs(d.z) > 1e-3) { float tz = (3.4 * side - ro.z) * inv.z; vec3 w = ro + d * tz; if (tz > 0.0 && tz < T) { float u = w.x - along; float n = nz(vec2((w.x) * 0.035 + TIME * 0.02, w.y * 0.06 + side * 0.3)) * 0.7 + nz(vec2(w.x * 0.11, w.y * 0.16 - TIME * 0.05)) * 0.3; float c = smoothstep(0.50, 0.72, n + 0.10 * (w.y - 1.9)) * smoothstep(0.5, 2.6, w.y) * smoothstep(7.0, 3.6, w.y) * steam; col = mix(col, g_ambient.rgb * 0.50 + g_sky_low.rgb * 0.46 + g_sun.rgb * 0.07 + vec3(0.25, 0.13, 0.04) * g_night, floor(c * 5.0 + 0.5) / 5.0 * 0.62); } }
	if (flakes > 0.02 && abs(d.z) > 1e-3) { for (int i = 0; i < 3; i++) { float k = float(i); float z = 3.1 + 2.6 * k + k * k; float tz = (z * side - ro.z) * inv.z; if (tz < 0.0 || tz > T) { continue; } vec3 w = ro + d * tz; vec2 g = vec2(w.x + TIME * 0.8 + w.y * 0.15, w.y + TIME * (1.0 + 0.2 * k)) / vec2(1.1, 0.8); vec2 id2 = floor(g); vec2 f = (fract(g) - 0.5 - 0.6 * (vec2(h2(id2 + k), h2(id2 + 9.0 + k)) - 0.5)) * vec2(1.1, 0.8); float l = 0.035 + smear * 0.45; if (abs(f.x) < l && abs(f.y) < 0.030 && h2(id2 + 5.0 + k * 3.0) < flakes * 0.5) { col = mix(col, g_ambient.rgb * 0.5 + g_sky_low.rgb * 0.5, 0.85 * clamp(0.05 / l + 0.15, 0.0, 1.0)); } } }
	return col;
}

void fragment() {
	vec3 d = normalize(wp - CAMERA_POSITION_WORLD); float fine = 360.0; vec2 a = vec2(atan(d.x, -d.z), atan(d.y, length(d.xz))); a = (floor(a * fine) + 0.5) / fine; d = vec3(sin(a.x) * cos(a.y), sin(a.y), -cos(a.x) * cos(a.y)); vec3 ro = CAMERA_POSITION_WORLD - room; ro.y += sway;
	float j = h2(floor(a * fine) + floor(TIME * 60.0) * 7.0) * 2.0 - 1.0; vec3 c = scene(ro, d, j);
	if (glass > 0.5) { // a rim of frost, and at night the lamps behind you
		vec2 e = min(UV, 1.0 - UV); float fr = nz(UV * 1.5 + room.xy * 0.1) * 0.10 + 0.015; c = mix(c, vec3(0.86, 0.92, 1.0) * mix(1.0, 0.30, g_night), 0.70 * white * smoothstep(fr, fr * 0.3, min(e.x, e.y)));
		float dark = max(g_night * 0.55, step(0.0, dug(along + (wp.x - room.x)))); float w = sign(wp.z - room.z) * 1.95; for (int i = 0; i < 3; i++) { vec3 m = vec3(-4.2 + 4.2 * float(i), 2.02, 2.0 * w) - ro; vec3 r = normalize(m); float k = dot(d, r); c += vec3(1.0, 0.66, 0.34) * (smoothstep(0.9975, 0.9988, k) * 0.55 + pow(max(k, 0.0), 260.0) * 0.16) * dark; }
	}
	ALBEDO = c * mix(1.05, 0.95, g_night);
}
