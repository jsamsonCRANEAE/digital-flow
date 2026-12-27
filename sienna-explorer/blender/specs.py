"""Measure the finished model against published numbers and write web/assets/specs.json, which the viewer shows part by part.

    python specs.py            measure, print the table, write the file (needs cache/*.pkl and web/assets/service.json)
    python specs.py CACHEDIR   the same table for another cache, without writing

Every value is measured on the mesh itself (slices, fitted circles, extents), not read back from the code that drew it. The viewer shows the engine with fewer triangles;
what this file measures on it is the same piece before that (cache/engine_pieces, written by engine_van.py), which stands upright round the crankshaft."""
import json, math, pickle, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'web' / 'assets' / 'specs.json'
S30, C30 = .5, math.sqrt(3) / 2
SRC = {
    'eng': ('Toyota 1MZ-FE repair manual, RM917E (copy on GitLab)', 'https://gitlab.com/ToyotaManuals/camryjun2004'),
    'dia': ('Scaled from the belt diagram in Toyota RM917E, page 14-2 (A31602), so that the belt round its six wheels is 1,688 mm long; good to about 3 mm', 'https://gitlab.com/ToyotaManuals/camryjun2004'),
    'om': ('Toyota 2003 Sienna owner’s manual', 'https://assets.sia.toyota.com/publications/en/om-s/OM45410U/pdf/OM45410U.pdf'),
    'belt': ('Parts catalog', 'https://partsfinder.bilsteingroup.com/article/febi/173348'),
    'rot': ('Parts catalog', 'https://www.partcatalog.com/products/advics-a6f060-disc-brake-rotor-front'),
    'drum': ('Parts catalog', 'https://www.vividracing.com/brembo-premium-equivalent-brake-drum-for-toyota-sienna-19982003-250mm-grey-cast-iron-p-154914870.html'),
    'off': ('Worked out from the lengths of Toyota’s two drive shafts (ACRM033V2, page 30-2) between this gearbox and this track. Shop tables give 34 to 42 mm; Toyota does not publish it', 'https://gitlab.com/ToyotaManuals/Camry200208'),
    'bolt': ('Wheel size catalog', 'https://wheel-sizes.com/bolt-pattern/toyota/sienna/2003/'),
    'jj': ('Toyota dealer catalog: 15 × 6.5 JJ, and 6.5 inches are 165.1 mm', 'https://www.toyotapartsdeal.com/parts-list/2003-toyota-sienna/'),
    'd26': ('Data sheet of a D26L battery, the size in Toyota’s catalog for this van', 'https://www.klb.com.tw/upload/product_pdf/tw/CMF-85D26L.pdf'),
}


FULL = {'block': 'liner', 'crankshaft': 'crankshaft', 'timing_belt': 'timing_belt', **{f'piston_{n}': 'piston' if n % 2 else 'piston_f' for n in range(1, 7)}, 'cams_r': 'cam_in cam_ex', 'cams_f': 'cam_in_f cam_ex_f',
        'valves_r': 'valve_in valve_ex', 'valves_f': 'valve_in_f valve_ex_f'}


class Model:
    def __init__(s, cache):
        s.p = {q['id']: q for f in ('engine_van', 'chassis', 'body', 'bay') for q in pickle.load(open(Path(cache) / f'{f}.pkl', 'rb'))}
        pose, S, W = json.loads((HERE.parent / 'data' / 'engine' / 'in_van.json').read_text()), {}, {}
        for f in sorted((Path(cache) / 'engine_pieces').glob('*.pkl')):
            _, a, b = pickle.loads(f.read_bytes())
            S.update(a), W.update(b)
        s.crank, a = np.array(pose['bench_crank'], float), math.radians(pose['lean_deg'])
        up = lambda d: np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]) @ d      # undo the lean
        s.axis = {i: up(np.array(s.p[i]['tag']['c'], float) - s.p['crankshaft']['tag']['c']) for i in ('cam_pulley_r', 'cam_pulley_f')}
        for v, L in FULL.items():
            own = [(i, T) for i in L.split() for n, T in enumerate(W[i]['at']) if pose['copies'].get(i, [v] * 99)[n] == v]
            assert own, v
            s.p[v] = dict(s.p[v], meshes=[(S[W[i]['shape']][0] @ T[:3, :3].T + T[:3, 3], S[W[i]['shape']][1], None, '') for i, T in own])

    def meshes(s, pid, mat=None):
        return [(v.astype(float), f) for v, f, _, m in s.p[pid]['meshes'] if mat is None or m == mat]

    def verts(s, pid):
        return np.vstack([v for v, _ in s.meshes(pid)])

    def pieces(s, pid):
        """Vertices of every separate solid in the part."""
        for v, f in s.meshes(pid):
            root = np.arange(len(v))
            while True:                                         # spread the smallest index over each solid
                low = root[f].min(1)
                new = root.copy()
                np.minimum.at(new, f.ravel(), np.repeat(low, 3))
                new = new[new]
                if (new == root).all():
                    break
                root = new
            for r in np.unique(root[f[:, 0]]):
                yield v[root == r]


