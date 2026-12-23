shader_type spatial;
// Black ice: the reflection is traced through the voxel hollow, friends included.
#include "res://shaders/rt.gdshaderinc"
uniform sampler2D trail : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec4 trail_rect = vec4(-64.0, -70.0, 128.0, 128.0);
varying vec3 wp0;
varying float sunny;
vec2 h2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }
float cracks(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); float a = 8.0; float b = 8.0;
	for (int y = -1; y <= 1; y++) { for (int x = -1; x <= 1; x++) {
		vec2 g = vec2(float(x), float(y)); float d = length(g + h2(i + g) - f);
		if (d < a) { b = a; a = d; } else if (d < b) { b = d; }
	} }
	return step(b - a, 0.045);
}
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float dist = length(VERTEX); vec3 N = vec3(0.0, 1.0, 0.0);
	float ts = texel_for(0.0625, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); float h = hash3(floor(sp / ts));
	vec2 nz = texture(noise_tex, sp.xz * 0.06).rg; vec2 w = sp.xz + (nz - 0.5) * 2.2;
	float c = cracks(w * 0.33) * 0.5 + cracks(w * 0.9 + 7.0) * 0.16;
	float frost = smoothstep(0.45, 0.8, texture(noise_tex, sp.xz * 0.11 + 0.3).r + (h - 0.5) * 0.16);
	float d = floor(texture(trail, (sp.xz - trail_rect.xy) / trail_rect.zw).r * 4.0 + 0.5) / 4.0;
	float dull = clamp(c + frost * 0.6 + d * 0.8, 0.0, 0.95);
	vec3 col = mix(mix(vec3(0.07, 0.17, 0.27), vec3(0.14, 0.32, 0.44), nz.x), vec3(0.72, 0.81, 0.90), dull);
	ALBEDO = col; ROUGHNESS = 0.4; SPECULAR = 0.3;
	LIGHT_VERTEX = (VIEW_MATRIX * vec4(sp, 1.0)).xyz;
	sunny = rt_sun(sp, N, b);
	IRRADIANCE = vec4(rt_gi(sp, N, b, dist) * rt_dyn_shade(sp, N), 1.0);
	vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); vec3 jit = (vec3(h, hash3(sp * 9.0), hash3(sp * 5.0 + 2.0)) - 0.5) * (0.012 + 0.10 * dull);
	vec3 R = normalize(reflect(V, N) + jit); R.y = abs(R.y) + 0.002;
	vec3 refl = rt_sky(R);
	if (g_rt.y > 0.5) {
		int id; vec3 hn; vec3 ro = vec3(wp0.x, wp0.y + 0.02, wp0.z); float t = rt_trace(ro, R, 80.0, 72, id, hn);
		if (t > 0.0) { refl = rt_hit_light(ro + R * t, hn, id, b); }
		vec3 dc; vec3 dn; float td = rt_dyn_trace(ro, R, t > 0.0 ? t : 60.0, dc, dn);
		if (td > 0.0) { refl = dc * (g_ambient.rgb * 0.6 + g_sun.rgb * max(dot(dn, g_sun_dir), 0.0)); }
	}
	float fr = 0.06 + 0.94 * pow(1.0 - clamp(-V.y, 0.0, 1.0), 4.0);
	EMISSION = col * rt_lamps(sp, N, b) + refl * fr * (1.0 - 0.75 * dull);
	// lamps and sun glitter on the polish
	EMISSION += g_sun.rgb * pow(max(dot(R, g_sun_dir), 0.0), 220.0) * 5.0 * (1.0 - dull) * sunny;
}
void light() { DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * sunny * ATTENUATION * LIGHT_COLOR / PI; }
