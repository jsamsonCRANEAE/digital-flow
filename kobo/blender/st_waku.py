"""The rim: the CAD models and tool pictures of this station.
python blender/export.py station <build> waku     writes <build>/st_waku/*.glb and t_<tool>.png      then: python sim/build_web.py <build> waku
Millimetres, z up. The sides, the blocks, the linings and the cloth are drawn by the page, because they change under the player's hands. Sizes from the specification.
The mould lies in the body's own axes: x across the guitar, y from the neck (0) to the tail (-495), here z from 0 to 60. A clamp hangs its jaws down (-z), its fixed pad faces -y at y = 0. A peg bites with z = 0 on the edge: the outside of the side is at y = 0, the inside of the lining at y = 8.1."""
from lib import *
from lib import _place
from game.core import geometry as G
import tools


def prism(name, poly, x0, x1, material, bevel=0, uv='y'):
    """A side view, [(y, z), ...], carried straight across from x0 to x1."""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in poly]; b = [bm.verts.new((x1, y, z)) for y, z in poly]; n = len(poly); bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=.5, affect='EDGES')
    return finish(name, bm, material, uv=uv)


def mould():
    # two halves, 60 high, walls 45, bolted at neck and tail. Behind both blocks the wall is only 22 thick and flat, so that a clamp can reach over it
    o = np.array(G.outline(240)); inn = offset(o, -.15); out = offset(o, -45); near = np.abs(out[:, 0]) < 58
    out[:, 1] = np.where(near & (out[:, 1] > -100), np.minimum(out[:, 1], 22), np.where(near, np.maximum(out[:, 1], -517), out[:, 1])); p = []
    for s in (1, -1):
        i = inn[inn[:, 0] * s > .2]; u = out[out[:, 0] * s > .2]; i = i[np.argsort(-np.arctan2(i[:, 0] * s, -(i[:, 1] + 247)))]; u = u[np.argsort(np.arctan2(u[:, 0] * s, -(u[:, 1] + 247)))]
        poly = np.vstack([i[::1], u[::1]]); poly[0, 0] = poly[len(i) - 1, 0] = s * .25; poly[len(i), 0] = poly[-1, 0] = s * .25
        for k, (z0, z1) in enumerate(((0, 19.7), (20, 39.7), (40, 60))): p.append(slab('m', poly, z0, z1, 'wood:maple' if k == 1 else 'wood:hinoki', bevel=.7))
    for y, s in ((22, 1), (-517, -1)): p += [box('latch', (44, 3, 26), (0, y + s * 1.4, 30), 'brass', .8), *[cyl('b', 4, 5, (x, y + s * 4, 30), 'steel_dark', .8, rot=(90, 0, 0), segs=6) for x in (-14, 14)]]
    return join('waku_mould', p)


def spreader():
    # an 8 mm threaded rod along x with a wooden hand nut in the middle. The two pads are models of their own
    r = [(4, x) if k % 2 else (3.5, x) for k, x in enumerate(np.arange(-92, 92.1, 1.25))]
    n = np.linspace(0, 2 * math.pi, 48, endpoint=False); wheel = slab('w', np.c_[(23 + 1.6 * np.cos(8 * n)) * np.cos(n), (23 + 1.6 * np.cos(8 * n)) * np.sin(n)], -9, 9, 'wood:keyaki', bevel=2, uv='x', rot=(0, 90, 0))
    return [join('waku_rod', [lathe('r', [(0, -92)] + r + [(0, 92)], (0, 0, 0), 'steel', rot=(0, 90, 0), segs=20, smooth=60)]), join('waku_wheel', [wheel, *[cyl('c', 9, 8, (s * 12, 0, 0), 'brass', 1, rot=(0, 90, 0), segs=6) for s in (-1, 1)]])]


def pad():
    # one pad, its cork face follows the outside of the waist from the inside. Origin where the rod ends, +x toward the side. The waist bows toward the pad with a radius of about 62
    t = np.linspace(-30, 30, 21); face = 28 + 62 - np.sqrt(62 ** 2 - t ** 2); poly = np.vstack([np.c_[face, t], [(20, 30), (4, 16), (0, 12), (0, -12), (4, -16), (20, -30)]]); cork = np.vstack([np.c_[face + 3, t], np.c_[face, t][::-1]])
    return join('waku_pad', [slab('p', poly, -45, 45, 'wood:maple', bevel=1.2, uv='y'), slab('c', cork, -44, 44, 'rope', bevel=.4)])


