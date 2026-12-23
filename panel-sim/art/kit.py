"""Porcelain and copper: the shared look for DryRun's Quiet mode, rendered in Blender's Cycles.

Early electrical wiring ran on porcelain, so the palette is the trade's own: white glaze, cobalt brushwork, bare copper,
raked sand. Every scene uses these materials, this light and these settings, so that the loops read as one set.

Needs `pip install bpy==5.3.1` (Python 3.13). Units are metres-as-decimetres: one unit is about 10 cm.
"""
import math, os, sys, time
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('ART_OUT', os.path.join(HERE, 'out'))
BREATH = 10.0   # seconds: one loop is one breath
INHALE = 4.0    # seconds in, then the rest out

# Linear colours.
WHITE, COBALT, COPPER, SAND = (0.80, 0.81, 0.80), (0.006, 0.028, 0.235), (0.93, 0.42, 0.22), (0.66, 0.62, 0.56)


def breath(t):
    """0 at rest, 1 at the top of the breath, smooth everywhere, for t in seconds. Repeats every BREATH."""
    t = t % BREATH
    x = t / INHALE if t < INHALE else 1 - (t - INHALE) / (BREATH - INHALE)
    return 0.5 - 0.5 * math.cos(math.pi * x)


# ---------------------------------------------------------------- scene

def reset(w=960, h=540, samples=9):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'CPU', samples, True, 0.06
    c.use_denoising, c.denoiser, c.denoising_prefilter, c.denoising_quality = True, 'OPENIMAGEDENOISE', 'FAST', 'BALANCED'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 3, 2, 2, 1
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4.0
    c.seed = 7                                   # one seed for every frame: residual noise stays still instead of boiling
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'RGB'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    world = bpy.data.worlds.new('World')
    s.world = world
    world.use_nodes = True
    return s


def sky(strength=0.50, top=(0.56, 0.64, 0.82), low=(0.98, 0.87, 0.76)):
    """Soft graded sky: cool overhead, warmer at the horizon."""
    nt = bpy.context.scene.world.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    co, sep, ramp, bg, out = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'), N('ShaderNodeBackground'), N('ShaderNodeOutputWorld')
    L(co.outputs['Generated'], sep.inputs[0]); L(sep.outputs['Z'], ramp.inputs[0]); L(ramp.outputs[0], bg.inputs[0]); L(bg.outputs[0], out.inputs[0])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (*low, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.65, (*top, 1)
    bg.inputs[1].default_value = strength


def aim(ob, target):
    import mathutils
    d = mathutils.Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def area(loc, target, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new('Area', 'AREA'); l.energy, l.size, l.color = power, size, color
    o = bpy.data.objects.new('Area', l); bpy.context.collection.objects.link(o); o.location = loc; aim(o, target)
    return o


def sun(elev=22, azim=-60, power=6.5, soft=3.0, color=(1.0, 0.80, 0.60)):
    """Low raking sun. `azim` is degrees from +Y, clockwise seen from above."""
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy, l.angle, l.color = power, math.radians(soft), color
    o = bpy.data.objects.new('Sun', l); bpy.context.collection.objects.link(o)
    e, a = math.radians(elev), math.radians(azim)
    o.location = (10 * math.cos(e) * math.sin(a), 10 * math.cos(e) * math.cos(a), 10 * math.sin(e)); aim(o, (0, 0, 0))
    return o


def camera(loc, target, lens=50, fstop=None, focus=None):
    c = bpy.data.cameras.new('Cam'); c.lens = lens
    o = bpy.data.objects.new('Cam', c); bpy.context.collection.objects.link(o); o.location = loc; aim(o, target)
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        c.dof.focus_distance = float(np.linalg.norm(np.array(focus or target) - np.array(loc)))
    bpy.context.scene.camera = o
    return o


# ------------------------------------------------------------ materials

def _mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name], None, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b, nt.links.new


def _noise(nt, scale, detail=3, coord='Object'):
    co, n = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, detail
    nt.links.new(co.outputs[coord], n.inputs['Vector'])
    return n


def _bump(nt, b, src, strength, dist=0.01):
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = strength, dist
    nt.links.new(src, bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])


