"""Punch a 22 mm hole: mark, pilot, pull the punch through, deburr, fit the operator.

The door stands upright and is sawn off through the middle of the hole, at y = 0; the half beyond the cut is kept. x runs from the front (x < 0, painted,
towards the left of the picture) to the back; the front face is x = 0 and the back face x = 1.5. z is up. Tools stay whole, the door and what is fitted in it are cut.
With --stills the same view shows the finished operator in five different holes.
"""
import math, sys
import bpy, bmesh
import numpy as np
import hand as H, kit as K

N = 150
HOLDS = [(141, 149)]                                                 # frames in which nothing moves
VIEW, TARGET, SPAN = (-0.92, -1.0, 0.46), (-1.5, 0, 0), 88
T, HOLE, PILOT = 1.5, 11.25, 5.0                                     # door thickness, radius of the finished hole, radius of the pilot for a 9.5 mm draw stud
DOOR_Y, DOOR_Z = 135, 75                                             # how far the door runs; all of it ends outside the picture
HALF = np.radians(np.linspace(-90, 90, 73))

cam = H.studio(target=TARGET, span=SPAN, view=VIEW, samples=10)
H.backdrop(VIEW, 190)
K.area((-130, -40, 40), (0, 20, 0), 70, 120000, (1.0, 0.97, 0.93))         # the front of the door looks this way

RED, PAINT, STEEL, ZINC, BLACK = H.cut(), H.paint((0.62, 0.65, 0.66)), H.steel(), H.zinc(), H.rubber()
RAW = H.pbr('raw', (0.62, 0.63, 0.65), 0.32, 0.85); GOLD = H.pbr('tin coated', (0.72, 0.50, 0.17), 0.28, 1.0); DARK = H.pbr('blacked', (0.09, 0.095, 0.10), 0.38, 0.7)
CHROME, CAP = H.pbr('chrome', (0.62, 0.64, 0.66), 0.20, 1.0), H.plastic((0.02, 0.13, 0.46))


class Sweep:
    """A closed outline (x, r) carried round the x axis, half way with sawn faces at y = 0 or all the way. The outline may differ at every angle and change every frame.
    `mats` names a material for each side of the outline; sides that lie on the axis are left out. `saw` sets the sawn face back a little, so that its edge shows against the door's."""
    def __init__(self, X, R, mats, phi=HALF, sign=1, sawn=RED, full=False, name='sweep', saw=0.0):
        self.phi, self.sign, self.saw, X, R = np.asarray(phi), sign, None if full else saw, np.atleast_2d(X), np.atleast_2d(R); n, m = len(phi), X.shape[1]; self.n, self.m = n, m; F, M = [], []
        uniq = []; mats = mats if isinstance(mats, (list, tuple)) else [mats] * m
        for q in [*mats, sawn]:
            if q not in uniq: uniq.append(q)
        axis = (R < 1e-6).all(0)
        for k in range(m):
            k1 = (k + 1) % m
            if axis[k] and axis[k1]: continue
            for i in range(n if full else n - 1): j = (i + 1) % n; F.append((i * m + k, i * m + k1, j * m + k1, j * m + k)); M.append(uniq.index(mats[k]))
        if not full: F += [tuple(range(m)), tuple((n - 1) * m + k for k in range(m))[::-1]]; M += [uniq.index(sawn)] * 2
        me = bpy.data.meshes.new(name); me.from_pydata(self.points(X, R).tolist(), [], F); [me.materials.append(q) for q in uniq]; me.polygons.foreach_set('material_index', np.array(M, np.int32)); me.update()
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); smooth = [len(p.vertices) == 4 for p in me.polygons]; me.polygons.foreach_set('use_smooth', smooth)
        self.ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(self.ob); self.crisp(X, R)

    def points(self, X, R):
        X, R = (np.broadcast_to(np.atleast_2d(q), (len(self.phi), np.atleast_2d(q).shape[1])) for q in (X, R)); c, s = np.cos(self.phi)[:, None], np.sin(self.phi)[:, None]; c = np.where(np.abs(c) < 1e-9, 0, c)
        y = R * c if self.saw is None else np.maximum(self.saw, R * c); return np.stack([X, self.sign * y, R * s], -1).reshape(-1, 3)

    def crisp(self, X, R):
        """Edges where the outline itself turns sharply stay sharp; along the turn everything is smooth."""
        x, r = np.atleast_2d(X)[0], np.atleast_2d(R)[0]; P = np.stack([x, r], -1); a, b = P - np.roll(P, 1, 0), np.roll(P, -1, 0) - P; g = np.abs(np.cross(np.c_[a, 0 * x], np.c_[b, 0 * x])[:, 2]); d = (a * b).sum(1); bend = np.degrees(np.arctan2(g, d)) > 28
        me = self.ob.data; e = np.zeros(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); same = (e[:, 0] % self.m) == (e[:, 1] % self.m); sharp = same & bend[e[:, 0] % self.m]
        at = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); at.data.foreach_set('value', sharp); me.update()

    def set(self, X, R): me = self.ob.data; me.vertices.foreach_set('co', self.points(np.asarray(X, float), np.asarray(R, float)).astype(np.float32).ravel()); me.update()


