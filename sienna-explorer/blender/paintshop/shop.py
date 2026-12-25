"""Everything that stands in Paint 2, placed from the line itself: conveyors, baths, ovens, booths with their robots, lifts, stations, ducts to the stacks that were measured on the roof, pipes, people.

What moves is given as tracks over one beat (58 s), because after every beat the whole shop looks as before: robots as joint angles, lift tables and empty hangers as poses."""
import math
import sys
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import building as H
import layout as L
import machines as M
from geo import ball, cyl, pipe
from kit import Kit, Shape

DECK, AIR, T = L.DECK, H.AIR, L.T
Q = L.BAY / 4


class Busy:
    """Boxes that are taken, so that lamps, pipes and people keep out"""

    def __init__(self):
        self.b = []

    def add(self, u0, u1, v0, v1, z0, z1):
        self.b.append((min(u0, u1), max(u0, u1), min(v0, v1), max(v0, v1), z0, z1))

    def free(self, u, v, z, r=.3):
        return not any(a - r < u < b + r and c - r < v < d + r and e - r < z < f + r for a, b, c, d, e, f in self.b)


def mark(o, name):
    return next((a, b) for k, n, a, b in o['way'].marks if n == name)


def when(o, name, v):
    """The second at which the way passes v inside a marked stretch"""
    a, b = mark(o, name)
    w = o['way']
    t = np.linspace(a, b, 4000)
    p = np.array([w.pose(x)[1] for x in t])
    i = np.nonzero((p[:-1] - v) * (p[1:] - v) <= 0)[0]
    return float(t[i[0]])


def part(o, name, v0, v1):
    """Points of the way between v0 and v1 inside a marked stretch"""
    return M.along(o['way'], when(o, name, v0), when(o, name, v1))


# ---------------------------------------------------------------- conveyors
def back(o):
    """The empty hangers' way home, and the dollies' way along the baths, as ways that end when they are needed"""
    w = o['way']
    a, b = mark(o, 'wet')
    rail = 6.4
    out = {}
    for name, start, end, build in (('hangers', b, a, lambda q, s: q.go(3., s).turn(90, Q, s).turn(90, Q, s).to(v=-129., speed=s).turn(90, Q, s).turn(90, Q, s).to(v=-126., speed=s)),
                                    ('dollies', a, b, lambda q, s: q.go(1., s).turn(-90, Q, s).turn(90, Q, s).to(v=91.5, speed=s).turn(90, Q, s).turn(-90, Q, s).to(v=104., speed=s))):
        v = 104. if name == 'hangers' else -126.
        z = rail - L.HANG if name == 'hangers' else L.SEAT
        q = build(L.Way(L.B6 + Q, v, z, 90), 1.)
        far = q.s[-1]
        want = (end - start) % T
        n = round((far / L.WET - want) / T)
        out[name] = (build(L.Way(L.B6 + Q, v, z, 90), far / (n * T + want)), start % T)
    return out


def tracks_of(way, phase):
    """Slots of one beat for things that follow a way: [[(second, u, v, z, heading, pitch)]]"""
    out, k = [], 0
    while k * T - phase < way.time:
        t0, t1 = k * T - phase, (k + 1) * T - phase
        a, b = max(t0, 0.), min(t1, way.time)
        if b - a > .5:
            keys = [a] + [r[0] for r in way.rows if a < r[0] < b] + [b]
            out.append([[round(t - t0, 3)] + [round(x, 4) for x in way.pose(t)] for t in keys])
        k += 1
    return out


def conveyors(K, o, P, busy):
    w = o['way']

    def floor(s):
        for kind, name, a, b in w.marks:
            if kind == 'dolly':
                s.sweep(M.FLOOR, M.along(w, a, b), caps=False)
        for (_, _, _, a), (_, _, c, _) in zip([m for m in w.marks if m[0] == 'dolly'], [m for m in w.marks if m[0] == 'dolly'][1:]):
            if .5 < c - a < 400:
                s.sweep(M.FLOOR, M.along(w, a, c), caps=False)
        q, _ = back(o)['dollies']
        s.sweep(M.FLOOR, M.along(q, 0, q.time), caps=False)
        c = line_c()
        s.sweep(M.FLOOR, M.along(c, 0, c.time), caps=False)
        for p in M.marks_along(part(o, 'seal', 193.6, 218.4), 1.2):                          # the trestle
            if p[2] > .12:
                for y in (-.45, .45):
                    s.sweep([('m_yellow', y - .05, y + .05, -p[2], -.12)], M.little(p, .10))
        s.sweep([('m_grey', -.50, -.40, -.12, 0), ('m_grey', .40, .50, -.12, 0)], [p for p in part(o, 'seal', 193.6, 218.4) if p[2] > .12])
    K.shape('track', floor)
    K.put('track', 0, 0, 0, 0, 'line')

    def rail(s):
        u = L.B6 + Q
        s.sweep(M.RAIL, [(u, v, M.rail_height(o, P, v) - .12, 90.) for v in np.arange(-129., 107.01, .2)])
        q, _ = back(o)['hangers']
        pts = [(p[0], p[1], p[2] + L.HANG - .12, p[3]) for p in M.along(q, 0, q.time)]
        s.sweep(M.RAIL, [(a, b, c - 0. + 0., h) for a, b, c, h in [(x, y, z + L.SEAT, h) for x, y, z, h in pts]])
        for v in np.arange(-127., 107., 4.9):                                               # hung from the roof steel
            for x, z in ((u, M.rail_height(o, P, v) + .24), (L.B6 - Q, 6.64)):
                s.box('h_steel', x - .04, x + .04, v - .04, v + .04, z, 10.1)
                s.box('h_steel', x - .5, x + .5, v - .06, v + .06, z, z + .10)
    K.shape('rail', rail)
    K.put('rail', 0, 0, 0, 0, 'line')


