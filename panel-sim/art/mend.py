"""A failed test: a broken porcelain knob gathers itself and is mended with copper, after kintsugi.

The knob is a thick hollow shell. Its outer skin is cut into cells around seed points; every cut runs straight through
the wall, so neighbouring pieces share one fracture surface and mate exactly. The same cut lines carry the copper.
"""
import heapq, math
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector
import kit as K

R, H, WALL = 0.57, 1.00, 0.112        # the knob, and how thick its porcelain is
SEG, STEP = 252, 0.0140               # turns of the wheel, and spacing down the profile
HOME, POUR, SET = 0.70, 0.685, 0.955  # u when the last piece is home, when copper starts, when it has reached everywhere

# One seed per piece: azimuth in degrees (-90 faces the camera), height / H, radius / R. The first RAYS cells all meet at the impact.
IMPACT, RAYS = (-118, 0.90, 0.86), 5
SEEDS = [(40, 1.00, 0.40), (-55, 0.74, 0.98), (-100, 0.35, 0.95), (-160, 0.55, 0.80), (150, 0.95, 0.70),
         (45, 0.66, 0.95), (-30, 0.22, 1.00), (100, 0.28, 1.00), (0, 0.00, 0.00)]
GAP = 0.0030     # how far each broken edge is worn back, so that a closed crack still shows as a fine line
GRAIN = 21       # which way the cracks wander


def ease(t):
    t = min(max(t, 0.0), 1.0); return t * t * t * (t * (6 * t - 15) + 10)


def waves(seed, freq, n=14):
    """Smooth, repeatable vector noise of about unit size: a sum of sines in random directions."""
    g = np.random.default_rng(seed); k = g.normal(size=(n, 3)); k *= (freq * g.uniform(0.6, 1.5, n) / np.linalg.norm(k, axis=1))[:, None]
    ph, a = g.uniform(0, 2 * np.pi, n), g.normal(size=(n, 3)) * math.sqrt(2 / n)
    return lambda p: np.sin(np.asarray(p) @ k.T + ph) @ a


# ------------------------------------------------------------ the knob

def profiles():
    """Outer and inner outline, point for point, and the outward normal of the outer one."""
    r, h, t = R, H, WALL
    outer = [(0, 0), (r * .94, 0), (r, h * .05), (r, h * .33), (r * .62, h * .42), (r * .62, h * .55), (r * .97, h * .64), (r * .97, h * .84), (r * .70, h), (r * .16, h), (r * .14, h * .93), (0, h * .93)]
    inner = [(0, t), (r * .94 - t, t), (r - t, h * .05 + t), (r - t, h * .33 - t * .35), (r * .62 - t, h * .42 - t * .1), (r * .62 - t, h * .55 + t * .1), (r * .97 - t, h * .64 + t * .35),
             (r * .97 - t, h * .84 - t * .35), (r * .66 - t * .4, h - t), (r * .22, h - t * 1.1), (r * .16, h * .93 - t * .9), (0, h * .93 - t * .9)]
    a, b = (np.array(K.round_profile(q, r * .09)) for q in (outer, inner))

    def tangents(p):
        d = np.diff(p, axis=0); l = np.linalg.norm(d, axis=1)[:, None]; d = d / np.maximum(l, 1e-9); t = np.vstack([[1, 0], d[:-1] + d[1:], [-1, 0]]); return t / np.linalg.norm(t, axis=1)[:, None]

    ta, tb = tangents(a), tangents(b); A, B, T = [], [], []
    for i in range(len(a) - 1):   # Hermite spans, so that the long faces swell a little, as thrown clay does
        la, lb = np.linalg.norm(a[i + 1] - a[i]), np.linalg.norm(b[i + 1] - b[i]); n = max(1, math.ceil(la / STEP)); s = np.arange(n)[:, None] / n
        h0, h1, h2, h3 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, 3 * s**2 - 2 * s**3, s**3 - s**2
        A.append(h0 * a[i] + h1 * la * ta[i] + h2 * a[i + 1] + h3 * la * ta[i + 1]); B.append(h0 * b[i] + h1 * lb * tb[i] + h2 * b[i + 1] + h3 * lb * tb[i + 1])
        T.append((6 * s**2 - 6 * s) * (a[i] - a[i + 1]) + (3 * s**2 - 4 * s + 1) * la * ta[i] + (3 * s**2 - 2 * s) * la * ta[i + 1])
    A, B, T = (np.vstack(x + [y]) for x, y in ((A, a[-1:]), (B, b[-1:]), (T, ta[-1:])))
    A[:, 1] = np.maximum(A[:, 1], 0); N = np.stack([T[:, 1], -T[:, 0]], -1); return A, B, N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]


