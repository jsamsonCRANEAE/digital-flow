"""Clamp a wire: 18 AWG stranded in a DIN-rail screw terminal of the rising-cage kind, cut open.

The screw's tip stands on the current bar, so the screw stays where it is. Turned clockwise it draws the steel cage up its thread, 0.5 mm a turn (M3),
and the cage floor presses the strands against the underside of the bar. All in mm. x runs along the wire, z up along the screw, and z = 0 is the
underside of the bar. x = 0 is where the insulation should end: 1 mm before the cage. The copper then runs through the cage to the end stop at x = 9.
"""
import math, sys
import numpy as np
import bpy
import hand as H, kit as K

N = 130                                     # frames
STRIP, STOP, SCREW_X = 9.0, 9.0, 4.2        # right stripped length R, end stop, axis of the screw
CAGE = (1.0, 7.4)                           # the cage covers this much of the wire
BAR, PITCH, OPEN, SHUT = 1.0, 0.5, 3.0, 0.47   # bar thickness, thread, and the gap from cage floor to bar when open and when tight
VIEW = np.array([-0.27, -1.0, 0.215]); VIEW /= np.linalg.norm(VIEW)
Rw, Ri, LAY = 0.127, 1.40, 16.0             # strand and insulation radius, lay of the strands


# --------------------------------------------------------------- the wire

def plates(x, h, soft=0.0):
    """How low and how high the wire may lie at each x: throat of the housing, then the bar above and the cage floor below."""
    lo = np.where(x < 0.3, -3.2, np.where((x > CAGE[0]) & (x < CAGE[1]), -h, -4.0)); hi = np.where(x < 0.45, 0.60, 0.0)
    return lo, hi


def outside(x, sag=0.022):
    return -1.5 - sag * np.maximum(0, -x - 2.0) ** 2


