shader_type spatial;
// The beam of a lighthouse: light in the haze, strongest near the lamp and along its middle, and gone when the lens looks straight into it.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform float strong = 0.0;
varying vec3 n_;
void vertex() { n_ = normalize(vec3(VERTEX.x, VERTEX.y / 0.7, 0.0)); }
void fragment() {
	vec3 n = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n_, 0.0)).xyz); float edge = pow(abs(dot(n, normalize(VIEW))), 1.5); float l = UV.y;
	float a = strong * edge * (pow(1.0 - l, 1.8) * 0.34 + 0.02) * smoothstep(0.0, 0.02, l) * smoothstep(1.0, 0.7, l) * smoothstep(1.0, 9.0, length(VERTEX)); ALBEDO = vec3(1.0, 0.90, 0.66); ALPHA = a;
}
