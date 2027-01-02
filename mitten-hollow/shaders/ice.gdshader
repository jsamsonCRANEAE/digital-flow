shader_type spatial;
// The pond. Above: the hollow, traced ray by ray, with your friends drawn a second time from under the ice (mirror.gd).
// Below: where the ice is clear you look down through it at stones and sleepy fish, with sunlight rippling over them.
#include "res://shaders/matter.gdshaderinc"
#include "res://shaders/meadow.gdshaderinc"
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D bed : filter_nearest, repeat_disable, hint_default_black;             // r = how high the stones stand, g = which colour
uniform sampler2D twin : filter_linear, repeat_disable, hint_default_transparent, source_color;
uniform float twin_on = 0.0;
uniform vec3 camp = vec3(0.0); uniform vec3 holes[8];      // somebody has drilled: where to look (xz, how far round it), and each hole (xz, how wide). See fishing.gd
uniform vec4 trail_rect = vec4(-64.0, -70.0, 128.0, 128.0);
const vec2 BED_AT = vec2(-55.0, -13.0); const float BC = 0.125; const float DEEP = 0.80;       // the bed: where its corner is, how big a square, how deep
varying vec3 wp0;
varying float sunny;
varying float cast;
varying float polish;
vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float cracks(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); float a = 8.0; float b = 8.0;
	for (int y = -1; y <= 1; y++) { for (int x = -1; x <= 1; x++) {
		vec2 g = vec2(float(x), float(y)); float d = length(g + h2(i + g) - f);
		if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
	} }
	return step(b - a, 0.045);
}
// Light bent by moving water gathers in a net of bright lines: here, wherever two drifting sheets of noise happen to agree.
float net(vec2 p, float t) {
	float a = textureLod(g_noise, p * 0.30 + vec2(t * 0.0120, t * 0.0070), 3.0).r; float b = textureLod(g_noise, p * 0.37 - vec2(t * 0.0090, -t * 0.0130) + 0.37, 3.0).r;
	return pow(clamp(1.0 - abs(a - b) * 17.0, 0.0, 1.0), 1.5);
}
vec3 stone_col(float g) { int k = int(g * 255.0 + 0.5); return k == 0 ? vec3(0.13, 0.17, 0.14) : (k == 1 ? vec3(0.52, 0.53, 0.57) : (k == 2 ? vec3(0.62, 0.50, 0.38) : (k == 3 ? vec3(0.32, 0.37, 0.42) : vec3(0.85, 0.34, 0.08)))); }
// Three fish, half asleep. Returns 0 for water, 1 to 3 for a fish.
int fish(vec2 p, float t) {
	for (int i = 0; i < 3; i++) {
		float f = float(i); float a = t * (0.055 + 0.012 * f) + f * 2.3; vec2 c = vec2(-35.0 + (5.0 + f) * sin(a) + 1.5 * sin(a * 2.7), 1.5 + (4.0 - 0.6 * f) * cos(a * 1.3 + f));
		vec2 v = normalize(vec2((5.0 + f) * cos(a) + 4.05 * cos(a * 2.7), -(4.0 - 0.6 * f) * 1.3 * sin(a * 1.3 + f))); vec2 d = p - c; if (dot(d, d) > 0.25) { continue; }
		vec2 q = vec2(dot(d, v), dot(d, vec2(-v.y, v.x))); q.y += 0.045 * sin(q.x * 9.0 + t * 3.0) * smoothstep(0.1, -0.3, q.x);
		float w = q.x > -0.20 ? 0.085 * sqrt(max(0.0, 1.0 - pow((q.x - 0.02) / 0.24, 2.0))) : 0.09 * smoothstep(-0.18, -0.34, q.x) * step(-0.34, q.x);
		if (abs(q.y) < w) { return i + 1; }
	}
	return 0;
}
// In summer and autumn it is open water: no cracks, no frost, little waves instead, and lily pads or leaves lying on it. Returns 0 for water.
float drifts(vec2 p, vec3 is, out vec3 col) {
	col = vec3(0.0); float edge = length((p - vec2(-36.0, 2.0)) / vec2(14.0, 10.5)); vec2 c = floor(p / TX);
	if (is.y > 0.5) { // round pads with a notch, and a flower on some
		vec2 g = floor(c / 12.0); float h = hash3(vec3(g, 51.0)); float many = smoothstep(0.50, 0.86, edge) * smoothstep(0.42, 0.62, nz2(g * 0.093)) * 0.85; if (h > many) { return 0.0; }
		vec2 o = c - g * 12.0 - 5.5 + (vec2(hash3(vec3(g, 52.0)), hash3(vec3(g, 53.0))) - 0.5) * 4.0; float r = 2.6 + 1.9 * hash3(vec3(g, 54.0)); float d = length(o); if (d > r || (abs(o.x) < 0.8 && o.y > 0.6)) { return 0.0; }
		col = mix(vec3(0.10, 0.28, 0.07), vec3(0.20, 0.42, 0.10), hash3(vec3(c, 55.0))) * (d > r - 1.0 ? 0.8 : 1.0);
		if (fract(h * 77.0) < 0.35 && d < 1.9) { col = d < 0.8 ? vec3(0.95, 0.72, 0.16) : vec3(0.92, 0.55, 0.70); }
		return 1.0;
	}
	p += vec2(sin(TIME * 0.05), cos(TIME * 0.04)) * 0.9 + TIME * 0.006; c = floor(p / TX); float h = hash3(vec3(c, 41.0)); float many = 0.010 + 0.10 * smoothstep(0.45, 0.95, edge) * smoothstep(0.45, 0.70, nz(p * 0.05)); if (h > many) { return 0.0; }
	col = leaf_col(h / many); return 1.0;
}
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	int W = words_at(SCREEN_UV.x); cast = (W & CAST) != 0 ? 1.0 : 0.0;
	float dist = length(VERTEX); vec3 N = vec3(0.0, 1.0, 0.0);
	float ts = texel_for(0.0625, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	if (camp.z > 0.0 && length(wp0.xz - camp.xy) < camp.z) { vec2 o = (floor(wp0.xz / 0.03125) + 0.5) * 0.03125; for (int i = 0; i < 8; i++) { if (length(o - holes[i].xy) < holes[i].z) { discard; } } }
	vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); float h = hash3(floor(sp / ts));
	vec2 nzz = texture(noise_tex, sp.xz * 0.06).rg; vec2 w = sp.xz + (nzz - 0.5) * 2.2;
	float c = 0.0; float frost = 0.25;
	if ((W & NOISE) != 0) { c = cracks(w * 0.33) * 0.5 + cracks(w * 0.9 + 7.0) * 0.16; frost = smoothstep(0.45, 0.8, texture(noise_tex, sp.xz * 0.11 + 0.3).r + (h - 0.5) * 0.16); }
	float d = floor(texture(trail, (sp.xz - trail_rect.xy) / trail_rect.zw).r * 4.0 + 0.5) / 4.0;
	float open_ = 0.0; float lies = 0.0; vec3 thing = vec3(0.0); vec2 swell = vec2(0.0);
	if (!season_idle()) {
		vec3 is = season_parts(sp.xz); open_ = is.y + is.z;
		if (open_ > 0.0) {
			c *= 1.0 - open_; frost *= 1.0 - open_; d *= 1.0 - open_; if (open_ > 0.5) { lies = drifts(sp.xz, is, thing); }
			vec2 q = floor(sp.xz / max(ts, 0.125)) * max(ts, 0.125); swell = (vec2(nz(q * 0.085 + TIME * vec2(0.010, 0.006)), nz2(q * 0.110 - TIME * vec2(0.008, 0.011))) - 0.5) * 0.42 * open_ * (1.0 - lies);
		}
	}
	float dull = clamp(c + frost * 0.6 + d * 0.8, 0.0, 0.95); float mist = (W & ROUGH) != 0 ? dull : 0.25;       // how blurred the reflection is, spot by spot
	vec3 deep = mix(vec3(0.07, 0.17, 0.27), vec3(0.14, 0.32, 0.44), nzz.x); vec3 white = vec3(0.70, 0.79, 0.89);
	sunny = cast > 0.5 ? rt_sun(sp, N, b) : 1.0; bool gaps = (W & GAPS) != 0;
	vec3 gi = gaps ? rt_gi(sp, N, b, dist) * rt_dyn_shade(sp, N) : rt_flat(N); vec3 lamps = rt_lamps(sp, N, b);
	vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); float fr = 0.06 + 0.94 * pow(1.0 - clamp(-V.y, 0.0, 1.0), 4.0); vec3 under = vec3(0.0); float clear = 0.0;
	if ((W & CAUSTIC) != 0 && dist < 30.0) { // look down through the clear ice, square by square, to the stones
		clear = (1.0 - smoothstep(0.10, 0.42, dull)) * (1.0 - smoothstep(18.0, 30.0, dist)) * (1.0 - fr * 0.85);
		if (clear > 0.01) {
			vec3 T = refract(V, N, 0.763); vec2 dir = T.xz + vec2(1e-5); vec2 inv = BC / abs(dir); vec2 cl = floor((wp0.xz - BED_AT) / BC); vec2 sg = sign(dir);
			vec2 tn = (cl + max(sg, 0.0) - (wp0.xz - BED_AT) / BC) * BC / dir; float t = 0.0; vec2 m = vec2(0.0); float side = 1.0; float D = DEEP;
			for (int i = 0; i < 11; i++) {
				m = texelFetch(bed, clamp(ivec2(cl), ivec2(0), ivec2(303, 239)), 0).rg; D = DEEP - m.x * 0.62;
				if (-T.y * t > D) { side = 0.62; break; }
				float th = D / -T.y; float te = min(tn.x, tn.y); if (th <= te) { t = th; break; }
				t = te; if (tn.x < tn.y) { cl.x += sg.x; tn.x += inv.x; } else { cl.y += sg.y; tn.y += inv.y; }
			}
			vec3 hp = wp0 + T * t; float dp = -T.y * t; vec2 q = (floor(hp.xz / 0.0625) + 0.5) * 0.0625;
			float glow = net(q + g_sun_dir.xz * dp * 0.6, TIME);
			float grit = hash3(vec3(floor(q / 0.0625), 3.0)); vec3 stone = stone_col(m.y) * (0.94 + 0.12 * grit) * side;
			vec3 sunlit = g_sun.rgb * clamp(g_sun_dir.y * 1.6, 0.0, 1.0) * sunny;
			under = stone * (gi * 0.55 + lamps * 0.6 + sunlit * (0.34 + 2.9 * glow)) * exp(-dp * vec3(1.9, 0.62, 0.42));
			vec2 fp = (floor((wp0.xz + T.xz / -T.y * 0.30) / 0.0625) + 0.5) * 0.0625; int f = fish(fp, TIME);
			if (f > 0 && dp > 0.28) { under = (f == 1 ? vec3(0.80, 0.28, 0.06) : (f == 2 ? vec3(0.62, 0.60, 0.55) : vec3(0.75, 0.42, 0.10))) * (gi * 0.6 + lamps * 0.6 + sunlit * (0.45 + 0.8 * net(fp, TIME))) * vec3(0.62, 0.85, 0.92); }
		}
	}
	if (open_ > 0.0) { deep = mix(deep, vec3(0.045, 0.150, 0.155), open_); clear *= 1.0 - lies; }
	if (OUTPUT_IS_SRGB) { under = under * 2.2 + deep * 0.75; }      // the simple renderer has no bounced light, so the water would look like ink
	vec3 col = mix(deep * (1.0 - 0.80 * clear), white, dull);
	if (lies > 0.5) { col = thing; dull = 0.9; }
	ALBEDO = col; ROUGHNESS = 0.4; SPECULAR = 0.3; polish = (W & ROUGH) != 0 ? mix(0.10, 0.60, dull) : 0.35;
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(sp, 1.0)).xyz; IRRADIANCE = vec4(gi, 1.0);
	vec3 jit = (vec3(h, hash3(sp * 9.0), hash3(sp * 5.0 + 2.0)) - 0.5) * (0.012 + 0.10 * mist);
	jit.xz += swell;      // the picture in the water sways
	vec3 R = normalize(reflect(V, N) + jit); R.y = abs(R.y) + 0.002;
	vec3 refl = rt_sky(R);
	if ((W & MIRROR) != 0) {
		if (g_rt.y > 0.5) {
			int id; vec3 hn; vec3 ro = vec3(wp0.x, wp0.y + 0.02, wp0.z); float t = rt_trace(ro, R, 80.0, 72, id, hn);
			if (t > 0.0) { refl = rt_hit_light(ro + R * t, hn, id, b); }
			if (twin_on < 0.5) { vec3 dc; vec3 dn; float td = rt_dyn_trace(ro, R, t > 0.0 ? t : 60.0, dc, dn); if (td > 0.0) { refl = dc * (g_ambient.rgb * 0.6 + g_sun.rgb * max(dot(dn, g_sun_dir), 0.0)); } }
		}
		if (twin_on > 0.5) { vec4 m = texture(twin, vec2(1.0 - SCREEN_UV.x, SCREEN_UV.y) + jit.xz * 0.10); refl = mix(refl, m.rgb / max(m.a, 0.05), clamp(m.a, 0.0, 1.0)); }
	}
	EMISSION = col * lamps + refl * fr * (1.0 - 0.75 * dull) + under * clear;
	// lamps and sun glitter on the polish
	EMISSION += g_sun.rgb * pow(max(dot(R, g_sun_dir), 0.0), 220.0) * 2.2 * (1.0 - dull) * sunny;
}
void light() {
	float a = sunny * mix(1.0, ATTENUATION, cast); DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * a * LIGHT_COLOR / PI;
	SPECULAR_LIGHT += 0.03 * gloss(NORMAL, VIEW, LIGHT, max(polish, 0.22)) * a * LIGHT_COLOR;
}
