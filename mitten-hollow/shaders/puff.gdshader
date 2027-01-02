shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, shadows_disabled, depth_draw_never;
// Tiny pixel sprites: 0 powder, 1 clump, 2 heart, 3 sparkle, 4 smoke, 5 note, 6 ring, 7 firefly
varying flat float shape;
varying flat vec4 tint;
varying flat float seed;
global uniform vec4 g_ambient;
global uniform vec4 g_sun;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; float s = length(MODEL_MATRIX[0].xyz);
	POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(o, 1.0) + vec4(VERTEX.xy * s, 0.0, 0.0));
	shape = INSTANCE_CUSTOM.x; seed = INSTANCE_CUSTOM.y; tint = COLOR; tint.a *= smoothstep(0.5, 2.0, length(CAMERA_POSITION_WORLD - o));
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
void fragment() {
	float n = shape < 0.5 || (shape > 3.5 && shape < 4.5) ? 7.0 : (shape < 1.5 ? 4.0 : 9.0);
	vec2 c = floor(UV * n); vec2 p = (c + 0.5) / n * 2.0 - 1.0; float r = length(p); float h = hash(c); float a = 0.0;
	vec3 lit = tint.rgb; vec3 env = clamp(g_ambient.rgb * 0.75 + g_sun.rgb * 0.40, 0.0, 1.6);
	if (shape < 0.5 || (shape > 3.5 && shape < 4.5)) { a = step(r + (h - 0.5) * 0.5, 0.85) * (0.30 + 0.45 * (1.0 - r)); lit *= env; }
	else if (shape < 1.5) { a = step(r, 1.05); lit *= env * (0.88 - p.y * 0.18); }
	else if (shape < 2.5) { vec2 q = vec2(abs(p.x), -p.y); a = step(q.y, 0.62 - 0.30 * step(q.x, 0.15)) * step(q.x, 0.9) * step(q.x - q.y, 1.02) * step(q.x + q.y, 1.25); lit *= 1.0 + 0.35 * step(length(p - vec2(-0.45, -0.4)), 0.2); }
	else if (shape < 3.5) { a = step(abs(p.x) * abs(p.y), 0.02) * step(r, 1.05) + step(max(abs(p.x), abs(p.y)), 0.25); lit *= 2.2; }
	else if (shape < 5.5) { a = max(step(length((p - vec2(-0.18, 0.55)) * vec2(0.85, 1.1)), 0.36), max(step(abs(p.x - 0.15), 0.13) * step(-0.8, p.y) * step(p.y, 0.6), step(abs(p.y + 0.65), 0.15) * step(0.1, p.x) * step(p.x, 0.7))); }
	else if (shape < 6.5) { a = step(abs(r - 0.82), 0.14); }
	else { a = step(r, 0.36) + 0.30 * step(r, 0.95) * (1.0 - r); lit *= mix(1.0, 1.9, step(r, 0.36)); }
	ALBEDO = lit; ALPHA = clamp(a * tint.a, 0.0, 1.0);
}
