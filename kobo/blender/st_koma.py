"""Bridge, nut and saddle: the tools and parts of this station, and one picture for each tool in the strip.
python blender/export.py station <build> koma     writes <build>/st_koma/*.glb and t_<tool>.png      then: python sim/build_web.py <build> koma
Millimetres, z up. Where a size matters it comes from docs/stations/koma.md; the rest is for looks.
Origins: a cutting tool has its point or edge at (0, 0, 0) and stands on it; a part has its foot or its seat there. The bridge itself is drawn in web/st_koma.js, because it changes as you work."""
from lib import *
import guitar, tools

TAPER = (.312 - .135) / 2


def goal(x):
    """The wing: 9.4 in the middle, 3.8 from 68 mm out. The same curve as Koma::goal."""
    return 9.4 - 5.6 * np.clip((np.abs(x) - 42) / 26, 0, 1) ** 1.3


def scrap():
    """The board the blank is clamped on. A cleat and a pair of wedges at each end, all lower than the bridge, so that a file can run out over them. The foot of the blank lies at z = 0, its front edge at y = 15."""
    p = [box('b', (238, 104, 18), (0, -6, -9.05), 'wood:hinoki', 1.5, uv='x'), box('f', (150, 9, 5), (0, 19.8, 2.5), 'wood:oak', .8)]
    for s in (-1, 1):
        p += [box('c', (11, 58, 5.6), (s * 97, -6, 2.8), 'wood:oak', .8), slab('w', [(s * 76.4, -30), (s * 83.5, -30), (s * 80.5, 22), (s * 76.4, 22)][::s], 0, 4.6, 'wood:maple', bevel=.5), slab('v', [(s * 84, -36), (s * 91, -36), (s * 91, 16), (s * 81.1, 16)][::s], 0, 4.6, 'wood:maple', bevel=.5)]
    return [join('koma_scrap', p)]


def bit(name, r, length, flag=None):
    """Brad point drill with its two flutes, point at the origin."""
    n = 60; z = np.linspace(2.2, length * .78, n); a = z / (r * 9.5) * 2 * math.pi; p = [cyl('core', r * .62, length * .78, (0, 0, 2 + length * .39), 'steel_dark', 0, segs=16), lathe('pt', [(0, 0), (r * .22, 1.1), (r * .3, 2.1), (r * .96, 2.0), (r * .96, 2.4), (0, 2.5)], material='steel', segs=16), cyl('shank', r * .92, length * .24, (0, 0, length * .88), 'steel', .2, segs=20)]
    for k in (0, math.pi):
        w = np.linspace(-.62, .62, 5); rows = [[(r * math.cos(t + k + q), r * math.sin(t + k + q), h) for q in w] + [(r * .5 * math.cos(t + k + q), r * .5 * math.sin(t + k + q), h) for q in w[::-1]] for t, h in zip(a, z)]; p.append(guitar._loft('land', [np.array(q) for q in rows], 'steel', uv=None))
    if flag:
        p += [cyl('band', r * 1.12, 5, (0, 0, flag + 2.5), 'vermilion', 0, segs=24), box('flag', (11, .35, 5), (r + 5.4, 0, flag + 2.5), 'vermilion', .1)]
    return join(name, p)


