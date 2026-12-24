"""Shared by the accessory modules: bevelled plates, machined skins, wire bundles, springs. No assemblies of its own."""
from kit import *
import core
from core import mesh_up
from fittings import stepped

PDY, TDY = getattr(core, 'PDY', 0.), getattr(core, 'TDY', 0.)     # how much further out Toyota's belt planes lie than the van model's: accessory belts, timing belt

pol = lambda n, r, a=0.: [(r * math.cos(t), r * math.sin(t)) for t in a + np.linspace(0, 2 * np.pi, n + 1)[:-1]]
polar = lambda r, deg, z=None: V(r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))) if z is None else V(r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z)
disc = lambda r, c=(0, 0), n=32: CS.circle(r, n).translate([float(c[0]), float(c[1])])
grow2 = lambda cs, d, n=20: cs.offset(d, m3.JoinType.Round, 2., n)
merge = lambda *a: CS.batch_boolean([q for x in a for q in (x if isinstance(x, (list, tuple)) else [x])], m3.OpType.Add)
fillet = lambda cs, r, n=20: grow2(grow2(cs, r, n), -r, n)      # rounds the inside corners of an outline
soft = lambda cs, r, n=20: grow2(grow2(cs, -r, n), r, n)        # rounds the outside corners
ring = lambda m, n, a=0.: [m.rotate([0, 0, a + 360 / n * i]) for i in range(n)]
LEAN = 16.                                                       # degrees the engine leans back in the car, within half a degree. From RM915E 14-141, a true front view: laid over the lab engine, which stands upright, it fits only when turned by this much
FY, FB = frame((0, 1, 0)), frame((0, -1, 0))                    # a unit drawn along its own shaft: FY has x forward, y up, shaft toward the belts; FB has x rearward, y up, shaft toward the gearbox


def sector(r0, r1, a0, a1, n=None):
    """Slice of a ring between angles a0 and a1, degrees."""
    n = n or max(2, int((a1 - a0) / 6) + 1)
    return outline([(r * math.cos(t), r * math.sin(t)) for r, q in ((r1, (a0, a1)), (r0, (a1, a0))) for t in np.radians(np.linspace(*q, n))])


def ear(p, c, r, r1=None, n=28):
    """Outline of a lug: from a round pad at p back to a wider root at c."""
    return CS.batch_hull([disc(r, p, n), disc(r1 or r * 1.3, c, n)])


def _inset(q, d):
    """Move every corner of a closed outline inward by d, keeping the corner count. Outer outlines run counter-clockwise, holes clockwise."""
    e = np.roll(q, -1, 0) - q
    e /= np.maximum(np.linalg.norm(e, axis=1), 1e-12)[:, None]
    n = np.column_stack([-e[:, 1], e[:, 0]])
    b = n + np.roll(n, 1, 0)
    return q + b * (d / np.maximum(.35, 1 + np.einsum('ij,ij->i', n, np.roll(n, 1, 0))))[:, None]


def plate(cs, z0, z1, c=.0004, steps=1, only=None):
    """Flat piece with its edges broken all round by c; steps > 1 rounds them. only='top' or 'bottom' leaves the other end sharp."""
    if not isinstance(cs, CS):
        cs = outline(cs)
    polys = [np.asarray(p, float) for p in cs.simplify(c * .04).to_polygons() if len(p) > 2]
    t = np.linspace(0, np.pi / 2, steps + 1)
    lo = [(z0, 0.)] if only == 'top' else [(z0 + c * (1 - math.sin(a)), c * (1 - math.cos(a))) for a in t[::-1]]
    hi = [(z1, 0.)] if only == 'bottom' else [(z1 - c * (1 - math.sin(a)), c * (1 - math.cos(a))) for a in t]
    lev = lo + hi
    vs, fs, k = [], [], 0
    N = sum(len(p) for p in polys)
    for z, d in lev:
        vs += [np.column_stack([_inset(p, d) if d else p, np.full(len(p), z)]) for p in polys]
    for l in range(len(lev) - 1):
        o = l * N
        for p in polys:
            i = np.arange(len(p))
            j = np.roll(i, -1)
            fs += [np.column_stack([o + i, o + j, o + N + j]), np.column_stack([o + i, o + N + j, o + N + i])]
            o += len(p)
    tri = np.asarray(m3.triangulate([p.astype('f4') for p in polys]))
    return solid(np.vstack(vs), np.vstack(fs + [tri[:, ::-1], tri + (len(lev) - 1) * N]))


