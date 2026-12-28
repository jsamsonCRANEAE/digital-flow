"""Look at and test the engine lab.

    python labtool.py list [assembly]                       what is registered: copies, triangles, size in mm
    python labtool.py each out.png piece piece@40,20 ...    each piece on its own (a sheet; default two views each, or around,up)
    python labtool.py asm out.png assembly [40,20 ...]      the assembly put together, then moved apart, from each angle. Add =open or =closed for one of them, #id,id to leave pieces out
    python labtool.py check [assembly ...]                  solids, pieces that fall into loose bits, step coverage, pieces that overlap, pieces that hit something on the way out, and threads with no metal round them
    python labtool.py fit [assembly ...]                    the assemblies in the engine together: what runs into what between one and the next. Without a name, also whether oil can get out into the open (flood.py)
    python labtool.py sign [assembly ...]                   a mark of each piece's shape, written into the inspector's report

Pictures are rendered in Cycles, one at a time on two threads. Around 0 looks from the front of the van, 90 from the timing end, 180 from the firewall."""
import importlib, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import kit
from geo import arrays, corner_normals, U
from materials import MATS
from manifold3d import CrossSection as CS, OpType

NOT = {'kit', 'labtool', 'export', 'films'}


def load(only=()):
    """Register every module in this folder, or only the named ones (and what they import)."""
    for f in sorted(HERE.glob('*.py')):
        if f.stem not in NOT and (not only or f.stem in only):
            importlib.import_module(f.stem)


def solid_at(i, n=0, d=None):
    T = kit.PIECE[i]['at'][n]
    m = kit.put(ONE[i], T)
    return m if d is None else m.translate([float(x) for x in d])


class _One(dict):
    def __missing__(self, i):
        self[i] = m = U([q for q, _ in kit.geo_of(i)])
        return m


ONE = _One()


def bits(i):
    """Volumes in mm3 of the bodies a piece consists of, largest first. A real piece is one; crumbs under .01 mm3 are left out."""
    return sorted((v for m in ONE[i].decompose() if (v := m.volume() * 1e9) > .01), reverse=True)


def tris(i):
    return sum(m.num_tri() for m, _ in kit.geo_of(i))


def names(args):
    return [a for a in kit.ASM if not args or a in args]


def show(args):
    total = drawn = 0
    for a in names(args):
        P = [p for p in kit.PIECE.values() if p['asm'] == a]
        print(f"\n{a}: {kit.ASM[a]['name']}  {len(P)} pieces, {sum(len(p['at']) for p in P)} with copies, {len(kit.STEP[a])} steps" + ('  (unit)' if kit.ASM[a]['unit'] else ''))
        for p in P:
            b = np.array(ONE[p['id']].bounding_box())
            t = tris(p['id'])
            total += 0 if p['same'] else t
            drawn += t * len(p['at']) * len(kit.ASM[a]['places'])
            print(f"  {p['id']:28s} x{len(p['at']):<3d} {t:7d} tris  {' x '.join(f'{x * 1000:.1f}' for x in b[3:] - b[:3]):24s} {p['src']}" + (f"  = {p['same']}" if p['same'] else ''))
    print(f'\n{total} triangles to download, {drawn} drawn')


def _over(m, k, limit):
    """mm3 two pieces share, if that is a fault. Up to `limit` is forgiven only while the shared metal is as thin as a thread: a corner of one piece inside the other is a fault however small the limit makes it look."""
    v = (m ^ k).volume() * 1e9
    return v if v > limit or (v > .6 and buried(m, k)) else 0


def slack(a, b):
    """mm3 of overlap to forgive: threads never line up tooth for tooth with the thread they sit in."""
    v = .6
    for p in (kit.PIECE[a], kit.PIECE[b]):
        if p['thread']:
            d, s, l = (x * 1000 for x in p['thread'])
            v = max(v, math.pi * d * l * s * .32)
    return v


def sign(id):
    """A short mark of a piece's shape. The inspector writes it beside the measurements, so a later change shows."""
    m = ONE[id]
    return '/'.join(str(round(x)) for x in [m.volume() * 1e10, m.surface_area() * 1e8, *[c * 1e6 for c in m.bounding_box()]])


