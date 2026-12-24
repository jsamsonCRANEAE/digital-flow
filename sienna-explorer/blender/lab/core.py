"""Shared by the engine core modules: a frame on the crank axis and a few small tools. Registers nothing."""
import kit
from kit import *
import shared as e
import hashlib
import os
from cast import _DIR as CASTS

ENG = xf((float(e.XC), float(e.SHIFT[1]), float(e.ZC)))      # origin on the crank axis; y runs from the clutch end (about 0) to the timing end (about .44)
bank_of, A, O = e.bank_of, e.A, e.O                          # rear bank +1 (1-3-5), front bank -1 (2-4-6); A along the bore, O toward the exhaust side
Y = {1: .3348, 3: .2293, 5: .1238, 2: .2982, 4: .1927, 6: .0872}          # cylinders along the crank, in the crank frame: bore pitch 105.5, bank offset 36.6 (NCF209E EG-51)
CY = {n: y + float(e.SHIFT[1]) for n, y in Y.items()}                       # the same in van coordinates
STROKE, ROD, CROWN, DECK = .083, .149, .0308, .2215                       # rod length, pin to crown and deck height scaled from NCF209E EG-52 and RM917E 14-62
PO = .0012                                                                # the piston pin sits this far off the bore toward the exhaust side (EG-52)
JR, CR, RW = .060994 / 2, .052996 / 2, .02082 / 2                         # main journal and crank pin radii, half the rod's width
PSI = e.PSI                                                               # crank pin angles as the engine is drawn


YP = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)       # turns a piece's +z toward the timing end
YN = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # and toward the clutch end


def sit(p=(0, 0, 0), R=None, z=None, x=None):
    """Placement in the crank frame."""
    return ENG @ xf(p, R, z, x)


def bk(b, s, t, y):
    """Point in the crank frame: s up the bore of bank b, t across it toward the exhaust side, y along the crank."""
    return V(0, y, 0) + A(b) * s + O(b) * t


def crank_pin(n):
    """Middle of a crank pin in the crank frame, as the engine is drawn."""
    return V(math.sin(PSI[n]) * STROKE / 2, Y[n], math.cos(PSI[n]) * STROKE / 2)


def piston_pin(n):
    """Middle of a piston pin in the crank frame."""
    b, c = bank_of(n), crank_pin(n)
    return bk(b, c @ A(b) + math.sqrt(ROD ** 2 - (c @ O(b) - PO) ** 2), PO, Y[n])


HB = {b: [(t, y + q) for t in (-.0480, .0480) for y, q in ((Y[c[0]], .0517), (Y[c[0]], -.05275), (Y[c[1]], -.05275), (Y[c[2]], -.0517))] for b, c in ((1, (1, 3, 5)), (-1, (2, 4, 6)))}          # eight head bolts per bank, (t across the bank, y): NCF209E EG-49 and EG-50
HEXB = {1: (.0054, .0293), -1: (.0052, .3925)}                  # the recessed bolt of each head: behind on the right one, in front on the left one (RM917E 14-41)
FEED = {1: (-.0585, .0864), -1: (-.0585, .1273)}                # oil hole of each head, (t, y): the only small hole of the gasket with a sealing ring of its own (EG-49). Straight down the bore direction from there lies the main oil hole of the block
T0, CAMT, CAMS, LEAN = .0028, .0406, .3465, math.radians(11.25)  # the spark plugs and the plane between the two camshafts lie 2.8 mm off the bores toward the exhaust side (EG-50); camshafts either side of it (RM917E 14-41); their height is 345 to 346 mm on RM917E 14-2 (A31602), scaled by the belt of 211 teeth x 8 mm, and this one gives the published compression; half the angle between the valves (EG-50)