def loops(v, f, o, d):
    """Closed outlines where the plane through o with normal d cuts a mesh."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    h = (v - o) @ d + 1.23e-7
    up = h[f] > 0
    f = f[up.any(1) & ~up.all(1)]
    nxt, pt = {}, {}
    for t in f:
        ks = []
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (h[a] > 0) != (h[b] > 0):
                k = (min(a, b), max(a, b))
                pt[k] = v[a] + (v[b] - v[a]) * h[a] / (h[a] - h[b])
                ks.append(k)
        nxt.setdefault(ks[0], []).append(ks[1]), nxt.setdefault(ks[1], []).append(ks[0])
    left = set(nxt)
    while left:
        k = left.pop()
        ring = [k]
        while True:
            k = next((q for q in nxt[k] if q in left), None)
            if k is None:
                break
            left.discard(k), ring.append(k)
        yield np.array([pt[q] for q in ring])


def circles(m, pid, o, d, lo, hi, mat=None, tol=.012):
    """(center, radius) of every round outline of radius lo..hi where the plane cuts the part. Rounds are drawn with flat facets
    whose corners lie on the true circle, so they are measured across the corners."""
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1.0] if abs(d[2]) < .9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    for v, f in m.meshes(pid, mat):
        for q in loops(v, f, np.asarray(o, float), d):
            x, y = (q - o) @ u, (q - o) @ w
            if len(q) < 10 or not lo * 1.6 < np.ptp(x) < hi * 2.2 or not lo * 1.6 < np.ptp(y) < hi * 2.2:
                continue
            e = np.column_stack([np.roll(x, -1) - x, np.roll(y, -1) - y])
            e /= np.linalg.norm(e, axis=1)[:, None] + 1e-15
            turn = np.abs(np.roll(e[:, 0], 1) * e[:, 1] - np.roll(e[:, 1], 1) * e[:, 0]) > .02
            k = turn if turn.sum() >= 8 else np.ones(len(x), bool)           # true corners, not points where a facet's diagonal crosses the plane
            a, b, c = np.linalg.lstsq(np.column_stack([2 * x[k], 2 * y[k], np.ones(k.sum())]), x[k] ** 2 + y[k] ** 2, rcond=None)[0]
            r = np.hypot(x - a, y - b)
            if lo < r.max() < hi and np.ptp(r) < tol * r.max():
                yield np.asarray(o) + a * u + b * w, float(np.median(r[k]))


def bank(m, b):
    A, O = np.array([b * S30, 0, C30]), np.array([b * C30, 0, -S30])
    return A, O


mid = lambda q: float(np.median(q)) if len(q) else None
mm = lambda x: None if x is None else x * 1000


def scan(m, pid, lo, hi, off, n=140):
    """Round sections of a shaft along Y whose center lies off (from, to) from the crank axis."""
    v = m.verts(pid)
    for y in np.linspace(v[:, 1].min() + .001, v[:, 1].max() - .001, n):
        for c, r in circles(m, pid, (m.crank[0], y, m.crank[2]), (0, 1, 0), lo, hi):
            e = math.hypot(c[0] - m.crank[0], c[2] - m.crank[2])
            if off[0] <= e <= off[1]:
                yield y, e, r, c


def bores(m):
    """The innermost round outline of each cylinder: the liner's wall, not the casting around it."""
    hole = {}
    for b in (1, -1):
        A, _ = bank(m, b)
        for c, r in circles(m, 'block', m.crank + A * .17, A, .040, .047):
            k = (b, round(c[1] * 50))
            hole[k] = min(r, hole.get(k, 9))
    return list(hole.values())


