"""The breathing guide: a bright copper hoop opens around one porcelain knob, and the sand inside it lies in raked rings.

pose(u): u = 0 is fully out, u = 1 fully in. The hoop's radius is linear in u. The rings are locked to the hoop, so they
well up at the foot of the knob and travel outward with it, and the hoop always meets the sand in the same way.
"""
import numpy as np
import kit as K

OUT_R, IN_R = 0.68, 2.15          # hoop radius, breathed out and breathed in
KNOB_R, KNOB_H = 0.44, 0.70
RING, RING_A = 0.25, 0.045        # ring spacing and height
RAKE, RAKE_A = 0.21, 0.019        # the straight raking is finer and shallower, so that it stays in the background
WIRE = 0.028


def ease(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def sand_height(X, Y, R):
    d = np.hypot(X, Y); o = d - R; p = o * 2 * np.pi / RING
    # Inside: rings with narrow crests and wide troughs, a trough under the hoop, fading in from the foot of the knob.
    rings = (0.22 * (np.cos(2 * p) - 1) - np.cos(p)) * RING_A
    # Outside: one low bank, as if the hoop had pushed it up, then a smooth margin in which the straight raking dies away.
    # That wide margin is what keeps the join clean: the two patterns never overlap at full height.
    bank = np.where(o < RING / 2, -np.cos(p) * RING_A, RING_A * (1 - ease(o, RING / 2, RING * 1.25)))
    rake = np.cos(Y * 2 * np.pi / RAKE) * RAKE_A * ease(o, RING * 0.6, RING * 2.6)
    return np.where(o < 0, rings, bank) * ease(d, KNOB_R * 0.8, KNOB_R + 0.32) + rake


def warm_copper():
    """The kit's bare copper with a little warmth of its own, so that the whole circle reads and not only its two glints."""
    m = K.copper(0.2).copy(); m.name = 'hoop'
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Color'].default_value = (1.0, 0.25, 0.04, 1)
    return m, b.inputs['Emission Strength']


class Hoop:
    """A wire ring lying in its trough. Only its radius changes: the wire keeps its thickness."""
    def __init__(self, mat, seg=256, sides=14):
        a, b = np.linspace(0, 2 * np.pi, seg, endpoint=False), np.linspace(0, 2 * np.pi, sides, endpoint=False)
        self.a, self.b = [q.ravel() for q in np.meshgrid(a, b, indexing='ij')]
        i, j = [q.ravel() for q in np.meshgrid(np.arange(seg), np.arange(sides), indexing='ij')]; k, l = (i + 1) % seg, (j + 1) % sides
        self.ob = K.mesh('hoop', self.at(1), np.stack([i * sides + j, k * sides + j, k * sides + l, i * sides + l], -1), mat)

    def at(self, R):
        r = R + WIRE * np.cos(self.b)
        return np.stack([r * np.cos(self.a), r * np.sin(self.a), -RING_A + WIRE * (0.9 + np.sin(self.b))], -1).astype(np.float32)

    def set(self, R):
        me = self.ob.data; me.vertices.foreach_set('co', self.at(R).ravel()); me.update()


K.reset(); K.sky(); K.sun()
ground = K.Ground(x=(-6.2, 6.2), y=(-3.8, 5.2), step=0.025)
# Seen from above, the knob shows its shoulder more than its waist, so the upper cobalt band sits there.
paint = K.banded([(KNOB_H * 0.185, KNOB_H * 0.035), (KNOB_H * 0.955, KNOB_H * 0.02)], 'breath_knob', 0.012)
K.knob('knob', KNOB_R, KNOB_H, paint).location = (0, 0, -0.02)
copper, glow = warm_copper(); hoop = Hoop(copper)
tilt, far, aim_y = np.radians(53), 13.6, -0.62
K.camera((0, aim_y - far * np.cos(tilt), far * np.sin(tilt)), (0, aim_y, 0), 50, 2.8, (0, 0, 0.1))
print(len(ground.ob.data.polygons), 'sand faces')


def pose(u):
    R = OUT_R + (IN_R - OUT_R) * u
    ground.set(sand_height(ground.X, ground.Y, R)); hoop.set(R)
    glow.default_value = 0.3 + 0.3 * u


K.run('breath', 61, pose)