class Wire:
    """The wire at strip error d (mm longer than right). `run(h)` closes the clamp step by step and keeps every step, so that a film can play it."""
    def __init__(self, d=0, over=False):
        self.d, self.xi, self.over = d, -float(d), over
        self.x = np.r_[np.arange(self.xi - 0.8, STOP - 0.01, 0.2), STOP]; self.base = 2 * np.pi * (self.x - self.xi) / LAY; self.steps = []; self.P = None
        self.bite = max(0.0, -d - CAGE[0])      # how much insulation lies under the clamp

    def least(self, torque):
        """Where the cage comes to rest. Insulation under the clamp holds it off the copper."""
        if torque == 'loose': return 2.62
        b = self.bite; return float(np.interp(b, [0, 1, 2, 3], [0.34, 0.50, 0.62, 0.78] if torque == 'over' else [SHUT, 1.10, 1.45, 1.75]))

    def mid(self, h):       # middle of the bare bundle inside the cage
        return -h / 2 if h < 1.2 else float(np.clip(-1.5, -h + 0.6, -0.6))

    def sleeve(self, x, h, sag=0.022):
        """Bottom and top of the insulation at each x."""
        m = self.mid(h); lift = (m + 1.5) / 1.265 * 0.60 * math.exp(-max(0, self.d) / 4)
        if self.d < 0: lift = (m + 1.5) * 0.35 if self.bite == 0 else 0.0
        c = outside(x, sag) + lift * np.exp(np.minimum(0, x - self.xi) / 5); f = np.linspace(-3, 3, 41) * 0.22; w = np.exp(-(f / 0.30) ** 2 / 2); w /= w.sum()
        lo = sum(q * np.maximum(plates(x + e, h)[0], c - Ri) for e, q in zip(f, w)); hi = sum(q * np.minimum(plates(x + e, h)[1], c + Ri) for e, q in zip(f, w))
        a, b = plates(x, h); return np.maximum(lo, a), np.minimum(hi, b)

    def target(self, h):
        x, xi = self.x, self.xi; lo, hi = self.sleeve(np.minimum(x, xi), h); m = self.mid(h); a = min(max(xi, -1.5) + 0.0, CAGE[0]); inner = (lo + hi) / 2
        if self.bite:       # the bundle leaves the squeezed insulation and hangs free
            s = np.clip((x - xi) / 2.0, 0, 1); s = s * s * (3 - 2 * s); c = inner * (1 - s) + m * s
        else:
            s = np.clip((x - xi) / max(0.6, CAGE[0] - 0.25 - xi), 0, 1); s = s * s * (3 - 2 * s); c = inner * (1 - s) + min(m, -0.62) * s      # round, up to the bar, then flat under it
            s = np.clip((x - CAGE[0] + 0.3) / 0.7, 0, 1); s = s * s * (3 - 2 * s); c = c * (1 - s) + m * s
        e = np.clip((x - CAGE[1] + 0.2) / 1.6, 0, 1); c = c + e * e * (min(m, -0.52) - m); g = LAYOUT(self.base); return c, g

    def run(self, h1, n=90, az=None):
        """Close from open to h1. Strands are pushed apart and kept between bar and floor; they never pass through each other."""
        hs = np.r_[np.linspace(OPEN, 1.3, 12), np.linspace(1.3, h1, n)[1:]] if h1 < 1.3 else np.linspace(OPEN, h1, 14); I, J = np.triu_indices(16, 1); r = Rw
        for q, h in enumerate(hs):
            c, g = self.target(h); T = g.copy(); T[..., 1] += c[:, None]; x = self.x; lo, hi = plates(x, h); inside = (x > CAGE[0] - 0.1) & (x < CAGE[1] + 0.1)
            z1 = 1.0 if h > 0.5 else (0.93 if not self.over else np.interp(h, [0.34, 0.5], [0.66, 0.93])); f = 1 / (1 + np.exp(-(x - CAGE[0] - 0.05) / 0.16)) / (1 + np.exp((x - CAGE[1] + 0.05) / 0.16)); sz = 1 - (1 - z1) * f; sy = 1 / sz
            free = 1 - f * (h < 1.25); w = (0.02 + 0.38 * free ** 3)[:, None, None]
            if self.P is None: self.P = T.copy(); self.T = T
            P = self.P + (T - self.T) * free[:, None, None]; self.T = T
            for it in range(10 if q < len(hs) - 1 else 60):
                D = P - T; D[1:-1] += 0.22 * (D[:-2] + D[2:] - 2 * D[1:-1]); P = T + D * (1 - w * 0.5)
                P[..., 1] += (-P[..., 1].mean(1) + c)[:, None] * 0.0
                for _ in range(3):
                    v = P[:, I] - P[:, J]; v[..., 0] /= sy[:, None]; v[..., 1] /= sz[:, None]; l = np.linalg.norm(v, axis=2) + 1e-9; p = np.maximum(0, 2 * r - l) / l * 0.5; v *= p[..., None] * 0.9; v[..., 0] *= sy[:, None]; v[..., 1] *= sz[:, None]
                    np.add.at(P, (slice(None), I), v); np.add.at(P, (slice(None), J), -v)
                    zr = (r * sz)[:, None]; P[..., 1] = np.minimum(P[..., 1], (np.where(x < 0.45, 0.6, hi))[:, None] - zr); P[..., 1] = np.where(inside[:, None], np.maximum(P[..., 1], -h + zr), P[..., 1]); P[..., 0] = np.clip(P[..., 0], -1.49 + r * sy[:, None], 1.49 - r * sy[:, None])
            self.P = P; self.steps.append((h, P.copy(), sy, sz))
        return self

    def at(self, h):
        """Strand paths (16, points, 3) and radii at any gap h between the steps."""
        hs = np.array([s[0] for s in self.steps]); k = int(np.clip(np.searchsorted(-hs, -h) - 1, 0, len(hs) - 2)); t = float(np.clip((hs[k] - h) / (hs[k] - hs[k + 1]), 0, 1)); a, b = self.steps[k], self.steps[k + 1]; m = lambda i: a[i] * (1 - t) + b[i] * t
        P = m(1); X = np.concatenate([np.broadcast_to(self.x[:, None, None], P.shape[:2] + (1,)), P], 2).transpose(1, 0, 2); r = Rw * np.stack([m(2), m(3)], -1)[None].repeat(16, 0); return X, r


def LAYOUT(a):
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]; L = H.LAY16; return np.stack([c * L[None, :, 0] - s * L[None, :, 1], s * L[None, :, 0] + c * L[None, :, 1]], -1)


