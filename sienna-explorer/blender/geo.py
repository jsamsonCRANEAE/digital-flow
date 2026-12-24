"""Small solid-modelling helpers on top of manifold3d. Units are metres.

Axes: +X rearward (0 = front axle), +Y toward the passenger side (US right), +Z up (0 = ground).
"""
import math
import numpy as np
import manifold3d as m3
from manifold3d import Manifold as M, CrossSection as CS

V = lambda *a: np.array(a, float)


def frame(d):
    """3x3 matrix whose third column points along d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    a = V(0, 0, 1) if abs(d[2]) < 0.9 else V(1, 0, 0)
    u = np.cross(a, d)
    u /= np.linalg.norm(u)
    return np.column_stack([u, np.cross(d, u), d])


def place(m, p=(0, 0, 0), R=None):
    R = np.eye(3) if R is None else R
    return m.transform(np.column_stack([R, np.asarray(p, float)]))


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
            'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def U(*ms):
    out = []
    for m in ms:
        out += list(m) if isinstance(m, (list, tuple)) else [m]
    return M.batch_boolean(out, m3.OpType.Add)


def cyl(p0, p1, r, r1=None, n=24):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    return place(M.cylinder(float(np.linalg.norm(d)), r, r if r1 is None else r1, n), p0, frame(d))


def ball(p, r, n=10):
    return M.sphere(r, n).translate([float(c) for c in p])


def rhull(pts, r=0.01, n=8):
    rs = r if hasattr(r, '__len__') else [r] * len(pts)
    return M.batch_hull([ball(p, q, n) for p, q in zip(pts, rs)])


def rbox(c, s, r=0.01, n=8, R=None):
    c, h = np.asarray(c, float), np.asarray(s, float) / 2
    r = min(r, h.min() * 0.98)
    h = h - r
    pts = [V(i * h[0], j * h[1], k * h[2]) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    return place(M.batch_hull([ball(p, r, n) for p in pts]), c, R)


def box(c, s, R=None):
    return place(M.cube(list(map(float, s)), True), c, R)


def ext(poly, a, b, plane='xz', r=0.0):
    """Extrude a 2D polygon (or CrossSection) between a and b along the plane normal."""
    cs = poly if isinstance(poly, CS) else outline(poly, r)
    m = cs.extrude(b - a)
    T = {'xz': np.array([[1, 0, 0, 0], [0, 0, 1, a], [0, 1, 0, 0]], float),
         'xy': np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, a]], float),
         'yz': np.array([[0, 0, 1, a], [1, 0, 0, 0], [0, 1, 0, 0]], float)}[plane]
    return m.transform(T)


def outline(pts, r=0.0):
    p = np.asarray(pts, float)
    x, y = p[:, 0], p[:, 1]
    if np.sum(x * np.roll(y, -1) - y * np.roll(x, -1)) < 0:
        p = p[::-1]
    cs = CS([p])
    if r > 0:
        cs = off(off(cs, -r), r)
        cs = off(off(cs, r), -r)
    return cs


def off(cs, d):
    return cs.offset(d, m3.JoinType.Round, 2.0, 32)


def rev(profile, p=(0, 0, 0), d=(0, 0, 1), n=48):
    """Revolve (radius, height) points around direction d through p."""
    return place(outline(profile).revolve(n), p, frame(d))


def catmull(pts, sub=6, closed=False):
    p = np.asarray(pts, float)
    if len(p) < 3:
        return p
    q = np.vstack([p[-1], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1], q[i], q[i + 1], q[i + 2]
        for t in np.linspace(0, 1, sub, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    if not closed:
        out.append(q[-2])
    return np.array(out)


def pipe(pts, r, n=10, sub=6, smooth=True, closed=False, ribs=None):
    """Sweep a circle along a path with a rotation-minimising frame. r may be a number or per-point list."""
    raw = np.asarray(pts, float)
    path = catmull(raw, sub, closed) if smooth else raw
    k = len(path)
    if hasattr(r, '__len__'):
        r = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(r)), r)
    else:
        r = np.full(k, float(r))
    if ribs:
        r = r * (1 + ribs * (np.arange(k) % 2))
    tan = np.gradient(path, axis=0) if not closed else np.roll(path, -1, 0) - np.roll(path, 1, 0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    u = frame(tan[0])[:, 0]
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rings = []
    for i in range(k):
        u = u - tan[i] * (u @ tan[i])
        u /= np.linalg.norm(u)
        w = np.cross(tan[i], u)
        rings.append(path[i] + r[i] * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w))
    vs = np.vstack(rings)
    f = []
    for i in range(k if closed else k - 1):
        a, b = i * n, ((i + 1) % k) * n
        for j in range(n):
            j2 = (j + 1) % n
            f += [[a + j, a + j2, b + j2], [a + j, b + j2, b + j]]
    if not closed:
        c0, c1 = len(vs), len(vs) + 1
        vs = np.vstack([vs, path[0], path[-1]])
        e = (k - 1) * n
        for j in range(n):
            j2 = (j + 1) % n
            f += [[c0, j2, j], [c1, e + j, e + j2]]
    return solid(vs, f)


def solid(v, f):
    m = M(m3.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))
    if m.status() != m3.Error.NoError:
        raise ValueError(f'not a solid: {m.status()}')
    return m


def coil(p0, p1, R, r, turns, n=8, seg=16):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    F = frame(p1 - p0)
    t = np.linspace(0, 1, int(turns * seg) + 1)
    a = 2 * np.pi * turns * t
    pts = p0 + np.outer(t, p1 - p0) + R * (np.outer(np.cos(a), F[:, 0]) + np.outer(np.sin(a), F[:, 1]))
    return pipe(pts, r, n, smooth=False)


def belt_path(circles, seg=0.02):
    """Closed belt around circles (x, z, r, side); side +1 = belt wraps outside, -1 = back side."""
    n, tang = len(circles), []
    for i in range(n):
        x0, z0, r0, s0 = circles[i]
        x1, z1, r1, s1 = circles[(i + 1) % n]
        d = V(x1 - x0, z1 - z0)
        L = np.linalg.norm(d)
        d /= L
        q = V(-d[1], d[0])
        c = (s0 * r0 - s1 * r1) / L
        nrm = d * c + q * math.sqrt(max(0, 1 - c * c))
        tang.append((V(x0, z0) + nrm * s0 * r0, V(x1, z1) + nrm * s1 * r1))
    pts = []
    for i in range(n):
        x, z, r, s = circles[i]
        a, b = tang[i - 1][1], tang[i][0]
        a0, a1 = math.atan2(a[1] - z, a[0] - x), math.atan2(b[1] - z, b[0] - x)
        da = (a1 - a0) % (2 * math.pi)
        if s > 0:
            da -= 2 * math.pi if da > 1e-6 else 0
        k = max(2, int(abs(da) * r / seg * 4) + 2)
        for t in np.linspace(0, 1, k):
            pts.append((x + r * math.cos(a0 + da * t), z + r * math.sin(a0 + da * t)))
    return np.array(pts)


def belt(circles, y0, y1, t):
    p = belt_path(circles)
    cs = outline(p)
    return ext(off(cs, t / 2) - off(cs, -t / 2), y0, y1, 'xz')


def mirror(m):
    return m.mirror([0, 1, 0])


def arrays(m):
    g = m.to_mesh()
    return np.asarray(g.vert_properties)[:, :3].astype(float), np.asarray(g.tri_verts).astype(int)


def facet_area(f, un, area):
    """For every triangle the area of the flat face it belongs to. Weighing by it keeps a machined face flat to the eye right up to its rounded edge, however thin its triangles are."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1)
    k = e[:, 0] * (int(f.max()) + 1) + e[:, 1]
    o = np.argsort(k, kind='stable')
    p = np.flatnonzero(k[o][1:] == k[o][:-1])
    a, b = o[p] // 3, o[p + 1] // 3
    ok = np.einsum('ij,ij->i', un[a], un[b]) > .9999                                   # less than a degree
    n = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), (len(f), len(f))), directed=False)[1]
    return np.bincount(n, area)[n]


