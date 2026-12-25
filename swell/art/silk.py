"""How silk catches the light, and the glazed rings that guide it: both path-traced in Blender Cycles.

    pip install bpy==5.3.1 pillow       # Python 3.13
    python silk.py sheen                # lights a bundle of fibres at every angle, measures it, and writes the curve into ../index.html
    python silk.py ring                 # renders the ring and writes it into ../index.html
    python silk.py save                 # both scenes as silk.blend

The page draws its strings on the graphics card. How bright each stretch is depends on which way it runs,
looked up in the curve measured here, so a rising cord and a falling one catch the light as they would on a loom.
"""
import base64
import io
import os
import re
import sys
from math import cos, pi, radians, sin

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.environ.get('PAGE') or os.path.join(HERE, '..', 'index.html')
D = bpy.data
N, COLS = 33, 11  # angles from -90 to 90 degrees, laid out as tiles


def scene(px, py, spp, clear):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine, s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'CYCLES', 'CPU', spp, clear
    s.cycles.max_bounces = 12
    s.render.resolution_x, s.render.resolution_y, s.render.film_transparent = px, py, clear
    w = D.worlds.new('room')
    s.world = w
    w.use_nodes = True
    b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value, b.inputs[1].default_value = (1, .97, .92, 1), .1
    return s


def add(name, data, at=(0, 0, 0), turn=(0, 0, 0)):
    o = D.objects.new(name, data)
    o.location, o.rotation_euler = at, turn
    bpy.context.scene.collection.objects.link(o)
    return o


def lamp(name, at, size, watts, tint=(1, 1, 1), long=None):
    from mathutils import Vector
    a = D.lights.new(name, 'AREA')
    a.shape, a.size, a.size_y, a.energy, a.color = 'RECTANGLE', size, long or size, watts, tint
    add(name, a, at, (-Vector(at)).to_track_quat('-Z', 'Y').to_euler())


def camera(wide):
    c = D.cameras.new('above')
    c.type, c.ortho_scale = 'ORTHO', wide
    bpy.context.scene.camera = add('above', c, (0, 0, 30))


def material(name, kind):
    m = D.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    b, o = t.nodes.new(kind), t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(b.outputs[0], o.inputs[0])
    return m, b


# the light is far away and the same for every tile: a long softbox at the upper left, a low one opposite
def lights(k=1.0):
    lamp('key', (-46, 40, 58), 26, 90000 * k, (1, .97, .92), 60)
    lamp('low', (60, -34, 20), 14, 16000 * k, (.86, .92, 1), 50)


def sheen():
    rows = N // COLS
    s = scene(COLS * 40, rows * 40, 96, False)
    m, b = material('silk', 'ShaderNodeBsdfHairPrincipled')
    b.parametrization = 'COLOR'
    for k, v in {'Color': (.72, .72, .72, 1), 'Roughness': .24, 'Radial Roughness': .42, 'Random Roughness': .2}.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    rng, per, pts = np.random.default_rng(4), 90, 9
    pos, rad = [], []
    for i in range(N):
        a, cx, cy = radians(-90 + 180 * i / (N - 1)), i % COLS - (COLS - 1) / 2, (rows - 1) / 2 - i // COLS
        for k in range(per):
            off, sag, lift = (k / (per - 1) - .5) * .9, rng.normal(0, .02), rng.uniform(0, .06)
            for p in range(pts):
                u = (p / (pts - 1) - .5) * .92
                v = off + sag * sin(u * 7 + k)
                pos.append((cx + u * cos(a) - v * sin(a), cy + u * sin(a) + v * cos(a), lift + .05 * cos(u * 3.2)))
                rad.append(.0075)
    h = D.hair_curves.new('strands')
    h.add_curves([pts] * (per * N))
    h.attributes['position'].data.foreach_set('vector', np.array(pos, 'f').ravel())
    (h.attributes.get('radius') or h.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.array(rad, 'f'))
    h.materials.append(m)
    add('strands', h)
    camera(COLS)
    lights()
    return s


