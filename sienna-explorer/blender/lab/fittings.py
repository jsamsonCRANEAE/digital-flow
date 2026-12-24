"""Shapes several assemblies share: electrical sockets and their harness plugs, hose nipples, hoses, clamps, springs and pressed plates. Registers nothing.

Connectors are drawn with the mouth of the socket at z = 0 and +z pointing out of it, so a harness plug leaves along its own +z. x is 'up' (the side with the lock), y runs along the row of pins."""
import types
import kit
from kit import *


def rr(w, h, r, seg=None):
    """Rounded rectangle, w along x, h along y."""
    r = min(r, w * .499, h * .499)
    return CS.square([w - 2 * r, h - 2 * r], True).offset(r, m3.JoinType.Round, 2., seg or 24)


def bar(cs, z0, z1, c0=0., c1=0.):
    """A CrossSection pulled from z0 to z1, with small chamfers at the ends."""
    m = cs.extrude(z1 - z0 - c0 - c1).translate([0, 0, z0 + c0])
    out = [m]
    if c0:
        out += [cs.offset(-c0 * .5, m3.JoinType.Round, 2., 24).extrude(c0 * .52).translate([0, 0, z0 + c0 * .5]), cs.offset(-c0, m3.JoinType.Round, 2., 24).extrude(c0 * .52).translate([0, 0, z0])]
    if c1:
        out += [cs.offset(-c1 * .5, m3.JoinType.Round, 2., 24).extrude(c1 * .52).translate([0, 0, z1 - c1 - c1 * .02]), cs.offset(-c1, m3.JoinType.Round, 2., 24).extrude(c1 * .52).translate([0, 0, z1 - c1 * .52])]
    return U(out)


def pins_at(n, w, rows=1, gap=.0050):
    """Where n pins sit in a housing w wide, in one or two rows."""
    k = int(math.ceil(n / rows))
    ys = (np.arange(k) - (k - 1) / 2) * (w / k)
    return [((r - (rows - 1) / 2) * gap, y) for r in range(rows) for y in ys][:n]


def socket_(n=2, w=.0165, t=.0125, back=.012, deep=.0135, wall=.0016, rows=1, blade=(.00064, .0022), r=.0030):
    """The half that belongs to the part: an open box with the pins inside. Returns (housing, pins). `back` is how much solid housing stands behind the pocket."""
    out, inn = rr(t, w, r), rr(t - 2 * wall, w - 2 * wall, max(r - wall, .0006))
    h = bar(out, -deep - back, 0, 0, .0004) - bar(inn, -deep, .001)
    h -= bar(inn.offset(.0005, m3.JoinType.Round, 2., 24), -.0005, .001)
    h += M.batch_hull([box((t / 2 + .0002, 0, -.0066), (.0008, .0052, .0040)), box((t / 2 + .0011, 0, -.0080), (.0008, .0052, .0008))])                                        # the ramp the lock clicks over
    h += U([box((t / 2 + .0004, s * w * .32, -deep * .5), (.0012, .0010, deep - .0010)) for s in (-1, 1)])
    p = []
    for x, y in pins_at(n, w - 2 * wall, rows):
        a, b = blade
        p.append(M.batch_hull([box((x, y, -deep - .0002), (a, b, .0006)), box((x, y, -.0052), (a, b, .0004)), box((x, y, -.0040), (a * .35, b * .45, .0002))]))
    return h, U(p)


