"""The paint shop as a clock: where every body, carrier, robot and lift is at a given second, what paint a body wears, where a person can stand, which step of the process is where.
Plain Python without Unreal, so it can be tested anywhere. Lengths in cm and angles in degrees, as Unreal counts them.

Every body does in one beat what the body before it did in the beat before. So the whole shop is one beat long and repeats; a body in place k is k beats old."""
import base64
import bisect
import math
import zlib

STEP = dict(store='store', down='store', wipe='wash', rinse0='wash', degrease='wash', rinse1='wash', rinse2='wash', condition='phosphate', phosphate='phosphate', rinse3='phosphate', rinse4='phosphate', ed='ed', uf1='ed',
            uf2='ed', di='ed', blow='ed', wet='wash', up_ed='ed_oven', ed_oven='ed_oven', ed_cool='ed_oven', ed_sand='ed_sand', metal='ed_sand', seal='seal', up_seal='seal_oven', seal_oven='seal_oven', primer='primer',
            primer_oven='primer_oven', primer_cool='primer_oven', wet_sand='wet_sand', stage_a='staging', line_a='line_a', oven_a='oven_a', cool_a='oven_a', mask='mask', stage_b='staging', line_b='line_b', oven_b='oven_b',
            cool_b='oven_b', inspect='inspect', finish='finish')                             # stretch of the line -> step of the process sheet
COAT = dict(steel='bare steel', phosphate='zinc phosphate', ed='electrodeposition coat', sealed='electrodeposition coat, seams sealed', coated='underbody coated', primer='primer', sanded='primer, wet sanded', tan_base='tan base coat',
            tan='tan, with clear coat', masked='tan, masked', red_base='red base coat', red='red, with clear coat, still masked', done='red over tan', black='red over tan, front end blacked out')
EYE = -11., 40., 106.                                                                       # the driver's eye, seen from the middle of the body's underside: 1.36 m above the road, our estimate for a van this high
LONG, WIDE = 262., 98.                                                                      # half length and half width of a body


def turn(a, b, q):
    """Angle between a and b, the short way round"""
    return a + ((b - a + 180.) % 360. - 180.) * q


def between(rows, i, t):
    """Pose at t between row i and the next one. A row: [second, x, y, z, yaw, pitch]"""
    a = rows[i]
    b = rows[min(i + 1, len(rows) - 1)]
    q = 0. if b[0] <= a[0] else min(1., max(0., (t - a[0]) / (b[0] - a[0])))
    return a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q, a[3] + (b[3] - a[3]) * q, turn(a[4], b[4], q), a[5] + (b[5] - a[5]) * q


def track(rows, t):
    return between(rows, max(0, bisect.bisect_right(rows, t, key=lambda r: r[0]) - 1), t)


def value(rows, t):
    """Numbers of a track that have nothing to do with places; before the first and after the last row they stay"""
    i = max(0, bisect.bisect_right(rows, t, key=lambda r: r[0]) - 1)
    a, b = rows[i], rows[min(i + 1, len(rows) - 1)]
    q = 0. if b[0] <= a[0] else min(1., max(0., (t - a[0]) / (b[0] - a[0])))
    return [x + (y - x) * q for x, y in zip(a[1:], b[1:])]


def out(p, yaw, d):
    a = math.radians(yaw)
    return p[0] + math.cos(a) * d[0] - math.sin(a) * d[1], p[1] + math.sin(a) * d[0] + math.cos(a) * d[1]