def ring():
    s = scene(256, 256, 160, True)
    s.view_settings.view_transform = 'Standard'
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = .035
    m, b = material('glaze', 'ShaderNodeBsdfPrincipled')
    for k, v in {'Base Color': (.80, .73, .62, 1), 'Roughness': .42, 'Coat Weight': 1, 'Coat Roughness': .04, 'Subsurface Weight': 0}.items():
        if k in b.inputs:
            b.inputs[k].default_value = v
    # a rounded section turned once round the axis: flat enough to hold, round enough for a string to run through
    R, wide, tall, seg, turns = 4.2, .72, .8, 40, 160
    V = [((R + wide * np.sign(cos(q)) * abs(cos(q)) ** .9) * cos(t), (R + wide * np.sign(cos(q)) * abs(cos(q)) ** .9) * sin(t), tall * np.sign(sin(q)) * abs(sin(q)) ** .9)
         for t in (2 * pi * i / turns for i in range(turns)) for q in (2 * pi * j / seg for j in range(seg))]
    F = [(i * seg + j, (i + 1) % turns * seg + j, (i + 1) % turns * seg + (j + 1) % seg, i * seg + (j + 1) % seg) for i in range(turns) for j in range(seg)]
    me = D.meshes.new('ring')
    me.from_pydata(V, [], F)
    me.shade_smooth()
    me.materials.append(m)
    add('ring', me)
    camera(10)
    # one low softbox at the upper left, and a thin cool edge from the far side
    lamp('key', (-40, 36, 30), 14, 62000, (1, .95, .87), 34)
    lamp('edge', (44, -40, 12), 4, 9000, (.72, .84, 1), 40)
    return s


def shoot(s, path, fmt='PNG'):
    s.render.image_settings.file_format = fmt
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def put(pattern, text):
    p = open(PAGE, encoding='utf8').read()
    p, n = re.subn(pattern, lambda _: text, p, count=1)
    assert n, f'no place for {pattern}'
    open(PAGE, 'w', encoding='utf8').write(p)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
    if what == 'sheen':
        s = sheen()
        path = os.path.join(HERE, 'frames', 'sheen.exr')
        shoot(s, path, 'OPEN_EXR')
        im = D.images.load(path)
        w, h = im.size
        a = np.array(im.pixels[:], 'f').reshape(h, w, 4)[::-1, :, :3] @ np.array([.2126, .7152, .0722])
        t = h // (N // COLS)
        v = np.array([a[i // COLS * t + 10:i // COLS * t + t - 10, i % COLS * t + 10:i % COLS * t + t - 10].mean() for i in range(N)])
        v = np.convolve(np.r_[v[-3:-1], v, v[1:3]], [.1, .2, .4, .2, .1], 'valid')  # -90 and 90 degrees are the same direction
        v = v / v.max()
        print('sheen', ' '.join(f'{x:.2f}' for x in v))
        if 'dry' not in sys.argv:
            put(r'const float SILK\[33\]=float\[33\]\([^)]*\);', 'const float SILK[33]=float[33](' + ','.join(f'{x:.3f}'.lstrip('0') if x < 1 else '1.' for x in v) + ');')
    elif what == 'ring':
        from PIL import Image
        path = os.path.join(HERE, 'frames', 'ring.png')
        shoot(ring(), path)
        im = Image.open(path).resize((160, 160), Image.LANCZOS)
        f = io.BytesIO()
        im.save(f, 'WEBP', quality=88, method=6)
        print('ring', len(f.getvalue()), 'bytes')
        if 'dry' not in sys.argv:
            put(r'--ring:url\([^)]*\)', '--ring:url(data:image/webp;base64,' + base64.b64encode(f.getvalue()).decode() + ')')
    elif what == 'save':
        for n, f in (('sheen', sheen), ('ring', ring)):
            f().name = n
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f'{n}.blend'))
    else:
        print(__doc__)
