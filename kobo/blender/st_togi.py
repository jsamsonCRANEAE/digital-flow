"""Sharpening: the CAD models and tool pictures of this station.
python blender/export.py station <build> togi     writes <build>/st_togi/*.glb and t_<tool>.png      then: python sim/build_web.py <build> togi
Millimetres, y along the grain, z up. The two blades themselves are drawn by the page, because their bevel, hollow, nick and flat change under the player's hands.
The blades here (icon_blade) are only for the pictures in the strip. Sizes from the specification: stone 207 x 66 x 34, plate 250 x 100 x 10, small hammer 113 g, genno 378 g, anvil 100 x 60 x 40."""
from lib import *
from lib import _place


def prism(name, poly, x0, x1, material, bevel=0, uv='y'):
    """A side view, [(y, z), ...] counter-clockwise seen from +x, carried straight across from x0 to x1."""
    bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in poly]; b = [bm.verts.new((x1, y, z)) for y, z in poly]; n = len(poly)
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=.5, affect='EDGES')
    return finish(name, bm, material, uv=uv)


def stone(name='togi_stone'):
    # middle of the block at the origin, so that it can be turned over. Brown 1000 side up, cream 6000 side down
    return join(name, [box('a', (66, 207, 17), (0, 0, 8.5), 'whetstone', 1.6, uv='y'), box('b', (66, 207, 17), (0, 0, -8.5), 'kerf', 1.6, uv='y')])


def base():
    # a hinoki board with a stop at each end keeps a wet stone where it is
    return join('togi_base', [box('a', (92, 262, 12), (0, 0, 6), 'wood:hinoki', 1.5), box('b', (74, 12, 10), (0, 111, 16), 'wood:hinoki', 1.2, uv='x'), box('c', (74, 12, 10), (0, -111, 16), 'wood:hinoki', 1.2, uv='x'),
                              box('d', (88, 14, 3), (0, 100, -1.4), 'rubber', .8), box('e', (88, 14, 3), (0, -100, -1.4), 'rubber', .8)])


def plate(name='togi_plate'):
    # black diamond face down, z = 0. A steel body with a hollow along each side for the fingers
    p = [box('a', (100, 250, 8.4), (0, 0, 5.8), 'steel', 1.6, uv='y'), box('g', (98, 248, 1.6), (0, 0, .8), 'ink', .5, uv='y')]
    p += [box('r', (9, 170, 1.2), (s * 40, 0, 10.2), 'rubber', .5, uv='y') for s in (-1, 1)]
    return join(name, p)


def handle(name, L, r, z, material='wood:oak', y0=8):
    y = np.linspace(0, 1, 26); a = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    return sweep(name, np.c_[np.zeros(26), y0 - y * L, np.full(26, z)], r * (.80 + .26 * np.sin(y * 2.7) ** 2 + .06 * (y > .97)), material, prof=np.c_[1.06 * np.cos(a), .82 * np.sin(a)], uv='y')