def skin():
    """The knob's surface as triangles: outer points, matching inner points, normals. Both poles are single points."""
    A, B, N = profiles(); m = len(A) - 2; a = np.arange(SEG) * 2 * np.pi / SEG; c, s = np.cos(a), np.sin(a)
    turn = lambda P: np.vstack([[[0, 0, P[0, 1]]], np.stack([np.outer(c, P[1:-1, 0]), np.outer(s, P[1:-1, 0]), np.tile(P[1:-1, 1], (SEG, 1))], -1).reshape(-1, 3), [[0, 0, P[-1, 1]]]])
    i, j = (x.ravel() for x in np.meshgrid(np.arange(SEG), np.arange(m - 1), indexing='ij')); k = (i + 1) % SEG; q = lambda i, j: 1 + i * m + j; e = np.arange(SEG); f = (e + 1) % SEG; last = SEG * m + 1
    odd = ((i + j) % 2 == 0)[:, None]; p0, p1, p2, p3 = q(i, j), q(k, j), q(k, j + 1), q(i, j + 1)
    t1, t2 = np.where(odd, np.stack([p0, p1, p2], -1), np.stack([p0, p1, p3], -1)), np.where(odd, np.stack([p0, p2, p3], -1), np.stack([p1, p2, p3], -1))
    tri = np.vstack([np.stack([np.zeros(SEG, int), q(f, 0), q(e, 0)], -1), t1, t2, np.stack([np.full(SEG, last), q(e, m - 1), q(f, m - 1)], -1)])
    n = turn(N); n[0], n[-1] = (0, 0, -1), (0, 0, 1); return turn(A), turn(B), n, tri


def polar(az, z, r):
    return np.array([R * r * math.cos(math.radians(az)), R * r * math.sin(math.radians(az)), H * z])


def whole(F, tri):
    """Nearest seed for every point, with stray islands handed to a neighbour so that each piece is one piece."""
    e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    for _ in range(6):
        lab = F.argmin(1); same = e[lab[e[:, 0]] == lab[e[:, 1]]]; root = np.arange(len(F))
        while True:
            new = root.copy(); np.minimum.at(new, same[:, 0], root[same[:, 1]]); np.minimum.at(new, same[:, 1], root[same[:, 0]]); new = new[new]
            if (new == root).all(): break
            root = new
        stray = np.zeros(len(F), bool)
        for k in range(F.shape[1]):
            ids, n = np.unique(root[lab == k], return_counts=True); stray |= (lab == k) & (root != ids[n.argmax()])
        if not stray.any(): return lab
        F[stray, lab[stray]] = 99.0
    return lab


def shatter():
    """Cut the skin into cells. Returns points, inner points, normals, triangles per piece and the crack segments."""
    P, Q, N, tri = skin(); S = np.array([polar(*s) for s in SEEDS]); big, fine = waves(GRAIN, 3.4), waves(GRAIN + 1, 12.0)
    W = P + 0.080 * big(P) + 0.016 * fine(P); F = np.linalg.norm(W[:, None] - S[None], axis=2)
    hit = F[np.linalg.norm(P - polar(*IMPACT), axis=1).argmin()]; F[:, :RAYS] -= hit[:RAYS] - hit[:RAYS].mean(); lab = whole(F, tri)
    P, Q, N = list(P), list(Q), list(N); L = lab[tri]; same = (L[:, 0] == L[:, 1]) & (L[:, 1] == L[:, 2])
    parts = [[t for t in tri[same & (L[:, 0] == k)]] for k in range(len(S))]; cut, segs = {}, []

    def add(w, ids):
        n = sum(a * N[i] for a, i in zip(w, ids)); P.append(sum(a * P[i] for a, i in zip(w, ids))); Q.append(sum(a * Q[i] for a, i in zip(w, ids))); N.append(n / np.linalg.norm(n)); return len(P) - 1

    def split(i, j):
        key = (min(i, j), max(i, j))
        if key not in cut:
            i, j = key; a, b = lab[i], lab[j]; g, h = F[i, a] - F[i, b], F[j, a] - F[j, b]; t = min(max(g / (g - h), 0.04), 0.96); cut[key] = add((1 - t, t), key)
        return cut[key]

    for t in tri[~same]:
        a, b, c = (int(x) for x in t); la, lb, lc = lab[a], lab[b], lab[c]
        if la != lb and lb != lc and la != lc:
            x, y, z = split(a, b), split(b, c), split(c, a); m = add((1 / 3,) * 3, (x, y, z))
            for v, p, q, l in ((a, x, z, la), (b, y, x, lb), (c, z, y, lc)): parts[l] += [(v, p, m), (v, m, q)]
            segs += [(m, x), (m, y), (m, z)]
        else:
            while lab[b] != lab[c]: a, b, c = b, c, a          # turn the triangle until its odd corner comes first
            x, z = split(a, b), split(c, a); parts[lab[a]].append((a, x, z)); parts[lab[b]] += [(x, b, c), (x, c, z)]; segs.append((x, z))
    return np.array(P), np.array(Q), np.array(N), [np.array(p, int) for p in parts], segs


