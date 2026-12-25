"""The voices of Swell: one machined piece per sound, seen straight from above, animated and rendered in Blender Cycles.

    pip install bpy==5.3.1 pillow       # Python 3.13
    python voices.py render bass        # one, or none named for all of them; writes frames/
    python voices.py sheet              # pack the frames into voices.webp, and the dial into ../index.html
    python voices.py save               # the whole set as voices.blend: open it in Blender and press Play

All share one footprint and the light of studio.py. What moves inside is what that sound does.
A move starts fast, so its frames are packed towards the hit: frame f shows time (f / FR) ** 1.7.
The page plays them back on the same curve.
"""
import os
import sys
from math import cos, exp, hypot, pi, radians, sin

HERE = os.path.dirname(os.path.abspath(__file__))
FR, PX, GAP = 24, 160, 4
ALL = ['bells', 'lead', 'chords', 'bass', 'kick', 'hats', 'clap', 'perc', 'loop', 'dial']
DYE = dict(bells='#c88a22', lead='#d2602a', chords='#c23650', bass='#86295d', kick='#3f3ca0', hats='#2a66c6', clap='#1789b0', perc='#22907f', loop='#7d53a8', dial='#c9ccd2')
B = D = None


def scene():
    import bpy
    global B, D
    B, D = bpy, bpy.data
    B.ops.wm.read_factory_settings(use_empty=True)
    s = B.context.scene
    s.render.engine, s.cycles.device, s.cycles.samples = 'CYCLES', 'CPU', int(os.environ.get('SPP', 72))
    s.cycles.use_denoising, s.cycles.max_bounces = True, 5
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = PX
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGBA'
    s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    s.view_settings.exposure = -.62
    s.frame_start, s.frame_end, s.render.fps = 1, FR, 30
    w = D.worlds.new('room')
    s.world = w
    w.use_nodes = True
    b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value, b.inputs[1].default_value = (.95, .97, 1, 1), .34
    return s


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]


# name: colour, roughness, metallic, turned (reflections stretched round the axis, as a lathe leaves them)
MAT = {'raw': ('#f3efe6', .2, 1, 0), 'turned': ('#e4e2dc', .3, 1, .75), 'graphite': ('#26272b', .5, .4, 0), 'rubber': ('#17181b', .6, 0, 0),
       'skin': ('#ece8df', .45, 0, 0), 'well': ('#1d1e22', .7, 0, 0)}


def mat(name):
    if name in D.materials:
        return D.materials[name]
    h, rough, metal, turned = MAT.get(name) or (DYE[name.split()[0]], .3, 1, .6 if name.endswith('turned') else 0)
    m = D.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    p = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value, p['Roughness'].default_value, p['Metallic'].default_value = srgb(h), rough, metal
    if turned:
        g = t.nodes.new('ShaderNodeTangent')
        g.direction_type, g.axis = 'RADIAL', 'Z'
        t.links.new(g.outputs[0], p['Tangent'])
        p['Anisotropic'].default_value = turned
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


def plate(name, pts, z0, z1, parent, m, bevel=.03, **k):
    """A flat piece cut from sheet, with a chamfered edge."""
    n = len(pts)
    o = mesh(name, [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts],
             [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], parent, m, **k)
    b = o.modifiers.new('cut', 'BEVEL')
    b.width, b.segments, b.limit_method, b.angle_limit = bevel, 1, 'ANGLE', radians(40)
    return o


def arc(q, a, b, n=24):
    return [(q * cos(a + (b - a) * i / n), q * sin(a + (b - a) * i / n)) for i in range(n + 1)]


def spring(t, turns=2, damp=4.):
    """Starts at rest, kicks at once, rings and settles back to rest."""
    return exp(-damp * t) * sin(2 * pi * turns * t) * (1 - t) ** .5


def ease(t):
    return 1 - (1 - t) ** 3


def pop(t, peak=.12):
    return ease(t / peak) if t < peak else (1 - ease((t - peak) / (1 - peak)))


T = [(f + 1, (f / FR) ** 1.7) for f in range(FR)]


