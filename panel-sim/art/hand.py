"""Hand skills for the Workbench, rendered in Blender's Cycles: how each step should look when it is done right.

Everything is in millimetres (one unit is 1 mm) and drawn to true size, because the picture is the lesson. Parts are cut
open where the lesson is inside, and every cut face is painted the same signal red, as on a museum cutaway.
Shares the command line, camera and mesh helpers with kit.py. No words in the pictures: DryRun writes the captions.
"""
import math, os, sys
import bpy
import numpy as np
import kit as K

RED, BLUE = (0.52, 0.035, 0.022), (0.012, 0.085, 0.50)


# ---------------------------------------------------------------- scene

def studio(target=(0, 0, 0), span=60, view=(0.35, -1.0, 0.55), lens=70, samples=14, fstop=None, back=(0.105, 0.125, 0.145)):
    """A dark blue-grey bench with one large soft light. `span` is how many mm fit across the picture at the target."""
    s = K.reset(samples=samples); c = s.cycles
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 5, 2, 3, 3, 8
    s.unit_settings.scale_length = 0.001
    if os.environ.get('ART_THREADS'): s.render.threads_mode, s.render.threads = 'FIXED', int(os.environ['ART_THREADS'])
    nt = s.world.node_tree; nt.nodes.clear(); N, L = nt.nodes.new, nt.links.new
    co, sep, ramp, bg, out = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld')
    L(co.outputs['Generated'], sep.inputs[0]); L(sep.outputs['Z'], ramp.inputs[0]); L(ramp.outputs[0], bg.inputs[0]); L(bg.outputs[0], out.inputs[0])
    e = ramp.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (0.16, 0.18, 0.21, 1), 0.9, (0.72, 0.78, 0.86, 1); bg.inputs[1].default_value = 0.55
    t, v = np.array(target, float), np.array(view, float); v /= np.linalg.norm(v); dist = span * lens / 36
    cam = K.camera(tuple(t + v * dist), tuple(t), lens, fstop); cam.data.clip_start, cam.data.clip_end = span * 0.02, span * 60
    k = span / 60   # lights grow with the scene so that every film has the same exposure
    K.area(tuple(t + np.array([-70, -60, 95]) * k), tuple(t), 80 * k, 62000 * k * k, (1.0, 0.95, 0.88))
    K.area(tuple(t + np.array([95, -10, 45]) * k), tuple(t), 50 * k, 14000 * k * k, (0.78, 0.88, 1.0))
    K.area(tuple(t + np.array([10, 110, 60]) * k), tuple(t), 60 * k, 16000 * k * k, (0.9, 0.95, 1.0))
    bench_mat(back)
    return cam


def bench(z=0.0, size=4000):
    """The bench top. Leave it out when the subject hangs in the air as a cutaway."""
    return box(size, size, 4, bench_mat(), (0, 0, z - 2), 0)


# ------------------------------------------------------------- materials

def pbr(name, color, rough=0.4, metal=0.0, coat=0.0, bump=0.0, scale=0.4, spec=0.5):
    m, nt, b, L = K._mat(name)
    if nt:
        b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value, b.inputs['Specular IOR Level'].default_value = coat, 0.08, spec
        if bump: K._bump(nt, b, K._noise(nt, scale, 4).outputs[0], bump, 0.2)
    return m
def bench_mat(c=(0.105, 0.125, 0.145)): return pbr('bench', c, 0.62, bump=0.05, scale=0.25)
def zinc(): return pbr('zinc', (0.66, 0.68, 0.70), 0.30, 1.0, bump=0.05, scale=0.35)          # rail, screws, clamps
def steel(): return pbr('steel', (0.50, 0.51, 0.53), 0.24, 1.0, bump=0.03, scale=0.6)          # tools, dies
def paint(c=(0.40, 0.43, 0.45)): return pbr('paint%.2f%.2f%.2f' % c, c, 0.42, coat=0.25, bump=0.10, scale=0.9)   # powder coat, ANSI 61 grey
def plastic(c=(0.36, 0.38, 0.40)): return pbr('plastic%.2f%.2f%.2f' % c, c, 0.46, bump=0.04, scale=1.4)
def rubber(): return pbr('rubber', (0.018, 0.018, 0.020), 0.72)
def pvc(c=BLUE): return pbr('pvc%.2f%.2f%.2f' % c, c, 0.34, coat=0.15)                          # wire insulation
def tin(): return pbr('tin', (0.80, 0.80, 0.78), 0.22, 1.0)                                       # ferrule barrels, busbars
def brass(): return pbr('brass', (0.72, 0.50, 0.20), 0.26, 1.0)
def copper(): return K.copper(0.26)
def cut(c=RED): return pbr('cut%.2f' % c[0], c, 0.55)                                              # every sawn face


