#[compute]
#version 450
// The widest blur that can reach into each square of sixteen dots: looks as far round as the widest disc is.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D blur_tex;
layout(r16f, set = 0, binding = 1) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 2) uniform U { mat4 inv_proj; vec4 a; vec4 b; vec4 c; vec4 d; vec4 e; vec4 f; vec4 g; vec4 h; vec4 i; vec4 j; vec4 k; } u;
void main() {
	ivec2 t = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = textureSize(blur_tex, 0); int far = int(ceil(u.a.z / 16.0)) + 1; float m = 0.0;
	for (int y = -far; y <= far; y++) for (int x = -far; x <= far; x++) for (int k = 0; k < 4; k++) {
		ivec2 p = clamp((t + ivec2(x, y)) * 16 + ivec2(4 + 8 * (k & 1), 4 + 8 * (k >> 1)), ivec2(0), sz - 1); float c = abs(texelFetch(blur_tex, p, 0).r);
		if (c + 24.0 > 16.0 * length(vec2(x, y))) m = max(m, c);
	}
	imageStore(dest, t, vec4(m, 0.0, 0.0, 0.0));
}