def drill():
    """Hand drill. The jaws end at the origin. Three pieces, so that the wheel and the chuck can turn."""
    body = join('koma_drill', [cyl('sh', 4, 150, (0, 0, 118), 'steel', .5, segs=20), box('fr', (15, 13, 74), (0, 0, 92), 'steel_dark', 4, seg=3), cyl('ax', 5, 26, (0, -10, 90), 'steel', .6, rot=(90, 0, 0), segs=20), lathe('col', [(0, 186), (9, 186), (9.5, 192), (7, 197), (0, 197)], material='brass'),
                               lathe('h', [(0, 196), (10, 196), (12.6, 204), (15.5, 226), (16.5, 252), (15, 272), (9, 281), (0, 283)], material='wood:oak'), sweep('sd', [(8, 0, 116), (22, 2, 118), (31, 3, 118)], [3.4, 3, 3], 'steel_dark'), lathe('sk', [(0, 0), (8, 1), (10, 8), (9, 20), (0, 23)], (30, 3, 118), 'wood:oak', rot=(0, 90, 0), segs=28)])
    spokes = [box('s', (74, 3.4, 8), (0, 0, 0), 'steel_dark', 1, rot=(0, a, 0)) for a in (0, 60, 120)]; rim = sweep('r', np.c_[43 * np.cos(q := np.linspace(0, 2 * math.pi, 72, endpoint=False)), np.zeros(72), 43 * np.sin(q)], 1, 'steel_dark', closed=True, prof=[(-3.8, -3), (4, -3), (4, 3), (-3.8, 3)], up=(0, 1, 0))
    teeth = [box('t', (3, 5, 2), (46.6 * math.cos(t), 0, 46.6 * math.sin(t)), 'steel', 0, rot=(0, -math.degrees(t), 0)) for t in np.linspace(0, 2 * math.pi, 56, endpoint=False)]
    wheel = join('koma_wheel', [rim, *spokes, *teeth, cyl('hub', 9, 9, (0, -1, 0), 'brass', 1, rot=(90, 0, 0), segs=28), box('arm', (52, 3, 8), (26, -6, 0), 'steel', 1), cyl('pin', 2.4, 14, (48, -12, 0), 'steel', .3, rot=(90, 0, 0), segs=14), lathe('kn', [(0, 0), (6, 0), (8.5, 6), (8.4, 18), (6, 25), (0, 26)], (48, -14, 0), 'wood:oak', rot=(90, 0, 0), segs=28)])
    move(wheel, (0, -19, 90))
    chuck = join('koma_chuck', [lathe('c', [(0, 0), (4.2, 0), (7.6, 9), (9.8, 12), (10, 30), (8.6, 34), (6, 38), (0, 38)], material='steel', segs=36), lathe('pi', [(0, 40), (7, 40), (7.6, 42), (7.6, 48), (0, 48)], material='brass', segs=20)] + [box('k', (1.1, 1.1, 15), (10 * math.cos(t), 10 * math.sin(t), 21), 'steel_dark', 0, rot=(0, 0, math.degrees(t))) for t in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
    return [body, wheel, chuck]


def awl():
    b = sweep('b', [(0, 0, 0), (0, 0, .5), (0, 0, 9), (0, 0, 30), (0, 0, 46)], np.array([.05, .3, 1.1, 1.9, 2.2]), 'steel', segs=4)
    return [join('koma_awl', [b, cyl('fer', 5.2, 11, (0, 0, 50), 'brass', .8, segs=28), lathe('h', [(0, 54), (6, 54), (8.8, 66), (10.5, 92), (9.4, 118), (5, 127), (0, 129)], material='wood:oak')])]


def square():
    """A small steel square standing on its stock. Its blade ends at x = 0: that edge is the plumb line beside the drill."""
    return [join('koma_square', [box('st', (46, 13, 13), (-23, 0, 6.5), 'steel_dark', .7), box('bl', (15, 1.6, 78), (-7.5, 0, 39), 'steel', .15)] + ticks_up(-5.2, 15, 76, 5))]


def ticks_up(x, z0, z1, step):
    return [box('t', (3 if k % 2 else 5, .06, .3), (x + (1 if k % 2 else 0) + 2.4, -.84, z), 'ink', 0) for k, z in enumerate(np.arange(z0, z1, step))]


def rule():
    return [join('koma_rule', [box('r', (150, 13, .8), (0, 0, .4), 'steel', .15)] + tools.ticks(-70, 70, 1, 3.4, .82, 2.2, 5, axis='x'))]


def knife():
    o = tools.kiridashi(); o.name = o.data.name = 'koma_knife'; return [o]


def nomi3():
    o = tools._nomi(3); o.name = o.data.name = 'koma_nomi'; return [o]


def strip():
    return [box('koma_strip', (34, 3.17, 15), (0, 0, 7.5), 'brass', .15)]


def hfile():
    """Half-round file, flat side down on z = 0, the middle of the blade at the origin, its handle toward -y."""
    a = np.linspace(0, math.pi, 13); y = np.linspace(-92, 92, 24); w = np.interp(y, [-92, 20, 92], [10, 10, 5.5]); blade = guitar._loft('b', [np.c_[q * np.cos(a), np.full(13, k), .1 + np.sin(a) * q * .55] for k, q in zip(y, w)], 'steel_dark', uv=None)
    cuts = [box('c', (.35, 26, .12), (0, k, .02), 'steel', 0, rot=(0, 0, 58)) for k in np.arange(-84, 78, 5.2)]
    return [join('koma_file', [blade, sweep('t', [(0, -90, 3), (0, -106, 4), (0, -118, 5)], [5, 3.4, 3], 'steel_dark'), cyl('f', 6.6, 9, (0, -115, 5), 'brass', .8, rot=(90, 0, 0), segs=28), lathe('h', [(0, 0), (7.2, 0), (10.5, 14), (12.6, 46), (12, 78), (7, 94), (0, 97)], (0, -118, 5), 'wood:oak', rot=(90, 0, 0))])]


def scraper():
    return [slab('koma_scraper', rounded(56, 34, 1.5), -.35, .35, 'steel', uv=None, loc=(0, 0, 17), rot=(90, 0, 0))]


def card():
    """The wing's curve, cut out of card. x runs from the middle of the bridge out to the tip, z up from the foot."""
    x = np.linspace(36, 77.5, 60); return [slab('koma_card', np.vstack([np.c_[x, goal(x)], [(77.5, 22), (36, 22)]]), -.35, .35, 'washi', uv=None, rot=(90, 0, 0))]


def reamer():
    """5 degree taper, 3.4 mm at the point and 7.9 mm after 51. Diameter D sits (D - 3.4) / .0885 above the point."""
    z = np.linspace(0, 51, 14); a = np.linspace(0, 2 * math.pi, 48, endpoint=False); f = np.where(np.cos(6 * a) > .25, 1, .72); cone = guitar._loft('c', [np.c_[(1.7 + k * TAPER / 2) * f * np.cos(a), (1.7 + k * TAPER / 2) * f * np.sin(a), np.full(48, k)] for k in z], 'steel', uv=None)
    return [join('koma_reamer', [cone, cyl('sh', 3.3, 26, (0, 0, 62), 'steel', .4, segs=20), cyl('col', 7, 13, (0, 0, 79), 'brass', 1.2, segs=28), lathe('h', [(0, -47), (5, -47), (7.6, -40), (6.6, -16), (5.4, 0), (6.6, 16), (7.6, 40), (5, 47), (0, 47)], (0, 0, 79), 'wood:oak', rot=(0, 90, 0), segs=28)])]


def saw():
    """The string-slot saw. The blade hangs down from the origin with its teeth on the +y side, toward the saddle; it cuts as it is drawn up."""
    t = [q for k in np.arange(-56, 0, 1.6) for q in ((4, k), (5, k + 1.3))]
    return [join('koma_saw', [slab('b', np.array([(-3.5, 4), (-3.5, -58)] + t + [(4, 4)]), -.35, .35, 'blade', uv=None, rot=(90, 0, 90)), cyl('f', 5.4, 9, (0, 0, 7), 'brass', .8, segs=28), lathe('h', [(0, 10), (6.4, 10), (9, 22), (10, 52), (9, 82), (5, 92), (0, 94)], material='wood:mahogany')])]


def pin():
    """Bridge pin: 5.588 under the collar, narrowing .0885 for each millimetre. The collar's seat is at z = 0."""
    r = 5.588 / 2; return [join('koma_pin', [lathe('p', [(0, -16), (r - 16 * TAPER / 2 - .5, -16), (r - 15.5 * TAPER / 2, -15.5), (r, 0), (3.9, .02), (4.2, .7), (4.15, 1.9), (3.1, 3.4), (1.4, 4.1), (0, 4.2)], material='bone', segs=32), cyl('d', 1.1, .3, (0, 0, 4.12), 'urushi_black', 0, segs=20)])]


def mirror():
    """Inspection mirror: only the frame and its handle. The page draws what is seen in it."""
    q = rounded(132, 62, 14, 8); return [join('koma_mirror', [sweep('f', np.c_[q, np.full(len(q), 2.2)], 2.6, 'nickel', 10, closed=True), sweep('n', [(66, 0, 2.2), (78, -4, 3), (92, -10, 6)], [2.2, 2, 2], 'nickel'), cyl('g', 5.2, 60, (118, -20.5, 9), 'wood:oak', 1.5, rot=(83, 0, 68), segs=24)])]


def backing():
    return [join('koma_backing', [box('b', (70, 28, 20), (0, 0, 0), 'wood:oak', .8), box('j', (26, 17, 8), (0, 0, 14), 'iron', 1.5)])]


def candle():
    return [join('koma_candle', [lathe('w', [(0, 0), (11, 0), (11, 30), (9.4, 33.4), (4, 32), (0, 31.4)], material='bone'), cyl('k', .7, 7, (0, 0, 35), 'ink', 0, rot=(8, 0, 0), segs=8), lathe('d', [(0, -3), (21, -3), (24, 1.6), (22.6, 1.8), (19, -.6), (0, -.6)], material='iron')])]


def tuner():
    """One tuner seen from the back of the head. The post runs through the origin, the wood is at z = 0, the button points to +x, and the screw's ear lies on the +y side."""
    b = slab('b', guitar._bean(), -3.4, 3.4, 'nickel', bevel=2.2, loc=(28, 0, 6), rot=(90, 0, 0), smooth=70)
    ear = slab('e', np.vstack([[(-6, 5), (6, 5)], np.c_[4.3 * np.cos(q := np.linspace(0, math.pi, 13)), 12.2 + 4.3 * np.sin(q)]]), 0, 1.7, 'nickel', holes=[circle(1.35, 16, (0, 12.2))], bevel=.35, uv=None)
    return [join('koma_tuner', [box('h', (17, 14.5, 10), (0, 0, 5.2), 'nickel', 3.2, seg=5), cyl('cap', 5.4, .8, (0, 0, 10.4), 'nickel', .3, segs=32), cyl('s', 2, 20, (15, 0, 6), 'nickel', .3, rot=(0, 90, 0), segs=20), cyl('co', 3.4, 4, (10.6, 0, 6), 'nickel', .8, rot=(0, 90, 0), segs=24), b, ear, cyl('p', 3, 21, (0, 0, -10.5), 'nickel', .3, segs=20)])]


def screw():
    """8 mm screw, 1.7 mm in the core, one millimetre to the turn. The underside of its head is at z = 0."""
    a = np.linspace(0, 2 * math.pi * 7, 100); th = sweep('t', np.c_[1.05 * np.cos(a), 1.05 * np.sin(a), -7.4 + a / 2 / math.pi], .26, 'steel', 5)
    return [join('koma_screw', [lathe('c', [(0, -8), (.85, -6.6), (.85, -.4), (1.9, 0), (2.1, .5), (1.7, 1.15), (0, 1.35)], material='nickel', segs=24), th, box('x', (2.2, .45, .5), (0, 0, 1.2), 'ink', 0), box('y', (.45, 2.2, .5), (0, 0, 1.2), 'ink', 0)])]


def driver():
    return [join('koma_driver', [lathe('b', [(0, 0), (.9, 0), (2.2, 5), (2.2, 66), (0, 66)], material='steel', segs=16), cyl('f', 6.4, 10, (0, 0, 66), 'brass', 1, segs=28), lathe('h', [(0, 70), (7.4, 70), (11.5, 84), (12.5, 108), (13.4, 126), (9, 139), (0, 141)], material='wood:oak')])]


def models():
    """Name in the page -> the objects that make it up."""
    return {'koma_scrap': scrap(), 'koma_drill': drill(), 'koma_bit48': [bit('koma_bit48', 2.4, 62)], 'koma_bit30': [bit('koma_bit30', 1.5, 46, 4.8)], 'koma_awl': awl(), 'koma_square': square(), 'koma_rule': rule(), 'koma_knife': knife(), 'koma_nomi': nomi3(), 'koma_strip': strip(), 'koma_file': hfile(), 'koma_scraper': scraper(), 'koma_card': card(),
            'koma_reamer': reamer(), 'koma_saw': saw(), 'koma_pin': pin(), 'koma_mirror': mirror(), 'koma_backing': backing(), 'koma_candle': candle(), 'koma_tuner': tuner(), 'koma_screw': screw(), 'koma_driver': driver()}


def icons(out, thumb):
    """One picture for each tool in the strip."""
    O = bpy.data.objects; d = join('koma_drill_whole', [O['koma_drill'], O['koma_wheel'], O['koma_chuck'], set_down(bit('ib', 2.4, 40), -38)]); thumb(d, f'{out}/t_koma_trench.png', 20, 12)
    thumb(O['koma_file'], f'{out}/t_koma_wings.png', 25, 40, rot=(0, 62, 0)); thumb(O['koma_reamer'], f'{out}/t_koma_ream.png', 25, 15)
    x = np.linspace(-37, 37, 25); sd = slab('sd', np.vstack([np.c_[x, 10.5 - x * x / 812], [(37, 0), (-37, 0)]]), -1.6, 1.6, 'bone', bevel=.5, uv=None, rot=(0, 90, 90)); nt = box('nt', (5, 44, 9), (17, 0, 4), 'bone', .8)
    thumb(join('koma_two_bones', [sd, nt]), f'{out}/t_koma_bonefit.png', 55, 35); thumb(O['koma_tuner'], f'{out}/t_koma_tuner.png', 20, 62, rot=(0, 0, 0))


def set_down(o, z):
    o.data.transform(Matrix.Translation((0, 0, z * MM))); return o
