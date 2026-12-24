"""Models, animates and renders Swell's instruments with Blender Cycles.

    pip install bpy==5.3.1 pillow              # Blender as a Python module (Python 3.13)
    python instruments.py render drum bell     # frames for some, or all of them, into frames/
    python instruments.py sheet                # packs frames/ into instruments.webp
    python instruments.py save                 # writes instruments.blend, to open in Blender and play

One material family: ceramic and graphite throughout, brass for melody, steel for rhythm.
Each plays 20 frames that start and end at rest, so any note can restart it.
"""
import sys, os
from math import sin, cos, pi, exp, radians, hypot, atan2, tan
HERE = os.path.dirname(os.path.abspath(__file__))
FR, PX, GAP = 20, 192, 8.0
ALL = ['bell', 'gyro', 'stack', 'woofer', 'drum', 'cymbals', 'castanet', 'shaker', 'reel', 'dial']
TILT = .4  # the camera looks down on everything by this much


def scene():
    import bpy
    global B, D
    B, D = bpy, bpy.data
    B.ops.wm.read_factory_settings(use_empty=True)
    s = B.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 64
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 6
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = PX
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = .55
    s.frame_start, s.frame_end, s.render.fps = 1, FR, 30
    # a photo studio: dark floor, soft grey walls, bright ceiling, so metal has something to reflect
    w = D.worlds.new('studio')
    s.world = w
    w.use_nodes = True
    t = w.node_tree
    bg = t.nodes.get('Background') or t.nodes.new('ShaderNodeBackground')
    co, sp, ramp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ'), t.nodes.new('ShaderNodeValToRGB')
    mp = t.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -1
    t.links.new(co.outputs['Generated'], sp.inputs[0])
    t.links.new(sp.outputs[2], mp.inputs[0])
    t.links.new(mp.outputs[0], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bg.inputs[0])
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .3, (.05, .05, .06, 1)
    e[1].position, e[1].color = .92, (1, .98, .96, 1)
    for p, v in ((.5, .2), (.68, .42)):
        n = e.new(p)
        n.color = (v, v, v * 1.05, 1)
    bg.inputs[1].default_value = .8
    return s


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


# name: colour, roughness, metallic, clear coat
MAT = {'ceramic': ('#efece6', .34, 0, .5), 'graphite': ('#24262c', .42, .3, .15), 'brass': ('#d8a052', .24, 1, 0),
       'steel': ('#c3c9d2', .22, 1, 0), 'rubber': ('#141519', .65, 0, 0), 'satin': ('#d9dbe0', .38, 1, 0)}


def mat(name):
    if name in D.materials:
        return D.materials[name]
    h, rough, metal, coat = MAT[name]
    m = D.materials.new(name)
    m.use_nodes = True
    p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value = srgb(h)
    p['Roughness'].default_value = rough
    p['Metallic'].default_value = metal
    p['Coat Weight'].default_value = coat
    p['Coat Roughness'].default_value = .12
    return m


def empty(name, parent=None, at=(0, 0, 0), rot=(0, 0, 0)):
    o = D.objects.new(name, None)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location, o.rotation_euler = parent, at, rot
    return o


def mesh(name, verts, faces, parent, m, at=(0, 0, 0), rot=(0, 0, 0)):
    me = D.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=radians(40))
    o = D.objects.new(name, me)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location, o.rotation_euler = parent, at, rot
    me.materials.append(mat(m))
    return o


def fillet(P, r, n=5, closed=False):
    """Round every corner of a profile, the way a machined edge catches the light."""
    o, k = [], len(P)
    for i, b in enumerate(P):
        if not closed and i in (0, k - 1):
            o.append(b)
            continue
        a, c = P[i - 1], P[(i + 1) % k]
        la, lc = hypot(a[0] - b[0], a[1] - b[1]), hypot(c[0] - b[0], c[1] - b[1])
        q = min(r, la * .45, lc * .45)
        s = (b[0] + (a[0] - b[0]) * q / la, b[1] + (a[1] - b[1]) * q / la)
        e = (b[0] + (c[0] - b[0]) * q / lc, b[1] + (c[1] - b[1]) * q / lc)
        for j in range(n + 1):
            t = j / n
            o.append(tuple((1 - t) ** 2 * s[d] + 2 * t * (1 - t) * b[d] + t * t * e[d] for d in (0, 1)))
    return o


