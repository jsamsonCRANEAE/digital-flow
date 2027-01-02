#[compute]
#version 450
// How much every dot is out of focus, in dots, and the most of it in each square of sixteen. Less than nothing: in front of what is sharp.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D depth_tex;
layout(r16f, set = 0, binding = 1) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 2) uniform U { mat4 inv_proj; vec4 a; vec4 b; vec4 c; vec4 d; vec4 e; vec4 f; vec4 g; vec4 h; vec4 i; vec4 j; vec4 k; } u;
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = textureSize(depth_tex, 0); if (any(greaterThanEqual(px, sz))) return;
	float d = texelFetch(depth_tex, px, 0).r; vec4 v = u.inv_proj * vec4(0.0, 0.0, max(d, 1e-6), 1.0); float z = max(0.05, -v.z / v.w);
	float s = u.a.x; float c = (z - s) / z * u.a.y * 0.5;      // a.y: size of the disc in dots for something infinitely far away
	imageStore(dest, px, vec4(clamp(c, -u.a.z, u.a.z), 0.0, 0.0, 0.0));
}