def clamp():
    # an aluminium bar clamp of 300, jaws reaching 80 below the bar. The fixed jaw belongs to the bar, the other jaw slides, the screw turns
    jaw = lambda n, s: prism(n, [(0, 12), (s * 24, 12), (s * 24, -14), (s * 13, -94), (0, -94)][::s], -7, 7, 'iron', 1.6, uv='z')
    a = join('waku_bar', [box('b', (9, 300, 19), (0, -124, 0), 'steel', .8, uv='y'), jaw('f', 1), box('w', (30, 7, 28), (0, -3.6, -80), 'wood:maple', 1, uv='z'), *[box('n', (9.4, 1.2, 4), (0, -30 - 14 * k, 9), 'steel_dark', 0) for k in range(16)]])
    b = join('waku_jaw', [jaw('j', -1), box('s', (17, 26, 29), (0, -11, 0), 'iron', 2), cyl('n', 9, 16, (0, -9, -80), 'iron', 1.5, rot=(90, 0, 0))])
    r = [(5.5, y) if k % 2 else (4.7, y) for k, y in enumerate(np.arange(8, 92, 1.8))]; q = np.linspace(0, 1, 18)
    c = join('waku_screw', [lathe('t', [(0, 6)] + r + [(0, 92)], (0, 0, 0), 'steel', rot=(90, 0, 0), segs=18, smooth=60), cyl('p', 12, 6, (0, -3, 0), 'steel_dark', 1, rot=(90, 0, 0)), lathe('h', np.c_[np.where((q == 0) | (q == 1), 0, 11 + 3.4 * np.sin(q * 2.9)), 92 + q * 82], (0, 0, 0), 'wood:oak', rot=(90, 0, 0), segs=24)] + [cyl('v', 1.6, 4, (0, -178, 0), 'steel', .3)])
    return [a, b, c]


def plane(name='waku_plane'):
    # a small wooden plane, sole 150 x 45 at z = 0, blade 36 coming through at y = 0. It is pulled toward -y
    body = prism('d', [(-62, 0), (88, 0), (88, 24), (-62, 24)], -22.5, 22.5, 'wood:oak', 1.4); hole = prism('h', [(-.7, -1), (6, -1), (38, 25), (-12, 25), (-2, 8)], -18.4, 18.4, 'wood:oak'); m = body.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = hole
    with bpy.context.temp_override(active_object=body, object=body): bpy.ops.object.modifier_apply(modifier='cut')
    bpy.data.objects.remove(hole); uv_wood(body, 'y'); body.data.polygons.foreach_set('use_smooth', [False] * len(body.data.polygons)); [body.data.attributes.remove(q) for q in [body.data.attributes.get('custom_normal')] if q]
    t = math.tan(math.radians(39)); d = lambda y, z, o: (y + o * .63, z - o * .78)
    iron = prism('i', [(0, .1), (62, 62 * t), (62 + 3.4, 62 * t - 4.2), (6.6, .1)], -18, 18, 'steel_dark', .25); chip = prism('c', [(4, 5.2), (42, 42 * t + 2.6), (43.6, 42 * t + .3), (5, 3.6)], -17, 17, 'blade', .25)
    return join(name, [body, iron, chip, cyl('p', 2, 41, (0, 10, 19.5), 'steel', .3, rot=(0, 90, 0))])


def peg(name='waku_peg'):
    # wooden clothes-peg, 75 x 10 x 12, opened to the 8.1 mm of a side and its lining. A red rubber band doubles the spring
    def half(s, y0, y1):
        poly = [(y0, -14), (y0, 2), (y0 + s * .9, 12), (y0, 20), (y1, 61), (y1 - s * 3.8, 61), (y0 - s * 5.6, 22), (y0 - s * 5.4, -6), (y0 - s * 2.4, -14)]
        return prism('h', poly[::-1] if s > 0 else poly, -5, 5, 'wood:hinoki', .5, uv='z')
    q = np.linspace(0, 6 * math.pi, 40); coil = sweep('s', np.c_[np.linspace(-4.2, 4.2, 40), 4.05 + 3.2 * np.cos(q), 24 + 3.2 * np.sin(q)], .75, 'steel', 6)
    legs = [sweep('l', [(4.2, 4.05, 27), (5.6, 4.05 + s * 5, 24), (5.4, 4.05 + s * 9.6, 14), (-5.4, 4.05 + s * 9.6, 14)], .75, 'steel', 6) for s in (-1, 1)]
    band = [sweep('r', np.c_[rounded(12.6, 20.4, 4), np.full(24, 6.2 + 1.7 * k)] + np.array([0, 4.05, 0]), .95, 'red', 6, closed=True) for k in range(2)]
    return join(name, [half(1, 0, 2.4), half(-1, 8.1, 5.7), coil, *legs, *band])