def group(name, *obs):
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    for o in obs: o = o.ob if isinstance(o, Sweep) else o; o.parent = e
    return e


def spun(points, mat, phi=HALF, **k):
    """A cut-open turned part from its outline [(x, r), ...]."""
    p = np.array(points, float); return Sweep(p[:, 0], p[:, 1], mat, phi, **k)


def arc(cx, cr, r, a, b, n=6): return [(cx + r * math.cos(math.radians(t)), cr + r * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]


def lying(o, x=0.0): o.rotation_euler = (0, math.pi / 2, 0); o.location = (x, 0, 0); return o                                    # turn a part made along z so that it runs along x


# -------------------------------------------------------------- the door
DEPTHS = np.r_[0.0, 0.0, 0.03, np.linspace(0.06, T, 22)]


class Door:
    def __init__(self):
        self.halves = [Sweep(*self.outline(np.zeros((len(HALF), len(DEPTHS))), DOOR_Y), [PAINT] + [RAW] * (len(DEPTHS) - 1) + [PAINT, RED], HALF, s, name='door') for s in (1, -1)]

    def outline(self, hole, wide):
        """hole: radius at each angle and depth."""
        c, s = np.abs(np.cos(HALF)) + 1e-9, np.abs(np.sin(HALF)) + 1e-9; out = np.minimum(wide / c, DOOR_Z / s)[:, None]; hole = np.minimum(hole, out * 0.97)
        return np.hstack([0 * out, np.broadcast_to(DEPTHS, hole.shape), 0 * out + T]), np.hstack([out, hole, out])

    def set(self, hole, wide=0.0):
        """`wide` is how much of the near half is still there."""
        hole = np.broadcast_to(hole, (len(HALF), len(DEPTHS))); self.halves[0].set(*self.outline(hole, DOOR_Y)); H.seen(self.halves[1].ob, wide > 1.5)
        if wide > 1.5: self.halves[1].set(*self.outline(hole, wide))


door = Door()
MARK = 12.5                                                          # the scribed cross stays inside what the bezel will cover
ink = H.pbr('scribe', (0.03, 0.035, 0.04), 0.6); lines = [H.box(1, 1, 1, ink, bevel=0, name='scribe') for _ in range(4)]


def scribe(r, wide):
    """The four arms of the cross, from the edge of the hole outwards."""
    for o, (y, z) in zip(lines, ((1, 0), (0, 1), (0, -1), (-1, 0))):
        L = MARK - r if y >= 0 else min(MARK, wide) - r; on = r < 6 and L > 0.1; H.seen(o, on)
        if not on: continue
        w0 = 0.0 if wide <= 0.13 else -0.13
        if z: o.scale, o.location = (0.02, 0.13 - w0, L), (-0.005, (0.13 + w0) / 2, z * (r + L / 2))
        else: o.scale, o.location = (0.02, L, 0.26), (-0.005, y * (r + L / 2), 0)


rough = 0.72 + 0.28 * np.sin(HALF * 17) * np.cos(HALF * 29 + 1) + 0.18 * np.sin(HALF * 53)


def burr_shape(h):
    h = np.broadcast_to(h, HALF.shape); z = 0 * h; on = np.clip(h / 0.05, 0, 1)
    return np.stack([z + 0.02, -h, -h * 0.9, z + 0.02], -1), np.stack([z + HOLE + 0.002, HOLE + 0.05 + z, HOLE + 0.14 * on, HOLE + 0.42 * on + 0.003], -1)


burr = Sweep(*burr_shape(0 * HALF + 0.5), [RAW, RAW, RAW, RED], name='burr')

# ---------------------------------------------------- marking and drilling
DIMPLE = 0.6                                                         # deep, and 1.7 mm across
marker = group('marker', H.turn([(0, 0), (0.95, 0.665), (2.6, 13), (2.6, 20), (4.4, 23), (4.4, 25), (6, 26)] + [q for i in range(26) for q in ((6.0, 26 + 2 * i), (5.75, 27 + 2 * i))] + [(6, 78), (0, 78)], STEEL, axis='-x'))

STEPS = [(0, 0), (1.2, 2.0)] + [q for i in range(8) for q in ((4.5 + 4.5 * i, 2.0 + i), (5.5 + 4.5 * i, 3.0 + i))] + [(41.5, 10.0)]   # distance from the tip, radius: 4 to 20 mm in 2 mm steps
bit = lambda d: np.interp(d, *zip(*STEPS), left=0)
FED = 17.0                                                           # how far the tip goes past the front face: the 10 mm step stands in the sheet, the 12 mm step does not reach it


def step_bit():
    o = H.turn([(r, d) for d, r in STEPS] + [(4.0, 42.2), (4.0, 70), (0, 70)], GOLD, seg=128, deg=25)
    wedge = [(-0.6, -0.55), (13, -0.55), (13, -9), (3.4, -13)]; cut = [H.extrude(H.rounded(p, [0.6, 0, 0, 0]), 60, GOLD, 'z', (0, 0, 12)) for p in (wedge, [(-a, -b) for a, b in wedge])]
    H.carve(o, cut, GOLD); H.smooth(o, 25); o.rotation_euler = (0, -math.pi / 2, 0)
    c = H.turn([(4.3, 58), (7.5, 58), (15, 70), (18, 72), (18, 110), (0, 110), (0, 60), (4.3, 60)], DARK, axis='-x'); jaws = []
    for i in range(3): j = H.box(7, 5.5, 3.2, STEEL, (-55.8, 0, 0), 0.4); j.location = (-55.8, 0, 0); jaws.append(j); a = 2 * math.pi * i / 3; j.location = (-55.8, 5.2 * math.cos(a), 5.2 * math.sin(a)); j.rotation_euler = (a, 0, 0)
    return group('bit', o, c, *jaws)


drill = step_bit()

# ----------------------------------------------------- the knockout punch
PR, SADDLE, BODY = 11.20, 4.5, 19.0                                  # punch radius, how far the two points lead the hollows, length
CUP, FLOOR, CUP_R = 20.0, 7.0, 16.0                                  # die cup: height, thickness of its floor, outside radius. Its bore is 22.7 mm
LEAD = 25.4 / 16                                                     # 3/8-16 draw stud
FREE_END = 3.0                                                       # stud showing past the nut at the start
saddle = lambda z: SADDLE * (1 - (np.abs(z) / PR) ** 1.7)
ROUND = np.linspace(0, 2 * np.pi, 144, endpoint=False)


def punch_body():
    """Cutting points at the top and the bottom, hollows between them, ground back from a sharp outer edge."""
    s = saddle(PR * np.sin(ROUND)); o = 0 * s; q = [(s, PR), (s + 1.1, 8.4), (o + SADDLE + 2.2, 7.6), (o + SADDLE + 2.2, 4.85), (o + BODY, 4.85), (o + BODY, PR - 0.8), (o + BODY - 0.8, PR)]
    return Sweep(np.stack([a for a, _ in q], -1), np.stack([o + b for _, b in q], -1), STEEL, ROUND, full=True, name='punch')


def hexagon(af, h, x, mat, name='nut', bore=0.0):
    """Six flats, chamfered on both ends, from x to x + h."""
    r = af / math.sqrt(3); o = H.extrude([(r * math.cos(a), r * math.sin(a)) for a in np.radians(range(0, 360, 60))], h, mat, 'x', (x + h / 2, 0, 0), name)
    a = af / 2 - 0.2; k = (r + 0.4 - a) * 0.5; c = H.turn([(0, -0.5), (a - k, -0.5), (r + 0.4, 1.0), (r + 0.4, h - 1.0), (a - k, h + 0.5), (0, h + 0.5)], mat, (x, 0, 0), 'x', 96); H.carve(o, c, mat, 'INTERSECT')
    if bore: H.carve(o, H.rod(bore, h + 4, mat, (x - 2, 0, 0), 'x'), mat)
    return H.smooth(o, 20)


NUT = 8.0; STUD = BODY + T + CUP + 1.5 + NUT + FREE_END              # from the back of the punch to the free end, when the points touch the door
stud = lying(H.thread(4.75, STUD - 0.05, LEAD, mat=ZINC, seg=48, chamfer=0.6), BODY - STUD)
ram = group('ram', punch_body(), stud, hexagon(14, 6, BODY, DARK, 'head'))                        # punch, stud and its head travel together
cup = group('cup', spun([(0, 11.35), (0, CUP_R - 0.4), (-0.4, CUP_R), (-CUP + 1.2, CUP_R), (-CUP, CUP_R - 1.2), (-CUP, 5.1), (-CUP + FLOOR, 5.1), (-CUP + FLOOR, 11.35)], STEEL, saw=0.5), H.ring(9.6, 5.0, 1.5, DARK, (-CUP - 1.5, 0, 0), 'x', 0.3))
nut = group('nut', hexagon(17, NUT, -NUT, H.pbr('plated', (0.46, 0.48, 0.50), 0.36, 0.85), bore=4.3))


def socket_wrench():
    """A deep 17 mm socket on its square extension. Its mouth is at x = 0 and it covers the nut."""
    o = H.turn([(9.95, 0), (11.6, 0), (12, 0.5), (12, 21), (11.3, 22), (11.3, 24), (12, 25), (12, 44), (11, 45.5), (4.0, 45.5), (4.0, 24), (9.95, 24)], H.pbr('chrome', (0, 0, 0)), axis='-x', seg=96)
    H.smooth(o, 28); bar = H.box(70, 9.5, 9.5, CHROME, (-78, 0, 0), 0.6); ribs = []
    for a in np.radians(np.arange(0, 360, 72)): g = H.box(17, 1.5, 1.0, CHROME, (-12, -11.9 * math.sin(a), 11.9 * math.cos(a)), 0.35); g.rotation_euler = (a, 0, 0); ribs.append(g)
    return group('socket', o, bar, *ribs)


socket = socket_wrench()
SR = np.r_[np.linspace(PILOT, PR - 0.02, 9)]


def slug_shape(p):
    """The disc that is being cut out. The points of the punch bend its two ends into the die first."""
    z = SR[None] * np.sin(HALF)[:, None]; push = np.maximum(0, T - (p + saddle(z))); back = T - push; return np.hstack([back - T, back[:, ::-1]]), np.broadcast_to(np.r_[SR, SR[::-1]], (len(HALF), 2 * len(SR)))


slug = Sweep(*slug_shape(T), [PAINT] * (len(SR) - 1) + [RAW] + [PAINT] * (len(SR) - 1) + [RAW], name='slug')
THROUGH = -SADDLE - 0.6                                              # the hollows stand 0.6 mm proud of the front face: the slug is free all round
PULL = T - THROUGH

# --------------------------------------------------------------- deburring
RB = 1.15; blade_mid = np.array((-RB / math.sqrt(2), HOLE - RB / math.sqrt(2)))                    # the blade lies at 45 degrees against the front edge
way = [(-30, 9.6), (-18, 9.6), (-12, 10.0), (-7.5, 12.6), *(tuple(blade_mid + d * np.array((1, -1)) / math.sqrt(2)) for d in (-4.6, -2.5, 0, 2.5, 4.6)), (4.4, 6.6)]
scraper = group('scraper', K.tube('blade', K.smooth_path([(a, 0, b - 9.6) for a, b in way], 90), RB, STEEL, 20),
                H.turn([(0, 22), (3.2, 22), (4.2, 24), (4.2, 30), (6.8, 33), (7.2, 50), (6.4, 74), (7.2, 100), (0, 104)], H.pbr('grip2', (0.02, 0.022, 0.025), 0.45), axis='-x'))

# ------------------------------------------------------------ the operator
PITCH, TR, THREADED, TAIL = 1.5, 10.95, 5.6, 15.0                    # M22 x 1.5 body, how far its thread runs behind the door's front face when fitted, end of the body
SOFT, FIRM = 1.5, 1.1                                                # the gasket before and after it is pulled down


def shell():
    """Bezel and body in one: 30 mm across in front, M22 thread behind, cut in half. A web carries the return spring."""
    k = np.arange(0, THREADED + FIRM, PITCH / 6); prof = lambda a: [(x, TR - 0.85 * min(1, max(0, (abs(((x / PITCH - a / (2 * math.pi)) % 1) * 2 - 1) - 0.12) / 0.7))) for x in k - FIRM]
    rim = arc(-7.4, 12.8, 2.1, 90, 180, 7); X, R = [], []
    for a in HALF:
        o = [(-FIRM, 14.9), (-7.4, 14.9)] + rim[1:] + [(-9.5, 12.35), (-2.7, 12.35), (-2.7, 8.9), (3.0, 8.9), (3.0, 4.2), (4.6, 4.2), (4.6, 8.4), (TAIL, 8.4), (TAIL, 9.9), (THREADED + 0.6, 9.9)] + prof(a)[::-1]; X.append([q[0] for q in o]); R.append([q[1] for q in o])
    return Sweep(np.array(X), np.array(R), CHROME, name='shell', saw=0.5)


gasket_shape = lambda t: (np.array([-t, -t + 0.15, -0.15, 0, 0, -0.15, -t + 0.15, -t]), np.array([14.35, 14.5, 14.5, 14.35, 11.15, 11.0, 11.0, 11.15]))
gasket = Sweep(*gasket_shape(FIRM), BLACK, sawn=BLACK, name='gasket')  # left black where it is cut, so that it can be told from the steel on both sides of it
cap = spun([(-10.6, 0), (-10.6, 11.0), (-9.8, 11.9), (-6.4, 11.9), (-6.4, 10.4), (-8.7, 10.4), (-8.7, 0)], CAP, saw=0.5)
IVORY = H.plastic((0.60, 0.61, 0.60)); stem = H.join([H.turn([(0, -8.6), (3.6, -8.6), (3.6, TAIL + 2), (3.1, TAIL + 2.5), (0, TAIL + 2.5)], IVORY, axis='x'), H.ring(4.8, 3.5, 1.2, IVORY, (4.9, 0, 0), 'x')], 'stem')
w = np.linspace(0, 1, 300); q = np.interp(w, [0, 0.12, 0.88, 1], [0, 0.05, 0.95, 1]); coil = K.tube('spring', np.stack([-8.2 + 10.7 * q, 5.9 * np.cos(14 * math.pi * w), 5.9 * np.sin(14 * math.pi * w)], -1), 0.45, ZINC, 12)
unit = group('operator', shell(), cap, stem, coil)


def ring_nut():
    """Ring nut, 28 mm across and 4 mm thick, with two slots for its spanner."""
    o = H.turn([(TR - 0.35, 0), (13.6, 0), (14, 0.4), (14, 3.6), (13.6, 4), (TR - 0.35, 4), (TR - 0.35, 0)], ZINC, axis='x', seg=120)
    H.carve(o, [H.box(6, 5, 5, ZINC, (2, 0, s * 15), 0) for s in (-1, 1)], ZINC); return group('ring', H.smooth(o, 28))


ring = ring_nut()
light = H.box(0.4, 37.2, 60, K.glow('daylight', (1.0, 0.80, 0.50), 7.0), (6.0, 23.9, 0), 0, 'light'); H.seen(light, False)
ALL = [marker, drill, ram, cup, nut, socket, slug.ob, scraper, unit, gasket.ob, ring, burr.ob]


def fitted(x=0.0, drop=0.0, gap=FIRM):
    """Operator in place: x is how far its bezel stands off, `drop` how far it hangs below the middle of the hole, `gap` the thickness of the gasket."""
    unit.location = (x, 0, drop); gasket.set(*gasket_shape(gap)); gasket.ob.location = (x - FIRM + gap, 0, drop)


# -------------------------------------------------------------- the action
HIT, OPEN, FEED, SET, SLIDE, RUN, TURN, AWAY, SCRAPE, PUSH, SPIN = 12, (17, 27), (30, 44), (47, 53), (51, 57), (57, 67), (70, 100), (101, 109), (111, 119), (122, 130), (130, 140)
TURNS = PULL / LEAD
# The film is shown at 12 pictures a second, so everything that turns is timed to look as if it turns the way it does: the bit (alike every 180 degrees) makes 230
# a picture, the nut (60) 499, the five ribs of the socket (72) 100, the two slots of the ring nut (180) 216. Travel and turns always agree with the pitch.


def pose(u):
    f = u * (N - 1); e = lambda a, b: H.ease(f, a, b); lin = lambda a, b: min(1.0, max(0.0, (f - a) / (b - a)))
    for o in ALL: H.seen(o, False)
    wide = 80 * (1 - e(*OPEN)); hole = np.maximum(0, (DIMPLE - DEPTHS) * 1.43) if f >= HIT else 0 * DEPTHS

    # the centre punch comes up to the crossing, is struck once, and goes
    if f < HIT + 9:
        H.seen(marker, True); marker.location = (DIMPLE * (f >= HIT) * (f < HIT + 1.5) - 40 * (1 - e(0, HIT - 3)) ** 1.5 - 90 * e(HIT + 1.5, HIT + 9) - 0.8 * (HIT - 3 < f < HIT) * math.sin(math.pi * (f - HIT + 3) / 3), 0, 0)
    # the step bit widens the hole one step at a time
    if OPEN[0] + 3 < f < FEED[1] + 9:
        H.seen(drill, True); tip = DIMPLE + (FED - DIMPLE) * (0.85 * lin(*FEED) + 0.15 * e(*FEED)); tip = -62 + (tip + 62) * e(OPEN[0] + 3, FEED[0]) if f < FEED[0] else tip - 92 * e(FEED[1] + 1, FEED[1] + 9); drill.location = (tip, 0, 0); drill.rotation_euler = (math.radians(115) * f, 0, 0)
    if f >= FEED[0]: hole = np.maximum(hole, bit(min(FED, DIMPLE + (FED - DIMPLE) * (0.85 * lin(*FEED) + 0.15 * e(*FEED))) - DEPTHS))
    # punch and stud from behind, die cup from the front, nut run down by hand, then pulled together
    turned = TURNS * lin(*TURN); tip = T - turned * LEAD; off = -118 * e(*AWAY) ** 1.0
    if SET[0] < f < AWAY[1]:
        H.seen(ram, True); ram.location = (tip + 62 * (1 - e(*SET)) + off, 0, 0)
    if SLIDE[0] < f < AWAY[1]:
        H.seen(cup, True); cup.location = (-66 * (1 - e(*SLIDE)) + off, 0, 0)
    if RUN[0] - 5 < f < AWAY[1]:
        run = lin(*RUN); far = NUT + FREE_END; H.seen(nut, True); nut.location = (-CUP - 1.5 - far * (1 - run) - 40 * (1 - e(RUN[0] - 5, RUN[0])) + off, 0, 0); nut.rotation_euler = (2 * math.pi * (turned - far / LEAD * (1 - run)), 0, 0)
    if RUN[1] - 3 < f < AWAY[1]:
        H.seen(socket, True); socket.location = (-CUP - 1.9 - 62 * (1 - e(RUN[1] - 3, TURN[0] - 0.5)) + off, 0, 0); socket.rotation_euler = (2 * math.pi * turned + 0.9, 0, 0)
    if TURN[0] <= f < AWAY[1]:
        H.seen(slug.ob, True); slug.set(*slug_shape(tip)); slug.ob.location = (off, 0, 0); hole = 0 * DEPTHS + HOLE
    # the burr goes as the blade passes, from the top round to the bottom
    if f >= TURN[1]:
        t = e(*SCRAPE); at = math.radians(90 - 182 * (0.7 * t + 0.3 * lin(*SCRAPE))); done = np.clip((HALF - at) / math.radians(4), 0, 1) if f >= SCRAPE[0] else 0 * HALF
        if f < SCRAPE[1]: H.seen(burr.ob, True); burr.set(*burr_shape(0.55 * rough * (1 - done)))
        hole = HOLE + 0.28 * done[:, None] * np.clip(1 - DEPTHS / 0.28, 0, 1)[None]; back = 1 - e(SCRAPE[0] - 7, SCRAPE[0]) + e(SCRAPE[1], SCRAPE[1] + 4)
        if SCRAPE[0] - 7 < f < SCRAPE[1] + 4:
            H.seen(scraper, True); a = min(math.radians(90), max(math.radians(-90), at)); r = 9.6 - 4 * min(1, 8 * back); scraper.location = (-95 * back, r * math.cos(a), r * math.sin(a) - 40 * e(SCRAPE[1], SCRAPE[1] + 4)); scraper.rotation_euler = (a - math.pi / 2, 0, 0)
    # the operator from the front, its ring nut from behind
    if f > PUSH[0]:
        H.seen(unit, True); H.seen(gasket.ob, True); q = (THREADED - T + SOFT - FIRM) / PITCH; go = lin(*SPIN); left = PITCH * q * (1 - go); slack = min(SOFT - FIRM, left)   # the last quarter turn squeezes the gasket
        in_ = 78 * (1 - e(*PUSH)); fitted(-in_ - slack, 0, FIRM + slack); 
        if f > SPIN[0] - 7: H.seen(ring, True); ring.location = (T + left - slack + 62 * (1 - e(SPIN[0] - 7, SPIN[0])), 0, 0); ring.rotation_euler = (2 * math.pi * q * (1 - go) + 0.5, 0, 0)
    door.set(hole, wide); scribe(float(np.atleast_2d(hole)[0, 0]) if f >= HIT else 0.0, wide)


# --------------------------------------------------- the five holes, still
def outcome(a):
    """a: hole diameter, how far the operator stands off, whether the nut is on, height of a burr on the front edge."""
    d, off, nut_on, lump, *near = a; v = np.array(VIEW) / np.linalg.norm(VIEW)
    at, across = ((-1.2, 0, 13.0), 17) if near else ((-9.0, 0, -0.9), 52); cam.location = np.array(at) + v * across * 70 / 36   # closer than the film: the lesson is a millimetre or two, and for a burr less than one
    for o in ALL + lines + [light]: H.seen(o, False)
    R = d / 2; door.set(R + 0.2 * np.clip(1 - DEPTHS / 0.2, 0, 1)); drop = -max(0.0, R - TR) if d > 23 else 0.0
    H.seen(unit, True); H.seen(gasket.ob, True); fitted(off, drop, FIRM if nut_on else SOFT); H.seen(light, d > 29)
    if nut_on: H.seen(ring, True); ring.location = (T, 0, drop); ring.rotation_euler = (0.5, 0, 0)
    if lump: H.seen(burr.ob, True); burr.set(*burr_shape(lump * (0.9 + 0.1 * rough)))


STILLS = {'hole_16': (16.0, -TAIL, False, 0), 'hole_22': (22.5, 0, True, 0), 'hole_25': (25.4, 0, True, 0), 'hole_30': (30.5, 0, True, 0), 'hole_burr': (22.5, -0.95, True, 1.0, 'near'), 'hole_clean': (22.5, 0, True, 0, 'near')}

if __name__ == '__main__':
    H.stills(STILLS, outcome) if '--stills' in sys.argv else K.run('punch', N, pose)