# ---------------------------------------------------------------- pretreatment and electrodeposition
def circuit(K, busy, lines, taken, u, y, v0, v1, paint, wet):
    """Pumps beside a bath and what they feed. A bath must never stand still, or its solids settle. All pipes pass under the gangway. u: middle of the bath; y: half its width; v0, v1: where its floor is level"""
    side, up, uf = u - y + .10, u - y - 2.0, u - y - 3.6                                      # wall of the tank, the row of pumps, the row of filters
    n = 5 if paint else 4
    V = [v0 + 1.3 + (v1 - v0 - 2.6) * i / (n - 1) for i in range(n)]
    back = lambda p, v: lines.append(('h_pipe_s', .05, p + [(p[-1][0], v, 1.15), (side, v, 1.15)]))
    for i, v in enumerate(V):
        K.put('pump', up, v, 0, 90, 'wet')
        busy.add(up - .4, up + .4, v - .8, v + .8, 0, 1)
        q = v - .33                                                                          # here the pump sends its liquid up
        lines.append(('h_pipe_s', .05, [(side, v - .80, .50), (up, v - .80, .50), (up, v - .80, .36), (up, v - .72, .36)]))
        if i == 1:                                                                           # through the heat exchanger: warms the washing baths, cools the paint
            e = v + 2.3
            K.put('exchanger', up - .17, e, -.08, 90, 'wet')
            busy.add(up - .55, up + .2, e - .8, e + .8, 0, 1.4)
            taken.append((e - 1.3, e + .8))
            lines += [('h_pipe_s', .05, [(up, q, .80), (up, q, 1.04), (up, e - .70, 1.04)]), ('h_pipe_s', .05, [(up, e - .70, .30), (up, e - .92, .30), (up, e - .92, .50), (side, e - .92, .50)]),
                      ('h_pipe_s', .05, [(up - .34, e - .70, 1.04), (up - .34, e - .92, 1.04), (up - .34, e - .92, 3.55), (u - 3.0 - .66, e - .92, 3.55)]),
                      ('h_pipe_s', .05, [(up - .34, e - .70, .30), (up - .34, e - 1.15, .30), (up - .34, e - 1.15, 4.05), (u - 3.0 - .44, e - 1.15, 4.05)])]
        elif not paint and i in (0, 2):                                                      # through a filter
            K.put('vessel', uf, q + .39, 0, 90, 'wet')
            taken.append((q - .6, q + .2))
            lines.append(('h_pipe_s', .05, [(up, q, .80), (up, q, 2.75), (uf + .39, q, 2.75), (uf + .39, q, 2.45)]))
            back([(uf - .39, q, 2.45), (uf - .39, q, 2.75), (uf - .39, q - .62, 2.75)], q - .62)
        elif paint and i == 2:                                                               # to the ultrafilters: paint goes round and back into the bath, the clear liquid on to the paint rinses
            F = [q - 4.4 + 3.1 * k for k in range(4)]
            f, c = uf - .16, uf - .26
            taken.append((q - .2, q + .2))
            lines.append(('h_pipe_s', .05, [(up, q, .80), (up, q, 2.62), (f - .25, q, 2.62)]))
            lines.append(('h_pipe_s', .06, [(f - .25, F[0] - 1.075, 2.62), (f - .25, F[-1] - 1.075, 2.62)]))
            for w in F:
                K.put('ultrafilter', uf, w, 0, 90, 'wet')
                busy.add(uf - .5, uf + .5, w - 1.3, w + 1.3, 0, 2.4)
                lines += [('h_pipe_s', .05, [(f, w - 1.075, 2.30), (f, w - 1.075, 2.62), (f - .25, w - 1.075, 2.62)]), ('h_pipe_s', .05, [(f, w + 1.075, 2.30), (f, w + 1.075, 2.95)]),
                          ('h_pipe_s', .03, [(c, w + .08, 2.30), (c, w + .08, 3.20)])]
            z = F[-1] + 1.7
            taken.append((z - .1, z + .1))
            lines.append(('h_pipe_s', .06, [(f, F[0] + 1.075, 2.95), (f, z, 2.95), (f, z, 1.15), (side, z, 1.15)]))
            for k in ('uf1', 'uf2'):
                w = (wet[k]['start'] + wet[k]['end']) / 2
                lines.append(('h_pipe_s', .03, [(c, F[0] + .08, 3.20), (c, w, 3.20), (u - 4.29, w, 3.20), (u - 4.29, w, 3.0)]))
        else:
            back([(up, q, .80)], q)


