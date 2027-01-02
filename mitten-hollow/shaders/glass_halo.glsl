#[compute]
#version 450
// Light that does not stay where it landed: through the film, off the back of the camera, and into the film again from behind. Quarter size, one direction at a time.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D from_tex;
layout(rgba16f, set = 0, binding = 1) uniform restrict writeonly image2D dest;
layout(push_constant, std430) uniform P { vec4 p; } q;      // direction, reach in dots, exposure: the first time only what is bright on this film counts
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = imageSize(dest); if (any(greaterThanEqual(px, sz))) return; vec2 uv = (vec2(px) + 0.5) / vec2(sz); vec2 st = q.p.xy / vec2(sz); vec3 a = vec3(0.0); float w = 0.0;
	int n = 16; for (int i = -n; i <= n; i++) { float t = float(i) / float(n); float k = exp(-5.0 * abs(t)); vec3 c = textureLod(from_tex, uv + st * t * q.p.z, 0.0).rgb; if (q.p.w > 0.0) { c = min(c, vec3(24.0)); float l = max(c.r, max(c.g, c.b)) * q.p.w; c *= smoothstep(1.1, 2.6, l); } a += c * k; w += k; }
	imageStore(dest, px, vec4(a / w, 1.0));
}
