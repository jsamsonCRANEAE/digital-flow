"""Can the oil get out? `labtool.py fit` floods the whole engine: the room the oil has (under both covers, down the drains, crankcase and pans) must not reach the outside air. Registers nothing.

The engine is cut into cubes of .75 mm, each knowing how far the nearest metal is. A ball goes through an opening where that distance stays larger than its radius; the smallest ball has a radius of one cube, so joints and running
clearances up to 1.5 mm count as closed, and every opening 3 mm wide is found, wherever it lies and however it is turned."""
import numpy as np
from core import bk, sit

STEP_ = .00075
AT = lambda *p: (sit() @ [*p, 1.])[:3]
OIL = {'the crankcase': AT(.1, .2, -.06), 'the lower oil pan': AT(0, .33, -.19), 'the space under the rear cover': AT(*bk(1, .352, .030, .140)), 'the space under the front cover': AT(*bk(-1, .352, .030, .140)),
       **{f'the {w} oil drain at y {y * 1000:.0f}': AT(*bk(b, .270, t, y)) for b, w, t, y in ((1, 'rear', .064, .3745), (1, 'rear', .0673, .2699), (1, 'rear', .0673, .1868), (-1, 'front', .0637, .2592), (-1, 'front', .0637, .1534))}}      # van coordinates
HOLDS = 'block heads_r heads_f valve_covers oil oil_pump'.split()      # the grid is as large as these assemblies


class Flood:
    FAR = 11                                                   # in cubes; larger distances do not matter

    def __init__(s, solids, lo, hi, h=STEP_):
        from scipy import ndimage
        s.lo, s.h = np.asarray(lo, float), h
        nx, ny, nz = s.n = np.ceil((np.asarray(hi) - lo) / h).astype(int)
        b, s.d = np.array([m.bounding_box() for m in solids]), np.full((nz, ny, nx), s.FAR ** 2, np.uint8)      # the distances, squared
        for k in range(nz):
            z, g = s.lo[2] + (k + .5) * h, np.zeros((ny, nx + 1), np.int16)
            for i in np.flatnonzero((b[:, 2] < z) & (b[:, 5] > z)):
                for p in solids[i].slice(float(z)).to_polygons():      # a cube is metal if its middle is: note where each row of middles crosses the outline
                    p = (np.asarray(p) - s.lo[:2]) / h - .5
                    q = np.roll(p, -1, 0)
                    a, c = (np.ceil(f(p[:, 1], q[:, 1])).clip(0, ny).astype(int) for f in (np.minimum, np.maximum))
                    e = np.repeat(np.arange(len(p)), c - a)
                    y = np.arange(len(e)) - np.repeat(np.cumsum(c - a) - c, c - a)
                    x = p[e, 0] + (y - p[e, 1]) * (q[e, 0] - p[e, 0]) / (q[e, 1] - p[e, 1])
                    np.add.at(g, (y, np.ceil(x).clip(0, nx).astype(int)), np.where(q[e, 1] < p[e, 1], 1, -1))
            g = np.cumsum(g, 1)[:, :nx] > 0
            if g.any():
                f = np.minimum(ndimage.distance_transform_edt(~g) ** 2 + .5, s.FAR ** 2).astype(np.uint8)
                for i in range(max(0, k - s.FAR + 1), min(nz, k + s.FAR)):
                    np.minimum(s.d[i], f + np.uint8((k - i) ** 2), out=s.d[i])

    def rooms(s, r):
        """The rooms a ball of radius r can move in: a function that gives the room number of every cube of a layer, 0 where the ball does not fit."""
        from scipy import ndimage
        runs, pairs, last, n = [], [], None, 0
        for d in s.d:
            g, m = ndimage.label(d > r * r)
            g[g > 0] += n
            n += m
            if last is not None:
                pairs.append(meet_(last, g))
            a = np.flatnonzero(np.diff(g.ravel(), prepend=-1))
            runs.append((a, g.ravel()[a]))
            last = g
        room = joined(np.concatenate(pairs), n + 1)
        room[0] = 0
        return lambda k: np.repeat(room[runs[k][1]], np.diff(np.r_[runs[k][0], last.size])).reshape(last.shape)

    def at(s, get, p, r=4):
        """Number of the room at p, or right beside it."""
        x, y, z = ((np.asarray(p) - s.lo) / s.h).astype(int)
        w = np.concatenate([get(k)[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1].ravel() for k in range(max(0, z - r), min(s.n[2], z + r + 1))])
        return int(np.bincount(w[w > 0]).argmax()) if w.any() else 0

    def necks(s, wide, r, oil, air):
        """The places where a ball of radius r gets out of the room `oil`, on its way into the room `air`, though the next larger one, whose rooms are `wide`, does not. Closes them. Returns the middle of each."""
        from scipy import ndimage
        N, n, link, last, got, near = 1 << 24, 0, [], None, [], {}      # necks are numbered from 1 on, rooms from N on

        def round_(i):
            w = wide(i)
            return ndimage.maximum_filter(w, 3), ndimage.maximum_filter(w, 5), ndimage.minimum_filter(np.where(w, w, N), 5)
        for k, d in enumerate(s.d):
            near = {i: near[i] if i in near else round_(i) for i in range(max(0, k - 2), min(s.n[2], k + 3))}
            e = np.maximum.reduce([near[i][0] for i in near if abs(i - k) < 2])      # a room and the cubes right beside it count as one
            e[np.maximum.reduce([q[1] for q in near.values()]) > np.minimum.reduce([q[2] for q in near.values()])] = 0      # but where two rooms come that near each other, there is a neck
            g, m = ndimage.label((d > r * r) & (e == 0))
            g[g > 0] += n
            n += m
            e[e > 0] += N
            link += [meet_(g[1:], e[:-1]), meet_(g[:-1], e[1:]), meet_(g[:, 1:], e[:, :-1]), meet_(g[:, :-1], e[:, 1:])]
            if last is not None:
                link += [meet_(last[0], g), meet_(last[0], e), meet_(g, last[1])]
            last = g, e
            at = np.flatnonzero(g)
            got.append((at, g.ravel()[at]))
        link = np.concatenate(link)
        a, c = link >> 32, link & 0xffffffff
        neck = joined(link[c < N], n + 1)
        ids, q = np.unique(np.r_[neck[a], np.where(c < N, neck[np.minimum(c, n)], c), air + N], return_inverse=True)      # necks and rooms, each once
        a_, c_, wet = q[:len(a)], q[len(a):-1], c == oil + N
        side = joined(a_[~wet] << 32 | c_[~wet], len(ids))    # what hangs together without the oil's own room
        out = np.unique(neck[a][wet & (side[a_] == side[q[-1]])])
        mine, spots = np.isin(neck, out), {i: [] for i in out.tolist()}
        for k, (at, v) in enumerate(got):
            at, v = at[mine[v]], neck[v[mine[v]]]
            if len(at):                                        # closed with two cubes all round, so that no rest of the same opening stays
                w = np.zeros(s.d[k].size, bool)
                w[at] = True
                s.d[max(0, k - 2):k + 3, ndimage.maximum_filter(w.reshape(s.d[k].shape), 5)] = 0
            for i in np.unique(v).tolist():
                w = at[v == i]
                spots[i].append(np.column_stack([w % s.n[0], w // s.n[0], np.full(len(w), k)]))
        return [s.lo + (np.vstack(w).mean(0) + .5) * s.h for w in spots.values()]


def meet_(a, c):
    """Which numbers of grid a lie on which of grid c: each pair once, packed into one number. 0 does not count."""
    q = (a.astype(np.int64) << 32 | c)[(a > 0) & (c > 0)]
    return np.unique(q[np.flatnonzero(np.diff(q, prepend=-1))])


def joined(pairs, n):
    """A number for each group of the n things that hang together through the pairs."""
    from scipy import sparse
    return sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(len(pairs), bool), (pairs >> 32, pairs & 0xffffffff)), (n, n)), directed=False)[1] + 1


