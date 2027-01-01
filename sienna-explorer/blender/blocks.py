"""Subtle voxel art: turn any set of solids into small blocks of one size, only the faces that can be seen. Used for the van, its inner parts and the machines of the factory; the building stays smooth.

    python blocks.py look OUT.png CELL [width samples]     a picture of one station with blocks of CELL metres"""
import sys
from pathlib import Path
import numpy as np

SIDES = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])
QUAD = np.array([[(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)],
                 [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)]])
BIG = 1 << 20
key = lambda c: ((c[:, 0] + BIG) << 42) | ((c[:, 1] + BIG) << 21) | (c[:, 2] + BIG)


def unkey(k):
    return np.stack([(k >> 42) - BIG, ((k >> 21) & (2 * BIG - 1)) - BIG, (k & (2 * BIG - 1)) - BIG], 1)


def fill(tri, cell, seed=1, per=20):
    """Cells that a surface passes through, with the area in each: (keys, areas)"""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    n = np.maximum(1, np.ceil(area / (cell * cell) * per)).astype('i8')
    rng, K, W = np.random.default_rng(seed), [], []
    edge = np.searchsorted(np.cumsum(n), np.arange(0, n.sum() + 4e6, 4e6)[1:])
    for s in np.split(np.arange(len(tri)), np.unique(edge[edge < len(tri)])):
        k = np.repeat(s, n[s])
        r = rng.random((len(k), 2))
        f = r.sum(1) > 1
        r[f] = 1 - r[f]
        p = a[k] + (b - a)[k] * r[:, :1] + (c - a)[k] * r[:, 1:]
        q, i = np.unique(key(np.floor(p / cell).astype('i8')), return_inverse=True)
        K.append(q), W.append(np.bincount(i.ravel(), (area / n)[k]))
    q, i = np.unique(np.concatenate(K), return_inverse=True)
    return q, np.bincount(i.ravel(), np.concatenate(W))


def blocks(parts, cell, least=.28, win=()):
    """parts: [(material, triangles)]. One material per cell: those in `win` first, then the one with the most area. Returns {material: cells}"""
    mats = sorted({m for m, _ in parts})
    K, W, M = [], [], []
    for m in mats:
        q, w = fill(np.concatenate([t for n, t in parts if n == m]).astype('f8'), cell)
        K.append(q), W.append(w), M.append(np.full(len(q), mats.index(m)))
    K, W, M = map(np.concatenate, (K, W, M))
    u, i = np.unique(K, return_inverse=True)
    all_ = np.bincount(i.ravel(), W)
    up = np.array([1e3 if m in win else 1. for m in mats])[M]
    o = np.lexsort((np.where(W > .15 * cell * cell, up, 1.) * W, i.ravel()))
    last = np.r_[i.ravel()[o][1:] != i.ravel()[o][:-1], True]
    m = M[o][last]
    ok = all_ > least * cell * cell
    return {mats[k]: u[ok & (m == k)] for k in np.unique(m[ok])}


def faces(cells, cell):
    """{material: (corners n x 4 x 3, block number of each face)}: only faces that no other block covers"""
    full = np.sort(np.concatenate(list(cells.values())))
    out = {}
    for m, k in cells.items():
        c, V, N = unkey(k), [], []
        for s, q in zip(SIDES, QUAD):
            n = key(c + s)
            free = full[np.minimum(np.searchsorted(full, n), len(full) - 1)] != n
            V.append((c[free][:, None] + q[None]) * cell), N.append(k[free])
        out[m] = np.concatenate(V), np.concatenate(N)
    return out


