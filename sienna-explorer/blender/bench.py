"""Workbench for remodelling parts.

    python bench.py snap out.png alternator starter@30,20      studio picture of parts on their own (two views each, or the angle you give: around, up)
    python bench.py group out.png head_f cams_f valves_f       the same parts together, in place
    python bench.py check alternator starter                    pieces, triangles, box change and new clashes against the saved baseline
    python bench.py bolts alternator                            the part's removable bolts: tool, direction, where they sit, and whether each seat is flat and clear
    python bench.py baseline                                    save the present model as the baseline (cache/base.pkl)

Around 0 looks at the part from the front of the van, 90 from the passenger side, 180 from the rear."""
import importlib, math, multiprocessing as mp, pickle, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MODS = ['gearbox', 'engine_van', 'chassis', 'bay', 'interior', 'body', 'spare']
BASE = HERE / 'cache' / 'base.pkl'


def base():
    return pickle.load(open(BASE, 'rb'))


def load(ids):
    """Import only the modules that hold these parts."""
    import registry
    where = base()['mod'] if BASE.exists() else {}
    need = {where.get(i) for i in ids}
    for m in MODS if None in need else [m for m in MODS if m in need]:
        importlib.import_module(m)
    miss = [i for i in ids if i not in registry.PARTS]
    assert not miss, f'unknown parts {miss}'
    return registry.PARTS


def turnstile(n=2):
    """At most n pictures render at once on this machine."""
    import fcntl
    fs = [open(f'/tmp/bench_{i}.lock', 'w') for i in range(n)]
    while True:
        for f in fs:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except BlockingIOError:
                pass
        time.sleep(.5)


