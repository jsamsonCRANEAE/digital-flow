#[compute]
#version 450
// Ambient occlusion for the small places: between two cubes, under a hat, where a boot meets the snow. The rays (25 cm cells) already
// darken the big corners; this looks at the picture's own depth, a hand's width around each point. Half resolution.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D depth_tex;
layout(rgba16f, set = 0, binding = 1) uniform restrict writeonly image2D dest;       // r = open (1) to closed (0), g = distance
layout(std140, set = 0, binding = 2) uniform U { mat4 inv_proj; mat4 cam; mat4 prev_vp; vec4 sun_dir; vec4 sun_col; vec4 p; vec4 q; vec4 r; vec4 s; vec4 m; } u;
const float REACH = 0.17;
ivec2 full;
vec3 at(ivec2 p) { p = clamp(p, ivec2(0), full - 1); vec2 uv = (vec2(p) + 0.5) / vec2(full); vec4 v = u.inv_proj * vec4(uv * 2.0 - 1.0, max(texelFetch(depth_tex, p, 0).r, 1e-6), 1.0); return v.xyz / v.w; }
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = imageSize(dest); if (any(greaterThanEqual(px, sz))) return;
	full = textureSize(depth_tex, 0); ivec2 c = px * 2; vec3 P = at(c); float z = -P.z; float o = 0.0;
	float px_m = float(full.y) * 0.5 / (abs(u.inv_proj[1][1]) * z); float rad = REACH * px_m;      // how many pixels a hand's width is
	if (rad > 2.0 && z < 40.0) {
		rad = min(rad, 60.0); vec3 l = at(c - ivec2(1, 0)); vec3 r = at(c + ivec2(1, 0)); vec3 t = at(c - ivec2(0, 1)); vec3 d = at(c + ivec2(0, 1));
		vec3 dx = abs(l.z - P.z) < abs(r.z - P.z) ? P - l : r - P; vec3 dy = abs(t.z - P.z) < abs(d.z - P.z) ? P - t : d - P; vec3 N = normalize(cross(dx, dy)); if (dot(N, P) > 0.0) N = -N;
		float a0 = 6.2832 * fract(52.9829189 * fract(dot(vec2(px), vec2(0.06711056, 0.00583715))));
		for (int i = 0; i < 10; i++) {
			float k = (float(i) + 0.5) / 10.0; float a = a0 + float(i) * 2.39996; vec3 v = at(c + ivec2(round(vec2(cos(a), sin(a)) * rad * sqrt(k)))) - P;
			float d2 = dot(v, v); float up = dot(v, N) - 0.006 - 0.0015 * z; o += max(up, 0.0) / sqrt(d2 + 1e-5) * clamp(1.0 - d2 / (REACH * REACH * 2.2), 0.0, 1.0);
		}
		o = clamp(o / 10.0 * 2.6, 0.0, 1.0) * smoothstep(2.0, 6.0, rad);
	}
	imageStore(dest, px, vec4(1.0 - o, z, 0.0, 0.0));
}
