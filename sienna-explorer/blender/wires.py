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
    return out


if __name__ == '__main__':
    W = paths()
    d = json.loads((ROOT / 'data' / 'codes.json').read_text())
    ids = {p['id'] for p in json.loads((ROOT / 'web' / 'assets' / 'parts.json').read_text())['parts']}
    for c in d['codes']:
        for _, i in c['check']:
            assert i is None or i in ids, f"{c['code']}: no part {i}"
        for w in c['wire']:
            assert w in W, f"{c['code']}: no wire {w}"
    (ROOT / 'web' / 'assets' / 'codes.json').write_text(json.dumps(dict(d, wires=W), ensure_ascii=False, separators=(',', ':')))
    length = {k: sum(float(np.linalg.norm(np.subtract(a, b))) for a, b in zip(v, v[1:])) for k, v in W.items()}
    print(len(d['codes']), 'codes,', len(W), 'wires, from', f"{min(length.values()):.2f} to {max(length.values()):.2f} m")