def alike(a, b):
    """The same shape? The last digit of a volume can differ from one run to the next, because the solids are added up in parallel"""
    a, b = ([float(x) for x in (s or '').split('/') if x] for s in (a, b))
    return len(a) == len(b) and all(abs(x - y) <= max(3, 2e-6 * abs(x)) for x, y in zip(a, b))


def signs(args):
    print(json.dumps({i: sign(i) for i, p in kit.PIECE.items() if p['asm'] in names(args)}, indent=1))


def buried(a, b):
    """How thick the shared metal of two pieces that may touch is, if it is more than a thread or a press fit."""
    q = a ^ b
    v, s = q.volume(), q.surface_area()
    return 2000 * v / s if v > 2e-9 and 2 * v / s > .0009 else 0


def fit(args):
    """The finished assemblies in the engine together: what runs into what between one assembly and the next."""
    A, S, thin = names(args), [], {}
    for p in kit.PIECE.values():
        if p['asm'] in A:
            a = kit.ASM[p['asm']]
            for q, T in enumerate(a['places']):
                T = T @ a['lean'][q] if p['lean'] and a['lean'] else T
                for n in range(len(p['at'])):
                    m = kit.put(ONE[p['id']], T @ p['at'][n])
                    S.append((p, q, m, np.array(m.bounding_box())))
    lo, hi, seen = np.array([s[3][:3] for s in S]), np.array([s[3][3:] for s in S]), {}
    for x, (p, q, m, b) in enumerate(S):
        for y in np.nonzero(((lo < b[3:]) & (hi > b[:3])).all(1))[0]:
            r, w, k, _ = S[y]
            if y <= x or (p['asm'] == r['asm'] and q == w):
                continue
            i, j = p['id'], r['id']
            if j in (kit.WAITS.get(i), *(b for b, o in kit.WAITS.items() if o == i)):         # never on together
                continue
            soft = j in p['fits'] or i in r['fits']
            v = buried(m, k) if soft else _over(m, k, slack(i, j))
            if not v and not soft and (p['thread'] or r['thread']) and _over(m, k, .6):
                thin[i, j] = thin.get((i, j), 0) + 1
            if v:
                c = (m ^ k).bounding_box()
                z = seen.setdefault((i, j, soft), [0, 0, None])
                z[0] += 1
                if v > z[1]:
                    z[1:] = v, ((np.array(c[:3]) + c[3:]) / 2).round(4).tolist()
    from core import reach
    wet = [t for f, m in list(sys.modules.items()) if hasattr(m, 'passages') and (HERE / f'{f}.py').exists() for t in reach(m.passages(), getattr(m, 'OWN', ()))]      # a module names its oil and water passages in passages(), and the screws that belong there in OWN
    for t in wet:
        print('  WET ' + t)
    out, on = [], [i for i, s in enumerate(S) if s[0]['id'] not in kit.WAITS]
    if not args:
        from flood import leaks, HOLDS
        own = [i for i in on if S[i][0]['asm'] in HOLDS]
        out = list(leaks([S[i][2] for i in on], lo[own].min(0), hi[own].max(0)))
    for t, at in out:
        w = [] if at is None else sorted((m.min_gap(kit.ball(tuple(at), .0005, 8), .03), p['id']) for p, _, m, b in (S[i] for i in on) if (b[:3] < at + .02).all() and (b[3:] > at - .02).all())
        print('  OUT ' + t + ('' if at is None else f' near {at.round(4).tolist()}, at ' + ', '.join(dict.fromkeys(i for _, i in w[:3]))))
    for (i, j, soft), (c, v, at) in sorted(seen.items(), key=lambda q: -q[1][1]):
        print(f"  {kit.PIECE[i]['asm']}.{i} / {kit.PIECE[j]['asm']}.{j}: {c} places, " + (f'share solid metal {v:.1f} mm thick' if soft else f'overlap, worst {v:.1f} mm3') + f' near {at}')
    if thin:
        print('  taken for a thread in its hole, though neither piece names the other in fits: ' + ', '.join(f'{i} / {j}' for i, j in thin))
    print(f'{len(seen) + len(wet) + len(out)} things to look at' if seen or wet or out else 'the assemblies fit together')


