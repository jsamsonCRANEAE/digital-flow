"""Strip, twist and crimp: the end of one 18 AWG stranded wire, from a square cut to a finished ferrule.

All in mm. x runs along the wire; x = 0 is where the blades cut, the wire ends at x = 8. The ferrule has an 8 mm tin-plated copper barrel (1.9 over, 1.4 bore)
whose flared back end the insulation butts against, inside a 6 mm red collar. So 8 mm of copper fills the barrel and shows just past its end.
"""
import math
import numpy as np
import bpy
import hand as H, kit as K

N, L = 130, 8.0
VIEW = np.array([0.52, -1.0, 0.50]); Ri, Rb, RIDGE = 1.40, 0.62, 1.79      # insulation outside and bore; slope of the blade's bevel
CRIMP, FLAT, RIB = (1.45, 7.35), 0.775, 0.045                              # crimped length of the barrel, half its size across flats, depth of the ribs


class Turned:
    """A turned part along x whose outline may change every frame. set(x, R): x (n,), R (n,) or (n, S) when it is out of round. Repeat a point for a crisp edge."""
    def __init__(self, n, mat, S=96, name='turned'):
        self.a = np.linspace(0, 2 * np.pi, S, endpoint=False); i, j = (q.ravel() for q in np.meshgrid(np.arange(n - 1), np.arange(S), indexing='ij')); k = (j + 1) % S
        self.ob = K.mesh(name, np.zeros((n * S, 3)), np.stack([i * S + j, i * S + k, (i + 1) * S + k, (i + 1) * S + j], -1), mat)
    def set(self, x, R, spin=0.0):
        x, R = np.asarray(x, float), np.asarray(R, float); R = R if R.ndim > 1 else np.repeat(R[:, None], len(self.a), 1); a = self.a + spin
        v = np.stack([np.broadcast_to(x[:, None], R.shape), R * np.cos(a), R * np.sin(a)], -1); me = self.ob.data; me.vertices.foreach_set('co', v.reshape(-1, 3).astype(np.float32).ravel()); me.update()


def loft(rows, mat, name='loft'):
    """A block from outlines at successive x: rows (n, m, 3), closed at both ends."""
    n, m = len(rows), len(rows[0]); f = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)] + [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for r in rows for p in r], [], f); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(mat)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o


# --------------------------------------------------------------- the parts

def tool(): return H.pbr('tool', (0.74, 0.75, 0.77), 0.40, 0.88, bump=0.04, scale=0.8)      # satin ground steel, lighter than H.steel() so that it reads against the bench


def jaw(up):
    """One stripper blade: knife edge at z = 0, a half-round notch that leaves a 1.4 mm hole over 1.2 mm of copper, the next gauges beside it. It swings on a pivot 45 mm behind."""
    pr = [(-0.03, 0), (0.03, 0), (1.15, 2.0), (1.15, 13), (-1.15, 13), (-1.15, 2.0)]; o = H.extrude([(a, up * b) for a, b in pr], 48, tool(), 'y', (0, 21.3, 0), 'jaw'); tools = []
    for y, r in ((0, 0.70), (6.4, 0.92), (13.4, 1.15)): tools.append(H.turn([(0, -3), (r + 3 * RIDGE, -3), (r, 0), (r + 3 * RIDGE, 3), (0, 3)], tool(), (0, y, 0), 'x'))
    H.carve(o, tools, tool()); me = o.data
    for v in me.vertices: v.co.y += 21.3 - 45
    o.location = (0, 45, 0); m = o.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method, m.angle_limit = 0.10, 2, 'ANGLE', math.radians(50); return o


def wave(x):      # ribs across the crimp, 1.18 mm apart: 0 in a valley, 1 on a ridge
    return np.clip(0.5 + 0.9 * np.cos(2 * np.pi * (x - CRIMP[0]) / 1.18 + math.pi), 0, 1)


def die(up):
    """Half of a square crimping die: a ribbed 90 degree V as long as the crimp."""
    xs = np.linspace(CRIMP[0], CRIMP[1], 61); rows = []
    for x in xs:
        v = (FLAT + RIB * wave(x)) * math.sqrt(2); t = 0.22; rows.append([(x, y, up * z) for y, z in [(-2.3, 0.02), (-v, 0.02), (-t, v - t), (t, v - t), (v, 0.02), (2.6, 0.02), (2.6, 2.4), (4.4, 4.6), (4.4, 16), (-3.8, 16), (-3.8, 4.6), (-2.3, 2.4)]])
    o = loft(rows, H.pbr('die', (0.60, 0.61, 0.63), 0.42, 0.88, bump=0.04, scale=0.8), 'die'); H.smooth(o, 30); return o


def barrel(ob, close, spin, dx):
    """The metal sleeve: flared at the back, squeezed square between the dies by `close` 0..1."""
    x = np.r_[np.linspace(0.05, 1.0, 12), np.linspace(1.0, 7.85, 140)[1:]]; ro = np.interp(x, [0.05, 0.55, 1.0], [1.44, 1.05, 0.95]); ri = ro - 0.25; a = ob.a - math.pi / 4; w = np.clip((x - CRIMP[0] + 0.25) / 0.45, 0, 1) * np.clip((CRIMP[1] + 0.25 - x) / 0.45, 0, 1); w = (w * w * (3 - 2 * w)) * close
    f = ro * (1 - w) + (FLAT + RIB * wave(x)) * w; n = 2 + 4.5 * w; se = lambda r, n: r[:, None] * (np.abs(np.cos(a)) ** n[:, None] + np.abs(np.sin(a)) ** n[:, None]) ** (-1 / n[:, None]); Ro, Ri_ = se(f, n), se(f - 0.25 - 0.02 * w, n)
    e = 0.05; X = np.r_[x[0], x, x[-1] + e, x[-1] + e, x[-1] + e, x[-1] + e, x[::-1], x[0]]; R = np.vstack([Ro[:1], Ro, Ro[-1:] - e, Ro[-1:] - e, Ri_[-1:] + e, Ri_[-1:] + e, Ri_[::-1], Ro[:1]]); ob.set(X + dx, R, spin)


