#[compute]
#version 450
// First the small dark places (gaps.glsl). Then motion blur after McGuire et al.: whatever moves smears over what does not, never the other way round. Then the beams go on top.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D color_tex;
layout(set = 0, binding = 1) uniform sampler2D depth_tex;
layout(set = 0, binding = 2) uniform sampler2D vel_tex;
layout(set = 0, binding = 3) uniform sampler2D tile_tex;
layout(set = 0, binding = 4) uniform sampler2D shaft_tex;
layout(set = 0, binding = 7) uniform sampler2D veil_tex;
layout(set = 0, binding = 8) uniform sampler2D gap_tex;
layout(rgba16f, set = 0, binding = 5) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 6) uniform U { mat4 inv_proj; mat4 cam; mat4 prev_vp; vec4 sun_dir; vec4 sun_col; vec4 p; vec4 q; vec4 r; vec4 s; vec4 m; } u;
vec2 res = u.q.zw;
float lin(ivec2 p) { vec4 v = u.inv_proj * vec4(0.0, 0.0, max(texelFetch(depth_tex, p, 0).r, 1e-6), 1.0); return -v.z / v.w; }
vec2 vel(ivec2 p) {
	vec2 v = texelFetch(vel_tex, p, 0).rg;
	if (v.x < -0.99 && v.y < -0.99) { vec2 uv = (vec2(p) + 0.5) / res; vec4 w = u.inv_proj * vec4(uv * 2.0 - 1.0, max(texelFetch(depth_tex, p, 0).r, 1e-6), 1.0); vec4 c = u.prev_vp * (u.cam * vec4(w.xyz / w.w, 1.0)); v = c.xy / c.w * 0.5 + 0.5 - uv; }
	v *= res * u.q.x; float l = length(v); return l > 40.0 ? v * (40.0 / l) : v;
}
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); if (any(greaterThanEqual(px, ivec2(res)))) return;
	vec4 base = texelFetch(color_tex, px, 0); vec3 col = base.rgb; vec2 uv = (vec2(px) + 0.5) / res;
	float n = fract(52.9829189 * fract(dot(vec2(px), vec2(0.06711056, 0.00583715))));
	if (u.q.x > 0.001) {
		ivec2 ts = textureSize(tile_tex, 0); ivec2 tp = px / 16; vec2 m = vec2(0.0); float ml = 0.0;
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 v = texelFetch(tile_tex, clamp(tp + ivec2(x, y), ivec2(0), ts - 1), 0).rg * u.q.x; float l = dot(v, v); if (l > ml) { ml = l; m = v; } }
		ml = sqrt(ml); if (ml > 40.0) { m *= 40.0 / ml; ml = 40.0; }
		if (ml > 0.75) {
			vec2 v0 = vel(px); float l0 = max(length(v0), 0.5); float z0 = lin(px); float w = 1.0 / l0; vec3 acc = col * w; int N = int(u.q.y);
			for (int i = 0; i < N; i++) {
				float t = mix(-0.5, 0.5, (float(i) + n) / float(N)); ivec2 s = clamp(ivec2(vec2(px) + 0.5 + m * t), ivec2(0), ivec2(res) - 1);
				float zs = lin(s); float ls = max(length(vel(s)), 0.5); float dist = abs(t) * ml; float soft = 0.03 * min(z0, zs) + 0.02;
				float fg = clamp(1.0 - (zs - z0) / soft, 0.0, 1.0); float bg = clamp(1.0 - (z0 - zs) / soft, 0.0, 1.0);
				float a = fg * clamp(1.0 - dist / ls, 0.0, 1.0) + bg * clamp(1.0 - dist / l0, 0.0, 1.0) + (1.0 - smoothstep(0.95 * ls, 1.05 * ls, dist)) * (1.0 - smoothstep(0.95 * l0, 1.05 * l0, dist)) * 2.0;
				w += a; acc += texelFetch(color_tex, s, 0).rgb * a;
			}
			col = acc / w;
		}
	}
	float dark = uv.x < u.s.x ? u.r.w : u.r.z;
	if (dark > 0.001) { // smooth the half-size gaps over, without letting them bleed from one thing onto another
		float z0 = lin(px); vec2 o = 1.0 / vec2(textureSize(gap_tex, 0)); float a = 0.0; float w = 0.0001;
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec4 s = textureLod(gap_tex, uv + vec2(x, y) * o, 0.0); float k = max(0.0, 1.0 - abs(s.g - z0) / (0.02 + 0.03 * z0)); a += s.r * k; w += k; }
		float l = dot(col, vec3(0.3, 0.59, 0.11)); col *= mix(vec3(1.0), mix(vec3(0.30, 0.34, 0.52), vec3(1.0), a / w), dark * (1.0 - smoothstep(1.2, 3.0, l)) * step(0.001, w - 0.0001));
	}
	if (u.p.x + u.p.y + u.r.x + u.r.y > 0.001) { // a small depth-aware blur hides the quarter resolution
		vec4 v = u.inv_proj * vec4(uv * 2.0 - 1.0, max(texelFetch(depth_tex, px, 0).r, 1e-6), 1.0); float len = length(v.xyz / v.w); vec2 o = 1.0 / vec2(textureSize(shaft_tex, 0)); vec3 a = vec3(0.0); float w = 0.0; float th = 0.0;
		for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec4 s = textureLod(shaft_tex, uv + vec2(x, y) * o, 0.0); float k = 1.0 / (0.05 + abs(min(s.a, 80.0) - min(len, 80.0)) / max(1.0, min(len, 80.0))); a += s.rgb * k; th += textureLod(veil_tex, uv + vec2(x, y) * o, 0.0).r * k; w += k; }
		col = col * (th / w) + a / w;
	}
	imageStore(dest, px, vec4(col, base.a));
}
