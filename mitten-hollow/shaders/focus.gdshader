shader_type canvas_item;
// Focus lines at the edge of the picture: a held wind-up, a fast sled. Quiet on purpose, and never over the middle.
global uniform float g_night;
uniform float amount = 0.0;
uniform float frame = 0.0;
uniform vec2 size = vec2(1280.0, 720.0);
float h1(float x) { return fract(sin(x * 91.7) * 43758.55); }
void fragment() {
	vec2 px = (floor(UV * size / 3.0) + 0.5) * 3.0; vec2 p = (px / size - 0.5) * 2.0; float a = atan(p.y * size.y / size.x, p.x) / 6.28318 + 0.5; float r = length(p * vec2(0.92, 1.0));
	float i = floor(a * 150.0); float h = h1(i + frame * 7.0); float f = abs(fract(a * 150.0) - 0.5) * 2.0;
	float start = mix(1.32, 0.86, amount) + 0.34 * h1(i * 3.1 + frame); float w = clamp((r - start) * 2.6, 0.0, 1.0) * (0.35 + 0.65 * h);
	COLOR = vec4(mix(vec3(0.13, 0.13, 0.34), vec3(0.82, 0.88, 1.0), g_night), step(0.52, h) * step(f, w) * 0.42 * smoothstep(0.0, 0.25, amount));
}