def body(r, name):
    """What they all share: a cut ring round a dark well."""
    lathe('ring', [(.86, -.3), (1, -.3), (1, .1), (.95, .16), (.89, .16), (.86, .12)], r, 'raw', closed=True, seg=128)
    lathe('well', [(0, -.28), (.87, -.28)], r, 'well')


def bells(r):
    # a comb of tines that shiver
    lathe('dish', [(0, -.1), (.3, -.12), (.84, -.22)], r, 'bells turned')
    for i in range(12):
        q = 2 * pi * i / 12
        a = empty('pivot', r, rot=(0, 0, q))
        w = .052
        plate('tine', [(.2, -w * .55), (.8, -w), (.8, w), (.2, w * .55)], -.04, .06, a, 'raw', .015)
        for f, t in T:
            key(a, f, rot=(0, 0, q + (.17 if i % 2 else -.17) * spring(t, 4, 3.2)))
    lathe('hub', [(0, .2), (.2, .2), (.24, .15), (.24, -.05)], r, 'bells turned')


def lead(r):
    # an iris that opens for the note
    lathe('light', [(0, -.2), (.8, -.2)], r, 'raw')
    n = 8
    rim = rod('rim', .87, -.5, .5, r, 'well', r=0)
    rim.hide_render = True
    for i in range(n):
        q = 2 * pi * i / n
        a = empty('pivot', r, (.76 * cos(q), .76 * sin(q), 0), (0, 0, q))
        z = -.16 + .03 * i
        o = plate('blade', [(x - .62, y + .3) for x, y in arc(.66, 0, 2 * pi, 40)[:-1]], z, z + .025, a, 'lead', .01, rot=(.05, 0, 0))
        c = o.modifiers.new('inside the ring', 'BOOLEAN')
        c.operation, c.object = 'INTERSECT', rim
        for f, t in T:
            key(a, f, rot=(0, 0, q - .62 - .5 * pop(t)))
    lathe('collar', [(.72, .1), (.86, .1), (.86, .16), (.75, .16)], r, 'lead turned', closed=True)


def chords(r):
    # three rings, three notes: they turn against each other and lock again
    for i, (q0, q1, m) in enumerate(((.62, .83, 'chords turned'), (.37, .59, 'raw'), (.12, .34, 'chords turned'))):
        o = empty('turn', r)
        for k in range(3):
            a = 2 * pi * k / 3 + .4 * i
            plate('sector', arc(q1, a + .07 / q1, a + 2 * pi / 3 - .07 / q1) + arc(q0, a + .07 / q0, a + 2 * pi / 3 - .07 / q0)[::-1], -.16, -.02 + .07 * i, o, m, .025)
        for f, t in T:
            key(o, f, rot=(0, 0, (1 if i % 2 else -1) * 2 * pi / 3 * ease(max(0, min(1, (t - .03 * i) / .9)))))


def bass(r):
    c = empty('cone', r)
    lathe('surround', [(.62, .0), (.66, .09), (.74, .13), (.82, .09), (.86, .0)], r, 'rubber')
    lathe('paper', [(.66, .03), (.62, .02), (.26, -.24), (0, -.24)], c, 'bass turned')
    lathe('cap', [(.27 * sin(pi / 2 * i / 12), -.24 + .17 * cos(pi / 2 * i / 12)) for i in range(13)], c, 'raw')
    for f, t in T:
        key(c, f, loc=(0, 0, .42 * spring(t, 3, 2.6)), size=(1, 1, 1 + 1.1 * spring(t, 3, 2.6)))


