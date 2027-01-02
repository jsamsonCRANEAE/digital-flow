#[compute]
#version 450
// The lens. Light from a point that is not in focus lands on the film as a picture of the hole it came through: round while the lens is wide open, with as
// many corners as the diaphragm has blades once it is stopped down, and cut off at the edge of the picture, where the barrel stands in the way.
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D color_tex;
layout(set = 0, binding = 1) uniform sampler2D blur_tex;
layout(set = 0, binding = 2) uniform sampler2D most_tex;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 4) uniform U { mat4 inv_proj; vec4 a; vec4 b; vec4 c; vec4 d; vec4 e; vec4 f; vec4 g; vec4 h; vec4 i; vec4 j; vec4 k; } u;
// a: focus, far disc, widest, samples    b: blades, round (1 wide open), rim, softness at the corner in dots    c: bend, fringe in dots, natural falloff (film half diagonal / focal length)^2, stops lost to the barrel
const float PI = 3.14159265; const float GOLD = 2.39996323;
float hole(float ang, float turn) { float n = u.b.x; if (n < 3.0) return 1.0; float s = PI / n; float p = cos(s) / cos(mod(ang + turn, 2.0 * s) - s); return mix(p, 1.0, u.b.y); }
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 isz = textureSize(color_tex, 0); if (any(greaterThanEqual(px, isz))) return; vec2 sz = vec2(isz);
	vec2 mid = sz * 0.5; float half_ = length(mid); vec2 o = (vec2(px) + 0.5 - mid) / half_; float r2 = dot(o, o); float r = sqrt(r2);
	vec2 at = mid + o * half_ * (1.0 - u.c.x * r2) / (1.0 + max(0.0, -u.c.x)); at = clamp(at, vec2(0.5), sz - 0.5);      // straight lines bend. For a barrel the view was drawn a little wider, so that there is something to pull in from outside
	float noise = fract(52.9829189 * fract(dot(vec2(px), vec2(0.06711056, 0.00583715)))) * 2.0 * PI;
	float edge = u.b.w * r2 * r; float most = max(texelFetch(most_tex, ivec2(at) / 16, 0).r, edge); float own = texelFetch(blur_tex, ivec2(at), 0).r; float mine = max(abs(own), max(edge, 0.5));
	vec2 split = o * u.c.y * r * 0.5; vec3 sum = vec3(0.0); vec3 w = vec3(0.0); float eye = u.c.w * 0.38;
	if (most < 0.75 && dot(split, split) < 0.04) { sum = textureLod(color_tex, at / sz, 0.0).rgb; w = vec3(1.0); }
	else {
		int N = int(mix(24.0, u.a.w, smoothstep(2.0, 30.0, most))); float reach = max(most, 0.8);
		for (int i = 0; i < N; i++) {
			float q = sqrt((float(i) + 0.5) / float(N)); float ang = float(i) * GOLD + noise; vec2 dir = vec2(cos(ang), sin(ang)); vec2 off = dir * q * reach; vec2 p = at + off; if (any(lessThan(p, vec2(0.0))) || any(greaterThanEqual(p, sz))) continue;
			float c = texelFetch(blur_tex, ivec2(p), 0).r; float cr = max(abs(c), max(edge, 0.5)); if (c > own && c > 0.0) cr = min(cr, max(mine, 0.5) * 1.02 + 0.5);      // what lies behind does not spill over what is sharp in front
			float d = q * reach; float h = cr * hole(ang, c < 0.0 ? PI : 0.0); float in_ = 1.0 - smoothstep(h - 0.6, h + 0.6, d);
			if (eye > 0.0 && cr > 2.0) in_ *= 1.0 - smoothstep(cr - 0.8, cr + 0.8, length(off + o * cr * eye * 1.6));      // the second circle: the rim of the barrel
			if (in_ <= 0.0) continue;
			float k = in_ / (cr * cr) * (1.0 + u.b.z * 1.6 * smoothstep(0.72, 0.96, d / max(h, 0.5)));
			vec2 uv = p / sz; vec3 v = vec3(textureLod(color_tex, uv + split / sz, 0.0).r, textureLod(color_tex, uv, 0.0).g, textureLod(color_tex, uv - split / sz, 0.0).b);
			if (any(isnan(v))) continue;
			sum += min(v, vec3(60.0)) * k; w += k;
		}
		// A sharp dot is smaller than the gaps between the samples, so none of them may have found it. What they did not cover is the dot itself: something blurred in front of it stays see-through at its edge.
		vec2 u0 = at / sz; vec3 here = min(vec3(textureLod(color_tex, u0 + split / sz, 0.0).r, textureLod(color_tex, u0, 0.0).g, textureLod(color_tex, u0 - split / sz, 0.0).b), vec3(60.0));
		float gap = max(float(N) / (reach * reach) - w.g, 0.0) * (1.0 - smoothstep(1.5, 5.0, mine)); sum += here * gap; w += gap;
		if (w.g < 1e-7) { sum = textureLod(color_tex, at / sz, 0.0).rgb; w = vec3(1.0); }
	}
	vec3 col = sum / w; float cos2 = 1.0 / (1.0 + u.c.z * r2); col *= cos2 * cos2 * exp2(-u.c.w * r2);
	imageStore(dest, px, vec4(col, 1.0));
}