def tint(k, by=.05):
    """A slightly different shade for every block, the same each time"""
    h = (k.astype('u8') * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(40)
    return 1 + by * (2 * (h & np.uint64(1023)).astype('f8') / 1023 - 1)


# ---------------------------------------------------------------- a picture of one station

def look(out, cell, width=960, spp=32):
    import json, math, bpy, scene, hall
    from geo import U, box, rbox, cyl, place, rot, ball
    from hall import slab
    here = Path(__file__).resolve().parent
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    hall.build(2)
    import voxels as vr
    MATS = vr.MATS
    MATS |= {'m_orange': dict(c=(.62, .13, .012), m=0, r=.38), 'm_grey': dict(c=(.20, .21, .22), m=.2, r=.42), 'm_dark': dict(c=(.030, .032, .035), m=.1, r=.5), 'm_steel': dict(c=(.52, .53, .55), m=.9, r=.32), 'm_yellow': dict(c=(.72, .42, .02), m=0, r=.42)}
    done = {}

    def material(m):
        if m not in done:
            d = MATS[m]
            t = done[m] = bpy.data.materials.new('b_' + m)
            t.use_nodes = True
            b = t.node_tree.nodes['Principled BSDF']
            a = t.node_tree.nodes.new('ShaderNodeVertexColor')
            a.layer_name = 'c'
            t.node_tree.links.new(a.outputs[0], b.inputs['Base Color'])
            b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = d['m'], max(.22, d['r'])
            if 'coat' in d:
                b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = d['coat'], max(.08, d.get('coat_rough', .08))
            if 'alpha' in d:
                b.inputs['Alpha'].default_value = min(.6, d['alpha'] + .1)
        return done[m]

    def show(parts, at=(0, 0, 0), turn=np.eye(3), win=(), least=.28):
        n = 0
        for m, (v, k) in faces(blocks(parts, cell, least, win), cell).items():
            f = len(v)
            me = bpy.data.meshes.new(m)
            me.vertices.add(4 * f), me.loops.add(4 * f), me.polygons.add(f)
            me.vertices.foreach_set('co', (v.reshape(-1, 3) @ np.asarray(turn).T + at).astype('f4').ravel())
            me.loops.foreach_set('vertex_index', np.arange(4 * f, dtype='i4'))
            me.polygons.foreach_set('loop_start', np.arange(0, 4 * f, 4, dtype='i4'))
            me.update(calc_edges=True)
            c = np.ones((f, 4), 'f4')
            c[:, :3] = np.clip(np.array(MATS[m]['c'])[None] * tint(k)[:, None], 0, 1)
            me.color_attributes.new('c', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.repeat(c, 4, 0).ravel())
            me.materials.append(material(m))
            sc.collection.objects.link(bpy.data.objects.new(m, me))
            n += f
        return n

    solid = lambda s: (lambda q: np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])(s.to_mesh())
    S = lambda *p: [(m, solid(s)) for m, s in p]
    # the van: body on its hanger, engine and front suspension coming up from below
    snap = lambda v: np.round(np.array(v) / cell) * cell
    G = {}
    for name, m, t in vr.meshes(here / 'cache' / 'van.raw.glb'):
        if name in vr.PART:
            G.setdefault(vr.group(vr.PART[name]), []).append((m, t.astype('f8')))
    body = [q for g in ('shell', 'cabin', 'seats', 'bay', 'under', 'glass', 'lamps', 'hatch') for q in G[g]]
    up = snap((0, 0, 1.02))
    n = show(body, up, win=('paint', 'clad'))
    n += show(G['power'], snap((0, 0, .36)))
    # hanger: two uprights beside the body, arms under the sills, runners on the rail above
    R = lambda *a: rbox(*a)
    for x in (1.02, 2.80):
        n += show(S(('m_yellow', U(slab(x - .07, x + .07, -1.30, -1.16, .98, 3.52), slab(x - .07, x + .07, 1.16, 1.30, .98, 3.52), slab(x - .07, x + .07, -1.30, 1.30, 3.40, 3.54), slab(x - .05, x + .05, -1.30, -.62, .98, 1.08), slab(x - .05, x + .05, .62, 1.30, .98, 1.08))),
                    ('m_dark', U(slab(x - .08, x + .08, -.76, -.62, 1.08, 1.14), slab(x - .08, x + .08, .62, .76, 1.08, 1.14))), ('m_steel', U(*[cyl((x, y - .05, 3.62), (x, y + .05, 3.62), .09, n=24) for y in (-.35, .35)]))))
    n += show(S(('m_yellow', slab(.95, 2.87, -.09, .09, 3.44, 3.52))))
    # carrier with a scissor lift, bringing the engine up
    L = [slab(-.95, .95, -.72, .72, .10, .30), slab(-.80, .80, -.62, .62, .52, .57)]
    n += show(S(('m_grey', U(*L)), ('m_dark', U(slab(-.97, .97, -.74, .74, .04, .10), *[cyl((x, y - .04, .085), (x, y + .04, .085), .085, n=20) for x in (-.7, .7) for y in (-.6, .6)])),
                ('m_steel', U(*[place(slab(-.55, .55, y - .015, y + .015, -.03, .03), (0, 0, .41), rot('y', a)) for y in (-.5, .5) for a in (11, -11)])), ('m_yellow', slab(-.955, .955, -.725, .725, .24, .275)),
                ('m_dark', U(*[slab(x - .06, x + .06, y - .06, y + .06, .57, .72) for x in (-.45, .35) for y in (-.42, .42)]))), snap((-.10, 0, 0)), win=('m_yellow',))

    def robot(x, y, face, a, b, w):
        """Six-axis arm: every link has its own grid, so its blocks turn with it"""
        nonlocal n
        T = np.array(rot('z', face), float)[:3, :3]
        P0 = np.array((x, y, 0.))
        n += show(S(('m_grey', U(slab(-.36, .36, -.36, .36, 0, .05), cyl((0, 0, .05), (0, 0, .34), .29, .25, n=48))), ('m_dark', cyl((0, 0, .34), (0, 0, .39), .27, n=48))), P0, T)
        n += show(S(('m_orange', U(cyl((0, 0, .39), (0, 0, .58), .28, n=48), rbox((.12, 0, .70), (.44, .34, .46), .06), cyl((.24, -.24, .82), (.24, .24, .82), .20, n=48))), ('m_dark', U(cyl((.24, .24, .82), (.24, .40, .82), .13, n=32), rbox((-.18, 0, .60), (.22, .26, .28), .04)))), P0, T)
        A = T @ np.array(rot('y', a), float)[:3, :3]
        p1 = P0 + T @ (.24, 0, .82)
        n += show(S(('m_orange', U(cyl((0, -.13, 0), (0, .13, 0), .17, n=48), rbox((0, 0, .50), (.22, .20, 1.0), .05), cyl((0, -.13, 1.0), (0, .13, 1.0), .145, n=48))), ('m_dark', U(cyl((0, .13, 1.0), (0, .25, 1.0), .10, n=32), cyl((-.13, .06, .12), (-.13, .06, .95), .028, n=16)))), p1, A)
        B = T @ np.array(rot('y', b), float)[:3, :3]
        p2 = p1 + A @ (0, 0, 1.0)
        n += show(S(('m_orange', U(rbox((0, 0, .02), (.30, .24, .34), .05), cyl((0, 0, .10), (0, 0, .95), .115, .085, n=40))), ('m_dark', U(rbox((-.02, 0, -.22), (.22, .20, .20), .04), cyl((-.14, 0, -.1), (-.11, 0, .8), .03, n=16))), ('m_steel', cyl((0, 0, .95), (0, 0, 1.0), .075, n=32))), p2, B)
        C = T @ np.array(rot('y', w), float)[:3, :3]
        n += show(S(('m_orange', cyl((0, -.075, 0), (0, .075, 0), .085, n=32)), ('m_dark', U(cyl((0, 0, .05), (0, 0, .15), .065, n=32), rbox((0, 0, .24), (.12, .16, .18), .02))), ('m_steel', U(cyl((0, 0, .33), (0, 0, .52), .028, n=20), cyl((0, 0, .52), (0, 0, .57), .018, n=16)))), p2 + B @ (0, 0, 1.03), C)
    robot(1.45, -2.60, 112, -14, 80, 62)
    robot(-1.15, 2.55, -62, -16, 82, 62)
    h = int(width * 9 / 16)
    scene.cycles(sc, (width, h), spp, True)
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.transparent_max_bounces = 6, 3, 16
    sc.render.threads_mode, sc.render.threads = 'FIXED', 3
    cam = scene.camera(sc, (-4.05, -3.05, 1.80), (.55, -.10, 1.40))
    cam.data.lens = 27
    sc.view_settings.exposure -= .55
    sc.render.filepath = str(out)
    print(f'{n:,} faces at {cell * 1000:.0f} mm', flush=True)
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__' and len(sys.argv) > 3 and sys.argv[1] == 'look':
    a = sys.argv[2:]
    look(a[0], float(a[1]), *[int(x) for x in a[2:4]])
