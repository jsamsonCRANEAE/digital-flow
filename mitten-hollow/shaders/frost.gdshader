shader_type canvas_item;
// Snow on your lashes after a bonk, a soft vignette the rest of the time.
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float amount = 0.0;
uniform float seed = 0.0;
uniform float dim = 0.0;
void fragment() {
	vec2 px = 5.0 * SCREEN_PIXEL_SIZE; vec2 uv = (floor(UV / px) + 0.5) * px;
	vec2 p = (UV - 0.5) * 2.0; vec2 pp = (uv - 0.5) * 2.0;
	float edge = length(p * vec2(0.82, 0.92));
	float n = texture(noise_tex, uv * vec2(1.6, 0.9) + seed).r * 0.65 + texture(noise_tex, uv * vec2(5.0, 2.8) - seed).g * 0.35;
	float s = step(0.05, length(pp * vec2(0.82, 0.92)) * 0.62 + n * 0.75 - 1.10 + amount * 0.42) * smoothstep(0.0, 0.15, amount);
	float v = smoothstep(0.75, 1.55, edge) * 0.26;
	vec4 c = vec4(0.07, 0.09, 0.22, v);
	c = mix(c, vec4(0.05, 0.07, 0.17, 1.0), dim * 0.45);
	c = mix(c, vec4(0.93, 0.96, 1.0, 0.95), s);
	COLOR = c;
}
