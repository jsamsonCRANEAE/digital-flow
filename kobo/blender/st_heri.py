"""Binding: the CAD models and tool pictures of this station.
python blender/export.py station <build> heri     writes <build>/st_heri/*.glb and t_<tool>.png      then: python sim/build_web.py <build> heri
Millimetres, z up. The body, the wedge, the strips, the tape and the cord are drawn by the page, because they change under the player's hands.
Sizes are from the specification, section 6: chisel blade 24 x 120 x 4 with a flat back, purfling cutter 60 x 22 x 14 with a half-round fence of radius 12, saw guide 60 x 40 x 100, scraper 150 x 62 x 0.8, two padded saddles 300 apart."""
from lib import *


def grip(name, y0, L, r, material='wood:oak'):
    # a turned handle that lies along +y
    y = np.linspace(0, 1, 28); a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    return sweep(name, np.c_[np.zeros(28), y0 + y * L, np.full(28, 2.)], r * (.74 + .30 * np.sin(np.clip(y * 1.12, 0, 1) * 2.6) ** 2 + .05 * np.exp(-((y - .06) / .05) ** 2)) * np.where(y > .985, .8, 1), material, prof=np.c_[np.cos(a), np.sin(a)], uv='y')


def chisel(name, w):
    # The edge is at y = 0 and the flat back lies on z = 0, so that it can rest on the side of the guitar. Bevel 25 degrees on the upper face
    t, L = 4, 120; b = t / math.tan(math.radians(25)); s = min(w * .11, 1.6); bm = bmesh.new()
    prof = [(0, 0, w / 2), (b, t, w / 2 - s * .4), (L, t, w / 2 - s), (L, 0, w / 2 - .4)]
    V = [[bm.verts.new((k * x, y, z)) for y, z, x in prof] for k in (-1, 1)]
    bm.faces.new(V[0]); bm.faces.new(V[1][::-1])
    for i in range(4): j = (i + 1) % 4; bm.faces.new((V[0][j], V[0][i], V[1][i], V[1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    p = [finish('b', bm, 'steel', uv=None), box('e', (w * .985, 7.6, .25), (0, b - 4.2, t - 1.72), 'blade', .05, rot=(25, 0, 0)),
         sweep('k', [(0, L - 2, 2), (0, L + 6, 2), (0, L + 16, 2)], np.array([5.4, 4.2, 5.]), 'steel', 14), cyl('f', 8.4, 15, (0, L + 21, 2), 'brass', .8, rot=(90, 0, 0), r2=9.4), grip('h', L + 27, 118, 12.6), cyl('r', 12.4, 6, (0, L + 139, 2), 'iron', 1, rot=(90, 0, 0)), cyl('m', 10.4, 3, (0, L + 143, 2), 'wood:oak', 1, rot=(90, 0, 0))]
    return join(name, p)


def gauge(name='heri_gauge'):
    # The purfling cutter without its fence. The blade's point is at the origin, the pull is along x, the body stands over it. The fence slides along y
    body = box('b', (60, 22, 14), (0, -7, 21), 'brass', 1.6, uv=None)
    blade = slab('k', [(-3, 0), (3, 3.2), (3, 40), (-3, 40)], -.5, .5, 'blade', uv=None, rot=(90, 0, 0))
    bars = [cyl(f'r{k}', 2.4, 62, (k * 19, -16, 21), 'steel', .5, rot=(90, 0, 0)) for k in (-1, 1)]
    return join(name, [body, blade, *bars, cyl('s', 5, 9, (0, 7, 21), 'brass', .8, rot=(90, 0, 0)), cyl('s2', 3, 6, (0, 4, 34), 'steel', .5),
                       sweep('hh', [(26, -7, 24), (40, -7, 27), (60, -7, 31), (92, -7, 37), (126, -7, 43), (131, -7, 44)], np.array([6, 9, 10.5, 11.5, 10, 6.]), 'wood:oak', 20, uv='x')])


def fence(name='heri_fence'):
    # y = 0 is the face that rides on the side. A half-round nose of radius 12 follows the waist, whose radius is 61
    a = np.linspace(-math.pi / 2, math.pi / 2, 24); nose = [(12 * math.sin(t), 12 * math.cos(t) - 12) for t in a]
    return join(name, [slab('n', nose + [(12, -20), (-12, -20)], -13, 15, 'brass', bevel=.5, uv=None), box('c', (50, 8, 14), (0, -23, 21), 'brass', 1.2, uv=None)])


def block(name='heri_block'):
    # the saw guide. Its square face is x = 0, against the blade. 40 thick, 100 long, 60 high
    return join(name, [box('a', (40, 100, 60), (20, 0, 30), 'wood:hinoki', 1.2, uv='y'), box('m', (.4, 88, 1.2), (.05, 0, 46), 'ink', 0, uv=None)])


def scraper(name='heri_scraper'):
    # stands on its lower long edge along x at z = 0, bent a little by the thumbs
    x = np.linspace(-75, 75, 31); bow = lambda q: 3.2 * (q / 75) ** 2; bm = bmesh.new(); rows = []
    for s in (-.4, .4): rows.append([[bm.verts.new((q, bow(q) + s, z)) for q in x] for z in np.linspace(0, 62, 7)])
    for k, R in enumerate(rows):
        for a, b in zip(R, R[1:]):
            for i in range(30): f = (a[i], a[i + 1], b[i + 1], b[i]); bm.faces.new(f if k == 0 else f[::-1])
    for r in (0, -1):
        for i in range(30): bm.faces.new((rows[0][r][i], rows[1][r][i], rows[1][r][i + 1], rows[0][r][i + 1]))
    for c in (0, -1):
        for a in range(6): bm.faces.new((rows[0][a][c], rows[0][a + 1][c], rows[1][a + 1][c], rows[1][a][c]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return join(name, [finish('s', bm, 'steel', 50, uv=None)])


def cradle(name='heri_cradle'):
    # two padded saddles, 80 wide and 300 apart. The body lies on z = 0
    p = []
    for s in (-1, 1): p += [box(f'w{s}', (330, 80, 22), (0, s * 150, -31), 'wood:hinoki', 2, uv='x'), box(f'f{s}', (322, 74, 20), (0, s * 150, -10.4), 'indigo', 8, seg=4, uv='x'), box(f'l{s}', (330, 14, 26), (0, s * 150, -39), 'wood:hinoki', 2, uv='x')]
    return join(name, p + [box('r', (34, 300, 14), (0, 0, -36), 'wood:hinoki', 2, uv='y')])


def ball(name='heri_ball'):
    # 20 m of soft cotton cord, 4 thick, wound into a ball
    p, R = [], 31
    for k in range(6):
        t = np.linspace(0, 2 * math.pi, 26, endpoint=False); a = math.pi * k / 6; c = np.c_[np.cos(t), np.sin(t), .10 * np.sin(3 * t)] * (R + 1.6 * (k % 3)); rot = np.array(Euler((a, .7 * k, 1.1 * k)).to_matrix())
        for d in (-1, 0, 1): n = rot[:, 2]; p.append(sweep(f'c{k}{d}', c @ rot.T + n * d * 6.5 + (0, 0, R + 3), 2, 'cotton', 5, closed=True, uv=None))
    tail = np.linspace(0, 1, 30); p.append(sweep('t', np.c_[28 + 70 * tail, -14 * np.sin(tail * 5), np.full(30, 2.)], 2, 'cotton', 7, uv=None)); p.append(lathe('core', [(0, 6), (24, 14), (R, R + 3), (24, 2 * R - 8), (0, 2 * R)], (0, 0, 0), 'cotton', segs=24)); return join(name, p)


def roll(name='heri_roll'):
    # binding tape, 19 wide, lying flat
    return join(name, [lathe('t', [(38, 0), (46, 0), (46, 19), (38, 19)], material='kerf', segs=48), lathe('t2', [(26, .4), (44, .4), (44, 18.6), (26, 18.6)], material='wood:maple', segs=48)])


def models():
    """Name in the page -> the objects that make it up. Each arrives as kit.live.<name>."""
    return {o.name: [o] for o in (chisel('heri_chisel', 24), chisel('heri_six', 6), gauge(), fence(), block(), scraper(), cradle(), ball(), roll())}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    O = bpy.data.objects
    thumb(O['heri_chisel'], f'{out}/t_heri_lip.png', 24, 30, rot=(-104, 0, 0))
    # the wedge half let into a piece of the dark side
    v = lambda w0, w1, y0, y1: [(-w1 / 2, y0), (w1 / 2, y0), (w0 / 2, y1), (-w0 / 2, y1)]
    side = [slab('a', [(-26, -50), (-7, -50), (-10, 50), (-26, 50)], 0, 9, 'wood:rosewood', bevel=.4, uv='x'), slab('b', [(7, -50), (26, -50), (26, 50), (10, 50)], 0, 9, 'wood:rosewood', bevel=.4, uv='x'), box('c', (52, 100, 7), (0, 0, -3.5), 'wood:mahogany', .5, uv='x')]
    thumb(join('icon_graft', side + [slab('w', v(20, 14, -14, 86), 1, 10.5, 'wood:maple', bevel=.4, uv='y')]), f'{out}/t_heri_graft.png', 24, 48, rot=(28, 0, 0))
    g = join('icon_gauge', [gauge('g'), move(fence('f'), (0, -9, 0))]); thumb(g, f'{out}/t_heri_ledge.png', 24, 30, rot=(0, 66, 0))
    s = [sweep(f's{i}', np.c_[np.linspace(-80, 80, 40), 10 * np.sin(np.linspace(-1.6, 1.6, 40)) + i * 6.6, np.full(40, 3.2)], None, 'wood:maple', prof=np.array([(-3.1, -3.1), (3.1, -3.1), (3.1, 3.1), (-3.1, 3.1)]), uv='x') for i in range(3)]
    b = ball('b'); move(b, (0, 50, 0)); thumb(join('icon_bind', [b, *s]), f'{out}/t_heri_cord.png', 18, 48, rot=(0, 0, 62))
    # the card and one curl of maple lifting from its edge
    q = np.linspace(0, 1, 70); r = 15 - 7 * q; A = q * 4.4 * math.pi
    curl = sweep('u', np.c_[np.full(70, 0.) + 6 * q, -15 + r * np.cos(A), 16 + r * np.sin(A) - 14], None, 'wood:maple', prof=np.array([(-.35, -11), (.35, -11), (.35, 11), (-.35, 11)]), up=(1, 0, 0), uv='x')
    thumb(join('icon_scrape', [scraper('sc'), curl]), f'{out}/t_heri_scrape.png', 32, 20, rot=(0, 62, 0))
