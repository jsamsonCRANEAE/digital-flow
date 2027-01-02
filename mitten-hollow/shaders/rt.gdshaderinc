// ---------------------------------------------------------------------------------------------
// The ray tracer. The whole hollow lives in g_vox, a 512 x 128 x 512 grid of 25 cm cells:
//   r = palette index (0 = air), g = how many cells you can safely jump in any direction.
// Rays leap through empty air with those jumps, so even long ones take only a dozen or so steps.
// It runs in ordinary shader code: no RTX card needed, and no screen-space guesswork.
// ---------------------------------------------------------------------------------------------
#include "res://shaders/season.gdshaderinc"
global uniform sampler3D g_vox;
global uniform sampler3D g_vox2;      // the mountain behind the hollow: 192 x 64 x 896 cells of 50 cm, in a box that leans with the slope
global uniform float g_lean;          // how steeply it leans
global uniform sampler3D g_vox3;      // the other place, if somebody is there (Place): its own cells...
global uniform sampler2D g_pal3;      // ...and its own colours
global uniform vec4 g_away;          // the corner of that grid, and how large a cell is
global uniform sampler2D g_pal;       // 256 x 4: albedo rgb, glow a, a row for each season
global uniform sampler2D g_dyn;       // 32 x 2: moving friends as spheres (xyz r) and their colours
global uniform sampler2D g_lamps;     // 128 x 2: lamp position + range, colour * energy
global uniform sampler2D g_lampgrid;  // 16 x 88: the four lamps that matter in each 8 m square; 56 rows are the mountain, the last 16 the other place
global uniform vec4 g_rt;             // x bounce rays, y sun rays, z second-bounce shadows, w night glow
global uniform vec4 g_sun;
global uniform vec4 g_ambient;
global uniform vec4 g_sky_top;
global uniform vec4 g_sky_low;
global uniform vec3 g_sun_dir;
global uniform float g_night;
global uniform vec4 g_focus;   // where you are, and how wide a window to keep clear in front of you
global uniform vec4 g_focus2; global uniform vec4 g_focus3; global uniform vec4 g_focus4;      // and your friends, on a split screen
// Whose eyes are these? Each view sees a layer of its own (11 to 14). Playing alone you see them all, and are the first.
#define FOCUS(L) (((L) & uint(1024)) != uint(0) ? g_focus : (((L) & uint(2048)) != uint(0) ? g_focus2 : (((L) & uint(4096)) != uint(0) ? g_focus3 : g_focus4)))
global uniform vec4 g_ink;     // x everyday ink, y ink in a snowball fight, z which drawing of the line we are on, w spare
global uniform vec4 g_inkring; // the ink runs out across the snow from here (xz) and has reached this far (z)
const vec3 VO = vec3(-64.0, -4.0, -70.0);
const float VS = 0.25;
global uniform vec4 g_home;    // the light that fills your home: the sky through its windows and every lamp, all mixed
// Inside four walls every ray hits something else, and a handful of them would only be noise. In your home (House.CARVE) the light is an even one,
// and short rays just find the corners, and what colour stands in them.
// The railway carriage is a second room like that, in the hill on the other side (Carriage.CARVE), with a light of its own.
global uniform vec4 g_cab;     // its light; w: has the hole been baked into the grid yet?
global uniform vec4 g_cabway;  // metres along the way; how much sky stands over the train; how close the trees are
global uniform vec4 g_shop;    // the grocer's in the Lane is a third room, in the corner of the map to the north-west (Grocery.CARVE); w as above
bool rt_shop(vec3 p) { return p.z < -58.25 && p.x < -47.75 && p.x > -60.25 && p.z > -67.75 && p.y < 3.5 && p.y > -0.3; }
bool rt_cab(vec3 p) { return p.z > 50.75 && p.x > 43.25 && p.x < 60.75 && p.z < 57.75 && p.y < 4.75 && p.y > -2.1; }
bool rt_home(vec3 p) { return p.x < -46.75 && p.z > 44.75 && p.x > -61.25 && p.z < 56.25 && p.y < 4.9 || rt_cab(p) || rt_shop(p); }
vec3 home_light(vec3 p) { return p.z < 0.0 ? g_shop.rgb : (p.x > 0.0 ? g_cab.rgb : g_home.rgb); }
bool rt_uncut(vec3 p) { return rt_cab(p) && g_cab.w < 0.5 || p.z < 0.0 && g_shop.w < 0.5; }      // (only asked inside a room) no hole in the grid yet: rays would all end in the hill
// Sun through the carriage windows: three on that side (CarriageBuild.WIDE), and the shadows of whatever goes by outside.
float cab_sun(vec3 p) {
	if (g_cabway.y < 0.01 || g_sun_dir.z > -0.08) { return 0.0; }
	vec3 q = p - vec3(53.5, 0.0, 54.25); vec3 s = q + g_sun_dir * ((q.z + 1.95) / -g_sun_dir.z); float open = 1.0;
	if (q.x > -6.55) { float u = abs(s.x) < 2.05 ? abs(s.x) : abs(abs(s.x) - 4.1); open = step(u, 1.40) * step(abs(s.y - 1.47), 0.70) * step(0.035, abs(s.y - 1.72)) * step(0.03, abs(u - 0.70)); }
	else { open = step(s.y, 2.35) * step(0.04, abs(s.y - 0.95)); }
	if (open < 0.5) { return 0.0; }
	float w = s.x + g_cabway.x; float f = floor(w / 2.3); float h = fract(sin(f * 91.7) * 4317.3); float tree = smoothstep(0.30, 0.55, abs(fract(w / 2.3) - 0.5) + 0.34 * h) ; return g_cabway.y * mix(1.0, tree, g_cabway.z);
}

