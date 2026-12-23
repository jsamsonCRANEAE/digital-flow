shader_type spatial;
// A star of ink where a snowball lands. Drawn in chunky pixels and in steps, like three quick drawings.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform float age = 1.0;
uniform float seed = 0.0;
uniform vec3 tone : source_color = vec3(1.0);
float h1(float x) { return fract(sin(x * 91.7 + seed * 13.1) * 43758.55); }
void vertex() { MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * length(MODEL_MATRIX[0].xyz), INV_VIEW_MATRIX[1] * length(MODEL_MATRIX[1].xyz), INV_VIEW_MATRIX[2], MODEL_MATRIX[3]); }
void fragment() {
	vec2 p = (floor(UV * 48.0) + 0.5) / 24.0 - 1.0; float a = atan(p.y, p.x) / 6.28318 + 0.5; float r = length(p); float t = floor(age * 5.0) / 5.0;
	float n = 13.0; float i = floor(a * n); float f = abs(fract(a * n) - 0.5) * 2.0; float reach = mix(0.45, 1.0, sqrt(t)) * (0.62 + 0.38 * h1(i)); float hole = t * t * 0.95;
	float spike = reach * mix(1.0, 0.42, f); float body = step(r, spike) * step(hole * spike, r); float edge = step(spike - 0.09, r) + step(r, hole * spike + 0.05) * step(0.01, hole);
	ALBEDO = mix(mix(vec3(1.0), tone, step(0.55, r / max(spike, 0.01)) * 0.75), vec3(0.05, 0.045, 0.14), min(edge, 1.0)); ALPHA = body * step(age, 0.999) * 0.94;
}
