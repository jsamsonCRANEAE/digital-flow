"""The engine lab: every single piece of the 1MZ-FE as its own model, and the order it comes apart.

A module in this folder registers assemblies, pieces and steps:

    from kit import *

    asm('pistons', 'Piston and connecting rod', 'What it does, in one or two plain sentences.', unit=True, places=[...])
    L('ring_top', 'Top compression ring', 'pistons', [(solid, 'oiled')], at=[xf((0, 0, .0167))], out=(0, 0, .09), src='pub', fn='...', note='...')
    step('pistons', ['ring_top'], 'Spread the top ring just enough to lift it off.', back='Fit the top ring last, mark up, ...', tool='Ring expander', src='RM917E 14-58')

Pieces
    geo    list of (solid, material). Draw it in the piece's OWN frame: origin on its axis or seat; for anything that turns or threads, +z is the way it comes out.
    at     where each copy sits: list of 4x4 from the piece's frame to engine coordinates (xf). Copies share one mesh, so 24 valve springs cost one spring.
           No mirrored matrices: draw the other hand as its own piece.
    out    how far it moves apart. A number: along the piece's own +z. A vector: in engine coordinates. A list: one per copy.
    via    optional waypoints before `out`, same forms, for pieces that must first slide clear and then move sideways.
    thread (diameter, pitch, length) for anything that screws in: the viewer and the films turn it out by its pitch.
    same   id of another piece whose shape this one shares (used for front and rear banks).
    book   id in data/engine/<book file>.json when it differs from the piece id: 'file/id'.
    fits   ids of pieces it is allowed to overlap: press fits, threads into bosses, squashed gaskets and O-rings.
    flex   ids of pieces it is spread or bent past on the way out (rings, snap rings, seals, hoses). Overlap at rest still counts.
    src    pub (published size) | der (worked out from published sizes) | pho (from the photo) | est (by eye). Say which sizes are published in `note`.

Assemblies
    unit=True   comes off the engine as one piece and is then taken apart on the bench (alternator, oil pump, a piston and rod).
    unit=False  is taken apart where it sits (timing drive, camshafts).
    places      for a unit that exists more than once: 4x4 for each copy. Pieces are then registered once, in the first copy's position.
    lean        one 4x4 for each place, in the first copy's position: how the pieces marked lean=True sit differently in that place
                (each connecting rod leans to its own crank pin). On the bench the unit is always drawn as registered.

Steps are in the order of taking apart. `back` is the same step when putting together. Every copy of every piece must leave in exactly one step.
    p      piece ids, or ('id', [copy numbers]) for some of the copies. They leave together, unless `apart=True`: one after the other, in the order given.
    torque (N·m, 'then what')

Coordinates are the van's: metres, +X rearward, +Y passenger side (the timing end), +Z up, with the engine where engine.py puts it."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from geo import *
from hardware import *
from cast import *

ASM, PIECE, STEP = {}, {}, {}
WAITS = {'hanger_2': 'engine_cover', 'hanger_2_bolt': 'engine_cover'}          # workshop parts that are only ever on while that other piece is off (RM915E 14-162: the hook goes on once the engine is out)


def xf(p=(0, 0, 0), R=None, z=None, x=None):
    """4x4 placement: at p, with rotation R, or with the piece's +z pointing along z (and +x near x)."""
    T = np.eye(4)
    if z is not None:
        z = np.asarray(z, float) / np.linalg.norm(z)
        if x is None:
            R = frame(z)
        else:
            y = np.cross(z, np.asarray(x, float))
            y /= np.linalg.norm(y)
            R = np.column_stack([np.cross(y, z), y, z])
    if R is not None:
        T[:3, :3] = R
    T[:3, 3] = p
    return T


def put(m, T):
    return m.transform(np.asarray(T)[:3])


def asm(id, name, about, unit=False, places=None, note='', lean=None):
    assert id not in ASM, id
    assert lean is None or len(lean) == len(places), 'one lean per place'
    ASM[id] = dict(id=id, name=name, about=about, unit=unit, places=[np.eye(4)] if places is None else [np.asarray(t, float) for t in places], note=note, lean=lean and [np.asarray(t, float) for t in lean])
    STEP[id] = []


def _moves(o, at):
    many = isinstance(o, list)
    assert not many or len(o) == len(at), 'one move per copy'
    f = lambda q, T: T[:3, 2] * q if np.isscalar(q) else np.asarray(q, float)
    return [f(o[i] if many else o, T) for i, T in enumerate(at)]