float hash3(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
// Interleaved gradient noise: neighbours always disagree, but no pattern shows.
float grain(ivec2 p) { return fract(52.9829189 * fract(dot(vec2(float(p.x & 1023), float(p.y & 1023)), vec2(0.06711056, 0.00583715)))); }
vec3 rt_sky(vec3 d) {
	vec3 c = mix(g_sky_low.rgb, g_sky_top.rgb, smoothstep(-0.05, 0.65, d.y));
	return c + g_sun.rgb * pow(max(dot(d, g_sun_dir), 0.0), 24.0) * 0.6;
}
// How solid something between the lens and you should be: 0 right in front of you, 1 outside the window. v and f are in view space.
float rt_veil(vec3 v, vec3 f, float wide) {
	float t = v.z / min(f.z, -0.01);
	if (wide <= 0.0 || t > 0.86) { return 1.0; }
	wide *= 1.0 + 4.0 * (1.0 - t) * (1.0 - t);      // the nearer it is to the lens, the more of it goes
	return smoothstep(wide, wide * 1.7, length((v.xy / max(t, 0.02) - f.xy) * vec2(1.0, 0.72)));
}
bool rt_up(vec3 p) { return p.z < -70.0; }      // is this on the mountain?
bool rt_away(vec3 p) { return p.z > 1000.0; }   // or in the other place?
// The same walk once more: a shader cannot choose between two grids in the middle of a step without paying for it in every step.
float rt_trace3(vec3 ro, vec3 rd, float tmax, int steps, out int id, out vec3 n) {
	rd = mix(rd, vec3(1e-5), lessThan(abs(rd), vec3(1e-5))); float cs = g_away.w; vec3 size = vec3(textureSize(g_vox3, 0));
	vec3 p = (ro - g_away.xyz) / cs; vec3 inv = 1.0 / rd; vec3 up = step(vec3(0.0), rd); float t = 0.0; float lim = tmax / cs; bool out_yet = false;
	for (int i = 0; i < steps; i++) {
		vec3 c = floor(p + rd * t);
		if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, size)) || t > lim) { return -1.0; }
		vec2 s = texelFetch(g_vox3, ivec3(c), 0).rg * 255.0; float r = 1.0;
		if (s.r > 0.5) { if (out_yet || t > 2.6) { id = int(s.r + 0.5); return t * cs; } } else { out_yet = true; r = max(1.0, floor(s.g + 0.5)); }
		vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv; float m = min(e.x, min(e.y, e.z));
		n = -sign(rd) * vec3(lessThanEqual(e, vec3(m))); t = max(m, t) + 0.0015;
	}
	return -1.0;
}
// Height is measured from a tilted plane there. Seen from a tilted plane a straight ray is still a straight ray, so the walk from cell to cell is the same.
float rt_trace2(vec3 ro, vec3 rd, float tmax, int steps, out int id, out vec3 n) {
	vec3 p = vec3(ro.x + 8.0, ro.y + g_lean * (ro.z + 50.0) + 10.0, ro.z + 504.0) * 2.0; vec3 d = vec3(rd.x, rd.y + g_lean * rd.z, rd.z);
	d = mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5))); vec3 inv = 1.0 / d; vec3 up = step(vec3(0.0), d); float t = 0.0; float lim = tmax * 2.0; bool out_yet = false;
	for (int i = 0; i < steps; i++) {
		vec3 c = floor(p + d * t);
		if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, vec3(192.0, 64.0, 896.0))) || t > lim) { return -1.0; }
		vec2 s = texelFetch(g_vox2, ivec3(c), 0).rg * 255.0; float r = 1.0;
		if (s.r > 0.5) { if (out_yet || t > 1.8) { id = int(s.r + 0.5); return t * 0.5; } } else { out_yet = true; r = max(1.0, floor(s.g + 0.5)); }
		vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv; float m = min(e.x, min(e.y, e.z));
		n = -sign(d) * vec3(lessThanEqual(e, vec3(m))); t = max(m, t) + 0.0015;
	}
	return -1.0;
}
// Returns distance in metres, or -1.0 for a miss. `cell` and `n` describe what was hit.
float rt_trace(vec3 ro, vec3 rd, float tmax, int steps, out int id, out vec3 n) {
	id = 0; n = vec3(0.0, 1.0, 0.0);
	if (rt_up(ro)) { return rt_trace2(ro, rd, tmax, steps, id, n); }
	if (rt_away(ro)) { return rt_trace3(ro, rd, tmax, steps, id, n); }
	rd = mix(rd, vec3(1e-5), lessThan(abs(rd), vec3(1e-5)));
	vec3 p = (ro - VO) / VS; vec3 inv = 1.0 / rd; vec3 up = step(vec3(0.0), rd);
	float t = 0.0; float lim = tmax / VS; bool out_yet = false;
	for (int i = 0; i < steps; i++) {
		vec3 c = floor(p + rd * t);
		if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, vec3(512.0, 128.0, 512.0))) || t > lim) { return -1.0; }
		vec2 s = texelFetch(g_vox, ivec3(c), 0).rg * 255.0;
		float r = 1.0;
		if (s.r > 0.5) {
			// fine models poke out of the coarse grid, so a ray may begin inside a filled cell: let it leave first
			if (out_yet || t > 2.6) { id = int(s.r + 0.5); return t * VS; }
		} else { out_yet = true; r = max(1.0, floor(s.g + 0.5)); }
		vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv;
		float m = min(e.x, min(e.y, e.z));
		n = -sign(rd) * vec3(lessThanEqual(e, vec3(m)));
		t = max(m, t) + 0.0015;
	}
	return -1.0;
}
bool rt_blocked(vec3 ro, vec3 rd, float tmax, int steps) { int id; vec3 n; return rt_trace(ro, rd, tmax, steps, id, n) >= 0.0; }

