shader_type spatial;
// The ink line round friends, snowballs and forts: the same cubes, drawn once more from the inside and a little larger.
// Where the ink has not arrived yet the line has no width, so it grows out of nothing as a fight begins.
render_mode unshaded, cull_front, shadows_disabled;
#include "res://shaders/rt.gdshaderinc"
void vertex() {
	int k = int(UV.y + 0.5); k = k >= 1048576 ? 0 : k & 32767; vec3 d = vec3(float(k & 31), float((k >> 5) & 31), float((k >> 10) & 31)) / 15.0 - 1.0;    // which way is out, packed by Vox
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float dist = length(wp - CAMERA_POSITION_WORLD); float pen = clamp(ink_reach(wp) * 1.15 - 0.15, 0.0, 1.0);
	float w = k == 0 ? 0.0 : pen * min(dist * 0.0030 * 1.6 / abs(PROJECTION_MATRIX[1][1]), 0.022) * (1.0 - smoothstep(22.0, 40.0, dist));
	// pushed a cube's depth away from the eye, so it shows round shapes and where one stands before another, not at every little step
	vec3 away = (inverse(MODEL_MATRIX) * vec4((wp - CAMERA_POSITION_WORLD) / max(dist, 0.01) * 0.032, 0.0)).xyz;
	VERTEX = w <= 0.0005 ? vec3(0.0) : VERTEX + d * w / length(MODEL_MATRIX[1].xyz) + away;
}
void fragment() { ALBEDO = mix(vec3(0.030, 0.026, 0.085), vec3(0.006, 0.006, 0.022), g_night); }
