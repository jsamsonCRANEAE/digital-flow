"""Flipbooks for the last bench: the bridge, the shellac, the glue and the setup, rendered in Cycles from the shared geometry.
finishing.py <out dir> <step|all> [frame|all] [samples] [width]     then  python blender/flipbook.py <out dir> packs web/steps/*.webp

Each step is a function of time u, 0 to 1, as in cutting.py. All lengths are millimetres. Where a gap is too small to see it is drawn larger, and the caption says by how much."""
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import cutting as C
from cutting import *
import guitar

SY, YB = G.SADDLE_Y, 330 - G.SADDLE_Y                                      # the bridge sits 330 mm from the front of the bench
ZT = Z + 98                                                                # height of the top
fret = lambda n: G.SCALE * (1 - 2 ** (-n / 12))


def body(mask=False):
    """The closed box lying on its back: top, rosette, soundhole and dark sides."""
    hole = circle(G.HOLE_R, 72, (0, G.HOLE_Y)); o = [slab('body', guitar.OUT, -95, -2.8, 'wood:rosewood', holes=[hole], uv='y', bevel=1), slab('floor', guitar.OUT, -96, -92, 'wood:rosewood'), slab('top', guitar.OUT, -2.8, 0, 'wood:sitka', holes=[hole], mirror=True)]; r = []
    for a, b, m in ((55, 56.2, 'wood:ebony'), (56.2, 63.8, 'pearl'), (63.8, 65, 'wood:ebony')): r.append(slab('r', circle(b, 96, (0, G.HOLE_Y)), -.6, .06, m, holes=[circle(a, 96, (0, G.HOLE_Y))]))
    for k in range(36):
        a = 2 * math.pi * k / 36
        for q, m in ((3.4, 'wood:rosewood'), (2.2, 'pearl'), (1.1, 'wood:rosewood')): r.append(cyl('w', q, .06, (59.9 * math.cos(a), G.HOLE_Y + 59.9 * math.sin(a), .07 + (3.4 - q) * .012), m, 0, segs=20))
    o.append(join('rosette', r)); fb = box('fb', (54, 260, 6.5), (0, 70, 3.3), 'wood:ebony', .6, uv='y'); o.append(fb)
    for n in range(12, 21): o.append(cyl('f', 1.1, 54, (0, G.NUT_Y - fret(n), 6.8), 'steel', .3, rot=(0, 90, 0)))
    if mask: o.append(slab('tape', [(-75, SY + 14), (75, SY + 14), (75, SY - 14), (45, SY - 16.5), (0, SY - 22.8), (-45, SY - 16.5), (-75, SY - 14)][::-1], .05, .2, 'washi', uv=None))
    for q in o: q.location += Vector((0, YB, ZT)) * MM
    return o