def mitre():
    # the saw runs along y through two hinoki walls. Four strips lie side by side along x on a floor whose hard stop strips leave .4 mm of skin. A pin 6.35 from the slot finds the last cut
    w = [box('w', (129.2, 13, 34), (s * 65.4, t * 37, 17 - 6), 'wood:hinoki', 1, uv='x') for s in (-1, 1) for t in (-1, 1)]
    return join('waku_mitre', [box('f', (260, 87, 14), (0, 0, -13), 'wood:hinoki', 1.2, uv='x'), box('i', (260, 61, 6), (0, 0, -3.05), 'wood:maple', .3, uv='x'), *w, *[box('s', (34, 3.4, 1), (0, t * 31.6, .0), 'brass', .2) for t in (-1, 1)], cyl('p', .55, 14, (-6.35, -30.4, 6), 'steel', .1, segs=10), box('h', (260, 14, 12), (0, -46, -22), 'wood:hinoki', 1, uv='x')])


def pot():
    # a jar of hide glue standing in a copper water bath, on a wooden stand, with a thermometer
    bath = [(0, 6), (44, 6), (47, 9), (48.5, 58), (50, 60), (48, 61), (46.6, 59), (45, 11), (43, 8.4), (0, 8.4)]; jar = [(0, 10), (27, 10), (30, 14), (31, 62), (32.4, 66), (30.6, 67.4), (28.6, 65), (28, 16), (25, 13), (0, 13)]
    ears = [sweep('e', np.c_[s * (48 + 9 * np.sin(np.linspace(0, math.pi, 12))), np.linspace(-13, 13, 12), np.full(12, 50.)], 2.4, 'copper', 10) for s in (-1, 1)]
    return join('waku_pot', [lathe('b', bath, material='copper', segs=56, smooth=50), lathe('j', jar, material='ceramic', segs=48, smooth=50), cyl('w', 45.6, .6, (0, 0, 49), 'glass', 0, segs=40), *ears, box('st', (112, 112, 5), (0, 0, 2.6), 'wood:keyaki', 1.4, uv='x'),
                             cyl('t', 2.6, 96, (38, 8, 66), 'glass', 1, rot=(9, 6, 0), segs=12), cyl('q', .9, 62, (37, 7.4, 52), 'red', .2, rot=(9, 6, 0), segs=8), cyl('k', 3.3, 8, (42.8, 1, 113), 'brass', 1, rot=(9, 6, 0), segs=12)])


def square():
    return join('waku_square', [box('b', (17, .9, 92), (8.5, 0, 46), 'steel', .1, uv=None), box('s', (17, 13, 13), (8.5, 0, -6.5), 'wood:ebony', 1, uv='x'), box('t', (17.4, 13.4, 1.6), (8.5, 0, -.8), 'brass', .3)])


def brush():
    y = np.linspace(0, 1, 20)
    return join('waku_brush', [sweep('b', [(0, 0, 0), (0, 0, 7), (0, 0, 22)], [1.0, 1.05, .9], 'rope', prof=np.array(rounded(19, 7, 2.6)), up=(1, 0, 0)), sweep('f', [(0, 0, 21), (0, 0, 37)], [1, 1], 'copper', prof=np.array(rounded(20, 8, 2.4)), up=(1, 0, 0)), sweep('h', np.c_[np.zeros(20), np.zeros(20), 36 + y * 118], 5.4 * (1 + .3 * np.sin(y * 3.2) ** 2 - .35 * y), 'wood:oak', uv='z')])


