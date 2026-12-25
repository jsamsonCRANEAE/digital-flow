"""The neck blank: the CAD models and tool pictures of this station.
python blender/export.py station <build> kasagi     writes <build>/st_kasagi/*.glb and t_<tool>.png      then: python sim/build_web.py <build> kasagi
Millimetres, z up. Sizes are from section 7 of the specification: most are our estimate, the rod and the inserts are from the makers' listings (as search snippets)."""
from lib import *


def tube(name, path, r, m, segs=14):
    return sweep(name, path, r, m, segs)


def bevel():
    """Sliding bevel, jiyugane. The pivot is the origin and stands along z. The stock lies to -x, the blade to +x."""
    wood = [box('s', (104, 9, 7.6), (-46, 0, s * 5.2), 'wood:rosewood', 1.2, uv='x') for s in (1, -1)]
    stock = join('kasagi_bevel_stock', wood + [box('e', (7, 9.6, 18.6), (7, 0, 0), 'brass', .8), box('t', (6, 9.6, 18.6), (-100, 0, 0), 'brass', .8), cyl('p', 5.4, 20.6, (0, 0, 0), 'brass', .8), box('w', (16, 4, 4), (0, 0, 12), 'brass', 1.2)])
    a = np.linspace(math.pi / 2, 3 * math.pi / 2, 12)
    blade = slab('kasagi_bevel_blade', [(124, -8), (132, 8)] + [(-14 + 8 * math.cos(t), 8 * math.sin(t)) for t in a], -.75, .75, 'steel', holes=[rounded(74, 5.2, 2.5) + np.array([26, 0])], uv=None)
    return stock, blade


