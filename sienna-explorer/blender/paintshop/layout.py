"""Where the line runs through Paint 2 and when a body is where: the measured hall gives the frame, the pace gives the clock.

    python layout.py            writes data/factory/paint_line.json and prints the check

Frame: metres, u across the plant, v along it, z above the floor, as in data/factory/shell.json. The point followed is the middle of the body's underside. Everything that comes from outside this file
(pace, times in baths, booths and ovens, with their sources) is read from data/factory/paint.json."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data' / 'factory'
BAY, LONG = 19.66, 19.59                                                                  # bays across and along, both worked out from the scan
WEST, SOUTH = -301.32, -148.5
BAYS = [round(WEST + BAY * (i + .5), 2) for i in range(7)]                                # middle of bay 1 (west) to 7 (east)
B1, B2, B3, B4, B5, B6, B7 = BAYS
DECK = 5.8                                                                                # upper floor
SEAT = .62                                                                                # underside of the body above the floor when it stands on its dolly
T = 58.                                                                                   # one body leaves every 58 s
PITCH, CLOSE = 6.2, 5.6                                                                   # from body to body where work is done, and in ovens and stores
SWING = 7.2                                                                               # on the overhead conveyor, where bodies swing
WORK, SLOW, WET, FAST = PITCH / T, CLOSE / T, SWING / T, .40                              # m/s; fast only on and off a lift
ARM = 1.6                                                                                 # the hanger's two trolleys run this far before and behind its middle
HANG = 3.05                                                                               # from the rail down to the underside of the body
TRESTLE = 1.1                                                                             # how much higher the body stands where its underside is sprayed
HUMP = 3.2                                                                                # where the tall block has room, the topcoat ovens rise this much: hot air stays in the hump

ease = lambda x: x * x * (3 - 2 * x)


class Way:
    """A path in time: rows of (second, u, v, z, heading, pitch). Heading 0 looks along +u, 90 along +v; pitch up is positive"""

    def __init__(self, u, v, z, heading):
        self.rows, self.marks, self.s, self.where = [(0., u, v, z, heading, 0.)], [], [0.], []

    at = property(lambda self: self.rows[-1])
    time = property(lambda self: self.rows[-1][0])

    def add(self, dt, u, v, z, h, p=0.):
        t, a, b, c = self.at[:4]
        self.rows.append((t + dt, u, v, z, h, p))
        self.s.append(self.s[-1] + math.dist((a, b, c), (u, v, z)))

    def go(self, d, speed=WORK):
        t, u, v, z, h, _ = self.at
        a = math.radians(h)
        self.add(abs(d) / speed, u + d * math.cos(a), v + d * math.sin(a), z, h)
        return self

    def to(self, v=None, u=None, speed=WORK):
        """Straight on until v or u is reached"""
        a = math.radians(self.at[4])
        d = (v - self.at[2]) / math.sin(a) if v is not None else (u - self.at[1]) / math.cos(a)
        if d < -1e-6:
            raise ValueError(f'the line would have to run backwards by {-d:.1f} m at {self.at}')
        return self.go(d, speed) if d > 1e-6 else self

    def slope(self, dz, run, speed=WORK):
        """Softly up or down over run metres, the body following the floor"""
        t, u, v, z, h, _ = self.at
        a, n = math.radians(h), 16
        for i in range(1, n + 1):
            k = i / n
            p = math.degrees(math.atan2(dz * 6 * k * (1 - k), run))
            self.add(run / n / speed, u + run * k * math.cos(a), v + run * k * math.sin(a), z + dz * ease(k), h, p)
        return self

    def turn(self, by, r, speed=WORK):
        t, u, v, z, h, _ = self.at
        n, s = max(2, round(abs(by) / 5)), math.copysign(1, by)
        cu, cv = u - s * r * math.sin(math.radians(h)), v + s * r * math.cos(math.radians(h))
        for i in range(1, n + 1):
            a = math.radians(h + by * i / n)
            self.add(math.radians(abs(by)) * r / n / speed, cu + s * r * math.sin(a), cv - s * r * math.cos(a), z, h + by * i / n)
        return self

    def rise(self, dz, sec, spin=0.):
        """A lift: straight up or down, softly, turning on the way if asked"""
        t, u, v, z, h, _ = self.at
        for i in range(1, 13):
            k = ease(i / 12)
            self.add(sec / 12, u, v, z + dz * k, h + spin * k)
        return self

    def lift(self, dz, v, speed=WORK, spin=0., sec=16, run=6.2, out=None):
        """Up to a lift at v, quickly onto it, up or down, and quickly off, so that the next body never waits"""
        d = 1 if math.sin(math.radians(self.at[4])) > 0 else -1
        return self.to(v=v - d * run, speed=speed).go(run, FAST).rise(dz, sec, spin).go(run if out is None else out, FAST)

    def mark(self, kind, name, start):
        """Remember a stretch of the way: from time start until now"""
        self.marks.append((kind, name, start, self.time))
        return self

    def pose(self, t):
        import bisect
        R = self.rows
        i = min(max(bisect.bisect_right(R, (t, 9e9)) - 1, 0), len(R) - 2)
        a, b = R[i], R[i + 1]
        k = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 1.
        return tuple(x + (y - x) * k for x, y in zip(a[1:], b[1:]))

    def far(self, t):
        import bisect
        i = min(max(bisect.bisect_right(self.rows, (t, 9e9)) - 1, 0), len(self.rows) - 2)
        a, b = self.rows[i][0], self.rows[i + 1][0]
        return self.s[i] + (self.s[i + 1] - self.s[i]) * ((t - a) / (b - a) if b > a else 1)


def dip_rail(x, run, high, low, slope):
    """Height of the hanger rail x metres after the start of a dip that is run metres long: down, level, up, with rounded bends"""
    drop = high - low
    a = drop / math.tan(math.radians(slope)) + 2 * BEND * math.tan(math.radians(slope / 2))

    def down(q):                                                                          # 0 at the start of the bend, drop at the end
        if q <= 0 or q >= a:
            return 0. if q <= 0 else drop
        w = math.radians(slope)
        b = BEND * math.sin(w)
        first = lambda y: BEND - math.sqrt(BEND * BEND - y * y)
        if q < b:
            return first(q)
        if q > a - b:
            return drop - first(a - q)
        return first(b) + (q - b) * math.tan(w)
    return high - down(x) + down(x - (run - a))


BEND = 5.                                                                                 # radius of the rail's bends


def dip_length(drop, slope):
    return drop / math.tan(math.radians(slope)) + 2 * BEND * math.tan(math.radians(slope / 2))


def dip(way, level, high, low, slope, speed=WORK):
    """Down into a bath, along it, and out again. level: metres at full depth"""
    a = dip_length(high - low, slope)
    run = 2 * a + level
    t0, u, v, z, h, _ = way.at
    d = 1 if math.sin(math.radians(h)) > 0 else -1
    lead = ARM + .4
    f = lambda x: dip_rail(x, run, high, low, slope)
    n = round((run + 2 * lead) / .4)
    for i in range(1, n + 1):
        x = -lead + (run + 2 * lead) * i / n
        zf, zb = f(x + ARM), f(x - ARM)
        p = math.atan2(zf - zb, 2 * ARM)
        zm, xm = (zf + zb) / 2, x
        way.add((run + 2 * lead) / n / speed, u, v + d * (xm + lead + HANG * math.sin(p)), zm - HANG * math.cos(p), h, math.degrees(p))
    return dict(start=v + d * lead, end=v + d * (lead + run), flat=[v + d * (lead + a), v + d * (lead + a + level)], high=high, low=low, slope=slope, dir=d)


def hump(w):
    return w.to(v=34., speed=SLOW).slope(HUMP, 16., SLOW).to(v=86., speed=SLOW).slope(-HUMP, 16., SLOW)


def build(P):
    """The whole way of one body. P: the process, from paint.json"""
    out, q = {}, BAY / 4                                                                   # two lines share a bay at its quarter points: a west, b east of the middle
    wet = out['wet'] = {}
    # 1  from the weld shop through the link, on the upper floor: the store of bare bodies under the tall roof along the east wall, all the way south
    w = Way(-140., 300., DECK + SEAT, 180)
    a = w.time
    w.to(u=B7 + q + 6.).turn(90, 6.).to(v=-112., speed=SLOW).mark('dolly', 'store', a)
    a = w.time
    w.lift(-DECK, -122., SLOW).to(v=-133.).turn(-90, 6.).to(u=B6 + q + 6).turn(-90, 6.).mark('dolly', 'down', a)
    # 2  pretreatment and electrodeposition: hung on the overhead conveyor, north through bay 6
    rail, low = P['rail']['high'], P['rail']['low']
    a = w.time
    w.lift(rail - HANG - SEAT, -126., sec=14, out=3.)
    for s in P['wet']:
        t0 = w.time
        if s['how'] == 'dip':
            wet[s['id']] = dip(w, s['seconds'] * WET, rail, low, P['rail']['slope'], WET)
        else:
            v0 = w.at[2]
            w.go(s['seconds'] * WET, WET)
            wet[s['id']] = dict(start=v0, end=w.at[2], dir=1)
        w.marks.append(('hanger', s['id'], t0, w.time))
        if s.get('drain'):
            w.go(s['drain'] * WET, WET)
    w.lift(-(rail - HANG - SEAT), 104., WET, sec=14, out=0.).mark('hanger', 'wet', a)
    # 3  up, and through the electrodeposition oven on the upper floor: north, round, and south again
    a = w.time
    w.go(6., FAST).lift(DECK, 118.).mark('dolly', 'up_ed', a)
    a = w.time
    w.to(v=214., speed=SLOW).turn(90, q).turn(90, q).to(v=155., speed=SLOW).mark('dolly', 'ed_oven', a)
    a = w.time
    w.lift(-DECK, 128., spin=180.).mark('dolly', 'ed_cool', a)
    # 4  dry sanding under the oven, metal finishing in bay 5
    a = w.time
    w.to(v=228.).mark('dolly', 'ed_sand', a)
    a = w.time
    w.turn(90, q).turn(90, q).to(v=124.).mark('dolly', 'metal', a)
    # 5  sealer and underbody, north through bay 5, then west to bay 2 and up
    a = w.time
    w.turn(-90, q).turn(-90, q).to(v=193.5).slope(TRESTLE, 5.5).to(v=213.).slope(-TRESTLE, 5.5).to(v=230.).mark('dolly', 'seal', a)      # over a trestle, so that robots reach the underside
    a = w.time
    w.turn(90, 6.).to(u=B2 + 6).turn(90, 6.).lift(DECK, 223.).mark('dolly', 'up_seal', a)
    a = w.time
    w.to(v=100.5, speed=SLOW).mark('dolly', 'seal_oven', a)
    # 6  primer booth, south through the first bay of the tall block; its oven north along the west wall
    a = w.time
    w.to(v=-68.).mark('dolly', 'primer', a)
    w.turn(-90, 6.).to(u=B1 - q + 6).turn(-90, 6.)
    a = w.time
    w.to(v=118., speed=SLOW).mark('dolly', 'primer_oven', a)
    a = w.time
    w.to(v=130.).turn(-90, q).turn(-90, q).lift(-DECK, 122.).mark('dolly', 'primer_cool', a)
    # 7  wet sanding, south along the west wall
    a = w.time
    w.to(v=-113.).mark('dolly', 'wet_sand', a)
    a = w.time
    w.turn(90, 6.).to(u=B3 - 6).turn(90, 6.).lift(DECK, -98.).mark('dolly', 'stage_a', a)
    # 8  first topcoat line: base, clear, oven
    a = w.time
    w.to(v=28.).mark('dolly', 'line_a', a)
    a = w.time
    hump(w).to(v=212., speed=SLOW).mark('dolly', 'oven_a', a)
    a = w.time
    w.lift(-DECK, 226., spin=180.).mark('dolly', 'cool_a', a)
    # 9  masking, and south again beside the water basins of line A
    x, r = 5.6, 5.
    k = math.degrees(math.acos(1 - x / 2 / r))
    a = w.time
    w.turn(k, r).turn(-k, r)
    w.to(v=120.).mark('dolly', 'mask', a)
    a = w.time
    w.to(v=-93.)
    r = (B4 - w.at[1]) / 2
    w.turn(90, r).turn(90, r).lift(DECK, -86.).mark('dolly', 'stage_b', a)
    # 10 second topcoat line; then sideways, under a row of seven raised blocks on the roof (whether these belong to an oven is not known)
    a = w.time
    k = math.degrees(math.acos(1 - q / 2 / 6.))
    w.to(v=16.).turn(-k, 6.).turn(k, 6.).to(v=28.).mark('dolly', 'line_b', a)
    a = w.time
    hump(w).to(v=212., speed=SLOW).mark('dolly', 'oven_b', a)
    a = w.time
    w.to(v=230.).turn(-90, 6.).to(u=B6 + q - 6).turn(-90, 6.).lift(-DECK, 223.).mark('dolly', 'cool_b', a)
    # 11 inspection and polishing under the electrodeposition oven
    a = w.time
    w.to(v=136.).mark('dolly', 'inspect', a)
    w.turn(90, q).turn(90, q)
    # 12 blackout, moon roof, wax, and out to Assembly 2
    a = w.time
    w.to(v=326.).mark('dolly', 'finish', a)
    out['way'] = w
    return out


def states(P, o):
    """What the body looks like from which second on: [(second, name)]. The names stand in SKINS"""
    w, wet = o['way'], o['wet']
    M = {n: (a, b) for _, n, a, b in w.marks}

    def when(name, v):
        """The second at which the way passes v inside the marked stretch"""
        a, b = M[name]
        for _ in range(60):
            m = (a + b) / 2
            p, q = w.pose(a)[1], w.pose(m)[1]
            a, b = (a, m) if (p - v) * (q - v) <= 0 else (m, b)
        return a
    Z = ZONES
    return [(0., 'steel'), (when('wet', wet['phosphate']['flat'][0]), 'phosphate'), (when('wet', wet['ed']['flat'][0]), 'ed'), (when('seal', Z['robots'][1]), 'sealed'), (when('seal', Z['pvc'][1]), 'coated'),
            (when('primer', Z['primer_out'][1]), 'primer'), (when('wet_sand', Z['sand'][1]), 'sanded'), (when('line_a', Z['base2'][1]), 'tan_base'), (when('line_a', Z['clear2'][1]), 'tan'), (when('mask', Z['mask'][1]), 'masked'),
            (when('line_b', Z['base1'][1]), 'red_base'), (when('line_b', Z['clear2'][1]), 'red'), (M['cool_b'][1] - 90, 'done'), (when('finish', Z['black'][1]), 'black')]


# zones along v, in the direction the body meets them
ZONES = dict(sand_ed=(140., 222.), metal=(220., 136.), wipe=(126., 134.), robots=(138., 152.), hand=(156., 191.), pvc=(200., 212.), touch=(219., 229.), primer_in=(84., 74.), primer_stone=(70., 64.), primer_out=(60., 46.), primer_sash=(42., 34.), sand=(96., 40.), old_sander=(34., 22.), shower=(18., 6.), base1=(-66., -58.),
             flash1=(-56., -50.), base2=(-48., -40.), warm=(-36., -14.), cool=(-14., -8.), clear1=(-6., 2.), clear2=(6., 14.), mask=(196., 150.), light1=(222., 196.), polish=(190., 142.), light2=(142., 162.), repair=(166., 196.), black=(204., 220.), moon=(228., 240.), wax=(248., 276.))
# the finish of each zone of the body in each state: skin, tan band, inner frame, underside, front end; and whether the sealer is on
SKINS = dict(steel=('b_steel',) * 5 + (0,), phosphate=('b_phos',) * 5 + (0,), ed=('b_ed',) * 5 + (0,), sealed=('b_ed',) * 5 + (1,), coated=('b_ed', 'b_ed', 'b_ed', 'b_pvc', 'b_ed', 1), primer=('b_primer', 'b_primer', 'b_ed', 'b_pvc', 'b_ed', 1),
             sanded=('b_sanded', 'b_sanded', 'b_ed', 'b_pvc', 'b_ed', 1), tan_base=('b_sanded', 'b_tan', 'b_ed', 'b_pvc', 'b_ed', 1), tan=('b_sanded', 'b_tanclear', 'b_ed', 'b_pvc', 'b_ed', 1), masked=('b_sanded', 'b_film', 'b_ed', 'b_pvc', 'b_ed', 1),
             red_base=('b_red', 'b_film', 'b_ed', 'b_pvc', 'b_ed', 1), red=('b_redclear', 'b_film', 'b_ed', 'b_pvc', 'b_ed', 1), done=('b_redclear', 'b_tanclear', 'b_ed', 'b_pvc', 'b_ed', 1), black=('b_redclear', 'b_tanclear', 'b_ed', 'b_pvc', 'b_black', 1))


def slots(o, st):
    """Every body does in one beat what the body before it did in the beat before: so the whole shop is one beat long and repeats. Bodies that only slide the same way share one mover.
    Returns (movers [(dx, dy)], bodies [(mover or None, start pose or its own track, looks [(second, state)])])"""
    w = o['way']
    n = int(w.time // T)
    movers, out = {}, []
    for k in range(n):
        t0, t1 = k * T, (k + 1) * T
        keys = [t0] + [r[0] for r in w.rows if t0 < r[0] < t1] + [t1]
        P = [w.pose(t) for t in keys]
        straight = all(p[2] == P[0][2] and p[3] == P[0][3] and p[4] == 0. for p in P)
        d = [P[-1][i] - P[0][i] for i in (0, 1)]
        even = straight and all(abs(p[i] - P[0][i] - d[i] * (t - t0) / T) < .002 for p, t in zip(P, keys) for i in (0, 1))
        looks = [[0., [s for a, s in st if a <= t0][-1]]] + [[round(a - t0, 2), s] for a, s in st if t0 < a < t1]
        kind = next((m[0] for m in w.marks if m[1] not in o['wet'] and m[2] <= t0 < m[3]), 'dolly')
        if even:
            m = movers.setdefault(tuple(round(x, 3) for x in d), len(movers))
            out.append(dict(mover=m, at=[round(x, 4) for x in P[0]], looks=looks, on=kind))
        else:
            L = [(round(t - t0, 3), *(round(x, 4) for x in p)) for t, p in zip(keys, P)]
            out.append(dict(track=[r for i, r in enumerate(L) if i == 0 or r[0] > L[i - 1][0]], looks=looks, on=kind))
    return [list(k) for k in movers], out


def load():
    P = json.loads((DATA / 'paint.json').read_text())
    o = build(P)
    return P, o


def main():
    P, o = load()
    w = o['way']
    st = states(P, o)
    assert [a for a, _ in st] == sorted(a for a, _ in st), 'the coats are out of order'
    movers, bodies = slots(o, st)
    print(f"{w.s[-1]:.0f} m, {w.time / 3600:.2f} h, {len(bodies)} bodies, {sum('mover' in b for b in bodies)} of them on {len(movers)} movers")
    for kind, name, a, b in w.marks:
        p, q = w.pose(a), w.pose(b)
        print(f'{name:12} {(b - a) / 60:6.1f} min {w.far(b) - w.far(a):6.1f} m   from u {p[0]:7.1f} v {p[1]:7.1f} z {p[2]:5.2f}  to u {q[0]:7.1f} v {q[1]:7.1f} z {q[2]:5.2f}')
    print([(round(a / 60), s, round(w.pose(a)[1])) for a, s in st])


if __name__ == '__main__':
    main()
