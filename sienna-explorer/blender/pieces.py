"""The piece book for the 3D build of every van part. Reads data/pieces.txt (names and jobs), finds the loose bodies of each part in the meshes of blender/cache/*.pkl, works out which way every
piece leaves the others, and writes web/assets/pieces.json. The page cuts the van's own model along these pieces, so nothing is stored twice.

A part of the engine is made of pieces of the engine bench: data/engine/in_van.json says which, and web/assets/lab.json has their steps. This file only says where to look."""
import json, multiprocessing as mp, pickle, re, sys, time
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import manifold3d as m3

ROOT = Path(__file__).resolve().parents[1]
CACHE, WEB = ROOT / 'blender' / 'cache', ROOT / 'web' / 'assets'
MODS = 'body interior gearbox engine_van chassis bay spare'.split()
TWINS = (('_l', '_r'), ('_fl', '_fr'), ('_rl', '_rr'), ('_rr', '_fr'))


def book():
    """{part: (note, [(selectors, name, job)])}"""
    out, at = {}, None
    for n, line in enumerate((ROOT / 'data' / 'pieces.txt').read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        if line.startswith('='):
            at[0] = line[1:].strip()
        elif '|' in line:
            q = [x.strip() for x in line.split('|')]
            assert len(q) == 3, f'pieces.txt line {n}: {line}'
            at[1].append((q[0].split(','), q[1], q[2]))
        else:
            assert re.fullmatch(r'\w+', line.strip()) and line.strip() not in out, f'pieces.txt line {n}: {line}'
            at = out[line.strip()] = ['', []]
    return out


def page(pid, B):
    """The entry that speaks for a part: its own, or that of its twin on the other side or axle"""
    if pid in B:
        return pid
    for a, b in TWINS:
        if pid.endswith(a) and pid[:-len(a)] + b in B:
            return pid[:-len(a)] + b
        if pid.endswith(a) and pid[:-len(a)] + '_fr' in B:
            return pid[:-len(a)] + '_fr'


def bodies(v, f):
    """Loose bodies of one mesh: [(points, triangles)], largest first"""
    key, g = np.unique(np.round(np.asarray(v, float) * 2e5).astype(np.int64), axis=0, return_inverse=True)
    F = g.ravel()[f]
    n = len(key)
    e = np.vstack([F[:, :2], F[:, 1:]])
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    t, P, out = lab[F[:, 0]], key / 2e5, []
    for i in np.unique(t):
        q = F[t == i]
        u, h = np.unique(q, return_inverse=True)
        h = h.reshape(-1, 3)
        h = h[(h[:, 0] != h[:, 1]) & (h[:, 1] != h[:, 2]) & (h[:, 0] != h[:, 2])]
        out.append((P[u], h))
    size = lambda b: -float(np.abs(np.einsum('ij,ij->i', b[0][b[1][:, 0]], np.cross(b[0][b[1][:, 1]], b[0][b[1][:, 2]])).sum())) if 0 else -float(np.prod(np.ptp(b[0], axis=0) + 1e-4))
    return sorted(out, key=size)


def solid(b):
    m = m3.Manifold(m3.Mesh(b[0].astype('f4'), b[1].astype('u4')))
    return m if m.volume() > 0 else None


box = lambda P: np.concatenate([P.min(0), P.max(0)])
STEPS = (.002, .006, .015, .035, .08, .16)


def ways(P):
    """Directions worth trying: along the van's axes, and along and across the body itself"""
    q = P - P.mean(0)
    w, U = np.linalg.eigh(q.T @ q)
    D = [np.eye(3)[i] * s for i in range(3) for s in (1, -1)]
    for i in (0, 2):
        if max(abs(U[:, i])) < .9995:
            D += [U[:, i], -U[:, i]]
    return D


def blocked(S, d, rest, RB, B):
    """How much of the others a set of solids runs through on its way out, in cubic millimeters"""
    v = 0.
    for s in STEPS:
        u = d * s
        for m, b in zip(S, B):
            if m is None:
                continue
            c = b + np.tile(u, 2)
            for r, rb in zip(rest, RB):
                if r is None or (c[:3] >= rb[3:]).any() or (c[3:] <= rb[:3]).any():
                    continue
                v += (m.translate(tuple(u)) ^ r).volume() * 1e9
    return v


def share(pid, B, lines):
    """Which loose bodies belong to each named piece: [[(solid, body), ...]]"""
    named, groups, bad = set(), [], []
    for sel, name, text in lines:
        G = []
        for s in sel:
            i, _, k = s.partition('.')
            if int(i) >= len(B) or k and int(k) >= len(B[int(i)]):
                bad.append(f'{pid}: there is no solid {s}')
                continue
            G += [(int(i), int(k))] if k else [(int(i), j) for j in range(len(B[int(i)])) if not any(f'{i}.{j}' in q for q, *_ in lines)]
        G = [g for g in G if g not in named]
        if not G:
            bad.append(f'{pid}: "{name}" has no body left')
        named.update(G)
        groups.append(G)
    left = [f'{i}.{j}' for i, b in enumerate(B) for j in range(len(b)) if (i, j) not in named]
    if left:
        bad.append(f'{pid}: not named: {" ".join(left)}')
    return groups, bad


def look(job):
    return share(job[0], [bodies(v, f) for v, f, _, _ in job[1]], job[2])[1]


def one(job):
    pid, meshes, lines = job
    B = [bodies(v, f) for v, f, _, _ in meshes]
    mats = [m[3] for m in meshes]
    groups = share(pid, B, lines)[0]
    S = {(i, j): solid(b) for i, L in enumerate(B) for j, b in enumerate(L)}
    X = {(i, j): box(b[0]) for i, L in enumerate(B) for j, b in enumerate(L)}
    whole = box(np.vstack([b[0] for L in B for b in L]))
    span = np.linalg.norm(whole[3:] - whole[:3])
    moves = []                                                                      # for every piece: [(its bodies, direction)]
    for n, G in enumerate(groups[:-1]):
        rest = [g for q in groups[n + 1:] for g in q]
        R, RB = [S[g] for g in rest], [X[g] for g in rest]
        mid = box(np.vstack([X[g].reshape(2, 3) for g in rest]))
        mid, half = (mid[:3] + mid[3:]) / 2, (mid[3:] - mid[:3]) / 2 + 1e-3

        def best(gs):
            P = np.vstack([B[i][j][0] for i, j in gs])
            c, own = P.mean(0), box(P)
            out = []
            for d in ways(P):
                hit = blocked([S[g] for g in gs], d, R, RB, [X[g] for g in gs])
                lean = float((c - mid) @ d / (np.abs(d) @ half + 1e-3))                # how far out it already sits that way
                thin = float(np.abs(d) @ (own[3:] - own[:3])) / span
                out.append((round(hit / 30), -round(lean, 2) + .15 * thin, tuple(d), hit))
            return min(out)
        q = best(G)
        alone = [best([g]) for g in G] if 1 < len(G) <= 8 else []
        spread = alone and any(np.dot(a[2], alone[0][2]) < .97 for a in alone)
        if alone and (sum(a[3] for a in alone) < .5 * q[3] - 20 or spread and sum(a[3] for a in alone) <= q[3] + 20 and all(a[1] < -.25 for a in alone)):
            moves.append([([g], np.array(a[2])) for g, a in zip(G, alone)])
        else:
            moves.append([(G, np.array(q[2]))])
    moves.append([(groups[-1], np.zeros(3))])
    placed, gap, out = [X[g] for g in groups[-1]], max(.012, .055 * span), {}
    for n in range(len(groups) - 2, -1, -1):
        new = []
        for gs, d in moves[n]:
            b, s = np.array([X[g] for g in gs]), gap
            while s < 3 * span + .3:
                c = b + np.tile(d * s, 2)
                if not any((c[:, :3].min(0) < q[3:] + gap * .35).all() and (c[:, 3:].max(0) > q[:3] - gap * .35).all() and any(((k[:3] < q[3:] + gap * .3) & (k[3:] > q[:3] - gap * .3)).all() for k in c) for q in placed):
                    break
                s += gap * .5
            out[n, tuple(gs)] = d * s
            new += list(b + np.tile(d * s, 2))
        placed += new
    r4 = lambda q: [int(round(float(x) * 1e4)) for x in q]
    rows = []
    for n, (sel, name, text) in enumerate(lines):
        rows.append({'n': name, 't': text, 'b': [dict(m=mats[i], c=r4((X[i, j][:3] + X[i, j][3:]) / 2), s=r4(X[i, j][3:] - X[i, j][:3])) for gs, _ in moves[n] for i, j in gs],
                     'o': [dict(k=len(gs), d=r4(out.get((n, tuple(gs)), np.zeros(3)))) for gs, _ in moves[n]]})
    return pid, rows


if __name__ == '__main__':
    t = time.time()
    B, van = book(), json.loads((ROOT / 'data' / 'engine' / 'in_van.json').read_text())
    lab = json.loads((WEB / 'lab.json').read_text())
    asm = {p['id']: p['asm'] for p in lab['pieces']}
    parts = [p for m in MODS for p in pickle.load(open(CACHE / f'{m}.pkl', 'rb'))]
    jobs, out, used = [], {}, set()
    for p in parts:
        i = p['id']
        if i in van['parts']:
            L = van['parts'][i] or van['parts'][re.sub(r'\d$', '1' if int(i[-1]) % 2 else '2', i)] if i[-1].isdigit() else van['parts'][i]
            L = L or van['parts'][re.sub(r'\d$', '1', i)]
            home = {}
            for q in L:
                home.setdefault(asm[q], []).append(q)
            a = max(home, key=lambda k: len(home[k]))
            out[i] = {'asm': a, 'p': home[a]}
            continue
        k = page(i, B)
        assert k, f'data/pieces.txt says nothing about {i}'
        used.add(k)
        jobs.append((i, p['meshes'], B[k][1]))
        out[i] = {'note': B[k][0]} if B[k][0] else {}
    assert not set(B) - used, f'in the book but not on the van: {sorted(set(B) - used)}'
    with mp.get_context('fork').Pool(4) as pool:
        bad = [q for L in pool.imap_unordered(look, jobs, 4) for q in L]
        assert not bad, 'the book and the parts do not agree:\n' + '\n'.join(sorted(bad))
        for i, rows in pool.imap_unordered(one, sorted(jobs, key=lambda j: -sum(len(m[1]) for m in j[1]))):
            out[i]['p'] = rows
    (WEB / 'pieces.json').write_text('{\n' + ',\n'.join(f'"{p["id"]}":{json.dumps(out[p["id"]], ensure_ascii=False, separators=(",", ":"))}' for p in parts) + '\n}\n', encoding='utf-8')
    n = [len(q['p']) for q in out.values() if 'asm' not in q]
    print(f'{len(out)} parts: {len(n)} cut into {sum(n)} pieces, {len(out) - len(n)} on the engine bench, {(WEB / "pieces.json").stat().st_size / 1e3:.0f} kB, {time.time() - t:.0f} s')
