"""The part of the measuring that needs no Unreal, so it can be tested anywhere."""

# How an importer may have laid the axes. 'as planned' is what twin.json holds; the others are named so that a wrong import is recognised instead of only failing.
WAYS = {
    'as planned': lambda b: b,
    'mirrored left to right': lambda b: [b[0], -b[4], b[2], b[3], -b[1], b[5]],
    'lying on its side': lambda b: [b[0], b[2], b[1], b[3], b[5], b[4]],
    'lying on its other side': lambda b: [b[0], -b[5], b[1], b[3], -b[2], b[4]],
    'turned half round': lambda b: [-b[3], -b[4], b[2], -b[0], -b[1], b[5]],
    'turned a quarter': lambda b: [-b[4], b[0], b[2], -b[1], b[3], b[5]],
    'turned a quarter the other way': lambda b: [b[1], -b[3], b[2], b[4], -b[0], b[5]],
}
SCALES = {'right size': 1.0, '100 times too small': .01, '100 times too big': 100.0, '10 times too small': .1, '10 times too big': 10.0}


def off(want, got):
    """Largest difference between two boxes, in the unit they are given in"""
    return max(abs(a - b) for a, b in zip(want, got))


def judge(pairs):
    """pairs: [(wanted box, box in Unreal)]. Which way and scale fits the lot best, with the mean difference"""
    best = None
    for way, f in WAYS.items():
        for size, k in SCALES.items():
            e = sum(off([x * k for x in f(w)], g) for w, g in pairs) / len(pairs)
            if best is None or e < best[0]:
                best = (e, way, size)
    return dict(mean=best[0], way=best[1], size=best[2])


def turn(q, v):
    x, y, z, w = q
    t = [2 * (y * v[2] - z * v[1]), 2 * (z * v[0] - x * v[2]), 2 * (x * v[1] - y * v[0])]
    return [v[0] + w * t[0] + y * t[2] - z * t[1], v[1] + w * t[1] + z * t[0] - x * t[2], v[2] + w * t[2] + x * t[1] - y * t[0]]


def corners(box, at):
    """The eight corners of a part's box, carried to its place"""
    out = []
    for i in range(8):
        p = turn(at[3:], [box[3 * (i >> a & 1) + a] for a in range(3)])
        out.append([p[a] + at[a] for a in range(3)])
    return out


def reach(points):
    return [min(p[a] for p in points) for a in range(3)] + [max(p[a] for p in points) for a in range(3)]


def report(rows, limit):
    """rows: [(id, difference in mm or None when missing)] -> text"""
    missing, bad = [i for i, d in rows if d is None], sorted(((d, i) for i, d in rows if d is not None and d > limit), reverse=True)
    seen = [d for _, d in rows if d is not None]
    out = [f'{len(seen)} of {len(rows)} parts found, {len(seen) - len(bad)} within {limit} mm.']
    if seen:
        out.append(f'Largest difference: {max(seen):.4f} mm.')
    if missing:
        out.append(f'Missing ({len(missing)}): ' + ', '.join(missing[:40]))
    if bad:
        out.append(f'Out of tolerance ({len(bad)}): ' + ', '.join(f'{i} {d:.3f} mm' for d, i in bad[:40]))
    return '\n'.join(out), not missing and not bad
