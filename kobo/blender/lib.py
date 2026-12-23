"""Small CAD kit on top of bpy. Everything is drawn in millimetres and stored in metres at true scale."""
import os, sys, math
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector, Euler
from mathutils.geometry import delaunay_2d_cdt

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, ROOT)
MM = .001
_coll = None


def collection(name):
    """Send new parts to this collection."""
    global _coll
    _coll = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(_coll)
    return _coll


# ---------- materials ----------
FLAT = {  # name: base colour, metallic, roughness, extra
    'steel': ('b9bcc0', 1, .22), 'steel_dark': ('5d6064', 1, .38), 'blade': ('d4d7db', 1, .12), 'iron': ('2e2d2d', .9, .55), 'brass': ('c79a4b', 1, .26),
    'copper': ('b8693f', 1, .3), 'nickel': ('c9c5bc', 1, .18), 'gold': ('d2a857', 1, .22), 'bronze': ('a9713c', 1, .32), 'bone': ('efe6d2', 0, .32), 'pearl': ('dfe7e2', .15, .12),
    'plastic_black': ('17171a', 0, .35), 'plastic_white': ('e9e7e1', 0, .4), 'rubber': ('1b1b1b', 0, .8), 'indigo': ('24375c', 0, .9), 'indigo_dark': ('141f38', 0, .9), 'cotton': ('e9e3d6', 0, .95),
    'vermilion': ('b8321c', 0, .3), 'urushi_black': ('0b0909', 0, .08), 'washi': ('f1e9d8', 0, .95), 'rope': ('b79b6a', 0, .95), 'stone': ('77766f', 0, .85), 'whetstone': ('b07a55', 0, .8),
    'ceramic': ('cfd6d2', 0, .18), 'glue': ('b0732b', 0, .15), 'felt': ('5b2a23', 0, .98), 'glass': ('ffffff', 0, .02), 'ash': ('b9b4aa', 0, 1.), 'plaster': ('c9bda3', 0, .95), 'ink': ('0c0b0b', 0, .3),
    'kerf': ('dcbf93', 0, .7), 'dial': ('f4f1e8', 0, .4), 'red': ('c23a22', 0, .35), 'green': ('4d6b45', 0, .8)}


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def mat(name):
    """'steel', 'wood:sitka', 'wood:maple:gloss'."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if name.startswith('wood:'):
        _, wood, *fin = name.split(':')
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{ROOT}/assets/wood/{wood}.jpg', check_existing=True)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .12
        bump.inputs['Distance'].default_value = .0004
        nt.links.new(t.outputs['Color'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = .3 if fin else .42 if wood in ('ebony', 'blackwood') else .55
        if fin:
            b.inputs['Coat Weight'].default_value = 1
            b.inputs['Coat Roughness'].default_value = .04
    else:
        c, metal, rough = FLAT[name]
        b.inputs['Base Color'].default_value = srgb(c)
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        if name == 'urushi_black' or name == 'vermilion':
            b.inputs['Coat Weight'].default_value = 1
        if name == 'glass':
            b.inputs['Transmission Weight'].default_value = 1
            b.inputs['Alpha'].default_value = .15
    return m


# ---------- mesh plumbing ----------
def finish(name, bm, material, smooth=35, uv='y'):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return wrap(name, me, material, smooth, uv)


def wrap(name, me, material, smooth=35, uv='y'):
    me.transform(Matrix.Scale(MM, 4))
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth))
    ob = bpy.data.objects.new(name, me)
    (_coll or bpy.context.scene.collection).objects.link(ob)
    for x in (material if isinstance(material, (list, tuple)) else [material]):
        me.materials.append(mat(x))
    if uv:
        uv_wood(ob, uv)
    return ob


def uv_wood(ob, grain='y', offset=(0, 0), mirror=False):
    """Box-project the wood textures at true scale (256 x 512 mm per tile) with v along the grain axis."""
    me = ob.data
    n = len(me.loops)
    if not n:
        return
    co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) / MM
    vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi)
    fn = np.empty(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('normal', fn)
    tot = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', tot)
    fn = np.repeat(np.abs(fn.reshape(-1, 3)), tot, 0)
    g = 'xyz'.index(grain)
    p, q = [i for i in range(3) if i != g]
    c = co[vi]
    if mirror:
        c = np.c_[np.abs(c[:, 0]), c[:, 1:]]
    end = fn[:, g] > .8
    u = np.where(fn[:, p] > fn[:, q], c[:, q], c[:, p])
    v = np.where(end, c[:, q] * .5, c[:, g])
    uvs = np.c_[(u + offset[0]) / 256, (v + offset[1]) / 512].astype('f4')
    layer = me.uv_layers.get('grain') or me.uv_layers.new(name='grain')
    layer.data.foreach_set('uv', uvs.ravel())


def _place(bm, loc, rot):
    bmesh.ops.transform(bm, matrix=Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4(), verts=bm.verts)


def box(name, size, loc=(0, 0, 0), material='steel', bevel=1., rot=(0, 0, 0), seg=2, uv=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .49), segments=seg, profile=.5, affect='EDGES')
    _place(bm, loc, rot)
    return finish(name, bm, material, uv=uv or 'xyz'[int(np.argmax(size))])


def lathe(name, prof, loc=(0, 0, 0), material='steel', rot=(0, 0, 0), segs=40, smooth=35, uv='z'):
    """Revolve [(r, z), ...] about z."""
    bm = bmesh.new()
    rings = []
    for r, z in prof:
        rings.append([bm.verts.new((0, 0, z))] if r < 1e-6 else [bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, segs, endpoint=False)])
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            q = [a[0]] if len(a) == 1 else [a[i], a[j]]
            q += [b[0]] if len(b) == 1 else [b[j], b[i]]
            if len(q) > 2:
                bm.faces.new(q)
    for r in (rings[0], rings[-1]):
        if len(r) > 1:
            bm.faces.new(r)
    _place(bm, loc, rot)
    return finish(name, bm, material, smooth, uv)


def cyl(name, r, h, loc=(0, 0, 0), material='steel', bevel=.4, rot=(0, 0, 0), segs=32, r2=None):
    r2 = r if r2 is None else r2
    b = min(bevel, r * .45, r2 * .45, h * .45) if bevel else 0
    prof = [(0, -h / 2)] + ([(r - b, -h / 2), (r, -h / 2 + b), (r2, h / 2 - b), (r2 - b, h / 2)] if b else [(r, -h / 2), (r2, h / 2)]) + [(0, h / 2)]
    return lathe(name, prof, loc, material, rot, segs)


def sweep(name, path, r, material='steel', segs=12, closed=False, prof=None, up=(0, 0, 1), uv=None, cap=True):
    """Sweep a circle of radius r (number or per-point array) or an (n, 2) profile along a path."""
    P = np.asarray(path, float)
    n = len(P)
    T = np.gradient(P, axis=0) if not closed else np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    R = np.broadcast_to(np.asarray(r, float), (n,)) if r is not None else np.ones(n)
    if prof is None:
        a = np.linspace(0, 2 * math.pi, segs, endpoint=False)
        prof = np.c_[np.cos(a), np.sin(a)]
    prof = np.asarray(prof, float)
    m = len(prof)
    N = np.cross(np.asarray(up, float), T[0])
    if np.linalg.norm(N) < 1e-6:
        N = np.cross((1, 0, 0), T[0])
    V = []
    for i in range(n):
        N = N - T[i] * np.dot(N, T[i])
        N /= np.linalg.norm(N)
        B = np.cross(T[i], N)
        V.append(P[i] + R[i] * (prof[:, :1] * N + prof[:, 1:] * B))
    V = np.vstack(V)
    F = [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(n if closed else n - 1) for j in range(m)]
    if not closed and cap:
        F += [tuple(range(m)), tuple(range((n - 1) * m, n * m))]
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in V]
    for f in F:
        bm.faces.new([vs[k] for k in f])
    return finish(name, bm, material, 40, uv)


def rounded(w, h, r, n=6):
    """Rounded rectangle outline, centred."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(out)