class Sleeve:
    """The blue insulation, soft enough to be pressed out of round."""
    M, S = 120, 48
    def __init__(self):
        M, S = self.M, self.S; i, j = (q.ravel() for q in np.meshgrid(np.r_[0:M - 1, M, M + 1], np.arange(S), indexing='ij')); k = (j + 1) % S
        self.ob = K.mesh('sleeve', np.zeros(((M + 3) * S, 3)), np.stack([i * S + j, i * S + k, (i + 1) * S + k, (i + 1) * S + j], -1), H.pvc())
    def set(self, x, lo, hi, split=0.0):
        S = self.S; hh, c = (hi - lo) / 2, (hi + lo) / 2; q = np.clip(1 - hh / Ri, 0, 1); hw = np.minimum(1.49, Ri * (1 + 0.9 * q)); p = 1 - 0.55 * np.clip(q * 2.5, 0, 1); a = np.linspace(0, 2 * np.pi, S, endpoint=False)
        sg = lambda v: np.sign(v) * np.abs(v) ** p[:, None]; bulge = 0
        Y, Z = hw[:, None] * sg(np.cos(a)[None]), c[:, None] + hh[:, None] * sg(np.sin(a)[None]); X = np.broadcast_to(x[:, None], Y.shape).copy(); X[-1] -= 0.07
        rows = np.stack([X, Y, Z], -1); end = rows[-1].copy(); end[:, 0] = x[-1]; mid = np.array([x[-1], 0, c[-1]]); f0 = mid + (end - mid) * 0.95; f1 = mid + (end - mid) * 0.40
        v = np.concatenate([rows, f0[None], f0[None], f1[None]]); me = self.ob.data; me.vertices.foreach_set('co', v.reshape(-1, 3).astype(np.float32).ravel()); me.update()


# --------------------------------------------------------------- the parts

def housing():
    P = H.plastic(); prof = [(-3.0, -9), (-3.0, 2.0), (-2.7, 2.6), (-0.6, 5.4), (-0.6, 9.0), (8.8, 9.0), (8.8, 5.2), (9.4, 4.2), (22, 4.2), (22, -9)]
    o = H.extrude(prof, 5.2, P, 'y', name='housing'); g = K.lathe('funnel', [(0, -6), (3.1, -6), (3.0, -3.0), (2.75, -2.4), (1.9, -1.1), (1.9, 2), (0, 2)], P, 96); g.rotation_euler[1] = math.pi / 2; g.location = (0, 0, -1.3); bpy.context.view_layer.update()
    for v in g.data.vertices: v.co.y = max(-2.25, min(2.25, v.co.y))
    room = [H.box(8.8, 4.3, 4.3, P, (4.6, 0, -2.10), 0), H.box(6.96, 4.3, 6.4, P, (4.2, 0, 2.9), 0), H.extrude([(-1.75, 2.35), (-0.35, 1.55), (-0.35, 4.35)], 4.3, P, 'y'), H.rod(2.15, 6, P, (SCREW_X, 0, 6)), H.box(24, 3.0, 1.06, P, (12.45, 0, BAR / 2), 0)]
    room += [H.box(14, 4.3, 5.4, P, (17.4, 0, -4.3 + 1.5), 0), H.box(14, 4.3, 1.7, P, (17.4, 0, 2.15), 0), H.box(30, 4.3, 4, P, (4.6 + 6.4, 0, -7.6), 0)]
    H.carve(o, [g] + room, P); H.half(o, 'y', 1, 0.0, 200); return o


def cage(thread_at):
    """Bent and tapped steel, cut open at the front; its thread is sawn in half to show the screw in it. Its origin is the top of its floor."""
    w = CAGE[1] - CAGE[0]; o = H.box(w, 4.0, 6.7, H.zinc(), (SCREW_X, 0, 2.45), 0.35, 'cage'); bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier='bevel')
    teeth = [H.extrude([(-0.13, 0.03), (0.13, 0.03), (0, -0.07)], 3.0, H.zinc(), 'y', (CAGE[0] + 0.8 + 0.8 * i, 0, 0)) for i in range(7)]
    H.carve(o, [H.box(w + 2, 3.0, 4.1, H.zinc(), (SCREW_X, 0, 2.05), 0)] + teeth + [H.thread(1.53, 6, PITCH, at=(SCREW_X, 0, thread_at))], H.zinc())
    H.carve(o, [H.box(w + 2, 2, 20, H.zinc(), (SCREW_X, -2.5, 0), 0), H.box(w + 2, 4, 6, H.zinc(), (SCREW_X, -2.0, 4.02 + 3), 0)])
    bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.location = (0, 0, 0); return o