def snap(out, args, together=False, size=(560, 420), spp=24):
    import bpy
    from mathutils import Vector
    from PIL import Image, ImageDraw
    from geo import arrays, corner_normals
    import materials
    specs = [(a.split('@')[0], [tuple(map(float, a.split('@')[1].split(',')))] if '@' in a else [(35, 28), (215, 12)]) for a in args]
    P = load([i for i, _ in specs])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    mats = materials.build()
    for k in ('machined', 'alu', 'alu_rough', 'steel', 'dark_steel', 'chrome'):
        b = next(n for n in mats[k].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Metallic'].default_value = .6
    obs = {}
    for i in dict.fromkeys(i for i, _ in specs):
        vs, fs, ns, mi, o, names = [], [], [], [], 0, []
        for m, mt in P[i]['geo']:
            v, f = arrays(m)
            n = corner_normals(v, f)
            names += [mt] if mt not in names else []
            vs.append(v), fs.append(f + o), ns.append(n.reshape(-1, 3))
            mi += [names.index(mt)] * len(f)
            o += len(v)
        v, f = np.vstack(vs), np.vstack(fs)
        me = bpy.data.meshes.new(i)
        me.from_pydata(v.tolist(), [], f.tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        me.normals_split_custom_set(np.vstack(ns).tolist())
        for k in names:
            me.materials.append(mats[k])
        me.polygons.foreach_set('material_index', mi)
        ob = bpy.data.objects.new(i, me)
        sc.collection.objects.link(ob)
        obs[i] = (ob, v.min(0), v.max(0), len(f))
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces = spp, True, 4
    sc.render.threads_mode, sc.render.threads = 'FIXED', 2
    sc.render.resolution_x, sc.render.resolution_y = size
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .45, .48, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .55
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.lens, cam.data.clip_start = 70, .001
    sc.collection.objects.link(cam)
    sc.camera = cam
    lights = []
    for az, el, e, s in ((-55, 50, 1.0, .9), (70, 25, .45, 1.2), (170, 60, .7, .5)):
        L = bpy.data.lights.new('l', 'AREA')
        q = bpy.data.objects.new('l', L)
        sc.collection.objects.link(q)
        lights.append((q, L, az, el, e, s))
    jobs = [('+'.join(i for i, _ in specs)[:60], [i for i, _ in specs], a) for a in specs[0][1]] if together else [(i, [i], a) for i, A in specs for a in A]
    gate = turnstile()
    pics, tmp = [], str(Path(out).with_suffix('')) + '_tmp.png'
    for name, ids, (az, el) in jobs:
        for i, (ob, *_) in obs.items():
            ob.hide_render = i not in ids
        lo, hi = np.min([obs[i][1] for i in ids], 0), np.max([obs[i][2] for i in ids], 0)
        mid, R = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo)) / 2
        D = lambda a, e: Vector((-math.cos(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(a)) * math.cos(math.radians(e)), math.sin(math.radians(e))))
        d = D(az, el)
        cam.location = mid + d * R / math.sin(math.atan(18 / 70)) * 1.02
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        for q, L, a, e, k, s in lights:
            u = D(az + a, e)
            q.location, q.rotation_euler, L.size, L.energy = mid + u * R * 5, (-u).to_track_quat('-Z', 'Y').to_euler(), R * 4 * s, 900 * R * R * k
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = Image.open(tmp).convert('RGB')
        ImageDraw.Draw(im).text((6, 5), f'{name}  {az:.0f},{el:.0f}  {sum(obs[i][3] for i in ids)} tris  {" x ".join(str(round(x * 1000)) for x in hi - lo)} mm', fill=(255, 255, 255))
        pics.append(im)
    Path(tmp).unlink()
    C = min(4, max(2, math.ceil(math.sqrt(len(pics))))) if len(pics) > 1 else 1
    sheet = Image.new('RGB', (size[0] * C, size[1] * -(-len(pics) // C)))
    for n, im in enumerate(pics):
        sheet.paste(im, (n % C * size[0], n // C * size[1]))
    sheet.save(out)
    print('saved', out, sheet.size)


G = BB = None


def _hit(p):
    a, b = p
    m = G[a] ^ G[b]
    return a, b, round(m.volume() * 1e6, 2), np.array(m.bounding_box()).round(3).tolist()


def clashes(ids):
    todo = {tuple(sorted((a, b))) for a in ids for b in G if a != b and (BB[a][:3] < BB[b][3:] - .0003).all() and (BB[b][:3] < BB[a][3:] - .0003).all()}
    with mp.get_context('fork').Pool(3) as pool:
        return {(a, b): (v, bb) for a, b, v, bb in pool.imap_unordered(_hit, sorted(todo), chunksize=6) if v > .02}


def solids(P, ids=None):
    from geo import U
    return {k: U([m for m, _ in P[k]['geo']]) for k in ids or P}


def bolts(ids):
    import service
    from geo import cyl, frame
    P = service.PARTS
    for pid in ids:
        g, o, flip = service.spec(pid)
        print(f'{pid}: line "{g}"  comes off toward {o.get("d")}')
        b = np.array(service.solid_of(pid).bounding_box())
        org, s = np.array(P[pid].get('pivot') or (b[:3] + b[3:]) / 2), service.solid_of(pid)
        for i, f in enumerate(service.fasten(pid)[1]):
            d = np.array(f['d'])
            print(f"  group {i}: {f['t']} {f.get('s', '')} heads face {f['d']}, {'SEATS' if i in P[pid]['seats'] else 'found automatically'}")
            for q in f['p']:
                p = org + q
                over = (cyl(p + d * .0004, p + d * .02, .0075, n=16) ^ s).volume() / (np.pi * .0075 ** 2 * .0196)
                under = (cyl(p - d * .0014, p - d * .0004, .0060, n=16) ^ s).volume() / (np.pi * .006 ** 2 * .001)
                print(f'     {p.round(4).tolist()}  {"ok" if over < .02 and under > .55 else f"BAD seat: {over:.0%} of the head is buried, {under:.0%} of the face is there"}')


def baseline():
    global G, BB
    import registry
    from geo import arrays
    for m in MODS:
        importlib.import_module(m)
    P = registry.PARTS
    G = solids(P)
    BB = {k: np.array(g.bounding_box()) for k, g in G.items()}
    c = clashes(list(G))
    pickle.dump(dict(mod={k: p['mod'] for k, p in P.items()}, mesh={k: arrays(g) for k, g in G.items()}, clash=c, tris={k: sum(m.num_tri() for m, _ in p['geo']) for k, p in P.items()},
                     pieces={k: len(g.decompose()) for k, g in G.items()}), open(BASE, 'wb'))
    print(len(G), 'parts,', sum(m.num_tri() for p in P.values() for m, _ in p['geo']), 'triangles,', len(c), 'touching pairs saved')


def check(ids):
    global G, BB
    from geo import solid
    B, P = base(), load(ids)
    live = solids(P)                                                     # everything in the same modules is taken as it is now
    G = {k: solid(*m) for k, m in B['mesh'].items() if k not in live} | live
    BB = {k: np.array(g.bounding_box()) for k, g in G.items()}
    c = clashes(ids)
    for k in ids:
        t = sum(m.num_tri() for m, _ in P[k]['geo'])
        o = np.concatenate([B['mesh'][k][0].min(0), B['mesh'][k][0].max(0)]) if k in B['mesh'] else BB[k]
        d = ((BB[k] - o) * 1000).round(0).astype(int)
        print(f"{k}: {len(G[k].decompose())} pieces (was {B['pieces'].get(k)}), {t} triangles (was {B['tris'].get(k)}), box moved mm {d[:3].tolist()} {d[3:].tolist()}")
        for (a, b), (v, bb) in sorted(c.items(), key=lambda x: -x[1][0]):
            if k in (a, b):
                w = B['clash'].get((a, b), (0,))[0]
                if v > max(.3, w * 1.1 + .1):
                    print(f"    CLASH with {b if a == k else a}: {v} cm3 (was {w}) at x {bb[0]}..{bb[3]} y {bb[1]}..{bb[4]} z {bb[2]}..{bb[5]}")


if __name__ == '__main__':
    t = time.time()
    {'snap': lambda a: snap(a[0], a[1:]), 'group': lambda a: snap(a[0], a[1:], True), 'check': check, 'bolts': bolts, 'baseline': lambda a: baseline()}[sys.argv[1]](sys.argv[2:])
    print(round(time.time() - t, 1), 's')