def fit():
    """Sandpaper on the top shapes the foot of the bridge. The curve of the top is drawn sixteen times too strong."""
    K, y0 = 16, 330; z = Z + 70
    def bend(o, base): deform(o, lambda p: np.c_[p[:, 0], p[:, 1], p[:, 2] + K * -(p[:, 0]) ** 2 / 2 / 7620.]); return o
    top = bars('top', 330, 190, 5, 'wood:sitka', n=(44, 2)); top.data.transform(Matrix.Translation(Vector((-165, 0, 0)) * MM)); C._t0.pop('top', None); bend(top, 0); uv_wood(top, 'y'); move(top, (0, y0 - 95, z - 5.3))
    pap = bars('pap', 210, 110, .4, 'felt', n=(44, 1)); pap.data.transform(Matrix.Translation(Vector((-105, 0, 0)) * MM)); C._t0.pop('pap', None); bend(pap, 0); move(pap, (0, y0 - 55, z - .2)); m = bpy.data.materials.new('grit'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 1; ns = nt.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 900; cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = srgb('3a1d12'); cr.color_ramp.elements[1].color = srgb('9a5a38'); cr.color_ramp.elements[0].position = .4; cr.color_ramp.elements[1].position = .62; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], ns.inputs['Vector']); nt.links.new(ns.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color']); pap.data.materials.clear(); pap.data.materials.append(m)
    for x in (-150, 150): box('leg', (14, 170, 58), (x, y0, Z + 27 - 10), 'wood:oak', 1, uv='z')
    was = set(bpy.data.objects); guitar.bridge(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in was and o.name != 'bridge']; br = bpy.data.objects['bridge']; look((40, -150, Z + 190), (0, y0, z - 4), 76, 9)
    def pose(u):
        k = ease(part(u, .12, .9)); low = -K * 76 * 76 / 2 / 7620.
        def f(p):
            foot = p[:, 2] < 1.6; d = K * -(p[:, 0]) ** 2 / 2 / 7620.; cut = low * k                                         # the wood goes from the middle first, until the arch reaches the tips
            p[:, 2] = np.where(foot, np.maximum(p[:, 2], d - cut + p[:, 2] * 0), p[:, 2]); return p
        deform(br, f); s = 13 * math.sin(u * 4 * 2 * math.pi) * (part(u, .05, .12)) * (1 - part(u, .9, .97)); move(br, (0, y0 + s, z + .3 + low * k))
    return pose


def pad():
    """The pad glides on, crosses the top and glides off, and lays a film a few thousandths of a millimetre thick."""
    o = body(True); top = o[2]; W, H = 256, 330; img = bpy.data.images.new('film', W, H, float_buffer=True); film = np.zeros((H, W), 'f4'); m = top.data.materials[0].copy(); top.data.materials[0] = m; nt = m.node_tree; b = nt.nodes['Principled BSDF']; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / .43, 1 / .52, 1); mp.inputs['Location'].default_value = (.5, .505 / .52, 0); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'EXTEND'; img.colorspace_settings.name = 'Non-Color'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Image' if 'Image' in tx.inputs else 'Vector'])
    rl = b.inputs['Roughness'].links; r0 = rl[0].from_socket if rl else None; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs[2].default_value = .62; mx.inputs[3].default_value = .1; nt.links.new(tx.outputs['Color'], mx.inputs[0]); nt.links.new(r0, mx.inputs[2]) if r0 else None; nt.links.new(mx.outputs[0], b.inputs['Roughness'])
    cl = b.inputs['Base Color'].links[0].from_socket; cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs[7].default_value = (.86, .70, .46, 1); nt.links.new(tx.outputs['Color'], cm.inputs[0]); nt.links.new(cl, cm.inputs[6]); nt.links.new(cm.outputs[2], b.inputs['Base Color'])
    t = tools.tampo(); look((190, -330, Z + 660), (6, 372, ZT - 30), 46, 9); lanes = [-452 + 56 * i for i in range(8)]
    def at(q):
        n = min(7, int(q)); a = q - n; s = 1 if n % 2 else -1; return s * (-240 + 480 * a), lanes[n]
    yy, xx = np.mgrid[0:H, 0:W]; X = (xx / W - .5) * 430; Y = (yy / H) * 520 - 505
    def pose(u):
        q = 7.62 * u; film[:] = 0
        for k in np.arange(0, q, .02): x, y = at(k); film[:] = np.maximum(film, np.clip((40 - np.hypot(X - x, Y - y)) / 10, 0, 1))
        px = np.zeros((H, W, 4), 'f4'); px[..., :3] = film[..., None]; px[..., 3] = 1; img.pixels.foreach_set(px.ravel()); img.update()
        x, y = at(q); move(t, (x, y + YB, ZT + .4 + 34 * max(0, abs(x) - 205) / 35)); t.rotation_euler.x = math.radians(-8)
    return pose


def polished(top):
    """The same amber and shine the pad leaves, all over."""
    m = top.data.materials[0].copy(); top.data.materials[0] = m; nt = m.node_tree; b = nt.nodes['Principled BSDF']; cl = b.inputs['Base Color'].links[0].from_socket; cm = nt.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs[0].default_value = 1; cm.inputs[7].default_value = (.86, .70, .46, 1); nt.links.new(cl, cm.inputs[6]); nt.links.new(cm.outputs[2], b.inputs['Base Color'])
    for l in list(b.inputs['Roughness'].links): nt.links.remove(l)
    b.inputs['Roughness'].default_value = .14


def clamps():
    """Glue on bare wood, the bridge on its two pins, then three clamps through the soundhole: the middle first, then the wings."""
    polished(body()[2]); was = set(bpy.data.objects); guitar.bridge(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in was and o.name != 'bridge']; br = bpy.data.objects['bridge']; cs = []
    glue = slab('gl', [(-72, SY + 12), (72, SY + 12), (72, SY - 12), (0, SY - 19), (-72, SY - 12)][::-1], 0, .5, 'glue', uv=None); glue.location = Vector((0, YB, ZT)) * MM; bare = slab('bare', [(-76, SY + 15), (76, SY + 15), (76, SY - 15), (0, SY - 24), (-76, SY - 15)][::-1], .02, .06, 'wood:sitka', uv='y'); bare.location = Vector((0, YB, ZT)) * MM
    for x in (0, -55, 55): c = tools.bridge_clamp(); c.name = f'c{x}'; cs.append((c, x))
    look((190, -110, Z + 430), (4, 362, ZT + 26), 52, 8)
    def pose(u):
        g = part(u, .02, .14); glue.scale = (max(.02, g), 1, 1); d = ease(part(u, .16, .32)); move(br, (0, 330, ZT + 120 * (1 - d))); br.hide_render = u < .15
        for i, (c, x) in enumerate(cs):
            v = ease(part(u, .36 + .19 * i, .54 + .19 * i)); c.hide_render = v <= 0; low = 0 if x == 0 else 2.4; q = math.asin(.62 * x / 140); c.matrix_world = Matrix.Translation(Vector((x, 330, ZT + 9 - low + 95 * (1 - v))) * MM) @ Matrix.Rotation(q, 4, 'Z')
    return pose


