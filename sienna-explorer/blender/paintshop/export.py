"""Write the paint shop for Unreal: Import/paint.glb (machines and hall), Import/paint_body.glb (the van's bare body and its sealer), Import/paint.json (where everything stands, how it moves, what
backs it, where a person can walk).

    python export.py <van.raw.glb> <Import folder>        (Blender's python)

Shapes keep the plant's own meters in the files; paint.json is in Unreal's centimeters with y turned round, like twin.json."""
import base64
import json
import math
import multiprocessing
import struct
import sys
import time
import zlib
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import bare
import building as H
import export_unreal
import kit
import layout as L
import shop as S
import surface

T = L.T
UP = np.array([0, 0, 1.])
cm = lambda p: [round(p[0] * 100, 2), round(-p[1] * 100, 2), round(p[2] * 100, 2)]


def pose(p):
    """A pose of the line (u, v, z, heading, pitch) as Unreal's place in cm and yaw, pitch in degrees"""
    return [*cm(p), round(-p[3], 3), round(p[4] if len(p) > 4 else 0., 3)]


# ---------------------------------------------------------------- meshes
def corners(q):
    """Faces to corners, normals and triangles. Flat faces keep their own four corners; round work (triangles kept as faces with a doubled corner) gets soft normals where its faces meet flatter than 40 degrees"""
    tri = np.abs(q[:, 3] - q[:, 2]).max(1) < 1e-9
    V, N, F, k = [], [], [], 0
    f = q[~tri]
    if len(f):
        n = np.cross(f[:, 2] - f[:, 0], f[:, 3] - f[:, 1])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        V.append(f.reshape(-1, 3)), N.append(np.repeat(n, 4, 0))
        i = np.arange(len(f))[:, None] * 4
        F.append(np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]))
        k = len(f) * 4
    f = q[tri][:, :3]
    if len(f):
        n = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
        area = np.linalg.norm(n, axis=1)
        f, n, area = f[area > 1e-12], n[area > 1e-12], area[area > 1e-12]
        u = n / area[:, None]
        _, w = np.unique(np.round(f.reshape(-1, 3) * 1e5).astype(np.int64), axis=0, return_inverse=True)
        w = w.ravel()
        order = np.argsort(w, kind='stable')
        start = np.r_[0, np.nonzero(np.diff(w[order]))[0] + 1, len(w)]
        face, soft = np.arange(len(w)) // 3, np.zeros((len(w), 3))
        for a, b in zip(start, start[1:]):
            c = order[a:b]
            g = u[face[c]]
            soft[c] = ((g @ g.T > .766)[:, :, None] * n[face[c]][None]).sum(1)
        soft /= np.maximum(np.linalg.norm(soft, axis=1, keepdims=True), 1e-12)
        V.append(f.reshape(-1, 3)), N.append(soft), F.append(np.arange(len(w)).reshape(-1, 3) + k)
    return np.concatenate(V).astype('f4'), np.concatenate(N).astype('f4'), np.concatenate(F).astype('u4')


