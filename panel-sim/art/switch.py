"""An open-blade knife switch on glazed porcelain. It closes, the blade seats in its jaws, and only then do the wires warm.

pose(0) is open, pose(1) is closed with the wires warm. The app plays it forwards for "mains on" and backwards for "off".
"""
import math
import bpy
import numpy as np
from mathutils import Matrix
import kit as K

OPEN = 65.0              # degrees the blade stands up when open
SEAT = 0.72              # u at which the blade is home in the jaws
GLOW = 0.75              # u at which the wires start to warm: always after SEAT

# The switch is built in its own space (x along the blade, z up, sand at 0), then turned and scaled into the room.
SPOT, TURN, SCALE = (0.14, 0.74, 0.0), 204.0, 0.85
TOP = 0.30               # top of the porcelain
HX, HY, HR = 1.13, 0.43, 0.20    # base: half length, half width, corner radius
PIVOT, JAW, REACH = -0.60, 0.56, 0.085   # x of the hinge pin, x of the jaws, half height of the blade
AXIS = TOP + 0.43        # height of the hinge pin and of the closed blade
THICK, LEAF, FOOT = 0.054, 0.028, 0.034  # blade, clip leaf and foot plate thickness
WIRE = 0.036             # wire radius
TERM = (-0.885, 0.865)   # x of the two terminal screws


def ease(t):
    """0 to 1 with no jerk at either end."""
    t = min(max(t, 0.0), 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


# ------------------------------------------------------------- geometry

def bar(path, half, thick, across, r=0.011, corner=4):
    """Vertices and faces of flat strip metal along a path. `half` is the half width at each point, measured along `across`."""
    P = np.asarray(path, float); n = len(P); W = np.asarray(across, float); half = np.broadcast_to(np.asarray(half, float), n)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, W); N /= np.linalg.norm(N, axis=1)[:, None]
    a = np.concatenate([np.linspace(q, q + np.pi / 2, corner + 1) for q in np.arange(4) * np.pi / 2])
    sx, sy = np.repeat([1, -1, -1, 1], corner + 1), np.repeat([1, 1, -1, -1], corner + 1); m = len(a); r = min(r, thick * 0.48)
    rr = np.minimum(r, half * 0.98)[:, None]
    x = sx * (half[:, None] - rr) + rr * np.cos(a); y = sy * (thick / 2 - r) + r * np.sin(a)
    v = (P[:, None] + x[..., None] * W + y[..., None] * N[:, None]).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % m
    f = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).tolist()
    return v, f + [list(range(m))[::-1], list(range((n - 1) * m, n * m))]


def poly(name, v, f, mat, attr=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v).tolist(), [], [list(map(int, q)) for q in f]); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(50))
    if attr is not None: me.attributes.new('t', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(attr, np.float32))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(mat); return o


def outline(hx, hy, r, steps=10):
    """A rounded rectangle and its outward normals."""
    a = np.concatenate([np.linspace(q, q + np.pi / 2, steps + 1) for q in np.arange(4) * np.pi / 2]); n = np.stack([np.cos(a), np.sin(a)], -1)
    c = np.stack([np.repeat([1, -1, -1, 1], steps + 1) * (hx - r), np.repeat([1, 1, -1, -1], steps + 1) * (hy - r)], -1)
    return c + r * n, n


def slab(name, shape, profile, mat):
    """Stack insets of an outline: profile [(inset, z), ...] from bottom to top, capped at both ends. Keeps the distance along the profile as `t`."""
    p, nrm = shape; q = np.asarray(profile, float); m, n = len(p), len(q)
    v = np.concatenate([np.c_[p - nrm * d, np.full(m, z)] for d, z in q])
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % m
    f = np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).tolist() + [list(range(m))[::-1], list(range((n - 1) * m, n * m))]
    return poly(name, v, f, mat, np.repeat(np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))], m))


def plate_profile(z, t, b):
    a = np.linspace(0, np.pi / 2, 5)
    return [(b * 1.6, z)] + [(b - b * math.cos(x - np.pi / 2), z + b + b * math.sin(x - np.pi / 2)) for x in a] + [(b - b * math.cos(x), z + t - b + b * math.sin(x)) for x in a] + [(b * 1.6, z + t)]


