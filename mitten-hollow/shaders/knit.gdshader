shader_type canvas_item;
// Wool. Every texel of `chart` is one stitch, the way a knitter reads a pattern: two strands that meet in a V, row nested in row.
uniform sampler2D chart : filter_nearest, repeat_disable;
uniform vec2 size = vec2(500.0, 320.0);     // of the rectangle, in interface pixels
uniform float sw = 6.7;                     // width of a stitch
uniform float edge = 22.0;                  // room left and right, for swinging
uniform float swing = 1.0;
uniform float seed = 0.0;
uniform float cast = 1e6;                   // stitches knitted so far
uniform float glow = 1.0;                   // the fire, somewhere to the right
const float RH = 0.82;                      // a stitch is wider than it is high
const float SLOPE = 0.62;

float strand(float t, float hx) { float r = 2.0 * t - 1.0; return sqrt(max(0.0, 1.0 - r * r)) * pow(max(0.0, sin(PI * (hx * 0.86 + 0.09))), 0.55); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1)) + seed) * 45758.5453); }

vec4 wool(vec2 p, vec2 grid) {
	float down = p.y / (grid.y * sw * RH);
	float drift = sin(TIME * 0.70 + seed) * 5.0 + sin(TIME * 1.13 + seed * 2.0) * 2.0;
	float ripple = sin(p.y * 0.021 - TIME * 1.25 + seed + p.x * 0.006);
	p.x -= edge + (drift * down * down + ripple * 2.2 * down) * swing;
	p.y -= sin(p.x * 0.012 + TIME * 0.8 + seed) * 1.6 * down * swing;
	float u = p.x / sw; float fx = fract(u) - 0.5; float hx = abs(fx) * 2.0;
	float v = p.y / (sw * RH) - (1.0 - hx) * SLOPE; vec2 st = vec2(floor(u), floor(v)); float t = v - st.y;
	if (st.x < 0.0 || st.y < 0.0 || st.x >= grid.x || st.y >= grid.y) return vec4(0.0);
	float along = mod(st.y, 2.0) < 1.0 ? st.x : grid.x - 1.0 - st.x;      // there and back again, as on two needles
	if (st.y * grid.x + along > cast) return vec4(0.0);
	vec4 c = texture(chart, (st + 0.5) / grid); if (c.a < 0.5) return vec4(0.0);
	float h = strand(t, hx); const float e = 0.04;
	float dt = (strand(min(t + e, 1.0), hx) - strand(max(t - e, 0.0), hx)) / (2.0 * e);
	float dh = (strand(t, min(hx + e, 1.0)) - strand(t, max(hx - e, 0.0))) / (2.0 * e);
	float side = sign(fx); vec3 n = normalize(vec3(-(dh * 0.84 + dt * SLOPE * 0.60) * side, -dt * 0.55, 0.9));
	float lit = clamp(dot(n, vec3(0.32, -0.66, 0.68)), 0.0, 1.0);
	float ply = 0.93 + 0.10 * (0.5 + 0.5 * sin((t * 2.2 + hx * 2.6) * TAU));                             // two threads twisted round each other
	float fold = 1.0 + (0.085 * sin(u * 0.42 + 0.6 + ripple * 0.5 * swing) + 0.05 * sin(u * 0.17 + v * 0.05 + 2.0)) * min(1.0, grid.x / 40.0);
	float k = (0.36 + 0.86 * lit) * (0.42 + 0.58 * h) * ply * fold;
	vec3 base = c.rgb * (1.0 + (hash(st) - 0.5) * 0.11);
	vec3 o = base * (vec3(0.62, 0.52, 0.84) * (1.0 - min(k, 1.0)) * 0.55 + vec3(1.05, 1.0, 0.95) * k);
	float fire = smoothstep(0.0, 1.0, p.x / (grid.x * sw)) * (0.55 + 0.45 * down) * clamp(dot(n, vec3(0.72, 0.30, 0.62)), 0.0, 1.0);
	o += base * vec3(1.0, 0.50, 0.20) * fire * 0.30 * glow;
	return vec4(clamp(o, 0.0, 1.0), 1.0);
}
void fragment() {
	vec2 grid = vec2(textureSize(chart, 0)); vec2 p = UV * size; vec2 d = fwidth(p) * 0.25; vec4 s = vec4(0.0);
	for (int i = 0; i < 4; i++) { vec4 w = wool(p + d * vec2(i % 2 == 0 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0), grid); s += vec4(w.rgb * w.a, w.a); }
	COLOR = s.a > 0.0 ? vec4(s.rgb / s.a, s.a * 0.25) : vec4(0.0);
}