def chisel(w, name, T=3.6):
    # flat back at y = 0, the edge along x at z = 0, the bevel of 28 degrees on the +y side, handle up +z. A thin layer of hard steel on the back, as on a Japanese chisel
    k = 1 / math.tan(math.radians(28)); y = np.linspace(0, 1, 22); m = T / 2
    return join(name, [prism('b', [(0, .1), (T, T * k), (T, 56), (T * .8, 66), (.2, 66)], -w / 2, w / 2, 'steel_dark', .15), prism('e', [(-.03, 0), (1.1, 1.1 * k), (1.1, 40), (-.03, 44)], -w / 2 - .01, w / 2 + .01, 'blade', 0), sweep('n', np.c_[np.zeros(9), np.full(9, m), np.linspace(63, 118, 9)], np.array([1, .8, .62, .56, .54, .54, .56, .62, .7]), 'steel_dark', prof=np.array(rounded(max(5.6, w * .62), 5, 1.8)), up=(0, 1, 0)),
                       cyl('f', 8.2, 22, (0, m, 126), 'steel', .8, r2=9.6), lathe('h', np.c_[np.where((y == 0) | (y == 1), 0, 9.8 + 3 * np.sin(np.clip(y * 1.2, 0, 1) * math.pi / 2) - 1.4 * np.clip(y - .8, 0, 1) * 5 * .5), 136 + y * 104], (0, m, 0), 'wood:oak'), cyl('r', 12.4, 7, (0, m, 233), 'iron', 1)])


def bench_hook():
    # a hinoki board with a fence at the far side: what the loose block lies on while it is sawn
    return join('waku_hook', [box('b', (190, 150, 16), (0, 0, -8), 'wood:hinoki', 1.4, uv='x'), box('f', (190, 20, 20), (0, 64, 10), 'wood:hinoki', 1.4, uv='x'), box('l', (190, 18, 16), (0, -66, -24), 'wood:hinoki', 1.4, uv='x')])


def models():
    """Name in the page -> the objects that make it up."""
    card = slab('waku_card', rounded(85.6, 54, 3.2), 0, .76, 'indigo', bevel=.1, uv=None)
    return {o.name: [o] for o in (mould(), *spreader(), pad(), *clamp(), plane(), peg(), mitre(), pot(), square(), brush(), bench_hook(), chisel(12, 'waku_nomi'), chisel(6, 'waku_fine'), card)}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    a, b, c = clamp(); b.location = (0, -.066, 0); c.location = (0, -.058, -.080); bpy.context.view_layer.update()
    for o in (b, c): o.data.transform(o.matrix_world); o.matrix_world.identity()
    blk = box('k', (60, 56, 78), (0, -30, -52), 'wood:mahogany', 1, uv='x'); thumb(join('icon_block', [a, b, c, blk]), f'{out}/t_waku_block.png', 128, 22)
    thumb(plane('icon_trim'), f'{out}/t_waku_trim.png', 35, 45, rot=(90, 0, 0))
    q = np.linspace(0, 5.2 * math.pi, 150); r = 9 + q * .95; roll = sweep('r', np.c_[r * np.cos(q), r * np.sin(q), np.zeros(150)], 1, 'cotton', prof=np.array([(-.35, -9), (.35, -9), (.35, 9), (-.35, 9)]), up=(0, 0, 1)); tail = sweep('t', [(25 - .2 * k, -3 - 6 * k, -.02 * k * k) for k in range(12)], 1, 'cotton', prof=np.array([(-.35, -9), (.35, -9), (.35, 9), (-.35, 9)]), up=(0, 0, 1)); thumb(join('icon_tape', [roll, tail]), f'{out}/t_waku_tape.png', 20, 48, rot=(0, 0, 0))
    thumb(peg('icon_pinch'), f'{out}/t_waku_pinch.png', 62, 12)
    n = chisel(6, 'i6'); n.data.transform(Matrix.Translation((0, -.004, .008))); bl = [box('l', (5.15, 6, 15), ((k - 3) * 6.35, 0, 0), 'wood:mahogany', .3, uv='x') for k in range(7) if k != 3] + [box('w', (45, .5, 15), (0, 3.1, 0), 'wood:mahogany', 0, uv='x'), box('p', (5.15, 6, 10), (0, 0, -2.5), 'wood:mahogany', .2, uv='x')]; thumb(join('icon_pocket', [n, *bl]), f'{out}/t_waku_pocket.png', 25, 16)