def biscuit():
    """Bare fired clay, where the knob broke: white, dry, faintly granular."""
    m, nt, b, L = K._mat('biscuit')
    if nt:
        b.inputs['Base Color'].default_value = (0.80, 0.775, 0.735, 1); b.inputs['Roughness'].default_value = 0.95; b.inputs['Specular IOR Level'].default_value = 0.15
        K._bump(nt, b, K._noise(nt, 38, 4).outputs[0], 0.55, 0.02)
    return m


class Piece:
    LEVELS = 7

    def __init__(self, k, P, Q, N, tri, rough):
        used, inv = np.unique(tri, return_inverse=True); n = len(used); t = inv.reshape(-1, 3); po, pi = P[used], Q[used]
        e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); have = {(a, b) for a, b in e.tolist()}; rim = np.array([(a, b) for a, b in e.tolist() if (b, a) not in have])
        ids, ri = np.unique(rim, return_inverse=True); ri = ri.reshape(-1, 2); m, V = len(ids), self.LEVELS; lv = np.linspace(0, 1, V)
        nip = np.zeros_like(po); apex = {(a, b): c for a, b, c in np.vstack([t, t[:, [1, 2, 0]], t[:, [2, 0, 1]]]).tolist()}
        for a, b in rim.tolist():      # which way is inland from the broken edge
            d = po[b] - po[a]; v = po[apex[a, b]] - po[a]; v = v - d * v.dot(d) / max(d.dot(d), 1e-12); v = v / max(np.linalg.norm(v), 1e-9); nip[a] += v; nip[b] += v
        nip *= GAP / np.maximum(np.linalg.norm(nip, axis=1), 1e-9)[:, None]
        wall = po[ids][None] * (1 - lv[:, None, None]) + pi[ids][None] * lv[:, None, None]; wall = wall + rough(wall.reshape(-1, 3)).reshape(wall.shape) * (np.sin(np.pi * lv) ** 0.7)[:, None, None] + nip[ids][None] * (1 - lv / 0.5).clip(0)[:, None, None]; po = po + nip
        a, b = ri[:, 0], ri[:, 1]; w = [np.vstack([np.stack([a + v * m, a + (v + 1) * m, b + (v + 1) * m], -1), np.stack([a + v * m, b + (v + 1) * m, b + v * m], -1)]) for v in range(V - 1)]
        co = np.vstack([po, pi, wall.reshape(-1, 3)]); f = np.vstack([t, t[:, ::-1] + n] + [x + 2 * n for x in w])
        self.ob = o = K.mesh(f'piece{k}', co, f, None); me = o.data
        for x in (GLAZE, K.porcelain(), biscuit()): me.materials.append(x)
        me.polygons.foreach_set('material_index', np.r_[np.zeros(len(t), np.int32), np.ones(len(t), np.int32), np.full(len(f) - 2 * len(t), 2, np.int32)])
        nr = np.zeros((len(co), 3), np.float32); me.vertices.foreach_get('co', np.zeros(len(co) * 3, np.float32)); me.vertex_normals.foreach_get('vector', nr.ravel()); nr = np.array([v.vector for v in me.vertex_normals]); nr[:n] = N[used]
        me.normals_split_custom_set_from_vertices(nr.tolist()); me.update(); o.rotation_mode = 'QUATERNION'
        c = po[t].mean(1); ar = np.linalg.norm(np.cross(po[t[:, 1]] - po[t[:, 0]], po[t[:, 2]] - po[t[:, 0]]), axis=1); mid = (c + pi[t].mean(1)) / 2
        self.co, self.c, self.tri, self.n = co, (mid * ar[:, None]).sum(0) / ar.sum(), f, n; o_ = (N[used][t].mean(1) * ar[:, None]).sum(0); self.size, self.out = ar.sum() / 2, o_ / np.linalg.norm(o_)

    def rests(self):
        """Every way this piece can lie still on a flat floor, the steadiest first: hull faces that its weight falls inside."""
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in self.co[::3]]; bmesh.ops.convex_hull(bm, input=vs); c, found = Vector(self.c), []
        for f in bm.faces:
            f.normal_update(); a, b, d = (v.co for v in f.verts); nn = f.normal
            if nn.dot(a - c) < 0: nn = -nn
            q = c + nn * nn.dot(a - c); s = [(y - x).cross(q - x).dot(f.normal) for x, y in ((a, b), (b, d), (d, a))]
            if min(s) >= -1e-9: found.append((nn.dot(a - c), np.array(nn)))
        bm.free(); found.sort(key=lambda x: x[0]); return found

    def lie(self, x, y, yaw, way, floor):
        """Rest at x, y, pressed a little into the sand, on the steady side that faces most nearly towards `way`."""
        d = Vector(max(self.rests(), key=lambda r: r[1].dot(way))[1]); self.q0 = Quaternion((0, 0, 1), math.radians(yaw)) @ d.rotation_difference(Vector((0, 0, -1)))
        v = (self.co - self.c) @ np.array(self.q0.to_matrix()).T; self.p0 = np.array([x, y, floor - v[:, 2].min()]); self.lying = v + self.p0; return self

    def travel(self, lift, x, y, z, t0, t1, turned):
        self.lift, self.via, self.t0, self.t1, self.turned = lift, np.array([x, y, z]), t0, t1, turned

    def place(self, p, q):
        self.ob.rotation_quaternion = q; self.ob.location = Vector(p) - q @ Vector(self.c)

    def at(self, u):
        """Rise straight up from the sand, turn on the way, and arrive along the line the piece would leave by."""
        t = (u - self.t0) / (self.t1 - self.t0); s = ease(t); a, d = self.p0, self.c; b, c = a + [0, 0, self.lift], d + self.via; w = 1 - s
        self.place(w**3 * a + 3 * w * w * s * b + 3 * w * s * s * c + s**3 * d, self.q0.slerp(Quaternion(), ease((t - 0.04) / (self.turned - 0.04))))