def kick(r):
    lathe('hoop', [(.7, -.1), (.86, -.1), (.86, .12), (.7, .12)], r, 'kick turned', closed=True, r=.03)
    for i in range(8):
        q = pi / 4 * i + pi / 8
        rod('lug', .05, .08, .2, r, 'raw', at=(.78 * cos(q), .78 * sin(q), 0), r=.02)
    n = 28
    skins = []
    s = lathe('skin', [(.71 * i / n, 0) for i in range(n + 1)], r, 'skin')
    s.shape_key_add(name='rest')
    for k in range(2):     # two standing waves, mixed over time, are enough to read as a struck head
        b = s.shape_key_add(name=f'wave{k}')
        for v in b.data:
            q = hypot(v.co.x, v.co.y) / .71
            v.co.z = (1 - q * q) * (cos(pi * q * (1.5 + 2 * k)))
        b.slider_min = -1
        skins.append(b)
    pad = rod('pad', .2, -.02, .035, r, 'kick', r=.015)
    for f, t in T:
        a = -.3 * exp(-5 * t) * cos(2 * pi * 3 * t) * (1 - t) if t else 0
        c = .13 * exp(-7 * t) * sin(2 * pi * 6 * t)
        for b, v in zip(skins, (a, c)):
            b.value = v
            b.keyframe_insert('value', frame=f)
        key(pad, f, loc=(0, 0, a + c + .01))


def hats(r):
    # two slotted discs: the open hat is the gap between them
    lathe('under', [(0, -.18), (.83, -.18)], r, 'raw')
    o = empty('turn', r)
    n = 12
    for i in range(n):
        a = 2 * pi * i / n
        plate('leaf', arc(.83, a, a + pi / n * 1.25, 8) + arc(.25, a, a + pi / n * 1.25, 8)[::-1], -.06, .02, o, 'hats', .02)
    lathe('boss', [(0, .12), (.16, .12), (.27, .04), (.27, -.06)], o, 'hats turned')
    for f, t in T:
        key(o, f, rot=(0, 0, 2 * pi / n * ease(min(1, t / .5)) + .12 * spring(t, 5, 5)))


def clap(r):
    for s in (1, -1):
        o = empty('half', r)
        d = .3
        q = .8
        a = pi / 2 - .22
        plate('palm', [(x - .02, y) for x, y in arc(q, -a, a, 40)], -.14, .06, o, 'clap', .05)
        plate('face', [(.16, -.66), (.24, -.66), (.24, .66), (.16, .66)], -.14, .1, o, 'raw', .02)
        o.rotation_euler = (0, 0, .5 + (0 if s > 0 else pi))
        for f, t in T:
            g = .165 * min(1, t / .02) if t < .16 else .165 * (1 - ease((t - .16) / .84))
            key(o, f, loc=(-s * g * cos(.5), -s * g * sin(.5), 0))


def perc(r):
    lathe('dish', [(0, -.16), (.5, -.2), (.84, -.1)], r, 'perc turned')
    o = empty('turn', r)
    for i in range(3):
        q = 2 * pi * i / 3 + .5
        ball('ball', .2, o, 'raw', (.52 * cos(q), .52 * sin(q), .04))
    lathe('hub', [(0, .14), (.14, .14), (.18, .08), (.18, -.2)], r, 'perc turned')
    for f, t in T:
        key(o, f, rot=(0, 0, -2 * pi / 3 * ease(t)))


def loop(r):
    # tape on a reel
    lathe('tape', [(.3, .0), (.78, .0), (.78, -.2)], r, 'loop turned')
    o = empty('turn', r)
    lathe('hub', [(0, .06), (.1, .06), (.1, .1), (.3, .1), (.3, -.1)], o, 'raw')
    for i in range(3):
        q = 2 * pi * i / 3
        plate('arm', [(.2, -.085), (.8, -.13), (.8, .13), (.2, .085)], .05, .12, o, 'raw', .02, rot=(0, 0, q))
    for f, t in T:
        key(o, f, rot=(0, 0, -2 * pi / 3 * ease(t)))


def dial(r):
    # no marker: the page draws it, so it can turn as smoothly as the screen allows
    n = 72
    lathe('grip', [(0, .3), (.8, .3), (.88, .24), (.98, .2), (1, .14), (1, -.3)], r, 'dial', seg=n * 6, warp=lambda a, q, z: 1 - (.022 * (.5 + .5 * cos(a * n)) if q > .9 else 0))
    lathe('face', [(0, .315), (.76, .315), (.79, .3)], r, 'turned')
    lathe('dish', [(0, .30), (.42, .322), (.46, .322), (.47, .315)], r, 'turned')


