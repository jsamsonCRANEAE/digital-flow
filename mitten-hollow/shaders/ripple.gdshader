shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// Rings on the water, in little squares. INSTANCE_CUSTOM: how far along (0 to 1), how strong, how many squares across.
global uniform vec4 g_ambient; global uniform vec4 g_sun;
varying flat vec4 d;
void vertex() { d = INSTANCE_CUSTOM; }
void fragment() {
	vec2 p = (floor(UV * d.z) + 0.5) / d.z * 2.0 - 1.0; float r = length(p); float w = 1.6 / d.z + 0.03; float a = step(abs(r - d.x), w) + 0.45 * step(abs(r - d.x * 0.55), w);
	ALBEDO = vec3(0.74, 0.88, 0.95) * clamp(g_ambient.rgb * 0.8 + g_sun.rgb * 0.35, 0.0, 1.4); ALPHA = clamp(a, 0.0, 1.0) * d.y * (1.0 - d.x) * step(r, 1.0);
}
