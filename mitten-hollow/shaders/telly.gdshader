shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
// The television. show: -1 off, 0 to 3 its own channels, 4 a picture from outside.
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform sampler2D pic : source_color, filter_linear;
uniform int show = -1;
uniform float power = 0.0;
uniform vec3 dot_ = vec3(0.5, 0.5, 0.0);      // the pointer of whoever holds the remote
float h1(float x) { return fract(sin(x * 91.7) * 4317.3); }
vec3 fire(vec2 u) {
	float n = texture(noise_tex, vec2(u.x * 0.6, u.y * 0.4 + TIME * 0.35)).r; float m = texture(noise_tex, vec2(u.x * 1.5, u.y * 0.8 + TIME * 0.7)).g; float y = 1.0 - u.y;
	float f = clamp(1.55 - y * 1.55 - abs(u.x - 0.5) * 1.5 + (n - 0.5) * 1.3 + (m - 0.5) * 0.7, 0.0, 1.0); f = floor(f * 7.0) / 7.0;
	vec3 c = mix(vec3(0.05, 0.02, 0.03), vec3(0.9, 0.22, 0.04), smoothstep(0.05, 0.5, f)); c = mix(c, vec3(1.0, 0.72, 0.25), smoothstep(0.45, 0.95, f));
	float log_ = step(abs(y - 0.12 - 0.03 * sin(u.x * 3.0)), 0.06) * step(abs(u.x - 0.5), 0.36); return mix(c, vec3(0.16, 0.08, 0.05) + vec3(0.6, 0.15, 0.02) * step(0.55, m), log_);
}
vec3 fish(vec2 u) {
	float y = 1.0 - u.y; vec3 c = mix(vec3(0.02, 0.10, 0.24), vec3(0.12, 0.45, 0.62), y); c += vec3(0.25, 0.45, 0.45) * smoothstep(0.55, 0.8, texture(noise_tex, vec2(u.x * 0.8 + TIME * 0.02, TIME * 0.03)).r) * y * 0.8;
	for (int i = 0; i < 7; i++) {
		float k = float(i); float way = mod(k, 2.0) < 0.5 ? 1.0 : -1.0; vec2 p = vec2(fract(h1(k) + TIME * (0.025 + 0.02 * h1(k + 3.0)) * way) * 1.3 - 0.15, 0.25 + 0.6 * h1(k + 7.0) + 0.02 * sin(TIME * 1.3 + k)); vec2 d = (vec2(u.x, y) - p) * vec2(1.78, 1.0) / (0.06 + 0.03 * h1(k + 1.0)); d.x *= way;
		float body = step(length(d * vec2(0.7, 1.5)), 1.0); float tail = step(abs(d.y), (-d.x - 1.0) * 0.9) * step(-d.x, 2.0); vec3 f = mix(vec3(1.0, 0.55, 0.2), vec3(1.0, 0.85, 0.4), h1(k + 5.0)); f = mix(f, vec3(1.0), step(abs(d.x), 0.18)); c = mix(c, f, max(body, tail)); c = mix(c, vec3(0.05), step(length(d - vec2(0.8, 0.12)), 0.16));
	}
	for (int i = 0; i < 9; i++) { float k = float(i); vec2 p = vec2(h1(k + 20.0) + 0.01 * sin(TIME * 2.0 + k), fract(h1(k + 30.0) + TIME * 0.09)); c = mix(c, c + 0.35, step(length((vec2(u.x, y) - p) * vec2(1.78, 1.0)), 0.008 + 0.008 * h1(k))); }
	float weed = step(y, 0.22 + 0.10 * h1(floor(u.x * 26.0))) * step(abs(fract(u.x * 26.0 + 0.2 * sin(TIME + u.x * 9.0 + y * 14.0)) - 0.5), 0.22); c = mix(c, vec3(0.08, 0.36, 0.22), weed); return mix(c, vec3(0.72, 0.62, 0.42), step(y, 0.08 + 0.02 * sin(u.x * 11.0)));
}
float hills(float x, float n, float s) { return texture(noise_tex, vec2(x * n + s, s)).r; }
vec3 train(vec2 u) { // from the inside, at night
	float y = 1.0 - u.y; vec3 c = mix(vec3(0.10, 0.12, 0.28), vec3(0.03, 0.04, 0.14), y); c += vec3(0.8) * step(0.997, h1(floor(u.x * 160.0) + floor(y * 90.0) * 57.0)) * step(0.5, y); c = mix(c, vec3(0.90, 0.88, 0.74), step(length((vec2(u.x, y) - vec2(0.74, 0.80)) * vec2(1.78, 1.0)), 0.055));
	c = mix(c, vec3(0.16, 0.20, 0.38), step(y, 0.34 + 0.22 * hills(u.x + TIME * 0.02, 0.4, 0.1))); c = mix(c, vec3(0.26, 0.32, 0.52), step(y, 0.22 + 0.16 * hills(u.x + TIME * 0.06, 0.5, 0.6)));
	float x = u.x * 9.0 + TIME * 2.6; float id = floor(x); float t = 0.20 + 0.26 * h1(id); c = mix(c, vec3(0.05, 0.09, 0.15), step(abs(fract(x) - 0.5), (t - y) * 0.75) * step(0.35, h1(id + 9.0))); float w = u.x * 2.2 + TIME * 0.75; c = mix(c, vec3(1.0, 0.75, 0.35), step(length(vec2(fract(w) - 0.5, (y - 0.24) * 1.2)), 0.022) * step(0.5, h1(floor(w))));
	c = mix(c, vec3(0.42, 0.48, 0.70), step(y, 0.09)); for (int i = 0; i < 2; i++) { float k = 14.0 + float(i) * 9.0; vec2 q = vec2(u.x * k * 1.78 + TIME * (5.0 + 2.0 * float(i)), y * k + TIME * 1.4); c = mix(c, vec3(0.9, 0.93, 1.0), 0.8 * step(length(fract(q) - 0.5), 0.07) * step(0.55, h1(floor(q.x) + floor(q.y) * 13.0))); }
	float edge = min(min(u.x, 1.0 - u.x) * 1.78, min(u.y, 1.0 - u.y)); return mix(vec3(0.30, 0.16, 0.10), c, step(0.045, edge));
}
vec3 snowy(vec2 u) {
	float y = 1.0 - u.y; vec3 c = mix(vec3(0.52, 0.58, 0.82), vec3(0.24, 0.28, 0.56), y); float x = u.x * 7.0; float id = floor(x); c = mix(c, vec3(0.22, 0.32, 0.44), step(abs(fract(x) - 0.5) * 0.42, (0.30 + 0.25 * h1(id) - y) * 0.6)); c = mix(c, vec3(0.86, 0.90, 1.0), step(y, 0.14 + 0.03 * sin(u.x * 5.0)));
	for (int i = 0; i < 4; i++) { float k = 6.0 + float(i) * 6.0; vec2 q = vec2(u.x * k * 1.78 + sin(TIME * 0.4 + float(i) * 2.0) * 0.5, y * k + TIME * (0.35 + 0.2 * float(i))); vec2 id2 = floor(q); c = mix(c, vec3(1.0), 0.85 * step(length(fract(q) - 0.5 - 0.3 * (vec2(h1(id2.x + id2.y * 7.0), h1(id2.y + id2.x * 3.0)) - 0.5)), 0.12 - 0.015 * float(i)) * step(0.4, h1(id2.x * 5.0 + id2.y * 11.0))); }
	return c;
}
void fragment() {
	vec2 u = UV; if (show < 4) { u = (floor(UV * vec2(192.0, 108.0)) + 0.5) / vec2(192.0, 108.0); }
	vec3 c = show == 0 ? fire(u) : (show == 1 ? fish(u) : (show == 2 ? train(u) : (show == 3 ? snowy(u) : (show == 4 ? texture(pic, UV).rgb : vec3(0.0)))));
	if (dot_.z > 0.5) { vec2 q = (UV - dot_.xy) * vec2(1.779, 1.0); float r = length(q); c = mix(c, vec3(1.0), step(r, 0.017)); c = mix(c, vec3(0.86, 0.30, 0.28), step(r, 0.012)); }
	vec3 V = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz); float sheen = 0.02 + 0.03 * smoothstep(0.0, 1.0, 1.0 - UV.y);
	ALBEDO = mix(vec3(0.015, 0.016, 0.022) + sheen * 0.35, c * 1.12, power);
}