def lathe(name, prof, parent, m, seg=96, r=0, closed=False, warp=None, **k):
    """Spin a profile of (radius, height) round the vertical axis."""
    if r:
        prof = fillet(prof, r, closed=closed)
    n, v, f = len(prof), [], []
    for i in range(seg):
        a = 2 * pi * i / seg
        for q, z in prof:
            q = max(q, 1e-4) * (warp(a, q, z) if warp else 1)
            v.append((q * cos(a), q * sin(a), z))
    for i in range(seg):
        j = (i + 1) % seg
        for h in range(n if closed else n - 1):
            g = (h + 1) % n
            f.append((i * n + h, j * n + h, j * n + g, i * n + g))
    return mesh(name, v, f, parent, m, **k)


def rod(name, q, a, b, parent, m, r=.03, **k):
    return lathe(name, [(0, a), (q, a), (q, b), (0, b)], parent, m, seg=48, r=r, **k)


def ball(name, q, parent, m, at=(0, 0, 0)):
    return lathe(name, [(q * sin(pi * i / 32), -q * cos(pi * i / 32)) for i in range(33)], parent, m, seg=64, at=at)


def band(name, q0, q1, h, parent, m, r=.03, **k):
    return lathe(name, [(q0, -h / 2), (q1, -h / 2), (q1, h / 2), (q0, h / 2)], parent, m, r=r, closed=True, **k)


def key(o, f, loc=None, rot=None, size=None):
    for name, v in (('location', loc), ('rotation_euler', rot), ('scale', size)):
        if v is not None:
            setattr(o, name, v)
            o.keyframe_insert(name, frame=f)


def spring(t, turns=2, damp=4.):
    """Starts at rest, kicks at once, rings and settles back to rest."""
    return exp(-damp * t) * sin(2 * pi * turns * t) * (1 - t) ** .5


def ease(t):
    return 1 - (1 - t) ** 3


def pop(t, peak=.14):
    return (t / peak if t < peak else ((1 - t) / (1 - peak)) ** 2.2)


T = [(f + 1, f / FR) for f in range(FR)]


def bell(r):
    rod('post', .055, .55, 1.28, r, 'graphite')
    rod('cap', .15, .68, .8, r, 'graphite')
    b = empty('swing', r, (0, 0, .7))
    P = [(0, 0), (.3, -.03), (.62, -.2), (.83, -.52), (.92, -.9), (1.0, -1.12), (1.0, -1.18), (.93, -1.18), (.84, -.9), (.74, -.52), (.5, -.2), (0, -.1)]
    lathe('bell', fillet(P, .12), b, 'brass')
    a = empty('arm', r, (1.12, -.5, .95))
    rod('arm', .032, -1.12, 0, a, 'steel')
    ball('striker', .17, a, 'ceramic', (0, 0, -1.2))
    for f, t in T:
        key(b, f, rot=(.05 * spring(t, 2.5, 2.4), .17 * spring(t, 2.5, 2.2), 0))
        key(a, f, rot=(0, .52 * (sin(pi * min(1, t / .1)) if t < .1 else 0) - .3 * spring(max(0, t - .1), 1.5, 2.6), 0))


def gyro(r):
    a = empty('outer', r, rot=(0, 0, .5))
    band('outer', 1.08, 1.24, .2, a, 'brass', rot=(pi / 2, 0, 0))
    b = empty('middle', a)
    band('middle', .78, .92, .17, b, 'ceramic', rot=(0, pi / 2 + .5, 0))
    ball('core', .36, b, 'graphite')
    for s in (-1, 1):
        rod('axle', .035, .86, 1.12, a, 'steel', rot=(0, 0 if s > 0 else pi, 0))
    for f, t in T:
        key(a, f, rot=(0, 0, .5 + pi * ease(t)))
        key(b, f, rot=(0, 0, -2 * pi * ease(t)))


def stack(r):
    rod('spindle', .07, -1.0, 1.15, r, 'graphite')
    lathe('base', [(0, -1.02), (.5, -1.02), (.5, -.9), (0, -.9)], r, 'graphite', r=.04)
    for i, m in enumerate(('ceramic', 'brass', 'ceramic')):
        o = band('disc', .1, 1.14 - i * .17, .24, r, m, r=.08)
        for f, t in T:
            d = max(0, t - i * .035)
            key(o, f, loc=(0, 0, -.72 + i * .27 + (i * .28 + .1) * pop(d, .18)))


def woofer(r):
    a = empty('aim', r, (0, 0, -.02), rot=(.92, 0, .5))
    band('frame', .92, 1.26, .26, a, 'graphite', r=.05)
    for i in range(6):
        q = pi / 3 * i + .3
        rod('screw', .055, .12, .16, a, 'brass', at=(1.1 * cos(q), 1.1 * sin(q), 0), r=.02)
    c = empty('cone', a)
    lathe('surround', [(.74, .02), (.78, .1), (.85, .13), (.92, .1), (.95, .02)], c, 'rubber', r=.04)
    lathe('cone', [(.77, .06), (.72, .04), (.3, -.3), (0, -.3)], c, 'ceramic', r=.05)
    lathe('cap', [(.33 * sin(pi / 2 * i / 12), -.29 + .2 * cos(pi / 2 * i / 12)) for i in range(13)], c, 'brass')
    lathe('back', [(0, -.4), (.95, -.4), (.95, -.1)], a, 'rubber')
    for f, t in T:
        key(c, f, loc=(0, 0, .3 * spring(t, 3, 2.8)))