def panel(name, at, w, h, power, colour, parent):
    l = D.lights.new(name, 'AREA')
    l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', w, h, power, colour
    o = D.objects.new(name, l)
    B.context.scene.collection.objects.link(o)
    o.parent, o.location = parent, at
    c = o.constraints.new('TRACK_TO')
    c.target, c.track_axis, c.up_axis = parent, 'TRACK_NEGATIVE_Z', 'UP_Y'


def stage(names):
    s = scene()
    for n in names:
        r = empty(n, None, (ALL.index(n) * GAP, 0, 0))
        if n != 'dial':
            body(r, n)
        globals()[n](r)
        panel(n + ' key', (-4.2, 4.2, 3.6), 3, 3, 420, (1, .95, .88), r)
        panel(n + ' overhead', (-.8, 1.6, 6), 5, 2, 260, (1, .985, .96), r)
        panel(n + ' rim', (3.6, -3.6, 1.6), 4, .8, 120, (.86, .93, 1), r)
    for a in D.actions:  # every frame is keyed, so move straight between them
        for c in [c for l in a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]:
            for k in c.keyframe_points:
                k.interpolation = 'LINEAR'
    cam = D.objects.new('camera', D.cameras.new('camera'))
    s.collection.objects.link(cam)
    s.camera, cam.data.type, cam.data.sensor_width = cam, 'PERSP', 36
    cam.data.lens = 36 * 7 / 2.16        # seven units up, so what rises also grows a little
    return s, cam


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:] or ALL
    if cmd == 'render':
        only = os.environ.get('FRAMES')
        s, cam = stage(names)
        s.render.threads_mode, s.render.threads = 'FIXED', int(os.environ.get('THREADS', os.cpu_count()))
        for n in names:
            cam.location = (ALL.index(n) * GAP, 0, 7)
            for f in ([int(x) for x in only.split(',')] if only else [1] if n == 'dial' else range(1, FR + 1)):
                s.frame_set(f)
                s.render.filepath = f'{HERE}/frames/{n}-{f:02d}.png'
                B.ops.render.render(write_still=True)
    if cmd == 'save':
        s, cam = stage(ALL)
        cam.data.type, cam.data.ortho_scale, cam.location = 'ORTHO', GAP * len(ALL), (GAP * (len(ALL) - 1) / 2, 0, 20)
        s.render.resolution_x, s.render.resolution_y = 1920, 200
        B.ops.wm.save_as_mainfile(filepath=HERE + '/voices.blend', compress=True)
    if cmd == 'sheet':
        # the page never shows a voice above 52 px, so 112 is sharp on a double-density screen and quick to decode
        import base64
        import re
        from PIL import Image
        q = 112
        one = lambda n, f, w: Image.open(f'{HERE}/frames/{n}-{f:02d}.png').convert('RGBA').resize((w, w), Image.LANCZOS)
        im = Image.new('RGBA', (q * FR, q * (len(ALL) - 1)))
        for r, n in enumerate(ALL[:-1]):
            for f in range(FR):
                im.paste(one(n, f + 1, q), (f * q, r * q))
        im.save(HERE + '/voices.webp', quality=92, alpha_quality=95, method=6)
        # the dial is the play button, so it travels inside the page and is there from the start
        one('dial', 1, PX).save(HERE + '/dial.webp', quality=92, alpha_quality=95, method=6)
        d, page = base64.b64encode(open(HERE + '/dial.webp', 'rb').read()).decode(), HERE + '/../index.html'
        s, k = re.subn(r"--dial:url\([^)]*\)", f'--dial:url(data:image/webp;base64,{d})', open(page).read())
        assert k == 1
        open(page, 'w').write(s)
        print(im.size, os.path.getsize(HERE + '/voices.webp') // 1024, 'KB, dial', os.path.getsize(HERE + '/dial.webp') // 1024, 'KB')
