shader_type canvas_item;
// What you see when you look into each kind of camera. The picture underneath is the game; this bends it the way the real thing does.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec2 size = vec2(100.0); uniform vec4 box = vec4(0.0, 0.0, 1.0, 1.0);   // all in dots of this view
uniform int kind = 0;             // 0 plain window, 1 bright lines and a second picture, 2 split picture, 3 ground glass from above, 4 split picture low in a square
uniform float miss = 0.0;         // how far the two pictures are apart: nothing when it is sharp
uniform float blink = 0.0; uniform float raise = 1.0;
vec3 look(vec2 to, vec2 from, vec2 uv, vec2 k) { return texture(screen, uv + (to - from) * k).rgb; }
void fragment() {
	vec2 p = UV * size; vec2 k = vec2(dFdx(SCREEN_UV.x) / dFdx(p.x), dFdy(SCREEN_UV.y) / dFdy(p.y)); vec2 mid = box.xy + box.zw * 0.5; float h = box.w; vec3 c; vec2 q = p;
	if (kind == 3) q.x = 2.0 * mid.x - p.x;
	c = look(q, p, SCREEN_UV, k); vec2 d = abs(p - mid) - box.zw * 0.5; float out_ = max(d.x, d.y); vec2 o = p - mid;
	if (kind == 1) {
		vec2 a = abs(o) / (box.zw * 0.5); bool line = out_ > -h * 0.008 && out_ < 0.0; bool gap = (a.x < 0.16 && a.y > 0.9) || (a.y < 0.16 && a.x > 0.9); if (line && !gap) c = mix(c, vec3(1.0, 0.97, 0.86), 0.9);
		vec2 m = vec2(0.075, 0.052) * h; if (abs(o.x) < m.x && abs(o.y) < m.y) { vec3 two = look(p + vec2(miss, 0.0), p, SCREEN_UV, k); c = mix(c * vec3(0.92, 0.96, 1.0), two * vec3(1.16, 1.06, 0.78), 0.52) * 1.06; }
		c *= mix(1.0, 0.80, smoothstep(0.35, 0.75, length(o / size)));
	} else if (kind == 2 || kind == 4) {
		vec2 at = kind == 4 ? vec2(0.0, 0.22 * h) : vec2(0.0); vec2 r = o - at; float l = length(r) / h; float ring = kind == 4 ? 0.085 : 0.068;
		if (l < ring) c = look(p + vec2(r.y < 0.0 ? miss : -miss, 0.0) * 0.5, p, SCREEN_UV, k); else if (kind == 2 && l < 0.118) { vec2 g = fract(r / (h * 0.011)) - 0.5; c = look(p + sign(g) * min(abs(miss) * 0.45, h * 0.02), p, SCREEN_UV, k); }
		if (abs(l - ring) < 0.0016 || (kind == 2 && abs(l - 0.118) < 0.0010)) c *= 0.55; if (l < ring && abs(r.y) < h * 0.0011) c *= 0.6;
		if (out_ > 0.0) c = vec3(0.012, 0.011, 0.014);
	} else if (kind == 3) {
		vec2 g = abs(fract((o / box.zw + 0.5) * 3.0) - 0.5); if ((g.x > 0.4965 || g.y > 0.4965) && out_ < 0.0) c *= 0.72; c *= mix(1.06, 0.66, smoothstep(0.25, 0.72, length(o / box.zw)));
		if (out_ > 0.0) c = mix(vec3(0.05, 0.048, 0.055), vec3(0.016), smoothstep(0.0, h * 0.10, out_));
	} else { float e = smoothstep(-h * 0.012, h * 0.006, out_); c = mix(c * mix(1.0, 0.86, smoothstep(0.3, 0.7, length(o / box.zw))), vec3(0.018, 0.016, 0.018), e); }
	c *= 1.0 - blink; COLOR = vec4(c, clamp(raise, 0.0, 1.0));
}
