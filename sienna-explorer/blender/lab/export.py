"""Write the engine lab for the browser: lab.json with where the copies sit, how they come apart and what the book says; cache/lab_<assembly>.raw.glb with every piece in full,
loaded when that assembly is opened; and cache/lab.raw.glb for the view of the whole engine, with only what can be seen from outside, in coarser steps.

    python export.py [assembly ...]      all assemblies, or only these while working
    python export.py --inspected         the assemblies whose inspection left nothing to correct (what the page gets)
    python export.py --words             only lab.json again, after the book or the inspector's records changed but no shape did"""
import json, sys
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import labtool, kit
from geo import arrays, corner_normals
from materials import MATS

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / 'data' / 'engine'


def quat(R):
    from mathutils import Matrix
    q = Matrix(R[:3, :3].tolist()).to_quaternion()
    return [q.x, q.y, q.z, q.w]


def pose(T):
    return [round(float(x), 6) for x in T[:3, 3]] + [round(float(x), 6) for x in quat(T)]


def flat(v):
    return [round(float(x), 5) for q in v for x in q]


def book():
    out = {}
    for f in BOOK.glob('*.json'):
        d = json.loads(f.read_text())
        for p in d.get('pieces', []):
            out[f"{d['id']}/{p['id']}"] = p
    return out


def audits():
    """What the inspector measured on each finished piece (data/engine/audit). A piece whose shape changed since then is marked so."""
    out = {}
    for f in (BOOK / 'audit').glob('*.json'):
        for p in json.loads(f.read_text()).get('pieces', []):
            if p['id'] not in kit.PIECE:
                continue
            out[p['id']] = dict(verdict=p.get('verdict', 'unconfirmed') if labtool.alike(labtool.sign(p['id']), p.get('sign')) else 'changed', eye=p.get('eye', []), fix=p.get('fix', ''),
                                sizes=[[s.get('what', ''), str(s.get('book', '')), str(s.get('measured', '')), s.get('unit', ''), s.get('class', 'eye'), s.get('ok'), s.get('src', '')] for s in p.get('sizes', [])])
    return out


# Steel that lives in oil never rusts, so pieces from inside the engine get the same oiled finish as in the van
WET = {'machined': 'oiled', 'steel': 'oiled', 'dark_steel': 'oiled_dark', 'iron': 'oiled_dark'}
INSIDE = {'pistons', 'crank', 'cams', 'vvt', 'oil_pump', 'heads'}
DRY = ('flex_', 'crank_sensor', 'retainer_', 'stud_', 'head_rh', 'head_lh', 'screw_plug', 'pcv_', 'rear_retainer', 'ocv', 'vvt_sensor', 'front_seal', 'bolt_')


def finish(i, m):
    p = kit.PIECE[i]
    if m == 'friction':                                                 # resin on the piston skirt, carbon brushes: dark, and nothing there can rust
        return 'black'
    if p['asm'].rsplit('_', 1)[0] not in INSIDE and p['asm'] not in INSIDE or i.startswith(DRY):
        return 'oiled_dark' if m == 'iron' and p['asm'] == 'block' else m
    return WET.get(m, m)


def fuse(solids):
    """The solids of one piece, say the rough and the machined part of a casting, as one closed body, and which of them each surface came from. Nothing inside, no gap where two finishes meet."""
    t, own = None, {}
    for k, (m, _) in enumerate(solids):
        q = m.as_original()
        own[q.original_id()] = k
        t = q if t is None else t + q
    return t, own


def of(t, own):
    """For every triangle of a fused body the number of the solid it came from"""
    g = t.to_mesh()
    n, w = np.asarray(g.run_index) // 3, np.empty(t.num_tri(), int)
    for k, o in enumerate(g.run_original_id):
        w[n[k]:n[k + 1]] = own[int(o)]
    return w


def light(p):
    """A piece as the whole-engine view needs it: nothing moves more than .8 millimeters, on small pieces and thin sheets less."""
    b = np.array(labtool.ONE[p].bounding_box())
    t, own = fuse(kit.geo_of(p))
    thick = 2 * t.volume() / t.surface_area()                                   # how thick it is on average: a gasket would tear at .8 millimeters
    s = t.simplify(min(.0008, .02 * float(np.linalg.norm(b[3:] - b[:3])), .3 * thick))
    return s if s.num_tri() > 3 else t, own