COLLAR = K.round_profile([(1.50, -4.95), (1.70, -4.95), (1.70, -0.1), (1.62, 0.25), (1.18, 0.80), (1.12, 1.0), (0.955, 1.0)], 0.10, 4) + [(0.955, 0.98), (1.07, 0.5), (1.47, -0.02), (1.50, -0.4), (1.50, -4.95)]


# ------------------------------------------------------------- the wire

rng = np.random.default_rng(3); SX = np.linspace(-0.6, L, 90); LOOSE = rng.uniform(0.55, 1.25, 16); WAVE = rng.uniform(-1, 1, (16, 2)); LOOSE[:5] *= 0.8
def strands(open_, twist, spin, tight=0.0):
    """`open_` 1: sprung slightly apart towards the end. `twist` in radians at the end, on top of the wire's own lay."""
    q = np.clip(SX / L, 0, 1); a = 2 * np.pi * SX / 16 + twist * q + spin; r0 = np.hypot(*H.LAY16.T); a0 = np.arctan2(H.LAY16[:, 1], H.LAY16[:, 0]); g = open_ * q ** 1.7
    R = r0[:, None] * (1 + 0.75 * g * LOOSE[:, None]) * (1 - tight * 0.05 * q) ; A = a0[:, None] + a + 0.25 * g * WAVE[:, :1]
    return np.stack([np.broadcast_to(SX, R.shape), R * np.cos(A), R * np.sin(A) - 0.0], -1)


def insulation(ob, x0, x1, c0, c1, dx=0.0, spin=0.0):
    """Blue PVC from x0 to x1; c0 and c1 say how far a blade has parted that end (0 square, 1 cut to the copper)."""
    d0, d1 = (0.0005 if c < 0 else 0.03 + 0.67 * c for c in (c0, c1)); w = lambda d: d / RIDGE      # below 0: not cut yet, no seam
    x = [x0, x0, x0, x0 + w(d0), x0 + w(d0), x1 - w(d1), x1 - w(d1), x1, x1, x1, x1, x0]; r = [Rb, Rb, Ri - d0, Ri, Ri, Ri, Ri, Ri - d1, Ri - d1, Rb, Rb, Rb]
    ob.set(np.array(x) + dx, r, spin)


cam = H.studio(target=(2.6, 0, 0), span=22, view=tuple(VIEW), lens=85, samples=12); bpy.context.scene.view_settings.exposure = 0.30; H.bench(-10); K.area((34, -26, 6), (3, 0, 0), 26, 5200, (0.95, 0.97, 1.0))
VIEW /= np.linalg.norm(VIEW)
wire, slug = Turned(12, H.pvc(), name='wire'), Turned(12, H.pvc(), name='slug'); copper = H.Tubes(strands(0, 0, 0), 0.127, H.copper(), 12, 'copper')
jaws = [jaw(1), jaw(-1)]; dies = [die(1), die(-1)]; tube = Turned(161, H.tin(), 96, 'barrel'); collar = H.turn(COLLAR, H.pbr('collar', (0.50, 0.018, 0.014), 0.33, coat=0.3), axis='x', deg=30)


def pose(u):
    f = u * (N - 1); e = lambda a, b: H.ease(f, a, b)
    shut = e(3, 17); pull = 21 * max(0, (f - 21) / 21) ** 1.8 if f < 60 else 99; cut = np.clip(1 - (1 - shut) * 6.0 / 0.7, 0, 1)
    for j, s in zip(jaws, (1, -1)): j.rotation_euler[0] = -s * (1 - shut) * math.atan(6.0 / 45); j.location[0] = pull; H.seen(j, f < 46)
    loose = 1 - e(41, 59); spin = -math.pi / 2 * e(101, 118); mend = cut * (1 - min(1, pull / 2.0))
    begun = cut > 0; insulation(wire, -40, 0, 0, mend if begun else -1); insulation(slug, 0, L, mend if begun else -1, 0, pull); H.seen(slug.ob, f < 46)
    copper.set(strands(e(32, 40) * loose, -0.75 * e(32, 40) * loose + 1.7 * e(41, 59), spin, e(41, 59)))
    slide = 17.0 * (1 - e(57, 75)); H.seen(collar, f > 55); H.seen(tube.ob, f > 55); collar.location[0] = slide; gap = 9.0 * (1 - e(74, 88)) + 9.0 * e(91, 102); close = 1.0 if f > 89 else float(np.clip(1 - gap / math.sqrt(2) / (0.95 - FLAT), 0, 1))
    barrel(tube, close, spin, slide)
    for d, s in zip(dies, (1, -1)): d.location[2] = s * gap; H.seen(d, 72 < f < 104)
    k = e(0, 117); p = np.array([3.2 - 1.3 * k, 0, 0.0]); cam.location = tuple(p + VIEW * (23.5 - 4.0 * k) * 85 / 36); K.aim(cam, tuple(p))


K.run('strip', N, pose)
