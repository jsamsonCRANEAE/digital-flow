"""The paint line fits: into the measured hall, between its columns, around itself, and to the published numbers. Run: python3 -B tests/test_paint.py"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'blender', 'paintshop')]
import layout as L
D = os.path.join(HERE, '..', 'data', 'factory')
shell, plant = (json.load(open(os.path.join(D, f))) for f in ('shell.json', 'plant.json'))
P, o = L.load()
w, ok, bad = o['way'], 0, 0


def check(name, good, note=''):
    global ok, bad
    ok, bad = ok + bool(good), bad + (not good)
    print(('PASS ' if good else 'FAIL ') + name + (f'  ({note})' if note else ''))


# ---- the sheet
F = [f for s in P['steps'] for f in s['facts']]
check('every fact has a known class', all(f['class'] in P['classes'] for f in F), f'{len(F)} facts')
check('documented and industry facts name a listed source', all(f.get('source') in P['sources'] for f in F if f['class'] in ('documented', 'industry')))
check('every source is used and has an address', {f.get('source') for f in F} >= set(P['sources']) and all(s['url'].startswith('https://') for s in P['sources'].values()), str(set(P['sources']) - {f.get('source') for f in F}))
check('the pace is the one of the plant sheet', any(f"every {P['pace']['seconds_per_body']} seconds" in f['fact'] for f in plant['facts']) and P['pace']['seconds_per_body'] == L.T)

# ---- published numbers against the line as drawn
at = {n: (a, b) for _, n, a, b in w.marks}
h = (at['finish'][1] - at['ed'][0]) / 3600
check('from electrodeposition to cavity wax the body needs no longer than the ten hours that were published, and the sheet says how long', 7 < h <= P['pace']['hours_documented'] and any(f'about {h:.1f} hours' in f['what'] for f in F), f'{h:.2f} h; {w.time / 3600:.2f} h for the whole way')
v = [math.dist(a[1:4], b[1:4]) / (b[0] - a[0]) * 60 for a, b in zip(w.rows, w.rows[1:]) if b[0] > a[0] and a[3] == b[3] and a[1:3] != b[1:3]]
v = [x for x in v if abs(x - L.FAST * 60) > .01]                                            # but for the quick run on and off a lift
check('the conveyors run at 3 to 8 m/min, as in shops of the time', 3 <= min(v) and max(v) <= 8, f'{min(v):.1f} to {max(v):.1f}')
M = {n: (b - a) / 60 for _, n, a, b in w.marks}
check('ovens hold long enough: 28, 20, 30, 30, 30 minutes', M['ed_oven'] >= 28 and M['seal_oven'] >= 20 - .05 and min(M['primer_oven'], M['oven_a'], M['oven_b']) >= 30, ', '.join(f'{M[k]:.0f}' for k in ('ed_oven', 'seal_oven', 'primer_oven', 'oven_a', 'oven_b')))
Z = L.ZONES
base = sum(abs(b - a) for a, b in (Z['base1'], Z['base2'])) / L.WORK
check("a Sienna's base coat takes the published 150 seconds", abs(base - 150) < 1, f'{base:.0f} s')
ed = o['wet']['ed']
top = 1.38                                                                                  # height of the bare body
check('in the bath the body is under, and never touches the tank floor', all(1.0 > ed['low'] - L.HANG > .5 for _ in [0]) and ed['low'] - L.HANG + top < 2.5, f"{ed['low'] - L.HANG:.2f} to {ed['low'] - L.HANG + top:.2f} m above the floor")
check('full three minutes under', abs((ed['flat'][1] - ed['flat'][0]) / L.WET - 180) < .5)

# ---- the measured hall
zone = [s for s in shell['shapes'] if s['zone'] in ('paint2', 'link', 'assembly2')]


def roof(u, v):
    """Height of the roof above a point, highest shape that covers it"""
    best = 0
    for s in zone:
        q, c = s['poly'], False
        for (a, b), (x, y) in zip(q, q[1:] + q[:1]):
            if (b > v) != (y > v) and u < (x - a) * (v - b) / (y - b) + a:
                c = not c
        if c:
            p = s['plane']
            best = max(best, p[0] + p[1] * u + p[2] * v - 279.89)
    return best


def corners(p, half=(2.6, 1.0)):
    a = math.radians(p[3])
    c, s = math.cos(a), math.sin(a)
    return [(p[0] + x * c - y * s, p[1] + x * s + y * c) for x, y in ((half[0], half[1]), (half[0], -half[1]), (-half[0], -half[1]), (-half[0], half[1]))]


low = 99
for i in range(0, int(w.time), 20):
    p = w.pose(i)
    low = min(low, *(roof(*c) - (p[2] + 1.75) for c in corners(p)))
check('the whole way lies under the measured roof', low > 1.2, f'least room above a body {low:.2f} m')
E1 = [round(L.WEST + i * L.BAY, 2) for i in range(8)]
wall = [-301.5, -281.5, -202.5, -184., -163.5]
off = [min(abs(e - x) for e in E1) for x in wall]
check('seven equal bays meet the five long measured walls', max(off) < .75, f'worst {max(off):.2f} m')
ends = [-148.5, -90.5, 106.5, 244.5]
off = [min(abs(L.SOUTH + n * L.LONG - x) for n in range(26)) for x in ends]
check('the bays along the hall meet the four cross walls', max(off) < 1.3, f'worst {max(off):.2f} m')


# ---- nothing touches anything
def apart(a, b):
    """Distance along the best separating line of two rectangles: negative means they overlap"""
    best = -9
    for q in (a, b):
        for i in (0, 1):
            nx, ny = q[i + 1][1] - q[i][1], q[i][0] - q[i + 1][0]
            n = math.hypot(nx, ny)
            A, B = [(x * nx + y * ny) / n for x, y in a], [(x * nx + y * ny) / n for x, y in b]
            best = max(best, min(B) - max(A), min(A) - max(B))
    return best


def side(p, d):
    """The body seen from the side while it dips: along the line and up, nose tilted"""
    a = math.radians(p[4])
    c, s = math.cos(a), math.sin(a)
    return [(p[1] * d + x * c - z * s, p[2] + x * s + z * c) for x, z in ((2.45, 0), (2.45, 1.4), (-2.45, 1.4), (-2.45, 0))]


near, who, pillar, swing = 99, None, 99, 99
n = int(w.time // L.T)
cols = [(u, L.SOUTH + j * L.LONG) for u in E1[1:-1] for j in range(1, 25)]
for beat in range(0, 58, 2):
    pose = [w.pose(k * L.T + beat) for k in range(n)]
    cell = {}
    for k, p in enumerate(pose):
        cell.setdefault((int(p[0] // 12), int(p[1] // 12)), []).append(k)
    for k, p in enumerate(pose):
        a = corners(p)
        for u, x in cols:
            if abs(u - p[0]) < 5 and abs(x - p[1]) < 5:
                pillar = min(pillar, apart(a, [(u - .25, x - .25), (u + .25, x - .25), (u + .25, x + .25), (u - .25, x + .25)]))
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for m in cell.get((int(p[0] // 12) + i, int(p[1] // 12) + j), []):
                    if m > k and abs(pose[m][2] - p[2]) < 2.4 and math.dist(pose[m][:2], p[:2]) < 7:
                        if p[4] or pose[m][4]:
                            swing = min(swing, apart(side(p, 1), side(pose[m], 1)))
                            continue
                        d = apart(a, corners(pose[m]))
                        if d < near:
                            near, who = d, (k, m, beat, [round(x, 1) for x in p], [round(x, 1) for x in pose[m]])
check('no body ever touches another, all through the beat', near > .25, f'nearest {near:.2f} m: {who}')
check('bodies swinging in and out of the baths stay apart', swing > .3, f'nearest {swing:.2f} m')
check('no body ever touches a column', pillar > .5, f'nearest {pillar:.2f} m')

# ---- the clock
st = L.states(P, o)
movers, bodies = L.slots(o, st)
worst = 0
for k in range(len(bodies) - 1):
    a, b = bodies[k], bodies[k + 1]
    end = [a['at'][i] + (movers[a['mover']][i] if i < 2 else 0) for i in range(5)] if 'mover' in a else list(a['track'][-1][1:])
    start = b['at'] if 'mover' in b else list(b['track'][0][1:])
    worst = max(worst, *(abs(x - y) for x, y in zip(end[:3], start[:3])), abs((end[3] - start[3] + 180) % 360 - 180) / 50)
check('after every beat each body stands exactly where the one before it stood', worst < .003, f'{worst * 1000:.1f} mm')
check('each body starts a beat in the coat in which the one before it ended', all(a['looks'][-1][1] == b['looks'][0][1] for a, b in zip(bodies, bodies[1:])))
check('all coats appear, in order', [s for _, s in st] == list(L.SKINS), str(len(st)))
print(f'{ok} passed, {bad} failed')
raise SystemExit(bad > 0)