def write(path, shapes):
    """{name: {material: faces}} as one GLB, one node and mesh per shape"""
    blob, views, acc, mats, meshes, table = bytearray(), [], [], [], [], {}

    def put(a, kind, what):
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=what))
        d = dict(bufferView=len(views) - 1, componentType=5125 if a.dtype == np.uint32 else 5126, count=len(a) if a.ndim > 1 else a.size, type=kind)
        if kind == 'VEC3' and what == 34962:
            d |= dict(min=[float(x) for x in a.min(0)], max=[float(x) for x in a.max(0)])
        acc.append(d)
        blob.extend(a.tobytes())
        return len(acc) - 1
    gl = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype('f4')                    # x, up, z of glTF
    for name, s in shapes.items():
        prim, lo, hi, n = [], [], [], 0
        for m, q in s.items():
            v, nn, f = corners(q)
            if m not in mats:
                mats.append(m)
            prim.append(dict(attributes=dict(POSITION=put(gl(v), 'VEC3', 34962), NORMAL=put(gl(nn), 'VEC3', 34962)), indices=put(f.ravel(), 'SCALAR', 34963), material=mats.index(m)))
            lo.append(v.min(0)), hi.append(v.max(0))
            n += len(f)
        lo, hi = np.min(lo, 0), np.max(hi, 0)
        meshes.append(dict(name=name, primitives=prim))
        table[name] = dict(file=Path(path).name, mesh=name, tri=n, box=[round(float(x) * 100, 2) for x in (lo[0], -hi[1], lo[2], hi[0], -lo[1], hi[2])], mats=list(s))
    j = dict(asset=dict(version='2.0', generator='Sienna twin, paint shop'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[dict(name=m['name'], mesh=i) for i, m in enumerate(meshes)], meshes=meshes, materials=[dict(name=m, doubleSided=False) for m in mats],
             accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    t = json.dumps(j, separators=(',', ':')).encode()
    t += b' ' * (-len(t) % 4)
    blob += b'\0' * (-len(blob) % 4)
    Path(path).write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob))
    return table


# ---------------------------------------------------------------- where a person can walk
CELL, HIGH = .125, .10                                                                     # the hall in cells of 12.5 cm, heights in steps of 10 cm
U0, U1, V0, V1, TOP = -319., -140., -149., 333., 15.6


STRIP, EDGE = 160, 3
JOB = {}