def circle(r, n=48, c=(0, 0)):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def offset(poly, d):
    """Move a closed polyline inward by d (small d only)."""
    p = np.asarray(poly, float)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.c_[-t[:, 1], t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]
    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p + n * (d if area > 0 else -d)


def slab(name, poly, z0, z1, material, holes=(), grid=None, bevel=0, ztop=None, zbot=None, uv='y', mirror=False, loc=None, rot=None, smooth=35):
    """Flat plate cut to any outline, with holes. grid adds interior vertices so the plate can bend or be carved.
    ztop / zbot are optional functions of (x, y) that offset the faces."""
    poly = np.asarray(poly, float)
    loops = [poly] + [np.asarray(h, float) for h in holes]
    inner = [offset(poly, bevel)] + loops[1:] if bevel else loops
    pts = [Vector(p) for l in inner for p in l]
    edges, k = [], 0
    for l in inner:
        edges += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    if grid:
        from game.core.geometry import inside
        lo, hi = poly.min(0), poly.max(0)
        X, Y = np.meshgrid(np.arange(lo[0] + grid / 2, hi[0], grid), np.arange(lo[1] + grid / 2, hi[1], grid))
        q = np.c_[X.ravel(), Y.ravel()]
        keep = inside(q[:, 0], q[:, 1], inner[0])
        for h in inner[1:]:
            keep &= ~inside(q[:, 0], q[:, 1], h)
        allb = np.vstack(inner)
        q = q[keep]
        near = np.array([np.min(np.hypot(*(allb - a).T)) for a in q]) > grid * .55
        pts += [Vector(a) for a in q[near]]
    cv, _, cf, *_ = delaunay_2d_cdt(pts, edges, [], 1, 1e-5)
    cv = np.array([tuple(v) for v in cv])
    if len(inner) > 1:                                # drop triangles that fill a hole
        from game.core.geometry import inside
        c = np.array([cv[list(f)].mean(0) for f in cf])
        bad = np.zeros(len(cf), bool)
        for h in inner[1:]:
            bad |= inside(c[:, 0], c[:, 1], h)
        cf = [f for f, b in zip(cf, bad) if not b]
    bm = bmesh.new()
    ft = ztop or (lambda x, y: 0)
    fb = zbot or (lambda x, y: 0)
    top = [bm.verts.new((x, y, z1 + ft(x, y))) for x, y in cv]
    bot = [bm.verts.new((x, y, z0 + fb(x, y))) for x, y in cv]
    for f in cf:
        bm.faces.new([top[i] for i in f])
        bm.faces.new([bot[i] for i in reversed(f)])
    be = [e for e in bm.edges if len(e.link_faces) == 1]
    idx = {v: i for i, v in enumerate(top)}
    idb = {v: i for i, v in enumerate(bot)}
    outer = {}
    if bevel:
        for i, (a, b) in enumerate(zip(inner[0], poly)):
            j = int(np.argmin(np.hypot(*(cv - a).T)))
            x, y = b
            outer[j] = (bm.verts.new((x, y, z1 - bevel + ft(x, y))), bm.verts.new((x, y, z0 + bevel + fb(x, y))))
    for e in be:
        a, b = e.verts
        if a in idx:
            i, j = idx[a], idx[b]
            if i in outer and j in outer:
                bm.faces.new((a, b, outer[j][0], outer[i][0])); bm.faces.new((outer[i][0], outer[j][0], outer[j][1], outer[i][1])); bm.faces.new((outer[i][1], outer[j][1], bot[j], bot[i]))
            else:
                bm.faces.new((a, b, bot[j], bot[i]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if loc or rot:
        _place(bm, loc or (0, 0, 0), rot or (0, 0, 0))
    ob = finish(name, bm, material, smooth, uv)
    if mirror:
        uv_wood(ob, uv, mirror=True)
    return ob


def join(name, obs, origin=None):
    """Merge parts into one object, keeping every material."""
    obs = [o for o in obs if o]
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs):
        bpy.ops.object.join()
    o = obs[0]
    o.name = o.data.name = name
    if origin is not None:
        set_origin(o, origin)
    return o


def set_origin(o, p_mm):
    v = Vector(p_mm) * MM
    o.data.transform(Matrix.Translation(-v))
    o.location = v
    return o


def move(o, loc=None, rot=None):
    if loc is not None:
        o.location = Vector(loc) * MM
    if rot is not None:
        o.rotation_euler = [math.radians(a) for a in rot]
    return o
