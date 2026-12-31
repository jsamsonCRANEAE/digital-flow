"""Which way does the wire of every sensor run, from its plug to the engine computer? Writes web/assets/codes.json: the fault codes of data/codes.json with the parts they concern, and one path for every plug.

The paths follow the harness as bay.py draws it: along the single wire to the nearest trunk, along the trunks to the grommet in the firewall, and from there to the computer. Only the plugs stand where they
are on the engine; the way between them is our estimate until the wiring manual of this van has been read. Points are in the van's axes: meters, x to the rear, y to the passenger side, z up."""
import heapq
import json
from pathlib import Path
import numpy as np
from geo import catmull
import bay
import registry

ROOT = Path(__file__).resolve().parents[1]
STEP, JOIN = .012, .030                                                                     # distance of the points along a wire; ends closer than this to a trunk belong to it
middle = lambda k: np.mean([np.array(m.bounding_box()).reshape(2, 3).mean(0) for m, _ in registry.PARTS[k]['geo']], 0)


def even(q):
    """The same way with points at even distances"""
    q = np.asarray(q, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(2, int(s[-1] / STEP) + 1))
    return np.column_stack([np.interp(t, s, q[:, i]) for i in range(3)])


def graph(runs):
    """All trunks as one net: points, and for each its neighbours. Where the end of one trunk comes near another, they are joined"""
    P, who, E = [], [], {}
    for k, q in enumerate(runs):
        o = len(P)
        P += list(q)
        who += [k] * len(q)
        for i in range(o, o + len(q) - 1):
            E.setdefault(i, []).append(i + 1)
            E.setdefault(i + 1, []).append(i)
    P, who = np.array(P), np.array(who)
    for k, q in enumerate(runs):
        for i in (np.flatnonzero(who == k)[0], np.flatnonzero(who == k)[-1]):
            d = np.where(who == k, 9., np.linalg.norm(P - P[i], axis=1))
            for other in range(len(runs)):
                j = int(np.where(who == other, d, 9.).argmin())
                if d[j] < JOIN and who[j] == other:
                    E.setdefault(int(i), []).append(j)
                    E.setdefault(j, []).append(int(i))
    return P, E


def way(P, E, a, b):
    """The shortest way along the net"""
    best, come, todo = {a: 0.}, {}, [(0., a)]
    while todo:
        s, i = heapq.heappop(todo)
        if i == b:
            out = [b]
            while out[-1] != a:
                out.append(come[out[-1]])
            return out[::-1]
        if s > best[i]:
            continue
        for j in E.get(i, []):
            d = s + float(np.linalg.norm(P[i] - P[j]))
            if d < best.get(j, 1e9):
                best[j], come[j] = d, i
                heapq.heappush(todo, (d, j))
    return None


def others(ecu):
    """Plugs that are not on the engine: {name: (where it is, points on its way to the harness, which harness)}. guess: those whose place, too, is by eye"""
    P = {p['id']: p for p in json.loads((ROOT / 'web' / 'assets' / 'parts.json').read_text())['parts']}
    box = lambda k: np.array(P[k]['origin']) + np.outer((-.5, .5), P[k]['size'])
    svc = json.loads((ROOT / 'web' / 'assets' / 'service.json').read_text())['parts']
    plug = lambda k: np.array(P[k]['origin']) + next(g for g in svc[k]['fx'] if g.get('k') == 'plug')['p'][0]
    air = box('airbox')
    can = box('canister')
    out = dict(
        air_meter=(plug('intake_hose'), [], 'engine'),
        rear_o2=(plug('o2_sensors'), [(1.05, -.045, .432), (.99, .02, .470), (.82, .20, .455), (.62, .45, .500), (.56, .60, .600)], 'body'),             # through the floor and forward under the carpet: the sheet has it on the dash harness at the lower right end of the dash
        gear_range=(np.array(bay.hr[-2][0][-1], float), [], 'engine'), gear_solenoids=(np.array(bay.hr[-1][0][-1], float), [], 'engine'),
        ecu_power=(plug('fuse_box'), [], 'engine'),
        speed_sensor=(box('trans_case').mean(0) + np.array(P['trans_case']['size']) * (.36, .05, .22), [], 'engine'),      # behind, over the differential
        purge_valve=(np.array([air[1][0] - .02, air[1][1] - .02, air[0][2] + .10]), [], 'engine'),
        canister=(np.array([can[1][0] - .03, can[0][1], can[1][2] - .01]), [(2.80, -.40, .47), (2.66, -.70, .56)], 'body'),
        brake_switch=(np.array([box('pedals')[0][0] + .06, -.37, box('pedals')[1][2] - .05]), [], 'body'))
    return out, ['speed_sensor', 'purge_valve', 'canister', 'brake_switch']