def shading(coarse, full):
    """Surface directions for a coarse solid, read off the full one just inside each corner of every triangle. Without this, long thin triangles draw streaks on flat faces."""
    from mathutils.bvhtree import BVHTree
    v0, f0 = arrays(full)
    v, f = arrays(coarse)
    n0, out = corner_normals(v0, f0, 38, True), corner_normals(v, f, 38, True).copy()
    tri = v[f] * 1000
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    at = tri * .8 + tri.mean(1, keepdims=True) * .2
    w0 = v0 * 1000
    tree = BVHTree.FromPolygons(w0.tolist(), f0.tolist())
    hit = [tree.find_nearest(q) for q in at.reshape(-1, 3).tolist()]
    p, n, j = np.array([h[0] for h in hit]), np.array([h[1] for h in hit]), np.array([h[2] for h in hit])
    a, b, c = (w0[f0[j, k]] for k in range(3))
    e1, e2, d = b - a, c - a, p - a
    dot = lambda x, y: np.einsum('ij,ij->i', x, y)
    aa, ab, bb, da, db = dot(e1, e1), dot(e1, e2), dot(e2, e2), dot(d, e1), dot(d, e2)
    det = aa * bb - ab ** 2
    ok = (dot(np.repeat(fn, 3, 0), n) > .6) & (det > 1e-12)                  # not the other side of a sharp edge or a thin wall
    det = np.where(ok, det, 1)
    r, s = (bb * da - ab * db) / det, (aa * db - ab * da) / det
    m = np.einsum('ijk,ij->ik', n0[j], np.clip(np.stack([1 - r - s, r, s], 1), 0, 1))
    m /= np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    out.reshape(-1, 3)[ok] = m[ok]
    # corners that point nearly the same way share one direction, so the point is stored once; the flattest corner decides
    flat, own, near = out.reshape(-1, 3), f.reshape(-1), np.einsum('ij,ikj->ik', fn, out).reshape(-1)
    kept = {}
    for i in np.argsort(-near, kind='stable'):
        have = kept.setdefault(int(own[i]), [])
        s = next((z for z in have if flat[i] @ z > .985), None)
        if s is None:
            have.append(flat[i].copy())
        else:
            flat[i] = s
    return flat.reshape(-1, 3, 3)


def outside(a, thin):
    """The pieces of an assembly that can be seen from outside while it is together: rays from 26 sides, a grid of 130 x 130 from each."""
    from mathutils.bvhtree import BVHTree
    V, F, who, o = [], [], [], 0
    for p in (p for p in kit.PIECE.values() if p['asm'] == a):
        for T in p['at']:
            v, f = arrays(thin[p['same'] or p['id']][0])
            V.append(v @ T[:3, :3].T + T[:3, 3])
            F.append(f + o)
            who += [p['id']] * len(f)
            o += len(v)
    V, F = np.vstack(V), np.vstack(F)
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    c, r, seen = (V.min(0) + V.max(0)) / 2, float(np.linalg.norm(V.max(0) - V.min(0))) / 2, {}
    g = np.linspace(-r, r, 130)
    for d in (np.array([x, y, z], float) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z):
        d /= np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        w, box = np.cross(d, u), (V - c)
        lim = np.abs(box @ u).max(), np.abs(box @ w).max()
        back = tuple(-d)
        for x in g[np.abs(g) <= lim[0]]:
            for y in g[np.abs(g) <= lim[1]]:
                i = tree.ray_cast(tuple(c + d * r * 1.01 + u * x + w * y), back)[2]
                if i is not None:
                    seen[who[i]] = seen.get(who[i], 0) + 1
    return {i for i, n in seen.items() if n > 2}


def sky():
    """90 directions, spread evenly, with the 26 main ones among them"""
    g = np.arange(64) + .5
    a, b = np.arccos(1 - g / 32), np.pi * (1 + 5 ** .5) * g
    d = np.vstack([np.c_[np.cos(b) * np.sin(a), np.sin(b) * np.sin(a), np.cos(a)], [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z]])
    return d / np.linalg.norm(d, axis=1)[:, None]


