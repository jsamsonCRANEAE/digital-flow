import { MAT_TEXELS, PAGE, WIDE } from './gather';

/** The path tracer itself. Each pass follows one more ray per pixel from the eye, bounce by bounce, and folds it into the average so far. */
export const VERT = /* glsl */ `out vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
export const trace = (stack: number) => /* glsl */ `
precision highp float; precision highp int; precision highp sampler2DArray; precision highp samplerCube;
layout(location = 0) out vec4 outC; layout(location = 1) out vec4 outA; layout(location = 2) out vec4 outN;
uniform sampler2D tNodes, tPos, tNuv, tMat, tLamp, tChart, tBeam, prevC, prevA, prevN; uniform sampler2DArray tPic; uniform samplerCube tEnv;
uniform mat4 camW, invP; uniform vec2 size; uniform int pass, lampN, bounces; uniform float lampSum, envGain, glow, keyCos, fogNear, fogFar, pLamp, pSky, still; uniform vec3 keyDir, keyE, bg;
#define PI 3.14159265359
#define STACK ${stack}
#define F1(t, i) texelFetch(t, ivec2((i) & ${WIDE - 1}, (i) >> ${Math.log2(WIDE)}), 0)
#define MT(m, k) texelFetch(tMat, ivec2(k, m), 0)

/* ---- numbers: scrambled Sobol points, so noise falls faster than with plain random numbers (Burley 2020) */
uint seed, dimn, idx;
uint mixu(uint x){ x ^= x >> 16; x *= 0x21f0aaadu; x ^= x >> 15; x *= 0xd35a2d97u; x ^= x >> 15; return x; }
uint rev(uint x){ x = ((x >> 1) & 0x55555555u) | ((x & 0x55555555u) << 1); x = ((x >> 2) & 0x33333333u) | ((x & 0x33333333u) << 2); x = ((x >> 4) & 0x0f0f0f0fu) | ((x & 0x0f0f0f0fu) << 4); x = ((x >> 8) & 0x00ff00ffu) | ((x & 0x00ff00ffu) << 8); return (x >> 16) | (x << 16); }
uint lk(uint x, uint s){ x += s; x ^= x * 0x6c50b47cu; x ^= x * 0xb82f1e52u; x ^= x * 0xc7afe638u; x ^= x * 0x8d22f6e6u; return x; }
uint owen(uint x, uint s){ return rev(lk(rev(x), s)); }
vec2 rnd(){ uint s = mixu(seed + 0x9e3779b9u * (++dimn)), i = owen(idx, s), y = 0u, v = 1u << 31; for (uint q = i; q != 0u; q >>= 1u, v ^= v >> 1u) if ((q & 1u) != 0u) y ^= v; return vec2(owen(rev(i), mixu(s + 1u)) >> 8, owen(y, mixu(s + 2u)) >> 8) / 16777216.; }

