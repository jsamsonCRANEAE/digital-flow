shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// Lantern Lane through the windows of The Full Basket: the houses across the street as they stand in lane.gd, the sky of this hour, and whoever goes by.
// Every dot of glass looks along its own ray at a flat picture 8.4 metres away, so the street moves as you walk past the window.
#include "res://shaders/season.gdshaderinc"
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 room;                          // the middle of the shop's floor; z is the way to the street
uniform float white = 1.0;                  // how much of the Lane is under snow
uniform vec4 folk[6];                       // who is out there: metres to the right, metres from the wall, how tall, on the move or not
uniform vec4 coats[6];
global uniform vec4 g_sky_top;
global uniform vec4 g_sky_low;
global uniform vec4 g_ambient;
global uniform float g_night;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float h1(float x) { return fract(sin(x * 91.7) * 4317.3); }
void fragment() {
	vec3 ro = CAMERA_POSITION_WORLD - room; vec3 d = normalize(wp - CAMERA_POSITION_WORLD); float dz = max(d.z, 0.02);
	vec3 day = g_ambient.rgb * 0.55 + g_sky_low.rgb * 0.35; vec3 c = mix(g_sky_low.rgb, g_sky_top.rgb, smoothstep(-0.05, 0.65, d.y)); vec2 a = floor(vec2(d.x / dz, d.y / dz) * 90.0);
	c += vec3(0.9, 0.92, 1.0) * step(0.994, h1(a.x * 1.3 + a.y * 57.0)) * step(4.0, a.y) * g_night;
	vec3 is = season_idle() ? vec3(0.0) : season_parts(vec2(36.0, 36.0)); vec3 ground = mix(vec3(0.42, 0.34, 0.24), vec3(0.95, 0.97, 1.0), white); vec3 pine = mix(vec3(0.20, 0.34, 0.22), vec3(0.50, 0.62, 0.62), white * 0.5);
	float t = (4.6 + 16.5 - ro.z) / dz; vec2 q = (ro + d * t).xy; q = floor(q / 0.16) * 0.16; float id = floor(q.x / 2.6); float f = abs(fract(q.x / 2.6) - 0.5) * 2.0; float h = 5.2 + 2.4 * h1(id + 3.0); if (q.y < h && f < (1.0 - q.y / h) * (0.75 + 0.25 * fract(q.y * 0.9))) { c = day * pine; }
	t = (4.6 - ro.z + 8.4) / dz; q = (ro + d * t).xy; q = (floor(q / 0.075) + 0.5) * 0.075; id = floor((q.x + 2.7) / 5.4); float x = q.x - id * 5.4; float y = q.y + 0.1; float lit = 0.35 + 1.25 * g_night;
	// film, snowballs, sweets to one side; the open end of the Lane to the other
	if (id > -0.5 && id < 5.5) {
		vec3 tone = id < 0.5 ? vec3(0.50, 0.13, 0.17) : (id < 1.5 ? vec3(0.27, 0.43, 0.72) : (id < 2.5 ? vec3(0.82, 0.42, 0.58) : (id < 3.5 ? vec3(0.20, 0.45, 0.50) : vec3(0.43, 0.31, 0.60)))); vec3 pale = id < 0.5 ? vec3(0.95, 0.84, 0.60) : vec3(0.94, 0.94, 0.90); x = -x;
		float half_ = 2.55 * (1.0 - (y - 2.5) / 2.1);
		if (y > 2.45 && y < 4.6 && abs(x) < half_) { c = day * (abs(x) > half_ - 0.42 ? mix(tone * 0.75, vec3(1.0), white) : mix(vec3(0.85, 0.78, 0.66), tone, 0.25)); if (length(vec2(x + 1.0, y - 2.95)) < 0.24) { c = vec3(1.0, 0.74, 0.34) * lit; } }
		if (y < 2.55 && y > -0.1 && abs(x) < 2.1) {
			c = day * mix(vec3(0.72, 0.50, 0.44), tone, 0.15) * (0.86 + 0.14 * step(0.5, fract(y * 3.2 + floor(x * 1.6) * 0.5)));
			if (abs(x + 1.33) < 0.45 && y < 2.1) { c = day * tone; if (length(vec2(x + 1.33, y - 1.6)) < 0.2) { c = vec3(1.0, 0.74, 0.34) * lit; } }
			if (abs(x - 0.7) < 1.27 && y > 1.0 && y < 2.2) { c = vec3(0.95, 0.60, 0.30) * (0.30 + 0.85 * g_night) * (0.7 + 0.3 * h1(floor(x * 6.0) + floor(y * 5.0) * 7.0 + id)); if (length(vec2(x - 0.7, y - 1.55) * vec2(1.0, 0.75)) < 0.27) { c *= 0.45; } }
			if (abs(x - 0.7) < 1.27 && y < 1.0) { c = day * tone * (0.8 + 0.2 * step(0.5, fract(x * 1.9))); }
		}
		if (abs(x - 0.7) < 1.34 && y > 1.98 && y < 2.45) { c = day * (fract(x * 1.75) > 0.5 ? tone : pale); }
	}
	float tg = (-0.15 - ro.y) / min(d.y, -0.001); if (d.y < 0.0 && tg < t) { vec2 g = (ro + d * tg).xz; g = (floor(g / 0.09) + 0.5) * 0.09; float n = texture(noise_tex, g * 0.07).r; c = day * ground * (0.86 + 0.22 * n) * (0.9 + 0.1 * smoothstep(1.3, 2.2, abs(g.y - 9.0))); c += vec3(1.0, 0.62, 0.28) * 0.16 * (0.3 + g_night) * smoothstep(3.0, 0.0, abs(g.y - 12.2)); }
	for (int i = 0; i < 6; i++) { // who goes by
		vec4 p = folk[i]; if (p.z < 0.1) { continue; } float tf = (4.6 + p.y - ro.z) / dz; vec2 u = ((ro + d * tf).xy - vec2(p.x, -0.15 + 0.03 * abs(sin(TIME * 7.0 + float(i))) * p.w)) / p.z; if (u.y < 0.0 || u.y > 1.35) { continue; } u = (floor(u * 26.0) + 0.5) / 26.0; vec3 o = vec3(-1.0); vec3 coat = coats[i].rgb;
		if (u.y < 0.20) { if (abs(abs(u.x + 0.05 * sin(TIME * 7.0 + float(i)) * p.w) - 0.09) < 0.07) { o = vec3(0.16, 0.12, 0.13); } } else if (u.y < 0.68) { if (abs(u.x) < 0.26 - 0.24 * (u.y - 0.20)) { o = u.y > 0.60 ? coat * 0.5 + 0.35 : coat; } } else if (length(u - vec2(0.0, 0.86)) < 0.22) { o = u.y > 0.94 ? coat * 0.7 + 0.18 : vec3(0.90, 0.66, 0.50); }
		if (o.x > -0.5) { c = o * day + o * vec3(1.0, 0.6, 0.3) * 0.30 * g_night; }
	}
	vec3 drift = mix(vec3(1.0), vec3(1.0, 0.72, 0.80) * is.x + vec3(1.0, 0.98, 0.85) * is.y + vec3(0.90, 0.45, 0.12) * is.z, is.x + is.y + is.z); float few = 0.45 + 0.4 * (is.x + is.y + is.z); vec2 s = vec2(d.x, d.y) / dz;
	for (int i = 0; i < 3; i++) { float k = 9.0 + float(i) * 7.0; vec2 w = vec2(s.x * k + sin(TIME * 0.6 + float(i)) * 0.4, s.y * k + TIME * (1.1 + 0.5 * float(i))); vec2 e = floor(w); vec2 r = fract(w) - 0.5 - (vec2(h1(e.x + e.y * 31.0), h1(e.x * 7.0 + e.y)) - 0.5) * 0.7; c = mix(c, drift * (0.35 + 0.65 * (1.0 - g_night)), 0.75 * step(max(abs(r.x), abs(r.y)), 0.05 + 0.02 * float(2 - i)) * step(few, h1(e.x * 3.0 + e.y * 17.0))); }
	vec2 e2 = min(UV, 1.0 - UV); float frost = texture(noise_tex, UV * 1.5).r * 0.09 + 0.015; c = mix(c, vec3(0.86, 0.92, 1.0) * mix(1.0, 0.30, g_night), 0.7 * white * smoothstep(frost, frost * 0.3, min(e2.x, e2.y)));
	ALBEDO = c * mix(1.12, 0.9, g_night);
}