GLYPH = dict(R=[[(0, 0), (0, 1), (.36, 1), (.55, .9), (.6, .75), (.55, .6), (.36, .5), (0, .5)], [(.3, .5), (.62, 0)]], L=[[(0, 1), (0, 0), (.55, 0)]], T=[[(0, 1), (.7, 1)], [(.35, 1), (.35, 0)]],
             **{'1': [[(.12, .8), (.38, 1), (.38, 0)]], '2': [[(0, .75), (.1, .95), (.3, 1), (.5, .92), (.55, .72), (.4, .45), (0, 0), (.6, 0)]], '3': [[(.05, .92), (.3, 1), (.52, .88), (.52, .65), (.25, .53), (.55, .42), (.58, .18), (.35, 0), (.02, .08)]], '4': [[(.45, 0), (.45, 1), (0, .3), (.62, .3)]],
                'E': [[(.55, 1), (0, 1), (0, 0), (.55, 0)], [(0, .5), (.45, .5)]], 'I': [[(.3, 0), (.3, 1)]], '0': [[(.3 + .28 * math.sin(a), .5 + .5 * math.cos(a)) for a in np.linspace(0, 2 * np.pi, 13)]], '8': [[(.3 + r * math.sin(a), c + r * math.cos(a)) for a in np.linspace(0, 2 * np.pi, 11)] for c, r in ((.75, .23), (.27, .27))]})


def letters(text, h, deep):
    """Foundry letters the drawings show, h high and `deep` thick, standing on z = 0 with their lower left corner at the origin."""
    out, w = [], .085
    for k, c in enumerate(text):
        for line in GLYPH[c]:
            out += [CS.batch_hull([CS.circle(w, 6).translate([x + k * .95, z]) for x, z in ab]) for ab in zip(line, line[1:])]
    return CS.batch_boolean(out, m3.OpType.Add).scale([h, h]).extrude(deep)


def split(m, core):
    """The part of m inside core, and the rest: one solid in two finishes. Thin m before, never the two parts after: that would leave hairline cracks between them."""
    return m ^ core, m - core


