"""Seal a cable into the box: a nylon gland in a 1/2 inch knockout (22.2 mm hole), sawn in half along its axis. The cable is left whole.

All in mm. x runs along the cable, from outside (left) into the box (right); the wall's painted outer face is x = 0. Clockwise turns of the domed nut run it
on 2 mm a turn (the coarse moulded thread of a nylon gland); its cone then pushes the ring of fingers in, and they squeeze the rubber sleeve on to the 9 mm jacket.
The saw plane is y = 0 and stays put while the nut turns through it.
"""
import math, sys
import numpy as np
import bpy
import hand as H, kit as K

N = 126
VIEW = np.array([-0.34, -1.0, 0.27]); VIEW /= np.linalg.norm(VIEW)
WALL, HOLE, RJ, RC = 1.5, 11.1, 4.5, 1.4                 # wall, knockout radius, jacket radius, core radius
END, INSIDE = 13.4, 20.4                                 # end of the gland's body, end of the jacket: 7 mm past it
TRAVEL, PITCH = 3.0, 2.0                                 # in the film the domed nut runs on 3 mm, a turn and a half
TIP, ROOT, BORE = -24.5, -16.2, 5.3                      # clamping fingers, open bore of the rubber


# ------------------------------------------------------------- half turned parts

class Sector:
    """A turned part between two angles about x, both cut faces closed. Angle 0 points up, pi down, the back of the part lies between. The outline (n points, closed) may vary with angle and time."""
    def __init__(self, n, S, mat, a=None, b=None, name='sector'):
        m = S + 1; f = [(j * m + i, j * m + i + 1, (j + 1) % n * m + i + 1, (j + 1) % n * m + i) for j in range(n) for i in range(S)] + [tuple(n * m + j for j in range(n)), tuple(n * m + n + j for j in range(n))]
        me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, 0)] * (n * m + 2 * n), [], f); self.ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(self.ob); self.fresh = True
        for q in (mat, a or H.cut(), b or a or H.cut()): me.materials.append(q)
        me.polygons[-2].material_index, me.polygons[-1].material_index = 1, 2; me.update()
    def set(self, x, R, th):
        x = np.asarray(x, float); X = np.broadcast_to(x[:, None] if x.ndim < 2 else x, R.shape); th = np.broadcast_to(th, R.shape); v = np.stack([X, R * np.sin(th), R * np.cos(th)], -1); v = np.concatenate([v.reshape(-1, 3), v[:, 0], v[:, -1]])
        me = self.ob.data; me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()
        if self.fresh: self.fresh = False; H.smooth(self.ob, 32)


TH = np.linspace(0, math.pi, 121)

def vee(x, major, pitch, depth, th=TH):
    """Radius of a right-hand thread fixed in space, at x along it and angle th."""
    f = np.abs((np.asarray(x)[:, None] / pitch + th[None] / (2 * np.pi)) % 1 * 2 - 1); return major - depth * np.clip((f - 0.12) / 0.72, 0, 1)

def hexa(af, turn=0.0, th=TH): return af / 2 / np.cos((th + turn + math.pi / 6) % (math.pi / 3) - math.pi / 6)
def flat(r): return np.full((1, len(TH)), float(r))
def line(x0, x1, step): return np.linspace(x0, x1, int(abs(x1 - x0) / step) + 1)


def outline(parts):
    """Join pieces [(x or list, radius or rows)] into one closed outline."""
    X, R = [], []
    for x, r in parts:
        x = np.atleast_1d(np.asarray(x, float)); r = np.asarray(r, float); X.append(x); R.append(np.broadcast_to(r[:, None], (len(x), len(TH))) if r.ndim == 1 and len(r) == len(x) and len(x) != len(TH) else np.broadcast_to(r, (len(x), len(TH))))
    return np.concatenate(X), np.vstack(R)


def upper(x): return vee(x, 10.0, PITCH, 0.95)          # the thread under the domed nut
def lower(x): return vee(x, 10.55, 25.4 / 14, 1.15)     # 1/2 inch, 14 threads to the inch
def cone(x): return np.interp(x, [-26.6, -20.5], [6.6, 9.6])     # inside of the dome, with the nut home