def porcelain():
    """White body under a clear, slightly uneven glaze."""
    m, nt, b, L = _mat('porcelain')
    if nt:
        b.inputs['Base Color'].default_value = (*WHITE, 1); b.inputs['Roughness'].default_value = 0.42
        b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.045
        _bump(nt, b, _noise(nt, 2.2).outputs[0], 0.06, 0.05)
    return m


def cobalt():
    """Blue pigment under the same glaze, thicker in places, as a loaded brush leaves it."""
    m, nt, b, L = _mat('cobalt')
    if nt:
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = 0.32, (0.003, 0.012, 0.13, 1), 0.72, (0.022, 0.085, 0.42, 1)
        L(_noise(nt, 3.5, 5).outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.45; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.045
    return m


def banded(bands, name=None, wobble=0.035):
    """Porcelain with cobalt rings painted at the given object-space heights: [(z, half_width), ...]. Edges waver like brushwork."""
    m, nt, b, L = _mat(name or 'banded' + ''.join(f'{z:.2f}{w:.2f}' for z, w in bands))
    if nt:
        N = nt.nodes.new; co, sep = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'); L(co.outputs['Object'], sep.inputs[0])
        n, sub, mul, add = _noise(nt, 4.0, 4), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath')
        sub.operation, sub.inputs[1].default_value = 'SUBTRACT', 0.5; L(n.outputs[0], sub.inputs[0])
        mul.operation, mul.inputs[1].default_value = 'MULTIPLY', wobble * 2; L(sub.outputs[0], mul.inputs[0])
        L(sep.outputs['Z'], add.inputs[0]); L(mul.outputs[0], add.inputs[1])
        total = None
        for z, w in bands:
            d, a, r = N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMapRange')
            d.operation, d.inputs[1].default_value = 'SUBTRACT', z; a.operation = 'ABSOLUTE'; L(add.outputs[0], d.inputs[0]); L(d.outputs[0], a.inputs[0])
            r.inputs['From Min'].default_value, r.inputs['From Max'].default_value, r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = w * 1.12, w * 0.80, 0, 1
            L(a.outputs[0], r.inputs['Value'])
            if total is None: total = r.outputs[0]
            else:
                mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(total, mx.inputs[0]); L(r.outputs[0], mx.inputs[1]); total = mx.outputs[0]
        ink, ramp, mix = _noise(nt, 6, 5), N('ShaderNodeValToRGB'), N('ShaderNodeMix'); mix.data_type = 'RGBA'
        e = ramp.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.3, (0.003, 0.012, 0.14, 1), 0.75, (0.03, 0.11, 0.47, 1)
        L(ink.outputs[0], ramp.inputs[0]); L(total, mix.inputs['Factor'])
        mix.inputs[6].default_value = (*WHITE, 1); L(ramp.outputs[0], mix.inputs[7]); L(mix.outputs[2], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.045
        _bump(nt, b, _noise(nt, 2.2).outputs[0], 0.06, 0.05)
    return m


def copper(rough=0.24):
    m, nt, b, L = _mat(f'copper{rough:.2f}')
    if nt:
        b.inputs['Base Color'].default_value = (*COPPER, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = rough
        _bump(nt, b, _noise(nt, 9, 3).outputs[0], 0.05, 0.02)
    return m


def flow(name='flow', pulses=1, width=0.05, strength=3.5, color=(1.0, 0.42, 0.14)):
    """Copper that carries a travelling glow. Drive it with `set_flow(mat, phase)`, phase 0..1 along a tube() mesh; it wraps."""
    m, nt, b, L = _mat(name)
    if nt:
        N = nt.nodes.new
        b.inputs['Base Color'].default_value = (*COPPER, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.26
        at, ph, sub, wr, gs, sq, dv, ex, st = N('ShaderNodeAttribute'), N('ShaderNodeValue'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath')
        at.attribute_name = 's'; ph.name = 'phase'; m['pulses'] = pulses
        sub.operation = 'MULTIPLY_ADD'; sub.inputs[1].default_value = pulses; L(at.outputs['Fac'], sub.inputs[0])
        neg = N('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1; L(ph.outputs[0], neg.inputs[0]); L(neg.outputs[0], sub.inputs[2])
        wr.operation = 'WRAP'; wr.inputs[1].default_value, wr.inputs[2].default_value = 0.5, -0.5; L(sub.outputs[0], wr.inputs[0])
        dv.operation, dv.inputs[1].default_value = 'DIVIDE', width * pulses; L(wr.outputs[0], dv.inputs[0])
        sq.operation, sq.inputs[1].default_value = 'POWER', 2.0; ab = N('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L(dv.outputs[0], ab.inputs[0]); L(ab.outputs[0], sq.inputs[0])
        gs.operation, gs.inputs[1].default_value = 'MULTIPLY', -1; L(sq.outputs[0], gs.inputs[0])
        ex.operation = 'EXPONENT'; L(gs.outputs[0], ex.inputs[0]); st.operation, st.inputs[1].default_value = 'MULTIPLY', strength; st.name = 'gain'; L(ex.outputs[0], st.inputs[0])
        b.inputs['Emission Color'].default_value = (*color, 1); L(st.outputs[0], b.inputs['Emission Strength'])
    return m


def set_flow(m, phase, gain=None):
    m.node_tree.nodes['phase'].outputs[0].default_value = phase
    if gain is not None: m.node_tree.nodes['gain'].inputs[1].default_value = gain


def glow(name, color, strength):
    m, nt, b, L = _mat(name)
    if nt:
        b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Coat Weight'].default_value = 1.0
    bb = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bb.inputs['Emission Strength'].default_value = strength
    return m


def sand():
    m, nt, b, L = _mat('sand')
    if nt:
        r = nt.nodes.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
        e[0].position, e[0].color, e[1].position, e[1].color = 0.35, tuple(x * 0.80 for x in SAND) + (1,), 0.68, tuple(min(1, x * 1.14) for x in SAND) + (1,)
        g = _noise(nt, 85, 2); L(g.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.92; b.inputs['Specular IOR Level'].default_value = 0.2
        _bump(nt, b, _noise(nt, 140, 2).outputs[0], 0.35, 0.012)
    return m


# ------------------------------------------------------------- geometry

def mesh(name, verts, faces, mat=None, smooth=True, attrs=None):
    me = bpy.data.meshes.new(name); v = np.asarray(verts, np.float32); fs = np.asarray(faces, np.int32)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel())
    k = fs.shape[1]; me.loops.add(fs.size); me.loops.foreach_set('vertex_index', fs.ravel())
    me.polygons.add(len(fs)); me.polygons.foreach_set('loop_start', np.arange(0, fs.size, k, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(fs), smooth)); me.update(calc_edges=True)
    for n, a in (attrs or {}).items():
        at = me.attributes.new(n, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(a, np.float32))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o


def lathe(name, profile, mat=None, seg=96, sharp=None):
    """Turn a profile [(radius, z), ...] on a wheel. Repeat a point to keep that edge crisp."""
    p = np.asarray(profile, float); n = len(p); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = np.stack([np.outer(np.cos(a), p[:, 0]), np.outer(np.sin(a), p[:, 0]), np.tile(p[:, 1], (seg, 1))], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(seg), np.arange(n - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (i + 1) % seg
    return mesh(name, v, np.stack([i * n + j, k * n + j, k * n + j + 1, i * n + j + 1], -1), mat)


def round_profile(points, r=0.03, steps=5):
    """Soften the corners of a profile so that glaze has an edge to catch light on."""
    p = [np.array(q, float) for q in points]; out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, w = a - b, c - b; lu, lw = np.linalg.norm(u), np.linalg.norm(w); d = min(r, lu * 0.48, lw * 0.48)
        s, e = b + u / max(lu, 1e-9) * d, b + w / max(lw, 1e-9) * d
        for t in np.linspace(0, 1, steps + 1): out.append((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e)
    out.append(p[-1]); return [(float(max(q[0], 0)), float(q[1])) for q in out]


def knob(name='knob', r=0.5, h=0.9, mat=None):
    """A split porcelain knob, as used in knob-and-tube wiring: two flanges with a groove for the wire at mid-height."""
    pts = [(0, 0), (r * 0.94, 0), (r, h * 0.05), (r, h * 0.33), (r * 0.62, h * 0.42), (r * 0.62, h * 0.55), (r * 0.97, h * 0.64), (r * 0.97, h * 0.84), (r * 0.70, h), (r * 0.16, h), (r * 0.14, h * 0.93), (0, h * 0.93)]
    return lathe(name, round_profile(pts, r * 0.09), mat or banded([(h * 0.185, h * 0.035), (h * 0.74, h * 0.035)], f'knob{h:.2f}'))


def smooth_path(pts, n=400):
    """Catmull-Rom through the points, resampled evenly by length."""
    P = np.asarray(pts, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        t = np.linspace(0, 1, 60, endpoint=False)[:, None]; a, b, c, d = Q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    X = np.vstack(out + [P[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, X[:, k]) for k in range(3)], -1)


def tube(name, path, r=0.04, mat=None, seg=14):
    """Round wire along a path, with a per-vertex `s` from 0 to 1 along its length for flow()."""
    P = np.asarray(path, float); n = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0]); u = np.cross(T[0], ref); u /= np.linalg.norm(u); U = [u]
    for i in range(1, n): w = U[-1] - T[i] * np.dot(U[-1], T[i]); U.append(w / np.linalg.norm(w))
    U = np.array(U); V = np.cross(T, U); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = (P[:, None] + r * (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * V[:, None])).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(seg), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % seg
    return mesh(name, v, np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1), mat, attrs={'s': np.repeat(np.linspace(0, 1, n), seg)})


class Ground:
    """A sand bed whose height is any numpy function h(X, Y). Call .set(h) again each frame to move the sand."""
    def __init__(self, x=(-9, 9), y=(-5, 12), step=0.03, mat=None):
        gx, gy = np.arange(x[0], x[1], step), np.arange(y[0], y[1], step); self.X, self.Y = np.meshgrid(gx, gy); H, W = self.X.shape
        i = np.arange(H * W).reshape(H, W); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        self.co = np.stack([self.X.ravel(), self.Y.ravel(), np.zeros(H * W)], -1).astype(np.float32); self.ob = mesh('ground', self.co, f, mat or sand())
    def set(self, h):
        self.co[:, 2] = np.asarray(h, np.float32).ravel(); me = self.ob.data; me.vertices.foreach_set('co', self.co.ravel()); me.update()


# ---------------------------------------------------------------- output

def still(path, percent=100, samples=None):
    s = bpy.context.scene; s.render.resolution_percentage = percent
    if samples: s.cycles.samples = samples
    s.render.filepath = path; os.makedirs(os.path.dirname(path), exist_ok=True); t = time.time(); bpy.ops.render.render(write_still=True); print(f'{path} {time.time() - t:.1f}s', flush=True)


def frames(name, n, pose, cyclic):
    """Render every frame at full quality. Frames already on disk are kept, so an interrupted run resumes."""
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    for i in range(n):
        p = os.path.join(d, f'{i:04d}.png')
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        pose(i / n if cyclic else i / (n - 1)); tmp = p[:-4] + '_part.png'; still(tmp); os.replace(tmp, p)


def sheet(name, pose, at, percent=33, samples=6, cols=3):
    """Draft poses side by side in one picture, to judge motion and composition cheaply."""
    from PIL import Image
    ims = []
    for u in at: p = os.path.join(OUT, 'draft', f'{name}_{u:.2f}.png'); pose(u); still(p, percent, samples); ims.append(Image.open(p).convert('RGB'))
    w, h = ims[0].size; S = Image.new('RGB', (w * cols, h * -(-len(ims) // cols)))
    for i, im in enumerate(ims): S.paste(im, (i % cols * w, i // cols * h))
    p = os.path.join(OUT, f'{name}_sheet.png'); S.save(p); print(p, flush=True)


def run(name, n, pose, cyclic=False):
    """Command line shared by every scene. pose(u) sets the scene for u in 0..1.
      python scene.py --sheet            six small drafts in <OUT>/<name>_sheet.png
      python scene.py --sheet 0,0.1,0.2  drafts at the poses you name
      python scene.py --at 0.5           one full-quality frame in <OUT>/<name>_0.50.png
      python scene.py --final            all n frames in <OUT>/<name>/"""
    if '--final' in sys.argv: return frames(name, n, pose, cyclic)
    if '--at' in sys.argv: u = float(arg('--at')); pose(u); return still(os.path.join(OUT, f'{name}_{u:.2f}.png'))
    i = sys.argv.index('--sheet') + 1 if '--sheet' in sys.argv else 0
    at = [float(x) for x in sys.argv[i].split(',')] if i and i < len(sys.argv) else [k / (6 if cyclic else 5) for k in range(6)]
    sheet(name, pose, at)


def arg(flag, default=None):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default