def leaks(solids, lo, hi, oil=OIL, h=STEP_):
    """solids between the corners lo and hi, oil: {name: point}. Yields (what is wrong, where or None); the first name is the room all the others must be joined with."""
    lo, hi = np.asarray(lo) - 8 * h, np.asarray(hi) + 8 * h
    f, (first, p0) = Flood(solids, lo, hi, h), next(iter(oil.items()))
    get, air = f.rooms(1), lo + h
    at = {n: f.at(get, p) for n, p in oil.items()}
    yield from ((f'{n} is ' + ('cut off from ' + first if at[n] else 'full of metal'), None) for n in oil if at[n] != at[first] or not at[n])
    while (a := f.at(get, p0)) and a == f.at(get, air):
        small, large, shut = 1, f.FAR, None                    # balls that get out, and that do not
        while large - small > 1:
            r = (small + large) // 2
            wide = f.rooms(r)
            a, c = f.at(wide, p0), f.at(wide, air)
            if a and a == c:
                small = r
            else:
                large, shut = r, (wide, a, c)
        if not shut or not shut[1]:                            # no ball is too large for it, or none that is has a room inside
            yield f'the oil is open to the air: the opening is more than {2 * small * h * 1000:.0f} mm wide', None
            return
        spots = []
        for p in f.necks(shut[0], small, *shut[1:]):           # one line for each opening, though it may have several necks
            spots += [p] * all(np.linalg.norm(p - q) > .025 for q in spots)
        yield from ((f'oil gets out through an opening {2 * small * h * 1000:.1f} to {2 * large * h * 1000:.1f} mm wide', p) for p in spots or [None])
        if not spots:
            return
        get = f.rooms(1)