def harness_plug(n=2, w=.0165, t=.0125, deep=.0135, wall=.0016, rows=1, blade=(.00064, .0022), r=.0030, body=.0130, lead=.030, wire=.00095, bend=0.):
    """The half on the harness that pushes into socket_ of the same sizes: [(solid, material)]."""
    tw, tt = w - 2 * wall - .0007, t - 2 * wall - .0007
    at = pins_at(n, w - 2 * wall, rows)
    tongue = bar(rr(tt, tw, max(r - wall - .0003, .0005)), -deep + .0010, .0010, .0005)
    tongue -= U([box((x, y, -deep), (blade[0] + .0006, blade[1] + .0008, 2 * deep - .0060)) for x, y in at])
    tongue -= bar(rr(tt + .01, tw + .01, .001), -.0052, -.0030) - bar(rr(tt - .0012, tw - .0012, .0008), -.0060, -.0020)
    hood = bar(rr(t + .0040, w + .0040, r + .0018), -.0100, .0020, .0004) - bar(rr(t + .0006, w + .0006, r + .0002), -.0110, .0004)
    hood -= box((t / 2 + .003, 0, -.006), (.010, .0084, .0130))
    hood -= U([box((t / 2 + .0006, s * w * .32, -.0060), (.0034, .0020, .0130)) for s in (-1, 1)])
    rear = bar(rr(t - .0010, w - .0010, r), .0012, body, 0, .0006)
    rear += bar(rr(t + .0014, w + .0014, r), body - .0044, body - .0016, .0003, .0003)
    arm = M.batch_hull([box((t / 2 + .0031, 0, -.0090), (.0014, .0072, .0006)), box((t / 2 + .0031, 0, .0060), (.0014, .0072, .0006))])
    arm += M.batch_hull([box((t / 2 + .0031, 0, .0050), (.0014, .0072, .0030)), box((t / 2 - .0008, 0, .0090), (.0010, .0072, .0020))])
    arm += U([box((t / 2 + .0040, 0, z), (.0006, .0064, .0007)) for z in (.0010, .0026, .0042)])
    arm -= box((t / 2 + .003, 0, -.0066), (.010, .0056, .0036))
    seal = U([bar(rr(tt + q, tw + q, max(r - wall, .0008)), z, z + .0008, .0002, .0002) for q, z in ((.0004, -.0050), (.0004, -.0040))]) + bar(rr(tt - .0002, tw - .0002, .0008), -.0051, -.0031)
    seal -= bar(rr(tt - .0014, tw - .0014, .0008), -.01, 0)
    boots = U([cyl((x, y, body - .0002), (x, y, body + .0024), wire + .0006, n=16) for x, y in at])
    wires = U([pipe([(x, y, body - .001), (x, y, body + min(.006, lead * .3)), (x * .8 + bend * .35, y * .75, body + lead * .62), (x * .55 + bend, y * .45, body + lead)], wire, 10, 4) for x, y in at])
    return [(U(tongue, hood, rear, arm).simplify(5e-5), 'black'), (U(seal.simplify(7e-5), boots), 'orange'), (wires, 'loom')]


def spring_wire(r, wire, z0, z1, turns, dead=1.25, n=10, seg=20, ends=True):
    """Compression spring about +z between z0 and z1 with `dead` closed turns at each end, ground flat. r may be a pair: the radius at z0 and at z1."""
    if ends:
        z0, z1 = z0 - wire * .55, z1 + wire * .55                                   # so the ground ends lie exactly at the heights asked for
    k = int(turns * seg) + 1
    t = np.linspace(0, turns, k)
    f = np.clip((t - dead) / (turns - 2 * dead), 0, 1)
    f = f * f * (3 - 2 * f) * .30 + f * .70
    r = r[0] + (r[1] - r[0]) * f if isinstance(r, tuple) else r
    lo, hi = z0 + wire * (1 + 1.90 * np.minimum(t, dead)), z1 - wire * (1 + 1.90 * np.minimum(turns - t, dead))
    z = lo * (1 - f) + hi * f
    a = 2 * np.pi * t
    m = pipe(np.column_stack([r * np.cos(a), r * np.sin(a), z]), wire, n, smooth=False)
    if ends:
        m = m.trim_by_plane([0, 0, 1], z0 + wire * .55).trim_by_plane([0, 0, -1], -(z1 - wire * .55))
    return m


