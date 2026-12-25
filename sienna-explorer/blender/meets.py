"""Do the parts of the van still meet the engine from the bench? Stops build.sh when one of them is off.

The engine's shape comes from blender/lab, the parts bolted or plugged to it are drawn in gearbox.py, chassis.py and bay.py. Most of these take their places from the bench (engine_van.py: port, socket,
outlet), some repeat a number of it. When the bench changes a piece, this finds what no longer fits:
  TOUCH  two parts that lie against each other: no gap over 1 mm, and no more than LIMIT mm3 inside each other; for plugs, lines and brackets less, FINE
  BOLTS  a bolt of one part that goes into the other: a hole stands round it, no more than 1 mm off
  PLACES numbers in our files that say again where something of the bench stands: no more than 1 mm off
  CLEAR  everything else round the engine: no more than LIMIT mm3 inside each other; and distances that heat or movement ask for

    python meets.py            check
    python meets.py prove      move the engine 1.5 mm each way and see that every line of TOUCH and BOLTS notices one of the moves
"""
import math
import sys
import numpy as np
from geo import *
import registry

for m_ in ('gearbox', 'engine_van', 'chassis', 'bay', 'body'):
    __import__(m_)
P = registry.PARTS
GAP, LIMIT = .001, 60.
ROUND = 'block thermostat inlet_housing intake_lower water_outlet ps_pump exhaust_manifold_f exhaust_manifold_r'.split()      # what a gasket or a hose is pressed on; plugs, lines and brackets get FINE
FINE, PLUG = (.0006, 6.), (.0006, 3.)
TOUCH = [(a, b) for a, L in {
    'trans_case': 'block starter', 'shaft_bracket': 'block', 'control_rod': 'bracket_alt', 'subframe': 'mount_right', 'front_pipe': 'exhaust_manifold_f exhaust_manifold_r', 'fuel_lines': 'fuel_rail',
    'hose_upper': 'water_outlet', 'hose_lower': 'thermostat', 'heater_hoses': 'intake_lower inlet_housing', 'overflow_hose': 'water_outlet', 'ps_hoses': 'ps_pump', 'ac_lines': 'ac_compressor',
    'intake_hose': 'throttle_body', 'throttle_cables': 'throttle_body', 'throttle_hoses': 'throttle_body inlet_housing intake_lower', 'starter_cable': 'starter',
    'harness_engine': 'coil_1 coil_2 coil_3 coil_4 coil_5 coil_6 injectors knock_sensors crank_sensor cam_valves af_sensors alternator ac_compressor ps_pump starter intake_flap throttle_body water_outlet'}.items() for b in L.split()]
# part, its bolt group, the part with the hole, how deep under the bolt's head to look, radius of the hole there, the way the heads look where the part itself does not say
BOLTS = [('trans_case', 0, 'block', .045, .0053, (0, -1, 0)), ('trans_case', 1, 'block', .020, .0055, (0, 1, 0)), ('trans_case', 2, 'oil_pan', .010, .0055, (0, 1, 0)), ('shaft_bracket', 0, 'block', .018, .0045, None),
         ('front_pipe', 0, 'exhaust_manifold_f', .015, .0052, None), ('front_pipe', 1, 'exhaust_manifold_r', .015, .0048, None), ('starter', 1, 'trans_case', .018, .0046, None)]
APART = [('front_pipe', 'subframe', .010, 'the pipe itself, without its stay'), ('harness_engine', 'exhaust_manifold_f', .010, ''), ('harness_engine', 'exhaust_manifold_r', .010, ''), ('ac_lines', 'exhaust_manifold_f', .010, ''),
         ('hose_lower', 'exhaust_manifold_f', .015, ''), ('hose_upper', 'exhaust_manifold_f', .015, ''), ('front_pipe', 'oil_pan', .010, ''), ('fan_shroud', 'exhaust_manifold_f', .030, ''), ('radiator', 'exhaust_manifold_f', .050, '')]
ENGINE = [k for k in P if P[k]['mod'] == 'engine_van']
G = {k: U([m for m, _ in p['geo']]) for k, p in P.items()}
MOVE = np.zeros(3)                                                                       # only for prove


def g(k):
    return G[k].translate(tuple(map(float, MOVE))) if MOVE.any() and P[k]['mod'] == 'engine_van' else G[k]


def touch(a, b):
    """How far apart in mm, how much inside each other in mm3, and what of it is too much"""
    A, B = g(a), g(b)
    d, v = A.min_gap(B, .05) * 1000, (A ^ B).volume() * 1e9
    gap, limit = PLUG if a == 'harness_engine' else (GAP, LIMIT) if a == 'throttle_hoses' or b in ROUND and a not in ('overflow_hose', 'shaft_bracket') else FINE      # the three throttle hoses are pressed on nipples too
    return f'{d:.1f} mm apart' if d > gap * 1000 else f'{v:.0f} mm3 inside each other' if v > limit else ''


def bolts(a, n, b, deep, r, d=None):
    """For every bolt: is the middle of the hole free, and is there metal round it? The share of a pin 0.6 mm slimmer than the hole that is blocked, and of a ring round the hole that is filled"""
    w = P[a].get('ways')
    d = np.array(d if d else w[n], float) / np.linalg.norm(d if d else w[n])
    out = []
    for c in P[a]['seats'][n]:
        c = np.array(c, float) + (MOVE if P[a]['mod'] == 'engine_van' else 0)
        rod = lambda q: cyl(tuple(c - d * (deep - .0015)), tuple(c - d * (deep + .0015)), q, n=32)
        pin, ring, H = rod(r - .0006), rod(r + .0025) - rod(r + .0007), g(b)
        out.append(((pin ^ H).volume() / pin.volume(), (ring ^ H).volume() / ring.volume()))
    return out