def thin(m, n):
    """The same surface with about n triangles, so flat areas of a casting cost little."""
    import bpy
    v, f = arrays(m)
    if len(f) <= n:
        return m
    me = bpy.data.meshes.new('thin')
    me.from_pydata((v * 100).tolist(), [], f.tolist())
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new('d', 'DECIMATE').ratio = n / len(f)
    q = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    q.calc_loop_triangles()
    v, f = np.array([p.co[:] for p in q.vertices]) / 100, np.array([t.vertices[:] for t in q.loop_triangles])
    bpy.data.objects.remove(ob)
    return solid(v, f)


def faced(m, rough, *cuts, mat='machined', skin=.00012, holes=(), n=12000):
    """Machine a casting. The raw body is thinned to about n triangles first, so the cutters leave true faces and bores. Each cut is taken away, and the metal within a hair of the new faces becomes bright; `holes` are cut too, without a bright rim. The body is divided last and with one cut, so the two parts meet without a crack. Returns [(rough body, rough), (faces, mat)]."""
    flat = lambda cs: [q for c in cs for q in (c if isinstance(c, (list, tuple)) else [c])]
    cuts = flat(cuts)
    near = U([grown(c, skin) for c in cuts])
    m = (thin(m, n) - U(cuts + flat(holes))).simplify(5e-6)
    return [(m - near, rough), (m ^ near, mat)]


def lean(geo, k):
    """Drop the splinters that cutting leaves: each part keeps about the share k of its triangles."""
    return [(thin(m, int(m.num_tri() * k)), t) for m, t in geo]


def slim(asm, k, **own):
    """Last pass over a finished assembly: every piece above 1500 triangles keeps the share k of them, or the share given for it by name (a list: one for each of its materials)."""
    for i, p in PIECE.items():
        if p['asm'] == asm and not p.get('same') and (i in own or sum(m.num_tri() for m, _ in p['geo']) > 1500):
            w = own.get(i, k)
            p['geo'] = [q for j, g in enumerate(p['geo']) for q in lean([g], w[j] if isinstance(w, list) else w)]


def tap_in(W, T, d, deep, **o):
    """Cutter for a tapped hole in its place T of a unit that stands at W in the van, threaded all the way down and in step with every screw core.mesh_up turns. T's own z is the way out. A unit drawn to another scale gets the hole in true millimeters."""
    Q = W @ T
    Q[:3, :3] /= np.linalg.norm(Q[:3, 2])
    return put(stepped(Q, d, deep, **o), np.linalg.inv(W))


def in_mesh(**deg):
    """Turns screws, studs and nuts about their own axis by so many degrees (a list: one for each copy), until the thread runs in step with the one it sits in. The angles are measured: the turn at which the two share the least metal."""
    for i, q in deg.items():
        p = PIECE[i]
        p['at'] = [T @ xf(R=rot('z', g)) for T, g in zip(p['at'], q if isinstance(q, list) else [q] * len(p['at']))]


def grown(c, e):
    """A cutter scaled up by about e on every side."""
    b = np.array(c.bounding_box())
    mid, s = (b[:3] + b[3:]) / 2, 1 + 2 * e / np.maximum(b[3:] - b[:3], 1e-9)
    return c.translate([float(-x) for x in mid]).scale([float(x) for x in s]).translate([float(x) for x in mid])


def frames(path):
    """Frames along a path that do not twist: (points, side, up)."""
    p = np.asarray(path, float)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u, U_, W_ = frame(t[0])[:, 0], [], []
    for i in range(len(p)):
        u = u - t[i] * (u @ t[i])
        u /= np.linalg.norm(u)
        U_.append(u)
        W_.append(np.cross(t[i], u))
    return p, np.array(U_), np.array(W_)


HEX7 = [(0, 0)] + [(2.04 * math.cos(a), 2.04 * math.sin(a)) for a in np.arange(6) * np.pi / 3]