def drum(r):
    lathe('shell', [(.98, -.92), (1.02, -.92), (1.02, -.1), (.98, -.1)], r, 'graphite', r=.03)
    for z in (-.88, -.12):
        band('hoop', 1.0, 1.12, .13, r, 'steel', at=(0, 0, z))
    for i in range(8):
        q = pi / 4 * i + .2
        rod('lug', .045, -.78, -.22, r, 'steel', at=(1.08 * cos(q), 1.08 * sin(q), 0), r=.03)
    skin = lathe('skin', [(1.0 * (1 - i / 14), .16 * (1 - (1 - i / 14) ** 2) ** 2) for i in range(15)], r, 'ceramic', at=(0, 0, -.1))
    s = ball('ball', .3, r, 'steel')
    for f, t in T:
        dent = -.9 * exp(-9 * t) * cos(2 * pi * 3.5 * t) * (1 - t) if t > 0 else 0
        key(skin, f, size=(1, 1, dent if abs(dent) > .02 else .02))
        h = .16 * dent
        u, v = (t - .04) / .6, (t - .64) / .24
        jump = 2.5 * u * (1 - u) if 0 < u < 1 else .55 * v * (1 - v) * 4 * .4 if 0 < v < 1 else 0
        key(s, f, loc=(0, 0, .2 + (h if t < .05 else 0) + jump))


def cymbals(r):
    rod('rod', .045, -1.15, 1.2, r, 'graphite')
    P = [(.06, .16), (.2, .15), (.3, .06), (.7, .02), (1.24, -.1), (1.24, -.125), (.7, -.01), (.3, .03), (.2, .11), (.06, .12)]
    lo = lathe('lower', [(q, -z) for q, z in P][::-1], r, 'steel', closed=True, r=.03, at=(0, 0, -.3))
    up = empty('upper', r)
    lathe('upper', P, up, 'steel', closed=True, r=.03)
    rod('clutch', .12, .16, .36, up, 'graphite')
    lathe('foot', [(0, -1.16), (.42, -1.16), (.42, -1.06), (0, -1.06)], r, 'graphite', r=.04)
    for f, t in T:
        z = .1 - .27 * exp(-((t - .06) / .05) ** 2) + .3 * (t > .06) * exp(-4 * t) * sin(pi * min(1, (t - .06) / .5)) if t else .1
        key(up, f, loc=(0, 0, z), rot=(.1 * spring(t, 3, 3), .1 * spring(max(0, t - .04), 3, 3), 0))
        key(lo, f, rot=(.03 * spring(t, 3, 4), 0, 0))


def castanet(r):
    b = empty('aim', r, (0, .1, -.3), rot=(0, 0, .55))
    P = [(0, .34), (.5, .32), (.86, .2), (1.04, .02), (1.0, 0), (.8, .02), (.45, .12), (0, .14)]
    rest, H = .62, []
    for s, m in ((-1, 'graphite'), (1, 'ceramic')):
        h = empty('hinge', b, (0, 1.0, 0))
        lathe('shell', [(q, z * s) for q, z in P][::s], h, m, r=.07, at=(0, -1.0, .02 * s))
        H.append((h, s))
    for x in (-.2, .2):
        ball('pin', .1, b, 'steel', (x, 1.02, 0))
    for f, t in T:
        a = rest * (1 - t / .08) if t < .08 else rest * (1 - exp(-6 * (t - .08)) * cos(2 * pi * 1.3 * (t - .08)) * (1 - t))
        for h, s in H:
            key(h, f, rot=(-a * (.85 if s > 0 else -.25), 0, 0))


def shaker(r):
    a = empty('axis', r, rot=(0, .95, .25))
    c = empty('shake', a)
    q, h = .5, .52
    half = [(q * sin(pi / 2 * i / 14), h + q * cos(pi / 2 * i / 14)) for i in range(15)] + [(q, .07), (0, .07)]
    lathe('upper', half, c, 'ceramic')
    lathe('lower', [(x, -z) for x, z in half][::-1], c, 'graphite')
    band('ring', .3, .54, .16, c, 'steel')
    for f, t in T:
        s = spring(t, 3, 2.6)
        key(c, f, loc=(0, 0, .3 * s), rot=(0, .28 * spring(t, 2, 2.6), 0))