def screw(chewed=False):
    """M3 cheese head, 0.5 pitch. Origin at the tip. The slot runs along x."""
    a = H.thread(1.5, 4.5, PITCH, mat=H.zinc()); h = H.turn([(0, 4.2), (1.42, 4.2), (1.42, 4.5), (1.85, 4.5), (1.95, 4.6), (1.95, 5.82), (1.77, 6.0), (0, 6.0)], H.zinc(), name='head')
    H.carve(h, H.box(6, 0.72, 2, H.zinc(), (0, 0, 6.2), 0), H.zinc())
    if chewed:      # the blade has cammed out: the slot's leading edges are torn open, with burrs standing up
        rng = np.random.default_rng(4); jag = lambda s: [(0.2 * s, 0.2 * s)] + [(s * (0.35 + 0.16 * k), s * (0.40 + 0.055 * k + 0.05 * (k % 2) + 0.04 * rng.random())) for k in range(12)] + [(s * 2.3, 0.2 * s)]
        cut = [H.extrude(jag(s), 1.2, H.zinc(), 'z', (0, 0, 6.12)) for s in (1, -1)]
        for c, s in zip(cut, (1, -1)): c.rotation_euler = (s * 0.20, 0, 0)
        H.carve(h, cut, H.zinc()); bits = [h]
        for s in (1, -1):
            for k in range(5):
                t = 0.55 + 0.30 * k + 0.1 * rng.random(); b = H.box(0.26, 0.07 + 0.05 * rng.random(), 0.12 + 0.10 * rng.random(), H.zinc(), (s * t, s * (0.44 + 0.36 * t), 5.98), 0.03); b.rotation_euler = tuple(rng.normal(0, 0.4, 3)); bits.append(b)
        for b in bits[1:]:
            bpy.context.view_layer.objects.active = b
            with bpy.context.temp_override(object=b, active_object=b, selected_objects=[b]): bpy.ops.object.modifier_apply(modifier='bevel')
        bpy.context.view_layer.update(); h = H.join(bits, 'head')
    e = bpy.data.objects.new('screw', None); e['head'] = h.name; bpy.context.collection.objects.link(e); e.location = (SCREW_X, 0, BAR); h.rotation_euler[2] = SLOT
    for o in (a, h): o.parent = e
    return e


def screwdriver():
    """Parallel-tip slotted driver, 0.6 x 3.5, ground from a 3.5 mm shank. Origin at the tip."""
    o = H.rod(1.75, 70, H.steel(), chamfer=0.05); t = [H.extrude([(s * 0.30, -1), (s * 0.30, 1.3), (s * 1.0, 5.0), (s * 1.80, 7.6), (s * 4, 7.6), (s * 4, -1)], 8, H.steel(), 'x') for s in (1, -1)]; H.carve(o, t, H.steel())
    H.smooth(o, 25); return o


SLOT = math.radians(62) + 2 * math.pi * (OPEN - SHUT) / PITCH      # so that the slot ends up facing the viewer when the clamp is tight
cam = H.studio(target=(3.2, 0, 1.9), span=26, view=tuple(VIEW), lens=85, samples=12); bpy.context.scene.view_settings.exposure = 0.35
H.backdrop(VIEW, 34); K.area((-6, -34, -6), (4, 0, 0), 16, 2200, (1.0, 0.95, 0.9)); housing(); bar = H.box(24, 2.8, BAR, H.tin(), (12.5, 0, BAR / 2), 0.08, 'bar')
cg = cage(BAR - 1.0 + OPEN); good = screw(); sd = screwdriver()
sleeve = Sleeve(); held = []


SPAN = 20.5      # the finished picture, 20.5 mm across


def look(span=SPAN, at=(2.0, 0, 2.1)):
    p = np.array(at, float); cam.location = tuple(p + VIEW * span * 85 / 36); K.aim(cam, tuple(p))


def close_to(h, s=None):
    cg.location[2] = -h; (s or good).rotation_euler[2] = -(OPEN - h) / PITCH * 2 * math.pi; return SLOT + (s or good).rotation_euler[2]


def even(x, r=0.2):
    """0 to 1 at a steady speed, with a soft start and stop."""
    x = min(1.0, max(0.0, x)); v = 1 / (1 - r); return v * x * x / (2 * r) if x < r else 1 - v * (1 - x) ** 2 / (2 * r) if x > 1 - r else v * (x - r / 2)


AJAR = 2.25      # the film starts with the clamp opened just wide enough for the copper: 3.6 turns, slow enough to see which way the slot goes even at 12 pictures a second