def body():
    a, b = line(-16.2, -7.4, PITCH / 9), line(-1.6, END, 25.4 / 14 / 9); h = hexa(27, 0.12); ch = np.minimum(h, 13.9); env = lambda x, r, e: np.minimum(r, (r.max() - np.clip(1.0 - np.abs(x - e), 0, 1))[:, None])
    x, R = outline([(a, env(a, upper(a), -16.2)), (-7.4, ch), (-6.9, h), (-2.1, h), (-1.6, ch), (b, env(b, lower(b), END)), (END, 7.3), (END - 0.5, 6.7), (-13.4, 6.7), (-13.4, 7.92), (-16.2, 7.92)])
    o = Sector(len(x), 120, NYLON, name='body'); o.set(x, R, TH); return o


def locknut():
    a = line(1.6, 7.2, 25.4 / 14 / 9)[::-1]; h = hexa(27, 0.35); ch = np.minimum(h, 13.9)
    x, R = outline([(1.5, 14.6), (2.7, 14.6), (2.9, 14.3), (2.9, h), (6.7, h), (7.2, ch), (a, lower(a) + 0.16)]); o = Sector(len(x), 120, NYLON, NUTCUT, name='locknut'); o.set(x, R, TH); return o


class Dome:
    def __init__(self):
        self.a = line(-17.0, -8.2, PITCH / 9); self.ob = None
    def set(self, off):
        """`off` <= 0: how far short of home. The hexagon turns clockwise seen from outside, the thread keeps to the body's thread."""
        h = hexa(27, 2 * math.pi * off / PITCH + 0.12); ch = np.minimum(h, 13.7); q = np.linspace(0, 1, 13)[1:-1]; w = np.array([[-18.6, 13.35], [-22.5, 13.1], [-26.6, 10.6], [-27.5, 7.3]]); c = (1 - q)[:, None] ** 3 * w[0] + 3 * (q * (1 - q) ** 2)[:, None] * w[1] + 3 * (q ** 2 * (1 - q))[:, None] * w[2] + (q ** 3)[:, None] * w[3]
        x, R = outline([(-8.2, ch), (-8.7, h), (-17.6, h), (-18.6, np.minimum(h, 13.35)), (c[:, 0], c[:, 1]), (-27.5, 7.0), (-27.2, 6.7), (-26.6, 6.6), (line(-26.5, -20.5, 0.5), cone(line(-26.5, -20.5, 0.5))), (-17.05, 9.6)]); a = self.a
        X = np.r_[x, a] + off; Rt = np.vstack([R, upper(a + off) + 0.16])
        if self.ob is None: self.ob = Sector(len(X), 120, NYLON2, NUTCUT, name='dome')
        self.ob.set(X, Rt, TH)


def squeeze(off):
    """How far the cone has pushed the finger tips in."""
    return float(max(0, 8.85 - cone(TIP - off + 0.45)))


def bend(x, D): return D * np.clip((ROOT + 0.4 - x) / (ROOT + 0.4 - TIP), 0, 1.05) ** 0.9