def tack():
    # the small hammer for tapping out. It strikes with the end at z = 0. Square head 12 x 12 x 100, the upper end drawn thin
    head = bmesh.new(); rings = [(0, 5.4, 5.4), (1, 6, 6), (58, 6, 6), (97, 6, 2.5), (100, 5.6, 2.2)]; V = [[head.verts.new((sx * a, sy * b, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, a, b in rings]
    head.faces.new(V[0][::-1]); head.faces.new(V[-1])
    for p, q in zip(V, V[1:]):
        for i in range(4): head.faces.new((p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i]))
    bmesh.ops.bevel(head, geom=[e for e in head.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 5], offset=.6, segments=2, affect='EDGES')
    return join('togi_tack', [finish('h', head, 'steel_dark', uv='z'), handle('s', 260, 6.6, 44)])


def genno():
    # the setting hammer: round head 27 x 84, one face flat, the other a little domed. Strikes with z = 0
    return join('togi_genno', [lathe('h', [(0, 0), (12.2, 0), (13.5, 1.6), (13.5, 26), (12.6, 29), (12.6, 55), (13.5, 58), (13.5, 82), (12, 84), (7, 85), (0, 85.4)], (0, 0, 0), 'steel_dark', segs=36), handle('s', 330, 10.5, 42, y0=14)])


def anvil():
    a = [(-30, 0), (30, 0), (30, 37)] + [(27 + 3 * math.cos(t), 37 + 3 * math.sin(t)) for t in np.linspace(.2, math.pi / 2, 6)] + [(-30, 40)]
    return join('togi_anvil', [prism('a', a, -50, 50, 'steel', .5, uv='x'), box('c', (128, 92, 5), (0, 0, -2.4), 'indigo', 2, uv='x')])


def bowl():
    # 180 wide, 70 high, with a turned foot. The water is drawn by the page at 48 mm
    out = [(0, 3), (38, 3), (39, 0), (43, 0), (45, 6), (62, 16), (78, 34), (87, 54), (90, 69), (89, 70.4), (87.4, 69), (84, 54), (75, 36), (59, 19.5), (40, 11), (0, 9)]
    return join('togi_bowl', [lathe('b', out, material='ceramic', segs=72, smooth=60)])


def dai(name='togi_dai'):
    # the plane's body, sole down at z = 0, the edge comes through at y = 0. You pull it toward -y. White oak, 76 x 274 x 36. The bed lies at 38 degrees and ends 10.9 behind the edge, because the iron is 6.6 thick there: 6.6 / sin 38 = 10.7
    t = math.tan(math.radians(38)); bed = lambda z: 10.9 + z / t
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(76, 274, 36), verts=bm.verts); _place(bm, (0, 0, 18), (0, 0, 0)); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=1.6, segments=2, profile=.6, affect='EDGES'); body = finish(name, bm, 'wood:oak', uv='y')
    hole = prism('hole', [(-1.0, -1), (bed(0) + .1, -1), (bed(0), 0), (bed(37), 37), (-15.4, 37), (-2.8, 9), (-1.0, 0)], -29.2, 29.2, 'wood:oak')
    m = body.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = hole
    with bpy.context.temp_override(active_object=body, object=body): bpy.ops.object.modifier_apply(modifier='cut')
    bpy.data.objects.remove(hole); uv_wood(body, 'y'); body.data.polygons.foreach_set('use_smooth', [False] * len(body.data.polygons)); [body.data.attributes.remove(q) for q in [body.data.attributes.get('custom_normal')] if q]; return body


def cap(name='togi_cap'):
    # the chip breaker: tip at the origin, lying on z = 0, going up +y. 54 x 72 x 4.5, the tip ground steep, two ears bent down at the top
    p = [prism('a', [(0, 0), (.45, .75), (16, 4.2), (24, 4.5), (69, 4.5), (72, 3.6), (72, 0), (20, 0), (6, .25)], -27, 27, 'blade', .12)]
    p += [box('e', (7, 13, 6.4), (s * 23.4, 65.4, 1.6), 'blade', 1.4) for s in (-1, 1)]
    return join(name, p)


def pin(): return join('togi_pin', [cyl('p', 2.6, 66, (0, 0, 0), 'steel', .5, rot=(0, 90, 0))])


def shank(name='togi_shank'):
    # what follows the 24 mm blade of the chisel: shoulder, neck, ferrule, red oak handle and hoop. y = 0 is where the drawn blade ends, its middle at z = 0, the handle goes to +y
    neck = sweep('n', np.c_[np.zeros(9), [-1, 4, 9, 14, 20, 30, 40, 52, 60], np.zeros(9)], np.array([1, .86, .64, .5, .44, .42, .42, .46, .5]), 'steel_dark', prof=np.array(rounded(24, 7.0, 2.4)), up=(0, 0, 1))
    y = np.linspace(0, 1, 24)
    return join(name, [neck, cyl('f', 9.6, 17, (0, 64, 0), 'steel', 1, rot=(90, 0, 0), r2=8.4), sweep('h', np.c_[np.zeros(24), 71 + y * 118, np.zeros(24)], 10.5 + 3.4 * np.sin(np.clip(y * 1.25, 0, 1) * math.pi / 2) - 1.2 * np.clip(y - .8, 0, 1) * 5, 'wood:oak', 22, uv='y'), cyl('k', 13.6, 7, (0, 180, 0), 'steel_dark', 1, rot=(90, 0, 0))])