class Line:
    def __init__(self, d):
        self.d, self.beat = d, d['beat']
        self.bodies, self.movers, self.way = d['bodies'], d['movers'], d['way']
        self.end = self.way[-1][0]
        self.marks, self.steps = d['marks'], {s['id']: s for s in d['steps']}
        self.order = [s['id'] for s in d['steps']]
        w = d['walk']
        self.cell, self.high, self.u0, self.v0, self.nu, self.nv, self.lay = w['cell'], w['high'], w['u0'], w['v0'], w['nu'], w['nv'], w['layers']
        self.map = zlib.decompress(base64.b64decode(w['data']))
        if len(self.map) != self.nu * self.nv * self.lay:
            raise ValueError('the walk map has the wrong size')
        self.robots = [dict(r, keys=[(k[0] % self.beat if len(r['keys']) == 1 else k[0], *k[1:]) for k in r['keys']]) for r in d['robots']]

    # ---- bodies
    def body(self, k, t):
        """Place k of the line, second t of the beat: (x, y, z, yaw of travel, pitch)"""
        b = self.bodies[k]
        if 'mover' in b:
            m, p = self.movers[b['mover']], b['at']
            q = t / self.beat
            return p[0] + m[0] * q, p[1] + m[1] * q, p[2], p[3], p[4]
        return track(b['track'], t)

    def coat(self, k, t):
        n = self.bodies[k]['looks'][0][1]
        for a, s in self.bodies[k]['looks']:
            if a <= t:
                n = s
        return n

    def carrier(self, rows, t):
        """An empty hanger or dolly on its way back: its pose, or nothing while it carries a body. Tracks may run on into the next beat"""
        if t < rows[0][0]:
            t += self.beat
        return track(rows, t) if rows[0][0] <= t <= rows[-1][0] else None

    def table(self, q, t):
        """A lift's table: height and turn"""
        n = lambda L: value(L, t if t >= L[0][0] else t + self.beat)[0]
        return n(q['keys']), n(q['spin']) if q['spin'] else 0.

    # ---- robots
    def angles(self, r, t):
        K = r['keys']
        return K[0][1:] if len(K) == 1 else value(K, t if t >= K[0][0] else t + self.beat)

    def limbs(self, r, t):
        """Turning column, upper arm, forearm and tool of a robot: four times (place, yaw, pitch)"""
        a, A = self.angles(r, t), self.d['arms']
        x, y, z = r['at']
        s = x, y, z + A['z']
        go = lambda p, yaw, pitch, far: (p[0] + far * math.cos(math.radians(pitch)) * math.cos(math.radians(yaw)), p[1] + far * math.cos(math.radians(pitch)) * math.sin(math.radians(yaw)), p[2] + far * math.sin(math.radians(pitch)))
        e = go(s, a[0], a[1], A['upper'])
        w = go(e, a[0], a[2], A['fore'])
        return ((x, y, z), a[0], 0.), (s, a[0], a[1] - 90.), (e, a[0], a[2]), (w, a[3], a[4])

    def sprays(self, r, t):
        return bool(r['spray']) and (t - r['spray'][0]) % self.beat < r['spray'][1] - r['spray'][0]

    # ---- the ride: from the weld shop to the end of the line in the driver's seat
    def ride(self, s):
        """Pose of the body that entered s seconds ago"""
        s = min(max(s, 0.), self.end)
        return between(self.way, max(0, bisect.bisect_right(self.way, s, key=lambda r: r[0]) - 1), s)

    def eye(self, p):
        """The driver's eye in a body at pose p, and where the van looks"""
        x, y, z, yaw, pitch = p
        a = math.radians(pitch)                                                              # the body looks the way it travels, but its own x points to the rear
        fore, up = -EYE[0] * math.cos(a) - EYE[2] * math.sin(a), -EYE[0] * math.sin(a) + EYE[2] * math.cos(a)
        u, v = out((x, y), yaw, (fore, -EYE[1]))
        return u, v, z + up

    def mark(self, s):
        """The stretch of the line at second s: the shortest one that holds it, or the last one passed"""
        L = [m for m in self.marks if m['start'] <= s < m['end']]
        if len(L) == 1 and L[0]['name'] == 'wet':                                             # between two baths: still the one it comes from
            L = [m for m in self.marks if m['name'] != 'down' and m['end'] <= s][-1:] or L
        if L:
            return min(L, key=lambda m: m['end'] - m['start'])['name']
        L = [m for m in self.marks if m['end'] <= s]
        return max(L, key=lambda m: m['end'])['name'] if L else self.marks[0]['name']

    def step(self, s):
        return 'out' if s >= self.end - 60 else STEP[self.mark(s)]

    def near(self, x, y, z, far=900.):
        """The body next to a place, on the same floor: (distance, place in the line) or nothing"""
        best = None
        for a, b in zip(self.way, self.way[1:]):
            if abs(a[3] - z) < 330 or abs(b[3] - z) < 330:
                dx, dy = b[1] - a[1], b[2] - a[2]
                n = dx * dx + dy * dy
                k = min(1., max(0., ((x - a[1]) * dx + (y - a[2]) * dy) / n)) if n else 0.
                q = math.hypot(a[1] + dx * k - x, a[2] + dy * k - y)
                if q < far and (best is None or q < best[0]):
                    best = q, a[0] + (b[0] - a[0]) * k
        return best

    # ---- walking
    def floors(self, x, y):
        """Heights to stand on at a place"""
        i, j = int((x - self.u0) // self.cell), int((-y - self.v0) // self.cell)
        if not (0 <= i < self.nu and 0 <= j < self.nv):
            return ()
        k = (i * self.nv + j) * self.lay
        return tuple((n - 1) * self.high for n in self.map[k:k + self.lay] if n != 255)

    def stand(self, x, y, z, up=36.):
        """The floor under somebody who comes from height z, or nothing where they cannot go"""
        L = [f for f in self.floors(x, y) if abs(f - z) <= up]
        return min(L, key=lambda f: abs(f - z)) if L else None

    def free(self, x, y, z, far=600.):
        """The nearest place to stand on that floor, looking in rings"""
        for r in range(int(far // self.cell)):
            for i in range(max(1, 8 * r)):
                a = 2 * math.pi * i / max(1, 8 * r)
                p = x + r * self.cell * math.cos(a), y + r * self.cell * math.sin(a)
                f = self.stand(*p, z, 60.)
                if f is not None:
                    return (*p, f)
        return None

    def hit(self, x, y, z, bodies, r=28.):
        """Does somebody standing at z touch one of these bodies? bodies: poses"""
        for p in bodies:
            if -110 < p[2] - z < 175:
                a = math.radians(-p[3])
                dx, dy = x - p[0], y - p[1]
                if abs(dx * math.cos(a) - dy * math.sin(a)) < LONG + r and abs(dx * math.sin(a) + dy * math.cos(a)) < WIDE + r:
                    return p
        return None


def clock(s):
    m = int(s // 60)
    return f'{m // 60} h {m % 60:02d} min' if m >= 60 else f'{m} min {int(s % 60):02d} s'