def clamp():
    """Bar clamp. The bar lies along x on the bench and the jaws stand up from it. The fixed jaw presses toward +x at x = 0."""
    bar = join('kasagi_clamp', [box('b', (330, 25, 6), (118, 0, 3), 'steel_dark', 1), box('j', (15, 25, 96), (-7.5, 0, 48), 'iron', 2.5), box('r', (26, 9, 60), (-19, 0, 24), 'iron', 2.5), box('p', (4, 30, 34), (2, 0, 62), 'wood:maple', 1), *[box('n', (1.2, 25.2, 1), (60 + 12 * k, 0, 6), 'iron', 0) for k in range(17)]])
    # the sliding jaw: its nose is the origin's plane, the screw runs along x through z = 62
    jaw = join('kasagi_slide', [box('j', (20, 25, 84), (52, 0, 42), 'iron', 3), cyl('n', 12, 34, (52, 0, 62), 'iron', 2, rot=(0, 90, 0)), box('f', (34, 16, 14), (60, 0, 13), 'iron', 3)])
    ring = [cyl('t', 6 + .9 * (k % 2), 2.2, (22 + 2.2 * k, 0, 0), 'steel', 0, rot=(0, 90, 0), segs=20) for k in range(46)]
    grip = lathe('g', [(0, 122), (9, 122), (13, 128), (15.2, 150), (14.4, 180), (15.6, 206), (13, 216), (0, 217)], material='wood:oak', rot=(0, 90, 0))
    flutes = [box('fl', (74, 1.1, 2.2), (170, 15 * math.cos(a), 15 * math.sin(a)), 'wood:walnut', .3, rot=(math.degrees(a), 0, 0)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
    screw = join('kasagi_screw', ring + flutes + [cyl('s', 5.5, 116, (70, 0, 0), 'steel', .4, rot=(0, 90, 0)), cyl('p', 13, 6, (5, 0, 0), 'steel_dark', 1.5, rot=(0, 90, 0)), cyl('q', 7, 12, (13, 0, 0), 'steel_dark', 2, rot=(0, 90, 0)), cyl('c', 9.5, 5, (121, 0, 0), 'brass', 1, rot=(0, 90, 0)), grip])
    return bar, jaw, screw


def jakuri():
    """Grooving plane, kikai jakuri. The sole is z = 0 beside the iron, the iron cuts at the origin, and it is pulled toward -y."""
    body = slab('b', [(-13, -128), (22, -128), (22, 112), (-13, 112)], 3, 44, 'wood:oak', bevel=2.2, holes=[[(-4.2, -6), (4.2, -6), (4.2, 26), (-4.2, 26)][::-1]])
    runner = box('r', (5.6, 236, 12), (0, -8, 0), 'steel_dark', .5)
    iron = box('i', (6.35, 92, 5), (0, 30, 38), 'steel', .5, rot=(48, 0, 0)); edge = box('e', (6.3, 10, 4.6), (0, 2.2, 1.6), 'blade', .3, rot=(48, 0, 0)); wedge = box('w', (6.2, 70, 6), (0, 21, 44), 'wood:maple', .8, rot=(48, 0, 0))
    fence = [box('f', (4, 236, 30), (-32.2, -8, -4), 'steel', 1), *[cyl('a', 3.4, 70, (-8, y, 26), 'steel', .5, rot=(0, 90, 0)) for y in (-86, 70)], *[cyl('n', 7.5, 7, (-22, y, 26), 'brass', 1, rot=(0, 90, 0)) for y in (-86, 70)], *[box('k', (6, 16, 32), (-32.2, y, 18), 'steel', 1.2) for y in (-86, 70)]]
    stop = [box('s', (5, 60, 8), (26.6, -46, 4), 'brass', .8), box('g', (3.4, 12, 34), (26.4, -46, 22), 'brass', .6), cyl('h', 6.5, 5, (26, -46, 47), 'brass', .8), cyl('t', 2.4, 14, (26, -46, 41), 'brass', .3)]
    return join('kasagi_jakuri', [body, runner, iron, edge, wedge, *fence, *stop])


def rod():
    """The truss rod, along x from its plain end, top at z = 0: a flat bar over a round one, welded at one end, with the nut at the other."""
    ring = [cyl('t', 2.7 + .35 * (k % 2), 1, (298 + k, 0, -6.6), 'brass', 0, rot=(0, 90, 0), segs=16) for k in range(12)]
    return join('kasagi_rod', [box('f', (330, 6.2, 3.1), (165, 0, -1.6), 'steel', .3), cyl('r', 2.55, 330, (165, 0, -6.6), 'steel', .3, rot=(0, 90, 0)), box('e', (11, 6.2, 9.4), (5.5, 0, -4.75), 'steel_dark', .6), box('n', (24, 9.4, 9.4), (320, 0, -4.75), 'steel_dark', .9), cyl('h', 4.6, 30, (347, 0, -4.75), 'brass', .7, rot=(0, 90, 0)), cyl('k', 2.3, .4, (362.05, 0, -4.75), 'ink', 0, rot=(0, 90, 0), segs=6), *ring])


def hardware():
    """Bolt, washer, insert and dowel. The bolt points to -z and its head stands on z = 0."""
    th = [cyl('t', 2.7 + .4 * (k % 2), .65, (0, 0, -38 + .65 * k), 'steel', 0, segs=18) for k in range(58)]
    head = lathe('h', [(2.5, .8), (2.5, 6.35), (4.3, 6.35), (4.75, 5.9), (4.75, 0), (0, 0)], material='steel_dark', segs=36)
    bolt = join('kasagi_bolt', [head, cyl('x', 2.5, .3, (0, 0, .9), 'ink', 0, segs=6), *th])
    washer = lathe('kasagi_washer', [(3.5, 0), (9.2, 0), (9.5, .3), (9.5, 1.2), (9.2, 1.5), (3.5, 1.5), (3.5, 0)], material='steel', segs=48)
    ins = join('kasagi_insert', [lathe('i', [(3.2, 0), (4.1, 0), (4.1, 12.7), (3.2, 12.7), (3.2, 0)], material='brass', segs=32), *[lathe('w', [(4, z), (4.75, z + .5), (4, z + 1)], material='brass', segs=32) for z in np.arange(.8, 11.5, 1.6)]])
    dowel = slab('kasagi_dowel', [(6.35 * math.cos(a) * (.8 if abs(a - math.pi / 2) < .13 else 1), 6.35 * math.sin(a) * (.8 if abs(a - math.pi / 2) < .13 else 1)) for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)], 0, 60, 'wood:maple', bevel=.8, uv='z')
    return bolt, washer, ins, dowel


def key():
    """A 4 mm hex key. The long arm is the handle and turns about z, the short arm goes down into the bolt."""
    p = [(0, 0, 0), (0, 0, 26)] + [(7 - 7 * math.cos(a), 0, 26 + 7 * math.sin(a)) for a in np.linspace(.2, math.pi / 2, 7)] + [(78, 0, 33)]
    return sweep('kasagi_key', p, 2.45, 'steel_dark', 6, up=(0, 1, 0))


def brace():
    """Kuriko: the chuck is at the origin, the crank turns about z with a sweep of 200."""
    th = np.linspace(0, math.pi / 2, 8); P = [(0, 0, 44), (0, 0, 84)] + [(18 - 18 * math.cos(a), 0, 84 + 18 * math.sin(a)) for a in th[1:]] + [(82, 0, 102)] + [(82 + 18 * math.sin(a), 0, 120 - 18 * math.cos(a)) for a in th[1:]] + [(100, 0, 226)] + [(82 + 18 * math.cos(a), 0, 226 + 18 * math.sin(a)) for a in th[1:]] + [(18, 0, 244)] + [(18 - 18 * math.sin(a), 0, 262 - 18 * math.cos(a)) for a in th[1:]] + [(0, 0, 306)]
    crank = sweep('c', P, 5.4, 'steel', 14, up=(0, 1, 0))
    chuck = lathe('k', [(0, 0), (7, 0), (10.5, 14), (12.5, 30), (12.5, 44), (9, 50), (0, 50)], material='steel_dark'); rings = [cyl('r', 12.9, 1, (0, 0, z), 'steel', .2) for z in (32, 35, 38, 41)]
    grip = lathe('g', [(6, 128), (12, 130), (14.5, 150), (15.4, 173), (14.5, 196), (12, 216), (6, 218)], (100, 0, 0), 'wood:keyaki'); head = lathe('h', [(0, 304), (12, 304), (15, 312), (36, 322), (40, 331), (36, 340), (18, 345), (0, 346)], material='wood:keyaki')
    return join('kasagi_brace', [crank, chuck, *rings, grip, head])


def bit():
    """10 mm brad-point bit, point at the origin."""
    n = 90; z = np.linspace(4, 78, n); V = []; m = 28; bm = bmesh.new(); rows = []
    for zz in z:
        t0 = zz / 34 * 2 * math.pi; row = []
        for k in range(m):
            a = 2 * math.pi * k / m; f = abs(((a + math.pi / 2) % math.pi) - math.pi / 2); r = 5 if f > .95 else 2.6 + 2.4 * (f / .95) ** 2.4; row.append(bm.verts.new((r * math.cos(a + t0), r * math.sin(a + t0), zz)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(m): bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    return join('kasagi_bit', [finish('b', bm, 'steel', 40, None), lathe('p', [(0, 0), (1.1, 2.4), (1.2, 4.2), (0, 4.4)], material='steel', segs=16), *[box('s', (1.4, .8, 1.6), (s * 4.2, 0, 3.6), 'blade', .2) for s in (1, -1)], cyl('k', 5, 44, (0, 0, 98), 'steel', .8)])


def awl():
    return join('kasagi_awl', [lathe('t', [(0, 0), (1.5, 26), (1.7, 50), (0, 50)], material='steel', segs=4, smooth=0), cyl('f', 5.2, 7, (0, 0, 46), 'brass', .8), lathe('h', [(0, 48), (4.6, 48), (6.4, 70), (6.8, 130), (5.6, 200), (0, 201)], material='wood:hinoki')])


def square():
    """A small square that stands on the wood. The edge you sight along is x = 0, the blade stands up from it to +x."""
    return join('kasagi_square', [box('b', (15, 1.4, 78), (7.5, 0, 39), 'steel', .3), box('s', (50, 11, 13), (25, 0, 6.5), 'wood:rosewood', 1, uv='x'), box('p', (50, 11.4, 1.6), (25, 0, .8), 'brass', .3), *[cyl('d', 1.6, 11.8, (x, 0, 7.4), 'brass', .2, rot=(90, 0, 0)) for x in (5, 11)]])


def body():
    """The neck end of the body, cut open behind the block. In the neck's own axes with the joint at x = 0: the slot is 19.1 wide and 27 deep, down to 67."""
    m = 'wood:mahogany'; y = np.linspace(-92, 92, 33); bow = lambda q: 5.5 * (q / 92) ** 2
    rim = lambda n, x0, x1, z0, z1, mt, hole=0: join(n, [sweep('q', [(bow(q) + (x0 + x1) / 2, q, (z0 + z1) / 2) for q in y if (q < 0) == left and abs(q) >= hole - 1e-6 or abs(q) < 1e-6 and not hole] + [], None, mt, prof=np.array([(-(z1 - z0) / 2, -(x1 - x0) / 2), ((z1 - z0) / 2, -(x1 - x0) / 2), ((z1 - z0) / 2, (x1 - x0) / 2), (-(z1 - z0) / 2, (x1 - x0) / 2)]), up=(1, 0, 0), uv='y') for left in (True, False)])
    y = np.r_[np.linspace(-92, -9.55, 17), np.linspace(9.55, 92, 17)]
    side = rim('side', 0, 2.2, -98, -2.9, 'wood:rosewood', 9.5)
    low = box('l', (2.2, 19.2, 31), (1.1, 0, -82.5), 'wood:rosewood', 0, uv='y')
    block = [box('a', (38.4, 40.4, 95), (22, s * 29.8, -50.4), m, .6, uv='z') for s in (1, -1)] + [box('c', (14.2, 19.4, 95), (34.1, 0, -50.4), m, 0, uv='z'), box('d', (26, 19.4, 30.8), (14.2, 0, -82.6), m, 0, uv='z')]
    out = [(bow(q), q) for q in np.linspace(-92, 92, 33)]
    top = [slab('t', [(bow(q), q) for q in np.linspace(s * 5, s * 92, 17)] + [(52, s * 92), (52, s * 5)], -2.9, 0, 'wood:sitka', bevel=.2, uv='x') for s in (1, -1)] + [box('t2', (18, 10.2, 2.9), (43, 0, -1.45), 'wood:sitka', 0, uv='x')]
    back = slab('b', out + [(52, 92), (52, -92)], -101, -98, 'wood:rosewood', bevel=.2, uv='x')
    line = [box('n', (6, 38, 12), (7.4, s * 70, -9), 'wood:maple', 1, uv='y') for s in (1, -1)]
    holes = [cyl('h', 3.4, .3, (41.3, 0, z), 'ink', 0, rot=(0, 90, 0)) for z in (-24, -54)]
    return join('kasagi_body', [side, low, *block, *top, back, *holes])


def vice():
    """Two jaws with wooden screws. The work, 23 thick, stands up through the origin: thickness along x, width along y."""
    jaws = [box('j', (34, 176, 84), (s * 28.8, 0, 0), 'wood:oak', 5, uv='y') for s in (1, -1)] + [box('l', (3, 150, 78), (s * 13.2, 0, 0), 'felt', .6) for s in (1, -1)]
    out = []
    for y in (-66, 66):
        out += [cyl('s', 9.5, 150, (8, y, 8), 'wood:maple', 1, rot=(0, 90, 0))] + [cyl('t', 10.4, 2, (48 + 5 * k, y, 8), 'wood:maple', .6, rot=(0, 90, 0)) for k in range(7)]
        out += [lathe('h', [(0, 0), (15, 0), (19, 5), (19, 26), (15, 32), (0, 32)], (-52, y, 8), 'wood:keyaki', rot=(0, -90, 0))]
    return join('kasagi_vice', jaws + out)


def heel_icon():
    m = 'wood:mahogany'; parts = [box('a', (60, 60, 23), (0, 40, -11.5), m, .6, uv='y')] + [box('h', (60, 60, 22.8), (0, 40, -34.5 - 23 * k), m, .6, uv='y') for k in range(3)]
    return join('icon_tenon', parts + [box('t', (19, 26, 58), (0, -2, -38), m, .5, uv='y'), *[cyl('b', 4.6, 1, (0, -15, z), 'brass', .2, rot=(90, 0, 0)) for z in (-24, -54)]])


def models():
    """Name in the page -> the objects that make it up. Names begin with kasagi_ and arrive as kit.live.<name>."""
    M = [*bevel(), *clamp(), jakuri(), rod(), *hardware(), key(), brace(), bit(), awl(), square(), body(), vice(), box('kasagi_stop', (90, 40, 40), (0, 0, 20), 'wood:maple', 2, uv='x')]
    return {o.name: [o] for o in M}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    O = bpy.data.objects; T = lambda n: f'{out}/t_kasagi_{n}.png'
    b, s = bevel(); b = join('icon_bevel', [move(b, rot=(0, 0, -104)), s]); thumb(b, T('scarf'), 0, 78, rot=(0, 0, 60))
    a, j, k = clamp(); j.location.x = .06; k.location = (.06, 0, .062); thumb(join('icon_clamp', [a, j, k]), T('splice'), 25, 15, rot=(0, 90, 0))
    thumb(O['kasagi_jakuri'], T('groove'), -40, 38); thumb(heel_icon(), T('tenon'), 25, 24, rot=(-90, 0, 0)); O['kasagi_bit'].location = (0, 0, 0)
    q, r = brace(), bit(); r.location.z = -.112; thumb(join('icon_brace', [q, r]), T('peg'), 0, 8)
