shader_type spatial;
render_mode cull_disabled;
// INSTANCE_CUSTOM: x snow amount, y shake, z phase, w tint
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform vec4 g_ambient;
varying vec3 wp;
varying vec3 wn;
varying vec3 cust;
void vertex() {
	float ph = INSTANCE_CUSTOM.z * 6.28;
	float bend = VERTEX.y * VERTEX.y * 0.0022;
	float sh = INSTANCE_CUSTOM.y;
	VERTEX.x += sin(TIME * 0.9 + ph) * bend + sin(TIME * 23.0) * sh * VERTEX.y * 0.018;
	VERTEX.z += cos(TIME * 0.7 + ph * 1.7) * bend;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz;
	cust = vec3(INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.w, 0.0);
}
void fragment() {
	vec3 col = pow(COLOR.rgb, vec3(1.75));
	col *= mix(vec3(0.82, 0.95, 1.05), vec3(1.15, 1.08, 0.85), cust.y);
	vec3 N = normalize(wn);
	vec2 bw = vec2(abs(N.z), abs(N.x)) + 0.001; bw /= bw.x + bw.y;
	float nz = texture(noise_tex, wp.xy * vec2(0.42, 0.30)).r * bw.x + texture(noise_tex, wp.zy * vec2(0.42, 0.30) + 0.37).r * bw.y;
	float g = texture(noise_tex, wp.xy * 1.1).g * bw.x + texture(noise_tex, wp.zy * 1.1).g * bw.y;
	col *= 0.85 + 0.5 * g;
	float s = smoothstep(0.16, 0.34, UV.y + (nz - 0.5) * 0.95 + (cust.x - 1.0) * 0.6) * UV2.y * smoothstep(0.0, 0.35, cust.x);
	col = mix(col, vec3(0.80, 0.86, 0.95), s);
	ALBEDO = col;
	ROUGHNESS = 1.0;
	SPECULAR = 0.05;
	if (!FRONT_FACING) { NORMAL = -NORMAL; ALBEDO *= 0.45; }
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.0);
	EMISSION = (ALBEDO * 0.5 + 0.03) * g_ambient.rgb * rim * 0.5;
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.4) / 1.4, 0.0, 1.0);
	DIFFUSE_LIGHT += w * ATTENUATION * LIGHT_COLOR / PI;
}
