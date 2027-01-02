shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// A window onto the hollow: the real sky of this hour, two rows of pines that shift as you walk past, and snow coming down.
#include "res://shaders/season.gdshaderinc"
uniform sampler2D noise_tex : filter_linear, repeat_enable;
global uniform vec4 g_sky_top;
global uniform vec4 g_sky_low;
global uniform vec4 g_ambient;
global uniform float g_night;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float h1(float x) { return fract(sin(x * 91.7) * 4317.3); }
float pines(vec2 a, float n, float high, float seed) { // the outline of a row of trees, in steps
	float u = a.x * n; float id = floor(u); float f = abs(fract(u) - 0.5) * 2.0; float t = high * (0.65 + 0.5 * h1(id + seed)); float y = a.y / t;
	float w = (1.0 - y) * (0.72 + 0.28 * fract(y * 5.0)); return step(f, w) * step(a.y, t);
}
void fragment() {
	vec3 d = normalize(wp - CAMERA_POSITION_WORLD); vec2 a = vec2(atan(d.x, -d.z), d.y / max(0.05, length(d.xz))); a = (floor(a * 150.0) + 0.5) / 150.0;
	vec3 c = mix(g_sky_low.rgb, g_sky_top.rgb, smoothstep(-0.05, 0.65, a.y)); vec3 snow = g_ambient.rgb * 0.55 + g_sky_low.rgb * 0.35; vec3 is = season_idle() ? vec3(0.0) : season_parts(vec2(1.0, 19.0)); float warm = is.x + is.y + is.z; vec3 drift = mix(vec3(1.0), vec3(1.0, 0.72, 0.80) * is.x + vec3(1.0, 0.98, 0.85) * is.y + vec3(0.90, 0.45, 0.12) * is.z, warm);
	snow = mix(snow, snow * (vec3(0.42, 0.66, 0.20) * is.x + vec3(0.32, 0.60, 0.18) * is.y + vec3(0.70, 0.52, 0.20) * is.z), warm);
	float star = step(0.9965, h1(floor(a.x * 150.0) * 1.3 + floor(a.y * 150.0) * 57.0)) * step(0.12, a.y); c += vec3(0.9, 0.92, 1.0) * star * g_night * (0.5 + 0.5 * sin(TIME * 2.0 + a.x * 90.0));
	c = mix(c, mix(snow, g_sky_low.rgb, 0.45) * vec3(0.42, 0.55, 0.52), pines(a + vec2(0.3, 0.03), 11.0, 0.17, 3.0)); c = mix(c, snow, step(a.y, -0.02 + 0.015 * sin(a.x * 9.0))); c = mix(c, snow * vec3(0.24, 0.36, 0.32), pines(a + vec2(0.0, 0.10), 5.5, 0.27, 11.0)); c = mix(c, snow * 1.12, step(a.y, -0.10 + 0.02 * sin(a.x * 5.0 + 1.0)));
	for (int i = 0; i < 3; i++) { float k = 9.0 + float(i) * 7.0; vec2 q = vec2(a.x * k + sin(TIME * 0.6 + float(i)) * 0.4, a.y * k + TIME * (1.1 + 0.5 * float(i))); vec2 id = floor(q); vec2 f = fract(q) - 0.5 - (vec2(h1(id.x + id.y * 31.0), h1(id.x * 7.0 + id.y)) - 0.5) * 0.7; c = mix(c, drift * (0.35 + 0.65 * (1.0 - g_night)), 0.75 * step(max(abs(f.x), abs(f.y)), 0.05 + 0.02 * float(2 - i)) * step(0.45, h1(id.x * 3.0 + id.y * 17.0))); }
	vec2 e = min(UV, 1.0 - UV); float frost = texture(noise_tex, UV * 1.5).r * 0.10 + 0.02; c = mix(c, vec3(0.86, 0.92, 1.0) * mix(1.0, 0.30, g_night), 0.75 * (1.0 - warm) * smoothstep(frost, frost * 0.3, min(e.x, e.y)));
	ALBEDO = c * mix(1.15, 0.9, g_night);
}