void rt_basis(vec3 n, out vec3 a, out vec3 b) {
	a = normalize(abs(n.y) < 0.9 ? cross(n, vec3(0.0, 1.0, 0.0)) : cross(n, vec3(1.0, 0.0, 0.0))); b = cross(n, a);
}
// Sun: a few rays spread over the sun's disc give shadows that are crisp at the root and soften with distance.
float rt_sun(vec3 p, vec3 n, float b) {
	if (rt_home(p)) { return rt_cab(p) ? cab_sun(p) : 0.0; }
	if (g_rt.y < 0.5 || g_sun.a < 0.01) { return 1.0; }
	if (dot(n, g_sun_dir) < -0.3) { return 1.0; }
	int cnt = int(g_rt.y); vec3 a; vec3 c; rt_basis(g_sun_dir, a, c);
	float v = 0.0;
	for (int i = 0; i < cnt; i++) {
		float u = (float(i) + b) / float(cnt); float ph = (float(i) * 0.618 + b * 3.7) * 6.2832; float r = sqrt(u) * 0.026;
		v += rt_blocked(p + n * 0.03, normalize(g_sun_dir + (a * cos(ph) + c * sin(ph)) * r), 70.0, 56) ? 0.0 : 1.0;
	}
	return v / float(cnt);
}
// What colour something in the grid is today. Row 0 is how it was baked, in winter; the others know what comes out from under the snow.
vec4 rt_pal(int id, vec3 p) {
	vec4 m = texelFetch(g_pal, ivec2(id, 0), 0); if (season_idle()) { return m; }
	float k = season_new(p.xz); vec4 a = texelFetch(g_pal, ivec2(id, int(g_season.x + 0.5)), 0); if (k > 0.0) { a = mix(a, texelFetch(g_pal, ivec2(id, int(g_season.y + 0.5)), 0), k); }
	return mix(a, m, season_far(p.xz));
}
vec3 rt_hit_light(vec3 hp, vec3 hn, int id, float b) {
	vec4 m = rt_away(hp) ? texelFetch(g_pal3, ivec2(id, 0), 0) : rt_pal(id, hp);
	float s = max(dot(hn, g_sun_dir), 0.0);
	if (s > 0.0 && g_rt.z > 0.5) { s *= rt_blocked(hp + hn * 0.06, g_sun_dir, 40.0, 28) ? 0.0 : 1.0; }
	else { s *= 0.6; }
	return min(m.rgb * (g_sun.rgb * s + g_ambient.rgb * 0.42) + m.rgb * m.a * (1.4 + 2.6 * g_night), vec3(1.3));   // capped: one lucky ray must not make a firefly
}
vec3 rt_home_gi(vec3 p, vec3 n, float b) {
	vec3 amb = home_light(p) * (0.86 + 0.14 * n.y + 0.10 * n.x); int cnt = min(int(g_rt.x + 0.5), 3); if (cnt < 1 || rt_uncut(p)) { return amb; }
	vec3 a; vec3 c; rt_basis(n, a, c); vec3 acc = vec3(0.0);
	for (int i = 0; i < cnt; i++) {
		float u = (float(i) + b) / float(cnt); float ph = (float(i) * 0.618034 + b * 5.0) * 6.2832; vec3 d = normalize((a * cos(ph) + c * sin(ph)) * sqrt(u) + n * sqrt(max(0.02, 1.0 - u)));
		int id; vec3 hn; float t = rt_trace(p + n * 0.05, d, 1.5, 9, id, hn); float o = t < 0.0 ? 1.0 : smoothstep(-0.9, 1.5, t); acc += amb * o * (t < 0.0 ? vec3(1.0) : mix(vec3(1.0), 0.35 + texelFetch(g_pal, ivec2(id, 0), 0).rgb, 0.5));
	}
	return acc / float(cnt);
}
// Bounce light: cosine-spread rays find sky, sunlit snow, warm windows or dark corners.
vec3 rt_gi(vec3 p, vec3 n, float b, float dist) {
	if (rt_home(p)) { return rt_home_gi(p, n, b); }
	int cnt = int(g_rt.x + 0.5);
	if (cnt < 1) { return mix(g_ambient.rgb * 0.75 + g_sun.rgb * 0.16, rt_sky(vec3(0.0, 0.7, 0.7)) * 0.9, n.y * 0.5 + 0.5); }
	if (dist > 45.0) { cnt = max(1, cnt / 2); }
	vec3 a; vec3 c; rt_basis(n, a, c); vec3 acc = vec3(0.0);
	vec3 open = rt_sky(normalize(n + vec3(0.0, 0.35, 0.0)));      // rays that escape all share one smooth answer: far less grain
	for (int i = 0; i < cnt; i++) {
		float u = (float(i) + b) / float(cnt); float ph = (float(i) * 0.618034 + b * 5.0) * 6.2832;
		vec3 d = normalize((a * cos(ph) + c * sin(ph)) * sqrt(u) + n * sqrt(max(0.02, 1.0 - u)));
		int id; vec3 hn; float t = rt_trace(p + n * 0.03, d, 16.0, 30, id, hn);
		acc += t < 0.0 ? open : rt_hit_light(p + n * 0.03 + d * t, hn, id, b);
	}
	return acc / float(cnt);
}
// Lamps: one shadow ray each, aimed at a random point on the bulb.
vec3 rt_lamps(vec3 p, vec3 n, float b) {
	ivec2 g = rt_up(p) ? ivec2(int(floor((p.x + 8.0) / 8.0)), 16 + int(floor((-70.0 - p.z) / 8.0))) : ivec2(floor((p.xz - (rt_away(p) ? g_away.xz : VO.xz)) / 8.0));
	if (g.x < 0 || g.y < 0 || g.x > 15 || g.y > (rt_up(p) ? 71 : 15)) { return vec3(0.0); }
	if (rt_away(p)) { g.y += 72; }
	vec4 ids = texelFetch(g_lampgrid, g, 0) * 255.0; vec3 acc = vec3(0.0);
	for (int i = 0; i < 4; i++) {
		int k = int(ids[i] + 0.5) - 1; if (k < 0) { break; }
		vec4 L = texelFetch(g_lamps, ivec2(k, 0), 0); vec3 col = texelFetch(g_lamps, ivec2(k, 1), 0).rgb;
		vec3 d = L.xyz + (vec3(b, fract(b * 7.3), fract(b * 3.1)) - 0.5) * 0.22 - p; float r = length(d); d /= r;
		float w = clamp((dot(n, d) + 0.15) / 1.15, 0.0, 1.0);
		if (r > L.w || w <= 0.0) { continue; }
		float f = 1.0 - pow(r / L.w, 4.0); f = f * f / (1.0 + 0.55 * r * r) * w;
		if (f > 0.002 && (rt_home(p) && rt_uncut(p) || !rt_blocked(p + n * 0.05, d, r - 0.75, 24))) { acc += col * f; }
	}
	return acc;
}
// Moving friends are spheres to the tracer: contact shade under boots, and shapes in the ice.
float rt_dyn_shade(vec3 p, vec3 n) {
	float o = 1.0;
	for (int i = 0; i < 28; i++) {
		vec4 s = texelFetch(g_dyn, ivec2(i, 0), 0); if (s.w <= 0.0) { break; }
		vec3 d = s.xyz - p; float d2 = dot(d, d);
		if (d2 < s.w * s.w * 40.0) { o *= 1.0 - clamp(max(dot(n, d), 0.0) / sqrt(d2) * s.w * s.w / d2, 0.0, 0.85); }
	}
	return o;
}
float rt_dyn_trace(vec3 ro, vec3 rd, float tmax, out vec3 col, out vec3 n) {
	float best = tmax; col = vec3(0.0); n = vec3(0.0, 1.0, 0.0);
	for (int i = 0; i < 28; i++) {
		vec4 s = texelFetch(g_dyn, ivec2(i, 0), 0); if (s.w <= 0.0) { break; }
		vec3 oc = ro - s.xyz; float b = dot(oc, rd); float h = b * b - dot(oc, oc) + s.w * s.w;
		if (h > 0.0) { float t = -b - sqrt(h); if (t > 0.02 && t < best) { best = t; col = texelFetch(g_dyn, ivec2(i, 1), 0).rgb; n = normalize(oc + rd * t); } }
	}
	return best < tmax ? best : -1.0;
}
// Keep a shading texel at least ~1.5 screen pixels wide so distant surfaces do not shimmer.
float texel_for(float base, float dist, float proj, float vh) {
	return base * exp2(ceil(max(0.0, log2(max(1e-5, dist * 3.0 / (abs(proj) * vh) / base)))));
}
vec3 face_snap(vec3 p, vec3 n, float ts) {
	vec3 c = (floor(p / ts - n * 0.5) + 0.5) * ts;
	return c + n * dot(p - c, n);
}
ivec2 face_px(vec3 p, vec3 n, float ts) {
	vec3 a = abs(n); vec2 q = a.y > 0.5 ? p.xz : (a.x > 0.5 ? p.zy : p.xy);
	return ivec2(floor(q / ts + 0.01));
}
// A soft line where one cube ends and the next begins. Fades out before it can shimmer.
float cube_edge(vec3 p, vec3 n, float s, float dist, float proj, float vh) {
	vec3 q = abs(fract(p / s + 0.0005) - 0.5) * 2.0 * (1.0 - step(0.5, abs(n)));
	float px = s * abs(proj) * vh * 0.5 / max(dist, 0.01);          // cube size on screen, in pixels
	return smoothstep(0.78, 1.0, max(q.x, max(q.y, q.z))) * smoothstep(5.0, 16.0, px);
}