def _neck(K):
    """A side view of the playing side: fretboard, nut, saddle and the sixth string. Every height above the frets is drawn K times life size. x runs from the nut."""
    x0, y0, z = -330, 330, Z + 95; P = dict(x0=x0, y0=y0, z=z, K=K)
    fb = bars('fb', 470, 46, 8, 'wood:ebony', n=(94, 1)); nk = bars('nk', 395, 40, 20, 'wood:mahogany', n=(80, 1)); move(fb, (x0, y0 - 23, z - 8)); move(nk, (x0, y0 - 20, z - 28.1)); uv_wood(fb, 'x'); uv_wood(nk, 'x'); fs = [cyl(f'f{n}', 1.6, 46, (0, 0, 0), 'steel', .3, rot=(90, 0, 0)) for n in range(1, 19)]
    top = box('top', (430, 150, 3), (x0 + 372 + 215, y0, z - 13), 'wood:sitka', .3, uv='x'); bl = box('blk', (430, 150, 60), (x0 + 372 + 215, y0, z - 45), 'wood:rosewood', 1, uv='x'); br = box('br', (34, 100, 9), (x0 + 645, y0, z - 7), 'wood:ebony', 1.2, uv='y'); box('rest', (30, 60, 66), (x0 + 60, y0, Z + 33), 'wood:oak', 2, uv='z')
    P.update(fb=fb, nk=nk, fs=fs, nut=box('nut', (6, 46, 40), (0, 0, -20), 'bone', .8), sad=box('sad', (4, 70, 110), (0, 0, -55), 'bone', .8)); return P


def _string(P, pts, r=2.):
    o = bpy.data.objects.get('str'); 
    if o: bpy.data.objects.remove(o)
    return sweep('str', pts, r, 'bronze', 10)


def _lay(P, bow, nut, sad):
    """bow, nut and sad are drawn heights in mm: the dip of the fretboard at fret 7, and the string at each end above the line of the frets."""
    x0, z, y0 = P['x0'], P['z'], P['y0']; a, b = fret(1), fret(14); curve = lambda s: -bow * 4 * (s - a) * (b - s) / (b - a) ** 2 if s < b else (s - b) * bow * 4 / (b - a) * .35
    for o in ('fb', 'nk'): deform(P[o], lambda p: np.c_[p[:, 0], p[:, 1], p[:, 2] + np.array([curve(s) for s in p[:, 0]])])
    for n, f in enumerate(P['fs'], 1): move(f, (x0 + fret(n), y0, z + curve(fret(n))))
    FR = 1.6; P['nut'].location = Vector((x0 - 3, y0, z + FR + nut + curve(0) * 0)) * MM; P['sad'].location = Vector((x0 + 648, y0, z + FR + sad)) * MM
    return lambda s: z + FR + nut + (sad - nut) * s / 648


def bow():
    """The truss rod. Heights are drawn 60 times life size: tighten the rod and the neck straightens under the held string."""
    K = 60; P = _neck(K); y = P['y0'] - 8; tip = [join(f't{i}', [cyl('a', 6, 30, (0, 0, 15), 'cotton', 5), cyl('b', 6.2, 60, (0, 0, 58), 'indigo', 2)]) for i in (0, 1)]; bl = box('blade', (13, 60, 1), (0, 0, 0), 'steel', .2); wr = tools.allen_key(); wr.hide_render = True
    look((-80, -400, Z + 180), (-104, 330, P['z'] + 8), 54, 10); a, b = fret(1), fret(14)
    def pose(u):
        r = .36 - .20 * ease(part(u, .3, .85)); _lay(P, r * K, 4, 40); z = P['z'] + 1.6; x0 = P['x0']; _string(P, [(x0 - 60, y, z - 6), (x0 - 3, y, z + 3.6), (x0 + a - 3, y, z + 1.1), (x0 + b, y, z + 1.1), (x0 + 480, y, z + 9)]); P['sad'].hide_render = False
        for t, s in zip(tip, (a - 3, b - 3)): move(t, (x0 + s, y, z + 2.2))
        g = r * K; bl.scale.z = max(.1, g - 1.6); move(bl, (x0 + fret(7), y - 24, z - g + (g - 1.6) / 2))
    return pose