def piston(m):
    """Toyota's way: square to the pin, 23.2 mm below the crown."""
    out = []
    for n in range(1, 7):
        A, O = bank(m, 1 if n % 2 else -1)
        v, f = m.meshes(f'piston_{n}')[0]
        q = np.vstack(list(loops(v, f, A * ((v @ A).max() - .0232), A)))
        out.append(np.ptp(q @ O) / 2)
    return mid(out)


def cams(m):
    """(along bore, across) of every camshaft bearing journal, per bank."""
    out = []
    for b, n in ((1, 'r'), (-1, 'f')):
        A, O = bank(m, b)
        v = m.verts(f'cams_{n}')
        for y in np.linspace(v[:, 1].min() + .001, v[:, 1].max() - .001, 160):
            for c, r in circles(m, f'cams_{n}', (v[:, 0].mean(), y, v[:, 2].mean()), (0, 1, 0), .0128, .0142):
                q = c - m.crank
                out.append((q @ A, q @ O, r))
    return out


def valves(m, which):
    L, R = [], []
    for n in 'rf':
        for v in m.pieces(f'valves_{n}'):
            c = v - v.mean(0)
            w, e = np.linalg.eigh(c.T @ c)
            ax = e[:, 2]
            h = c @ ax
            if .085 < np.ptp(h) < .105:
                r = np.linalg.norm(c - np.outer(h, ax), axis=1)
                r = max(r.max(), 0)
                L.append(np.ptp(h)), R.append(r)
    if not L:
        return None
    L, R = np.array(L), np.array(R)
    big = R > np.median([R.min(), R.max()])
    return {'in_l': mm(L[big].mean()), 'ex_l': mm(L[~big].mean()), 'in_d': 2 * mm(R[big].mean()), 'ex_d': 2 * mm(R[~big].mean()), 'n': len(L)}[which]


def belt(m, which):
    """Timing belt teeth and pitch length, from its two outlines: the smooth back and the toothed side."""
    y = m.verts('timing_belt')[:, 1]
    P = [q for v, f in m.meshes('timing_belt') for q in loops(v, f, np.array([0, (y.min() + y.max()) / 2, 0]), (0, 1, 0)) if len(q) > 40]
    if len(P) < 2:
        return None
    side = lambda q: sum(np.linalg.norm(q - np.roll(q, 1, 0), axis=1))
    back, tooth = sorted(P, key=side)[:2]                     # the toothed outline is the longer one
    a, d = back, np.roll(back, -1, 0) - back
    far = []
    for q in tooth:                                           # how thick the belt is at each point of the toothed outline
        t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
        far.append(np.linalg.norm(a + d * t[:, None] - q, axis=1).min())
    far = np.array(far)
    deep = far > (far.min() + far.max()) / 2
    if which == 'n':
        return int((deep & ~np.roll(deep, 1)).sum())
    area = lambda q: abs(np.dot(q[:, 0], np.roll(q[:, 2], 1)) - np.dot(q[:, 2], np.roll(q[:, 0], 1))) / 2
    return mm(side(back)) - (1 if area(back) > area(tooth) else -1) * 2 * math.pi * (mm(far.min()) - .7)           # the cords run about .7 mm behind the tooth roots