def bundle(path, r, lay=HEX7, n=6, twist=0.):
    """Wires of radius r lying side by side along a path; lay lists their places in wire radii. twist in turns over the length."""
    p, u, w = frames(path)
    a = np.linspace(0, 2 * np.pi * twist, len(p))
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return U([pipe(p + r * (x * (u * c + w * s) + y * (w * c - u * s)), r, n, smooth=False) for x, y in lay])


def spring(R, r, h, turns, n=8, seg=18, closed=1.):
    """Compression spring standing on z = 0, its end coils closed and ground flat."""
    t = np.linspace(0, turns, int(turns * seg) + 1)
    k = (h - 2 * r * (closed * 2 + .02) - 0 * r) / (turns - 2 * closed)
    z = np.where(t < closed, t * 2 * r, np.where(t > turns - closed, h - 2 * r - (turns - t) * 2 * r, closed * 2 * r + (t - closed) * k))
    a = 2 * np.pi * t
    m = pipe(np.column_stack([R * np.cos(a), R * np.sin(a), z * 1.004 + r]), r, n, smooth=False)
    return m ^ box((0, 0, h / 2), (4 * R, 4 * R, h - .4 * r))


def stud(d, below, plain, above, pitch=None, n=24, r=None):
    """Stud threaded at both ends: z = 0 is the face it stands on, `below` in the metal, a plain waist, then `above` for the nut."""
    r = r or d / 2
    return U(thread(d, pitch or PITCH[round(d * 1000)], 0, below, n).transform(np.column_stack([rot('x', 180), [0, 0, 0]])), turn([(0, -.0004), (d * .43, -.0004), (r, .0004), (r, plain - .0004), (d * .43, plain + .0004), (0, plain + .0004)], n=n), thread(d, pitch or PITCH[round(d * 1000)], 0, above, n).rotate([180, 0, 0]).translate([0, 0, plain + above]))


def drilled(d, deep, cut_, pitch=None, n=12):
    """Cutter for a blind hole whose thread is only cut where it can be seen: `cut_` deep, then plain to `deep`. Mouth at z = 0, going down along -z."""
    return thread(d, pitch or PITCH[round(d * 1000)], -cut_, .0004, n, inner=True) + turn([(0, -deep - d * .25), (d * .43, -deep), (d * .43, -cut_ + .0002), (0, -cut_ + .0002)], n=n) + turn([(0, -d * .06), (d * .5, -d * .06), (d * .57, .0004), (0, .0004)], n=n)


def cog(n, m, add=1., ded=1.2, slim=.04, pa=20., k=4):
    """Outline of a spur gear with involute teeth, one tooth centred on +x. n teeth of module m; slim: how much thinner than half the pitch each tooth is, in modules. For a ring gear cut cog(n, m, 1.2, 1., -.04) out of a disc."""
    r, a = n * m / 2, math.radians(pa)
    rb, ra, rf = r * math.cos(a), r + add * m, r - ded * m
    inv = lambda x: math.tan(x) - x
    half = lambda q: (math.pi / 2 - slim) / n + inv(a) - inv(math.acos(min(1, rb / q)))
    R = np.linspace(max(rf, rb), ra, k)
    side = [(rf, half(R[0]))] * (rf < rb) + [(q, half(q)) for q in R]
    tooth = [(q, -h) for q, h in side] + [(q, h) for q, h in side[::-1]]
    return outline([(q * math.cos(t + 2 * math.pi * i / n), q * math.sin(t + 2 * math.pi * i / n)) for i in range(n) for q, t in tooth])


def splined(r, n, depth):
    """Outline of a shaft with n square splines cut `depth` deep into radius r."""
    return outline([(q * math.cos(t), q * math.sin(t)) for i in range(n) for q, t in [(r - depth, 2 * math.pi / n * (i + .02)), (r, 2 * math.pi / n * (i + .06)), (r, 2 * math.pi / n * (i + .48)), (r - depth, 2 * math.pi / n * (i + .52))]])


def strap(pts, t):
    """Edge view of a strip of sheet metal, t to each side of a line."""
    p = np.asarray(pts, float)[:, :2]
    d = np.gradient(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None] * t
    return outline(np.vstack([p + n, (p - n)[::-1]]))


def linked(a, pairs):
    """Tie pieces to the book: 'piece=book_piece ...', without the assembly's own prefix; one word when both have the same name."""
    pre = next(i for i, p in PIECE.items() if p['asm'] == a).split('_')[0]
    for q in pairs.split():
        i, _, b = q.partition('=')
        PIECE[f'{pre}_{i}']['book'] = f'{a}/{b or i}'


