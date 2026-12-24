"""Models, animates and renders Swell's sound toys with Blender Cycles.

    pip install bpy==5.3.1 pillow        # Blender as a Python module (Python 3.13)
    python toys.py render whale bell     # frames for some toys, or all of them, into frames/
    python toys.py sheet                 # packs frames/ into toys.webp
    python toys.py save                  # writes toys.blend, to open in Blender and play

Each toy plays 16 frames that start and end at rest, so any note can restart it.
"""
import sys, os, math
from math import sin, cos, pi, exp
HERE = os.path.dirname(os.path.abspath(__file__))
FR, PX, GAP = 16, 192, 8.0
FIT = {'bell': (.88, .08), 'whale': (.84, .24), 'fish': (.95, .04), 'jelly': (.94, 0)}  # size and shift that keep every frame inside the picture
TOYS = ['bell', 'bird', 'balloon', 'jelly', 'whale', 'fish', 'clam', 'star', 'disc', 'sun']


def scene():
    import bpy
    global B, D
    B, D = bpy, bpy.data
    B.ops.wm.read_factory_settings(use_empty=True)
    s = B.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 48
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = PX
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'Standard'
    s.frame_start, s.frame_end, s.render.fps = 1, FR, 30
    w = D.worlds.new('sky')
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.92, .94, 1, 1), .75
    return s


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


def mat(h, rough=.38, glow=.12, coat=.35):
    n = f'{h} {rough}'
    if n in D.materials:
        return D.materials[n]
    m = D.materials.new(n)
    m.use_nodes = True
    p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value = srgb(h)
    p['Roughness'].default_value = rough
    p['Subsurface Weight'].default_value = glow
    p['Subsurface Radius'].default_value = (.5, .3, .2)
    p['Subsurface Scale'].default_value = .25
    p['Coat Weight'].default_value = coat
    p['Coat Roughness'].default_value = .15
    return m


def empty(name, parent=None, at=(0, 0, 0)):
    o = D.objects.new(name, None)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location = parent, at
    return o


def mesh(name, verts, faces, parent, colour, at=(0, 0, 0), sub=1, **k):
    me = D.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    for p in me.polygons:
        p.use_smooth = True
    o = D.objects.new(name, me)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location = parent, at
    if sub:
        d = o.modifiers.new('round', 'SUBSURF')
        d.levels = d.render_levels = sub
    me.materials.append(mat(colour, **k))
    return o


def lathe(name, prof, parent, colour, seg=40, warp=None, **k):
    """Spin a profile of (radius, height) round the vertical axis."""
    v, f, n = [], [], len(prof)
    for i in range(seg):
        a = 2 * pi * i / seg
        for r, z in prof:
            q = (r * cos(a), r * sin(a), z)
            v.append(warp(a, *q) if warp else q)
    for i in range(seg):
        j = (i + 1) % seg
        for h in range(n - 1):
            f.append((i * n + h, j * n + h, j * n + h + 1, i * n + h + 1))
    return mesh(name, v, f, parent, colour, **k)


def ball(name, parent, colour, at=(0, 0, 0), size=(1, 1, 1), **k):
    o = lathe(name, [(sin(pi * i / 16) + 1e-4, -cos(pi * i / 16)) for i in range(17)], parent, colour, seg=28, at=at, **k)
    o.scale = size
    return o


def eyes(parent, x, y, z, gap=.0, r=.075, both=True):
    for s in ((-1, 1) if both else (1,)):
        ball('eye', parent, '#15111c', (x + s * gap, y, z), (r, r * .7, r * 1.15), rough=.08, glow=0, coat=1)
        ball('glint', parent, '#ffffff', (x + s * gap - r * .3, y - r * .62, z + r * .4), (r * .3, r * .2, r * .3), glow=0)


