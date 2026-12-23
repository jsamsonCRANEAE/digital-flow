shader_type spatial;
// Speed lines behind a snowball in a fight: three dashed strokes that thin out towards the tail.
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
global uniform vec4 g_ink;
global uniform float g_night;
void fragment() {
	float row = floor(UV.y * 9.0); float x = floor(UV.x * 26.0) / 26.0; float on = step(mod(row, 4.0), 0.5); float id = floor(row / 4.0);
	float gap = step(0.22, fract(x * (2.0 + id) + id * 0.37 + g_ink.z * 0.29)); float len = 0.62 + 0.36 * step(0.5, id) * step(id, 1.5);
	ALBEDO = mix(vec3(0.16, 0.17, 0.42), vec3(0.75, 0.82, 1.0), g_night); ALPHA = on * gap * step(x, len) * (1.0 - x) * 0.75 * clamp(g_ink.y, 0.0, 1.0);
}