def lit(a, thin):
    """The triangles of each shape that see daylight while the assembly is together, from their middle or near a corner, and their neighbors. The rest, water jackets, oil ways and the
    inside of covers, is left out of the view of the whole engine; the assembly's own file has everything."""
    from mathutils.bvhtree import BVHTree
    D, V, F, own, o = sky(), [], [], [], 0
    for p in (p for p in kit.PIECE.values() if p['asm'] == a):
        k = p['same'] or p['id']
        v, f = arrays(thin[k][0])
        for T in p['at']:
            V.append(v @ T[:3, :3].T + T[:3, 3])
            F.append(f + o)
            own.append((k, len(f)))
            o += len(v)
    V, F, o, keep = np.vstack(V) * 1000, np.vstack(F), 0, {}
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist())
    for k, n in own:
        on, f = keep.setdefault(k, np.zeros(n, bool)), F[o:o + n]
        o += n
        t = V[f]
        m = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        m /= np.maximum(np.linalg.norm(m, axis=1), 1e-15)[:, None]
        c = t.mean(1)
        P = np.stack([c] + [c * .12 + t[:, q] * .88 for q in range(3)], 1) + m[:, None] * .004
        for i in np.flatnonzero(~on):
            way = [tuple(d) for d in D[D @ m[i] > .08]]
            on[i] = any(tree.ray_cast(tuple(q), d)[0] is None for q in P[i] for d in way)
    for k, on in keep.items():
        f = arrays(thin[k][0])[1]
        near = np.zeros(f.max() + 1, bool)
        near[f[on]] = True
        keep[k] = near[f].any(1)
    return keep


def daylight(a):
    return outside(a, THIN), lit(a, THIN)


def shapes(A, P, need):
    import bpy
    from garage import mesh_obj
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.collections.new('lab')
    bpy.context.scene.collection.children.link(c)
    mat = lambda k: bpy.data.materials.get(k) or bpy.data.materials.new(k)
    cache = ROOT / 'blender' / 'cache'
    for f in cache.glob('lab*.glb'):
        f.unlink()

    def write(name, sets, normals={}, on={}):
        """One GLB of the pieces in sets: {id: fused body}; on: which triangles of it, if not all. The objects are gone again afterwards."""
        bpy.ops.object.select_all(action='DESELECT')
        objs = []
        for i, (t, own) in sets.items():
            w, mt = of(t, own), [m for _, m in kit.geo_of(i)]
            if i in on:
                w[~on[i]] = -1
            n = normals[i] if i in normals else corner_normals(*arrays(t), 38, True)
            k = [k for k in range(len(mt)) if (w == k).any()]
            assert len(k) == len(mt) or i in normals, f'{i}: nothing is left of ' + ', '.join(m for q, m in enumerate(mt) if q not in k)        # the coarse view may lose a speck
            objs.append(mesh_obj(i, [(finish(i, mt[q]), t) for q in k], mat, c, 38, [n] * len(k), [w == q for q in k]))
            objs[-1].select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(cache / name), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=False, export_materials='EXPORT', export_animations=False)
        for o in objs:
            bpy.data.meshes.remove(o.data)
        return sum(int(on[i].sum()) if i in on else t.num_tri() for i, (t, _) in sets.items())

    count = {a: write(f'lab_{a}.raw.glb', {i: fuse(kit.geo_of(i)) for i in dict.fromkeys(p['same'] or p['id'] for p in P if p['asm'] == a)}) for a in A}
    thin = {i: light(i) for i in need}
    global THIN
    THIN = thin                                                             # solids cannot be sent to another process, so the workers inherit them
    with get_context('fork').Pool(3) as pool:
        found = pool.map(daylight, A, 1)
    shown, on = set().union(*(s for s, _ in found)), {k: v for _, q in found for k, v in q.items()}
    seen = [i for i in need if any(q in shown for q in [i, *(p['id'] for p in P if p['same'] == i)])]
    count['whole engine'] = write('lab.raw.glb', {i: thin[i] for i in seen}, {i: shading(thin[i][0], fuse(kit.geo_of(i))[0]) for i in seen}, on)
    return count, shown


