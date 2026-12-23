"""The workshop: a traditional Japanese room open to a garden, with the soundboard bench in front of you.

python blender/workshop.py <bench.json from sim/demo> <out.png> [samples] [width]     first-person Cycles frame
"""
import sys, json, math
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from lib import *
import guitar, tools
from game.core import geometry as G

BENCH_Z = 800.


def noise_mat(name, a, b, scale=6., rough=.9, bump=.3, detail=8, dist=.004):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree; p = n.nodes['Principled BSDF']
    c = n.nodes.new('ShaderNodeTexCoord'); t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail
    r = n.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = srgb(a), srgb(b); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .32, .7
    n.links.new(c.outputs['Object'], t.inputs['Vector']); n.links.new(t.outputs['Fac'], r.inputs['Fac']); n.links.new(r.outputs['Color'], p.inputs['Base Color'])
    u = n.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = dist; n.links.new(t.outputs['Fac'], u.inputs['Height']); n.links.new(u.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Roughness'].default_value = rough
    return m


def paper():
    m = bpy.data.materials.get('shoji_paper') or bpy.data.materials.new('shoji_paper'); m.use_nodes = True
    n = m.node_tree; n.nodes.clear()
    o = n.nodes.new('ShaderNodeOutputMaterial'); mix = n.nodes.new('ShaderNodeMixShader'); d = n.nodes.new('ShaderNodeBsdfDiffuse'); t = n.nodes.new('ShaderNodeBsdfTranslucent')
    d.inputs[0].default_value = t.inputs[0].default_value = srgb('f6efe0'); mix.inputs[0].default_value = .62
    n.links.new(d.outputs[0], mix.inputs[1]); n.links.new(t.outputs[0], mix.inputs[2]); n.links.new(mix.outputs[0], o.inputs[0])
    return m


def setmat(o, m):
    o.data.materials.clear(); o.data.materials.append(m); return o


def planks(name, x0, x1, y0, y1, z, w, material, along='y', t=24, gap=1.5, seed=0):
    rng = np.random.default_rng(seed); obs = []
    a0, a1 = (x0, x1) if along == 'y' else (y0, y1)
    k = a0
    while k < a1 - 1:
        q = min(w, a1 - k)
        o = box('p', (q - gap, y1 - y0, t) if along == 'y' else (x1 - x0, q - gap, t), (k + q / 2, (y0 + y1) / 2, z - t / 2) if along == 'y' else ((x0 + x1) / 2, k + q / 2, z - t / 2), material, 1.5, uv=along)
        uv_wood(o, along, offset=tuple(rng.uniform(0, 500, 2))); obs.append(o); k += w
    return join(name, obs)


def shoji(x, y, w=905, h=1960):
    fr = [box('s', (32, 30, h), (x + s * (w / 2 - 16), y, h / 2), 'wood:hinoki', 2, uv='z') for s in (-1, 1)] + [box('r', (w, 30, 42 if z else 34), (x, y, z), 'wood:hinoki', 2, uv='x') for z in (20, h - 20)]
    low = 330
    fr += [box('k', (w - 60, 12, low - 50), (x, y, low / 2 + 12), 'wood:sugi_dark', 1, uv='x'), box('m', (w - 30, 28, 34), (x, y, low), 'wood:hinoki', 1.5, uv='x')]
    for i in range(1, 4): fr.append(box('v', (9, 15, h - low), (x - w / 2 + i * w / 4, y - 5, (h + low) / 2), 'wood:hinoki', .8, uv='z'))
    for j in range(1, 7): fr.append(box('h', (w - 40, 14, 9), (x, y - 5, low + j * (h - low) / 7), 'wood:hinoki', .8, uv='x'))
    join('shoji_frame', fr)
    setmat(box('shoji_paper', (w - 50, .6, h - low - 30), (x, y + 6, (h + low) / 2), 'washi', 0), paper())


def rock(loc, size, seed, m):
    rng = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    dirs = rng.normal(size=(9, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; cut = rng.uniform(.62, .95, 9)
    for v in bm.verts:
        p = np.array(v.co)
        for d, c in zip(dirs, cut):
            q = p @ d
            if q > c: p = p - d * (q - c) * .92
        v.co = p * size
    bmesh.ops.translate(bm, vec=loc, verts=bm.verts)
    return setmat(finish('rock', bm, 'stone', 28, None), m)


def garden():
    collection('Garden')
    x, y = np.meshgrid(np.linspace(-6500, 6500, 300), np.linspace(3300, 9200, 380))
    R = [(-1500, 6100, 900), (1750, 6900, 760), (400, 7900, 560)]
    d = np.min([np.hypot(x - a, (y - b) * 1.15) - r for a, b, r in R], 0)
    z = -330 + 9 * np.cos(np.where(d < 420, d, y * 1.0) / 78 * 2 * math.pi * .5) ** 2                # raked: rings round the stones, straight lines elsewhere
    n0, n1 = x.shape
    V = np.c_[x.ravel(), y.ravel(), z.ravel()]; F = [(i * n1 + j, i * n1 + j + 1, (i + 1) * n1 + j + 1, (i + 1) * n1 + j) for i in range(n0 - 1) for j in range(n1 - 1)]
    me = bpy.data.meshes.new('gravel'); me.from_pydata(V.tolist(), [], F); me.materials.append(noise_mat('gravel', 'b9b3a4', 'dad5c8', 240, .95, .5, 3, .003)); g = bpy.data.objects.new('gravel', me); me.transform(Matrix.Scale(MM, 4)); _link(g)
    st = noise_mat('garden_stone', '4c4d49', '8b8a80', 5, .9, .8, 12, .02); ms = noise_mat('moss', '2c3d1a', '6d8436', 26, 1., 1., 12, .03)
    for i, (a, b, r) in enumerate(R):
        m = lathe('moss', [(0, 70), (r * .4, 62), (r * .72, 34), (r * .92, 2), (r * .97, -40)], (a, b, -335), 'green', segs=64); setmat(m, ms)
        rock((a - r * .15, b + 40, -130), (r * .42, r * .33, r * (.62 if i == 0 else .42)), 11 + i, st); rock((a + r * .42, b - r * .2, -225), (r * .24, r * .2, r * .17), 31 + i, st)
    for k in range(-34, 35):                                                                       # bamboo fence
        c = box('b', (44, 44, 1700), (k * 190, 9000, 520), 'wood:kiri', 20, seg=3, uv='z')
    for zz in (150, 700, 1220): box('b', (13200, 40, 60), (0, 8960, zz), 'wood:sugi_dark', 18, seg=3)
    setmat(box('hedge', (15000, 900, 3200), (0, 10400, 1200), 'green', 200, seg=4), ms)
    # Japanese maple: grown branches, leaves as small stars
    rng = np.random.default_rng(5); tips = []
    def grow(p, d, L, r, depth):
        n = 7; pts = [p]
        for i in range(n):
            d = d + rng.normal(0, .13, 3) + np.array([0, 0, .015]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
        o = sweep('br', pts, np.linspace(r, r * .62, n + 1), 'wood:sugi_dark', 8, uv='z')
        if depth == 0:
            tips.extend([pts[-1], pts[-3], pts[-5]]); return
        for k in range(3 if depth > 1 else 4):
            e = d + rng.normal(0, .62, 3) * np.array([1, 1, .42]); grow(pts[-1 - (k % 3)], e / np.linalg.norm(e), L * rng.uniform(.6, .8), r * .58, depth - 1)
    grow(np.array([1500., 7050, -300]), np.array([-.28, -.1, 1.]), 1250, 74, 4)
    T = np.array(tips); n = 26000; c = T[rng.integers(0, len(T), n)] + rng.normal(0, 1, (n, 3)) * [170, 170, 62]
    leaf = [(math.cos(a) * q, math.sin(a) * q, 0) for k in range(10) for a, q in [(2 * math.pi * k / 10, 30 if k % 2 == 0 else 9)]]
    leaf = np.array(leaf); A = rng.uniform(0, 2 * math.pi, n); tx, ty = rng.normal(0, .45, n), rng.normal(0, .45, n)
    ca, sa = np.cos(A)[:, None], np.sin(A)[:, None]; lx = leaf[None, :, 0] * ca - leaf[None, :, 1] * sa; ly = leaf[None, :, 0] * sa + leaf[None, :, 1] * ca; s = rng.uniform(.7, 1.25, n)[:, None]
    V = np.stack([lx * s, ly * s, (lx * tx[:, None] + ly * ty[:, None]) * s], -1) + c[:, None]
    me = bpy.data.meshes.new('leaves'); me.from_pydata(V.reshape(-1, 3).tolist(), [], [tuple(range(i * 10, i * 10 + 10)) for i in range(n)]); me.transform(Matrix.Scale(MM, 4))
    for k, (a, w) in enumerate((('b4371c', .5), ('d2641f', .5), ('8c1f18', .5))):
        m = bpy.data.materials.new(f'leaf{k}'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = srgb(a); b.inputs['Transmission Weight'].default_value = 0; b.inputs['Roughness'].default_value = .6; b.inputs['Subsurface Weight'].default_value = .25; b.inputs['Subsurface Radius'].default_value = (.02, .008, .003); me.materials.append(m)
    me.polygons.foreach_set('material_index', rng.integers(0, 3, n)); o = bpy.data.objects.new('leaves', me); _link(o)


def _link(o):
    import lib
    lib._coll.objects.link(o)


def room():
    collection('Room')
    planks('floor', -3200, 3200, -2600, 2300, 0, 172, 'wood:sugi_dark:satin', 'y', seed=1)
    planks('engawa', -3200, 3200, 2380, 3240, -30, 118, 'wood:keyaki:satin', 'x', seed=2)
    pl = noise_mat('juraku', 'a8977a', 'c2b294', 90, .97, .35, 10, .002)
    for x in (-2380, 2380): setmat(box('wall', (1640, 90, 2700), (x, 2350, 1350), 'plaster', 0), pl)
    setmat(box('wall', (3200, 90, 420), (0, 2350, 2490), 'plaster', 0), pl)
    for s in (-1, 1): setmat(box('wall', (60, 5000, 2700), (s * 3230, -150, 1350), 'plaster', 0), pl)
    setmat(box('wall', (6500, 60, 2700), (0, -2630, 1350), 'plaster', 0), pl); planks('ceiling', -3200, 3200, -2600, 2400, 2724, 320, 'wood:hinoki', 'y', seed=3)
    for x in (-3150, -1600, 1600, 3150): box('post', (112, 112, 2700), (x, 2340, 1350), 'wood:hinoki', 4, uv='z')
    box('lintel', (6400, 116, 96), (0, 2335, 2020), 'wood:hinoki', 4, uv='x'); box('sill', (3200, 130, 26), (0, 2335, 4), 'wood:hinoki', 3, uv='x'); box('beam', (6400, 128, 150), (0, 2330, 2625), 'wood:sugi_dark', 5, uv='x')
    rn = [box('r', (3090, 34, 22), (0, 2335, z), 'wood:sugi_dark', 1, uv='x') for z in (2085, 2270)]                  # ranma: an asanoha lattice
    for k in range(-14, 15):
        rn.append(box('r', (7, 14, 190), (k * 106, 2335, 2178), 'wood:hinoki', .6, uv='z'))
        for a in (28, -28): rn.append(box('r', (6, 12, 206), (k * 106 + 53, 2335 + a / 14, 2178), 'wood:hinoki', .6, rot=(0, a, 0), uv='z'))
    join('ranma', rn)
    shoji(-1130, 2322); shoji(1130, 2322); shoji(-1230, 2362); shoji(1230, 2362)
    b = slab('bench', [(-1040, -20), (1040, -32), (1052, 300), (1034, 742), (300, 752), (-560, 744), (-1046, 756), (-1056, 350)], BENCH_Z - 74, BENCH_Z, 'wood:keyaki:satin', bevel=5, uv='x')
    for x in (-820, 820): box('leg', (92, 620, 726), (x, 360, 363), 'wood:keyaki', 5, uv='z')
    box('stretch', (1640, 60, 120), (0, 360, 260), 'wood:keyaki', 4, uv='x')


def curl(loc, turns, r, w, rot, seed):
    rng = np.random.default_rng(seed); a = np.linspace(0, turns * 2 * math.pi, int(26 * turns)); q = r * (1 + .16 * a / math.pi) ; t = np.linspace(0, 1, len(a))
    p = np.c_[q * np.cos(a), t * rng.uniform(20, 60), q * np.sin(a)]
    o = sweep('shaving', p, None, 'wood:sitka', prof=[(-w / 2, 0), (0, .12), (w / 2, 0), (0, -.12)], up=(0, 1, 0), uv='y')
    move(o, loc, rot); return o


def bench(state):
    collection('Bench')
    z = BENCH_Z
    guitar.plates('sitka', 'rosewood'); guitar.brace_set('x')
    root = bpy.data.objects.new('board_root', None); _link(root); root.location = Vector((-20, 615, z + 19)) * MM; root.rotation_euler.z = math.radians(4)
    for o in list(bpy.data.objects):
        if o.name == 'top' or o.name == 'rosette' or o.name.startswith('brace_x'): o.parent = root
        elif o.name.startswith(('billet', 'board_', 'offcut', 'hole_plug', 'back')) and o.name != 'board_root' or o.name == 'board': bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.name.startswith('brace_x'): o.data.shape_keys.key_blocks['carved'].value = 1
    s = np.array(state).reshape(-1, 2); rng = np.random.default_rng(2); n = len(s); r = rng.uniform(.38, .72, n)          # iron sand
    T = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]) / 1.2; V = np.c_[s, r * .7][:, None] + T[None] * r[:, None, None]
    me = bpy.data.meshes.new('sand'); me.from_pydata(V.reshape(-1, 3).tolist(), [], [tuple(4 * i + k for k in f) for i in range(n) for f in ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2))]); me.transform(Matrix.Scale(MM, 4)); me.materials.append(mat('iron')); q = bpy.data.objects.new('sand', me); _link(q); q.parent = root
    k = tools.kanna(); move(k, (640, 330, z), (0, 0, -24))
    move(tools._nomi(24), (-700, 250, z + 13), (-90, 0, -22)); move(tools._nomi(12), (-640, 235, z + 13), (-90, 0, -17)); move(tools._nomi(6), (-588, 224, z + 13), (-90, 0, -13))
    c = setmat(slab('cloth', rounded(330, 330, 5), z, z + 1.4, 'indigo', loc=(0, 0, 0)), mat('indigo')); c.data.transform(Matrix.Translation(Vector((-655, 330, 0)) * MM) @ Matrix.Rotation(math.radians(-14), 4, 'Z'))
    move(tools.digital_caliper(), (412, 160, z + 3), (0, 0, -58)); move(tools.strobe_tuner(), (-560, 640, z), (0, 0, 16)); h = tools.hygrometer(); move(h, (560, 676, z + 46), (74, 0, -16))
    move(tools.microphone(), (270, 665, z), (0, 0, -36)); move(tools.incense(), (820, 610, z)); move(tools.andon(), (-2280, 1700, 0)); move(tools.sumitsubo(), (858, 230, z), (0, 0, 38)); move(tools.whetstone(), (-920, 560, z), (0, 0, 8)); move(tools.scraper(), (300, 95, z), (0, 0, 14))
    for i in range(15): curl((rng.uniform(470, 980), rng.uniform(40, 430), z + 14), rng.uniform(1.3, 3.2), rng.uniform(7, 15), rng.uniform(26, 50), (rng.uniform(-20, 20), rng.uniform(0, 360), rng.uniform(0, 360)), i)
    l = bpy.data.lights.new('andon', 'POINT'); l.energy = 16; l.color = (1, .62, .3); l.shadow_soft_size = .06; o = bpy.data.objects.new('andon_l', l); _link(o); o.location = (-2.28, 1.7, .3)


def light():
    s = bpy.context.scene; w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; n = w.node_tree; bg = n.nodes['Background']
    bg.inputs[0].default_value = srgb('bcd2ea'); bg.inputs[1].default_value = 1.5
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 9.5; l.angle = math.radians(1.2); l.color = (1, .84, .62); o = bpy.data.objects.new('sun', l); s.collection.objects.link(o)
    d = Vector((.62, -1, -.62)); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    a = bpy.data.lights.new('portal', 'AREA'); a.shape = 'RECTANGLE'; a.size, a.size_y = 1.5, 1.9; a.energy = 46; a.color = (.86, .93, 1); p = bpy.data.objects.new('portal', a); s.collection.objects.link(p); p.location = (0, 2.25, 1.05); p.rotation_euler = (math.radians(-90), 0, 0)
    f = bpy.data.lights.new('room', 'AREA'); f.size = 2.4; f.energy = 20; f.color = (1, .9, .78); q = bpy.data.objects.new('room', f); s.collection.objects.link(q); q.location = (-.6, -1.6, 2.5); q.rotation_euler = (math.radians(24), 0, 0)
    for z in (p, q): z.visible_camera = False


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); out = sys.argv[2]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 32; W = int(sys.argv[4]) if len(sys.argv) > 4 else 960
    bpy.ops.wm.read_factory_settings(use_empty=True)
    room(); garden(); bench(min(d['x']['modes'], key=lambda m: abs(m['f'] - 308))['sand']); light()
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 7; s.cycles.adaptive_threshold = .03; s.cycles.sample_clamp_indirect = 6
    s.render.resolution_x, s.render.resolution_y = W, W * 9 // 16; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .35
    c = bpy.data.objects.new('eye', bpy.data.cameras.new('eye')); s.collection.objects.link(c); s.camera = c; c.data.lens = 23; c.location = (0, -.47, 1.56); c.rotation_euler = (Vector((.0, .78, .86)) - c.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=out.replace('.png', '.blend'), check_existing=False)
    s.render.filepath = out; bpy.ops.render.render(write_still=True)