# ---------------------------------------------------------- the copper

def molten():
    """Copper that can still be warm: the point attribute `warm` adds a glow where it has only just run."""
    m, nt, b, L = K._mat('mend')
    if nt:
        N = nt.nodes.new; b.inputs['Base Color'].default_value = (*K.COPPER, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.15; K._bump(nt, b, K._noise(nt, 26, 2).outputs[0], 0.18, 0.012)
        at = N('ShaderNodeAttribute'); at.attribute_name = 'warm'; b.inputs['Emission Color'].default_value = (1.0, 0.31, 0.07, 1); L(at.outputs['Fac'], b.inputs['Emission Strength'])
    return m


GLINT = 0.07     # a trace of light of its own, so that copper in the shade stays copper
WIDTH = 0.0122   # half the width of a seam
# Hairlines that leave a crack and die out in the glaze: where they start, heading in degrees (0 right, 90 up), length, wander.
HAIRS = [((-58, 0.36, 0.95), 215, 0.34, 24), ((-85, 0.90, 0.80), 50, 0.26, 22), ((-150, 0.80, 1.00), -60, 0.16, 26)]


class Seams:
    """Raised copper along every crack. Each point knows how far it lies from the impact, measured along the cracks."""
    SIDES = 12

    def __init__(self, P, N, segs):
        A, _, An = profiles(); near = {}
        for a, b in segs: near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
        knots = [k for k, v in near.items() if len(v) != 2]; src = polar(*IMPACT); start = min(knots, key=lambda k: np.linalg.norm(P[k] - src)); dist, heap = {start: 0.0}, [(0.0, start)]
        while heap:
            d, a = heapq.heappop(heap)
            if d > dist[a]: continue
            for b in near[a]:
                e = d + float(np.linalg.norm(P[a] - P[b]))
                if e < dist.get(b, 1e9): dist[b] = e; heapq.heappush(heap, (e, b))
        chains, seen = [], set()
        for k in knots:
            for nx in near[k]:
                if (k, nx) in seen: continue
                c = [k, nx]
                while len(near[c[-1]]) == 2: c.append(next(b for b in near[c[-1]] if b != c[-2]))
                seen |= {(c[0], c[1]), (c[-1], c[-2])}; chains.append(c)
        lines = [(P[c], N[c], np.array([dist[k] for k in c]), False) for c in chains]; on = np.array(list(near))

        def ground(p):      # the point of the knob's surface nearest to p, and its normal
            q = np.array([np.hypot(p[0], p[1]), p[2]]); i = np.linalg.norm(A - q, axis=1).argmin(); a = math.atan2(p[1], p[0]); q = q + An[i] * An[i].dot(A[i] - q)
            f = lambda v: np.array([v[0] * math.cos(a), v[0] * math.sin(a), v[1]]); return f(q), f(An[i])

        for where, turn, length, seed in HAIRS:
            i = on[np.linalg.norm(P[on] - polar(*where), axis=1).argmin()]; p, nn = ground(P[i]); X, M, D, s, sway = [p], [nn], [dist[i]], 0.0, waves(seed, 7.0)
            while s < length:
                e = np.cross((0, 0, 1), nn); e /= np.linalg.norm(e); a = math.radians(turn) + 0.75 * sway(p)[0]; p, nn = ground(p + 0.008 * (math.cos(a) * e + math.sin(a) * np.cross(nn, e))); s += 0.008; X.append(p); M.append(nn); D.append(dist[i] + s)
            lines.append((np.array(X), np.array(M), np.array(D), True))
        wob = waves(9, 5.0); wob2 = waves(10, 19.0); C, Nn, B, W, D, F, base = [], [], [], [], [], [], 0; self.knots = [P[k] for k in knots]
        for X, M, dd, hair in lines:
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; n = max(6, int(l[-1] / 0.009)); s = np.linspace(0, l[-1], n)
            f = lambda A: np.stack([np.interp(s, l, A[:, k]) for k in range(3)], -1); x, nn, d = f(X), f(M), np.interp(s, l, dd)
            for _ in range(5): x[1:-1] = 0.25 * x[:-2] + 0.5 * x[1:-1] + 0.25 * x[2:]        # surface tension rounds the smallest corners
            for _ in range(6): nn[1:-1] = 0.25 * nn[:-2] + 0.5 * nn[1:-1] + 0.25 * nn[2:]
            nn /= np.linalg.norm(nn, axis=1)[:, None]; T = np.gradient(x, axis=0); T -= nn * (T * nn).sum(1)[:, None]; T /= np.linalg.norm(T, axis=1)[:, None]; end = np.minimum(s, l[-1] - s)
            w = WIDTH * (1 + 0.30 * wob(x)[:, 0] + 0.12 * wob2(x)[:, 1]).clip(0.5, 1.7) * ((1 - s / l[-1]).clip(0.02, 1) ** 0.55 * 0.8 if hair else 1 + 0.75 * np.exp(-(end / 0.030) ** 2))
            C.append(x); Nn.append(nn); B.append(np.cross(nn, T)); W.append(w); D.append(d); S = self.SIDES
            i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(S), indexing='ij')); k = (j + 1) % S; F.append(base + np.stack([i * S + j, i * S + k, (i + 1) * S + k, (i + 1) * S + j], -1)); base += n * S
        self.C, self.N, self.B, self.W, self.D = (np.concatenate(q) for q in (C, Nn, B, W, D)); a = np.linspace(0, 2 * np.pi, self.SIDES, endpoint=False); self.cos, self.sin = np.cos(a), np.sin(a)
        self.reach = self.D.max(); self.ob = K.mesh('seams', self.points(1e9)[0], np.vstack(F), molten(), attrs={'warm': np.zeros(base)})

    def points(self, front):
        x = ((front - self.D) / 0.10).clip(0, 1); g = np.sqrt(x * (2 - x)); w = self.W * g; sink = (1 - g) * 0.03     # not yet reached: tucked inside the wall
        off = self.B[:, None] * (w[:, None] * self.cos)[..., None] + self.N[:, None] * (0.80 * w[:, None] * self.sin - sink[:, None])[..., None]; return (self.C[:, None] + off).reshape(-1, 3).astype(np.float32), front - self.D

    def run_to(self, u):
        self.ob.hide_render = u <= POUR
        if u <= POUR: return
        t = (u - POUR) / (SET - POUR); front = (self.reach + 0.12) * (0.55 * t + 0.45 * t * t) if t < 1 else 1e9; co, age = self.points(front); me = self.ob.data; me.vertices.foreach_set('co', co.ravel())
        cool = 1 - ease((u - 0.86) / 0.13); warm = GLINT + 0.75 * cool * np.exp(-(np.maximum(age, 0) / 0.17) ** 1.2); me.attributes['warm'].data.foreach_set('value', np.repeat(warm, self.SIDES).astype(np.float32)); me.update()


