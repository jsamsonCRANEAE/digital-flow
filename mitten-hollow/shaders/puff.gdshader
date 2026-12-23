shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// Tiny shapes: 0 powder, 1 clump, 2 heart, 3 sparkle, 4 smoke, 5 note, 6 ring
varying float shape;
varying vec4 tint;
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float s = length(MODEL_MATRIX[0].xyz);
	float a = INSTANCE_CUSTOM.y;
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * s;
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(o, 1.0) + vec4(q, 0.0, 0.0));
	shape = INSTANCE_CUSTOM.x;
	tint = COLOR;
	tint.a *= smoothstep(0.5, 2.0, length(CAMERA_POSITION_WORLD - o));
}
void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float a = 0.0;
	vec3 lit = tint.rgb;
	vec3 env = clamp(g_ambient.rgb * 0.75 + g_sun.rgb * 0.45, 0.0, 1.15);
	if (shape < 0.5) { a = smoothstep(1.0, 0.0, r); a *= a; lit *= env; }
	else if (shape < 1.5) { a = smoothstep(0.95, 0.78, r); lit *= env * (0.86 - p.y * 0.16); }
	else if (shape < 2.5) {
		vec2 q = vec2(abs(p.x), -p.y + 0.25) * 1.15;
		float h = pow(q.x, 2.0) + pow(q.y - sqrt(q.x) * 0.72, 2.0);
		a = smoothstep(0.62, 0.5, h);
	}
	else if (shape < 3.5) { float k = abs(p.x) * abs(p.y); a = smoothstep(0.05, 0.0, k) * smoothstep(1.0, 0.1, r); lit *= 1.4; }
	else if (shape < 4.5) { a = smoothstep(1.0, 0.1, r) * 0.6; lit *= env; }
	else if (shape < 5.5) {
		float head = smoothstep(0.34, 0.27, length((p - vec2(-0.18, 0.55)) * vec2(0.85, 1.1)));
		float stem = step(abs(p.x - 0.1), 0.065) * step(-0.75, p.y) * step(p.y, 0.55);
		float flag = step(abs(p.y + 0.62 - (p.x - 0.1) * 0.8), 0.14) * step(0.1, p.x) * step(p.x, 0.55);
		a = max(head, max(stem, flag));
	}
	else { a = smoothstep(0.12, 0.0, abs(r - 0.82)); }
	ALBEDO = lit;
	ALPHA = clamp(a * tint.a, 0.0, 1.0);
}
