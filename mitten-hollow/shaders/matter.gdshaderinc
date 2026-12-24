// ---------------------------------------------------------------------------------------------
// What things are made of, and the twelve words that make it look real. Any word can be switched off (Settings, "Twelve words"),
// on its own or only left of a line across the picture, to see what it does.
// ---------------------------------------------------------------------------------------------
#include "res://shaders/rt.gdshaderinc"
global uniform ivec2 g_words;        // which words are spoken: x everywhere, y left of the line
global uniform float g_wipe;         // where the line is, 0 to 1 across the picture; 0 = no line
global uniform sampler2D g_noise : filter_linear_mipmap, repeat_enable;
const int NOISE = 1;     // procedural noise
const int BUMP = 2;      // normal mapping
const int ROUGH = 4;     // roughness map
const int GAPS = 8;      // ambient occlusion
const int CAST = 16;     // soft directional shadows
const int THROUGH = 32;  // subsurface scattering
const int MIRROR = 64;   // planar reflection
const int CAUSTIC = 128; // water caustics
const int EDGE = 256;    // Fresnel rim light
int words_at(float sx) { return sx < g_wipe ? g_words.y : g_words.x; }
const float ICE_Y = -0.42;

// The same list as in mesh_kit.gd: plain, wood x y z, stone, knitted wool, fur, brass, iron, glaze, cloth, leather, snow, needles, skin, glass, ears
const int SNOWY = 12; const int BRASS = 7; const int IRON = 8;
// how deep its grain is | how much the grain shows in the colour | how rough | how much light comes through
const vec4 NATURE[17] = {
	vec4(0.00, 0.00, 0.85, 0.0), vec4(0.50, 0.15, 0.72, 0.0), vec4(0.50, 0.15, 0.72, 0.0), vec4(0.50, 0.15, 0.72, 0.0), vec4(0.90, 0.16, 0.78, 0.0), vec4(0.75, 0.15, 0.95, 0.10),
	vec4(0.55, 0.17, 0.92, 0.12), vec4(0.10, 0.06, 0.24, 0.0), vec4(0.30, 0.10, 0.46, 0.0), vec4(0.00, 0.00, 0.17, 0.0), vec4(0.35, 0.08, 0.90, 0.85), vec4(0.25, 0.08, 0.42, 0.0),
	vec4(0.35, 0.03, 0.80, 0.30), vec4(0.70, 0.20, 0.70, 0.25), vec4(0.00, 0.00, 0.60, 0.22), vec4(0.00, 0.00, 0.12, 0.0), vec4(0.45, 0.12, 0.92, 0.75) };

float nz(vec2 p) { return textureLod(g_noise, p, 0.0).r; }
float nz2(vec2 p) { return textureLod(g_noise, p, 0.0).g; }
// Lay a cube's face flat: x runs along the grain, y across it. tx and ty say where those point. For wood the grain runs along each plank.
vec2 on_face(vec3 p, vec3 n, int k, out vec3 tx, out vec3 ty, out bool end) {
	int f = abs(n.x) > 0.5 ? 0 : (abs(n.y) > 0.5 ? 1 : 2); int g = (k >= 1 && k <= 3) ? k - 1 : 1; end = f == g;
	int a = end ? (g + 2) % 3 : g; int b = 3 - f - a; tx = vec3(0.0); ty = vec3(0.0); tx[a] = 1.0; ty[b] = 1.0; return vec2(p[a], p[b]);
}
// How high the surface stands at that spot, 0 to 1. u = one pixel of detail, in metres.
float relief(int k, vec2 g, float u, bool end, float seed) {
	if (k >= 1 && k <= 3) { // long fibres and a few splits; growth rings where the plank was sawn
		if (end) { return fract(nz(g * 0.8 + seed) * 7.0) * 0.8; }
		float a = nz(vec2(g.x * 0.55 + seed, g.y * 5.0 + seed * 3.0)); return smoothstep(0.28, 0.72, a) * (1.0 - 0.8 * (1.0 - smoothstep(0.0, 0.045, abs(a - 0.47))));
	}
	if (k == 4) { float a = nz(g * 0.62 + seed); float b = nz2(g * 1.9 + seed); return clamp(0.25 + 0.6 * b + 0.2 * a - 0.75 * (1.0 - smoothstep(0.006, 0.030, abs(a - 0.5))), 0.0, 1.0); }   // cracks run where the noise crosses its middle
	if (k == 5) { // knitted: columns of little V's
		vec2 q = floor(g / u + 0.01); float c = mod(q.y, 4.0); float leg = abs(c - 1.5); float r = mod(q.x + (leg < 1.0 ? 0.0 : 1.0), 3.0); return r < 0.5 ? 0.12 : (leg < 1.0 ? 1.0 : 0.62); }
	if (k == 6 || k == 16) { return smoothstep(0.25, 0.75, nz(vec2(g.x * 2.2 + seed, g.y * 11.0))); }
	if (k == 13) { return smoothstep(0.25, 0.75, nz2(vec2(g.x * 1.8 + seed, g.y * 7.0))); }
	if (k == 10) { vec2 q = floor(g / u + 0.01); return mod(q.x + q.y, 2.0) * 0.5 + 0.5 * nz(g * 2.0); }
	if (k == 9 || k == 14 || k == 15 || k == 0) { return 0.5; }
	return nz2(g * 2.6 + seed);
}
// Sun on something shiny: a tight bright spot where it is smooth, a wide dim one where it is rough (GGX).
float gloss(vec3 n, vec3 v, vec3 l, float r) {
	vec3 h = normalize(v + l); float a = r * r; float nh = max(dot(n, h), 0.0); float q = nh * nh * (a * a - 1.0) + 1.0; float k = (r + 1.0) * (r + 1.0) / 8.0;
	float nl = max(dot(n, l), 0.0); return min(a * a / (PI * q * q) * 0.25 / (mix(max(dot(n, v), 0.05), 1.0, k) * mix(nl, 1.0, k)) * nl, 9.0);
}
// With the word "ambient occlusion" off, every corner gets the same light.
vec3 rt_flat(vec3 n) { return mix(g_ambient.rgb * 0.75 + g_sun.rgb * 0.16, rt_sky(vec3(0.0, 0.7, 0.7)) * 0.9, n.y * 0.5 + 0.5); }
// The second drawing of the world, seen from under the ice (see mirror.gd). True if this point cannot be seen in the ice.
bool twin_hidden(vec3 eye, vec3 p) {
	if (p.y < ICE_Y + 0.004 || eye.y >= ICE_Y) { return true; }
	vec3 d = p - eye; vec3 q = eye + d * ((ICE_Y - eye.y) / d.y); return rt_blocked(q + vec3(0.0, 0.03, 0.0), normalize(d), max(length(p - q) - 0.35, 0.0), 40);
}
vec3 twin_light(vec3 col, vec3 p, vec3 n, float glow) {
	return col * (g_sun.rgb * clamp((dot(n, g_sun_dir) + 0.12) / 1.12, 0.0, 1.0) * rt_sun(p, n, 0.5) + rt_flat(n) * 0.85 + rt_lamps(p, n, 0.5)) + pow(col, vec3(1.25)) * glow * (0.55 + 2.4 * g_night);
}