# ----------------------------------------------------------- the scene

K.reset(); K.sky(); K.sun()
GLAZE = K.banded([(H * .185, H * .035), (H * .74, H * .035)], 'mended')
P, Q, N, parts, segs = shatter()
rough = waves(5, 9.0); grit = waves(6, 40.0)
pieces = [Piece(k, P, Q, N, t, lambda p: 0.013 * rough(p) + 0.0035 * grit(p)) for k, t in enumerate(parts)]
seams = Seams(P, N, segs)

# Where each piece lies: x, y, turn in degrees, and which side of it (as a direction in the whole knob) is down. Then how it travels:
# how high it rises, the way out from its home that it closes in along, when it leaves, when it is home, and by what share of the way it has turned.
LIE = [(0.56, 1.15, 200, (-.61, -.23, -.76)), (0.33, -0.74, 20, (-.23, .89, .39)), (-0.40, -0.62, 20, (-.09, .98, .18)),
       (-1.06, -0.08, 75, (.86, .33, .39)), (-0.70, 0.67, 0, (.99, -.08, .11)), (0.93, 0.37, 0, (-.57, -.40, -.72)),
       (0.86, -0.29, 0, (-.87, .49, .03)), (-0.385, 1.365, 0, (-.32, .95, .04)), (0.05, 0.22, 25, (0, 0, -1))]
