"""Small standard pieces shared by many parts: bolts, bosses, gears, pulleys, clamps, connectors. Everything returns a Manifold.

p is where the piece seats, d is the direction it points away from the part."""
from geo import *

ORG = (0, 0, 0)


def turn(profile, p=ORG, d=(0, 0, 1), n=48):
    """rev() with the argument order used here: (radius, height) outline turned about d, standing on p."""
    return rev(profile, p, d, n)


def bolt(p, d, s=.010, h=None, shank=.012, washer=True):
    """Flange bolt head, s across the flats, with a shank stub going into the part. For bolts that never come off on their own."""
    h = s * .62 if h is None else h
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    r = s / math.sqrt(3)
    head = cyl(p, p + d * h, r, n=6) ^ turn([(0, -.001), (r * 1.02, -.001), (r * 1.02, h - r * .16), (r * .82, h), (0, h)], p, d, 24)
    out = [head, cyl(p - d * shank, p + d * .0004, s * .30, n=12)]
    if washer:
        out.append(turn([(0, 0), (s * .84, 0), (s * .84, s * .10), (s * .62, s * .24), (0, s * .24)], p, d, 24))
    return U(out)


def nut(p, d, s=.012, h=None, stud=.006):
    """Flange nut with the stud end showing."""
    h = s * .8 if h is None else h
    p, d = np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d)
    r = s / math.sqrt(3)
    return U(cyl(p, p + d * h, r, n=6) ^ turn([(0, -.001), (r * 1.02, -.001), (r * 1.02, h - r * .16), (r * .82, h), (0, h)], p, d, 24),
             turn([(0, 0), (s * .84, 0), (s * .84, s * .10), (s * .62, s * .24), (0, s * .24)], p, d, 24), cyl(p, p + d * (h + stud), s * .29, n=12))


def screw(p, d, r=.0045):
    """Cross-head pan screw."""
    F = frame(d)
    m = turn([(0, 0), (r, 0), (r, r * .30), (r * .7, r * .62), (0, r * .70)], ORG, (0, 0, 1), 20) - box((0, 0, r * .7), (r * 1.1, r * .22, r * .7)) - box((0, 0, r * .7), (r * .22, r * 1.1, r * .7))
    return place(m, p, F)


def boss(p, d, r, h, hole=0., deep=None, flare=1.25, n=24):
    """Threaded boss: a slightly tapered post with a chamfered hole."""
    out = turn([(0, -.002), (r * flare, -.002), (r * flare, 0), (r, h * .55), (r, h - r * .08), (r * .92, h), (0, h)], p, d, n)
    if hole:
        deep = h if deep is None else deep
        out -= turn([(0, h - deep), (hole, h - deep), (hole, h - hole * .3), (hole * 1.3, h + .0002), (0, h + .0002)], p, d, 18)
    return out


def tube(p0, p1, r, wall=.002, n=32):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    e = (p1 - p0) / np.linalg.norm(p1 - p0) * .001
    return cyl(p0, p1, r, n=n) - cyl(p0 - e, p1 + e, r - wall, n=n)


def nipple(p, d, r, L, wall=.0022, bead=.0012, n=28):
    """Hose fitting with a raised bead near its end."""
    return turn([(r - wall, 0), (r, 0), (r, L - .008), (r + bead, L - .006), (r + bead * .6, L - .003), (r - bead * .3, L), (r - wall, L)], p, d, n)


def gear(p, d, r, w, teeth, depth=None, bore=.01, fill=.5, tip=.55, web=None, holes=None):
    """Straight-tooth gear or timing sprocket; r is the tip radius. web = (inner r, outer r, thickness) dishes the middle. holes = (count, radius, circle)."""
    depth = 2.0 * r / teeth if depth is None else depth
    pts = []
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        q = 2 * math.pi / teeth
        for rr, f in ((r - depth, -fill / 2 - .06), (r, -fill * tip / 2), (r, fill * tip / 2), (r - depth, fill / 2 + .06)):
            pts.append((rr * math.cos(a + q * f), rr * math.sin(a + q * f)))
    m = CS([pts]).extrude(w)
    c = w * .06
    m ^= turn([(0, 0), (r - depth * .6, 0), (r, depth * .4), (r, w - depth * .4), (r - depth * .6, w), (0, w)], ORG, (0, 0, 1), 96)
    if web:
        a, b, t = web
        m -= turn([(a, -.001), (b, -.001), (b - .001, (w - t) / 2), (a + .001, (w - t) / 2)], ORG, (0, 0, 1), 64) + turn([(a + .001, (w + t) / 2), (b - .001, (w + t) / 2), (b, w + .001), (a, w + .001)], ORG, (0, 0, 1), 64)
    if holes:
        k, hr, hc = holes
        m -= U([cyl((hc * math.cos(a), hc * math.sin(a), -.01), (hc * math.cos(a), hc * math.sin(a), w + .01), hr, n=28) for a in np.linspace(0, 2 * math.pi, k + 1)[:-1]])
    if bore:
        m -= cyl((0, 0, -.01), (0, 0, w + .01), bore, n=32)
    return place(m, p, frame(d))