def table(m):
    """part ids, what, low, high, source, measured value, allowed miss outside the range, decimals"""
    J = list(scan(m, 'crankshaft', .0285, .0325, (0, .0008)))
    K = list(scan(m, 'crankshaft', .0245, .0285, (.036, .046)))
    C = cams(m)
    ex, inn = [c for c in C if c[1] > 0], [c for c in C if c[1] <= 0]
    pul = [m.axis[f'cam_pulley_{n}'] for n in 'rf']
    y = m.verts('timing_belt')[:, 1]
    rot, drum = m.verts('rotor_fr'), m.verts('drum_rr')
    cr, cd = (rot.max(0) + rot.min(0)) / 2, (drum.max(0) + drum.min(0)) / 2
    rr = np.hypot(rot[:, 0] - cr[0], rot[:, 2] - cr[2])
    band = rot[rr > rr.max() - .012]
    dr = [r for y_ in np.linspace(drum[:, 1].min() + .002, drum[:, 1].max() - .002, 30) for _, r in circles(m, 'drum_rr', (cd[0], y_, cd[2]), (0, 1, 0), .118, .1295)]
    tire = {c: (lambda v: (v.max(0) + v.min(0)) / 2)(m.verts(f'tire_{c}')) for c in ('fr', 'fl', 'rr', 'rl')} if 'tire_fr' in m.p else None
    pist = ' '.join(f'piston_{n}' for n in range(1, 7))
    T = [
        ('block', 'Cylinder bore', 87.500, 87.512, 'eng', 2 * mm(mid(bores(m))) if bores(m) else None, .0005, 3),
        (pist, 'Piston diameter', 87.406, 87.416, 'eng', (lambda r: r and 2 * mm(r))(piston(m)), .0005, 3),
        ('crankshaft', 'Stroke', 83.0, 83.0, 'om', 2 * mm(mid([k[1] for k in K])) if K else None, .05, 2),
        ('crankshaft', 'Main journal diameter', 60.988, 61.000, 'eng', 2 * mm(mid([j[2] for j in J])) if J else None, .0005, 3),
        ('crankshaft', 'Crankpin diameter', 52.992, 53.000, 'eng', 2 * mm(mid([k[2] for k in K])) if K else None, .0005, 3),
        ('cams_r cams_f', 'Camshaft journal diameter', 26.959, 26.975, 'eng', 2 * mm(mid([c[2] for c in C])) if C else None, .0005, 3),
        ('cams_r cams_f head_r head_f', 'Camshaft height above the crankshaft, along the bore', 346, 346, 'dia', mm(mid([c[0] for c in C])) if C else None, 3, 0),
        ('valves_r valves_f', 'Intake valve length', 95.45, 95.45, 'eng', valves(m, 'in_l'), .1, 2),
        ('valves_r valves_f', 'Exhaust valve length', 95.40, 95.40, 'eng', valves(m, 'ex_l'), .1, 2),
        ('valves_r valves_f', 'Number of valves', 24, 24, 'eng', valves(m, 'n'), 0, 0),
        ('timing_belt', 'Timing belt teeth', 211, 211, 'belt', belt(m, 'n'), 0, 0),
        ('timing_belt', 'Timing belt length', 1688, 1688, 'belt', belt(m, 'len'), 4, 0),
        ('timing_belt', 'Timing belt width', 32, 32, 'belt', mm(np.ptp(y)), .1, 1),
        ('cam_pulley_r', 'Rear camshaft pulley, behind and above the crankshaft', (210, 278), (210, 278), 'dia', (mm(pul[0][0]), mm(pul[0][2])), 3, 0),
        ('cam_pulley_f', 'Front camshaft pulley, ahead of and above the crankshaft', (210, 278), (210, 278), 'dia', (-mm(pul[1][0]), mm(pul[1][2])), 3, 0),
        ('rotor_fr rotor_fl', 'Brake rotor diameter', 275, 275, 'rot', 2 * mm(rr.max()), .3, 1),
        ('rotor_fr rotor_fl', 'Brake rotor thickness', 28, 28, 'rot', mm(np.ptp(band[:, 1])), .1, 1),
        ('drum_rr drum_rl', 'Brake drum inside diameter', 250, 250, 'drum', 2 * mm(mid(dr)) if dr else None, .3, 1),
        ('drum_rr drum_rl', 'Brake drum height', 78.4, 78.4, 'drum', mm(np.ptp(drum[:, 1])), .3, 1),
        ('rotor_fr drum_rr', 'Wheelbase', 2900, 2900, 'om', mm(cd[0] - cr[0]), 1, 0),
    ]
    if tire:
        T += [('tire_fr tire_fl', 'Front track', 1565, 1565, 'om', mm(tire['fr'][1] - tire['fl'][1]), 2, 0), ('tire_rr tire_rl', 'Rear track', 1610, 1610, 'om', mm(tire['rr'][1] - tire['rl'][1]), 2, 0),
              ('wheel_fr wheel_fl', 'Wheel offset, from the middle of the rim to its bolting face', 34, 42, 'off', offset(m, tire['fr']), 0, 0),
              ('wheel_fr wheel_fl wheel_rr wheel_rl', 'Rim width between the flanges', 165.1, 165.1, 'jj', flanges(m, tire['fr']), .3, 1)]
    if 'battery' in m.p:
        v = m.verts('battery')
        a = math.radians(8.2)                                                            # it stands turned by this much
        u = np.column_stack([v[:, 0] * math.cos(a) - v[:, 1] * math.sin(a), v[:, 0] * math.sin(a) + v[:, 1] * math.cos(a), v[:, 2]])
        T += [('battery', f'Battery {w}', lo, hi, 'd26', mm(np.ptp(u[:, i])), .1, 0) for i, w, lo, hi in ((1, 'length', 255, 261), (0, 'width', 167, 173), (2, 'height over the posts', 223, 229))]
    return T