class Fingers:
    """Twelve fingers in the ring; the saw goes through the middle of two of them."""
    K = 12
    def __init__(self):
        self.x = np.r_[line(ROOT, TIP + 0.9, 0.6), TIP + 0.35, TIP, TIP, line(TIP, ROOT, 0.6)]; m = len(line(ROOT, TIP + 0.9, 0.6)); self.r = np.r_[np.full(m, 9.0), 8.72, 8.35, 7.95, np.full(len(line(TIP, ROOT, 0.6)), 7.92)]; self.p = []
        for k in range(self.K // 2 + 1): self.p.append(Sector(len(self.x), 14, NYLON, H.cut() if k == 0 else NYLON, H.cut() if k == self.K // 2 else NYLON, 'finger'))
    def set(self, D):
        x, r = self.x, self.r - bend(self.x, D); w = 1.95 * 8.4 / (8.4 - bend(x, D)) / 8.4
        for k, p in enumerate(self.p):
            c = math.pi * k / (self.K // 2); a, b = (0 if k == 0 else -1), (0 if k == self.K // 2 else 1); s = np.linspace(a, b, 15); p.set(x, np.repeat(r[:, None], 15, 1), c + w[:, None] * s[None])


class Rubber:
    """The sleeve keeps its volume: pushed in from outside it closes on whatever is inside it."""
    def __init__(self):
        self.xo = line(-13.55, -24.2, 0.35); self.ob = Sector(2 * len(self.xo), 120, H.rubber(), SOFT, name='rubber')
    def set(self, D, core):
        xo = self.xo; ro = 7.90 - bend(xo, D); free = np.sqrt(np.maximum(0.2, ro ** 2 - (7.90 ** 2 - BORE ** 2))); s = 0.10; ri = core + s * np.logaddexp(0, (free - core) / s) - s * math.log(2) * np.exp(-np.maximum(0, free - core) / s); over = np.maximum(0, core - free)
        xi = xo.copy(); e = np.clip((-22.0 - xo) / 2.2, 0, 1) ** 2; push = 0.45 * min(1, over.max()); r = lambda x: 0.35 * np.clip(1 - np.abs(x - np.array([-13.55, -24.2])[:, None]).min(0) / 0.4, 0, 1); X = np.r_[xo - e * push * 0.4, (xi - e * push)[::-1]]; R = np.r_[ro - r(xo), (ri + r(xo))[::-1]]
        self.ob.set(X, np.repeat(R[:, None], 121, 1), TH)


# --------------------------------------------------------------- the cable

class Cable:
    """Grey jacket over three 18 AWG cores, black, white and green with a yellow stripe. `end` is where the jacket stops when the cable is home."""
    def __init__(self, end=INSIDE, tail=26.0):
        self.end, self.tail = end, tail; self.xj = np.r_[np.linspace(-75, end - 0.25, 150), end - 0.06, end]; self.n = 110
        self.j = H.Tubes(self.path(self.xj, 0)[None], 4.5, JACKET, 64, 'jacket'); c = self.cores(0, end); self.c = H.Tubes(c[:2], RC, [H.pvc((0.72, 0.72, 0.69)), H.pvc((0.012, 0.012, 0.014))], 28, 'cores')
        self.g = H.Tubes(c[2:], RC, H.pvc((0.02, 0.23, 0.045)), 28, 'earth'); self.g.ob.data.materials.append(H.pvc((0.75, 0.52, 0.02))); k = np.arange(len(self.g.ob.data.polygons)) % 28; self.g.ob.data.polygons.foreach_set('material_index', ((k % 14) < 5).astype(np.int32))
        self.t = H.Tubes(self.tips(c), 0.60, H.copper(), 24, 'copper'); self.obs = [self.j.ob, self.c.ob, self.g.ob, self.t.ob]
    def tips(self, c): d = c[:, -1] - c[:, -2]; d /= np.linalg.norm(d, axis=1)[:, None]; return np.stack([c[:, -1] - d, c[:, -1] - 0.5 * d, c[:, -1] + 0.03 * d], 1)      # the sawn copper at the end of each core
    def path(self, x, pull, low=0.0):
        return np.stack([x, 0 * x, low - 0.010 * (1 - pull) * np.maximum(0, -29 - x) ** 2], -1)
    def cores(self, off, end, pull=0.0, low=0.0):
        x = np.linspace(end - 1.0, INSIDE + self.tail, self.n) + off; s = np.maximum(0, x - max(END + 1, end + off)); out = []
        for a0, dy, dz in ((60, 0.4, 0.95), (180, 0.0, -0.85), (300, -0.6, 0.05)):      # white behind, black below, green/yellow in front
            a = math.radians(a0) + 0.02 * (x - off - end); g = 7.5 * (s / 26) ** 1.6; r = RC / math.sin(math.pi / 3) * (1 + 0.10 * np.clip(s / 4, 0, 1)); P = self.path(x, pull, low); P[:, 1] += r * np.sin(a) + dy * g; P[:, 2] += r * np.cos(a) + dz * g; out.append(P)
        return np.array(out)
    def set(self, off=0.0, pull=0.0, neck=0.0, low=0.0):
        x = self.xj; r = np.full(len(x), RJ) - neck * np.exp(-((x + off + 21.8) / 2.6) ** 4); r[-1] -= 0.25; self.j.set(self.path(x + off, pull, low)[None], r[None]); c = self.cores(off, self.end, pull, low); self.c.set(c[:2], RC); self.g.set(c[2:], RC); self.t.set(self.tips(c), 0.60)


cam = H.studio(target=(-4, 0, 0), span=68, view=tuple(VIEW), lens=85, samples=12); bpy.context.scene.view_settings.exposure = 0.35; H.backdrop(VIEW, 90); K.area((-10, -95, -55), (-6, 0, 0), 40, 16000, (1.0, 0.96, 0.92))
NYLON, NYLON2, JACKET = H.plastic((0.50, 0.52, 0.53)), H.plastic((0.42, 0.44, 0.455)), H.pvc((0.20, 0.215, 0.23)); SOFT, NUTCUT = H.cut((0.115, 0.010, 0.008)), H.cut((0.36, 0.024, 0.015))      # the nuts and the rubber a shade darker, so that part can be told from part
w = H.box(WALL, 200, 200, H.paint(), (WALL / 2, 0, 0), 0, 'wall'); H.carve(w, H.rod(HOLE, 10, H.paint(), (-4, 0, 0), 'x', seg=128), H.paint()); H.half(w, 'y', 1, 0.0, 600)
body(); locknut(); seal = Sector(8, 120, H.rubber(), SOFT, name='washer'); seal.set(*outline([(-1.6, 10.7), (-1.6, 13.3), (-1.45, 13.65), (-0.15, 13.65), (0, 13.3), (0, 10.7), (-0.3, 10.6), (-1.3, 10.6)]), TH)
dome, fingers, rubber = Dome(), Fingers(), Rubber()


def close_to(off, core=RJ):
    D = squeeze(off); dome.set(off); fingers.set(D); rubber.set(D, core); return D


def look(span=66, at=(-4.5, 0, 0)):
    p = np.array(at, float); cam.location = tuple(p + VIEW * span * 85 / 36); K.aim(cam, tuple(p))


def even(x, r=0.2):
    """0 to 1 at a steady speed, with a soft start and stop."""
    x = min(1.0, max(0.0, x)); v = 1 / (1 - r); return v * x * x / (2 * r) if x < r else 1 - v * (1 - x) ** 2 / (2 * r) if x > 1 - r else v * (x - r / 2)


def film():
    c = Cable()
    def pose(u):
        f = u * (N - 1); e = lambda a, b: H.ease(f, a, b); off = -TRAVEL * (1 - even((f - 40) / 54, 0.15)); D = close_to(off)
        c.set(-78 * (1 - e(3, 37)), sum(e(a, a + 3) - e(a + 5, a + 8) for a in (99, 107)), 0.10 * H.ease(off, -1.0, 0)); look(68 - 5 * e(0, 90), (-4.0 - 1.5 * e(0, 90), 0, 0))
    K.run('gland', N, pose)


def finished(a):
    for o in list(held): bpy.data.objects.remove(o, do_unlink=True)
    held.clear(); c = Cable(-25.4 if a == 'short' else INSIDE, 26.0); held.extend(c.obs)
    if a == 'loose': close_to(-4.5); c.set(0, 0, 0, -(BORE - RJ) - 0.02)
    elif a == 'short': close_to(PITCH / 3, RC * (1 + 1 / math.sin(math.pi / 3)) + 0.02); c.set()      # nothing solid inside the rubber, so the nut runs on until it all but meets the body
    else: close_to(0.0); c.set(neck=0.10)
    look(63, (-5.5, 0, 0))


held = []
if '--stills' in sys.argv: H.stills({'gland_' + k: k for k in ('right', 'loose', 'short')}, finished)
else: film()