def half_disc(r, gap, left, steps=20):
    """Half of a slotted screw head, seen from above."""
    g = gap / 2; a0 = math.asin(g / r); a = np.linspace(a0, np.pi - a0, steps); p = np.stack([r * np.cos(a), r * np.sin(a)], -1); n = p / r
    n[0] += (0, -1); n[-1] += (0, -1)                # corners move in from both of their sides
    s = 1 if left else -1
    return p * s, n * s


def screw(name, r, mat, turn=0.0):
    """Washer and slotted cheese head, standing on z = 0."""
    parts = [K.lathe(name + 'washer', K.round_profile([(0, 0), (r * 1.55, 0), (r * 1.55, 0.020), (0, 0.020)], 0.007, 4), mat, 48),
             K.lathe(name + 'neck', K.round_profile([(0, 0.02), (r * 0.985, 0.02), (r * 0.985, 0.045), (0, 0.045)], 0.004, 3), mat, 48)]
    parts += [slab(f'{name}half{s}', half_disc(r, r * 0.30, s), plate_profile(0.021, 0.066, 0.012), mat) for s in (0, 1)]
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e); e.rotation_euler[2] = turn
    for o in parts: o.parent = e
    return e


def leaves(squeeze, lip, x, half):
    """The bent-strip clip: a U on its foot whose leaves lean in to grip the blade at AXIS. `squeeze` closes (+) or opens the grip."""
    g = THICK / 2 + LEAF / 2 + 0.0012; b = TOP + FOOT + LEAF / 2
    side = [(0.0, b), (0.055, b), (0.088, b + 0.012), (0.100, b + 0.045), (0.093, b + 0.10), (0.066, AXIS - 0.20), (g + 0.010, AXIS - 0.115), (g, AXIS - 0.04)]
    side += [(g, AXIS + 0.04), (g + 0.006, AXIS + 0.085), (g + 0.034, AXIS + 0.135), (g + 0.072, AXIS + 0.165)] if lip else [(g, AXIS + 0.03), (g, AXIS + 0.12)]
    s = K.smooth_path([(0, *q) for q in side], 70); w = np.clip((s[:, 2] - b - 0.05) / (AXIS - b - 0.05), 0, None); s[:, 1] -= squeeze * w
    P = np.vstack([s[::-1] * (1, -1, 1), s[1:]]) + (x, 0, 0)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.minimum(d, d[-1] - d); c = 0.05 if lip else half
    return P, np.where(e < c, half - c + np.sqrt(np.maximum(c * c - (c - np.minimum(e, c)) ** 2, (0.12 * c) ** 2)), half)


def clip(name, squeeze, lip, x, half, mat):
    P, w = leaves(squeeze, lip, x, half); v, f = bar(P, w, LEAF, (1, 0, 0)); return poly(name, v, f, mat)


# ------------------------------------------------------------ materials