def corner_normals(v, f, angle=38.0, machined=False):
    """Per-corner normals, smoothed across edges shallower than angle. machined: for parts of metal in meters, where flat faces have to look flat and meet in clean edges."""
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    fn = np.cross(e1, e2)
    area = np.linalg.norm(fn, axis=1)
    un = fn / np.maximum(area, 1e-20)[:, None]
    # angle weights stop sliver triangles from CSG dominating
    w = np.zeros(f.shape)
    for i in range(3):
        a, b = v[f[:, (i + 1) % 3]] - v[f[:, i]], v[f[:, (i + 2) % 3]] - v[f[:, i]]
        c = np.einsum('ij,ij->i', a, b) / np.maximum(np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1), 1e-20)
        w[:, i] = np.arccos(np.clip(c, -1, 1))
    face = facet_area(f, un, area) if machined else area
    if machined:
        w *= face[:, None]
    flat = f.ravel()
    order = np.argsort(flat, kind='stable')
    s = flat[order]
    start = np.searchsorted(s, np.arange(len(v)))
    cnt = np.bincount(flat, minlength=len(v))
    deg = cnt[flat]
    rep = np.repeat(np.arange(len(flat)), deg)
    ofs = np.arange(deg.sum()) - np.repeat(np.cumsum(deg) - deg, deg)
    other = order[np.repeat(start[flat], deg) + ofs]
    fa, fb = rep // 3, other // 3
    ok = np.einsum('ij,ij->i', un[fa], un[fb])
    big = machined & (np.minimum(face[fa], face[fb]) > 2e-4)                             # two faces of a square centimeter meet in an edge sooner
    ok = ok > np.where(big, math.cos(math.radians(min(angle, 20))), math.cos(math.radians(angle)))
    acc = np.zeros((len(flat), 3))
    ww = w.ravel()[other] * ok
    for k in range(3):
        acc[:, k] = np.bincount(rep, un[fb, k] * ww, len(flat))
    ln = np.linalg.norm(acc, axis=1)
    bad = ln < 1e-9
    acc[bad] = un[np.nonzero(bad)[0] // 3]
    ln[bad] = 1
    n = acc / ln[:, None]
    if machined:                                                                             # corners of one point that all but agree share one direction, or every triangle would need points of its own
        left, rank = np.ones(len(flat), bool), np.argsort(-np.repeat(face, 3), kind='stable')
        while left.any():
            o = rank[left[rank]]
            p, i = np.unique(flat[o], return_index=True)                                     # the corner on the largest face leads
            lead = np.full(len(v), -1)
            lead[p] = o[i]
            j = np.flatnonzero(left)
            m = lead[flat[j]]
            near = (np.einsum('ij,ij->i', n[j], n[m]) > .9903) | (j == m)                    # 8 degrees
            n[j[near]] = n[m[near]]
            left[j[near]] = False
    return n.reshape(-1, 3, 3)


def text2d(s):
    """Outline of a line of text in Blender's built-in font, as a CrossSection about one unit tall."""
    import bpy
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.fill_mode, cu.resolution_u = s, 'NONE', 3
    ob = bpy.data.objects.new('t', cu)
    me = ob.to_mesh()
    nxt = {}
    for e in me.edges:
        for a, b in (e.vertices, e.vertices[::-1]):
            nxt.setdefault(a, []).append(b)
    seen, loops = set(), []
    for v0 in nxt:
        if v0 in seen:
            continue
        loop, prev, v = [], None, v0
        while v not in seen:
            seen.add(v)
            loop.append(tuple(me.vertices[v].co[:2]))
            prev, v = v, next((w for w in nxt[v] if w != prev and w not in seen), v0)
        loops.append(loop)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    area = lambda p: .5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))
    inside = lambda q, p: sum((a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(p, p[1:] + p[:1])) % 2
    loops = [p for p in loops if len(p) > 2 and abs(area(p)) > 1e-7]
    return CS([p if (area(p) > 0) != bool(sum(inside(p[0], q) for q in loops if q is not p) % 2) else p[::-1] for p in loops])      # counters run the other way