def barb(r, ln, wall=.0016, bead=.0010, n=32, z0=0.):
    """Hose nipple standing on z0 along +z with a rolled bead near the end. Hollow."""
    return turn([(r - wall, z0), (r, z0), (r, z0 + ln - .0070), (r + bead * .8, z0 + ln - .0058), (r + bead, z0 + ln - .0048), (r + bead * .75, z0 + ln - .0036), (r + .0001, z0 + ln - .0020), (r - .0002, z0 + ln - .0006), (r - .0006, z0 + ln), (r - wall, z0 + ln)], n=n)


def bent(pts, r, step=12):
    """Path of a bent metal tube: straight between the corners, each corner rounded to radius r (or one radius per inner corner). Sweep it with pipe(..., smooth=False)."""
    p = [np.asarray(q, float) for q in pts]
    rs = r if isinstance(r, (list, tuple)) else [r] * (len(p) - 2)
    out = [p[0]]
    for a, b, c, q in zip(p, p[1:], p[2:], rs):
        u, v = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        t = math.acos(min(1., max(-1., float(u @ v))))
        if t < .02:
            continue
        k = q * math.tan(t / 2)
        assert k < min(np.linalg.norm(b - a), np.linalg.norm(c - b)), f'bend {q} too wide at {b}'
        s, w = b - u * k, (v - u * (u @ v)) / math.sin(t)
        for e in np.linspace(0, t, max(2, int(math.degrees(t) / step) + 1)):
            out.append(s + u * q * math.sin(e) + w * q * (1 - math.cos(e)))
    return np.array(out + [p[-1]])


def hose(path, r, wall=.0025, n=20, sub=6):
    """Hollow hose along a path."""
    return pipe(path, r, n, sub) - pipe(np.vstack([[2 * np.asarray(path[0], float) - np.asarray(path[1], float)], path, [2 * np.asarray(path[-1], float) - np.asarray(path[-2], float)]]), r - wall, n, sub)


def band(r, w=.0100, t=.0009, n=48):
    """Spring band clamp round a hose of radius r, centred on z = 0, tabs toward +x."""
    m = turn([(r, -w / 2), (r + t, -w / 2), (r + t, w / 2), (r, w / 2)], n=n)
    m -= U([cyl((-(r + .01), 0, 0), (0, 0, 0), w * .22, n=20)])
    for s in (-1, 1):
        m += rbox((r + .0056, s * .0036, 0), (.0118, t * 1.2, w * .55), .0004, 6)
        m += rbox((r + .0112, s * .0050, 0), (t * 1.4, .0036, w * .55), .0004, 6)
    return m


def stepped(T, d, deep, W=None, n=14, p=None):
    """Cutter for a tapped hole in its place T, mouth at z = 0 with a chamfer: threaded all the way down, in step with every screw core.mesh_up turns. W: from T's frame to the van's."""
    import core
    p = p or PITCH[round(d * 1000)]
    r = d / 2 - .6134 * p
    m = kit.thread(d, p, -p * math.ceil(deep / p), .0006, n, inner=True).trim_by_plane([0, 0, 1], -deep)
    m += turn([(0, -d * .06), (d * .5, -d * .06), (d * .57, .0004), (0, .0004)], n=n) + turn([(0, -deep - d * .25), (r, -deep), (r, -deep + .0004), (0, -deep + .0004)], n=n)
    w = 1 / math.cos(math.pi / n)                             # the flats of the many-sided hole, not its corners, keep clear of the screw
    return put(m.scale([w, w, 1]), core.in_step(np.asarray(T, float), p, np.eye(4) if W is None else W))


# ---- the same shapes with fewer triangles --------------------------------------------------------------------------

