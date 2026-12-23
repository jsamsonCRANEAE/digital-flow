"""Every test has passed: a warm glow travels along a copper wire, from one porcelain knob to the next, for ever.

One loop is one beat. Each glow sets out from one knob and comes to rest at the next, where another glow has just left, so
the last frame runs into the first. The sand rings round a knob swell a little as the glow arrives, from the inside out.
"""
import math
import kit as K
import numpy as np

WIRE = 0.045                    # radius of the wire
CAM, LOOK, LENS = (0.22, -7.4, 5.9), (0.22, 1.62, 0.10), 50
PITCH, DEPTH = 0.22, 0.029      # the rake: distance between ridges, and half their height
SEEN, CAST = 2.2, 30.0          # strength of the glow to the camera, and to everything else

# Knobs in the order the wire meets them: x, y, radius, height, side (+1 the wire turns left round it, -1 right), width of its rings.
# Rings end in a furrow, so their width is 0.13 plus a whole number of pitches.
KNOBS = [(1.55, 4.70, 0.38, 0.74, -1, 0.57),
         (-1.35, 2.72, 0.46, 0.84, +1, 0.79),
         (0.55, 1.05, 0.66, 1.18, +1, 1.23),
         (2.85, 2.20, 0.36, 0.70, -1, 0.79)]
START, END = (-8.0, 9.4, 1.0), (9.0, 1.3, 0.75)   # both far outside the picture
SINK = 0.02                     # how deep a knob sits in the sand


# ------------------------------------------------------------ the wire

def groove(r, h):
    """Where the wire's centre lies in a knob's groove: distance from the axis, height."""
    return r * 0.62 + WIRE * 1.02, h * 0.487 - SINK


