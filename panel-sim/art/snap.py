"""Snap a part on to the rail: hook over the top lip, swing down, and the sprung foot clicks in under the bottom lip.

A side view. x runs out from the plate towards you at the panel, z is up, y runs along the rail; everything is sawn off at y = 0 and seen from there.
The rail's back sits on the plate at x = 0, so its lips stand at x = 6.5 to 7.5 and end at z = +-17.5.
All housing and foot outlines are given in place, as they sit on the rail when home. The motion is worked out from contact, not drawn by eye.
"""
import math
import bpy
import numpy as np
import hand as H, kit as K

N = 112
HOLDS = [(101, 111)]                                                 # frames in which nothing moves
VIEW = (0.20, -1.0, 0.17)
TILT = 20.0

WIDE, NEAR = ((35, 0, 2), 188), ((18, 0, -5.5), 116)                   # camera target and span, first and last
cam = H.studio(target=WIDE[0], span=WIDE[1], view=VIEW, samples=10)
H.backdrop(VIEW, 170)
K.area((150, -90, 60), (0, 40, 0), 90, 260000, (1.0, 0.97, 0.92))         # the face of the plate and the rail look this way

# ------------------------------------------------------------- outlines (x, z)
HOOK = 6.25                                                          # inner face of the hook: 0.25 mm behind the lip when home
CATCH, TIP, SHOULDER = 6.05, -14.4, -17.5                            # the foot's catch face stands 0.45 mm behind the lip and reaches 3.1 mm up behind it
BODY = [(7.5, -42.5), (7.5, 17.5), (HOOK, 17.5), (HOOK, 16.7), (5.50, 14.7), (3.9, 14.7), (3.9, 20.5), (7.5, 24.0), (11.5, 42.5), (40, 42.5), (40, 23.5), (52.5, 22.5), (52.5, -22.5), (40, -23.5), (40, -42.5)]
ROOM = [(9.4, -14.9), (9.4, 22.0), (13.4, 40.5), (38, 40.5), (38, 21.7), (50.5, 20.7), (50.5, -20.7), (38, -21.7), (38, -40.5), (20.8, -40.5), (20.8, -14.9)]
GUIDE = [(5, -24.6), (9.3, -24.6), (9.3, -44), (18.9, -44), (18.9, -16.95), (5, -16.95)]   # the channel the foot slides in, open to the rail and downwards
FOOT = [(CATCH, SHOULDER), (18.7, SHOULDER), (18.7, -50.5), (9.5, -50.5), (9.5, -20.6), (2.0, -20.6), (2.0, -17.7), (5.3, TIP), (CATCH, TIP)]
WINDOW, PEG, EYE = (11.4, 16.8, -37.0, -23.6), (11.8, 16.4, -36.4, -34.0), (11.6, 16.6, -48.6, -46.4)   # x0, x1, z0, z1: room for the spring, the housing's ledge under it, the screwdriver slot
BODY = H.rounded(BODY, [1, 0.0, 0.1, 0.3, 0.35, 0.8, 1.2, 1, 1.5, 1.5, 0.8, 1.5, 1.5, 0.8, 1.5]); FOOT = H.rounded(FOOT, [0.15, 0.3, 1, 1, 0.5, 0.8, 0.5, 0.3, 0.3])
LIPS = [[(b, a) for a, b in H.BENT_RAIL]]


# ---------------------------------------------------------------- contact
def seat(deg):
    """Where the part hangs at a given tilt: the back top edge of the lip is the pivot, and it bears on the roof of the hook. Returns (cos, sin, px): the roof point that lies on the pivot is (px, 17.5)."""
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return c, s, max(6.5, HOOK + 0.8 * s / c + 0.015 / c, 5.50 + 2.8 * s / c + 0.015 / c)


def to_part(deg, x, z):
    """Panel coordinates to the part's own."""
    c, s, px = seat(deg); x, z = np.asarray(x) - 6.5, np.asarray(z) - 17.5; return px + x * c + z * s, 17.5 - x * s + z * c


FREE = -0.5                                                          # with no rail in the way the foot stands 0.5 mm higher, so that it presses on the lip when home
top = lambda x: np.interp(x, [2.0, 5.3, CATCH, CATCH + 1e-4], [-17.7, TIP, TIP, SHOULDER])


def pushed(deg):
    """How far the bottom lip holds the foot down, in mm, at a given tilt."""
    t = np.linspace(0, 1, 60); x, z = to_part(deg, np.r_[6.5 + t, 0 * t + 7.5], np.r_[0 * t - 17.5, -17.5 + 5 * t]); on = x > 2.0
    return max(FREE, float((top(x[on]) - z[on]).max())) if on.any() else FREE


FREE_AT = math.degrees(math.asin((6.5 - CATCH) / 35.0))              # the tilt at which the catch clears the back of the lip, 0.74 degrees