def _thread3(d, pitch, z0, z1, n=28, inner=False, minor=None):
    """kit.thread with a sharp crest: three edges to a turn instead of four. It stays inside kit.thread, so it goes into the same holes. Tapped holes keep kit's shape."""
    if inner:
        return kit.thread(d, pitch, z0, z1, min(n, 14), True, minor)
    h = .6134 * pitch
    R, r = d / 2 - .00002, d / 2 - h if minor is None else minor
    k, prof, at = 3, np.array([r, r, R]), np.array([0, .20, .60])
    turns = int(math.ceil((z1 - z0) / pitch)) + 3
    N = turns * k + 1
    a = np.arange(n) * 2 * np.pi / n
    i, j = np.meshgrid(np.arange(N), np.arange(n), indexing='ij')
    z = z0 - 1.6 * pitch + pitch * (i // k + at[i % k] + j / n)
    v = np.stack([prof[i % k] * np.cos(a)[j], prof[i % k] * np.sin(a)[j], z], -1).reshape(-1, 3)
    I = lambda i, j: i * n + j if j < n else (i + k) * n + j - n
    f = [t for i in range(N - 1) for j in range(n) if not (j == n - 1 and i + k + 1 > N - 1) for t in ((I(i, j), I(i, j + 1), I(i + 1, j + 1)), (I(i, j), I(i + 1, j + 1), I(i + 1, j)))]
    lo, hi = len(v), len(v) + 1
    v = np.vstack([v, [[0, 0, z0 - 2.2 * pitch]], [[0, 0, z0 + pitch * (turns + .2)]]])
    bot = [I(0, j) for j in range(n)] + [I(i, 0) for i in range(k, 0, -1)]
    f += [(lo, bot[(m + 1) % len(bot)], bot[m]) for m in range(len(bot))]
    f += kit._cap(np.asarray(f), hi)
    c = min(h * 1.15, (z1 - z0) * .2)
    return solid(v, f) ^ outline([(0, z0), (R - c, z0), (R + .001, z0 + c + .001), (R + .001, z1), (0, z1)]).revolve(n)


class light:
    """thread, screwbolt and hexnut as in kit, with about half the triangles. In a module: thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut"""
    _g = dict(vars(kit))
    _g['thread'] = _thread3
    _g['turn'] = lambda *a, n=28, **k: turn(*a, n=min(n, 28), **k)
    thread = staticmethod(_thread3)
    screwbolt = staticmethod(types.FunctionType(kit.screwbolt.__code__, _g, 'screwbolt', kit.screwbolt.__defaults__))
    hexnut = staticmethod(types.FunctionType(kit.hexnut.__code__, _g, 'hexnut', kit.hexnut.__defaults__))


def slim(geo, f=.7, over=1500):
    """The same solids with about f times the triangles; ones that are light already stay as they are."""
    import shared as EN
    return [(EN.thin(m, int(m.num_tri() * f)) if m.num_tri() > over else m, t) for m, t in geo]


# ---- function tests for moves() ------------------------------------------------------------------------------------

def stands(i, only=None):
    """Every copy of a piece as one solid, where it sits in the engine. only: positions in its list of (solid, material)."""
    m = U([q for k, (q, _) in enumerate(kit.geo_of(i)) if only is None or k in only])
    return [put(m, T) for T in kit.PIECE[i]['at']]


class rooms:
    """The hollow spaces between solids inside a box, to follow a fluid through them.

        r = rooms(U(parts), (lo, hi));  r.same(a, b)  True if a fluid can get from point a to point b;  r.free(a, r)  the volume of the space a lies in"""
    def __init__(s, metal, lo, hi, tiny=1e-11):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        s.parts = [m for m in (box((lo + hi) / 2, hi - lo) - metal).decompose() if m.volume() > tiny]
        s.bb = [np.array(m.bounding_box()) for m in s.parts]

    def of(s, p, r=.0004):
        """Which space a point lies in, or None inside metal."""
        p = np.asarray(p, float)
        q = ball(p, r, 4)
        v = [(q ^ m).volume() if (b[:3] < p + r).all() and (b[3:] > p - r).all() else 0 for m, b in zip(s.parts, s.bb)]
        return int(np.argmax(v)) if v and max(v) > q.volume() * .5 else None

    def same(s, a, b):
        i, j = s.of(a), s.of(b)
        return i is not None and i == j