def L(id, name, a, geo=None, at=None, out=.06, via=None, thread=None, same=None, book=None, fits=(), flex=(), lean=False, src='est', fn='', note=''):
    assert id not in PIECE, f'{id} registered twice'
    assert a in ASM, f'no assembly {a}'
    assert (geo is None) != (same is None), f'{id}: give geo or same'
    if same is not None:
        assert same in PIECE and PIECE[same]['same'] is None, f'{id}: same must name an earlier drawn piece'
    at = [np.eye(4)] if at is None else [np.asarray(t, float) for t in (at if isinstance(at, list) else [at])]
    for T in at:
        assert T.shape == (4, 4) and abs(np.linalg.det(T[:3, :3]) - 1) < 1e-6, f'{id}: placements must be plain rotations (no mirror, no scale)'
    if geo is not None and not isinstance(geo, list):
        geo = [geo]
    PIECE[id] = dict(id=id, name=name, asm=a, geo=geo, same=same, at=at, out=_moves(out, at), via=[_moves(v, at) for v in (via or [])], thread=thread, book=book, fits=set(fits.split() if isinstance(fits, str) else fits), flex=set(flex.split() if isinstance(flex, str) else flex),
                     src=src, fn=fn, note=note, lean=lean, mod=sys._getframe(1).f_globals['__name__'])


def step(a, p, do, back='', tool='', torque=None, care='', src='', apart=False):
    p = [p] if isinstance(p, (str, tuple)) else p
    q = []
    for e in p:
        i, n = (e, None) if isinstance(e, str) else e
        assert i in PIECE and PIECE[i]['asm'] == a, f'{a}: step names {i}, which is not a piece of it'
        q.append((i, list(range(len(PIECE[i]['at']))) if n is None else list(n)))
    STEP[a].append(dict(p=q, do=do, back=back, tool=tool, torque=torque, care=care, src=src, apart=apart))


def geo_of(i):
    p = PIECE[i]
    return PIECE[p['same']]['geo'] if p['same'] else p['geo']


# ---- threads and bolts ---------------------------------------------------------------------------------------------