def vpulley(p, d, r, w, ribs=5, bore=.008, hub=.018, web=.004, dish=.35, holes=0):
    """Pressed or cast poly-V pulley. The belt runs in the ribs, the web is dished between rim and hub."""
    pitch, g = .00356, .0028
    w = max(w, ribs * pitch + .004)
    z0 = (w - ribs * pitch) / 2
    pr = [(r - .009, 0), (r + .0012, 0), (r + .0012, z0 - .0006)]
    for i in range(ribs):
        pr += [(r - .0002, z0 + i * pitch + .0004), (r - g, z0 + (i + .5) * pitch), (r - .0002, z0 + (i + 1) * pitch - .0004)]
    pr += [(r + .0012, w - z0 + .0006), (r + .0012, w), (r - .009, w)]
    zc = w * dish
    m = U(turn(pr, ORG, (0, 0, 1), 72), turn([(0, zc), (r - .006, zc), (r - .006, zc + web), (0, zc + web)], ORG, (0, 0, 1), 64), turn([(0, 0), (hub, 0), (hub, w * .9), (hub * .9, w), (0, w)], ORG, (0, 0, 1), 40))
    if holes:
        hc = (hub + r - .009) / 2
        m -= U([cyl((hc * math.cos(a), hc * math.sin(a), -.01), (hc * math.cos(a), hc * math.sin(a), w + .01), (r - .009 - hub) * .30, n=24) for a in np.linspace(0, 2 * math.pi, holes + 1)[:-1]])
    if bore:
        m -= cyl((0, 0, -.01), (0, 0, w + .01), bore, n=28)
    return place(m, p, frame(d))


def bearing(p, d, r0, r1, w, balls=9):
    """Open ball bearing: two races and the balls."""
    t = (r1 - r0) * .30
    m = U(turn([(r0, 0), (r0 + t, 0), (r0 + t, w), (r0, w)], ORG, (0, 0, 1), 40), turn([(r1 - t, 0), (r1, 0), (r1, w), (r1 - t, w)], ORG, (0, 0, 1), 48),
          [ball(((r0 + r1) / 2 * math.cos(a), (r0 + r1) / 2 * math.sin(a), w / 2), (r1 - r0) * .27, 12) for a in np.linspace(0, 2 * math.pi, balls + 1)[:-1]])
    return place(m, p, frame(d))


def clamp(p, d, r, w=.010, up=None):
    """Spring band clamp for a hose of radius r, with its two pinch tabs."""
    m = turn([(r, 0), (r + .0011, 0), (r + .0011, w), (r, w)], ORG, (0, 0, 1), 40)
    m += U([rbox((r + .0060, y, w / 2), (.0125, .0011, w * .62), .0005, 6) for y in (-.0045, .0045)], [cyl((r + .0115, y - .001, w / 2), (r + .0115, y + .001, w / 2), .0022, n=12) for y in (-.0045, .0045)])
    return place(m, np.asarray(p, float) - np.asarray(d, float) / np.linalg.norm(d) * w / 2, _aim(d, up))


def _aim(d, up=None):
    F = frame(d)
    if up is None:
        return F
    d = F[:, 2]
    u = np.asarray(up, float)
    u = u - d * (u @ d)
    if np.linalg.norm(u) < 1e-6:
        return F
    u /= np.linalg.norm(u)
    return np.column_stack([u, np.cross(d, u), d])


def plug(p, d, up=None, w=.020, t=.014, L=.022, pins=2):
    """Weather-tight electrical connector: shell, lock tab, rear seal and wires leaving along d. Returns (housing, wires)."""
    h = U(rbox((0, 0, L * .45), (t, w, L * .9), .0022, 6), rbox((0, 0, L * .22), (t + .0030, w + .0030, L * .30), .0018, 6),
          rbox((t / 2 + .0022, 0, L * .50), (.0026, w * .42, L * .74), .0009, 6), rbox((t / 2 + .0032, 0, L * .80), (.0040, w * .50, .0040), .0010, 6),
          [rbox((0, s * (w / 2 + .0006), L * .60), (t * .5, .0016, L * .50), .0006, 6) for s in (-1, 1)])
    wires = U([cyl((0, (i - (pins - 1) / 2) * min(.0045, w / (pins + .5)), L * .8), (0, (i - (pins - 1) / 2) * min(.0045, w / (pins + .5)), L + .012), .0013, n=8) for i in range(pins)])
    F = _aim(d, up)
    return place(h, p, F), place(wires, p, F)