def standing(only=()):
    """Every copy of every piece where it stands in the engine: (piece, copy, 4x4)."""
    for p in list(kit.PIECE.values()):
        a = kit.ASM[p['asm']]
        for q, T in enumerate(a['places']):
            if not only or (p['asm'] in only and q == 0):
                T = T @ a['lean'][q] if p['lean'] and a['lean'] else T
                yield from ((p, n, T @ p['at'][n]) for n in range(len(p['at'])))


def others(a):
    """Bring in the modules not loaded yet: a stud of one assembly often sits in a piece of another."""
    for f in sorted(HERE.glob('*.py')):
        if f.stem not in NOT and f.stem not in sys.modules:
            try:
                importlib.import_module(f.stem)
            except Exception as e:                              # somebody is at work on that one
                print(f'  could not load {f.stem} to look for threads in it: {type(e).__name__} {e}')


def held(id, T, around):
    """How a thread sits: millimeters of its length that engage in metal with a wall round it, and millimeters where the wall is missing. around: [(solid, 4x4)]"""
    p, own = kit.PIECE[id], ONE[id]
    d, pitch = p['thread'][0], abs(p['thread'][1])             # a left-hand thread has a negative pitch
    ring = lambda r0, r1: CS.circle(r1, 48) - CS.circle(max(r0, 1e-5), 48)
    inner, wall, core, rim = ring(d / 2 - .45 * pitch, d / 2 - .1 * pitch), ring(d / 2 + .0003, d / 2 + .0011), ring(d / 2 - .65 * pitch - .0006, d / 2 - .65 * pitch), ring(d / 2 + .0002, d / 2 + .0008)
    part = lambda c, k: (c ^ k).area() / k.area()
    z0, z1 = own.bounding_box()[2], own.bounding_box()[5]
    box = CS.square([d + .004] * 2, True).extrude(z1 - z0).translate([0, 0, z0])
    near = [q for m, W in around if not (q := kit.put(m, np.linalg.inv(T) @ W) ^ box).is_empty()]
    good, thin, lip = 0, 0, {}                                 # lip: for each piece round the thread, how far its hole has been open at the side since the last slice that was closed all round
    n = max(6, round((z1 - z0) / .001))
    for z in z0 + (np.arange(n) + .5) * (z1 - z0) / n:
        me = own.slice(float(z))
        male = part(me, core) > .9
        if not male and part(me, rim) < .9:
            continue
        rings = [q.slice(float(z)) for q in near]
        c = CS.batch_boolean(rings, OpType.Add) if near else CS()
        if part(c, inner) > .3:
            k = max(range(len(rings)), key=lambda i: part(rings[i], inner))      # the piece that holds it here; a nut further up says nothing about the hole below
            if male and part(c, wall) < .9:
                thin += (z1 - z0) / n
                lip[k] = lip.get(k, 0) + (z1 - z0) / n
            else:
                good += (z1 - z0) / n
                lip[k] = 0
    return good * 1000, (thin - sum(q for q in lip.values() if q < .6 * d)) * 1000      # a hole that enters a sloping face is open at the lower side of its mouth


def carrier(p):
    """The piece whose thread this one turns with, for a piece that has none of its own: it names that piece in fits, and both have the same thread in the same place."""
    for q in map(kit.PIECE.get, p['fits']):
        if q and q['thread'] == p['thread'] and q['asm'] == p['asm'] and len(q['at']) == len(p['at']) and all(np.allclose(x, y) for x, y in zip(q['at'], p['at'])):
            return q['id']