def key(o, f, loc=None, rot=None, size=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert('rotation_euler', frame=f)
    if size is not None:
        o.scale = size
        o.keyframe_insert('scale', frame=f)


def spring(t, turns=2, damp=4.):
    """Starts at rest, kicks at once, rings and settles back to rest."""
    return exp(-damp * t) * sin(2 * pi * turns * t) * (1 - t) ** .5


def pop(t, peak=.18):
    return (t / peak if t < peak else ((1 - t) / (1 - peak)) ** 2)


def squash(o, f, a, base=(0, 0, 0)):
    key(o, f, loc=base, size=(1 + a * .55, 1 + a * .55, 1 - a))


T = [(f + 1, f / FR) for f in range(FR)]


def bell(r):
    top = empty('swing', r, (0, 0, 1.0))
    P = [(.0, 0), (.2, -.02), (.42, -.16), (.52, -.42), (.58, -.8), (.7, -1.15), (.95, -1.42), (1.0, -1.56), (.92, -1.6), (.8, -1.5), (.5, -1.1), (.3, -.5), (0, -.3)]
    lathe('bell', P, top, '#f28c1b', rough=.2, coat=.8, glow=.03)
    o = lathe('band', [(.66, -.98), (.735, -1.02), (.775, -1.12), (.72, -1.16)], top, '#fff3dc')
    ring = lathe('ring', [(.22 + .075 * cos(a * pi / 5), .075 * sin(a * pi / 5)) for a in range(11)], top, '#fff3dc', at=(0, 0, .16))
    ring.rotation_euler = (pi / 2, 0, 0)
    c = empty('clapper', top, (0, 0, -.5))
    ball('bob', c, '#8e1552', (0, 0, -1.12), (.23, .23, .23))
    for f, t in T:
        key(top, f, rot=(0, .62 * spring(t, 2, 2.4), 0))
        key(c, f, rot=(0, -.8 * spring(max(0, t - .05), 2, 2.2), 0))


def bird(r):
    b = empty('body', r)
    ball('body', b, '#ffffff', (0, 0, 0), (.86, .62, .6))
    ball('head', b, '#ffffff', (.62, -.04, .42), (.46, .43, .43))
    ball('belly', b, '#ffe3c2', (.1, -.16, -.14), (.7, .5, .46))
    k = lathe('beak', [(.0, .42), (.07, .33), (.17, .0), (0, -.02)], b, '#ffb300', at=(1.02, -.04, .4))
    k.rotation_euler = (0, pi / 2, 0)
    eyes(b, .8, -.4, .52, both=False)
    tail = ball('tail', b, '#ff6f91', (-.98, 0, .12), (.42, .24, .1))
    tail.rotation_euler = (0, .5, 0)
    W = []
    for s, y in ((1, -.42), (-1, .42)):
        w = empty('wing', b, (.05, y, .2))
        ball('feather', w, '#ff6f91' if s > 0 else '#e8517a', (-.18, 0, .5), (.4, .1, .66)).rotation_euler = (0, -.45, 0)
        W.append((w, s))
    for f, t in T:
        a = spring(t, 2, 1.6)
        key(b, f, loc=(0, 0, .26 * sin(pi * t) * (1 - t)), rot=(0, -.22 * spring(t, 1, 2), 0))
        for w, s in W:
            key(w, f, rot=(s * (.5 + 1.25 * a), 0, 0))


def balloon(r):
    c = empty('sway', r, (0, 0, .25))
    prof = [(sin(pi * i / 18) ** .92 * (.98 if i < 9 else .98) * (1 if i > 8 else .55 + .45 * i / 9) + .02, -.98 * cos(pi * i / 18)) for i in range(19)]
    e = empty('envelope', c)
    env = lathe('envelope', prof, e, '#fff3dc', seg=48)
    env.data.materials.append(mat('#ffb300'))
    env.data.materials.append(mat('#2468d8'))
    for p in env.data.polygons:
        a = math.atan2(p.center.y, p.center.x) / (2 * pi) * 12 % 12
        p.material_index = [0, 1, 0, 2][int(a) % 4]
    ball('basket', c, '#8a4a25', (0, 0, -1.32), (.24, .24, .19), rough=.7, coat=0)
    for x in (-.17, .17):
        o = ball('rope', c, '#5a2f17', (x, -.05, -1.05), (.022, .022, .24), coat=0)
        o.rotation_euler = (0, -x * .9, 0)
    for f, t in T:
        s = .2 * pop(t, .25) - .05 * spring(t, 2, 3)
        key(e, f, size=(1 + s, 1 + s, 1 + s * .7), loc=(0, 0, s * .6))
        key(c, f, loc=(0, 0, .25 - .06 * sin(pi * t)), rot=(0, .16 * spring(t, 1, 1.5), 0))


def jelly(r):
    b = empty('wobble', r, (0, 0, -1.0))
    def wave(a, x, y, z):
        k = 1 + .075 * cos(a * 10) * (1 - z / 1.7) ** .5
        return x * k, y * k, z
    P = [(.0, .0), (.6, .0), (1.02, .06), (1.08, .2), (1.0, .5), (.88, .9), (.72, 1.3), (.5, 1.52), (.2, 1.6), (.0, 1.61)]
    lathe('jelly', P, b, '#ff7fb8', seg=60, warp=wave, rough=.1, glow=.6, coat=1)
    ball('cream', b, '#ffffff', (0, 0, 1.66), (.36, .36, .17))
    ball('cherry', b, '#d81f3c', (.02, 0, 1.9), (.18, .18, .18), rough=.12, coat=1)
    eyes(b, 0, -.98, .72, .27, .085)
    m = lathe('smile', [(.12 + .028 * cos(a * pi / 4), .028 * sin(a * pi / 4)) for a in range(9)], b, '#15111c', at=(0, -1.0, .56), glow=0)
    m.rotation_euler, m.scale = (pi / 2, 0, 0), (1, .55, 1)
    for f, t in T:
        a = .42 * spring(t, 2.5, 3.2)
        squash(b, f, a, (0, 0, -1.0))
        b.rotation_euler = (0, .16 * spring(t, 2, 2.4), 0)
        b.keyframe_insert('rotation_euler', frame=f)


def whale(r):
    b = empty('body', r, (0, 0, -.62))
    def drop(a, x, y, z):
        return x, y, z
    o = ball('back', b, '#8ecbff', (.12, 0, .62), (1.08, .8, .74))
    ball('belly', b, '#ffffff', (.2, -.05, .4), (.98, .775, .56))
    eyes(b, .72, -.66, .66, both=False, r=.085)
    ball('cheek', b, '#ff9bb5', (.44, -.755, .46), (.12, .04, .08))
    fin = empty('fin', b, (.1, -.72, .34))
    ball('fin', fin, '#5aa9f0', (-.14, -.12, -.12), (.32, .1, .16)).rotation_euler = (0, -.5, 0)
    tail = empty('tail', b, (-.72, 0, .72))
    ball('stem', tail, '#8ecbff', (-.3, 0, .12), (.5, .32, .27)).rotation_euler = (0, .55, 0)
    for s in (-1, 1):
        q = ball('fluke', tail, '#5aa9f0', (-.78, s * .3, .52), (.34, .42, .12))
        q.rotation_euler = (s * .25, .5, s * -.5)
    W = []
    for i, (x, h, d) in enumerate([(0, .95, 0), (-.2, .74, .04), (.2, .78, .03), (-.34, .5, .09), (.34, .52, .08)]):
        W.append((ball('spout', b, '#ffffff', (.3, 0, 1.3), (.1, .1, .1), rough=.1, coat=1), x, h, d))
    for f, t in T:
        squash(b, f, .4 * spring(t, 2, 3.4), (0, 0, -.62))
        key(tail, f, rot=(0, -.75 * spring(t, 1.5, 2), 0))
        key(fin, f, rot=(0, .7 * spring(t, 2, 2), 0))
        for o, x, h, d in W:
            u = min(1, max(0, (t - .06 - d) / .62))
            g = (sin(pi * u) ** .6 if 0 < u < 1 else 0) * .14 + .001
            key(o, f, loc=(.3 + x * u * 1.5, 0, 1.2 + h * 4 * u * (1 - u) * .8), size=(g, g, g))


def fish(r):
    b = empty('body', r)
    ball('body', b, '#ffc21a', (.12, 0, 0), (.9, .42, .62))
    for x, s in ((.34, .62), (-.2, .56)):
        o = lathe('stripe', [(s, -.085), (s + .035, 0), (s, .085), (s - .06, 0), (s, -.085)], b, '#ffffff', at=(x, 0, 0))
        o.rotation_euler, o.scale = (0, pi / 2, 0), (.97, .7, 1)
    eyes(b, .72, -.33, .16, both=False, r=.085)
    dorsal = ball('dorsal', b, '#ff7a1a', (0, 0, .58), (.46, .07, .24))
    dorsal.rotation_euler = (0, .15, 0)
    side = empty('side', b, (.12, -.4, -.06))
    ball('side', side, '#ff7a1a', (-.18, -.05, -.05), (.24, .06, .15))
    tail = empty('tail', b, (-.7, 0, 0))
    for s in (-1, 1):
        ball('tail', tail, '#ff7a1a', (-.34, 0, s * .27), (.4, .08, .2)).rotation_euler = (0, s * .72, 0)
    for f, t in T:
        a = spring(t, 2, 1.6)
        key(b, f, loc=(.22 * pop(t, .2) - .0, 0, .05 * a), rot=(0, -.16 * spring(t, 1, 2), .42 * a))
        key(tail, f, rot=(0, 0, -1.15 * a))
        key(side, f, rot=(0, .8 * a, 0))


def clam(r):
    def ribs(a, x, y, z):
        k = 1 + .06 * cos(a * 14)
        return x * k, y * k * .8, z
    P = [(1e-3, .56), (.34, .53), (.68, .4), (.93, .18), (1.02, .0), (.95, .0), (.62, .3), (.3, .42), (1e-3, .45)]
    b = empty('base', r, (0, 0, -.42))
    lo = empty('lower', b, (0, .72, 0))
    lathe('lower', [(q, -z) for q, z in P][::-1], lo, '#ff8a80', seg=70, warp=ribs, at=(0, -.72, 0))
    up = empty('upper', b, (0, .72, .04))
    lathe('upper', P, up, '#ff8a80', seg=70, warp=ribs, at=(0, -.72, 0))
    ball('tongue', lo, '#c9365f', (0, -.72, -.1), (.8, .6, .14))
    ball('pearl', lo, '#ffffff', (0, -.95, .17), (.27, .27, .27), rough=.06, glow=.3, coat=1)
    eyes(up, 0, -1.36, .34, .22, .08)
    rest = -.72
    for f, t in T:
        if t < .1:
            a = rest * (1 - t / .07) if t < .07 else 0
        else:
            u = (t - .1) / .9
            a = rest * (1 - exp(-5 * u) * cos(2 * pi * 1.5 * u))
            a = a * (1 - u ** 6) + rest * u ** 6
        key(up, f, rot=(a, 0, 0))
        squash(b, f, .22 * spring(t, 2, 3.4), (0, 0, -.42))


def star(r):
    b = empty('spin', r)
    n, v, f = 60, [], []
    def rad(a):
        k = (1 + cos(5 * a)) / 2
        return .5 + .62 * k ** 1.35
    rings = [(1, .0), (.93, .17), (.72, .27), (.4, .36), (.0, .42)]
    for side in (1, -1):
        for q, h in rings:
            for i in range(n):
                a = 2 * pi * i / n
                v.append((rad(a) * q * sin(a), -side * h, rad(a) * q * cos(a)))
    for s in range(2):
        o = s * n * len(rings)
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                q = (o + k * n + i, o + k * n + j, o + k * n + n + j, o + k * n + n + i)
                f.append(q if s else q[::-1])
    mesh('star', v, f, b, '#ff5a4a', rough=.5)
    for i in range(5):
        for d, z in ((.42, .075), (.68, .058)):
            a = 2 * pi * i / 5
            ball('dot', b, '#ffe3c2', (d * sin(a), -.37 + d * .14, d * cos(a)), (z, z * .6, z))
    face = empty('face', r)
    eyes(face, 0, -.44, .06, .15, .07)
    for fr, t in T:
        e = 1 - (1 - t) ** 3
        s = 1 + .22 * pop(t, .16)
        key(b, fr, rot=(0, 2 * pi / 5 * e * (1 if t < 1 else 0), 0), size=(s, s, s))
        key(face, fr, size=(s, s, s), rot=(0, .3 * spring(t, 2, 3), 0))


def disc(r):
    tilt = empty('tilt', r)
    tilt.rotation_euler = (pi / 2 - .16, 0, .3)
    b = empty('spin', tilt)
    P = [(1e-3, -.05), (1.06, -.05), (1.1, .0), (1.06, .05)]
    for i in range(8):
        q = 1.02 - i * .068
        P += [(q, .05), (q - .03, .034)]
    P += [(.44, .05), (1e-3, .05)]
    lathe('record', P, b, '#0c0a10', seg=80, sub=0, rough=.3, glow=0, coat=.4)
    lathe('label', [(1e-3, .075), (.4, .075), (.42, .05)], b, '#ffd21f', seg=60, sub=0)
    lathe('hole', [(1e-3, .08), (.05, .08), (.055, .05)], b, '#15111c', sub=0)
    for a, c in ((0, '#d63651'), (pi, '#2468d8')):
        ball('mark', b, c, (.24 * cos(a), .24 * sin(a), .075), (.1, .1, .02))
    for f, t in T:
        key(b, f, rot=(0, 0, -2 * pi * (1 - (1 - t) ** 2)))
        s = 1 + .1 * pop(t, .15)
        key(tilt, f, size=(s, s, s))


def sun(r):
    b = empty('spin', r)
    ball('face', r, '#ffd21f', (0, 0, 0), (.86, .5, .86), rough=.45, glow=.3)
    for i in range(12):
        a = 2 * pi * i / 12
        o = lathe('ray', [(1e-3, .3), (.09, .25), (.17, .03), (.13, -.12), (1e-3, -.14)], b, '#ffb300', at=(sin(a) * .98, 0, cos(a) * .98))
        o.rotation_euler = (0, a, 0)
    for f, t in T:
        key(b, f, rot=(0, 2 * pi / 12 * t, 0))


def light(name, at, size, power, colour, parent):
    l = D.lights.new(name, 'AREA')
    l.size, l.energy, l.color = size, power, colour
    o = D.objects.new(name, l)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location = parent, at
    c = o.constraints.new('TRACK_TO')
    c.target, c.track_axis, c.up_axis = parent, 'TRACK_NEGATIVE_Z', 'UP_Y'


def stage(names):
    s = scene()
    for n in names:
        i = TOYS.index(n)
        r = empty(n, None, (i * GAP, 0, 0))
        k, dx = FIT.get(n, (1, 0))
        toy = empty(n + ' toy', r, (dx, 0, 0))
        toy.scale = (k, k, k)
        globals()[n](toy)
        light(n + ' key', (-2.6, -3.4, 4.2), 2.4, 330, (1, .96, .9), r)
        light(n + ' rim', (3.2, 2.4, 2.2), 1.6, 210, (.8, .9, 1), r)
        light(n + ' fill', (3.0, -4.0, -.6), 3.5, 70, (1, .93, .95), r)
    for a in D.actions:  # every frame is keyed, so move straight between them
        for c in getattr(a, 'fcurves', []) or [c for l in a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]:
            for k in c.keyframe_points:
                k.interpolation = 'LINEAR'
    cam = D.objects.new('camera', D.cameras.new('camera'))
    s.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 3.1
    s.camera = cam
    return s, cam


def look(cam, n):
    cam.location = (TOYS.index(n) * GAP, -9, 1.9 + .1)
    cam.rotation_euler = (pi / 2 - .21, 0, 0)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:] or TOYS
    if cmd == 'render':
        only = os.environ.get('FRAMES')
        s, cam = stage(names)
        s.render.threads_mode, s.render.threads = 'FIXED', int(os.environ.get('THREADS', os.cpu_count()))
        for n in names:
            look(cam, n)
            for f in ([int(x) for x in only.split(',')] if only else range(1, FR + 1)):
                s.frame_set(f)
                s.render.filepath = f'{HERE}/frames/{n}-{f:02d}.png'
                B.ops.render.render(write_still=True)
    if cmd == 'save':
        s, cam = stage(TOYS)
        cam.data.ortho_scale = GAP * len(TOYS) * 1.02
        s.render.resolution_x, s.render.resolution_y = 1920, 220
        cam.location, cam.rotation_euler = (GAP * (len(TOYS) - 1) / 2, -40, 8.6), (pi / 2 - .21, 0, 0)
        B.ops.wm.save_as_mainfile(filepath=HERE + '/toys.blend', compress=True)
    if cmd == 'sheet':
        from PIL import Image
        im = Image.new('RGBA', (PX * FR, PX * len(TOYS)))
        for r, n in enumerate(TOYS):
            for f in range(FR):
                im.paste(Image.open(f'{HERE}/frames/{n}-{f + 1:02d}.png').convert('RGBA'), (f * PX, r * PX))
        im.save(HERE + '/toys.webp', quality=86, alpha_quality=90, method=6)
        print(im.size, os.path.getsize(HERE + '/toys.webp') // 1024, 'KB')
