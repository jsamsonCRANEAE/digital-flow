shader_type sky;
uniform vec3 top : source_color = vec3(0.4, 0.6, 0.85);
uniform vec3 mid : source_color = vec3(0.8, 0.8, 0.85);
uniform vec3 low : source_color = vec3(1.0, 0.85, 0.7);
uniform vec3 orb : source_color = vec3(1.0, 0.9, 0.7);
uniform vec3 orb_dir = vec3(0.4, 0.3, -0.8);
uniform float night = 0.0;
uniform float aurora = 0.0;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
void sky() {
	vec3 d = EYEDIR;
	float y = max(d.y, 0.0);
	vec3 col = mix(low, mid, smoothstep(0.0, 0.22, y));
	col = mix(col, top, smoothstep(0.12, 0.75, y));
	vec3 od = normalize(orb_dir);
	float a = clamp(dot(d, od), 0.0, 1.0);
	float disc = mix(smoothstep(0.9988, 0.9993, a), smoothstep(0.9982, 0.9986, a), night);
	col += orb * (pow(a, 9.0) * 0.16 + pow(a, 90.0) * 0.28) * (1.0 - night * 0.45);
	float crater = texture(noise_tex, d.xy * 3.0).r;
	col = mix(col, orb * mix(1.5, 0.95 + 0.25 * crater, night), disc);
	// clouds
	vec2 cu = d.xz / (y + 0.22);
	float cl = texture(noise_tex, cu * 0.055 + vec2(TIME * 0.0012, 0.0)).r * 0.65 + texture(noise_tex, cu * 0.15 - vec2(TIME * 0.002, 0.0)).g * 0.35;
	cl = smoothstep(0.52, 0.78, cl) * smoothstep(0.02, 0.22, y) * (1.0 - 0.72 * night);
	col = mix(col, mix(low, vec3(1.0), 0.25) * mix(1.0, 0.35, night), cl * 0.5);
	// stars
	if (night > 0.01) {
		vec3 sp = d * 95.0;
		vec3 c = floor(sp);
		float h = hash(c);
		float st = step(0.984, h) * smoothstep(0.45, 0.05, length(fract(sp) - 0.5));
		st *= 0.55 + 0.45 * sin(TIME * (1.0 + h * 3.0) + h * 900.0);
		col += vec3(0.85, 0.9, 1.0) * st * night * smoothstep(0.02, 0.3, y) * (1.0 - cl) * 1.1;
	}
	// aurora ribbons
	if (aurora > 0.01 && d.y > 0.03) {
		vec3 acc = vec3(0.0);
		for (int i = 0; i < 14; i++) {
			float hgt = 0.75 + float(i) * 0.055;
			vec2 p = d.xz / (d.y + 0.12) * hgt;
			float n = texture(noise_tex, vec2(p.x * 0.09 + TIME * 0.004, p.y * 0.055 - TIME * 0.003)).r;
			float m = texture(noise_tex, vec2(p.x * 0.03 - TIME * 0.002, p.y * 0.02 + 0.4)).g;
			float band = smoothstep(0.075, 0.0, abs(n - 0.5)) * smoothstep(0.38, 0.62, m);
			float k = float(i) / 13.0;
			acc += band * mix(vec3(0.16, 0.95, 0.62), vec3(0.55, 0.32, 0.95), k) * (1.0 - k * 0.7);
		}
		col += acc * 0.16 * aurora * smoothstep(0.03, 0.28, d.y) * smoothstep(1.0, 0.55, d.y);
	}
	COLOR = col;
}