def offset(m, c):
    """From the middle of the tire to the face the wheel is bolted on with, between the nuts and the bore"""
    v = m.verts('wheel_fr')
    r = np.hypot(v[:, 0] - c[0], v[:, 2] - c[2])
    return mm(v[(r > .040) & (r < .068), 1].min() - c[1])


def flanges(m, c):
    """Between the two upright faces the tire leans against, a centimeter above its seat"""
    v = m.verts('wheel_fr')
    r, y = np.hypot(v[:, 0] - c[0], v[:, 2] - c[2]), v[:, 1] - c[1]
    k = (r > .194) & (r < .203)
    return mm(y[k & (y > 0)].min() - y[k & (y < 0)].max())


def counts(svc):
    """Fasteners you undo in the viewer against Toyota's own removal steps. part, what, number, and how many of the part's groups of bolts belong to it
    (the rest hold a bracket that comes off along with it)"""
    want = [('head_r head_f', 'Head bolts, each bank', 9), ('cams_r cams_f', 'Camshaft cap bolts, each bank', 20), ('valve_cover_r valve_cover_f', 'Valve cover bolts', 9), ('oil_pump', 'Oil pump bolts', 9),
            ('oil_pan', 'Bolts and nuts of the two oil pans, 17 and 12', 29), ('oil_pickup', 'Oil strainer bolt and nuts', 3), ('water_pump', 'Water pump bolts and nuts', 6), ('timing_cover_i', 'Inner belt cover bolts', 6, 1),
            ('tensioner', 'Two belt tensioner bolts and the pivot bolt of the pulley', 3), ('rod_1 rod_2 rod_3 rod_4 rod_5 rod_6', 'Rod cap bolts', 2), ('main_caps', 'Main bearing cap bolts, 16 from below and 8 from the sides', 24), ('intake_lower', 'Intake manifold bolts and nuts', 11), ('ac_compressor', 'Compressor bolts', 3, 2)]
    for ids, what, n, *g in want:
        got = {sum(x['n'] if 'n' in x else len(x.get('at', x.get('p', []))) for x in svc[i]['fx'][:g[0] if g else None] if x.get('k') in ('hex', 'nut')) for i in ids.split() if i in svc}
        yield ids, what, n, n, 'eng', got.pop() if len(got) == 1 else None, 0, 0


def judge(row):
    ids, what, lo, hi, src, val, tol, dec = row
    many = isinstance(lo, tuple)
    los, his, vs = (lo, hi, val) if many else ((lo,), (hi,), (val,))
    ok = val is not None and all(a - tol <= v <= b + tol for a, b, v in zip(los, his, vs))
    show = lambda t: ' and '.join(f'{x:.{dec}f}' for x in t)
    want = show(los) if los == his else f'{lo:.{dec}f} to {hi:.{dec}f}'
    return dict(ids=ids.split(), what=what, unit='' if ids and (what.startswith('Number') or 'teeth' in what or 'bolt' in what.lower()) else 'mm', want=want, got=None if val is None else show(vs), ok=bool(ok), src=src)


if __name__ == '__main__':
    other = len(sys.argv) > 1
    m = Model(sys.argv[1] if other else HERE / 'cache')
    svc = json.loads((OUT.parent / 'service.json').read_text())
    rows = [judge(r) for r in [*table(m), *(counts(svc['parts'] if 'parts' in svc else svc) if not other else [])]]
    for r in rows:
        print(('ok  ' if r['ok'] else 'OFF ') + f"{r['what']:58s} spec {r['want']:>18s}   model {r['got'] or 'not found'}")
    print(f"{sum(r['ok'] for r in rows)} of {len(rows)} match")
    if not other:
        OUT.write_text(json.dumps({'sources': SRC, 'rows': rows}, ensure_ascii=False, separators=(',', ':')))