def cbore(p0, p1, r, c=.0005, n=32):
    """Cutter for a straight bore from p0 to p1, broken with a small chamfer at both mouths."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    return turn([(0, -.01), (r + c, -.01), (r + c, 0), (r, c), (r, L - c), (r + c, L), (r + c, L + .01), (0, L + .01)], p0, p1 - p0, n)


def wire(R, r, gap, n=48, k=10):
    """Round-wire snap ring about +z, opening toward +x."""
    a = np.linspace(math.radians(gap / 2), 2 * math.pi - math.radians(gap / 2), n)
    return pipe(np.column_stack([R * np.cos(a), R * np.sin(a), 0 * a]), r, k, smooth=False)


def seam(m, w=.0010, h=.0004):
    """Add the thin raised line that casting or forging leaves where the two dies met, here in the plane y = 0."""
    q = place(m, (0, 0, 0), rot('x', 90))
    cs = off(q.slice(0), h).simplify(6e-5)
    return m + place(cs.extrude(w).translate([0, 0, -w / 2]), (0, 0, 0), rot('x', -90))


def half_shell(prof, ro, wall, y, holes=(), groove=None, dy=.0048, n=80):
    """Upper half of a plain bearing about the y axis, with a pressed tang near its parting face at +x. holes: (angle, radius); groove: (half width, depth)."""
    m = turn(prof, (0, 0, 0), (0, 1, 0), n).trim_by_plane([0, 0, 1], .00002)
    m += rbox((ro + .0002, y, .0021), (.0014, dy, .0038), .0004, 6) - cyl((0, -.05, 0), (0, .05, 0), ro - .0007, n=n)
    m -= rbox((ro - wall, y, .0018), (.0012, dy - .0008, .0030), .0004, 6)                                              # dent left on the inside by pressing it out
    if groove:
        w, d = groove
        m -= turn([(0, -w), (ro - wall, -w), (ro - wall + d, -w + d * .6), (ro - wall + d, w - d * .6), (ro - wall, w), (0, w)], (0, 0, 0), (0, 1, 0), n)
    for a, r in holes:
        d = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        m -= cyl(d * (ro - .006), d * (ro + .004), r, n=24)
        m -= cyl(d * (ro - .0006), d * (ro + .0008), r, r + .0014, 24)
    face = cyl((0, -.05, 0), (0, .05, 0), ro - wall + .0004, n=n)
    return [(m - face, 'steel'), (m ^ face, 'machined')]


def shell_profile(ro, wall, w):
    """Section of a plain bearing half: outer radius, wall, width."""
    h = w / 2
    return [(ro - wall, -h + .0005), (ro - wall + .0005, -h), (ro - .0002, -h), (ro, -h + .0002), (ro, h - .0002), (ro - .0002, h), (ro - wall + .0005, h), (ro - wall, h - .0005)]


# ---- how far the front of the real engine stands ahead of the first van model, along y toward the timing end ----
# Scaled from Toyota's side view of the crankshaft (NCF209E EG-53), whose crank pin spacings come out at 36.6 and 105.4 mm against 36.6 and 105.5 published.
TDY = .0162                                                   # timing belt plane: the sprocket seats on the shoulder at .4270 instead of .4108. Good to about 2 mm
PDY = .0203                                                   # belt grooves of the crank pulley: its hub stands on the sprocket, grooves placed from the pulley section on the same page. Good to about 2.5 mm

# ---- front of the block, traced from Toyota's view of the oil pump from behind (RM917E 14-14): x, z in the crank frame ----
FACE, FRONT = .3990, .3905                                    # joint between block and oil pump, and the floor of the round recess in it, where the front main bearing ends
REAR, BACK = .0200, .0295                                     # joint with the transaxle, and the floor of the recess behind the rear main bearing, where the seal retainer sits
RET6 = [(s * x, z) for x, z in ((.0355, .0615), (.0795, .0157), (.0958, -.0420)) for s in (-1, 1)]        # six bolts and two pins of the rear seal retainer, mean of RM917E 14-13 and 14-62
RET_PAN = [(-.0500, .0248), (.0500, .0248)]                      # x, y of the two pan bolts that go up into the retainer (RM917E 14-9 and 14-15)
RET_PIN = [(s * .0922, .0046) for s in (-1, 1)]
FLATS = rot('y', 90) @ V(math.sin(PSI[1]), 0, math.cos(PSI[1]))      # the two flats that drive the oil pump face this way and the opposite way: square to crank pin 1 (EG-53)
PUMP_10 = [(.0110, .0807), (-.0562, .0646), (-.1044, .0387), (-.1353, 0.), (-.1037, -.0458), (.1025, -.0458)]
PUMP_12 = [(.0690, .0575), (.0971, .0028)]
PUMP_14 = [(.1280, .0925)]                                      # sizes by place: RM1088E 14-23
TENS_B = [(.1508, .1056), (.1322, .0622)]                     # two eyes on the pump's arm that carry the belt tensioner; the lower bolt goes on into the block
TENS_U = V(-.829, 0, .559) / math.hypot(.829, .559)              # which way the tensioner's rod points
TENS_O = V(.1793, .4330, .0542)                                # closed end of the tensioner, on its axis: both worked out from the two eyes and the section on NCF209E EG-57
PUMP_PIN = [(.0928, .0276), (-.1216, -.0071)]                  # two pins between pump and block. The second lies 13.6 mm from the outermost bolt and 7 mm lower on both of Toyota's views (RM917E 14-13 and 14-14)
PIVOT, PIVOT_Y = (.0501, .0406), .4220                         # boss on the pump for the pivot bolt of the No. 1 idler, and the plane of its face
IDLE_B = [(.0210, .2090), (-.0043, .2164)]                      # bracket of the No. 2 idler, M8: the first place from the bolt head on RM917E 14-2 and the open ear of the pump on RM915E 16-33, the second its likely partner in the block (RM917E 14-61)
COVER1 = [(.0391, -.0477), (-.0340, -.0488), (-.0508, .0433)]   # bosses on the pump: the lower timing cover, and the belt plate on the middle one
PAN_F = [(.0820, .4430, .008), (-.0814, .4547, .008), (.0022, .4536, .006)]       # x, y, thread of the pan bolts that go up into the pump
STRAIN = [(.0384, .4110), (.0760, .4110)]                      # two studs for the oil strainer
STRAP = (.0200, .2634, -.0628)                                # face of a small boss on main cap 2 where the strainer's strap is bolted: by eye, over the oval hole of the baffle plate
PORT = (-.1243, .0202)                                        # oil passage from the pump into the block, with the O-ring round it
CKS = V(math.cos(math.radians(205)), 0, math.sin(math.radians(205)))      # crank sensor: the way it points away from the crank
CKS_Y, WHEEL = .4130 + TDY, .0412                                   # its plane, and the radius of the toothed wheel it reads


def poured(s, h, n):
    """The casting s, worked out on a grid of size h, with about n triangles. Points near an edge are moved onto it, so edges run straight instead of in steps. The result is kept on disk."""
    m = cast(s, h=h, tol=2e-5)
    w = m.to_mesh64()
    v, t = np.array(w.vert_properties)[:, :3], np.array(w.tri_verts)
    path = os.path.join(CASTS, hashlib.sha1(b'poured1' + v.tobytes() + t.tobytes()).hexdigest()[:16] + '.npz')
    if os.path.exists(path):
        q = np.load(path)
        return e.thin(solid(q['v'], q['t']), n)
    E = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    slope = lambda v, d: np.column_stack([s(v + a) - s(v - a) for a in np.eye(3) * d]) / (2 * d)
    for _ in range(2):
        E = E[np.linalg.norm(v[E[:, 0]] - v[E[:, 1]], axis=1) < 1.7 * h]
        g = slope(v, h * .1)
        g /= np.maximum(np.linalg.norm(g, axis=1), 1e-12)[:, None]
        a, b = np.einsum('ni,nj->nij', g, g), g * np.einsum('ni,ni->n', g, v)[:, None]      # the plane of the surface at each point
        a_, b_ = a.copy(), b.copy()
        np.add.at(a_, E[:, 0], a[E[:, 1]])
        np.add.at(b_, E[:, 0], b[E[:, 1]])
        c = 1. + np.bincount(E[:, 0], minlength=len(v))
        d = np.linalg.solve(a_ / c[:, None, None] + np.eye(3) * .08, (b_ / c[:, None] + .08 * v)[..., None])[..., 0] - v      # where the planes round it meet
        v = v + d * np.minimum(1, .5 * h / np.maximum(np.linalg.norm(d, axis=1), 1e-12))[:, None]
    f, g = s(v), slope(v, h * .1)
    v = v - np.clip(f, -h * .2, h * .2)[:, None] * g / np.maximum(np.einsum('ij,ij->i', g, g), .25)[:, None]
    tmp = f'{path}.{os.getpid()}.npz'
    np.savez(tmp, v=v, t=t)
    os.replace(tmp, path)
    return e.thin(solid(v, t), n)


def tap(d, deep, n=None, p=None):
    """Cutter for a tapped blind hole: chamfer, full thread down to -deep, and below it the end of the drilled hole with the cone of the drill. Mouth at z = 0; a crest crosses z = 0 at angle 0."""
    p = p or PITCH.get(round(d * 1000), .0015)
    n, r = n or (14 if d < .007 else 18 if d < .009 else 20 if d < .013 else 28), d / 2 - .6134 * p + .00005
    m = thread(d, p, -p * math.ceil(deep / p), .0006, n, inner=True).trim_by_plane([0, 0, 1], -deep)
    w = 1 / math.cos(math.pi / n)                             # the flats of the many-sided hole, not its corners, keep clear of the screw
    return (m + turn([(0, -deep - .3 * p - .35 * r), (r, -deep - .3 * p), (r, -deep + .0002), (0, -deep + .0002)], n=n) + turn([(0, -d * .06), (r, -d * .06), (d * .57, .0004), (0, .0004)], n=n)).scale([w, w, 1])


def screwhole(at, z, d, deep, W=ENG, p=None, x=None):
    """A tapped hole in its place, for cutting: mouth at `at`, z the way out. W: from this frame to the van's. x: x axis of a piece that is made with zeroed() and may not be turned; the thread of the hole then follows the piece."""
    T, p = xf(at, z=unit(z), x=x), p or PITCH.get(round(d * 1000), .0015)
    return put(tap(d, deep, p=p), T if x is not None else in_step(T, p, W))