def grooves(R, w, n, z0=0., p=.00356, deep=.0029):
    """Rim of a ribbed pulley, as profile points from z0 to z0 + w: n grooves cut into radius R."""
    s = z0 + (w - n * p) / 2
    return [(R, z0)] + [q for i in range(n) for q in ((R, s + i * p + .0004), (R - deep, s + (i + .5) * p - .0004), (R - deep, s + (i + .5) * p + .0004), (R, s + (i + 1) * p - .0004))] + [(R, z0 + w)]


def wavy(ri, ro, t, amp, waves, n=120):
    """Wave washer centred on z = 0."""
    m = turn([(ri, -t / 2), ((ri + ro) / 2, -t / 2), (ro, -t / 2), (ro, t / 2), ((ri + ro) / 2, t / 2), (ri, t / 2)], n=n)
    return m.warp_batch(lambda v: np.column_stack([v[:, :2], v[:, 2] + amp * np.cos(waves * np.arctan2(v[:, 1], v[:, 0]))]))


# ---- does it work: shared by the moves() of these modules ----
def shapes(F, ids):
    """Finished pieces, copy by copy, in frame F: {id: [solid, ...]}."""
    return {i: [put(U([m for m, _ in geo_of(i)]), np.linalg.inv(F) @ T) for T in PIECE[i]['at']] for i in ids}


def shared(a, b):
    """Metal in the same place, mm3."""
    p, q = np.array(a.bounding_box()), np.array(b.bounding_box())
    return 0. if (p[3:] < q[:3]).any() or (q[3:] < p[:3]).any() else (a ^ b).volume() * 1e9



def grip(mod, need=.85, skip=()):
    """Bolts and studs of a module that lack metal round their thread: round the lower end a ring just outside the thread, up to 1 mm thick, must lie in the pieces named in `fits` over at least `need` of the threaded length. Returns lines."""
    out = []
    for i, p in PIECE.items():
        if p['mod'] != mod or not p.get('thread') or i in skip or 'nut' in i:
            continue
        d, pitch, l = p['thread']
        lo = min(m.bounding_box()[2] for m, _ in geo_of(i))
        wall = min(.001, .18 * d)
        ring = lambda a, b: turn([(d / 2 + .0002, a), (d / 2 + .0002 + wall, a), (d / 2 + .0002 + wall, b), (d / 2 + .0002, b)], n=24)
        full = ring(0, l - 2 * pitch).volume()
        for k, T in enumerate(p['at']):
            r = put(ring(lo, lo + l + .004), T)
            v = sum((r ^ put(m, Q)).volume() for j in p['fits'] if j in PIECE for Q in PIECE[j]['at'] for m, _ in geo_of(j)) / full
            if v < need:
                out.append('%s, copy %d: only %.0f percent of its thread has metal round it' % (i, k + 1, 100 * v))
    return out


def spaces(solids, lo, hi, points, h=.0003):
    """Where fluid can get to. The box lo..hi is cut into cells of size h; one more cell is closed round all metal, so a running gap counts as shut. points: name -> place; returns name -> number of its space (0 = in metal)."""
    from PIL import Image, ImageDraw
    from scipy import ndimage
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / h).astype(int)
    o = np.zeros((n[2], n[1], n[0]), bool)
    area = lambda r: np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])
    for s in solids:
        b = np.array(s.bounding_box())
        for k in range(max(0, int((b[2] - lo[2]) / h)), min(n[2], int((b[5] - lo[2]) / h) + 2)):
            c = s.slice(lo[2] + (k + .5) * h)
            if not c.is_empty():
                im = Image.new('1', (int(n[0]), int(n[1])))
                d = ImageDraw.Draw(im)
                for r in sorted(c.to_polygons(), key=lambda r: -abs(area(r))):
                    d.polygon([tuple(q) for q in (r - lo[:2]) / h - .5], fill=int(area(r) > 0))
                o[k] |= np.array(im)
    lab = ndimage.label(~ndimage.binary_dilation(o))[0]
    return {i: int(lab[tuple(((np.asarray(p, float) - lo) / h).astype(int)[::-1])]) for i, p in points.items()}
