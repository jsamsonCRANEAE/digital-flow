// Shared by the pines you can shake (tree) and by everything planted in bulk (plant).
#include "res://shaders/rt.gdshaderinc"
// snow left, shake, phase, tint
#ifdef PER_TREE
instance uniform vec4 inst = vec4(1.0, 0.0, 0.0, 0.5);
#else
const vec4 inst = vec4(0.82, 0.0, 0.0, 0.5);
#endif
uniform float still = 0.0;
uniform float springy = 0.0;
varying vec3 wp0;
varying vec3 wn0;
varying float sunny;
void vertex() {
	wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn0 = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
	if (springy > 0.5) { // small plants lean out of the way of boots, paws and rolling snowballs
		vec3 push = vec3(sin(TIME * 1.3 + MODEL_MATRIX[3].x), 0.0, cos(TIME * 1.1 + MODEL_MATRIX[3].z)) * VERTEX.y * VERTEX.y * 0.05;
		for (int i = 0; i < 16; i++) {
			vec4 s = texelFetch(g_dyn, ivec2(i, 0), 0); if (s.w <= 0.0) { break; }
			vec2 d = MODEL_MATRIX[3].xz - s.xz; float l = length(d); float k = max(0.0, 0.55 - l) * max(VERTEX.y, 0.0) * step(s.y - 1.2, wp0.y);
			push += vec3(d.x, -0.5 * l, d.y) / max(l, 0.05) * k * 1.6;
		}
		VERTEX += (inverse(MODEL_MATRIX) * vec4(push, 0.0)).xyz;
	} else if (still < 0.5) {
		float ph = inst.z * 6.28; float bend = VERTEX.y * VERTEX.y * 0.0018;
		VERTEX.x += sin(TIME * 0.9 + ph) * bend + sin(TIME * 23.0) * inst.y * VERTEX.y * 0.018;
		VERTEX.z += cos(TIME * 0.7 + ph * 1.7) * bend;
	}
}
void fragment() {
#ifdef VEIL
	if (PROJECTION_MATRIX[3][3] < 0.5 && rt_veil(VERTEX, (VIEW_MATRIX * vec4(g_focus.xyz, 1.0)).xyz, g_focus.w) <= grain(ivec2(FRAGCOORD.xy / 3.0))) { discard; }
#endif
	vec3 N = normalize(wn0); float dist = length(VERTEX); float s = UV.x;
	float ts = texel_for(s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(wp0, N, ts); vec3 cell = floor(sp / s - N * 0.5 + 0.01);
	float h = hash3(cell); float h2 = hash3(floor(cell / 3.0) + 3.0) * 0.6 + hash3(cell + 3.0) * 0.4; float b = grain(face_px(sp, N, ts));
	vec3 col = pow(COLOR.rgb, vec3(1.72)) * mix(vec3(0.82, 0.95, 1.05), vec3(1.15, 1.08, 0.85), inst.w) * (0.88 + 0.26 * floor(h * 4.0) / 3.0);
	float want = UV2.y > 0.05 ? (N.y > 0.5 ? 0.92 : 0.36) * inst.x * UV2.y : 0.0;
	float far = smoothstep(14.0, 40.0, dist);                    // average the speckle out before it can shimmer
	float sn = mix(step(h2, want), smoothstep(0.15, 0.85, want), far); h = mix(h, 0.5, far);
	col = mix(col, vec3(0.80, 0.84, 0.92) * (0.93 + 0.07 * h), sn);
	col *= 1.0 - 0.14 * cube_edge(wp0, N, s, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	sunny = still > 0.5 ? 1.0 : rt_sun(sp, N, b);
	float pen = still > 0.5 ? 0.0 : ink_reach(wp0) * (1.0 - smoothstep(16.0, 34.0, dist)) * 0.7;
	if (pen > 0.01) { col = ink_on(col, pen * ink(wp0, N, texel_for(s * 0.125, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y), (1.0 - clamp(sunny * max(dot(N, g_sun_dir), 0.0) * 2.4, 0.0, 1.0)) * (0.55 - 0.2 * N.y), 8)); }
	ALBEDO = col; ROUGHNESS = 0.9; SPECULAR = 0.15;
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(sp + N * 0.004, 1.0)).xyz;
	IRRADIANCE = vec4(still > 0.5 ? mix(g_ambient.rgb * 0.6, rt_sky(vec3(0.0, 0.8, 0.6)), 0.5 + 0.5 * N.y) : rt_gi(sp, N, b, dist), 1.0);
	EMISSION = still > 0.5 ? vec3(0.0) : col * rt_lamps(sp, N, b);
	// thin needles let a little low sun through
	EMISSION += col * g_sun.rgb * sunny * pow(max(dot(-normalize(VIEW), (VIEW_MATRIX * vec4(g_sun_dir, 0.0)).xyz), 0.0), 4.0) * 0.25;
}
void light() {
	float w = clamp((dot(NORMAL, LIGHT) + 0.18) / 1.18, 0.0, 1.0);
	DIFFUSE_LIGHT += w * sunny * ATTENUATION * LIGHT_COLOR / PI;
}