// ---------------------------------------------------------------------------------------------
// Pixel ink. Shade is drawn the way an inker would: hatching strokes, then crossed strokes where it is darkest. Each stroke is a
// staircase of tiny squares lying on the cube's own face, so it belongs to the thing and not to the screen.
// ---------------------------------------------------------------------------------------------
float ink_reach(vec3 wp) { return g_ink.x + max(0.0, g_ink.y - g_ink.x) * (1.0 - smoothstep(g_inkring.z - 6.0, g_inkring.z, length(wp.xz - g_inkring.xy))); }
float ink_stroke(ivec2 q, int gap, float dark, float seed) {
	int a = q.x + q.y + 40960; int b = q.x - q.y + 40960; int id = a / gap;
	float h = hash3(vec3(float(id), 5.0, 1.0)); float len = 9.0 + 14.0 * h; float s = (float(b) + 4.0 * (hash3(vec3(float(id), 2.0, seed)) - 0.5)) / len + h * 9.0;   // redrawn, only the ends move
	float h2 = hash3(vec3(float(id), floor(s), 3.0));
	float f = abs(fract(s) - 0.5) * 2.0;                                   // 0 in the middle of a stroke, 1 where it lifts off
	int thick = (dark * (0.75 + 0.5 * h2) > 0.62 && f < 0.7) ? 2 : 1;      // pressed harder in the middle, thin at the ends
	return (a % gap < thick && f < 0.55 + 0.5 * dark) ? 1.0 : 0.0;
}
// dark: 0 in full light, about 0.5 in plain shade, 1 in a dark corner. Returns how much ink lies here.
float ink(vec3 p, vec3 n, float ts, float dark, int gap) {
	ivec2 q = face_px(p, n, ts); float seed = g_ink.y > 0.05 ? g_ink.z : 0.0;
	float one = step(0.30, dark) * ink_stroke(q, gap, dark, seed);
	float two = step(0.72, dark) * ink_stroke(ivec2(q.x, -q.y), gap + 2, dark - 0.35, seed);
	return max(one, two);
}
// For shadows only known inside light(): the strokes, ready to be used where the sun turns out to be blocked.
float ink_ready(vec3 p, vec3 n, float ts) { return ink_stroke(face_px(p, n, ts), 8, 0.6, g_ink.y > 0.05 ? g_ink.z : 0.0); }
vec3 ink_on(vec3 col, float k) { return col * mix(vec3(1.0), vec3(0.34, 0.36, 0.60), clamp(k, 0.0, 1.0)); }
float lum(vec3 c) { return dot(c, vec3(0.30, 0.59, 0.11)); }