def film():
    w = Wire(0).run(SHUT); X, r = w.at(OPEN); tubes = H.Tubes(X, r, H.copper()); f = lambda a: a / (N - 1); xs = np.r_[np.linspace(-14, -1.5, 40), np.linspace(-1.5, 0, 81)[1:]]

    def pose(u):
        e = H.ease; go = -11.6 * (1 - e(u, f(3), f(25))); t = even((u - f(34)) / (f(94) - f(34)), 0.13); h = AJAR + (SHUT - AJAR) * t
        pull = sum(e(u, f(a), f(a + 3)) - e(u, f(a + 5), f(a + 8)) for a in (103, 111)); sag = 0.022 - 0.021 * pull
        X, r = w.at(h); X = X.copy(); X[..., 0] += go; X[..., 2] += (outside(X[..., 0], sag) + 1.5 if go else 0); tubes.set(X, r)
        x = xs + go; lo, hi = w.sleeve(xs, h, 0.0); s = outside(x, sag) + 1.5; sleeve.set(x, lo + s, hi + s)
        a = close_to(h); up = 7.5 * (1 - e(u, f(25), f(34))) + 9.0 * e(u, f(95), f(104)); sd.location = (SCREW_X, 0, BAR + 5.2 + up); sd.rotation_euler[2] = a
        k = e(u, 0, f(94)); look(28 - (28 - SPAN) * k, (2.0, 0, 2.1))
    K.run('clamp', N, pose)


def broken(X, r, d, h):
    """Overtightened: the cage's edges have sheared a few strands. Gives every piece its own path, cut ends sprung out of the bundle."""
    x = X[0, :, 0]; M = len(x); out = []; ro = []; jr = int(np.abs(x - (CAGE[1] - 0.05)).argmin()); jl = int(np.abs(x - (CAGE[0] + 0.1)).argmin()); order = np.argsort(X[:, jr, 1]); right = {order[0]: 1.0, order[2]: 0.55, order[5]: 0.8}; left = {}
    if d >= 0: o2 = np.argsort(X[:, jl, 1]); left = {k: a for k, a in zip([i for i in o2 if i not in right][:2], (1.0, 0.7))}
    X = X.copy(); q = np.clip((x - CAGE[1]) / 1.6, 0, 1); X[..., 1] *= 1 + 0.45 * q; X[..., 2] -= 0.10 * q
    def add(P, R):
        t = np.linspace(0, 1, len(P)); n = np.linspace(0, 1, M); out.append(np.stack([np.interp(n, t, P[:, k]) for k in range(3)], -1)); ro.append(np.stack([np.interp(n, t, R[:, k]) for k in range(2)], -1))
    if d < -1: right = {order[0]: 1.0, order[2]: 0.55} if h < 0.7 else {}
    for i in range(16):
        P, R = X[i], r[i]
        if i in left:
            A = P[:jl].copy(); s = np.clip((A[:, 0] - (CAGE[0] - 0.95)) / 0.95, 0, 1) ** 1.6 * left[i]; A[:, 1] -= 0.85 * s; A[:, 2] -= 0.75 * s; add(A, np.full((jl, 2), Rw)); add(P[jl:], R[jl:])
        elif i in right:
            B = P[jr + 1:].copy(); s = np.linspace(0.12, 1, len(B)) * right[i]; B[:, 1] -= 0.70 * s; B[:, 2] -= 0.95 * s; B[:, 0] -= 0.25 * s; add(P[:jr], R[:jr]); add(B, np.full((len(B), 2), Rw))
        else: add(P, R)
    return np.array(out), np.array(ro)


def finished(a):
    d, torque = a
    for o in held: bpy.data.objects.remove(o, do_unlink=True)
    held.clear(); w = Wire(d, torque == 'over'); h = w.least(torque); w.run(h); X, r = w.at(h)
    if torque == 'over': X, r = broken(X, r, d, h)
    held.append(H.Tubes(X, r, H.copper()).ob); x = np.r_[np.linspace(-15, w.xi - 1.5, 40), np.linspace(w.xi - 1.5, w.xi, 81)[1:]] if d >= -1 else np.r_[np.linspace(-15, -0.6, 40), np.linspace(-0.6, w.xi, 81)[1:]]; sleeve.set(x, *w.sleeve(x, h))
    bad = torque == 'over'; H.seen(good, not bad); H.seen(chewed, bad); s = chewed if bad else good; close_to(h, s); bpy.data.objects[s['head']].rotation_euler[2] = math.radians({'loose': 128, 'right': 84, 'over': 64}[torque]) - s.rotation_euler[2]; sd.hide_render = True; look()


if '--stills' in sys.argv:
    chewed = screw(True); H.stills({f"clamp_{'m' if d < 0 else 'p' if d > 0 else ''}{abs(d)}_{t}": (d, t) for d in range(-4, 7) for t in ('loose', 'right', 'over')}, finished)
else: film()