# ---------------------------------------------------------- the panel
white, grey, dull = H.paint((0.74, 0.75, 0.74)), H.plastic((0.33, 0.35, 0.37)), H.pbr('dull zinc', (0.56, 0.58, 0.60), 0.42, 0.55, bump=0.05, scale=0.35)
plate = H.box(2, 330, 300, white, (-1, 0, 0), 0); H.half(plate, 'y', 1, 0)
rail = H.extrude([(b, a) for a, b in H.BENT_RAIL], 135, dull, 'y', (0, 67.5, 0), 'rail')
rail.data.materials.append(H.pbr('sawn', (0.80, 0.82, 0.84), 0.45))   # the sawn end of the rail, left bright so that it stands out from the red
for p in rail.data.polygons: p.material_index = 1 if p.normal[1] < -0.9 else 0
slot = lambda y: [(y + 4.4 + 3.1 * math.cos(t), 3.1 * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 13)] + [(y - 4.4 + 3.1 * math.cos(t), 3.1 * math.sin(t)) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 13)]
H.carve(rail, [H.extrude(slot(y), 4, dull, 'x', (0.5, 0, 0)) for y in (22.5, 47.5, 72.5, 97.5, 122.5)], dull); H.smooth(rail, 28)
H.ring(7.5, 2.6, 1.2, H.steel(), (1, 47.5, 0), 'x', 0.25); H.turn([(0, 0), (4.75, 0), (4.75, 0.9), (4.2, 2.2), (3.1, 3.0), (0, 3.0)], H.zinc(), (2.2, 47.5, 0), 'x')

# ----------------------------------------------------------- the part
part = bpy.data.objects.new('part', None); bpy.context.collection.objects.link(part)
DEEP, SKIN = 9.0, 7.2                                            # half of an 18 mm wide housing: the far wall is 1.8 mm thick
slab = lambda o, y0, y1, m: H.extrude(o, y1 - y0, m, 'y', (0, (y0 + y1) / 2, 0))
body = slab(BODY, -3, DEEP, grey); H.carve(body, [slab(ROOM, -9, SKIN, grey), slab(GUIDE, -9, SKIN, grey)], grey)
x0, x1, z0, z1 = PEG; ledge = H.box(x1 - x0, SKIN + 3.5, z1 - z0, grey, ((x0 + x1) / 2, (SKIN - 2.5) / 2, (z0 + z1) / 2), 0)
for o in (body, ledge): H.half(o, 'y', 1, 0); o.parent = part
H.smooth(body, 30)
blue = H.plastic((0.02, 0.13, 0.46)); foot = slab(FOOT, 0.25, 6.9, blue)
H.carve(foot, [H.box(b - a, 20, d - c, blue, ((a + b) / 2, 3, (c + d) / 2), 0) for a, b, c, d in (WINDOW, EYE)], blue)
m = foot.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method, m.angle_limit = 0.22, 2, 'ANGLE', math.radians(50); H.smooth(foot, 30); foot.parent = part


def coil(lo, hi, turns=6.0, r=1.95, w=0.42):
    """A compression spring standing between two heights, its end coils closed."""
    t = np.linspace(0, 1, 260); q = np.interp(t, [0, 0.13, 0.87, 1], [0, 0.05, 0.95, 1]); a = 2 * np.pi * turns * t + 0.5
    return np.stack([14.1 + r * np.cos(a), 3.55 + r * np.sin(a), lo + w + (hi - lo - 2 * w) * q], -1)[None]


spring = H.Tubes(coil(PEG[3], WINDOW[3] + 0.5), 0.42, H.tin(), 12, 'spring'); spring.ob.parent = part; H.smooth(spring.ob, 60)

# -------------------------------------------------------------- the action
OVER, DOWN, SWING, PRESS, CLICK, TUGS = (0, 26), (25, 35), (41, 54), (53, 74), 74, ((84, 90), (93, 99))
MEET = next(d for d in np.arange(TILT, 0, -0.01) if pushed(d) > FREE + 1e-6)   # the tilt at which the foot first touches the lip


def state(f):
    """Tilt, how far the foot is down, and how far the part still is from hanging on the lip, at frame f."""
    e = lambda a, b: H.ease(f, a, b); far = 1 - e(*OVER); high = 1 - e(*DOWN)
    deg = TILT - (TILT - MEET) * e(*SWING) if f < PRESS[0] else MEET - (MEET - FREE_AT) * H.ease(f, *PRESS)
    if SWING[0] < f < PRESS[1]:                                      # one easy swing that slows as the spring takes hold
        x = (f - SWING[0]) / (PRESS[1] - SWING[0]); deg = TILT + (FREE_AT - TILT) * (1 - (1 - x) ** 1.7) * H.ease(x, -0.35, 0.30) if x < 1 else FREE_AT
    down = pushed(deg)
    if f >= CLICK: deg = FREE_AT * max(0, 1 - (f - CLICK) / 2); down = max(0.0, 3.1 * (1 - max(0, f - CLICK) / 2) ** 1) if f < CLICK + 2 else 0.0
    for a, b in TUGS:
        if a <= f <= b: deg = 0.93 * FREE_AT * math.sin(math.pi * (f - a) / (b - a)) ** 0.6   # all the play there is: then the catch meets the lip
    if f >= CLICK + 2: down = max(0.0, pushed(deg) if deg < FREE_AT - 1e-3 else 0.0)
    return deg, down, (46 * far, 5.5 * high + 6 * far ** 2)


def place(f):
    deg, down, (dx, dz) = state(f); c, s, px = seat(deg); return deg, down, (6.5 + dx - (px * c - 17.5 * s), 17.5 + dz - (px * s + 17.5 * c))


def pose(u):
    f = u * (N - 1); deg, down, (x, z) = place(f)
    part.location, part.rotation_euler = (x, 0, z), (0, -math.radians(deg), 0); foot.location = (0, 0, -down); spring.set(coil(PEG[3], WINDOW[3] - down), 0.42)
    k = H.ease(f, 30, 72); t = np.array(WIDE[0]) * (1 - k) + np.array(NEAR[0]) * k; span = WIDE[1] + (NEAR[1] - WIDE[1]) * k; v = np.array(VIEW) / np.linalg.norm(VIEW); cam.location = t + v * span * 70 / 36


if __name__ == '__main__':
    K.run('snap', N, pose)