def baths(K, o, P, busy):
    u = L.B6 + Q
    lines, taken = [], []
    for q in P['wet']:
        t = o['wet'][q['id']]
        n = q['id']
        if q['how'] == 'dip':
            box = {}
            K.shape('bath_' + n, lambda s: box.update(M.bath(s, t, P, t['low'] - L.HANG, q['water'], anodes=n == 'ed')))
            K.put('bath_' + n, u, t['start'], 0, 90, 'wet', step=n)
            x0, x1, y = box['x0'], box['x1'], box['y']
            busy.add(u - y, u + y, t['start'] + x0, t['start'] + x1, 0, 2.7)

            def walk(s):
                for e in (-1, 1):
                    a, b = sorted((e * (y + .03), e * (y + 1.05)))
                    M.gangway(s, x0 + .3, x1 - .3, a, b, 1.52, rail=e * (y + 1.02))
                r = Shape()
                M.stairs(r, 1.52, .95)
                s.add(r, (x0 + .3, y + .54, 0), 0)
                s.add(r, (x1 - .3, -y - .54, 0), 180)
            K.shape('walk_' + n, walk)
            K.put('walk_' + n, u, t['start'], 0, 90, 'wet')
            busy.add(u - y - 1.1, u + y + 1.1, t['start'] + x0 - 2.3, t['start'] + x1 + 2.3, 0, 2.6)
            circuit(K, busy, lines, taken, u, y, t['start'] + box['flat'][0], t['start'] + box['flat'][1], n == 'ed', o['wet'])
            if n == 'ed':
                K.put('cabinets8', u + y + 2.1, t['start'] + 9., 0, 90, 'wet', step='ed')       # rectifiers, on the east side, away from the water
                busy.add(u + y + 1.7, u + y + 2.5, t['start'] + 9, t['start'] + 15.5, 0, 2.2)
        elif q['how'] == 'spray':
            long = round(t['end'] - t['start'] + 1.4, 2)
            K.shape(f"shower_{q['water']}_{long}", M.shower, long, q['water'])
            K.put(f"shower_{q['water']}_{long}", u, t['start'] - .7, 0, 90, 'wet', step=n)
            busy.add(u - 1.8, u + 1.8, t['start'] - .7, t['start'] + long - .7, 0, 6.3)
            v = (t['start'] + t['end']) / 2                                                   # out of the tank, through pump and filter, up and back to the spray pipes
            K.put('pump', u - 2.6, v - .06, 0, 90, 'wet')
            K.put('vessel', u - 3.9, v, 0, 90, 'wet')
            taken.append((v - 1., v + .6))
            lines += [('h_pipe_s', .05, [(u - 1.80, v - .80, .36), (u - 2.6, v - .80, .36), (u - 2.6, v - .74, .36)]),
                      ('h_pipe_s', .04, [(u - 2.6, v - .39, .80), (u - 2.6, v - .39, 2.75), (u - 3.51, v - .39, 2.75), (u - 3.51, v - .39, 2.45)]),
                      ('h_pipe_s', .04, [(u - 4.29, v - .39, 2.45), (u - 4.29, v - .39, 3.0), (u - 4.29, v, 3.0), (u - 1.75, v, 3.0)])]

    def pipes(s):
        x = u - 3.0
        for i, (m, z) in enumerate((('h_pipe_w', 3.55), ('h_pipe_a', 3.80), ('h_pipe_s', 4.05), ('h_pipe_s', 3.55))):
            y = x - .22 * (i // 1)
            s.smooth(m, cyl((y, -112, z), (y, 66, z), .075, n=14))
        for v in np.arange(-110, 66, 4.9):                                                    # a post moves aside where a machine or a pipe stands in its way
            v = next(v + d for d in sorted(np.arange(-2.4, 2.41, .1), key=abs) if all(not a - .12 < v + d < b + .12 for a, b in taken))
            s.box('h_steel', x - .9, x + .2, v - .04, v + .04, 3.36, 3.44).box('h_steel', x - .9, x - .82, v - .04, v + .04, 0, 3.44)
        for m, r, p in lines:
            s.smooth(m, *[cyl(a, b, r, n=12) for a, b in zip(p, p[1:])], *[ball(q, r * 1.04, n=12) for q in p[1:-1]])
    K.shape('wet_pipes', pipes)
    K.put('wet_pipes', 0, 0, 0, 0, 'wet')


# ---------------------------------------------------------------- ovens
def line_c():
    """The third topcoat line, for Camry bodies: no Sienna goes through it, so it stands empty here"""
    w = L.Way(L.B5, -79.8, DECK + L.SEAT, 90)
    w.to(v=28.)
    return L.hump(w).to(v=212., speed=L.SLOW)


def ovens(K, o, busy):
    c = line_c()
    tc = next(t for t in np.linspace(0, c.time, 6000) if c.pose(t)[1] >= 28.)
    w = o['way']
    span = {n: mark(o, n) for n in ('ed_oven', 'seal_oven', 'primer_oven', 'oven_a', 'oven_b')}
    span['ed_oven'] = (when(o, 'ed_oven', 126.), span['ed_oven'][1])                          # ovens begin behind the lift, or end before the next booth
    span['seal_oven'] = (span['seal_oven'][0], when(o, 'seal_oven', 104.))
    span['primer_oven'] = (when(o, 'primer_oven', -62.), span['primer_oven'][1])
    for n, pts in [(n, M.along(w, *s)) for n, s in span.items()] + [('oven_c', M.along(c, tc, c.time))]:
        u0 = pts[0][:3]
        rel = [(p[0] - u0[0], p[1] - u0[1], p[2], p[3]) for p in pts]
        K.shape(n, M.oven, rel, DECK)
        K.put(n, u0[0], u0[1], 0, 0, 'ovens', step=n)
        for p, q in zip(pts, pts[1:]):
            busy.add(min(p[0], q[0]) - 1.5, max(p[0], q[0]) + 1.5, p[1], q[1], DECK if p[2] < DECK + .1 else p[2], p[2] + 3.0)
        for p in M.marks_along(pts, 27.):                                                    # burners: on the oven's back, or on the floor above it where the oven climbs
            if 90 % 180 != p[3] % 180 or (34 < p[1] < 104 and p[0] > -281):
                continue
            K.put('burner', p[0], p[1], p[2] + 2.98, p[3], 'ovens')
            busy.add(p[0] - 1.2, p[0] + 1.2, p[1] - 2.5, p[1] + 1.5, p[2] + 2.9, p[2] + 4.7)
    for u in (L.B3, L.B4, L.B5):
        for v in (48., 80.):
            K.put('burner', u + 1.5, v, AIR, 90, 'ovens')


# ---------------------------------------------------------------- booths and robots
def reach(at, face, tip, aim):
    """Joint angles that bring the tool's tip to a point. at: foot; face: heading of the foot; tip, aim (heading, pitch) of the tool. Returns turn, shoulder, elbow, and the tool's own heading and pitch"""
    A = M.ARMS
    h, p = math.radians(aim[0]), math.radians(aim[1])
    d = (math.cos(h) * math.cos(p), math.sin(h) * math.cos(p), math.sin(p))
    w = [a - A['tool'] * b for a, b in zip(tip, d)]
    x, y, z = w[0] - at[0], w[1] - at[1], w[2] - at[2] - A['z']
    r = math.hypot(x, y)
    g = math.hypot(r, z)
    a, b = A['upper'], A['fore']
    if not abs(a - b) + .02 < g < a + b - .02:
        raise ValueError(f'out of reach: {g:.2f} m from the shoulder')
    turn = face + (math.degrees(math.atan2(y, x)) - face + 180) % 360 - 180                   # never the long way round, through the glass
    s = math.atan2(z, r) + math.acos((a * a + g * g - b * b) / (2 * a * g))                 # elbow up
    ex, ez = a * math.cos(s), a * math.sin(s)
    f = math.atan2(z - ez, r - ex)
    return [turn, math.degrees(s), math.degrees(f), aim[0], aim[1]]


def joints(at, ang):
    """Where a robot's pieces are: shoulder, elbow, wrist, tip"""
    A = M.ARMS
    t, s, f, h, p = map(math.radians, ang)
    S = (at[0], at[1], at[2] + A['z'])
    E = (S[0] + A['upper'] * math.cos(s) * math.cos(t), S[1] + A['upper'] * math.cos(s) * math.sin(t), S[2] + A['upper'] * math.sin(s))
    W = (E[0] + A['fore'] * math.cos(f) * math.cos(t), E[1] + A['fore'] * math.cos(f) * math.sin(t), E[2] + A['fore'] * math.sin(f))
    X = (W[0] + A['tool'] * math.cos(p) * math.cos(h), W[1] + A['tool'] * math.cos(p) * math.sin(h), W[2] + A['tool'] * math.sin(p))
    return S, E, W, X


def body_side(x):
    """Half width of the body and its height above the seat at x metres behind its middle: enough to guide a spray gun"""
    return .93


def robot(K, u, v, z, out, along, kind, water, on, hits):
    """One robot beside the line. out: -1 west or 1 east of the line; along: 1 if bodies go north, -1 south. kind: side, roof or under. on: False for a robot that has nothing to do on this body.
    hits: seconds of the beat at which a body's middle passes this robot"""
    foot = .80 if kind == 'roof' else 0.
    at = (u + out * 1.86, v, z + foot)
    face = 180. if out > 0 else 0.
    keys = []
    n = 16
    rest = reach(at, face, (at[0] - out * .42, v + along * 1.15, z + foot + 1.2), (face, -50.))
    if not on:
        return dict(at=[round(x, 3) for x in at], kind=kind, tool='bell' if water != 'seal' else 'nozzle', keys=[[0.] + [round(x, 2) for x in rest]], spray=None)
    span = 4.6 / L.WORK                                                                     # a body needs 43 s to go by
    lead = .9 if kind != 'roof' else .4                                                     # the gun works this far down the line from the foot, so that the elbow stays clear of the body
    t0 = (hits + lead / L.WORK - span / 2) % T
    for i in range(n + 1):
        t = t0 + span * i / n
        up = i % 2
        w = v + along * (lead + .15 * math.sin(i * 1.7))
        if kind == 'side':
            tip, aim = (u + out * (1.10 if up else 1.20), w, z + (1.32 if up else .80)), (face, 4. if up else -4.)
        elif kind == 'low':
            tip, aim = (u + out * 1.20, w, z + (.98 if up else .74)), (face, 0.)
        elif kind == 'roof':
            tip, aim = (u + out * (.28 if up else .92), w, z + (2.42 if up else 2.16)), (face, -84. if up else -62.)
        else:
            tip, aim = (u + out * (.90 if up else 1.02), w, z + (1.36 if up else 1.22)), (face, 44. if up else 30.)
        keys.append([round(t, 2)] + [round(x, 2) for x in reach(at, face, tip, aim)])
    keys.append([round(t0 + span + 3., 2)] + [round(x, 2) for x in rest])
    keys.append([round(t0 + T - 3., 2)] + [round(x, 2) for x in rest])
    keys.append([round(t0 + T, 2)] + keys[0][1:])                                           # and reaches out for the next body
    return dict(at=[round(x, 3) for x in at], kind=kind, tool='bell' if water != 'seal' else 'nozzle', keys=keys, spray=None if water == 'seal' else [round(t0, 2), round(t0 + span, 2), water])


def phase_at(o, name, v):
    return when(o, name, v) % T


def booths(K, o, busy):
    bots = []
    for n, u, v, long, h, cuts in H.booths():
        d = 1 if h > 0 else -1
        K.shape(f'booth_{long}_{cuts[1]}', M.booth, long, cuts)
        K.put(f'booth_{long}_{cuts[1]}', u, v, DECK, h, 'booths', step=n)
        busy.add(u - 2.85, u + 2.85, v, v + d * long, DECK - .2, DECK + 5.3)
        busy.add(u - 3.2, u + 3.2, v, v + d * long, 0, DECK)
        K.put('ahu', u + 1.7, v + d * long / 2, AIR, h, 'air')
        busy.add(u - 1, u + 4.4, v + d * long / 2 - 7, v + d * long / 2 + 7, AIR, AIR + 3.7)
        K.shape('drop', lambda s: s.box('h_duct', -1.1, 1.1, -.8, .8, 0, AIR - DECK - 5.2))
        for k in (-.28, .28):
            K.put('drop', u + 1.2, v + d * long / 2 + k * long * .5, DECK + 5.2, 90, 'air')
        for y in (-1, 1):                                                                    # a passage with a handrail outside the glass
            pass
    Z = L.ZONES
    mid = lambda z: (Z[z][0] + Z[z][1]) / 2
    for line, u, zones, name, water in (('a', L.B3, ('base1', 'base2'), 'line_a', 'w_tan'), ('b', L.B4, ('base1', 'base2'), 'line_b', 'w_red'), ('a', L.B3, ('clear1', 'clear2'), 'line_a', 'w_lac'), ('b', L.B4, ('clear1', 'clear2'), 'line_b', 'w_lac'),
                                        ('c', L.B5, ('base1', 'base2', 'clear1', 'clear2'), None, 'w_lac')):
        for z in zones:
            for dv, kind in ((-2.3, 'side'), (2.3, 'roof')):
                for e in (-1, 1):
                    v = mid(z) + dv
                    k = 'low' if kind == 'side' and line == 'a' else kind
                    bots.append(robot(K, u, v, DECK, e, 1, k, water, name is not None and not (line == 'a' and kind == 'roof'), phase_at(o, name, v) if name else 0.))
    for dv, kind in ((-3., 'side'), (1.4, 'roof')):
        for e in (-1, 1):
            v = mid('primer_out') - dv
            bots.append(robot(K, L.B2, v, DECK, e, -1, kind, 'w_lac', True, phase_at(o, 'primer', v)))
    for e in (-1, 1):
        v = mid('primer_stone')
        bots.append(robot(K, L.B2, v, DECK, e, -1, 'low', 'w_lac', True, phase_at(o, 'primer', v)))
    u = L.B5 - Q
    for v, kind in ((141., 'side'), (145.5, 'roof'), (150., 'side')):
        for e in (-1, 1):
            bots.append(robot(K, u, v, 0., e, 1, kind, 'seal', True, phase_at(o, 'seal', v)))
    for v in (203.5, 208.5):                                                                 # underbody coating from below: the line runs over a trestle here
        for e in (-1, 1):
            bots.append(robot(K, u, v, 0., e, 1, 'under', 'w_lac', True, phase_at(o, 'seal', v)))
    # air knives where each booth begins, and a man door on each side
    for u, v, h in ((L.B2, 85.5, -90), (L.B3, -71., 90), (L.B4, -71., 90), (L.B5, -71., 90)):
        K.put('air_knife', u, v, DECK, h, 'booths')
    # tunnels between base and clear, and into the oven
    c = line_c()
    for n, pts in (('a1', part(o, 'line_a', -37.9, -8.1)), ('a2', part(o, 'line_a', 16.1, 27.9)), ('b1', part(o, 'line_b', -37.9, -8.1)), ('b2', part(o, 'line_b', 15.1, 27.9)), ('p1', part(o, 'primer', 31.9, -62.)),
                   ('c1', [(L.B5, v, DECK, 90.) for v in (-37.9, -23., -8.1)]), ('c2', [(L.B5, v, DECK, 90.) for v in (16.1, 22., 27.9)])):
        r = [(p[0] - pts[0][0], p[1] - pts[0][1], p[2], p[3]) for p in pts]
        K.shape('tunnel_' + n, M.tunnel, r, DECK)
        K.put('tunnel_' + n, pts[0][0], pts[0][1], 0, 0, 'booths')
        for p, q in zip(pts, pts[1:]):
            busy.add(min(p[0], q[0]) - 1.55, max(p[0], q[0]) + 1.55, p[1], q[1], DECK, DECK + 3.)
    for r in bots:
        K.put('bot_foot', *r['at'][:2], r['at'][2], 0, 'robots')
        if r['kind'] == 'roof':
            K.put('pedestal', *r['at'][:2], r['at'][2] - .8, 0, 'robots')
    return bots


# ---------------------------------------------------------------- lifts
def lifts(K, o, busy):
    out = []
    w = o['way']
    for u, v, h, a, b in H.lifts(o):
        half = H.side(o, u, v)
        up = b > 5
        R = [r for r in w.rows if r[1] == u and r[2] == v]
        R = [r for r in R if min(abs(r[0] - R[0][0]), 1e9) < 60]
        if up:
            K.shape(f'lift_{half}', M.lift_frame, DECK, half)
            K.put(f'lift_{half}', u, v, 0, 90, 'lifts')
            busy.add(u - half - .4, u + half + .4, v - 3.3, v + 3.3, 0, DECK + 4.3)
        K.shape(f'table_{half}', M.lift_table, half)
        t0, t1 = R[0][0], R[-1][0]
        z0, z1 = R[0][3] - L.SEAT, R[-1][3] - L.SEAT
        s = t0 % T
        clear = 14. if up else 9.
        keys = [[0., z0]] + [[r[0] - t0, r[3] - L.SEAT] for r in R] + [[t1 - t0 + clear, z1]]
        n = 10
        back_ = min(16., T - 14. - (t1 - t0 + clear))
        for i in range(1, n + 1):
            keys.append([t1 - t0 + clear + back_ * i / n, z1 + (z0 - z1) * L.ease(i / n)])
        spin = [[r[0] - t0, r[4] - R[0][4]] for r in R]
        low = 0. if up else -.0
        out.append(dict(shape=f'table_{half}', at=[round(u, 3), round(v, 3)], heading=90., keys=[[round(s + t, 2), round(max(z, low), 4)] for t, z in keys], spin=[[round(s + t, 2), round(x, 3)] for t, x in spin] if half > 2 else None))
    return out


# ---------------------------------------------------------------- stations where people work
def stations(K, o, busy):
    Z = L.ZONES
    P = []

    def row(u, v0, v1, gap, poses, suit, z=0., off=1.55, tools=('cart',), name='', hood=False):
        lo, hi = sorted((v0, v1))
        n = max(1, int((hi - lo) / gap))
        for i in range(n):
            v = lo + (hi - lo) * (i + .5) / n
            for j, e in enumerate((-1, 1)):
                pose = poses[(i + j) % len(poses)]
                w = v + (.8 if e > 0 else -.8)
                r = off + (.14 if pose == 'low' else .06 if pose == 'reach' else 0.)
                P.append(dict(shape=K.shape(f'person_{pose}_{suit}_{int(hood)}', M.person, pose, suit, hood), at=[round(u + e * r, 3), round(w, 3), z], heading=180. if e > 0 else 0., phase=round((i * 13 + j * 29) % T, 1), at_work=name))
                if i % 2 == j:
                    K.put(tools[(i // 2) % len(tools)], u + e * (off + 1.05), v + e * .2, z, 90, 'stations')
    u7, u6, u5, u5b, u1 = L.B7 - Q, L.B6 + Q, L.B5 + Q, L.B5 - Q, L.B1 + Q
    row(L.B6 - Q, *Z['sand_ed'], 6.4, ('reach', 'low', 'high'), 'm_grey', tools=('cart', 'bench'), name='ed_sand')
    row(u5, *Z['metal'], 9.0, ('reach', 'low'), 'm_grey', tools=('bench', 'cart'), name='ed_sand')
    row(u5b, *Z['hand'], 6.2, ('reach', 'low', 'reach'), 'm_white', tools=('drum_pump', 'cart'), name='seal')
    row(L.B2, 80., 75., 5., ('reach',), 'm_white', DECK, tools=('cart',), name='primer', hood=True)
    row(u1, *Z['sand'], 6.0, ('low', 'reach', 'high'), 'm_blue', tools=('cart',), name='wet_sand')
    row(-246.57, 190., 155., 6.4, ('reach', 'low'), 'm_white', tools=('film_rack', 'cart'), name='mask')
    row(u6, 188., 146., 6.4, ('high', 'reach', 'low'), 'm_white', tools=('cart', 'bench'), name='inspect')
    row(u7, 170., 192., 7., ('reach', 'low'), 'm_white', tools=('small_oven', 'cart'), name='inspect')
    row(u7, 206., 218., 6., ('low',), 'm_white', tools=('cart',), name='finish', hood=True)
    row(u7, 229., 239., 6., ('high',), 'm_white', tools=('cart',), name='finish')
    row(u7, 252., 274., 7., ('low', 'reach'), 'm_white', tools=('drum_pump',), name='finish')
    for u, a, b, gap, dense in ((u6, 219., 197., 1.8, True), (u7, 143., 161., 1.8, True), (L.B6 - Q, 141., 222., 4.05, False), (u6, 189., 143., 4.6, False), (u1, 95., 41., 4.5, False), (u5b, 157., 190., 4.7, False)):
        lo, hi = sorted((a, b))
        n = round((hi - lo) / gap)
        for i in range(n + 1):
            v = lo + (hi - lo) * i / n
            K.put('arch_dense' if dense else 'arch', u, v, 0, 90, 'stations')
            busy.add(u - 2.2, u + 2.2, v - .15, v + .15, 0, 2.9)
    K.put('moon_roof', u7 + 3.4, 234., 0, 180, 'stations')

    # the old sanding machine and the shower: still there in 2002, switched off
    def gate(s, m, long):
        for x in np.arange(0, long + .1, 2.4):
            for e in (-1, 1):
                s.box(m, x - .12, x + .12, *sorted((e * 1.65, e * 1.9)), 0, 2.9)
                s.solid('m_cloth', cyl((x, e * 1.45, .75), (x, e * 1.45, 1.75), .16, n=24)).box('m_grey', x - .05, x + .05, *sorted((e * 1.45, e * 1.7)), 1.8, 1.9)
            s.box(m, x - .12, x + .12, -1.9, 1.9, 2.9, 3.15)
        s.box(m, 0, long, -1.9, -1.8, 2.9, 3.15).box(m, 0, long, 1.8, 1.9, 2.9, 3.15).box('m_dark', long / 2 - .4, long / 2 + .4, -1.98, -1.9, 1.2, 1.7)
    K.shape('old_sander', gate, 'm_green', 12.)
    K.put('old_sander', u1, 34., 0, -90, 'stations', step='wet_sand')

    def dry(s):
        s.box('m_stain', 0, 12., -1.85, -1.79, 0, 2.6).box('m_stain', 0, 12., 1.79, 1.85, 0, 2.6).box('m_stain', 0, 12., -1.85, 1.85, 2.6, 2.66)
        for i in range(9):
            x = .8 + i * 1.3
            s.solid('m_steel', pipe([(x, -1.6, .5), (x, -1.6, 2.2), (x, 0, 2.4), (x, 1.6, 2.2), (x, 1.6, .5)], .03, n=10, sub=4))
    K.shape('old_shower', dry)
    K.put('old_shower', u1, 18., 0, -90, 'stations', step='wet_sand')
    busy.add(u1 - 2, u1 + 2, 5, 35, 0, 3.2)

    # light walls of the masking, blackout and wax booths: glass, open at both ends
    def cabin(s, long):
        for e in (-1, 1):
            E = lambda a, b: tuple(sorted((e * a, e * b)))
            s.box('m_white', 0, long, *E(3.3, 3.36), 0, .9).box('g_glass', 0, long, *E(3.32, 3.335), .9, 2.4).box('m_white', 0, long, *E(3.3, 3.36), 2.4, 3.2)
            for i in range(int(long / 2.4) + 1):
                x = min(long - .04, max(.04, i * 2.4))
                s.box('m_stain', x - .04, x + .04, *E(3.28, 3.38), 0, 3.2)
            for i in range(int(long / 2.4)):
                x = i * 2.4 + 1.2
                s.box('l_tube', x - 1.05, x + 1.05, *E(1.9, 1.93), 3.10, 3.13).box('m_white', x - 1.1, x + 1.1, *E(1.8, 2.03), 3.13, 3.2)
        s.box('m_white', 0, long, -3.36, 3.36, 3.2, 3.26)
    for n, u, v, long in (('mask', -246.57, 148., 48.), ('black', u7, 203., 18.), ('wax', u7, 247., 30.)):
        K.shape(f'cabin_{long}', cabin, long)
        K.put(f'cabin_{long}', u, v, 0, 90, 'stations', step=n)
        busy.add(u - 3.4, u + 3.4, v, v + long, 0, 3.4)
    # boards above the hand lines
    for u, v in ((L.B6 - Q, 180.), (u5b, 175.), (u1, 70.), (u6, 165.), (u5, 180.)):
        K.put('andon', u, v, 3.15, 90, 'stations')
        busy.add(u - 1.7, u + 1.7, v - .2, v + .2, 3.1, 5.4)
    return P


# ---------------------------------------------------------------- side rooms, ducts and pipes
def rooms(K, o, busy):
    # paint mix room in the annex on the west side: tanks in pairs, one in use and one being filled
    for i in range(9):
        for j, u in enumerate((-314.5, -311.3, -307.9)):
            K.shape(f'kettle_{(i + j) % 4}', M.kettle, 'm_stain', ('m_blue', 'm_red', 'm_yellow', 'm_green')[(i + j) % 4])
            K.put(f'kettle_{(i + j) % 4}', u, 16. + i * 7.4, 0, 90 * (j % 2), 'rooms', step='mix')
    for i in range(6):
        K.put('pump', -303.6, 18 + i * 9., 0, 90, 'rooms')
        K.put('drum', -316.4, 14 + i * 3.1, 0, 0, 'rooms')
        K.put('drum', -315.7, 14.2 + i * 3.1, 0, 0, 'rooms')
    for i in range(3):
        K.put('shelf', -305.5, 86 + i * 3.4, 0, 90, 'rooms')

    def ring(s):
        """Ring lines of the colours, up the wall and over to the booths"""
        for i, m in enumerate(('h_pipe_s', 'h_pipe_s', 'h_pipe_s', 'h_pipe_s', 'h_pipe_a', 'h_pipe_w')):
            z, y = 5.05 + .11 * (i % 2), 96. + i * .16
            s.smooth(m, cyl((-309. - i * .2, 14., z - .7), (-309. - i * .2, y, z - .7), .03, n=10), cyl((-309. - i * .2, y, z - .7), (-309. - i * .2, y, z), .03, n=10), cyl((-309. - i * .2, y, z), (-206.5, y, z), .03, n=10))
    K.shape('ring', ring)
    K.put('ring', 0, 0, 0, 0, 'pipes')
    # exhaust: from the box beside every scrubber up through both floors to the stacks measured on the roof
    S = H.stacks()

    def ducts(s):
        for u, v, h in S:
            c = min((L.B2, L.B3, L.B4, L.B5), key=lambda b: abs(b - u) if any(q[1] == b and min(q[2], q[2] + (q[3] if q[4] > 0 else -q[3])) - 6 < v < max(q[2], q[2] + (q[3] if q[4] > 0 else -q[3])) + 6 for q in H.booths()) else 99)
            near = [q for q in H.booths() if q[1] == c and min(q[2], q[2] + (q[3] if q[4] > 0 else -q[3])) - 1 < v < max(q[2], q[2] + (q[3] if q[4] > 0 else -q[3])) + 1]
            r = .62
            if near and 3.6 < abs(u - c) < 9:
                e = 1 if u > c else -1
                s.smooth('h_duct', cyl((u, v, 2.9), (u, v, AIR + 1.0), r, n=28), cyl((c + e * 2.6, v, 3.5), (u, v, 3.5), r, n=28))
            s.smooth('h_duct', cyl((u, v, AIR + 1.0), (u, v, 20.4), r, n=28), cyl((u, v, 20.4), (u, v, 20.6 + h), r * .9, n=28))
            for z in np.arange(AIR + 1.5, 20, 2.4):
                s.smooth('h_duct', cyl((u, v, z), (u, v, z + .06), r + .05, n=28))
    K.shape('ducts', ducts)
    K.put('ducts', 0, 0, 0, 0, 'pipes')
    for u, v, h in S:
        busy.add(u - .8, u + .8, v - .8, v + .8, 0, 21)
    # sprinklers: one red main along every bay line, a branch every 4.9 m, under each floor and roof
    shafts = [(u - 3.2, u + 3.2, v - 3.4, v + 3.4) for u, v, h, a, b in H.lifts(o) if b > 5]

    def fire(s):
        for z, D in ((DECK - .95, H.DECKS[:2]), (9.35, [(-301., -282., -148, 107.), (-301., -164., 107., 244.), (-282., -203., -148., -93.), (-202., -164., -148., 107.)]), (AIR - 1.0, [(-281., -203., -92., 106.)])):
            for a, b, c, d in D:
                for u in H.LINES:
                    if a - .5 < u < b:
                        s.smooth('h_pipe_f', cyl((u + .35, c + .3, z), (u + .35, d - .3, z), .055, n=12))
                n = round((d - c) / 4.9)
                for i in range(n):
                    v = c + (d - c) * (i + .5) / n
                    for x0, x1, *_ in H.cut((a + .3, b - .3, v - .018, v + .018), shafts):
                        s.box('h_pipe_f', x0, x1, v - .018, v + .018, z + .07, z + .106)
    K.shape('sprinklers', fire)
    K.put('sprinklers', 0, 0, 0, 0, 'pipes')

    def trays(s):
        """Cable trays and the air mains beside the walkways"""
        for u, a, b, z in ((-264.6 + 1.5, -140, 235, 4.0), (-225.6, 107, 235, 4.0), (-201.6, -140, 107, 4.0), (-292.4 + 1.6, -140, 235, 4.0), (-173.2, -140, 240, 4.0)):
            s.box('h_duct', u - .30, u + .30, a, b, z, z + .01).box('h_duct', u - .30, u - .29, a, b, z, z + .10).box('h_duct', u + .29, u + .30, a, b, z, z + .10)
            for i, x in enumerate((-.22, -.14, -.05, .06, .15, .23)):
                s.box(('m_dark', 'm_grey')[i % 2], u + x - .03, u + x + .03, a, b, z + .01, z + .05)
            s.smooth('h_pipe_a', cyl((u + .5, a, z + .1), (u + .5, b, z + .1), .05, n=12))
            for v in np.arange(a + 2, b, 4.9):
                s.box('h_steel', u - .4, u + .6, v - .03, v + .03, z - .05, z)
    K.shape('trays', trays)
    K.put('trays', 0, 0, 0, 0, 'pipes')
    # cabinets, stores, fork trucks
    for v in (-60., -30., 150., 180., 210.):                                                  # doors to the hall
        K.put('cabinets8', -300.4, v - 6.4, 0, 90, 'rooms')
    for u, v in ((-226.8, -96.), (-226.8, -101.), (-222., -96.), (-222., -101.), (-217., -96.), (-217., -101.)):
        K.put('shelf', u, v, 0, 0, 'rooms')
        K.put('shelf', u, v + .75, 0, 180, 'rooms')
    for u, v, h in ((-229.5, -118., 20), (-212., -128., 200)):
        K.put('forklift', u, v, 0, h, 'rooms')
    for i in range(10):
        K.put('pallet', -222. + (i % 5) * 1.7, -120. - (i // 5) * 1.8, 0, 0, 'rooms')
        if i % 3:
            for x, y in ((-.3, -.3), (.3, -.3), (.3, .3), (-.3, .3)):
                K.put('drum', -222. + (i % 5) * 1.7 + x, -120. - (i // 5) * 1.8 + y, .125, 0, 'rooms')


def lamps(K, busy):
    P, _ = H.lamps()
    way = []
    out, light = [], {}
    for n, u, v, z in P:
        if not busy.free(u, v, z, .5) or not busy.free(u, v + 1., z, .4) or not busy.free(u, v - 1., z, .4):
            continue
        K.put(n, u, v, z, 90, 'lamps')
        i, j = round((u - L.WEST) / (L.BAY / 6)), int((v - L.SOUTH) // L.LONG)
        light.setdefault((i, j, round(z, 1), n), []).append((u, v, z))
    for (i, j, z, n), q in light.items():                                                   # one light source for every row of lamps in a bay
        v = [x[1] for x in q]
        out.append([round(q[0][0], 2), round((min(v) + max(v)) / 2, 2), round(z - .06, 2), .5, round(max(v) - min(v) + 2.4, 2), len(q) * (4 * TUBE if n == 'lamp' else 22000), -90., 0.])
    return out + near_lamps(K)


TUBE = 2800.                                                                                 # light of one tube of 1.2 m, in lumens


def near_lamps(K):
    """The lamps close to the bodies: behind the slanting glass of the booths, on the light arches, under the roofs of the cabins. One light source for every stretch of up to 13 m, as large as the
    field of tubes and as bright as all of them. [(u, v, z, wide, long, lumens, how far it looks down in degrees, to which side)]"""
    out = []

    def stretch(u, v0, v1, z, wide, lumens, pitch, side):
        n = math.ceil(abs(v1 - v0) / 13.)
        for i in range(n):
            out.append([round(u, 2), round(v0 + (v1 - v0) * (i + .5) / n, 2), round(z, 2), wide, round(abs(v1 - v0) / n, 2), round(lumens / n), pitch, side])
    for n, u, v, long, h, cuts in H.booths():
        for e in (-1, 1):                                                                    # just inside the glass, square to it
            stretch(u + e * 2.16, v, v + (1 if h > 0 else -1) * long, DECK + 2.79, .7, 3 * long / 1.2 * TUBE, -39.8, 180. if e > 0 else 0.)
    runs = {}
    for r in K.rows:
        if r['shape'] in ('arch', 'arch_dense'):
            runs.setdefault((r['shape'], round(r['at'][0], 2)), []).append(r['at'][1])
        if r['shape'].startswith('cabin_'):
            u, v, long = r['at'][0], r['at'][1], float(r['shape'].split('_')[1])
            for e in (-1, 1):
                stretch(u + e * 1.915, v, v + long, 3.08, .1, long / 1.2 * TUBE, -90., 0.)
    for (n, u), V in runs.items():
        V.sort()
        part = [[V[0]]]
        for a, b in zip(V, V[1:]):
            part.append([b]) if b - a > 5. else part[-1].append(b)
        for q in part:
            tubes = len(q) * (2 if n == 'arch_dense' else 1)
            for e in (-1, 1):
                stretch(u + e * 1.94, q[0] - .4, q[-1] + .4, 1.45, 1.7, tubes * 1.7 / 1.2 * TUBE, 0., 180. if e > 0 else 0.)
            stretch(u, q[0] - .4, q[-1] + .4, 2.64, 3.1, tubes * 2.8 / 1.2 * TUBE, -90., 0.)
    return out


def small(K):
    for n, f, a in (('dolly', M.dolly, ()), ('hanger', M.hanger, ()), ('pump', M.pump, ()), ('vessel', M.vessel, ()), ('exchanger', M.exchanger, ()), ('cabinets8', M.cabinets, (8,)), ('ultrafilter', M.ultrafilter, ()), ('burner', M.burner, ()), ('air_knife', M.air_knife, ()),
                    ('ahu', M.ahu, ()), ('bot_foot', M.bot_foot, ()), ('pedestal', M.pedestal, ()), ('bot_turn', M.bot_turn, ()), ('bot_upper', M.bot_upper, ()), ('bot_fore', M.bot_fore, ()), ('bot_bell', M.bot_bell, ()), ('bot_nozzle', M.bot_nozzle, ()), ('arch', M.light_arch, ()), ('arch_dense', M.light_arch, (True,)),
                    ('cart', M.cart, ()), ('bench', M.bench, ()), ('film_rack', M.film_rack, ()), ('drum', M.drum, ()), ('drum_pump', M.drum_pump, ()), ('pallet', M.pallet, ()), ('forklift', M.forklift, ()), ('andon', M.andon, ()), ('shelf', M.shelf, ()), ('moon_roof', M.moon_roof, ()),
                    ('small_oven', M.small_oven, ()), ('lamp', M.lamp_strip, ()), ('highbay', H.highbay, ())):
        K.shape(n, f, *a)
    for w in ('w_tan', 'w_red', 'w_lac'):
        K.shape('spray_' + w, M.spray, w)


def everything():
    """(process, line, kit, what moves)"""
    P, o = L.load()
    K, busy = Kit(), Busy()
    small(K)
    H.build(K, o)
    conveyors(K, o, P, busy)
    baths(K, o, P, busy)
    ovens(K, o, busy)
    move = dict(robots=booths(K, o, busy), tables=lifts(K, o, busy), people=stations(K, o, busy))
    rooms(K, o, busy)
    move['lights'] = lamps(K, busy)
    for n, (way, phase) in back(o).items():
        move[n] = tracks_of(way, phase)
    return P, o, K, move


if __name__ == '__main__':
    import time
    t = time.time()
    P, o, K, move = everything()
    n, all_ = K.count()
    print(round(time.time() - t, 1), 's', len(K.shapes), 'shapes', len(K.rows), 'places', sum(n.values()), 'triangles in store,', all_, 'on show')
    print({k: len(v) for k, v in move.items()})
    print(sorted(n.items(), key=lambda x: -x[1])[:14])