def pencil():
    a = np.linspace(0, 2 * math.pi, 6, endpoint=False)
    return join('togi_pencil', [sweep('p', [(0, 0, 0), (0, 128, 0)], 3.7, 'vermilion', prof=np.c_[np.cos(a), np.sin(a)]), lathe('w', [(3.5, 0), (.9, 14)], (0, 0, 0), 'kerf', rot=(90, 0, 0), segs=12), lathe('g', [(.9, 14), (.15, 18)], (0, 0, 0), 'ink', rot=(90, 0, 0), segs=8), cyl('b', 3.8, 5, (0, 126, 0), 'brass', .5, rot=(90, 0, 0), segs=12)])


def cloth():
    # a cotton hand towel, folded in three
    p = [slab(f'c{i}', rounded(118 - 2 * i, 78 - 1.5 * i, 5), 3.2 * i, 3.2 * i + 3.1, 'indigo' if i != 1 else 'indigo_dark', bevel=1.3) for i in range(3)]
    return join('togi_cloth', p)


def icon_blade(name, W, L, T, back=True):
    b = math.radians(28); y1 = T / math.tan(b); body = prism('a', [(0, 0), (L, 0), (L - 1, T + .4), (y1, T)], -W / 2, W / 2, 'steel_dark', 0); w = 4.26 * math.cos(b); h = 4.26 * math.sin(b)
    parts = [body, prism('s', [(0, -.08), (w, h - .0), (w - .3, h + .12), (-.1, .05)], -W / 2, W / 2, 'blade', 0), prism('u', [(0, -.1), (L * .62, -.1), (L * .62, .1), (0, .1)], -W / 2, W / 2, 'blade', 0)]
    m = W / 2 - 4; q = np.linspace(0, 2 * math.pi, 40, endpoint=False); parts.append(slab('h', np.c_[m * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .7, 1.6 + L * .28 + L * .27 * np.sin(q)], -.22, -.1, 'steel_dark'))
    return join(name, parts)


def models():
    """Name in the page -> the objects that make it up."""
    return {o.name: [o] for o in (stone(), base(), plate(), tack(), genno(), anvil(), bowl(), dai(), cap(), pin(), shank(), pencil(), cloth())}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    O = bpy.data.objects
    s = stone('i1'); p = plate('i2'); p.location = (.012, -.02, .0172); p.rotation_euler = (0, 0, math.radians(24)); bpy.context.view_layer.update(); p.data.transform(p.matrix_world); p.matrix_world.identity(); thumb(join('icon_flat', [s, p]), f'{out}/t_togi_flat.png', 30, 48)
    thumb(O['togi_tack'], f'{out}/t_togi_ura.png', 66, 14, rot=(58, 0, 0))
    s = stone('i3'); b = icon_blade('i4', 57, 104, 6.6); b.matrix_world = Matrix.Translation((0, .02, .0172)) @ Euler((math.radians(28), 0, math.radians(180))).to_matrix().to_4x4() @ Matrix.Rotation(math.pi, 4, 'Y'); bpy.context.view_layer.update(); b.data.transform(b.matrix_world); b.matrix_world.identity(); thumb(join('icon_hone', [s, b]), f'{out}/t_togi_hone.png', 35, 42)
    b = icon_blade('icon_burr', 57, 104, 6.6); thumb(b, f'{out}/t_togi_burr.png', 12, 0, rot=(-66, 0, 0))
    d = dai('i5'); b = icon_blade('i6', 57, 104, 6.6); c = cap('i7')
    for o, z in ((b, 0), (c, 0)): o.matrix_world = Matrix.Translation((0, 0, 0)) @ Euler((math.radians(38), 0, 0)).to_matrix().to_4x4() @ (Matrix.Rotation(math.pi, 4, 'Y') if o is b else Matrix.Translation((0, .0006, .0002))); bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.matrix_world.identity()
    thumb(join('icon_dai', [d, b, c]), f'{out}/t_togi_dai.png', 28, 38)
