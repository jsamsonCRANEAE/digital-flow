shader_type spatial;
// Open water in a hole in the ice: dark, a little restless, with the sky and the lantern in it. Lies a hand's breadth below the ice.
#include "res://shaders/matter.gdshaderinc"
uniform float wide = 0.17;
varying vec3 wp0;
varying float sunny;
void vertex() { wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float dist = length(VERTEX); vec3 N = vec3(0.0, 1.0, 0.0); float ts = texel_for(0.03125, dist, PROJECTION_MATRIX[1][1], VIEWPORT_SIZE.y);
	vec3 sp = face_snap(wp0, N, ts); float b = grain(face_px(sp, N, ts)); vec3 mid = MODEL_MATRIX[3].xyz;
	// two slow swells of noise, in steps, so that it stays little squares
	float e = 0.03; vec2 q = sp.xz * 0.9; vec2 m1 = vec2(TIME * 0.011, TIME * 0.007); vec2 m2 = vec2(-TIME * 0.008, TIME * 0.012);
	float a = nz(q + m1) + nz2(q * 1.7 + m2); vec2 tilt = vec2(nz(q + vec2(e, 0.0) + m1) + nz2((q + vec2(e, 0.0)) * 1.7 + m2) - a, nz(q + vec2(0.0, e) + m1) + nz2((q + vec2(0.0, e)) * 1.7 + m2) - a);
	vec3 wn = normalize(vec3(-tilt.x * 1.1, 1.0, -tilt.y * 1.1)); vec3 V = normalize(wp0 - CAMERA_POSITION_WORLD); float fr = 0.05 + 0.95 * pow(1.0 - clamp(dot(-V, wn), 0.0, 1.0), 4.0);
	sunny = rt_sun(sp + vec3(0.0, 0.12, 0.0), N, b); vec3 gi = rt_gi(sp + vec3(0.0, 0.10, 0.0), N, b, dist); vec3 lamps = rt_lamps(sp + vec3(0.0, 0.10, 0.0), N, b);
	// light comes through the ice all round, so the rim glows and the middle is deep
	float rim = smoothstep(wide * 0.45, wide, length(sp.xz - mid.xz)); vec3 deep = mix(vec3(0.010, 0.040, 0.072), vec3(0.055, 0.19, 0.25), rim);
	vec3 R = reflect(V, wn); R.y = abs(R.y) + 0.02; R = normalize(R); vec3 refl = rt_sky(R);
	if (g_rt.y > 0.5) { int id; vec3 hn; vec3 ro = wp0 + vec3(0.0, 0.14, 0.0); float t = rt_trace(ro, R, 60.0, 56, id, hn); if (t > 0.0) { refl = rt_hit_light(ro + R * t, hn, id, b); }
		vec3 dc; vec3 dn; float td = rt_dyn_trace(ro, R, t > 0.0 ? t : 40.0, dc, dn); if (td > 0.0) { refl = dc * (g_ambient.rgb * 0.6 + lamps + g_sun.rgb * max(dot(dn, g_sun_dir), 0.0)); } }
	ALBEDO = vec3(0.0); ROUGHNESS = 0.3; SPECULAR = 0.0; IRRADIANCE = vec4(0.0, 0.0, 0.0, 1.0);
	EMISSION = deep * (gi + g_sun.rgb * sunny * 0.5 + lamps * 0.9) + refl * fr + (g_sun.rgb * sunny * pow(max(dot(R, g_sun_dir), 0.0), 160.0) * 2.4) + lamps * pow(max(dot(wn, normalize(vec3(0.0, 1.0, 0.0) - V)), 0.0), 60.0) * 0.10;
}
