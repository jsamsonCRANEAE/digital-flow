// What lies under the snow: grass, trodden earth, flowers, and the puddles a thaw leaves, in the same micro-cubes of 6 cm as the snow on top of it.
// Needs matter.gdshaderinc. A row for each season: winter, spring, summer, autumn. (Winter has no grass of its own: it borrows the other season's.)
const vec3 LUSH[4] = { vec3(0.0), vec3(0.235, 0.415, 0.075), vec3(0.165, 0.370, 0.060), vec3(0.360, 0.335, 0.080) };
const vec3 DEEP_[4] = { vec3(0.0), vec3(0.095, 0.235, 0.055), vec3(0.070, 0.215, 0.050), vec3(0.210, 0.190, 0.055) };
const vec3 DRY[4] = { vec3(0.0), vec3(0.470, 0.385, 0.165), vec3(0.420, 0.450, 0.140), vec3(0.560, 0.300, 0.075) };
const vec3 EARTH = vec3(0.250, 0.155, 0.092); const vec3 WET = vec3(0.120, 0.078, 0.052); const vec3 PEBBLE = vec3(0.400, 0.385, 0.390);
const float TX = 0.0625;

int season_now(float k) { return int((k > 0.5 && g_season.y > 0.5 || g_season.x < 0.5 ? g_season.y : g_season.x) + 0.5); }      // whose flowers stand here
vec3 season_tone(vec3 tones[4], float k) { int a = int(g_season.x + 0.5); int b = int(g_season.y + 0.5); return mix(tones[a == 0 ? b : a], tones[b == 0 ? a : b], k); }

// A bloom is a handful of cubes: a heart and four petals, or a single one. They stand in troops, each troop in a colour of its own.
// Returns 0 for no flower, 1 for a petal, 2 for the heart. `which` says what kind.
int bloom(vec2 c, float many, out float which) {
	vec2 g = floor(c / 6.0); which = 0.0; float h = hash3(vec3(g, 21.0)); if (h >= many) { return 0; }
	vec2 at = floor(vec2(hash3(vec3(g, 22.0)), hash3(vec3(g, 23.0))) * 3.99) + 1.0; vec2 d = abs(c - g * 6.0 - at); float far = d.x + d.y; if (far > 1.5) { return 0; }
	which = floor(hash3(vec3(floor(g / 7.0 + hash3(vec3(g, 24.0)) * 0.8), 25.0)) * 3.99); return far < 0.5 ? 2 : (which == 1.0 || fract(h * 91.0) < 0.3 ? 0 : 1);       // (kind 1 are small ones, a single cube each)
}
vec3 bloom_col(int part, float which, int now_) {
	if (now_ == 2 && which > 1.5) { return which < 2.5 ? (part == 2 ? vec3(0.05, 0.05, 0.22) : vec3(0.14, 0.27, 0.86)) : (part == 2 ? vec3(0.06, 0.03, 0.05) : vec3(0.86, 0.09, 0.05)); }      // cornflowers, poppies
	if (now_ == 3 && which > 1.5) { return part == 2 ? vec3(0.95, 0.62, 0.08) : (which < 2.5 ? vec3(0.42, 0.20, 0.62) : vec3(0.70, 0.22, 0.42)); }      // asters
	if (which < 0.5) { return part == 2 ? vec3(0.90, 0.56, 0.05) : vec3(0.86, 0.86, 0.90); }                                   // daisies
	if (which < 1.5) { return vec3(0.93, 0.66, 0.06); }                                                                          // buttercups
	if (which < 2.5) { return part == 2 ? vec3(0.95, 0.45, 0.04) : vec3(0.40, 0.20, 0.74); }   // crocuses
	return part == 2 ? vec3(0.95, 0.82, 0.30) : vec3(0.86, 0.36, 0.56);
}
// Fallen leaves, in drifts: 0 for none, or which colour. `m` stands for the noise that the snow goes by; without snow it is free for this.
float leaf(vec2 c, float m, float earth) { float many = 0.05 + 0.58 * smoothstep(0.58, 0.94, m) + 0.14 * earth; float h = hash3(vec3(c, 41.0)); return h < many ? 0.02 + 0.97 * h / many : 0.0; }
vec3 leaf_col(float h) { return h < 0.28 ? vec3(0.66, 0.15, 0.03) : (h < 0.58 ? vec3(0.84, 0.36, 0.04) : (h < 0.82 ? vec3(0.88, 0.60, 0.09) : vec3(0.36, 0.17, 0.06))); }
// How deep the top of the grass lies under the blanket, in steps of 3 cm. `m`: how far we are from the nearest snow. `d`: how hard somebody has trodden.
float sward(vec2 c, vec4 place, float m, float d, float speck, int now_) {
	if (now_ == 3 && place.r <= 0.86 && d < 0.35 && leaf(c, m, place.r) > 0.0) { return speck < 0.3 ? 0.0 : 0.03; }
	if (place.r > 0.86) { return 0.09; }                                         // a puddle is level
	float w; if (speck < place.r * 1.25 - 0.15) { return fract(speck * 23.0) > 0.88 ? 0.06 : 0.09; }
	if (d < 0.2 && m > 0.05 && bloom(c, place.b, w) > 0) { return 0.0; }
	float deep = speck < 0.16 ? 0.09 : (speck < 0.50 ? 0.06 : (fract(speck * 37.0) < smoothstep(0.06, 0.40, m) * (0.25 + place.a) ? 0.0 : 0.03));
	return min(0.09, max(deep, 0.06 * step(m, 0.04)) + floor(d * 2.0 + 0.3) * 0.03);      // flat where the snow has only just left it
}