def strung():
    """A taut wire: round the outside of each bend in a groove, straight from one to the next with a little sag. Returns points and the length at each knob."""
    c = [np.array(START[:2])] + [np.array(k[:2]) for k in KNOBS] + [np.array(END[:2])]
    R = [0.0] + [groove(k[2], k[3])[0] for k in KNOBS] + [0.0]; side = [1] + [k[4] for k in KNOBS] + [1]
    Z = [START[2]] + [groove(k[2], k[3])[1] for k in KNOBS] + [END[2]]
    ang = []
    for i in range(len(c) - 1):                    # heading of each straight run: the line that touches both circles
        d = c[i + 1] - c[i]; ang.append(math.atan2(d[1], d[0]) - math.asin((side[i + 1] * R[i + 1] - side[i] * R[i]) / np.hypot(*d)))
    touch = lambda i, a: c[i] - side[i] * R[i] * np.array([-math.sin(a), math.cos(a)])
    pts, marks = [], []
    for i, a in enumerate(ang):
        p, q = touch(i, a), touch(i + 1, a); L = np.hypot(*(q - p)); t = np.linspace(0, 1, 160)[:, None]
        z = Z[i] + (Z[i + 1] - Z[i]) * (t * t * (3 - 2 * t)) - 0.013 * min(L, 4.0) ** 2 * np.sin(np.pi * t) ** 2
        pts.append(np.hstack([p + (q - p) * t, z])[1 if i else 0:])
        if i + 1 < len(ang):
            turn = (ang[i + 1] - a + math.pi) % (2 * math.pi) - math.pi
            if turn * side[i + 1] < 0: turn += 2 * math.pi * side[i + 1]
            arc = [np.r_[touch(i + 1, a + turn * f), Z[i + 1]] for f in np.linspace(0, 1, 60)[1:]]
            pts.append(np.array(arc)); marks.append((sum(map(len, pts)) - len(arc) // 2))
    P = np.vstack(pts); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return P, s, [s[m] for m in marks]


def ease(u):
    """The glow lingers at each knob and is quickest between them."""
    return u - 0.55 * math.sin(2 * math.pi * u) / (2 * math.pi)


# ------------------------------------------------------------ the sand

class Bed:
    """Raked sand as a grid that widens with distance, so that every face is about as large in the picture."""
    def __init__(self, nx=360, ny=540, y=(-2.6, 9.0)):
        v = np.linspace(0, 1, ny); gy = y[0] + (y[1] - y[0]) * (v + 0.55 * v * v) / 1.55
        half = 0.36 * 1.16 * np.hypot(gy - CAM[1], CAM[2]) + 0.35
        self.X, self.Y = np.linspace(-1, 1, nx)[None, :] * half[:, None] + CAM[0], np.repeat(gy[:, None], nx, 1)
        i = np.arange(nx * ny).reshape(ny, nx); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        self.co = np.stack([self.X.ravel(), self.Y.ravel(), np.zeros(nx * ny)], -1).astype(np.float32); self.ob = K.mesh('sand bed', self.co, f, K.sand())
        self.rake()

    def rake(self):
        """Work out once which knob's rings, or which of the long lines, each point of sand belongs to."""
        X, Y = self.X, self.Y; line = Y.copy(); self.rings = []
        for x, y, r, h, _, wide in KNOBS:          # the long lines part round the rings, as a stream does round stones
            q = np.hypot(X - x, Y - y); out = r + wide; line -= 0.62 * (Y - y) * out ** 2 / np.maximum(q, out * 0.9) ** 2 * np.exp(-np.maximum(q - out, 0) / (1.6 * out))
        gy, gx = np.gradient(line); dy = np.gradient(Y, axis=0); dx = np.gradient(X, axis=1)
        steep = np.sqrt((gy / dy) ** 2 + (gx / dx) ** 2); self.lines = np.sin(line * 2 * np.pi / PITCH) / np.maximum(steep, 1.0)
        d = [np.hypot(X - k[0], Y - k[1]) - k[2] for k in KNOBS]; room = np.array([k[5] - q for k, q in zip(KNOBS, d)])
        for i, (k, q) in enumerate(zip(KNOBS, d)):
            other = np.maximum(np.delete(room, i, 0).max(0), 0)        # where two sets of rings meet, each fades into the other
            inside = 1 / (1 + np.exp(-np.clip((room[i] - other) / 0.030, -40, 40)))
            self.rings.append((inside, np.cos((q - 0.02) * 2 * np.pi / PITCH), q / k[5]))
        edge = np.clip((-room.max(0) - 0.01) / 0.16, 0, 1); self.rest = self.lines * edge * edge * (3 - 2 * edge)   # and the long lines stop just short

    def set(self, swell):
        """swell(reach, i) is how much higher ring `reach` (0 at the knob, 1 at the last ring) of knob i stands."""
        h = self.rest.copy()
        for i, (inside, wave, reach) in enumerate(self.rings): h += inside * wave * (1 + swell(reach, i))
        self.co[:, 2] = (h * DEPTH).ravel(); me = self.ob.data; me.vertices.foreach_set('co', self.co.ravel()); me.update()


# ------------------------------------------------------------ the scene

K.reset(); K.sky(); K.sun()
bed = Bed()
for i, (x, y, r, h, _, _) in enumerate(KNOBS):
    o = K.knob(f'knob{i}', r, h); o.location = (x, y, -SINK); o.rotation_euler[2] = i * 1.3

P, S, marks = strung()
SEG = 14
wire = K.tube('wire', P, WIRE, None, SEG)
at = wire.data.attributes.new('lit', 'FLOAT', 'POINT')

# The length along the wire at each beat: one beat per knob, and enough beats before and after to run out of the picture.
gap0, gap1 = marks[1] - marks[0], marks[3] - marks[2]
BEATS = [marks[0] - gap0 * n for n in (3, 2, 1)] + marks + [marks[-1] + gap1 * n for n in (1, 2, 3)]


# How much of the glow each part of the wire shows: most at the large knob, so that the eye settles there, and less inside a
# groove, where the glaze lies so close that it would wash out.
SHARE = (0.28 + 0.72 * np.exp(-((S - marks[2]) / 5.5) ** 2)) * (1 - 0.5 * sum(np.exp(-((S - l) / (k[2] * 1.1)) ** 4) for l, k in zip(marks, KNOBS)))


def aged(m):
    """Deepen a copper material: a sharp sun glint on bright wire would pass for the glow."""
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (0.56, 0.215, 0.10, 1); b.inputs['Roughness'].default_value = 0.38
    return m


def material():
    """Copper that glows where the wire is lit. The camera sees a gentle colour; the sand and glaze receive more light than that."""
    m = aged(K.flow('current')); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); N, L = nt.nodes.new, nt.links.new
    a, ray, mix, mul, tint = N('ShaderNodeAttribute'), N('ShaderNodeLightPath'), N('ShaderNodeMix'), N('ShaderNodeMath'), N('ShaderNodeValToRGB')
    a.attribute_name = 'lit'; mix.inputs[2].default_value, mix.inputs[3].default_value = CAST, SEEN; mul.operation = 'MULTIPLY'
    L(ray.outputs['Is Camera Ray'], mix.inputs[0]); L(mix.outputs[0], mul.inputs[0]); L(a.outputs['Fac'], mul.inputs[1]); L(mul.outputs[0], b.inputs['Emission Strength'])
    e = tint.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (1.0, 0.24, 0.035, 1), 1.0, (1.0, 0.40, 0.085, 1)
    L(a.outputs['Fac'], tint.inputs[0]); L(tint.outputs[0], b.inputs['Emission Color'])
    return m


wire.data.materials.append(material()); wire.data.materials.append(aged(K.copper(0.38)))
K.camera(CAM, LOOK, LENS, 2.8, (0.55, 0.65, 0.6))


def pose(u):
    u = u % 1.0; go = ease(u)
    lit = np.zeros_like(S)
    for n in range(len(BEATS) - 1):
        l = np.interp(n + go, range(len(BEATS)), BEATS); d = S - l
        lit += np.exp(-(d / np.where(d > 0, 0.26, 0.62)) ** 2)
    lit *= SHARE
    at.data.foreach_set('value', np.repeat(lit, SEG).astype(np.float32))
    dark = np.repeat((np.maximum(lit[:-1], lit[1:]) < 0.004).astype(np.int32), SEG)   # unlit wire is plain copper, so no light is looked for there
    wire.data.polygons.foreach_set('material_index', dark); wire.data.update()
    bed.set(lambda reach, i: 0.30 * (0.5 + 0.5 * np.cos(2 * np.pi * (u - 0.30 * np.clip(reach, 0, 1)))) ** 2)


if __name__ == '__main__':
    K.run('current', 96, pose, cyclic=True)