def zeroed(m, d, p):
    """Turns a thread so that its crest crosses z = 0 at angle 0."""
    return m.rotate([0, 0, -math.degrees(crest(m, d, p))])


def in_step(T, p, W=ENG):
    """The placement T of a thread with pitch p, turned about its own axis so that it runs in step with all others on that axis: hole, screw and nut then fit into each other without sharing metal. A crest crosses z = 0 of the piece at angle 0. W: from T's frame to the van's."""
    M = W @ T
    u = M[:3, 2]
    x = np.eye(3)[int(np.argmin(np.round(np.abs(u), 3) + [0, .002, .004]))]
    x = unit(x - u * (x @ u))
    a = 2 * np.pi * (M[:3, 3] @ u / p % 1) - math.atan2(M[:3, 0] @ np.cross(u, x), M[:3, 0] @ x)
    return T @ spin_(a)


def spin_(a):
    R = np.eye(4)
    R[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
    return R


def crest(m, d, p):
    """Angle at which a crest of the lowest thread on a finished piece crosses its z = 0, or None. Cut across, a thread is a circle a little off the middle, toward the crest."""
    q = []
    for z in np.arange(m.bounding_box()[2] + .3 * p, m.bounding_box()[5], p / 4):
        got = 0
        for g in m.slice(float(z)).to_polygons():
            h = np.roll(g, -1, 0)
            w = g[:, 0] * h[:, 1] - h[:, 0] * g[:, 1]
            c, r = ((g + h) * w[:, None]).sum(0) / 3 / w.sum(), math.sqrt(abs(w.sum()) / 2 / np.pi)
            if d / 2 - .75 * p < r < d / 2 + .1 * p and .06 * p < np.hypot(*c) < .6 * p:
                got = np.exp(1j * (math.atan2(c[1], c[0]) - 2 * np.pi * z / p))
        q.append(got)
        if len(q) > 7 and abs(s := np.mean(q[-8:])) > .9:
            return float(np.angle(s))


def mesh_up(mod, *but, only=''):
    """Turns every copy of the screwed pieces of a module about its own axis, so that the thread runs in step with the hole or the nut (see in_step). `but`: pieces whose angle matters; their hole follows them. `only`: turn no others than these."""
    for q in kit.PIECE.values():
        if q['mod'] == mod and q['thread'] and q['id'] not in but and (not only or q['id'] in only.split()):
            d, p = q['thread'][:2]
            a = crest(U([m for m, _ in kit.geo_of(q['id'])]), d, p)
            if a is None:
                print('mesh_up finds no thread on', q['id'])
            else:
                q['at'] = [in_step(T @ spin_(a), p, np.eye(4)) @ spin_(-a) for T in q['at']]


# ---- function tests, used by the moves() of the modules ----
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def close_by(holes, spaces, least=.0038):
    """Screwed holes whose drilled end comes closer than `least` to water or oil. holes: (mouth, way out, thread size, depth); spaces: {name: solid}."""
    out = []
    for p, z, d, l in holes:
        r = d / 2 - .0004
        h = turn([(0, -l - .0006 - .35 * r), (r, -l - .0006), (r, 0), (0, 0)], V(*p), unit(z), 24)
        out += [f'M{d * 1000:g} hole at {np.round(V(*p) * 1000, 1).tolist()}: only {g * 1000:.1f} mm of metal to {n}' for n, s in spaces.items() if (g := h.min_gap(s, .01)) < least]
    return out


def bare(m, holes, wall=.0012):
    """Threaded holes that lack metal: at least `wall` thick all round, over the length the bolt is screwed in. holes: (mouth, way out, thread size, from this depth, to this depth). Returns lines of text."""
    gone = U([cyl(V(*p) - unit(d) * a, V(*p) - unit(d) * c, s / 2 + wall, n=24) - cyl(V(*p) - unit(d) * (a - .001), V(*p) - unit(d) * (c + .001), s / 2 + .0002, n=24) for p, d, s, a, c in holes]) - m
    out = {}
    for q in gone.decompose():
        if q.volume() > 4e-10:
            b = np.array(q.bounding_box())
            o = (b[:3] + b[3:]) / 2
            i = min(range(len(holes)), key=lambda i: np.linalg.norm(o - V(*holes[i][0]) + unit(holes[i][1]) * np.clip(unit(holes[i][1]) @ (V(*holes[i][0]) - o), holes[i][3], holes[i][4])))
            u = unit(holes[i][1]) @ (V(*holes[i][0]) - o)
            out.setdefault(i, []).append((u, q.volume() * 1e9))
    return [f'M{holes[i][2] * 1000:g} hole at {np.round(V(*holes[i][0]) * 1000, 1).tolist()}: wall missing about {min(u for u, _ in w) * 1000:.0f} to {max(u for u, _ in w) * 1000:.0f} mm deep, {sum(v for _, v in w):.1f} mm3' for i, w in out.items()]



def reach(wet, own=(), past=.0010):
    """Screws that go where they should not: no thread, nor the hole it needs (`past` its end), may enter an oil or water passage. wet: [(name, solid in the van's frame)], own: ids that belong there. Looks at every piece loaded so far. Returns lines of text."""
    out = []
    for p in list(kit.PIECE.values()):
        if p['thread'] and p['id'] not in own:
            m, a = U([q for q, _ in kit.geo_of(p['id'])]), kit.ASM[p['asm']]
            z = m.bounding_box()[2]
            probe = cyl((0, 0, z - past), (0, 0, z + p['thread'][2]), p['thread'][0] / 2, n=16)
            for n, T in enumerate(p['at']):
                q = put(probe, a['places'][0] @ (a['lean'][0] if p['lean'] and a['lean'] else np.eye(4)) @ T)
                out += [f"{p['asm']}.{p['id']} {n + 1} or its hole enters {w}: {v:.1f} mm3" for w, s in wet if (v := (q ^ s).volume() * 1e9) > .5]
    return out


class Space:
    """The free room between solids, on a grid of cubes. at(p) gives the number of the room that p lies in, 0 for metal; two points with one number are connected.
    snug: solids that slide in a bore; they are drawn one cube fatter, so that nothing slips past them."""
    def __init__(s, solids, lo, hi, h=.001, snug=()):
        from PIL import Image, ImageDraw
        from scipy import ndimage
        s.lo, s.h = V(*lo), h
        n = np.ceil((V(*hi) - s.lo) / h).astype(int)
        s.o = np.zeros(n[::-1], bool)
        for m in [*snug, None, *solids]:
            if m is None:
                s.o = ndimage.binary_dilation(s.o) if snug else s.o
                continue
            b = m.bounding_box()
            for k in range(max(0, int((b[2] - s.lo[2]) / h) - 1), min(n[2], int((b[5] - s.lo[2]) / h) + 2)):
                im = Image.new('1', (int(n[0]), int(n[1])))
                d = ImageDraw.Draw(im)
                rings = [(np.asarray(p), .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in m.slice(float(s.lo[2] + (k + .5) * h)).to_polygons()]
                for p, a in sorted((q for q in rings if abs(q[1]) > h * h), key=lambda q: -abs(q[1])):      # nothing smaller than a cube
                    d.polygon([tuple(q) for q in (p - s.lo[:2]) / h - .5], fill=int(a > 0))
                s.o[k] |= np.array(im)
        s.room = ndimage.label(~s.o)[0]

    def at(s, p):
        """Number of the room at p, or right beside it."""
        i = ((V(*p) - s.lo) / s.h).astype(int)[::-1]
        w = s.room[tuple(slice(max(0, j - 1), j + 2) for j in i)].ravel()
        w = w[w > 0]
        return int(np.bincount(w).argmax()) if len(w) else 0