def glazed(name, lines, wobble=0.012, body=K.WHITE):
    """Porcelain with cobalt lines at distances `t` along a slab()'s profile: [(t, half_width), ...]."""
    m = K.porcelain().copy(); m.name = name; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = N('ShaderNodeAttribute'); at.attribute_name = 't'; wob = N('ShaderNodeMath'); wob.operation = 'MULTIPLY_ADD'
    wob.inputs[1].default_value = wobble * 2; L(K._noise(nt, 4.0, 4).outputs[0], wob.inputs[0]); L(at.outputs['Fac'], wob.inputs[2]); total = None
    for t, w in lines:
        d = N('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[1].default_value = t + wobble; L(wob.outputs[0], d.inputs[0])
        a = N('ShaderNodeMath'); a.operation = 'ABSOLUTE'; L(d.outputs[0], a.inputs[0]); r = N('ShaderNodeMapRange'); L(a.outputs[0], r.inputs['Value'])
        for k, x in zip(('From Min', 'From Max', 'To Min', 'To Max'), (w * 1.15, w * 0.78, 0, 1)): r.inputs[k].default_value = x
        if total is None: total = r.outputs[0]
        else: mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(total, mx.inputs[0]); L(r.outputs[0], mx.inputs[1]); total = mx.outputs[0]
    ramp, mix = N('ShaderNodeValToRGB'), N('ShaderNodeMix'); mix.data_type = 'RGBA'; e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.3, (0.003, 0.012, 0.14, 1), 0.75, (0.03, 0.11, 0.47, 1)
    L(K._noise(nt, 6, 5).outputs[0], ramp.inputs[0]); L(total, mix.inputs['Factor']); mix.inputs[6].default_value = (*body, 1)
    L(ramp.outputs[0], mix.inputs[7]); L(mix.outputs[2], b.inputs['Base Color']); return m


def struck(name, grain, rough=(0.22, 0.29)):
    """Copper strip as it leaves the bench: fine draw lines along the metal, a little darker and duller in places."""
    m = K.copper(0.25).copy(); m.name = name; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); co, mp = N('ShaderNodeTexCoord'), N('ShaderNodeMapping'); L(co.outputs['Object'], mp.inputs[0])
    mp.inputs['Scale'].default_value = grain; lines = N('ShaderNodeTexNoise'); lines.inputs['Scale'].default_value = 1.0; lines.inputs['Detail'].default_value = 3
    L(mp.outputs[0], lines.inputs['Vector']); age = K._noise(nt, 3.2, 4)
    ramp = N('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.36, (0.86, 0.365, 0.185, 1), 0.62, (*K.COPPER, 1); L(age.outputs[0], ramp.inputs[0]); L(ramp.outputs[0], b.inputs['Base Color'])
    ro = N('ShaderNodeMapRange'); L(lines.outputs[0], ro.inputs['Value'])
    for k, x in zip(('From Min', 'From Max', 'To Min', 'To Max'), (0.35, 0.65, *rough)): ro.inputs[k].default_value = x
    L(ro.outputs[0], b.inputs['Roughness']); K._bump(nt, b, lines.outputs[0], 0.03, 0.01); return m


def ember(name='ember'):
    """Copper that warms from one end of a tube() to the other: a soft front runs along `s`, and the metal behind it stays warm."""
    m = K.copper(0.26).copy(); m.name = name; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = N('ShaderNodeAttribute'); at.attribute_name = 's'
    b.inputs['Base Color'].default_value = (0.80, 0.33, 0.165, 1)                          # a shade duller than the switch, so that warmth shows

    def math_(op, x, y=None, z=None, nm=None):
        n = N('ShaderNodeMath'); n.operation = op
        for k, q in enumerate((x, y, z)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[k].default_value = q
            else: L(q, n.inputs[k])
        if nm: n.name = nm
        return n.outputs[0]
    front = N('ShaderNodeValue'); front.name = 'front'; warm = N('ShaderNodeValue'); warm.name = 'warm'; crest = N('ShaderNodeValue'); crest.name = 'crest'
    behind = math_('SUBTRACT', front.outputs[0], at.outputs['Fac'])
    body = N('ShaderNodeMapRange'); body.interpolation_type = 'SMOOTHERSTEP'; L(behind, body.inputs['Value'])
    body.inputs['From Min'].default_value, body.inputs['From Max'].default_value = 0.0, 0.16
    g = math_('DIVIDE', math_('SUBTRACT', behind, 0.10), 0.055); g = math_('EXPONENT', math_('MULTIPLY', math_('MULTIPLY', g, g), -1))
    heat = math_('ADD', math_('MULTIPLY', body.outputs[0], warm.outputs[0]), math_('MULTIPLY', g, crest.outputs[0]))
    face = N('ShaderNodeLayerWeight'); face.inputs[0].default_value = 0.5                 # hotter down the middle, so the wire stays round
    eye = math_('MULTIPLY_ADD', face.outputs['Facing'], -0.040, 0.050)                    # the sand takes far more of the light than the eye does
    away = math_('SUBTRACT', 1.0, N('ShaderNodeLightPath').outputs['Is Camera Ray']); seen = math_('MAXIMUM', away, eye)
    L(math_('MULTIPLY', heat, seen), b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = (1.0, 0.24, 0.035, 1); return m


def set_ember(m, front, warm, crest):
    for k, x in (('front', front), ('warm', warm), ('crest', crest)): m.node_tree.nodes[k].outputs[0].default_value = x


# ---------------------------------------------------------------- scene

K.reset(); K.sky(); K.sun()
bare, dull, blade, leaf = K.copper(0.24), K.copper(0.34), struck('blade', (3, 90, 150)), struck('leaf', (150, 8, 3))
root = bpy.data.objects.new('switch', None); bpy.context.collection.objects.link(root)
root.location, root.rotation_euler, root.scale = SPOT, (0, 0, math.radians(TURN)), (SCALE,) * 3
ROOM = np.array(Matrix.LocRotScale(root.location, root.rotation_euler, root.scale))


def to_room(p): return np.asarray(p, float) @ ROOM[:3, :3].T + ROOM[:3, 3]


def seat(o, at=(0, 0, 0), parent=None):
    o.parent = parent or root; o.location = at; return o


# Porcelain base: a thrown-looking slab with a soft step, sunk a little way into the sand.
edge = K.round_profile([(1.0, -0.16), (1.0, 0.165), (0.955, 0.195), (0.955, TOP - 0.012), (0.86, TOP), (0.80, TOP)], 0.042, 7)
edge = [(1.0 - r, z) for r, z in edge]
base = seat(slab('base', outline(HX, HY, HR, 16), edge, glazed('base glaze', [(0.255, 0.026), (0.512, 0.0125)])))

# Clips: foot plate, bent leaves, terminal screw with the wire's eye under its washer.
for i, (x0, x1) in enumerate(((TERM[0] - 0.10, PIVOT + 0.14), (JAW - 0.16, TERM[1] + 0.10))):
    seat(slab(f'foot{i}', outline((x1 - x0) / 2, 0.112, 0.05, 6), plate_profile(0, FOOT, 0.010), dull), ((x0 + x1) / 2, 0, TOP))
    seat(screw(f'screw{i}', 0.068, bare, (0.5, -0.35)[i]), (TERM[i], 0, TOP + FOOT + 2 * WIRE - 0.004))
seat(clip('hinge', 0, False, PIVOT, 0.105, leaf))
jaws = seat(clip('jaws', 0, True, JAW, 0.125, leaf))

# Hinge pin, headed both sides.
pin = THICK / 2 + LEAF
head = K.round_profile([(0, pin), (0.072, pin), (0.072, pin + 0.016), (0.050, pin + 0.016), (0.046, pin + 0.048), (0, pin + 0.056)], 0.010, 4)
for s in (1, -1):
    o = seat(K.lathe(f'pin{s}', head, bare, 40), (PIVOT, 0, AXIS)); o.rotation_euler[0] = -s * math.pi / 2

# The moving arm turns about the pin: blade, ferrule and glazed handle.
arm = bpy.data.objects.new('arm', None); bpy.context.collection.objects.link(arm); seat(arm, (PIVOT, 0, AXIS))
END = JAW - PIVOT + 0.34
x = np.r_[-REACH + REACH * (1 - np.cos(np.linspace(0.12, np.pi / 2, 14))), np.linspace(0.02, END, 60)]
w = np.where(x < 0, np.sqrt(np.maximum(REACH ** 2 - np.minimum(x, 0) ** 2, 0)), REACH)
k = np.clip((x - (JAW - PIVOT + 0.15)) / 0.15, 0, 1); w = w - (REACH - 0.048) * (k * k * (3 - 2 * k))
v, f = bar(np.c_[x, 0 * x, 0 * x], w, THICK, (0, 0, 1)); seat(poly('blade', v, f, blade), parent=arm)
G = END - 0.075
collar = [(0, 0), (0.066, 0), (0.078, 0.012), (0.078, 0.075), (0.092, 0.088), (0.092, 0.112), (0, 0.112)]
grip = [(0, 0.112), (0.082, 0.112), (0.080, 0.16), (0.100, 0.27), (0.132, 0.41), (0.138, 0.52), (0.120, 0.62), (0.062, 0.672), (0, 0.678)]
dip = K.banded([(0.182, 0.011), (0.52, 0.275)], 'grip glaze', 0.012)
for n in dip.node_tree.nodes:
    if n.type == 'VALTORGB': n.color_ramp.elements[1].color = (0.015, 0.058, 0.32, 1)      # a thicker dip than the painted lines
    if n.type == 'MAP_RANGE' and n.inputs['From Min'].default_value > 0.1: n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = 0.281, 0.268
for nm, prof, mat, r in (('ferrule', collar, bare, 0.010), ('handle', grip, dip, 0.10)):
    o = seat(K.lathe(nm, K.round_profile(prof, r, 7), mat, 72), (G, 0, 0), arm); o.rotation_euler[1] = math.pi / 2


# Wires: an eye wrapped clockwise under each washer, out over the edge of the base, then away across the sand.
def lead(i, run):
    s = (-1, 1)[i]; q = WIRE + 0.040; a = np.radians(np.linspace(-205, 90, 26) + (0 if s < 0 else 180)); z = TOP + FOOT + WIRE - 0.001
    eye = np.c_[TERM[i] + q * np.cos(a), q * np.sin(a), 0 * a + z]
    fall = ((0.10, 0, z + 0.004), (0.20, 0.002, z - 0.004), (0.30, 0.010, z - 0.062), (0.41, 0.025, z - 0.160), (0.54, 0.055, z - 0.255), (0.70, 0.110, 0.058), (0.90, 0.200, 0.034))
    out = [(TERM[i] + s * dx, eye[-1, 1] - s * dy, zz) for dx, dy, zz in fall]
    near = to_room(np.vstack([eye[::2], eye[-1:], out])); return K.smooth_path(np.vstack([near, [(x, y, 0.020) for x, y in run]]), 340)


runs = [lead(0, [(2.30, 1.34), (3.2, 1.26), (4.4, 1.00)]),
        lead(1, [(-2.05, 0.18), (-2.95, 0.29), (-4.1, 0.60)])]
embers = [ember('ember0'), ember('ember1')]
for i in (0, 1): K.tube(f'wire{i}', runs[i], WIRE * SCALE, embers[i], 12)

# Sand: rings raked round the base, straight lines beyond, and a shallow bed pressed under each wire.
g = K.Ground(x=(-5.8, 6.1), y=(-1.7, 7.8), step=0.0245)
c, s = math.cos(math.radians(TURN)), math.sin(math.radians(TURN)); dx, dy = g.X - SPOT[0], g.Y - SPOT[1]
qx, qy = np.abs(c * dx + s * dy) - (HX - HR) * SCALE, np.abs(-s * dx + c * dy) - (HY - HR) * SCALE
d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - HR * SCALE
PITCH, RINGS = 0.22, 5
near = 1 / (1 + np.exp((d - PITCH * RINGS) / 0.045))
h = (np.sin(d * 2 * np.pi / PITCH - 0.9) * near + (1 - near) * np.sin(g.Y * 2 * np.pi / PITCH)) * 0.030
h = h * (1 - 0.65 * np.exp(-((d - PITCH * RINGS) / 0.07) ** 2))                                      # the rake lifts where rings meet lines
h = np.where(d < 0.05, h * np.clip(d / 0.05, 0, 1) + 0.012 * (1 - np.clip(d / 0.05, 0, 1)), h)       # banked against the glaze
for P in runs:
    P = P[(P[:, 2] < 0.09)][::3]; far = np.full(g.X.shape, 9.0); box = (g.Y > P[:, 1].min() - 0.5) & (g.Y < P[:, 1].max() + 0.5)
    X, Y = g.X[box], g.Y[box]; far[box] = np.sqrt(np.min([(X - a) ** 2 + (Y - b) ** 2 for a, b in P[:, :2]], axis=0))
    h = h * (1 - 0.85 * np.exp(-(far / 0.085) ** 2)) - 0.010 * np.exp(-(far / 0.05) ** 2) + 0.012 * np.exp(-((far - 0.095) / 0.035) ** 2)
g.set(h)

K.camera((0.25, -7.15, 5.45), (0.12, 0.80, 0.50), 50, 3.6, (0.0, 0.45, 0.6))

# How far the jaws must be sprung at each blade angle. At rest they stand a little closer together than the blade is thick.
REST = 0.008
_P, _ = leaves(0, True, 0, 0.125); _P = _P[len(_P) // 2:]; _up = _P[:, 2] > AXIS - 0.10
_z, _gap = _P[_up, 2], _P[_up, 1] - LEAF / 2 - THICK / 2


def spring(angle):
    """The squeeze left in the jaws once the blade has pushed its way in."""
    a = math.radians(angle); low = AXIS + (JAW - PIVOT - 0.125) * math.tan(a) - REACH / math.cos(a)
    room = np.where(_z >= low, _gap, _gap + np.maximum(low - _z, 0)); return float(np.clip(room.min(), 0, REST))


def pose(u):
    t = ease(u / SEAT); angle = OPEN * (1 - t)
    arm.rotation_euler = (0, -math.radians(angle), 0)
    P, w = leaves(spring(angle), True, JAW, 0.125); v, _ = bar(P, w, LEAF, (1, 0, 0))
    jaws.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); jaws.data.update()
    p = max(0.0, (u - GLOW) / (1 - GLOW)); assert p == 0 or angle < 1e-6, 'no current before the blade is home'
    run = 1 - (1 - p) ** 1.5; on = ease(p / 0.3)
    for m in embers: set_ember(m, 0.02 + run * 1.16, 6.5 * on, 11.0 * on * (1 - ease((p - 0.4) / 0.6)))


if __name__ == '__main__':
    K.run('switch', 61, pose)