def spots(q):
    """Points no more than 11 cm apart on every face, one for every 6 cm at most"""
    q, tri = q.copy(), np.nonzero(np.abs(q[:, 3] - q[:, 2]).max(1) < 1e-9)[0]
    if len(tri):                                                                             # a triangle starts at its shortest side, or a long thin one would count as long both ways
        f = q[tri][:, :3]
        first = np.argmin(np.linalg.norm(np.roll(f, -1, 1) - f, axis=2), 1)
        f = np.take_along_axis(f, ((first[:, None] + [0, 1, 2]) % 3)[:, :, None], 1)
        q[tri] = f[:, [0, 1, 2, 2]]
    a, b, c, d = (q[:, i] for i in range(4))
    size = lambda x, y: np.maximum(np.ceil(np.maximum(np.linalg.norm(x, axis=1), np.linalg.norm(y, axis=1)) / .11), 1).astype(np.int64)
    n, m = size(b - a, c - d), size(d - a, c - b)
    out, part = [], np.cumsum(n * m) // 1000000                                             # about a million points at a time
    for g in np.unique(part):
        w = np.nonzero(part == g)[0]
        k = np.repeat(w, (n * m)[w])
        i = np.arange(len(k)) - np.repeat(np.cumsum((n * m)[w]) - (n * m)[w], (n * m)[w])
        s, t = ((i % n[k] + .5) / n[k])[:, None].astype('f4'), ((i // n[k] + .5) / m[k])[:, None].astype('f4')
        p = ((1 - s) * (1 - t) * a[k] + s * (1 - t) * b[k] + s * t * c[k] + (1 - s) * t * d[k]).astype('f4')
        c_ = np.floor(p / .06).astype(np.int64) + (1 << 20)
        out.append(p[np.unique((c_[:, 0] << 42) | (c_[:, 1] << 21) | c_[:, 2], return_index=True)[1]])
    return np.concatenate(out)


def strip(j):
    """Heights one can stand on in one strip of the hall"""
    pts, places, nu, nv, nz = (JOB[k] for k in ('pts', 'places', 'nu', 'nv', 'nz'))
    lo, hi = j * STRIP - EDGE, min((j + 1) * STRIP, nv) + EDGE
    full = np.zeros((nu, hi - lo, nz), bool)                                                # taken
    v0, v1 = V0 + lo * CELL, V0 + hi * CELL
    for name, at, h, far in places:
        if at[1] + far < v0 or at[1] - far > v1:
            continue
        p, a = pts[name], math.radians(h)
        c, s = math.cos(a), math.sin(a)
        v = s * p[:, 0] + c * p[:, 1] + at[1]
        k = (v > v0) & (v < v1)
        p, v = p[k], v[k]
        u, z = c * p[:, 0] - s * p[:, 1] + at[0], p[:, 2] + at[2] - 1e-3
        k = (u > U0) & (u < U1) & (z > -HIGH) & (z < TOP + 2)
        full[((u[k] - U0) / CELL).astype(int), np.minimum(((v[k] - v0) / CELL).astype(int), hi - lo - 1), np.floor(z[k] / HIGH + 1e-4).astype(int) + 1] = True
    for a, b, c, d, _ in H.roofs():                                                         # the floor of the hall
        full[max(0, round((a - U0) / CELL)):max(0, round((b - U0) / CELL)), max(0, round((c - v0) / CELL)):max(0, round((d - v0) / CELL)), 0] = True
    wide = full.copy()                                                                       # shoulders: 25 cm to every side, but only above the knee, so that kerbs and steps do not stop anybody
    for ax in (0, 1):
        g = wide.copy()
        for d in (1, 2):
            g |= np.roll(wide, d, ax) | np.roll(wide, -d, ax)
        wide = g
    n, own, top = np.cumsum(wide, 2, dtype='i2'), np.cumsum(full, 2, dtype='i2'), nz - 20
    stand = np.zeros((nu, hi - lo, top), bool)                                              # something below the sole, 1.8 m of air over it
    stand[:, :, 1:] = full[:, :, :top - 1] & (n[:, :, 18:top + 17] == n[:, :, 5:top + 4]) & (own[:, :, 18:top + 17] == own[:, :, :top - 1])
    out, c = np.full((nu, hi - lo, 7), 255, 'u1'), np.cumsum(stand, 2, dtype='i1')
    for lay in range(7):
        k = stand & (c == lay + 1)
        out[:, :, lay] = np.where(k.any(2), k.argmax(2), 255)
    return out[:, EDGE:-EDGE]


def heights(K, move):
    """Heights one can stand on, for every cell: up to seven above each other. Worked out from the shapes themselves: something to stand on, 1.8 m of air above it, room for the shoulders"""
    nu, nv = round((U1 - U0) / CELL), round((V1 - V0) / CELL)
    places = [(r['shape'], r['at'], r['heading']) for r in K.rows if r['shape'] not in ('floor', 'walkways', 'truss', 'joist', 'lamp', 'highbay', 'track')] + [(p['shape'], p['at'], p['heading']) for p in move['people']]
    pts = {}
    for name in {p[0] for p in places}:
        q = [v for m, v in K.shapes[name].items() if not m.startswith(('w_', 'l_'))]
        pts[name] = spots(np.concatenate(q)) if q else np.zeros((0, 3), 'f4')
    far = {k: float(np.linalg.norm(p[:, :2], axis=1).max()) + .2 if len(p) else 0 for k, p in pts.items()}
    JOB.update(pts=pts, places=[(*p, far[p[0]]) for p in places], nu=nu, nv=nv, nz=round(TOP / HIGH) + 22)
    with multiprocessing.get_context('fork').Pool(3) as pool:
        H_ = np.concatenate(pool.map(strip, range(math.ceil(nv / STRIP)), 1), 1)
    return H_


def on_foot(H_):
    """Only what can be reached on foot from the door at the north end, never more than 30 cm up or down at once"""
    nu, nv = H_.shape[:2]

    def spread(seed):
        got = np.zeros_like(H_, bool)
        got[seed] = True
        h = H_.astype('i2')
        front = [seed]
        F = np.array([seed])
        while len(F):
            out = []
            for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                a, b = F[:, 0] + du, F[:, 1] + dv
                ok = (a >= 0) & (a < nu) & (b >= 0) & (b < nv)
                a, b, z = a[ok], b[ok], h[F[ok, 0], F[ok, 1], F[ok, 2]]
                for lay in range(7):
                    w = h[a, b, lay]
                    m = (w != 255) & (np.abs(w - z) <= 3) & ~got[a, b, lay]
                    q = np.unique(np.stack([a[m], b[m], np.full(m.sum(), lay)], 1), axis=0)
                    got[q[:, 0], q[:, 1], q[:, 2]] = True
                    out.append(q)
            F = np.concatenate(out)
        return got
    a, b = round((-292.4 - U0) / CELL), round((-140. - V0) / CELL)
    lay = int(np.argmin(H_[a, b]))
    got = spread((a, b, lay))
    H_[~got] = 255                                                                          # tops of ovens and cabinets fall out here
    H_.sort(2)
    return H_[:, :, :3].copy()


def ground(K, move):
    return on_foot(heights(K, move))


SEE = ('g_', 'w_')                                                                          # what one can see through, or water: Unreal draws it another way, so it becomes a mesh of its own
FOCUS = dict(store=1200., wash=('degrease', .14), phosphate=('phosphate', .14), ed=('ed', .11), ed_oven=('ed_oven', -.01), ed_sand=('ed_sand', .35), seal=('seal', .40), seal_oven=('seal_oven', -.01), primer=('primer', .45),
             primer_oven=('primer_oven', -.01), wet_sand=('wet_sand', .4), staging=('stage_a', .3), line_a=('line_a', .28), oven_a=('oven_a', -.01), mask=('mask', .5), line_b=('line_b', .3), oven_b=('oven_b', -.01), inspect=('inspect', .5),
             finish=('finish', .35), out=('finish', .93))                                     # where on the line each step is best looked at: a stretch and how far along it


plain = lambda n: n.replace('.', '_')                                                      # Unreal takes no dots in the name of an asset


PARTS = ('', '_see', '_lit')                                                               # solid, see-through, shining: Nanite cannot draw glass, and bright faces must not count as lamps a second time

WHOLE = 'lamp', 'highbay', 'cabinets8', 'andon'                                             # lamps are nearly all light; pilot lamps are too small to matter


def apart(shapes):
    out = {}
    for n, s in shapes.items():
        n = plain(n)
        kind = lambda m: '_see' if m.startswith(SEE) else '_lit' if m.startswith('l_') and n not in WHOLE else ''
        parts = {k: {m: q for m, q in s.items() if kind(m) == k} for k in PARTS}
        parts = {k: v for k, v in parts.items() if v}
        first = next(iter(parts))                                                            # a shape that is nothing but glass keeps its own name
        out |= {n + (k if k != first else ''): v for k, v in parts.items()}
    return out


def stations(K, w, walk):
    """For every step: where to stand to see the most of the body in work, tried out with rays against the real shapes"""
    JOB.update(K=K, w=w, walk=walk)
    with multiprocessing.get_context('fork').Pool(3) as pool:
        return pool.map(station, FOCUS.items(), 1)


def station(job):
    import bpy                                                                              # brings mathutils along
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    (step, f), K, w, walk = job, JOB['K'], JOB['w'], JOB['walk']
    M = {n: (a, b) for _, n, a, b in w.marks}
    s = f if isinstance(f, float) else M[f[0]][0] + (M[f[0]][1] - M[f[0]][0]) * f[1]
    aim = [w.pose(s + d * T) for d in (0, -1)]
    c = np.array(aim[0][:3])
    V, F, k = [], [], 0
    for r in K.rows:
        if r['shape'] in ('floor', 'walkways', 'roof', 'truss', 'joist', 'lamp', 'sprinklers', 'trays'):
            continue
        a = math.radians(r['heading'])
        R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        for m, q in K.shapes[r['shape']].items():
            if m.startswith(('g_', 'w_mist')) or m == 'm_grate':
                continue
            p = q @ R.T + np.array(r['at'])
            near = ((p.max(1) > c - 13) & (p.min(1) < c + 13)).all(1)
            if near.any():
                p = p[near]
                V.append(p.reshape(-1, 3)), F.append(np.arange(len(p) * 4).reshape(-1, 4) + k)
                k += len(p) * 4
    tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    goal = []
    for p in aim:
        a = math.radians(p[3])
        goal += [np.array([p[0] + x * math.cos(a) - y * math.sin(a), p[1] + x * math.sin(a) + y * math.cos(a), p[2] + z]) for x in (-2.1, 0, 2.1) for y in (-.85, .85) for z in (.35, 1.3)]
    line = np.array([p[:3] for p in (w.pose(x) for x in np.arange(0, w.time, 3.)) if abs(p[0] - c[0]) < 12 and abs(p[1] - c[1]) < 12])
    i0, j0, n = int((c[0] - U0) / CELL), int((c[1] - V0) / CELL), round(8 / CELL)
    best = None
    for i in range(i0 - n, i0 + n + 1, 3):
        for j in range(j0 - n, j0 + n + 1, 3):
            if not (0 <= i < walk.shape[0] and 0 <= j < walk.shape[1]):
                continue
            for h in walk[i, j]:
                z = (h - 1) * HIGH
                e = np.array([U0 + (i + .5) * CELL, V0 + (j + .5) * CELL, z + 1.62])
                d = math.hypot(*(e - c)[:2])
                if h == 255 or abs(z + .62 - c[2]) > (4.5 if c[2] < 5 and aim[0][2] > 1 else 1.) or d < 1.6 or d > 8.:
                    continue
                if (np.hypot(line[:, 0] - e[0], line[:, 1] - e[1])[np.abs(line[:, 2] - z - .9) < 2.] < 1.42).any():                # not where the bodies pass
                    continue
                seen = 0
                for g in goal:
                    v = Vector(g - e)
                    hit = tree.ray_cast(Vector(e), v.normalized(), v.length - .02)
                    seen += hit[0] is None
                score = seen - .5 * abs(d - 4.6) - .4 * abs(z + .9 - c[2])
                if best is None or score > best[0]:
                    best = score, e, seen
    return dict(step=step, at=cm(best[1]), to=cm(c + [0, 0, .75]), second=round(s, 1), seen=f'{best[2]} of {len(goal)}')


def cards(shapes):
    """Name, purpose and sources of every machine, for the screen: {shape: name, about, facts}"""
    out = {}
    for c in json.loads((Path(__file__).resolve().parents[2] / 'data/factory/machines.json').read_text())['machines'].values():
        for n in shapes:
            if any(n.startswith(k) for k in c['shapes']) and not n.endswith(PARTS[1:]):
                out[n] = dict(name=c['name'], about=c['about'], facts=[[f['what'], f['class'], f.get('source', '')] for f in c['facts']])
    return out


def main(van, out):
    t0 = time.time()
    P, o, K, move = S.everything()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    shapes = apart(K.shapes)
    table = write(out / 'paint.glb', shapes)
    table |= {n + k: table[n + k] | dict(of=n) for n in map(plain, K.shapes) for k in PARTS[1:] if n + k in table}
    b = bare.build(van)
    table |= write(out / 'paint_body.glb', {'bare': {m: q for m, (q, _) in b['body'].items()}, 'sealer': {'b_seal': b['sealer']['sealer'][0]}})
    print(f'{len(table)} shapes, {time.time() - t0:.0f} s')
    st = L.states(P, o)
    movers, bodies = L.slots(o, st)
    w = o['way']
    used = {m for s in K.shapes.values() for m in s} | {m for s in L.SKINS.values() for m in s[:5]} | {'b_seal'}
    track = lambda rows: [[r[0], *pose(r[1:])] for r in rows]
    B = []
    for q in bodies:
        d = dict(on=q['on'], looks=q['looks'])
        B.append(d | (dict(mover=q['mover'], at=pose(q['at'])) if 'mover' in q else dict(track=track(q['track']))))
    robots = [dict(at=cm(r['at']), tool=r['tool'], spray=r['spray'], keys=[[k[0], -k[1], k[2], k[3], -k[4], k[5]] for k in r['keys']]) for r in move['robots']]
    walk = ground(K, move)
    print(f'walk map, {time.time() - t0:.0f} s')
    stand = stations(K, w, walk)
    print('stations: ' + ', '.join(f"{q['step']} {q['seen'].split()[0]}" for q in stand) + f' of 24 points of the bodies in view, {time.time() - t0:.0f} s')
    marks = [dict(name=n, start=round(a, 2), end=round(b, 2)) for _, n, a, b in w.marks]
    d = dict(format=1, axes='Unreal: centimeters, X across the plant to the east, Y along it to the south, Z up', beat=T, files={'paint.glb': len(shapes), 'paint_body.glb': 2}, materials={m: kit.finish(m) for m in sorted(used)}, shapes=table,
             rows=[[n, *cm(r['at']), round(-r['heading'], 3), r['group']] for r in K.rows for n in (plain(r['shape']) + k for k in PARTS) if n in table], skins={k: list(v) for k, v in L.SKINS.items()}, movers=[[round(m[0] * 100, 3), round(-m[1] * 100, 3)] for m in movers], bodies=B, seat=L.SEAT * 100,
             robots=robots, arms={k: v * 100 for k, v in S.M.ARMS.items()}, tables=[dict(shape=plain(t['shape']), at=[round(t['at'][0] * 100, 2), round(-t['at'][1] * 100, 2)], keys=[[a, round(z * 100, 2)] for a, z in t['keys']], spin=t['spin'] and [[a, round(-x, 3)] for a, x in t['spin']]) for t in move['tables']],
             people=[dict(shape=plain(p['shape']), at=cm(p['at']), yaw=round(-p['heading'], 2), phase=p['phase'], step=p['at_work']) for p in move['people']], hangers=[track(q) for q in move['hangers']], dollies=[track(q) for q in move['dollies']],
             lights=[[*cm(l[:3]), round(l[3] * 100, 1), round(l[4] * 100, 1), l[5], l[6], -l[7]] for l in move['lights']], way=[[round(r[0], 2), *pose(r[1:])] for r in w.rows], marks=marks,
             states=[[round(a, 2), s] for a, s in st], steps=[dict(id=s['id'], name=s['name'], about=s['about'], facts=[[f['what'], f['class'], P['sources'][f['source']]['short'] if f.get('source') else f.get('source', '')] for f in s['facts']]) for s in P['steps']],
             look=dict(ev=[6., 9.8], bias=0.),                                               # a booth has about four times the light of the hall around it
             classes=P['classes'], cards=cards(shapes), stations=stand, wet={q['id']: [round(-x * 100, 1) for x in (o['wet'][q['id']]['start'], o['wet'][q['id']]['end'])] for q in P['wet']},
             surface=dict(nodes=surface.nodes(), kinds=surface.kinds(), thin=surface.table('real.js', 'THIN'), room=export_unreal.ROOM), walk=dict(cell=CELL * 100, high=HIGH * 100, u0=U0 * 100, v0=V0 * 100, nu=walk.shape[0], nv=walk.shape[1], layers=3, data=base64.b64encode(zlib.compress(walk.tobytes(), 9)).decode()))
    (out / 'paint.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    n = sum(table[k]['tri'] for r in d['rows'] for k in r[:1]) + len(bodies) * (table['bare']['tri'] + table['sealer']['tri'])
    print(f"{len(K.rows)} machines and pieces of the hall, {len(bodies)} bodies, {n:,} triangles on show; {(walk < 255).sum() * CELL ** 2:,.0f} m2 to walk on, by floor {[int((walk[(walk >= a) & (walk < b)] >= 0).sum() * CELL ** 2) for a, b in ((0, 10), (10, 50), (50, 70), (70, 255))]}; {time.time() - t0:.0f} s")
    for f in ('paint.glb', 'paint_body.glb', 'paint.json'):
        print(f'{(out / f).stat().st_size / 1e6:7.2f} MB  {f}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