def main(only, words=False):
    """words: write only lab.json"""
    sys.path.insert(0, str(ROOT / 'blender'))
    labtool.load({a for a in only} | {a.rsplit('_', 1)[0] for a in only})
    import whole
    A = [a for a in kit.ASM if not only or a in only]
    P = [p for p in kit.PIECE.values() if p['asm'] in A]
    need = list(dict.fromkeys(p['same'] or p['id'] for p in P))
    count, shown = ({}, []) if words else shapes(A, P, need)
    B, C = book(), audits()
    pieces, lost = [], []
    for p in P:
        key = p['book'] or f"{p['asm']}/{p['id']}"
        b = B.get(key) or B.get(f"{p['asm'].rsplit('_', 1)[0]}/{p['id'].rsplit('_', 1)[0]}")
        if b is None:
            lost.append(p['id'])
        bb = np.array(labtool.ONE[p['id']].bounding_box())
        q = dict(id=p['id'], name=p['name'], asm=p['asm'], src=p['src'], fn=p['fn'], note=p['note'], at=[pose(T) for T in p['at']], out=flat(p['out']), via=[flat(v) for v in p['via']],
                 th=p['thread'] and [float(x) for x in p['thread']], mesh=p['same'], lean=1 if p['lean'] else None, waits=kit.PIECE[kit.WAITS[p['id']]]['asm'] if p['id'] in kit.WAITS else None, size=[round(float(x) * 1000, 1) for x in bb[3:] - bb[:3]], box=[round(float(x), 5) for x in bb])
        if b:
            q['toyota'] = b.get('toyota', '')
            q['sizes'] = [[s.get('label', ''), str(s.get('value', '')), s.get('unit', ''), s.get('kind', ''), s.get('src', '')] for s in b.get('sizes', [])]
            q['about'] = b.get('about', '')
        q['check'] = C.get(p['id'])
        pieces.append({k: v for k, v in q.items() if v not in (None, '', [], [[]])})
    asms = []
    for a in A:
        s = kit.ASM[a]
        steps = [dict(p=[[i, n if len(n) < len(kit.PIECE[i]['at']) else None] for i, n in t['p']], **{k: t[k] for k in ('do', 'back', 'tool', 'torque', 'care', 'src', 'apart') if t[k]}) for t in kit.STEP[a]]
        w = next((o for o in whole.ORDER if o['asm'] == a), None)
        asms.append(dict(id=a, name=s['name'], about=s['about'], note=s['note'], unit=s['unit'], **({'lean': [pose(T) for T in s['lean']]} if s['lean'] else {}), places=[pose(T) for T in s['places']], steps=steps, **({'off': {k: w[k] for k in ('out', 'do', 'back')}} if w else {})))
    order = [o['asm'] for o in whole.ORDER if o['asm'] in A]
    (ROOT / 'web' / 'assets' / 'lab.json').write_text(json.dumps(dict(asm=asms, order=order, pieces=pieces), separators=(',', ':'), ensure_ascii=False).replace('{"id"', '\n{"id"'))
    print(f'{len(asms)} assemblies, {len(pieces)} pieces, {sum(len(p["at"]) * len(kit.ASM[p["asm"]]["places"]) for p in P)} with copies, {len(shown)} seen from outside. Triangles:', ', '.join(f'{a} {n}' for a, n in count.items()))
    if lost:
        print('not in the book:', ' '.join(lost))


def inspected():
    out = []
    for f in sorted((BOOK / 'audit').glob('*.json')):
        a = json.loads(f.read_text())
        if 'pieces' not in a:                                                        # the list of moving pairs belongs to no assembly
            continue
        bad = [p['id'] for p in a['pieces'] if p.get('verdict') == 'fix']
        print(f"{a['id']}: " + (f'waits for {len(bad)} corrections' if bad else 'ready'))
        out += [] if bad else [a['id']]
    return out


if __name__ == '__main__':
    main(inspected() if '--inspected' in sys.argv else [a for a in sys.argv[1:] if a != '--words'], '--words' in sys.argv)