def flange(outline_pts, a, b, plane='xz', bolts=(), hole=.0045, r=.004, bore=None):
    """Flat gasket flange from a 2D outline, with bolt holes at 2D points and an optional (x, y, r) bore."""
    m = ext(outline(outline_pts, r), a, b, plane)
    lo, hi = min(a, b) - .002, max(a, b) + .002
    cut = [ext(CS.circle(hole, 20).translate([float(x), float(y)]), lo, hi, plane) for x, y in bolts]
    if bore is not None:
        cut.append(ext(CS.circle(float(bore[2]), 48).translate([float(bore[0]), float(bore[1])]), lo, hi, plane))
    return m - U(cut) if cut else m


def fins(p, d, u, size, n, t=.0012):
    """n cooling fins. size = (length along u, height along d, total width across)."""
    F = _aim(d, u)
    L, h, w = size
    return U([place(rbox((0, y, h / 2), (L, t, h), t * .4, 6), p, F) for y in np.linspace(-w / 2, w / 2, n)])


def bellows(p0, p1, r0, r1, folds, wall=.0016, n=36):
    """Rubber boot whose folds run from radius r0 at p0 to r1 at p1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    out = [(r0, 0), (r0, L * .05)]
    for i in range(folds):
        t = .06 + .88 * (i + .5) / folds
        s = .88 / folds
        r = r0 + (r1 - r0) * t
        k = min(.30 * r, s * L * .75)
        out += [(r - k * .15, L * (t - s * .42)), (r + k * .55, L * (t - s * .10)), (r + k * .55, L * (t + s * .10)), (r - k * .15, L * (t + s * .42))]
    out += [(r1, L * .95), (r1, L)]
    return turn(out + [(max(r - wall, .001), z) for r, z in out[::-1]], p0, p1 - p0, n)


def knurl(m, p, d, r, h, n=36, depth=.0008):
    """Cut straight grip grooves into the rim of a round part."""
    F = frame(d)
    return m - U([place(cyl((r * math.cos(a), r * math.sin(a), 0), (r * math.cos(a), r * math.sin(a), h), depth, n=6), p, F) for a in np.linspace(0, 2 * math.pi, n + 1)[:-1]])


def emboss(m, s, p, d, up, size, h=.0008):
    """Raise a line of text on a face. p is the text's centre. Use only words that are known to be on the real part."""
    t = text2d(s)
    b = t.bounds()
    t = t.translate([-(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2]).scale([size, size])
    z = np.asarray(d, float) / np.linalg.norm(d)
    y = np.asarray(up, float)
    y = y - z * (y @ z)
    y /= np.linalg.norm(y)
    return m + place(t.extrude(h + .001).translate([0, 0, -.001]), p, np.column_stack([np.cross(y, z), y, z]))


def mark(w, base, high, dome=0., foot=-.003, n=96):
    """Toyota's three ovals, w wide, as rounded strokes. base: height of the edges, high: how much the middle of a stroke stands above them; dome: how much the whole mark bulges"""
    q = np.linspace(0, 2 * np.pi, n, endpoint=False)
    s = np.array([0, .05, .13, .26, .40, .60, .74, .87, .95, 1])
    out = []
    for up, (a, b, c), (a1, b1, c1) in ((1, (.500, .3140, 0), (.434, .2680, 0)), (.88, (.392, .1530, .1500), (.336, .0990, .1610)), (.72, (.116, .2900, .0100), (.060, .2320, .0130))):
        o, i_ = [np.column_stack([x * np.cos(q), z + y * np.sin(q)]) * w for x, y, z in ((a, b, c), (a1, b1, c1))]
        rows = []
        for k in s:
            p = o + (i_ - o) * k
            rows.append(np.column_stack([p, base + high * up * np.minimum(1, 1.2 * np.sqrt(1 - (2 * k - 1)**2)) - dome * (p**2).sum(1)]))
        rows = [np.column_stack([o, np.full(n, foot)])] + rows + [np.column_stack([i_, np.full(n, foot)])]
        m = len(rows)
        g = np.arange(m * n).reshape(m, n)
        A, B, C, D = [x.ravel() for x in (g, np.roll(g, -1, 1), np.roll(np.roll(g, -1, 0), -1, 1), np.roll(g, -1, 0))]
        f = np.vstack([np.column_stack([A, B, C]), np.column_stack([A, C, D])])
        e = solid(np.vstack(rows), f)
        out.append(e if e.volume() > 0 else solid(np.vstack(rows), f[:, ::-1]))
    return U(out)


def lite(m, n):
    """Bring a soft shape down to about n triangles. Collapses edges by quadric error, which keeps curves round where simplify() leaves dents."""
    import bpy
    v, f = arrays(m)
    if len(f) <= n:
        return m
    me = bpy.data.meshes.new('lite')
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('lite', me)
    bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new('d', 'DECIMATE')
    d.ratio, d.use_collapse_triangulate = n / len(f), True
    q = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q.calc_loop_triangles()
    v, f = np.empty(len(q.vertices) * 3), np.empty(len(q.loop_triangles) * 3, int)
    q.vertices.foreach_get('co', v)
    q.loop_triangles.foreach_get('vertices', f)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return solid(v.reshape(-1, 3), f.reshape(-1, 3))