# -------------------------------------------------------------- geometry

def box(w, d, h, mat, at=(0, 0, 0), bevel=0.4, name='box'):
    """w along x, d along y, h along z, centred on `at`."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=at); o = bpy.context.active_object; o.name = name; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: m = o.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method = min(bevel, w * 0.45, d * 0.45, h * 0.45), 3, 'ANGLE'; smooth(o)
    o.data.materials.append(mat); return o


def smooth(o, deg=35):
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(deg)); return o


def turn(profile, mat, at=(0, 0, 0), axis='z', seg=96, name='turned', deg=35):
    """Lathe a profile [(radius, z), ...] and lay it along an axis. '-x', '-y' and '-z' point it the other way."""
    o = K.lathe(name, profile, mat, seg); smooth(o, deg); o.location = at
    o.rotation_euler = {'z': (0, 0, 0), '-z': (math.pi, 0, 0), 'x': (0, math.pi / 2, 0), '-x': (0, -math.pi / 2, 0), 'y': (-math.pi / 2, 0, 0), '-y': (math.pi / 2, 0, 0)}[axis]; return o


def rod(r, h, mat, at=(0, 0, 0), axis='z', chamfer=0.0, seg=64, name='rod'):
    c = min(chamfer, r * 0.6, h * 0.45); return turn([(0, 0), (r - c, 0), (r, c), (r, h - c), (r - c, h), (0, h)], mat, at, axis, seg, name)


def ring(ro, ri, h, mat, at=(0, 0, 0), axis='z', chamfer=0.0, seg=96, name='ring'):
    c = min(chamfer, (ro - ri) * 0.4, h * 0.4); return turn([(ri, 0), (ro - c, 0), (ro, c), (ro, h - c), (ro - c, h), (ri, h), (ri, 0)], mat, at, axis, seg, name)


def extrude(profile, length, mat, axis='x', at=(0, 0, 0), name='extrusion', bevel=0.0):
    """Sweep a closed outline [(a, b), ...] along x (outline in y, z), y (x, z) or z (x, y), centred on `at`."""
    n = len(profile); v = []
    for e in (-length / 2, length / 2): v += [{'x': (e, a, b), 'y': (a, e, b), 'z': (a, b, e)}[axis] for a, b in profile]
    f = [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = at; me.materials.append(mat)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    if bevel: m = o.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method = bevel, 2, 'ANGLE'; smooth(o)
    return o


def rail(length, mat=None, at=(0, 0, 0), axis='x', slots=True, name='rail'):
    """35 x 7.5 mm top-hat rail, 1 mm steel, to IEC 60715: lips 35 mm across, channel 27 mm outside, 25 mm inside. Its back sits on z = 0, open side up."""
    half = [(-17.5, 7.5), (-12.5, 7.5), (-12.5, 1.0), (12.5, 1.0), (12.5, 7.5), (17.5, 7.5), (17.5, 6.5), (13.5, 6.5), (13.5, 0.0), (-13.5, 0.0), (-13.5, 6.5), (-17.5, 6.5)]
    o = extrude(half, length, mat or zinc(), axis, at, name)
    if slots:   # 6.2 x 15 mm slots every 25 mm, as on common slotted rail
        cs = []
        for i in range(int(length // 25)):
            x = (i - (int(length // 25) - 1) / 2) * 25; c = box(15, 6.2, 6, zinc(), (at[0] + x, at[1], at[2] + 0.5) if axis == 'x' else (at[0], at[1] + x, at[2] + 0.5), 0)
            if axis == 'y': c.rotation_euler[2] = math.pi / 2
            cs.append(c)
        carve(o, cs, zinc())
    return o


def carve(o, tools, mat=None, op='DIFFERENCE'):
    """Cut `tools` out of `o` for good. The new faces take `mat` (signal red unless you say otherwise). The tools are removed."""
    tools = tools if isinstance(tools, (list, tuple)) else [tools]; mat = mat or cut()
    for t in tools:
        t.data.materials.clear(); t.data.materials.append(mat); bpy.context.view_layer.update()
        m = o.modifiers.new('cut', 'BOOLEAN'); m.object, m.operation, m.solver, m.material_mode = t, op, 'EXACT', 'TRANSFER'
        with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): 
            for q in [x.name for x in o.modifiers]: bpy.ops.object.modifier_apply(modifier=q)
        bpy.data.objects.remove(t, do_unlink=True)
    return o


def half(o, axis='y', keep=1, at=0.0, size=600, mat=None):
    """Saw the object in two and keep one side: keep=1 keeps the part beyond `at` along the axis."""
    p = [0, 0, 0]; p['xyz'.index(axis)] = at - keep * size / 2; return carve(o, box(size, size, size, cut(), tuple(p), 0), mat)


def strands(path, r=0.60, n=16, wire=0.127, lay=16.0, mat=None, name='strands'):
    """Bare stranded copper along a path: 16 strands of 0.254 mm is 18 AWG. Returned as one object."""
    P = K.smooth_path(path, 160); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(T[0], ref); u /= np.linalg.norm(u); U = [u]
    for i in range(1, len(P)): w = U[-1] - T[i] * np.dot(U[-1], T[i]); U.append(w / np.linalg.norm(w))
    U = np.array(U); V = np.cross(T, U); obs = []; rings = [(1, 0.0), (5, 0.46 * r), (10, r - wire)] if n == 16 else [(1, 0.0), (6, 0.36 * r), (12, r - wire)]
    for m, q in rings:
        for k in range(m):
            a = 2 * np.pi * (k / m + s / lay); obs.append(K.tube(name, P + q * (np.cos(a)[:, None] * U + np.sin(a)[:, None] * V), wire, mat or copper(), 10))
    return join(obs, name)


def join(obs, name=None):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = bpy.context.active_object; o.select_set(False); o.name = name or o.name; return o


def screw(r=1.5, length=8, head=2.8, headh=1.6, mat=None, slot='-', thread=0.5, name='screw', at=(0, 0, 0)):
    """A machine screw pointing down -z with the top of its head at z = 0. slot: '-' plain, '+' cross, 'hex' none."""
    n = int(length / thread) * 2; pr = [(0, 0), (head - 0.2, 0), (head, -0.2), (head, -headh), (r, -headh)] + [(r * (0.86 if i % 2 else 1.0), -headh - (i + 0.5) * thread / 2) for i in range(n)] + [(r * 0.7, -headh - length), (0, -headh - length)]
    o = K.lathe(name, pr[::-1], mat or zinc(), 48); smooth(o, 28)
    if slot in '-+': carve(o, [box(head * 2.4, 0.22 * head + 0.15, headh * 1.1, zinc(), (0, 0, 0), 0)] + ([box(0.22 * head + 0.15, head * 2.4, headh * 1.1, zinc(), (0, 0, 0), 0)] if slot == '+' else []), mat or zinc())
    o.location = at; return o


def driver(blade=3.5, tip=0.8, shank=1.75, handle=(0.75, 0.10, 0.03), name='driver'):
    """Slotted screwdriver, tip at the origin, standing up +z. Move and spin the returned empty."""
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    a = [rod(shank, 86, steel(), (0, 0, 7), chamfer=0.3), extrude([(-blade / 2, 0), (blade / 2, 0), (blade / 2, 5), (shank, 9), (-shank, 9), (-blade / 2, 5)], tip, steel(), 'y'),
         turn([(0, 90), (5.2, 90), (6.2, 92), (5.4, 99), (8.2, 108), (9.0, 125), (8.6, 150), (7.4, 166), (4, 170), (0, 170)], pbr('grip', handle, 0.38, coat=0.4), name='grip')]
    for o in a: o.parent = e
    return e


# ---------------------------------------------------------------- timing

def ease(u, a, b):
    """0 before a, 1 after b, smooth in between. u runs 0..1 over the film."""
    x = min(1.0, max(0.0, (u - a) / (b - a))); return x * x * (3 - 2 * x)


def seen(o, on):
    o.hide_render = not on
    for c in o.children: seen(c, on)


def stills(poses, setup):
    """Named single pictures, one per outcome: {name: argument for setup}. Each lands in <OUT>/stills/<name>.png. Existing ones are kept."""
    want = K.arg('--only'); want = want.split(',') if want else None
    for name, a in poses.items():
        p = os.path.join(K.OUT, 'stills', name + '.png')
        if (want and name not in want) or (not want and os.path.exists(p)): continue
        setup(a); K.still(p)


# ------------------------------------------------- moving wire, true threads

# Where the 16 strands of an 18 AWG wire lie in a cross-section, packed tight without touching through each other: 5 inside, 11 around.
LAY16 = np.array([(0.218 * math.cos(2 * math.pi * k / 5 + 0.2), 0.218 * math.sin(2 * math.pi * k / 5 + 0.2)) for k in range(5)] + [(0.465 * math.cos(2 * math.pi * k / 11), 0.465 * math.sin(2 * math.pi * k / 11)) for k in range(11)])


class Tubes:
    """Round wires with closed ends whose paths may change every frame: strands, cores, insulation.
    `paths` is (wires, points, 3). `r` is one radius or an array (wires, points) or (wires, points, 2) for a width and a height, to press them flat.
    Paths may run any way but straight up. `mats` gives one material per wire, or one for all."""
    def __init__(self, paths, r=0.127, mats=None, seg=10, name='tubes'):
        P = np.asarray(paths, float); W, n = P.shape[:2]; self.seg, self.shape = seg, (W, n); m = n + 4; F = []
        i, j = (q.ravel() for q in np.meshgrid(np.r_[0, 2:n + 1, n + 2], np.arange(seg), indexing='ij')); k = (j + 1) % seg   # caps have their own points, so that their edge stays crisp
        for w in range(W): F.append(w * m * seg + np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1))
        self.ob = K.mesh(name, self.points(P, r), np.vstack(F)); mats = mats if isinstance(mats, (list, tuple)) else [mats or copper()]
        for q in mats: self.ob.data.materials.append(q)
        if len(mats) > 1: self.ob.data.polygons.foreach_set('material_index', np.repeat(np.arange(W), len(i)).astype(np.int32))

    def points(self, P, r):
        W, n = self.shape; r = np.asarray(r, float); r = np.broadcast_to(r[..., None] if r.ndim < 3 else r, (W, n, 2)); T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2)[..., None] + 1e-12
        U = np.cross((0, 0, 1.0), T); U /= np.linalg.norm(U, axis=2)[..., None] + 1e-12; V = np.cross(T, U); a = np.linspace(0, 2 * np.pi, self.seg, endpoint=False)
        X = P[:, :, None] + r[:, :, None, :1] * np.cos(a)[:, None] * U[:, :, None] + r[:, :, None, 1:] * np.sin(a)[:, None] * V[:, :, None]; c = lambda e: np.repeat(P[:, e, None], self.seg, 1)[:, None]
        return np.concatenate([c(0), X[:, :1], X, X[:, -1:], c(-1)], 1).reshape(-1, 3).astype(np.float32)

    def set(self, paths, r=0.127):
        me = self.ob.data; me.vertices.foreach_set('co', self.points(np.asarray(paths, float), r).ravel()); me.update()


def thread(r=1.5, length=6, pitch=0.5, depth=None, mat=None, at=(0, 0, 0), seg=48, chamfer=0.3, name='thread', left=False):
    """A rod with a real right-hand screw thread, from z = 0 up to `length`. Turn it and the thread travels, as it should; a nut on it moves one pitch a turn."""
    depth = 0.6 * pitch if depth is None else depth; a = np.linspace(0, 2 * np.pi, seg, endpoint=False); z = np.linspace(0, length, int(length / pitch * 12) + 1)
    f = np.abs(((z[None] / pitch - (-1 if left else 1) * a[:, None] / (2 * np.pi)) % 1) * 2 - 1); R = r - depth * np.clip((f - 0.12) / 0.70, 0, 1); R = np.minimum(R, r - chamfer + np.minimum(z, length - z)[None])
    v = np.stack([R * np.cos(a)[:, None], R * np.sin(a)[:, None], np.broadcast_to(z, R.shape)], -1).reshape(-1, 3); n = len(z)
    q = [(i * n + j, (i + 1) % seg * n + j, (i + 1) % seg * n + j + 1, i * n + j + 1) for i in range(seg) for j in range(n - 1)] + [tuple(i * n for i in range(seg))[::-1], tuple(i * n + n - 1 for i in range(seg))]
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], q); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(mat or zinc()); o.location = at; return smooth(o, 40)


def backdrop(cam_view, behind=60, size=3000, mat=None):
    """A bench surface square to the camera, `behind` mm beyond the origin, for a cutaway that hangs in the air. Give it the `view` you gave studio()."""
    import mathutils
    v = np.array(cam_view, float); v /= np.linalg.norm(v); o = box(size, size, 1, mat or bench_mat(), tuple(-v * behind), 0); o.rotation_euler = mathutils.Vector(v).to_track_quat('Z', 'Y').to_euler(); return o


# --------------------------------------------- outlines with real bend radii

def rounded(outline, r=0.8, steps=4):
    """Round the corners of a closed outline [(a, b), ...] for extrude(). `r` is one radius, or one per corner (0 keeps it sharp)."""
    P = [np.array(p, float) for p in outline]; n = len(P); R = r if isinstance(r, (list, tuple)) else [r] * n; out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u, w = a - b, c - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); u, w = u / lu, w / lw; q = math.acos(max(-1, min(1, float(u @ w))))
        if R[i] <= 0 or q > math.pi - 1e-3: out.append(tuple(b)); continue
        d = min(R[i] / math.tan(q / 2), lu * 0.49, lw * 0.49); s, e = b + u * d, b + w * d; m = u + w; m /= np.linalg.norm(m); k = b + m * d / math.cos(q / 2); rr = d * math.tan(q / 2)
        t0, t1 = math.atan2(*(s - k)[::-1]), math.atan2(*(e - k)[::-1]); dt = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi
        out += [(k[0] + rr * math.cos(t0 + dt * j / steps), k[1] + rr * math.sin(t0 + dt * j / steps)) for j in range(steps + 1)]
    return [(float(p[0]), float(p[1])) for p in out]


RAIL = [(-17.5, 7.5), (-12.5, 7.5), (-12.5, 1.0), (12.5, 1.0), (12.5, 7.5), (17.5, 7.5), (17.5, 6.5), (13.5, 6.5), (13.5, 0.0), (-13.5, 0.0), (-13.5, 6.5), (-17.5, 6.5)]
BENT_RAIL = rounded(RAIL, [0, 1.5, 0.5, 0.5, 1.5, 0, 0, 0.5, 1.5, 1.5, 0.5, 0])   # the same rail with its rolled bends, 0.5 mm inside and 1.5 mm outside


def bent_rail(length, mat=None, slots=(), name='rail', axis='x'):
    """35 x 7.5 mm rail with rolled bends and round-ended 6.2 x 15 mm slots, centred at the given places along it. Same position as rail()."""
    o = extrude(BENT_RAIL, length, mat or zinc(), axis, name=name)
    if slots:
        hole = lambda x: [(x + 4.4 + 3.1 * math.cos(t), 3.1 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 13)] + [(x - 4.4 + 3.1 * math.cos(t), 3.1 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 13)]
        carve(o, [extrude(hole(x) if axis == 'x' else [(-b, a) for a, b in hole(x)], 4, zinc(), 'z', (0, 0, 0.5)) for x in slots], mat or zinc())
    return smooth(o, 28)