# what each wire is plugged into: the part of the van that holds the plug, and the plug's own name
PLUGS = {**{f'coil_{i}': (f'coil_{i}', f'Ignition coil {i}') for i in range(1, 7)}, **{f'injector_{i}': ('injectors', f'Injector {i}') for i in range(1, 7)}, 'temp_sensor': ('water_outlet', 'Coolant temperature sensor'), 'ps_switch': ('ps_pump', 'Power steering pressure switch'),
         'af_sensor_1': ('af_sensors', 'Air-fuel sensor, bank 1'), 'af_sensor_2': ('af_sensors', 'Air-fuel sensor, bank 2'), 'starter': ('starter', 'Starter'), 'cam_sensor_1': ('cam_valves', 'Camshaft sensor, bank 1'), 'cam_sensor_2': ('cam_valves', 'Camshaft sensor, bank 2'),
         'oil_valve_1': ('cam_valves', 'Oil control valve, bank 1'), 'oil_valve_2': ('cam_valves', 'Oil control valve, bank 2'), 'throttle_sensor': ('throttle_body', 'Throttle position sensor'), 'idle_valve': ('throttle_body', 'Idle air valve'), 'flap_valve': ('intake_flap', 'Intake flap valve'),
         'knock_1': ('knock_sensors', 'Knock sensor, bank 1'), 'knock_2': ('knock_sensors', 'Knock sensor, bank 2'), 'crank_sensor': ('crank_sensor', 'Crankshaft position sensor'), 'oil_switch': ('block', 'Oil pressure switch'), 'alternator': ('alternator', 'Alternator'), 'compressor': ('ac_compressor', 'A/C compressor'),
         'air_meter': ('intake_hose', 'Air flow meter'), 'rear_o2': ('o2_sensors', 'Rear oxygen sensor'), 'gear_range': ('trans_case', 'Gear selector switch'), 'gear_solenoids': ('trans_case', 'Solenoid plug of the gearbox'), 'ecu_power': ('fuse_box', 'Fuse box'), 'speed_sensor': ('trans_case', 'Speed sensor'),
         'purge_valve': ('airbox', 'Purge valve'), 'canister': ('canister', 'Charcoal canister'), 'brake_switch': ('pedals', 'Brake light switch')}


def paths():
    P, E = graph([even(catmull(np.array(q, float), 12)) for q, *_ in bay.hr])
    grommet = int(np.linalg.norm(P - np.array([.327, .200, .800]), axis=1).argmin())
    ecu, out = middle('ecu'), {}
    coils = {k: middle(k) for k in registry.PARTS if k.startswith('coil_')}
    for i in ('coil', 'injector', *bay.leads):
        for n, (p, d) in enumerate(bay.socket(i)):
            p, d = np.array(p, float), np.array(d, float)
            name = i if len(bay.socket(i)) == 1 else f'{i}_{n + 1}'
            if i in ('coil', 'injector'):                                                    # by the cylinder, not by the order in which the sockets were drawn
                name = f"{i}_{min(coils, key=lambda k: np.linalg.norm(coils[k][:2] - p[:2]))[5:]}"
            first = even([p + d * .018, *np.array(bay.leads[i][n], float)[::-1]]) if i in bay.leads else np.array([p + d * .018])
            a = int(np.linalg.norm(P - first[-1], axis=1).argmin())
            w = way(P, E, a, grommet)
            if w is None:
                raise ValueError(f'{name}: no way along the harness to the firewall')
            q = np.vstack([first, P[w], ecu[None]])
            keep = [0] + [k for k in range(1, len(q) - 1) if k % 3 == 0] + [len(q) - 1]
            out[name] = [[round(float(x), 4) for x in v] for v in q[keep]]
    B, F = graph([even(catmull(np.array(q, float), 8)) for q in bay.body_runs])
    more, guess = others(ecu)
    for name, (p, via, net) in more.items():
        Q, G = (P, E) if net == 'engine' else (B, F)
        end = grommet if net == 'engine' else int(np.linalg.norm(Q - ecu, axis=1).argmin())
        last = np.array(via[-1] if via else p, float)
        a = int(np.linalg.norm(Q - last, axis=1).argmin())
        w = way(Q, G, a, end)
        if w is None:
            raise ValueError(f'{name}: no way along the {net} harness')
        first = even([p, *via, Q[a]])
        q = np.vstack([first, Q[w], ecu[None]])
        keep = [0] + [k for k in range(1, len(q) - 1) if k % 4 == 0] + [len(q) - 1]
        out[name] = [[round(float(x), 4) for x in v] for v in q[keep]]
    return out, guess


if __name__ == '__main__':
    W, guess = paths()
    d = json.loads((ROOT / 'data' / 'codes.json').read_text())
    ids = {p['id'] for p in json.loads((ROOT / 'web' / 'assets' / 'parts.json').read_text())['parts']}
    assert set(PLUGS) == set(W), set(PLUGS) ^ set(W)
    assert all(p in ids for p, _ in PLUGS.values())
    for c in d['codes']:
        for _, i in c['check']:
            assert i is None or i in ids, f"{c['code']}: no part {i}"
        for w in c['wire']:
            assert w in W, f"{c['code']}: no wire {w}"
    (ROOT / 'web' / 'assets' / 'codes.json').write_text(json.dumps(dict(d, wires=W, guess=guess, plugs=PLUGS, real=[k for k in W if k in bay.WPINS and k not in others(middle('ecu'))[0]]), ensure_ascii=False, separators=(',', ':')))
    length = {k: sum(float(np.linalg.norm(np.subtract(a, b))) for a, b in zip(v, v[1:])) for k, v in W.items()}
    print(len(d['codes']), 'codes,', len(W), 'wires, from', f"{min(length.values()):.2f} to {max(length.values()):.2f} m")