def reel(r):
    a = empty('aim', r, rot=(pi / 2 - TILT - .25, 0, .35))
    s = empty('spin', a)
    band('rim', .98, 1.26, .12, s, 'steel')
    lathe('hub', [(0, -.08), (.44, -.08), (.44, .1), (0, .1)], s, 'steel', r=.03)
    lathe('nut', [(0, .1), (.17, .1), (.17, .2), (0, .2)], s, 'graphite', r=.03)
    band('tape', .46, .8, .06, a, 'rubber', at=(0, 0, -.08))
    for i in range(3):
        q, w = 2 * pi * i / 3, .2
        v = [(x * cos(q) - y * sin(q), x * sin(q) + y * cos(q), z) for z in (-.045, .045) for x, y in ((.4, -w), (1.05, -w * 1.5), (1.05, w * 1.5), (.4, w))]
        mesh('spoke', v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], s, 'steel')
    for f, t in T:
        key(s, f, rot=(0, 0, -2 * pi / 3 * ease(t)))


def dial(r):
    a = empty('aim', r, rot=(pi / 2 - TILT, 0, 0))
    lathe('collar', [(0, -.2), (1.3, -.2), (1.3, -.02), (0, -.02)], a, 'graphite', r=.06)
    s = empty('spin', a)
    lathe('knob', [(0, -.02), (1.13, -.02), (1.13, .24), (0, .24)], s, 'satin', seg=240, r=.07, warp=lambda a, q, z: 1 - .012 * (cos(a * 60) > 0) * (q > 1.08))
    lathe('face', [(0, .245), (.86, .245), (.9, .225), (.94, .245)], s, 'satin', r=.01)
    rod('notch', .075, .235, .262, s, 'graphite', at=(0, 1.015, 0), r=.01)
    for f, t in T:
        key(s, f, rot=(0, 0, -2 * pi * t))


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
        r = empty(n, None, (ALL.index(n) * GAP, 0, 0))
        globals()[n](empty(n + ' model', r))
        light(n + ' key', (-2.8, -2.8, 4.6), 2.2, 300, (1, .97, .93), r)
        light(n + ' edge', (3.4, 1.8, 2.6), 1.2, 240, (.86, .92, 1), r)
        light(n + ' fill', (2.6, -4.4, .4), 3.5, 45, (1, 1, 1), r)
    for a in D.actions:  # every frame is keyed, so move straight between them
        for c in [c for l in a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]:
            for k in c.keyframe_points:
                k.interpolation = 'LINEAR'
    cam = D.objects.new('camera', D.cameras.new('camera'))
    s.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 3.1
    s.camera = cam
    return s, cam


def look(cam, x, far=9):
    cam.location, cam.rotation_euler = (x, -far * cos(TILT), far * sin(TILT)), (pi / 2 - TILT, 0, 0)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:] or ALL
    if cmd == 'render':
        only = os.environ.get('FRAMES')
        s, cam = stage(names)
        s.render.threads_mode, s.render.threads = 'FIXED', int(os.environ.get('THREADS', os.cpu_count()))
        for n in names:
            look(cam, ALL.index(n) * GAP)
            for f in ([int(x) for x in only.split(',')] if only else range(1, FR + 1)):
                s.frame_set(f)
                s.render.filepath = f'{HERE}/frames/{n}-{f:02d}.png'
                B.ops.render.render(write_still=True)
    if cmd == 'save':
        s, cam = stage(ALL)
        cam.data.ortho_scale = GAP * len(ALL) * 1.02
        s.render.resolution_x, s.render.resolution_y = 1920, 220
        look(cam, GAP * (len(ALL) - 1) / 2, 40)
        B.ops.wm.save_as_mainfile(filepath=HERE + '/instruments.blend', compress=True)
    if cmd == 'sheet':
        from PIL import Image, ImageFilter
        im = Image.new('RGBA', (PX * FR, PX * len(ALL)))
        for r, n in enumerate(ALL):
            for f in range(FR):
                p = Image.open(f'{HERE}/frames/{n}-{f + 1:02d}.png').convert('RGBA')
                c = Image.new('RGBA', (PX, PX))
                shade = Image.new('L', (PX, PX))
                shade.paste(p.getchannel('A').point(lambda a: a * .42), (0, 7))
                c.putalpha(shade.filter(ImageFilter.GaussianBlur(6)))
                c.alpha_composite(p)
                im.paste(c, (f * PX, r * PX))
        im.save(HERE + '/instruments.webp', quality=88, alpha_quality=92, method=6)
        print(im.size, os.path.getsize(HERE + '/instruments.webp') // 1024, 'KB')
