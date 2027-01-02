shader_type spatial;
// Something to eat, cube by cube: raw, then done from the outside in, then golden, brown and black, each cube a little sooner or later than the next.
#define FOOD
uniform vec3 raw : source_color = vec3(1.0);      // what it looks like before, over its own colour
uniform float done = 1.0;
uniform vec2 brown = vec2(0.0);                   // above, below
uniform float bars = 0.0;                         // the marks of a grate, so many metres apart
uniform vec3 flesh : source_color = vec3(1.0);    // what is under the peel, and how much of the peel is gone
uniform float bare = 0.0;
uniform vec3 fireside = vec3(0.0);                // a little light of its own, over the embers, or nobody would see how brown it is
uniform float wet = 0.0;                          // dark and shining
float speck(vec3 c) { return fract(sin(dot(c, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
vec3 cooked(vec3 col, vec3 cell, vec3 n, vec3 p) {
	float h = speck(cell + 0.5);
	if (bare > 0.0) { float a = atan(p.z, p.y) / 6.2831853 + 0.5; col = mix(col, pow(flesh, vec3(1.72)) * (0.95 + 0.07 * h), step(a + (h - 0.5) * 0.03, bare)); }
	col = mix(col * raw, col, smoothstep(h * 0.55, h * 0.55 + 0.35, done));
	float b = n.y > 0.5 ? brown.x : (n.y < -0.5 ? brown.y : (brown.x + brown.y) * 0.42);
	if (b > 0.01) {
		if (bars > 0.0) { b *= fract(p.x / bars) < 0.36 ? 1.9 : 0.62; }
		b = max(0.0, b * 1.15 - (h - 0.45) * 0.30); b = floor(b * 7.0 + 0.5) / 7.0;
		vec3 gold = col * vec3(0.98, 0.66, 0.30); vec3 dark = col * vec3(0.46, 0.21, 0.08) + vec3(0.004, 0.0, 0.0); vec3 coal = vec3(0.012, 0.010, 0.010);
		col = mix(mix(mix(col, gold, smoothstep(0.0, 0.5, b)), dark, smoothstep(0.5, 1.05, b)), coal, smoothstep(1.1, 1.65, b));
	}
	return col * (1.0 - 0.22 * wet);
}
#include "res://shaders/soft.gdshaderinc"