fits = lambda q: all(p < .003 and m > .55 for p, m in q)


def places():
    """What engine_van.py and gearbox.py say in numbers, and where the bench has it: (what, how far off in mm)"""
    import engine_van as e, gearbox as x
    S, W = e.pieces()
    at = lambda i, n: solid(S[W[i]['shape']][0] @ e.made()['at'][i][n][:3, :3].T + e.made()['at'][i][n][:3, 3], S[W[i]['shape']][1])
    mid = lambda m: np.array(m.bounding_box()).reshape(2, 3).mean(0) + MOVE
    out = [('axis of the crankshaft', np.hypot(*(mid(at('crank_sprocket', 0)) - [e.XC, 0, e.ZC])[[0, 2]]))]
    for n in range(1, 7):
        t, i = P[f'piston_{n}']['tag'], 'piston_pin' if n % 2 else 'piston_pin_f'
        b, k = math.radians(t['bank'] * 30), next(k for k in range(len(W[i]['at'])) if e.owner(i, k) == f'piston_{n}')
        q = t['psi'] - b
        s = t['r'] * math.cos(q) + math.sqrt(t['L'] ** 2 - (t['r'] * math.sin(q)) ** 2)      # the pin's height in its bore, as the viewer and the films turn the engine
        c = mid(at(i, k)) - t['c']                                                          # the pin sits 1.2 mm beside the middle of the bore, as on the bench; the drawing of the movement leaves that out
        out.append((f'pin of piston {n}', math.hypot(c @ [math.sin(b), 0, math.cos(b)] - s, c[1])))
    l, r = np.array(P['mount_left']['seats'][2]), np.array(P['mount_right']['seats'][0]) * [1, -1, 1]
    l, r = l - l.mean(0), r - r.mean(0)
    out.append(('studs of the left mount, mirrored from the right one', max(np.linalg.norm(r - a, axis=1).min() for a in l)))
    return [(k, float(d) * 1000) for k, d in out]


def leg(k):
    """The front pipe without its stay, which is meant to lie on the frame"""
    if k != 'front_pipe':
        return g(k)
    import chassis as c
    return U(c.pipe(c.pf, .0240, 20, 4), c.pipe(c.pr, .0240, 20, 4), c.F1, c.F2)


def check():
    bad = []
    for a, b in TOUCH:
        if t := touch(a, b):
            bad.append(f'{a} and {b}: {t}')
    for a, n, b, deep, r, d in BOLTS:
        q = bolts(a, n, b, deep, r, d)
        if not fits(q):
            bad.append(f'{a}, bolt group {n}: no hole of {b} round {sum(not fits([x]) for x in q)} of its {len(q)} bolts')
    num = places()
    bad += [f'{k}: our number is {d:.1f} mm off the bench' for k, d in num if d > GAP * 1000]
    box_ = {k: np.array(q.bounding_box()) for k, q in G.items()}
    for a in P:
        if a in ENGINE or a == 'hood':
            continue
        for b in ENGINE:
            if (a, b) not in TOUCH and (box_[a][:3] < box_[b][3:]).all() and (box_[b][:3] < box_[a][3:]).all():
                v = (G[a] ^ G[b]).volume() * 1e9
                if v > LIMIT:
                    bad.append(f'{a} and {b}: {v:.0f} mm3 inside each other')
    room = [(a, b, leg(a).min_gap(leg(b), .08) * 1000, lim * 1000, why) for a, b, lim, why in APART]
    bad += [f'{a} and {b}: only {d:.1f} mm apart, {lim:.0f} needed' for a, b, d, lim, _ in room if d < lim]
    print(f'{len(TOUCH)} joints and {sum(len(P[a]["seats"][n]) for a, n, *_ in BOLTS)} bolts between the engine and the van checked; {len(num)} places given in numbers, the worst {max(d for _, d in num):.2f} mm off. Clearances in mm: ' + ', '.join(f'{a}/{b} {d:.0f}' for a, b, d, *_ in room))
    return bad


def prove():
    global MOVE
    seen = {}
    for u in np.vstack([np.eye(3), -np.eye(3)]) * .0015:
        MOVE = u
        for a, b in TOUCH:
            seen.setdefault((a, b), []).append(bool(touch(a, b)))
        for x in BOLTS:
            seen.setdefault(x[:3], []).append(not fits(bolts(*x)))
        for k, d in places()[:-1]:                                                       # the last one compares two mounts with each other
            seen.setdefault((k,), []).append(d > GAP * 1000)
    MOVE = np.zeros(3)
    for k, q in seen.items():
        print(f'{" ".join(map(str, k)):42s} notices {sum(q)} of 6 moves: ' + ' '.join(n for n, s in zip('+x +y +z -x -y -z'.split(), q) if s))
    return [f'{k} does not notice a move of 1.5 mm' for k, q in seen.items() if not any(q)]


if __name__ == '__main__':
    bad = prove() if 'prove' in sys.argv else check()
    if bad:
        sys.exit('The van and the engine do not fit together:\n  ' + '\n  '.join(bad))