def thread(d, pitch, z0, z1, n=28, inner=False, minor=None):
    """A real helical thread, 60 degrees with flattened crests, between z0 and z1 about +z. inner=True gives the cutter for a tapped hole (.1 mm bigger)."""
    h = .6134 * pitch
    R, r = d / 2 + (.00005 if inner else -.00002), (d / 2 - h if minor is None else minor) + (.00005 if inner else 0)
    prof = [r, r, R, R]                                          # root flat, flank, crest flat, flank
    at = [0, .20, .52, .68]
    k = len(prof)
    turns = int(math.ceil((z1 - z0) / pitch)) + 3
    N = turns * k + 1
    a = np.arange(n) * 2 * np.pi / n
    i, j = np.meshgrid(np.arange(N), np.arange(n), indexing='ij')
    z = z0 - 1.6 * pitch + pitch * (i // k + np.array(at)[i % k] + j / n)
    q = np.array(prof)[i % k]
    v = np.stack([q * np.cos(a)[j], q * np.sin(a)[j], z], -1).reshape(-1, 3)
    f = []
    I = lambda i, j: i * n + j if j < n else (i + k) * n + j - n
    for i in range(N - 1):
        for j in range(n):
            if j == n - 1 and i + k + 1 > N - 1:
                continue
            a0, b0, c0, d0 = I(i, j), I(i, j + 1), I(i + 1, j + 1), I(i + 1, j)
            f += [(a0, b0, c0), (a0, c0, d0)]
    lo, hi = len(v), len(v) + 1
    v = np.vstack([v, [[0, 0, z0 - 2.2 * pitch]], [[0, 0, z0 + pitch * (turns + .2)]]])
    bot = [I(0, j) for j in range(n)] + [I(i, 0) for i in range(k, 0, -1)]
    f += [(lo, bot[(m + 1) % len(bot)], bot[m]) for m in range(len(bot))]
    f += _cap(np.asarray(f), hi)
    m = solid(v, f)
    c = min(h * 1.15, (z1 - z0) * .2)
    env = outline([(0, z0), (R - c, z0), (R + .001, z0 + c + .001), (R + .001, z1), (0, z1)]) if not inner else outline([(0, z0), (R + .001, z0), (R + .001, z1), (0, z1)])
    return m ^ env.revolve(n)


def _cap(f, hub):
    """Close the one open rim left on a mesh with a fan to vertex hub."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    s = set(map(tuple, e.tolist()))
    return [(b, a, hub) for a, b in s if (b, a) not in s]


HEX = {5: .008, 6: .010, 7: .011, 8: .012, 10: .014, 11: .017, 12: .017, 14: .019, 16: .021}      # head size across the flats by thread size, as Toyota usually fits
FLANGE = {8: .0179, 10: .0218, 12: .0260}                                            # across the flange under a bolt head or nut, by thread size: the metric standard for flange bolts (DIN 6921). Toyota's drawings of M8 and M10 bolts show 1.55 to 1.65 times the hexagon
flange_r = lambda mm, af: max(FLANGE.get(mm, af * 1.42), af * 1.24) / 2               # smaller sizes 1.42 times the hexagon: M6 14.2 mm, as on a coil bolt in RM915E 14-199 (12 to 16)
PITCH = {4: .0007, 5: .0008, 6: .001, 7: .001, 8: .00125, 10: .00125, 11: .00125, 12: .00125, 14: .0015, 16: .0015}


def screwbolt(d, length, pitch=None, threaded=None, head='flange', af=None, h=None, grade=True, waist=None, point=True, n=28):
    """A complete bolt, seat of the head at z = 0, shank down along -z, head up +z. d and length in metres.
    head: 'flange' hex with a washer face | 'hex' plain | 'cap' round with a hex socket | '12pt' double hex | 'pan' cross-recess | 'flat' countersunk cross | 'stud' no head."""
    mm = round(d * 1000)
    pitch = pitch or PITCH[mm]
    threaded = min(length - .0005, threaded if threaded is not None else max(2 * d, length * .55))
    sh = (waist or d) / 2
    body = [thread(d, pitch, 0, threaded, n).translate([0, 0, -length])]
    if length > threaded:
        body.append(turn([(0, -length + threaded - .0004), (d / 2 * .86, -length + threaded - .0004), (sh, -length + threaded + .0006), (sh, -.0006), (sh + .0004, .0002), (0, .0002)], n=n))
    af = af or HEX.get(mm, d * 1.6)
    r = af / math.sqrt(3)
    if head in ('flange', 'hex'):
        h = h or af * .62
        f0 = af * .10 if head == 'flange' else 0
        hx = cyl((0, 0, 0), (0, 0, h), r, n=6) ^ turn([(0, -.001), (r * 1.02, -.001), (r * 1.02, h - r * .16), (r * .82, h), (0, h)], n=36)
        if grade:
            hx -= turn([(0, h - .0004), (af * .30, h - .0004), (af * .34, h + .001), (0, h + .001)], n=24)
        body.append(hx)
        if head == 'flange':
            w = flange_r(mm, af)
            body.append(turn([(0, 0), (w - .0003, 0), (w, f0 * .5), (w - .0002, f0 * 1.1), (af * .59, f0 * 2.0), (0, f0 * 2.0)], n=36))
    elif head == '12pt':
        h = h or d
        body.append((U(cyl((0, 0, 0), (0, 0, h), r, n=6), place(cyl((0, 0, 0), (0, 0, h), r, n=6), (0, 0, 0), rot('z', 30))) ^ turn([(0, -.001), (r * 1.02, -.001), (r * 1.02, h - r * .12), (r * .86, h), (0, h)], n=36)))
        body.append(turn([(0, 0), (r * 1.18, 0), (r * 1.18, h * .16), (r * 1.02, h * .26), (0, h * .26)], n=36))
    elif head == 'cap':
        h = h or d
        body.append(turn([(0, 0), (d * .75, 0), (d * .75, h - .0006), (d * .75 - .0006, h), (0, h)], n=40) - cyl((0, 0, h * .42), (0, 0, h + .001), (af if af < d else d * .8) / math.sqrt(3), n=6))
    elif head in ('pan', 'flat'):
        R = d * .95 if head == 'pan' else d * .92
        h = h or d * .62
        dome = turn([(0, 0), (R, 0), (R, h * .45), (R * .8, h * .85), (0, h)], n=32) if head == 'pan' else turn([(0, -h), (d / 2, -h), (R, 0), (0, 0)], n=32)
        t = h if head == 'pan' else 0
        body.append(dome - U([place(box((0, 0, t), (R * 1.15, R * .22, h * 1.1)), (0, 0, 0), rot('z', a)) for a in (0, 90)]))
    return U(body)


def hexnut(d, pitch=None, af=None, h=None, flange=True, n=28):
    """Nut with a real thread, seat at z = 0, up +z."""
    mm = round(d * 1000)
    af, h = af or HEX.get(mm, d * 1.6), h or d * .9
    r = af / math.sqrt(3)
    m = cyl((0, 0, 0), (0, 0, h), r, n=6) ^ turn([(0, -.001), (r * 1.02, -.001), (r * 1.02, h - r * .16), (r * .82, h), (0, h)], n=36)
    if flange:
        w = flange_r(mm, af)
        m += turn([(0, 0), (w, 0), (w, af * .08), (af * .59, af * .19), (0, af * .19)], n=36)
    return m - thread(d, pitch or PITCH[mm], -.002, h + .002, n, inner=True) - turn([(0, h - d * .05), (d * .5, h - d * .05), (d * .56, h + .0002), (0, h + .0002)], n=n)


def tapped(d, deep, pitch=None, n=28):
    """Cutter for a tapped blind hole: mouth at z = 0, going down along -z, with a chamfer at the mouth."""
    return thread(d, pitch or PITCH[round(d * 1000)], -deep, .0006, n, inner=True) + turn([(0, -d * .06), (d * .5, -d * .06), (d * .57, .0004), (0, .0004)], n=n) + turn([(0, -deep - d * .3), (d * .42, -deep + .0004), (0, -deep + .0004)], n=n)


def washer(ri, ro, t, crush=False, n=40):
    return turn([(ri, 0), (ro, 0), (ro, t), (ri, t)] if not crush else [(ri, 0), (ro, 0), (ro + t * .12, t / 2), (ro, t), (ri, t), (ri + t * .10, t / 2)], n=n)


def oring(R, r, squash=1., n=48, k=14):
    """O-ring of centre radius R and section radius r, lying on z = 0."""
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return turn([(R + r * math.cos(t), r * squash * (1 + math.sin(t))) for t in a], n=n)


def snapring(ri, w, t, gap=50, ears=0., inner=False, n=60):
    """Flat snap ring lying on z = 0. ears: radius of the plier eyes, 0 for a plain wire clip."""
    m = turn([(ri, 0), (ri + w, 0), (ri + w, t), (ri, t)], n=n)
    a = math.radians(gap / 2)
    far = (ri + w) * 3
    m -= ext([(0, 0), (far * math.cos(a), -far * math.sin(a)), (far * 1.4, 0), (far * math.cos(a), far * math.sin(a))], -.01, .01, 'xy')
    if ears:
        c = ri + w / 2 + (-1 if inner else 1) * ears * .7
        for s in (-1, 1):
            q = a + s * 0 + ears / (ri + w) * .6
            m += cyl((c * math.cos(q), s * c * math.sin(q), 0), (c * math.cos(q), s * c * math.sin(q), t), ears, n=20)
            m -= cyl((c * math.cos(q), s * c * math.sin(q), -.01), (c * math.cos(q), s * c * math.sin(q), .01), ears * .5, n=14)
    return m


def bearing(ri, ro, w, balls=9, shield=False):
    """Deep-groove ball bearing centred on z = 0: [(solid, material)] with races, balls and cage. Bore ri, outside ro, width w. The open one has 0.016 mm of play between a ball and either race."""
    g, h = ro - ri, w / 2
    rm, rb = (ri + ro) / 2, min(g * .30, w * .36)
    n, rg = (56, rb * 1.03) if shield else (balls * (8 if balls % 2 else 6), (rb + .0000145) / math.cos(math.pi / 14))      # a corner of the ring at every ball, and the flats of the groove just clear of it
    race = lambda a, b: turn([(a, -h + .0004), (a + .0004, -h), (b - .0004, -h), (b, -h + .0004), (b, h - .0004), (b - .0004, h), (a + .0004, h), (a, h - .0004)], n=n)
    groove = oring(rm, rg, n=n).translate([0, 0, -rg])
    out = [(U(race(ri, ri + g * .30), race(ro - g * .30, ro)) - groove, 'machined')]
    if shield:
        return out + [(U([turn([(ri + g * .33, s * h * .84 - .0004), (ro - g * .32, s * h * .84 - .0004), (ro - g * .32, s * h * .84 + .0004), (ri + g * .33, s * h * .84 + .0004)], n=56) for s in (-1, 1)]), 'dark_steel')]
    P = [(rm * math.cos(a), rm * math.sin(a), 0) for a in np.arange(balls) * 2 * np.pi / balls]
    b = U([ball(p, rb, 22) for p in P])
    cage = turn([(rm - g * .10, -rb * .5), (rm + g * .10, -rb * .5), (rm + g * .10, rb * .5), (rm - g * .10, rb * .5)], n=56) - U([ball(p, rb * 1.06, 18) for p in P])
    return out + [(b, 'chrome'), (cage, 'brass')]
