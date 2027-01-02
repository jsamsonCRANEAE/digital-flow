#[compute]
#version 450
// The film. Light goes in on a scale of stops, and comes out as silver or dye: that is where contrast, colour and grain are made.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D color_tex;
layout(set = 0, binding = 1) uniform sampler2D halo_tex;
layout(rgba16f, set = 0, binding = 2) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 3) uniform U { mat4 inv_proj; vec4 a; vec4 b; vec4 c; vec4 d; vec4 e; vec4 f; vec4 g; vec4 h; vec4 i; vec4 j; vec4 k; } u;
// d: exposure, steep, toe, top    e: paper, darkest    f: cast in the shadows, grain    g: cast in the light, sat    h: how much of each colour, kind (1 black and white)    i: colour of the glow, how much    j: veil, seed, halation off
uint pcg(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
float rnd(inout uint s) { s = pcg(s); return float(s) / 4294967295.0; }
float bell(inout uint s) { return sqrt(-2.0 * log(max(rnd(s), 1e-6))) * cos(6.2831853 * rnd(s)); }
// Stops above or below a grey card in, how much light the print gives back out. In the middle a straight line; towards white (2.47 stops above grey) and
// towards black (7 below) it bends, more gently the softer the film is.
float bend(float y, float end, float soft) { float p = 3.0 / soft; return y / pow(1.0 + pow(y / end, p), 1.0 / p); }
float curve(float x) { float y = x * u.d.y; return 0.18 * exp2(y < 0.0 ? -bend(-y, 7.0, u.d.z) : bend(y, 2.474, u.d.w)); }
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = textureSize(color_tex, 0); if (any(greaterThanEqual(px, sz))) return; vec2 uv = (vec2(px) + 0.5) / vec2(sz);
	vec3 c = max(texelFetch(color_tex, px, 0).rgb, vec3(0.0)); vec3 back = textureLod(halo_tex, uv, 0.0).rgb; float bl = dot(back, vec3(0.34, 0.50, 0.16));
	c = mix(c, c + back * 0.6, u.j.x) + bl * u.i.rgb * u.i.w; c *= u.d.x;
	float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
	if (u.h.w > 0.5) c = vec3(dot(c, u.h.rgb));
	else {
		vec3 sat = mix(vec3(l), c, u.g.w); float m = max(c.r, max(c.g, c.b)); float n = min(c.r, min(c.g, c.b)); float pure = clamp((m - n) / max(m, 1e-4), 0.0, 1.0); vec3 lead = smoothstep(vec3(0.0), vec3(1.0), (c - n) / max(m - n, 1e-4));
		float gain = dot(lead / max(1e-4, lead.r + lead.g + lead.b), u.h.rgb); c = max(mix(sat, vec3(l) + (sat - vec3(l)) * gain, pure), vec3(0.0));
	}
	vec3 x = log2(max(c, vec3(1e-5)) / 0.18); float h = smoothstep(-4.0, 2.5, log2(max(l, 1e-5) / 0.18)); x += mix(u.f.rgb, u.g.rgb, h); x = max(x, vec3(-14.0));
	vec3 y = vec3(curve(x.r), curve(x.g), curve(x.b)); y = y * (1.0 - u.e.w) + u.e.w; vec3 D = -log(max(y, vec3(1e-4))) / 2.302585;
	uint s = uint(px.x) * 1973u + uint(px.y) * 9277u + uint(u.j.y) * 26699u; float one = bell(s); vec3 g = u.h.w > 0.5 ? vec3(one) : mix(vec3(one), vec3(bell(s), bell(s), bell(s)), 0.72);
	vec3 many = sqrt(clamp(D, 0.0, 1.6)) * (1.0 - smoothstep(vec3(1.6), vec3(3.0), D)); D += g * u.f.w * many;      // no silver, no grain
	imageStore(dest, px, vec4(clamp(pow(vec3(10.0), -D), 0.0, 1.0) * u.e.rgb, 1.0));
}
