// What time of year it is, and where. These are the same sums as in scripts/season.gd, in the same order: whoever changes one changes both (the check
// `season_same` lays them side by side). A new season does not come everywhere at once: it walks out from your door, and here is how far it has got.
global uniform vec4 g_season;         // x the season that was, y the one that is (0 winter, 1 spring, 2 summer, 3 autumn), z how far it has walked, in metres, w how full the meadows stand
global uniform vec4 g_turn;           // xz where it set out from
global uniform sampler2D g_place : filter_linear, repeat_disable;         // the hollow from above, 176 m wide: r bare earth, g how much snow the first thaw leaves, b flowers, a tall grass
global uniform sampler2D g_noise : filter_linear_mipmap, repeat_enable;
const float FRONT = 7.0;              // how wide the edge of it is
const float PATCH = 0.0185;           // how big the patches of snow are

// Winter, and nothing else on the way? Then nobody has to ask any further.
bool season_idle() { return g_season.x + g_season.y < 0.5; }
// Grandfather Hill is white all year round, down to the snow line above the yard of the lift.
float season_hill(vec2 p) { return smoothstep(8.0, 20.0, -50.0 - p.y - 24.0 * smoothstep(21.0, 14.0, p.x)); }
// And so is the run on Big Hill: a ribbon of snow from the sleds down to the green, whatever grows beside it.
float season_run(vec2 p) { float x = (p.x - 4.0) / 5.2; return max(0.0, 1.42 * exp(-x * x) - 0.07) * smoothstep(-8.0, -12.5, p.y) * smoothstep(-66.0, -58.0, p.y); }
vec4 season_place(vec2 p) { return textureLod(g_place, (p + 88.0) / 176.0, 0.0); }
// How much of a spot is white in season s, 0 to 1.
float season_white(float s, float stays, float hill) { return s < 0.5 ? 1.0 : max(hill, s < 1.5 ? stays : 0.0); }
// Has the new season been here yet? 0 = still as it was, 1 = all new.
float season_new(vec2 p) {
	if (g_season.z > 9000.0) { return 1.0; }
	return clamp((g_season.z - distance(p, g_turn.xz) + (textureLod(g_noise, p * 0.021, 0.0).g - 0.5) * 9.0) / FRONT, 0.0, 1.0);
}
// How much of this place lies under snow. Which part of it, season_patch says: there is snow wherever that is lower.
float season_cover(vec2 p, vec4 place, float k) { float hill = max(season_hill(p), season_run(p)); return mix(season_white(g_season.x, place.g, hill), season_white(g_season.y, place.g, hill), k); }
float season_patch(vec2 p) { return smoothstep(0.2, 0.8, textureLod(g_noise, p * PATCH, 0.0).r); }
// What stands about loses its snow sooner than the ground does: a last bit of it here and there in spring, and none after that. Only on the hill it stays.
float season_thing(float s, float hill) { return s < 0.5 ? 1.0 : max(hill, s < 1.5 ? 0.14 : 0.0); }
float season_things(vec2 p) { float hill = season_hill(p); return mix(season_thing(g_season.x, hill), season_thing(g_season.y, hill), season_new(p)); }
// A rougher answer without any pictures, for light that has bounced: how white is it about there?
float season_far(vec2 p) {
	float hill = clamp(max(season_hill(p), season_run(p)), 0.0, 1.0); float rim = 0.30 + 0.64 * smoothstep(53.0, 82.0, distance(p, vec2(0.0, -6.0)));
	return mix(season_white(g_season.x, rim, hill), season_white(g_season.y, rim, hill), season_new(p));
}
// How much of a spring, a summer and an autumn it is at p.
vec3 season_parts(vec2 p) { float k = season_new(p); vec3 w = vec3(1.0, 2.0, 3.0); return mix(step(abs(w - g_season.x), vec3(0.5)), step(abs(w - g_season.y), vec3(0.5)), k); }
