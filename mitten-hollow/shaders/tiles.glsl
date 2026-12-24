#[compute]
#version 450
// The fastest movement in each 16 px tile, with the camera's own motion filled in where nothing was drawn (the sky).
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D vel_tex;
layout(set = 0, binding = 1) uniform sampler2D depth_tex;
layout(rgba16f, set = 0, binding = 2) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 3) uniform U { mat4 inv_proj; mat4 cam; mat4 prev_vp; vec4 sun_dir; vec4 sun_col; vec4 p; vec4 q; vec4 r; vec4 s; vec4 m; } u;
void main() {
	ivec2 t = ivec2(gl_GlobalInvocationID.xy); if (any(greaterThanEqual(t, imageSize(dest)))) return;
	vec2 res = u.q.zw; vec2 best = vec2(0.0); float bl = 0.0;
	for (int y = 0; y < 16; y += 2) for (int x = 0; x < 16; x += 2) {
		ivec2 p = min(t * 16 + ivec2(x + (y >> 1 & 1), y), ivec2(res) - 1); vec2 v = texelFetch(vel_tex, p, 0).rg;
		if (v.x < -0.99 && v.y < -0.99) { vec2 uv = (vec2(p) + 0.5) / res; vec4 w = u.inv_proj * vec4(uv * 2.0 - 1.0, max(texelFetch(depth_tex, p, 0).r, 1e-6), 1.0); vec4 c = u.prev_vp * (u.cam * vec4(w.xyz / w.w, 1.0)); v = c.xy / c.w * 0.5 + 0.5 - uv; }
		v *= res; float l = dot(v, v); if (l > bl) { bl = l; best = v; }
	}
	imageStore(dest, t, vec4(best, 0.0, 0.0));
}