def action():
    """The saddle. Heights are drawn 11 times life size: what comes off the saddle shows up as half at fret 12."""
    K = 11; P = _neck(K); y = P['y0'] - 8; m1 = box('m1', (11, 1.6, 1), (0, 0, 0), 'vermilion', 0); m2 = box('m2', (11, 1.6, 1), (0, 0, 0), 'vermilion', 0); look((130, -560, Z + 225), (76, 330, P['z'] + 24), 47, 11)
    def pose(u):
        d = 2.2 * ease(part(u, .25, .8)); nut, s0 = .5 * K, 6.5 * K; h = _lay(P, 0, nut, s0 - d * K); x0 = P['x0']; z = P['z'] + 1.6; L = 648; _string(P, [(x0 - 60, y, z - 6), (x0 - 3, y, h(0) + 1.1), (x0 + L, y, h(L) + 1.1), (x0 + L + 16, y, z - 4)])
        for m, s in ((m1, L + 9), (m2, L / 2)): e = d * K * s / L if s <= L else d * K; top_ = z + nut + (s0 - nut) * min(1, s / L); m.scale.z = max(.05, e); move(m, (x0 + s, y - 6, top_ - e / 2 + 1.1)); m.hide_render = e < .4
    return pose


def nutslot():
    """The nut slot. Heights are drawn 12 times life size: file until the open string just clears the first fret."""
    K = 12; P = _neck(K); y = P['y0'] - 8; f = tools.nut_file(); P['nut'].scale.y = .9; goal = box('goal', (26, 1.4, 1.6), (0, 0, 0), 'vermilion', 0); look((-330, -190, Z + 175), (-300, 330, P['z'] + 8), 74, 10)
    def pose(u):
        c = 1.0 - .5 * ease(part(u, .12, .85)); nut = c * K; sad = 5 * K; h = _lay(P, 0, nut, sad); x0 = P['x0']; z = P['z'] + 1.6; P['nut'].location.z = (z + 1.25 * K) * MM - 0; _string(P, [(x0 - 70, y, z - 14), (x0 - 6, y, h(0) + 1.1), (x0, y, h(0) + 1.1), (x0 + 648, y, h(648) + 1.1)])
        gl = z + .5 * K + (sad - .5 * K) * fret(1) / 648; move(goal, (x0 + fret(1), y - 5, gl)); on = .08 < u < .9; f.hide_render = not on
        f.matrix_world = Matrix.Translation(Vector((x0 + 34 + 16 * math.sin(u * 5 * 2 * math.pi), y + 10, h(0) + 4.2)) * MM) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Rotation(math.radians(-9), 4, 'X')
    return pose


def crown():
    """The top of the saddle, seen from the end, drawn 14 times life size. Move the crown back and the string is longer, so the pressed note comes down."""
    K = 14; y0, z = 330, Z + 40; W_ = 3.2 * K; box('br', (190, 70, 40), (0, y0, Z + 20), 'wood:ebony', 1.5, uv='y'); bm = bmesh.new(); prof = [(-W_ / 2, -10), (-W_ / 2, 40), (0, 52), (W_ / 2, 40), (W_ / 2, -10)]; v = [[bm.verts.new((x, y, h)) for x, h in prof] for y in (-30, 30)]
    for k in range(5): bm.faces.new((v[0][k], v[0][(k + 1) % 5], v[1][(k + 1) % 5], v[1][k]))
    bm.faces.new(v[0][::-1]); bm.faces.new(v[1]); s = finish('sad', bm, 'bone', 20, None); move(s, (0, y0, z)); mk = box('mk', (1.4, 1, 16), (0, 0, 0), 'vermilion', 0); bar = box('ln', (1, 1.2, 1.6), (0, 0, 0), 'vermilion', 0); look((-14, -120, Z + 120), (-6, y0, z + 38), 62, 11); bpy.data.objects['sad'].data.update()
    def pose(u):
        c = (.7 + 1.7 * ease(part(u, .2, .85))) * K; px = -W_ / 2 + c
        def f(p): return np.c_[np.where(p[:, 2] > 50, px, p[:, 0]), p[:, 1], np.where(p[:, 2] > 50, 52, np.where(p[:, 2] > 30, np.where(p[:, 0] < 0, 52 - .42 * c, 52 - .42 * (W_ - c)), p[:, 2]))]
        deform(s, f); zt = z + 52; _string({}, [(-240, y0 - 6, zt - 7), (px, y0 - 6, zt + 5.6), (px + 26, y0 - 6, zt - 8), (px + 60, y0 - 6, zt - 40)], 5.4); move(mk, (px, y0 - 32, zt + 22)); a = -W_ / 2 + .7 * K; bar.scale.x = max(.5, px - a); move(bar, ((a + px) / 2, y0 - 32, zt + 22)); bar.hide_render = px - a < 1
    return pose


C.STEPS[:] = [fit, pad, clamps, bow, action, nutslot, crown]
if __name__ == '__main__': C.main()
