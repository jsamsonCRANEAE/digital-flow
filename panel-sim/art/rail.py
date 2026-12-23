"""Fit the DIN rail: lay it on the scribed line, square to the plate, and pull both screws down flat.

The plate lies on the bench. x runs along the rail, y up the plate, z towards you. The rail's back sits on z = 0.
"""
import math
import bpy
import numpy as np
import hand as H, kit as K

N = 130
HOLDS = [(123, 129)]                                                 # frames in which nothing moves
VIEW, LENGTH, SCREWS = (0.0, -1.0, 1.50), 160, (-62.5, 62.5)      # the screws go through the end slots, into M5 holes tapped on the line
PITCH, SHANK, HEAD = 0.8, 6.0, 3.0                                  # M5 x 6 slotted pan head, ISO 1580: head 9.5 across, 3.0 high, slot 1.2 wide and 1.2 deep
SEAT = 1.0 + 1.2 + HEAD                                             # height of the finished head: rail, wide washer, head. Still 2.3 mm below the lips, so parts clear it

cam = H.studio(target=(0, 8, 4), span=230, view=VIEW, samples=10)
H.bench(-2.0)

# ------------------------------------------------------------- the plate
white, bare, ink = H.paint((0.80, 0.81, 0.80)), H.steel(), H.pbr('scribe', (0.05, 0.055, 0.06), 0.7)
plate = H.box(216, 214, 2, white, (0, 0, -1), 0)
H.carve(plate, [H.rod(2.1, 6, bare, (x, 0, -4)) for x in SCREWS], bare)
m = plate.modifiers.new('bevel', 'BEVEL'); m.width, m.segments, m.limit_method = 0.35, 2, 'ANGLE'
H.box(216, 0.40, 0.02, ink, (0, 0, 0.005), 0, 'line')
for x in SCREWS: H.box(0.40, 9, 0.02, ink, (x, 0, 0.006), 0, 'tick')


# -------------------------------------------------------------- the duct
def duct(y, length=200, w=30, h=55, wall=1.6, finger=6.0, pitch=10.0, solid=13.0):
    """Slotted wire duct: a floor and two walls whose upper part is cut into fingers, each with the bead that holds the lid."""
    grey = H.plastic((0.235, 0.25, 0.265)); obs = [H.box(length, w, wall, grey, (0, y, wall / 2), 0.2)]; n = int(length // pitch); x0 = -length / 2 + (length - (n - 1) * pitch - finger) / 2; r = (pitch - finger) / 2
    for s in (-1, 1):
        o = [(-length / 2, 0), (-length / 2, solid - r)]
        for i in range(n):
            a = x0 + i * pitch; o += [(a, solid), (a, h - 0.9), (a + 0.9, h), (a + finger - 0.9, h), (a + finger, h - 0.9), (a + finger, solid)]
            if i < n - 1: o += [(a + finger + r - r * math.cos(t), solid - r * math.sin(t)) for t in np.linspace(0, math.pi, 9)[1:-1]]
        o += [(length / 2, solid - r), (length / 2, 0)]
        obs.append(H.extrude(o, wall, grey, 'y', (0, y + s * (w - wall) / 2, 0)))
        for i in range(n): obs.append(H.extrude([(0, 0), (s * 0.9, 0.9), (s * 0.9, 1.6), (0, 2.8)], finger - 1, grey, 'x', (x0 + i * pitch + finger / 2, y + s * w / 2, h - 5)))
    return H.join(obs, 'duct')


for y in (-83, 83): duct(y)                                          # 68 mm from the line to the duct: a part 85 mm tall leaves 25 mm for fingers

# ----------------------------------------------- rail, screws and driver
rail = H.bent_rail(LENGTH, slots=[(i - 2.5) * 25 for i in range(6)])


def pan_screw():
    """M5 pan head with a 15 x 1.2 mm washer (DIN 9021) under the head, top of the head at z = 0."""
    head = H.turn([(0, -HEAD), (4.75, -HEAD), (4.75, -HEAD + 0.9)] + [(3.15 + 1.6 * math.cos(t), -2.1 + 2.1 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)[1:]] + [(0, 0)], H.zinc(), seg=72)
    H.carve(head, H.box(12, 1.2, 2.4, H.zinc(), (0, 0, 0), 0), H.zinc()); H.smooth(head, 30)
    stem = H.thread(2.5, SHANK + 0.5, PITCH, mat=H.zinc(), at=(0, 0, -HEAD - SHANK)); washer = H.ring(7.5, 2.65, 1.2, H.steel(), (0, 0, -HEAD - 1.2), chamfer=0.25)
    return H.join([head, stem, washer], 'screw')


screws = [pan_screw() for _ in SCREWS]
driver = H.driver(6.4, 1.05, 3.0)


# -------------------------------------------------------------- the action
LAND = (6, 36); DROP = (38, 48); START = 48, 60; DRIVE = ((65, 83), (92, 110))
FINGER, TURNS = 3.5, 1.5                                             # turns by finger, then turns by driver: 5 x 0.8 mm = 4 mm, from the first thread to the washer flat.
# At 12 pictures a second these speeds also look clockwise: a slot repeats every half turn, and it moves 210 degrees a picture by finger and 60 by driver.


def turned(f, i):
    """Turns made so far by screw i. Nearly steady, so that the thread, the slot and the advance always agree."""
    a, b = START; c, d = DRIVE[i]; go = lambda f, a, b: min(1.0, max(0.0, (f - a) / (b - a)))
    soft = lambda x: x + 0.10 * math.sin(2 * math.pi * x) / -(2 * math.pi) * 2
    return FINGER * go(f, a, b) + TURNS * soft(go(f, c, d))


def pose(u):
    f = u * (N - 1); e = lambda a, b: H.ease(f, a, b)
    v = np.array(VIEW) / np.linalg.norm(VIEW); span = 230 - 20 * H.ease(u, 0.1, 0.95); cam.location = np.array((0, 8, 4)) + v * span * 70 / 36   # a slow step closer
    down = e(*LAND); rail.location = (0, (1 - e(6, 30)) * -5, 74 * (1 - down) ** 1.35); rail.rotation_euler = (0, 0, math.radians(5.5) * (1 - e(8, 31)))
    top = SEAT + (FINGER + TURNS) * PITCH                            # the tip of the thread stands on the plate
    for i, s in enumerate(screws):
        t = turned(f, i); s.location = (SCREWS[i], 0, top - t * PITCH + 95 * (1 - e(DROP[0] + 2 * i - 2, DROP[1] + 2 * i - 2 if i == 0 else DROP[1])) ** 1.2)
        s.rotation_euler = (0, 0, math.radians((35, -20)[i]) - 2 * math.pi * t); H.seen(s, f >= DROP[0] - 3)
    (a0, b0), (a1, b1) = DRIVE; over = e(b0 + 2, a1 - 1); i = 0 if f < (b0 + a1) / 2 else 1
    lift = 120 * (1 - e(a0 - 10, a0 - 1)) + 26 * math.sin(math.pi * over) + 130 * e(b1 + 1, b1 + 8)
    x = SCREWS[0] + (SCREWS[1] - SCREWS[0]) * over; z = (screws[0].location[2] * (1 - over) + screws[1].location[2] * over) - 1.15 + lift
    driver.location = (x, 0, z); a = [s.rotation_euler[2] for s in screws]; d = (a[1] - a[0]) % math.pi; driver.rotation_euler = (0, 0, a[0] + d * over if f < a1 - 1 else a[1])
    H.seen(driver, a0 - 10 < f < b1 + 8)


if __name__ == '__main__':
    K.run('rail', N, pose)