def loose(a):
    """Threads of an assembly that are not screwed into anything, or whose hole breaks out through the side of its boss."""
    out = {}
    for full in (False, True):
        todo = [(p, n, T) for p, n, T in standing([a]) if p['thread'] and (not full or (p['id'], n) in out)]
        if full and todo:
            others(a)
        S = [(p, n, T, np.array(kit.put(ONE[p['id']], T).bounding_box())) for p, n, T in standing()] if todo else []
        for p, n, T in todo:
            b = np.array(kit.put(ONE[p['id']], T).bounding_box())
            good, thin = held(p['id'], T, [(ONE[q['id']], W) for q, k, W, c in S if (q['id'], k) != (p['id'], n) and (b[:3] < c[3:]).all() and (c[:3] < b[3:]).all()])
            out[p['id'], n] = good, thin
            if good > .7 * p['thread'][2] * 1000 and thin < 1.5:
                del out[p['id'], n]
    for (i, n), (good, thin) in out.items():
        c = carrier(kit.PIECE[i])
        if good < .5 and c and (c, n) not in out:               # no thread of its own, and the piece it is part of holds
            continue
        yield f"{i} {n}: of {kit.PIECE[i]['thread'][2] * 1000:.1f} mm of thread {good:.1f} sit in solid metal" + (f', and over {thin:.1f} mm the hole breaks out through the side' if thin >= 1.5 else '')


def check(args):
    bad, tried = 0, []
    for a in names(args):
        t0 = time.time()
        P = [p for p in kit.PIECE.values() if p['asm'] == a]
        print(f"\n== {a}: {len(P)} pieces")
        for p in P:
            for m, mt in kit.geo_of(p['id']):
                if m.status().name != 'NoError' or m.is_empty():
                    print('  EMPTY OR BROKEN', p['id'], mt)
                    bad += 1
                if mt not in MATS:                                                  # the export would stop at it
                    print(f"  NO SUCH FINISH {mt} on {p['id']}: take one from materials.py")
                    bad += 1
            v, why = bits(p['id']), getattr(sys.modules.get(p['mod']), 'APART', {}).get(p['id'])
            if len(v) > 1 and why:
                print(f"  in {len(v)} parts on purpose: {p['id']}, {why}")
            elif len(v) > 1:
                print(f"  LOOSE {p['id']} is {len(v)} separate bodies: " + ', '.join(f'{x:.2f}' for x in v[:6]) + ' mm3. Join them, or name the piece with the reason in APART of its module')
                bad += 1
        left = {(p['id'], n) for p in P for n in range(len(p['at']))}
        for s in kit.STEP[a]:
            for i, N in s['p']:
                for n in N:
                    if (i, n) not in left:
                        print('  LEAVES TWICE', i, n)
                        bad += 1
                    left.discard((i, n))
        if left:
            print('  NEVER LEAVES', sorted({i for i, _ in left}))
            bad += 1
        S = {(p['id'], n): solid_at(p['id'], n) for p in P for n in range(len(p['at']))}
        BB = {k: np.array(m.bounding_box()) for k, m in S.items()}
        near = lambda x, y: (x[:3] < y[3:]).all() and (y[:3] < x[3:]).all()
        ks, seen = list(S), {}
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                i, j = ks[x][0], ks[y][0]
                if not near(BB[ks[x]], BB[ks[y]]):
                    continue
                if j in kit.PIECE[i]['fits'] or i in kit.PIECE[j]['fits']:
                    if d := buried(S[ks[x]], S[ks[y]]):
                        print(f'  BURIED {i} {ks[x][1]} / {j} {ks[y][1]}: they share solid metal about {d:.1f} mm thick. Threads and press fits only share a thin skin. Is a hole missing?')
                        bad += 1
                    continue
                v = _over(S[ks[x]], S[ks[y]], slack(i, j))
                if v:
                    q = seen.setdefault((i, j), [0, 0, None])
                    q[0] += 1
                    if v > q[1]:
                        q[1], q[2] = v, np.array((S[ks[x]] ^ S[ks[y]]).bounding_box())
        for (i, j), (c, v, b) in sorted(seen.items(), key=lambda q: -q[1][1]):
            print(f"  OVERLAP {i} / {j}: {c} places, worst {v:.1f} mm3 near {((b[:3] + b[3:]) / 2).round(4).tolist()}")
            bad += 1
        rest = dict(S)
        for n_, s in enumerate(kit.STEP[a]):
            go = [(i, n) for i, N in s['p'] for n in N]
            for g in ([[k] for k in go] if s['apart'] else [go]):
                for k in g:
                    rest.pop(k, None)
                hit = {}
                for (i, n) in g:
                    if (i, n) not in S:
                        continue
                    p = kit.PIECE[i]
                    way = [np.zeros(3)] + [v[n] for v in p['via']] + [p['out'][n]]
                    pts = [w0 + (w1 - w0) * f for w0, w1 in zip(way, way[1:]) for f in (.04, .1, .2, .35, .5, .7, .85, 1)]
                    for d in pts:
                        m, b = S[(i, n)].translate([float(x) for x in d]), BB[(i, n)] + np.tile(d, 2)
                        for k, r in rest.items():
                            if k[0] not in p['flex'] and near(b, BB[k]):
                                lim = slack(i, k[0])
                                if k[0] in p['fits'] or i in kit.PIECE[k[0]]['fits']:                           # a press fit may rub until it is clear of its seat
                                    lim = max(lim, (S[(i, n)] ^ r).volume() * 1e9 * 1.05 + .6)
                                v = _over(m, r, lim)
                                if v and v > hit.get((i, k[0]), (0,))[0]:
                                    hit[(i, k[0])] = (v, (d * 1000).round(1).tolist())
                for (i, j), (v, d) in hit.items():
                    print(f"  IN THE WAY step {n_ + 1} \"{s['do'][:50]}\": {i} runs into {j}, {v:.1f} mm3 after moving {d} mm")
                    bad += 1
        for w in loose(a):
            print('  THREAD', w)
            bad += 1
        mod = next((sys.modules[m] for m in needed('check', [a]) if m in sys.modules), None)
        if hasattr(mod, 'moves') and mod not in tried:      # a module may turn its own mechanism: moves() returns what is wrong
            tried.append(mod)
            for w in mod.moves():
                print('  DOES NOT WORK', w)
                bad += 1
        print(f'  {time.time() - t0:.0f} s')
    print(f'\n{bad} things to fix' if bad else '\nall clear')