/* ---- pictures and surfaces */
vec3 unoct(vec2 e){ vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); float t = max(-n.z, 0.); n.x += n.x >= 0. ? -t : t; n.y += n.y >= 0. ? -t : t; return normalize(n); }
vec4 pic(vec4 r, vec4 k, float page, vec2 uv){ uv = uv * k.xy + k.zw; vec2 f = k.xy == vec2(1.) ? clamp(uv, 0., 1.) : fract(uv), p = clamp(vec2(r.x + f.x * r.z, r.y + (1. - f.y) * r.w), r.xy + .5, r.xy + r.zw - .5); return textureLod(tPic, vec3(p / ${PAGE}., page), 0.); }
vec3 lin(vec3 c){ return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
/* How much of a see-through surface is really there. */
float cover(int m, vec4 q2, vec2 uv){ float pg = mod(MT(m, 3).w, 256.); vec4 r = MT(m, 4); return pg > 0. ? q2.z * pic(r, MT(m, 5), pg - 1., uv).a : q2.z; }

/* ---- rays */
struct Hit { float t; vec2 b; int tri, m; float side; };
bool slab(vec3 o, vec3 i, vec3 lo, vec3 hi, float tm, out float t){ vec3 a = (lo - o) * i, b = (hi - o) * i, n = min(a, b), x = max(a, b); t = max(max(n.x, n.y), max(n.z, 0.)); return t <= min(min(x.x, x.y), min(x.z, tm)); }
/* Nearest hit, or, for shadow rays, how much light gets through. */
bool shoot(vec3 o, vec3 d, float far, bool shadow, out Hit h, inout float through){
  d = mix(d, vec3(1e-9), lessThan(abs(d), vec3(1e-9))); vec3 inv = 1. / d; int st[STACK]; int sp = 0; st[0] = 0; h.t = far; h.tri = -1; h.m = 0; h.b = vec2(0.); h.side = 1.; float t;
  while (sp >= 0) {
    int n = st[sp--]; vec4 lo = F1(tNodes, n * 2), hi = F1(tNodes, n * 2 + 1); if (!slab(o, inv, lo.xyz, hi.xyz, h.t, t)) continue;
    if (lo.w >= 0.) { int l = n + 1, r = n + int(hi.w); bool f = d[int(lo.w)] >= 0.; if (sp + 2 < STACK) { st[++sp] = f ? r : l; st[++sp] = f ? l : r; } continue; }
    int k = int(hi.w), e = k - int(lo.w);
    for (; k < e; k++) {
      vec4 A = F1(tPos, k * 3); vec3 e1 = F1(tPos, k * 3 + 1).xyz - A.xyz, e2 = F1(tPos, k * 3 + 2).xyz - A.xyz, p = cross(d, e2); float det = dot(e1, p); if (abs(det) < 1e-14) continue; float q = 1. / det; vec3 s = o - A.xyz; float u = dot(s, p) * q; if (u < 0. || u > 1.) continue; vec3 c = cross(s, e1); float v = dot(d, c) * q; if (v < 0. || u + v > 1.) continue; float w = dot(e2, c) * q; if (w <= 0. || w >= h.t) continue;
      if (shadow) { int m = int(A.w); vec4 q2 = MT(m, 2); if (q2.w < .5 || q2.w > 2.5) { through = 0.; return true; } if (q2.w > 1.5) through *= .92; else { vec2 a = F1(tNuv, k * 3).zw, b = F1(tNuv, k * 3 + 1).zw, g = F1(tNuv, k * 3 + 2).zw; through *= 1. - cover(m, q2, a * (1. - u - v) + b * u + g * v); } if (through < .02) { through = 0.; return true; } }
      else { h.t = w; h.b = vec2(u, v); h.tri = k; h.m = int(A.w); h.side = sign(det); }
    }
  }
  return h.tri >= 0;
}

/* ---- light on a surface: diffuse, GGX gloss and an optional clear coat, in the surface's own frame (z is up) */
struct Surf { vec3 col; float rough, metal, coat, coatR, spec; };
float ggxD(float z, float a){ float q = z * z * (a * a - 1.) + 1.; return a * a / (PI * q * q); }
float ggxL(float z, float a){ return (-1. + sqrt(1. + a * a * (1. / (z * z) - 1.))) * .5; }
float fifth(float x){ x = clamp(1. - x, 0., 1.); float y = x * x; return y * y * x; }
vec3 gloss(vec3 o, vec3 i, vec3 h, float a, vec3 F){ return F * ggxD(h.z, a) / (4. * o.z * i.z * (1. + ggxL(o.z, a) + ggxL(i.z, a))); }
float glossP(vec3 o, vec3 h, float a){ return ggxD(h.z, a) / ((1. + ggxL(o.z, a)) * 4. * o.z); }
vec3 facet(vec3 o, float a, vec2 u){ vec3 w = normalize(vec3(a * o.xy, o.z)); float f = 2. * PI * u.x, z = (1. - u.y) * (1. + w.z) - w.z, s = sqrt(clamp(1. - z * z, 0., 1.)); vec3 h = vec3(s * cos(f), s * sin(f), z) + w; return normalize(vec3(a * h.xy, max(h.z, 1e-6))); }
vec3 lobes(Surf s, float oz){ float c = s.coat * mix(.04, 1., fifth(oz)); vec3 F0 = mix(vec3(.04 * s.spec), s.col, s.metal), F = F0 + (1. - F0) * fifth(oz) * (s.metal + (1. - s.metal) * s.spec); float g = (1. - c) * max(F.r, max(F.g, F.b)), d = (1. - c) * (1. - s.metal) * max(s.col.r, max(s.col.g, s.col.b)); vec3 p = vec3(c, g, d); if (s.coat > 0.) p.x = max(p.x, .1); if (g > 0.) p.y = max(p.y, .1); return p / max(p.x + p.y + p.z, 1e-6); }
/* Returns reflected share times cosine; pdf is the chance the sampler would have picked this way. */
vec3 bsdf(Surf s, vec3 o, vec3 i, vec3 p, out float pdf){
  pdf = 0.; if (i.z <= 0. || o.z <= 0.) return vec3(0.); vec3 h = normalize(o + i); float v = dot(o, h), a = s.rough * s.rough, f5 = fifth(v), fc = 0.; vec3 r = vec3(0.);
  vec3 F0 = mix(vec3(.04 * s.spec), s.col, s.metal), F = F0 + (1. - F0) * f5 * (s.metal + (1. - s.metal) * s.spec); r += gloss(o, i, h, a, F) + (1. - F) * (1. - s.metal) * s.col / PI; pdf = p.y * glossP(o, h, a) + p.z * i.z / PI;
  if (s.coat > 0.) { float b = s.coatR * s.coatR; fc = s.coat * mix(.04, 1., f5); r = r * (1. - fc) + gloss(o, i, h, b, vec3(fc)); pdf += p.x * glossP(o, h, b); } return r * i.z;
}
void basis(vec3 n, out vec3 t, out vec3 b){ float s = n.z >= 0. ? 1. : -1., a = -1. / (s + n.z), c = n.x * n.y * a; t = vec3(1. + s * n.x * n.x * a, s * c, -s * n.x); b = vec3(c, s + n.y * n.y * a, -n.y); }
float bal(float a, float b){ a *= a; b *= b; return a / max(a + b, 1e-20); }
/* The surroundings cut into equal-area cells, with the chance of picking each: bright windows and ceiling lights get most of the shadow rays. */
#define CX 64
#define CY 32
float skyP(vec3 d){ int x = int(floor((atan(d.z, d.x) / (2. * PI) + .5) * float(CX))) % CX, y = clamp(int((d.y * .5 + .5) * float(CY)), 0, CY - 1); return texelFetch(tChart, ivec2(x, y), 0).y * float(CX * CY) / (4. * PI); }
vec3 skyD(vec2 u, out float p){ int lo = 0, hi = CX * CY - 1; for (int i = 0; i < 12 && lo < hi; i++) { int m = (lo + hi) >> 1; if (texelFetch(tChart, ivec2(m % CX, m / CX), 0).x < u.x) lo = m + 1; else hi = m; } vec4 c = texelFetch(tChart, ivec2(lo % CX, lo / CX), 0); p = c.y * float(CX * CY) / (4. * PI); float f = clamp((u.x - (c.x - c.y)) / max(c.y, 1e-9), 0., 1.), y = (float(lo / CX) + u.y) / float(CY) * 2. - 1., a = ((float(lo % CX) + f) / float(CX) - .5) * 2. * PI, r = sqrt(max(0., 1. - y * y)); return vec3(r * cos(a), y, r * sin(a)); }
/* How a measured lamp shares out its light: brightness in direction d over the average, times the cosine at its face. */
float beam(int m, vec3 d){ vec4 q = MT(m, 6); int r = int(MT(m, 3).z) - 2; float t = clamp(acos(clamp(-d.y, -1., 1.)) * 180. / PI, 0., 179.999), f = atan(d.z * q.x - d.x * q.y, d.x * q.x + d.z * q.y) * -18. / PI; f = clamp(f < 0. ? f + 36. : f, 0., 35.999); ivec2 i = ivec2(t, f); vec2 w = fract(vec2(t, f)); i.y += r * 37; return mix(mix(texelFetch(tBeam, i, 0).x, texelFetch(tBeam, i + ivec2(1, 0), 0).x, w.x), mix(texelFetch(tBeam, i + ivec2(0, 1), 0).x, texelFetch(tBeam, i + ivec2(1, 1), 0).x, w.x), w.y); }
vec3 sky(vec3 d, float lod){ return textureLod(tEnv, d, lod).rgb * envGain; }

void main(){
  ivec2 px = ivec2(gl_FragCoord.xy); seed = mixu(uint(px.x) + 4099u * uint(px.y)); idx = uint(pass - 1); dimn = 0u;
  vec2 j = rnd(); vec2 ndc = (vec2(px) + (still > .5 ? vec2(.5) : j)) / size * 2. - 1.; vec4 q = invP * vec4(ndc, 1., 1.); vec3 o = camW[3].xyz, d = normalize((camW * vec4(q.xyz / q.w, 0.)).xyz);
  vec3 L = vec3(0.), T = vec3(1.), A = vec3(0.), N = vec3(0.); float pdfB = -1., Z = 0., lod = 0., fog = 0., keyP = keyCos < 1. ? 1. / (2. * PI * (1. - keyCos)) : 0., keyOn = max(keyE.r, max(keyE.g, keyE.b)), pKey = keyOn > 0. ? max(0., 1. - pLamp - pSky) : 0., wL = 0., wS = 0., wK = 0.; bool first = true; int clear = 0;
  for (int b = 0; b <= bounces; ) {
    Hit h; float thr = 1.; bool hit = shoot(o, d, 1e6, false, h, thr); vec3 add = vec3(0.);
    if (!hit) {
      if (first) { L = bg; A = vec3(1.); Z = 1e4; break; }
      add = T * sky(d, lod) * (pdfB < 0. || wS <= 0. ? 1. : bal(pdfB, wS * skyP(d))); if (keyOn > 0. && dot(d, keyDir) > keyCos) add += T * keyE * keyP * (pdfB < 0. ? 1. : bal(pdfB, wK * keyP));
      L += b > 1 ? min(add, vec3(10.)) : add; break;
    }
    vec3 a = F1(tPos, h.tri * 3).xyz, e1 = F1(tPos, h.tri * 3 + 1).xyz - a, e2 = F1(tPos, h.tri * 3 + 2).xyz - a; vec4 n0 = F1(tNuv, h.tri * 3), n1 = F1(tNuv, h.tri * 3 + 1), n2 = F1(tNuv, h.tri * 3 + 2); vec3 w = vec3(1. - h.b.x - h.b.y, h.b);
    vec2 uv = n0.zw * w.x + n1.zw * w.y + n2.zw * w.z; vec3 cr = cross(e1, e2), ng = normalize(cr), P = a + e1 * w.y + e2 * w.z; if (dot(ng, d) > 0.) ng = -ng;
    vec4 m0 = MT(h.m, 0), m1 = MT(h.m, 1), m2 = MT(h.m, 2), m3 = MT(h.m, 3); float eps = 2e-5 * max(1., max(abs(P.x), max(abs(P.y), abs(P.z)))), pg = mod(m3.w, 256.); vec4 tx = pg > 0. ? pic(MT(h.m, 4), MT(h.m, 5), pg - 1., uv) : vec4(1.);
    if (m2.w > 2.5) { if (first) { o = P - ng * eps; if (++clear > 12) break; continue; } }
    else if (m2.w > .5) { /* see-through: a clear cover, or the bare part of a printed label */
      vec2 u = rnd(); if (m2.w > 1.5) { float F = mix(.04, 1., fifth(abs(dot(ng, d)))); F = 2. * F / (1. + F); if (u.x < F) { if (first) { A = vec3(.04); N = ng; Z = h.t; first = false; } d = reflect(d, ng); o = P + ng * eps; pdfB = -1.; lod = 0.; b++; continue; } T *= mix(vec3(1.), m0.rgb, m2.z); o = P - ng * eps; if (++clear > 12) break; continue; }
      if (u.x >= m2.z * tx.a) { o = P - ng * eps; if (++clear > 12) break; continue; }
    }
    Surf s; s.col = m0.rgb * lin(tx.rgb); s.rough = max(m0.a, .045); s.metal = m1.a; s.coat = m2.x; s.coatR = max(m2.y, .045); s.spec = m3.y;
    vec3 na = unoct(n0.xy), nb = unoct(n1.xy), nc = unoct(n2.xy), n = normalize(na * w.x + nb * w.y + nc * w.z); float fl = dot(n, ng) < 0. ? -1. : 1.; n *= fl;
    float bp = floor(m3.w / 256.); if (bp > 0.) { vec2 d1 = n1.zw - n0.zw, d2 = n2.zw - n0.zw; float k = d1.x * d2.y - d2.x * d1.y; if (abs(k) > 1e-12) { vec3 t = normalize((e1 * d2.y - e2 * d1.y) / k); t = normalize(t - n * dot(n, t)); vec3 bt = normalize((e2 * d1.x - e1 * d2.x) / k), tn = pic(MT(h.m, 6), MT(h.m, 7), bp - 1., uv).xyz * 2. - 1.; bt = normalize(bt - n * dot(n, bt)); n = normalize(t * tn.x * m3.x + bt * tn.y * m3.x + n * tn.z); } }
    if (dot(n, -d) < .02) n = normalize(n + -d * (.02 - dot(n, -d)) * 1.02);
    /* lamps that the ray ran into */
    vec3 em = m1.rgb * glow * (m3.z > 1.5 ? vec3(beam(h.m, -d) / max(abs(dot(ng, d)), .02)) : m3.z > .5 ? lin(tx.rgb) : vec3(1.)); if (max(em.r, max(em.g, em.b)) > 0.) { float mis = 1.; if (pdfB >= 0. && wL > 0.) { float pl = wL * dot(m1.rgb, vec3(.2126, .7152, .0722)) / lampSum * h.t * h.t / max(abs(dot(ng, d)), 1e-4); mis = bal(pdfB, pl); } add = T * em * mis; L += b > 1 ? min(add, vec3(10.)) : add; }
    if (first) { A = s.col; N = n; Z = h.t; first = false; fog = smoothstep(fogNear, fogFar, Z * abs(dot(d, camW[2].xyz))); }
    if (b == bounces) break;
    /* start new rays from the smooth surface, not the flat triangle, so round parts shade evenly (Hanika 2021) */
    vec3 qa = P - a, qb = P - a - e1, qc = P - a - e2; na *= fl; nb *= fl; nc *= fl; vec3 P2 = P + w.x * -min(0., dot(qa, na)) * na + w.y * -min(0., dot(qb, nb)) * nb + w.z * -min(0., dot(qc, nc)) * nc; if (dot(P2 - P, ng) > 0.) P = P2; vec3 org = P + ng * eps;
    vec3 t, bt; basis(n, t, bt); vec3 wo = vec3(dot(-d, t), dot(-d, bt), dot(-d, n)), lp = lobes(s, wo.z); vec2 u = rnd(), v = rnd(); float pdf;
    /* shadow rays: one to every kind of light where the eye lands, then one between them on later bounces */
    wL = b == 0 ? sign(pLamp) : pLamp; wS = b == 0 ? sign(pSky) : pSky; wK = b == 0 ? sign(keyOn) : pKey;
    for (int kind = 0; kind < 3; kind++) {
      if (b > 0) { if (kind > 0) break; kind = v.x < wL ? 0 : v.x < wL + wS ? 1 : 2; } else if (kind > 0) u = rnd();
      vec3 li = vec3(0.), Le = vec3(0.); float pl = 0., far = 1e6;
      if (kind == 0) { if (wL > 0.) {
        float want = b > 0 ? v.x / wL : v.y; int lo = 0, hi = lampN - 1; for (int i = 0; i < 20 && lo < hi; i++) { int mid = (lo + hi) >> 1; if (F1(tLamp, mid).y < want) lo = mid + 1; else hi = mid; }
        int k = int(F1(tLamp, lo).x); vec4 la = F1(tPos, k * 3); vec3 l1 = F1(tPos, k * 3 + 1).xyz - la.xyz, l2 = F1(tPos, k * 3 + 2).xyz - la.xyz; float r = sqrt(u.x); vec3 to = la.xyz + l1 * (r * (1. - u.y)) + l2 * (r * u.y) - org; far = length(to); li = to / far; float cl = abs(dot(normalize(cross(l1, l2)), li));
        vec3 e = MT(int(la.w), 1).rgb; if (k != h.tri && cl > 1e-4) { pl = wL * dot(e, vec3(.2126, .7152, .0722)) / lampSum * far * far / cl; Le = e * glow / pl; if (MT(int(la.w), 3).z > 1.5) Le *= beam(int(la.w), -li) / cl; } far *= .9995; }
      } else if (kind == 1) { if (wS > 0.) { float p; li = skyD(u, p); pl = wS * p; Le = sky(li, 4.) / pl; }
      } else if (wK > 0.) { float c = 1. - u.x * (1. - keyCos), sn = sqrt(max(0., 1. - c * c)), f = 2. * PI * u.y; vec3 kt, kb; basis(keyDir, kt, kb); li = kt * cos(f) * sn + kb * sin(f) * sn + keyDir * c; pl = wK * keyP; Le = keyE / wK; }
      if (pl > 0. && dot(li, ng) > 0.) { vec3 wi = vec3(dot(li, t), dot(li, bt), dot(li, n)), f = bsdf(s, wo, wi, lp, pdf); if (max(f.r, max(f.g, f.b)) > 0.) { float th = 1.; Hit g; shoot(org, li, far, true, g, th); add = T * f * Le * th * bal(pl, pdf); L += b > 0 ? min(add, vec3(10.)) : add; } }
      if (b > 0) break;
    }
    /* carry on in one of the ways this surface throws light */
    u = rnd(); vec3 wi; float pick = rnd().x, ra = 1.; if (pick < lp.x) { vec3 f = facet(wo, s.coatR * s.coatR, u); wi = reflect(-wo, f); ra = s.coatR; } else if (pick < lp.x + lp.y) { vec3 f = facet(wo, s.rough * s.rough, u); wi = reflect(-wo, f); ra = s.rough; } else { float r = sqrt(u.x), f = 2. * PI * u.y; wi = vec3(r * cos(f), r * sin(f), sqrt(max(0., 1. - u.x))); }
    vec3 f = bsdf(s, wo, wi, lp, pdf); d = t * wi.x + bt * wi.y + n * wi.z; if (pdf <= 1e-9 || dot(d, ng) <= 0.) break; T *= f / pdf; pdfB = pdf; o = org; lod = ra * 4.;
    if (b > 1) { float c = min(max(T.r, max(T.g, T.b)), .95); if (rnd().x > c) break; T /= c; } b++;
  }
  L = mix(L, bg, fog); if (any(isnan(L)) || any(isinf(L))) L = vec3(0.); float k = 1. / float(pass); ivec2 g = px; float y = dot(L, vec3(.2126, .7152, .0722));
  vec4 pc = pass > 1 ? texelFetch(prevC, g, 0) : vec4(0.), pa = pass > 1 ? texelFetch(prevA, g, 0) : vec4(0.), pn = pass > 1 ? texelFetch(prevN, g, 0) : vec4(0.);
  outC = mix(pc, vec4(L, y * y), k); outA = mix(pa, vec4(A, min(Z, 1e4)), k); outN = mix(pn, vec4(N, 1.), k);
}`;

/** Edge-aware smoothing (after Schied and others, 2017). It blurs only as much as the measured noise calls for, so it fades away as passes add up. */
export const CLEAN = /* glsl */ `
precision highp float; layout(location = 0) out vec4 o; uniform sampler2D c, a, n; uniform int gap, first, last; uniform float passes;
float lum(vec3 v){ return dot(v, vec3(.2126, .7152, .0722)); }
vec4 at(ivec2 p){ vec4 v = texelFetch(c, p, 0); if (first == 0) return v; vec3 A = texelFetch(a, p, 0).rgb + .03; float y = lum(v.rgb), k = lum(A); return vec4(v.rgb / A, max(0., v.a - y * y) / passes / (k * k)); }
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy), m = textureSize(c, 0) - 1; vec4 C = at(p), A = texelFetch(a, p, 0); vec3 N = texelFetch(n, p, 0).xyz; float Z = A.a, var = 0., vw = 0., top = 0.;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec4 q = at(clamp(p + ivec2(x, y), ivec2(0), m)); float w = exp2(-float(x * x + y * y)); var += q.a * w; vw += w; if (x != 0 || y != 0) top = max(top, lum(q.rgb)); } var /= vw;
  if (first == 1 && passes < 200.) { float y = lum(C.rgb); if (y > top * 1.2 && y > 0.) { C.rgb *= top * 1.2 / y; C.a = var; } }
  if (Z >= 9e3) { o = last == 1 ? texelFetch(c, p, 0) : C; if (last == 1) o.rgb *= A.rgb + .03; return; }
  vec2 g = vec2(0.); for (int i = 0; i < 2; i++) { ivec2 e = i == 0 ? ivec2(1, 0) : ivec2(0, 1); float u = texelFetch(a, clamp(p + e, ivec2(0), m), 0).a - Z, v = Z - texelFetch(a, clamp(p - e, ivec2(0), m), 0).a; g[i] = abs(u) < abs(v) ? u : v; }
  float y0 = lum(C.rgb), sl = 4. * sqrt(var) + 1e-4, sum = 1.; vec4 S = C; float nn = max(length(N), 1e-3);
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { if (x == 0 && y == 0) continue; ivec2 q = p + ivec2(x, y) * gap; if (any(lessThan(q, ivec2(0))) || any(greaterThan(q, m))) continue;
    vec4 Q = at(q), B = texelFetch(a, q, 0); vec3 M = texelFetch(n, q, 0).xyz, dA = B.rgb - A.rgb; float h = (x == 0 ? .375 : abs(x) == 1 ? .25 : .0625) * (y == 0 ? .375 : abs(y) == 1 ? .25 : .0625) / .140625, d = abs(B.a - Z - dot(g, vec2(x, y) * float(gap)));
    float w = h * pow(max(0., dot(N, M) / (nn * max(length(M), 1e-3))), 64.) * exp(-d / (Z * .002 * float(gap) + 1e-4) - dot(dA, dA) * 40. - abs(lum(Q.rgb) - y0) / sl); S.rgb += Q.rgb * w; S.a += Q.a * w * w; sum += w; }
  S.rgb /= sum; S.a /= sum * sum; if (last == 1) S.rgb *= A.rgb + .03; o = S;
}`;
