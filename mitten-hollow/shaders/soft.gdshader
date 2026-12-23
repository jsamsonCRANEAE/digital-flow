shader_type spatial;
// One soft, woolly material for everything handmade. COLOR = tint, UV2.x = glow, UV2.y = how much snow settles.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float fuzz = 0.5;
uniform float snowed = 0.0;
uniform vec3 tint : source_color = vec3(1.0);
global uniform vec4 g_ambient;
global uniform float g_night;
varying vec3 wp;
varying vec3 wn;
varying vec3 lp;
varying vec3 ln;
vec2 tri(vec3 p, vec3 n) {
	vec3 w = abs(n) + 0.001; w /= w.x + w.y + w.z;
	return texture(noise_tex, p.zy).rg * w.x + texture(noise_tex, p.xz).rg * w.y + texture(noise_tex, p.xy).rg * w.z;
}
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	lp = VERTEX;
	ln = NORMAL;
}
void fragment() {
	vec3 col = pow(COLOR.rgb, vec3(1.72)) * tint;
	col = mix(vec3(dot(col, vec3(0.3, 0.6, 0.1))), col, 0.86);
	float nz = tri(wp * 0.35, wn).r;
	float grain = tri(lp * 4.0, ln).g;
	col *= 0.94 + 0.12 * grain;
	float s = smoothstep(0.42, 0.62, normalize(wn).y + (nz - 0.5) * 0.55) * UV2.y;
	s = max(s, snowed * smoothstep(0.25, 0.75, nz + wn.y * 0.35 + 0.1));
	col = mix(col, vec3(0.82, 0.87, 0.95), s);
	ALBEDO = col;
	ROUGHNESS = 0.95;
	SPECULAR = 0.15;
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 3.0);
	EMISSION = (col * 0.6 + 0.08) * g_ambient.rgb * rim * fuzz + col * UV2.x + col * g_ambient.rgb * 0.16;
}
void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.35) / 1.35, 0.0, 1.0);
	DIFFUSE_LIGHT += mix(w, w * w, 0.4) * 1.12 * ATTENUATION * LIGHT_COLOR / PI;
}
