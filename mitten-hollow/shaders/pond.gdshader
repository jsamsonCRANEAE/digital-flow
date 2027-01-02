shader_type spatial;
// Still water: the duck pond and the tide pools. It shows the sky and what stands round it, and where you look straight down, the bottom.
#include "res://shaders/matter.gdshaderinc"
varying vec3 wp0;
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float dist = length(VERTEX); float ts = texel_for(0.0625, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y); vec3 N = vec3(0.0, 1.0, 0.0); vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); vec2 p = fract(sp.xz / 512.0) * 512.0;
	vec2 w = vec2(nz(p * 0.11 + TIME * 0.006), nz2(p * 0.09 - TIME * 0.005)) - 0.5; vec3 n = normalize(vec3(w.x * 0.16, 1.0, w.y * 0.16)); vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); vec3 R = reflect(V, n); R.y = max(abs(R.y), 0.02);
	float fr = 0.05 + 0.95 * pow(1.0 - clamp(-dot(V, n), 0.0, 1.0), 4.0); vec3 seen = rt_sky(R); if (dist < 40.0) { int id; vec3 hn; float t = rt_trace(sp + N * 0.06, R, 30.0, 36, id, hn); if (t > 0.0) { seen = rt_hit_light(sp + N * 0.06 + R * t, hn, id, b); } }
	vec3 deep = vec3(0.05, 0.115, 0.10) * (rt_sky(N) * 0.9 + g_sun.rgb * 0.15); ALBEDO = vec3(0.0); ROUGHNESS = 1.0; SPECULAR = 0.0; IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	EMISSION = mix(deep, seen, fr) + rt_lamps(sp, N, b) * 0.05; ALPHA = clamp(0.58 + 0.42 * fr, 0.0, 1.0);
}
