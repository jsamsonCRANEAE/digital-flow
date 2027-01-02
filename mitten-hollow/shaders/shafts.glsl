#[compute]
#version 450
// Sunbeams, lamp haze and drifting snow mist, at quarter resolution. Each step along the eye ray asks the voxel grid: can you see the sun?
layout(local_size_x = 8, local_size_y = 8) in;
layout(set = 0, binding = 0) uniform sampler2D depth_tex;
layout(set = 0, binding = 1) uniform sampler3D vox;
layout(set = 0, binding = 2) uniform sampler2D lamps;
layout(rgba16f, set = 0, binding = 3) uniform restrict writeonly image2D dest;
layout(std140, set = 0, binding = 4) uniform U { mat4 inv_proj; mat4 cam; mat4 prev_vp; vec4 sun_dir; vec4 sun_col; vec4 p; vec4 q; vec4 r; vec4 s; vec4 m; vec4 w; } u; // p: beams, haze, lamp count, steps   q: shutter, samples, w, h
// r: mist and gaps, right and left of the line   s: the line, time, wind   m: the colour of the mist
layout(r16f, set = 0, binding = 5) uniform restrict writeonly image2D veil;   // how much of what lies behind still comes through
layout(set = 0, binding = 6) uniform sampler2D noise_tex;
layout(set = 0, binding = 8) uniform sampler3D vox3;      // the other place, if there is one: w is the corner of its grid and the size of a cell
layout(set = 0, binding = 7) uniform sampler3D vox2;      // the mountain, in a box that leans with the slope (sun_col.w): see rt_trace2
bool away(vec3 p) { return p.z > 1000.0; }
float above(vec3 p) { return p.y - max(0.0, u.sun_col.w * (-50.0 - p.z)) * step(p.z, -58.0); }
const vec3 VO = vec3(-64.0, -4.0, -70.0); const float VS = 0.25;
bool blocked2(vec3 ro, vec3 rd) {
	vec3 p = vec3(ro.x + 8.0, ro.y + u.sun_col.w * (ro.z + 50.0) + 10.0, ro.z + 504.0) * 2.0; vec3 d = vec3(rd.x, rd.y + u.sun_col.w * rd.z, rd.z); d = mix(d, vec3(1e-5), lessThan(abs(d), vec3(1e-5)));
	vec3 inv = 1.0 / d; vec3 up = step(vec3(0.0), d); float t = 0.0;
	for (int i = 0; i < 30; i++) {
		vec3 c = floor(p + d * t); if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, vec3(192.0, 64.0, 896.0)))) return false;
		vec2 s = texelFetch(vox2, ivec3(c), 0).rg * 255.0; if (s.r > 0.5) return true;
		float r = max(1.0, floor(s.g + 0.5)); vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv; t = max(t, min(e.x, min(e.y, e.z))) + 0.0015;
	}
	return false;
}
bool blocked3(vec3 ro, vec3 rd) {
	rd = mix(rd, vec3(1e-5), lessThan(abs(rd), vec3(1e-5))); vec3 size = vec3(textureSize(vox3, 0));
	vec3 p = (ro - u.w.xyz) / u.w.w; vec3 inv = 1.0 / rd; vec3 up = step(vec3(0.0), rd); float t = 0.0;
	for (int i = 0; i < 36; i++) {
		vec3 c = floor(p + rd * t); if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, size))) return false;
		vec2 s = texelFetch(vox3, ivec3(c), 0).rg * 255.0; if (s.r > 0.5) return true;
		float r = max(1.0, floor(s.g + 0.5)); vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv; t = max(t, min(e.x, min(e.y, e.z))) + 0.0015;
	}
	return false;
}
bool blocked(vec3 ro, vec3 rd) {
	if (ro.z < -70.0) return blocked2(ro, rd);
	if (away(ro)) return blocked3(ro, rd);
	rd = mix(rd, vec3(1e-5), lessThan(abs(rd), vec3(1e-5)));
	vec3 p = (ro - VO) / VS; vec3 inv = 1.0 / rd; vec3 up = step(vec3(0.0), rd); float t = 0.0;
	for (int i = 0; i < 36; i++) {
		vec3 c = floor(p + rd * t);
		if (any(lessThan(c, vec3(0.0))) || any(greaterThanEqual(c, vec3(512.0, 128.0, 512.0)))) return false;
		vec2 s = texelFetch(vox, ivec3(c), 0).rg * 255.0; if (s.r > 0.5) return true;
		float r = max(1.0, floor(s.g + 0.5)); vec3 e = (c + mix(vec3(1.0 - r), vec3(r), up) - p) * inv; t = max(t, min(e.x, min(e.y, e.z))) + 0.0015;
	}
	return false;
}
// Mist lies low: thickest over the pond, thinning with height, and moving with the wind in slow folds.
float mist(vec3 p) {
	float low = exp(-max(above(p) + 0.5, 0.0) * 0.62); if (low < 0.02) return 0.0; vec2 w = vec2(u.s.y * (0.35 + u.s.z * 1.4), u.s.y * 0.12);
	float a = textureLod(noise_tex, (p.xz - w) * 0.021 + vec2(0.0, p.y * 0.05), 0.0).r; float b = textureLod(noise_tex, (p.xz - w * 1.7) * 0.074 + p.y * 0.09, 0.0).g;
	return low * smoothstep(0.34, 0.86, a * 0.68 + b * 0.32) * 2.4;
}
void main() {
	ivec2 px = ivec2(gl_GlobalInvocationID.xy); ivec2 sz = imageSize(dest); if (any(greaterThanEqual(px, sz))) return;
	vec2 uv = (vec2(px) + 0.5) / vec2(sz); float d = textureLod(depth_tex, uv, 0.0).r;
	vec4 v = u.inv_proj * vec4(uv * 2.0 - 1.0, max(d, 1e-6), 1.0); v.xyz /= v.w; float len = length(v.xyz);
	vec3 rd = mat3(u.cam) * (v.xyz / len); vec3 ro = u.cam[3].xyz; float far = min(len, 60.0); vec3 acc = vec3(0.0); float through = 1.0; float thick = uv.x < u.s.x ? u.r.y : u.r.x;
	if (u.p.x > 0.001 || thick > 0.001) {
		float j = fract(52.9829189 * fract(dot(vec2(px), vec2(0.06711056, 0.00583715)))); int n = int(u.p.w); float vis = 0.0; float prev = 0.0;
		float mu = dot(rd, u.sun_dir.xyz); float g = 0.72; float hg = (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5) * 0.08;
		for (int i = 0; i < n; i++) {
			float a = (float(i) + j) / float(n); float t = far * a * a * 0.6 + far * a * 0.4; vec3 p = ro + rd * t;   // closer steps near the eye
			float dens = exp(-max(above(p) - 1.0, 0.0) * 0.16); float lit = blocked(p, u.sun_dir.xyz) ? 0.0 : 1.0; vis += lit * dens * (t - prev);
			if (thick > 0.001) { float k = 1.0 - exp(-mist(p) * thick * 0.085 * (t - prev)); acc += through * k * (u.m.rgb + u.sun_col.rgb * lit * (0.07 + min(hg, 0.7) * 0.40)); through *= 1.0 - k; }
			prev = t;
		}
		acc += u.sun_col.rgb * vis * (min(hg, 0.45) + 0.012) * u.p.x * 0.014;
	}
	for (int i = int(u.sun_dir.w); i < int(u.p.z); i++) { // light a lamp pours into the air along this ray, solved exactly
		vec4 L = texelFetch(lamps, ivec2(i, 0), 0); vec3 o = L.xyz - ro; float b = dot(o, rd); float h = sqrt(max(dot(o, o) - b * b, 0.006)); if (h > 5.0) continue;
		acc += texelFetch(lamps, ivec2(i, 1), 0).rgb * (atan((far - b) / h) + atan(b / h)) / h * smoothstep(5.0, 0.5, h) * u.p.y;
	}
	imageStore(dest, px, vec4(acc, len)); imageStore(veil, px, vec4(through));
}