def render(out, shots, size, spp=32, cols=None):
    """shots: (label, [(piece id, 4x4)], (around, up))"""
    import bpy
    from mathutils import Matrix, Vector
    from PIL import Image, ImageDraw
    import materials
    from bench import turnstile
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = materials.build()
    me = {}

    def mesh(i):
        i = kit.PIECE[i]['same'] or i
        if i in me:
            return me[i]
        vs, fs, ns, mi, o, nm = [], [], [], [], 0, []
        for m, mt in kit.geo_of(i):
            v, f = arrays(m)
            nm += [mt] if mt not in nm else []
            vs.append(v), fs.append(f + o), ns.append(corner_normals(v, f).reshape(-1, 3))
            mi += [nm.index(mt)] * len(f)
            o += len(v)
        q = me[i] = bpy.data.meshes.new(i)
        q.from_pydata(np.vstack(vs).tolist(), [], np.vstack(fs).tolist())
        q.polygons.foreach_set('use_smooth', np.ones(len(mi), bool))
        q.normals_split_custom_set(np.vstack(ns).tolist())
        for k in nm:
            q.materials.append(mats[k])
        q.polygons.foreach_set('material_index', mi)
        return q
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces = spp, True, 5
    sc.render.threads_mode, sc.render.threads = 'FIXED', 2
    sc.render.resolution_x, sc.render.resolution_y = size
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .45, .48, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .55
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.lens, cam.data.clip_start = 70, .0005
    sc.collection.objects.link(cam)
    sc.camera = cam
    lamps = []
    for az, el, e, s in ((-55, 50, 1.0, .9), (70, 25, .45, 1.2), (170, 60, .7, .5)):
        l = bpy.data.lights.new('l', 'AREA')
        q = bpy.data.objects.new('l', l)
        sc.collection.objects.link(q)
        lamps.append((q, l, az, el, e, s))
    gate, pics, tmp = turnstile(), [], str(Path(out).with_suffix('')) + '_tmp.png'
    for label, items, (az, el) in shots:
        obs, lo, hi = [], np.full(3, 9e9), np.full(3, -9e9)
        for i, T in items:
            ob = bpy.data.objects.new(i, mesh(i))
            ob.matrix_world = Matrix(np.asarray(T).tolist())
            sc.collection.objects.link(ob)
            obs.append(ob)
            b = np.array(kit.put(ONE[i], T).bounding_box())
            lo, hi = np.minimum(lo, b[:3]), np.maximum(hi, b[3:])
        mid, R = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo)) / 2
        D = lambda a, e: Vector((-math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))))
        d = D(az, el)
        cam.location = mid + d * R / math.sin(math.atan(18 / 70)) * 1.0
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        for q, l, a, e, k, s in lamps:
            u = D(az + a, e)
            q.location, q.rotation_euler, l.size, l.energy = mid + u * R * 5, (-u).to_track_quat('-Z', 'Y').to_euler(), R * 4 * s, 900 * R * R * k
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp).convert('RGB')
        ImageDraw.Draw(im).text((6, 5), f'{label}  {az:.0f},{el:.0f}  {" x ".join(f"{x * 1000:.1f}" for x in hi - lo)} mm', fill=(255, 255, 255))
        pics.append(im)
        for ob in obs:
            bpy.data.objects.remove(ob)
    Path(tmp).unlink()
    C = cols or min(4, max(1, math.ceil(math.sqrt(len(pics)))))
    sheet = Image.new('RGB', (size[0] * C, size[1] * -(-len(pics) // C)))
    for n, im in enumerate(pics):
        sheet.paste(im, (n % C * size[0], n // C * size[1]))
    sheet.save(out)
    print('saved', out, sheet.size)


def each(args):
    jobs = []
    for a in args[1:]:
        i, _, ang = a.partition('@')
        T = np.eye(4)
        T[:3, :3] = kit.PIECE[i]['at'][0][:3, :3]                        # turned as it sits in the engine
        jobs += [(f'{i}  {tris(i)} tris', [(i, T)], v) for v in ([tuple(map(float, ang.split(',')))] if ang else [(35, 28), (215, 12)])]
    render(args[0], jobs, (560, 420))


def whole(args):
    out, a, *ang = args
    a, _, skip = a.partition('#')
    a, _, how = a.partition('=')
    skip = set(skip.split(','))
    jobs = []
    for v in [tuple(map(float, x.split(','))) for x in ang] or [(35, 28)]:
        for mode in [how] if how else ['closed', 'open']:
            items = []
            for p in kit.PIECE.values():
                if p['asm'] == a and p['id'] not in skip:
                    for n, T in enumerate(p['at']):
                        T = T.copy()
                        T[:3, 3] += p['out'][n] if mode == 'open' else 0
                        items.append((p['id'], T))
            jobs.append((f'{a} {mode}', items, v))
    render(out, jobs, (960, 720), cols=2 if len(jobs) > 1 else 1)


def needed(cmd, args):
    """The modules a command needs, so that a look at one assembly does not build the whole engine. Empty means all of them."""
    mods = {f.stem: f for f in HERE.glob('*.py') if f.stem not in NOT}
    if cmd == 'each':
        want = [a.partition('@')[0] for a in args[1:]]
        hit = {w: [m for m, f in mods.items() if f"'{w}'" in f.read_text()] for w in want}
    else:
        want = [args[1].partition('#')[0].partition('=')[0]] if cmd == 'asm' else args
        hit = {w: [w] if w in mods else [m for m in mods if w.startswith(m + '_')] for w in want}
    return set() if not want or not all(hit.values()) else {m for v in hit.values() for m in v}


if __name__ == '__main__':
    load(needed(sys.argv[1], sys.argv[2:]))
    {'list': show, 'each': each, 'asm': whole, 'check': check, 'fit': fit, 'sign': signs}[sys.argv[1]](sys.argv[2:])