GO = [(0.80, 0.33, -0.04, 0.78, 0.067, 0.682, 0.768), (0.36, 0.71, -0.80, 0.25, 0.060, 0.694, 0.801), (0.79, -0.18, -0.39, 0.23, 0.075, 0.670, 0.823),
      (0.58, -0.61, -0.23, 0.31, 0.037, 0.648, 0.829), (0.75, -0.30, -0.22, 0.81, 0.146, 0.651, 0.794), (0.42, 0.53, 0.44, 0.31, 0.077, 0.688, 0.826),
      (0.53, 0.32, 0.02, 0.10, 0.096, 0.621, 0.813), (0.76, -0.52, 0.98, 0.24, 0.092, 0.672, 0.840), (0.32, -0.06, 0.00, 0.00, 0.000, 0.501, 0.808)]
for p, lie, go in zip(pieces, LIE, GO): p.lie(*lie, -0.012); p.travel(*go)

g = K.Ground(x=(-5.0, 5.0), y=(-3.0, 6.6), step=0.0235)
# Rings around the knob, then a smooth margin, then the straight raking: the two patterns never overlap at full height.
d = np.hypot(g.X, g.Y); fade = lambda a, b: (lambda t: t * t * (3 - 2 * t))(((d - R - a) / (b - a)).clip(0, 1))
sand = (np.sin((d - R) * 2 * np.pi / 0.22) * (1 - fade(1.02, 1.40)) + np.sin(g.Y * 2 * np.pi / 0.22) * fade(1.38, 1.95)) * 0.030
sand = np.where(d < R - 0.02, -0.004, sand)


def press(sand):
    """The sand gives way under each piece and keeps its print."""
    x0, y0, st = g.X[0, 0], g.Y[0, 0], g.X[0, 1] - g.X[0, 0]; low = np.full(sand.shape, 9.0)
    for p in pieces: np.minimum.at(low, (np.rint((p.lying[:, 1] - y0) / st).astype(int), np.rint((p.lying[:, 0] - x0) / st).astype(int)), p.lying[:, 2])
    pad = np.pad(low, 1, mode='edge'); low = np.min([pad[1 + a:pad.shape[0] - 1 + a, 1 + b:pad.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
    return np.minimum(sand, low - 0.001)


print_ = press(sand) - sand; healed = None
K.camera((0.0, -6.35, 4.85), (0.0, -0.13, 0.20), 50, 2.8, (0, -0.30, 0.5))


def pose(u):
    global healed
    h = ease((u - 0.26) / 0.43)          # once nothing lies on them, the rings draw themselves whole again
    if h != healed: healed = h; g.set(sand + (1 - h) * print_)
    for p in pieces: p.at(u)
    seams.run_to(u)


K.run('mend', 110, pose)
