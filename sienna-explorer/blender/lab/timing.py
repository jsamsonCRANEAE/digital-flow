"""Timing belt drive: covers, belt, pulleys, idlers with their bearings, the tensioner opened up, crankshaft sprocket with its sensor wheel, belt guide and crankshaft pulley.
Belt path and pulley places from RM917E 14-2, the rear cover traced from RM917E 14-26, the tensioner from the section on NCF209E EG-57, the crankshaft pulley from the section on EG-53, all marks from RM917E 14-27.
Drawn with cylinder 1 at the top of its compression stroke, so the marks of the three sprockets stand straight up. Frame: the crank frame; seen from the front, +x is on the left."""
from heads import *
from fittings import spring_wire
import casting_rh as C_

asm('timing', 'Timing drive', 'A toothed belt turns both exhaust camshafts at half the speed of the crankshaft and runs the water pump. Two idlers guide it and an oil-filled tensioner keeps it tight.',
    note='Drawn with cylinder 1 at the top of its compression stroke and the marks of all three toothed wheels in line (RM917E 14-2, 14-27).')
asm('tensioner', 'Timing belt tensioner', 'A spring pushes the rod out and oil behind a small check valve keeps it from being pushed back. The rod presses the No. 1 idler against the belt.', unit=True)

BY0, BY1, PITCH = .4120 + TDY, .4440 + TDY, .008               # belt faces, 32 mm apart, and tooth pitch
WP, ID2, ID1 = (-.0140, .1640, .0282), (-.0200, .2711, .0317), (.0572, .08887, .0317)     # water pump, idler 2, idler 1 at work: x, z, radius
RCR, RCAM, BACK_B = e.RCR, e.RCAM, e.BACK                      # pitch radii of the sprockets, and how far the back of the belt stands off its pitch line
CAMC = {b: tuple(bk(b, CAMS, T0 + CAMT, 0)[[0, 2]]) for b in (1, -1)}
PATH = [(0, 0, RCR, 1), (WP[0], WP[1], WP[2] + BACK_B, -1), (*CAMC[-1], RCAM, 1), (ID2[0], ID2[1], ID2[2] + BACK_B, -1), (*CAMC[1], RCAM, 1), (ID1[0], ID1[1], ID1[2] + BACK_B, -1)]
fy = lambda prof, x=0., z=0., n=64: turn(prof, (x, 0, z), (0, 1, 0), n)        # turned about a line along y: (radius, y)
cy = lambda x, z, y0, y1, r, n=32: cyl((x, y0, z), (x, y1, z), r, n=n)
to_front = lambda x, z, y: sit((x, y, z), z=(0, 1, 0), x=(0, 0, 1))
add = lambda *q: CS.batch_boolean([c for x in q for c in (x if isinstance(x, list) else [x])], m3.OpType.Add)
soft = lambda c, r: c.offset(-r, m3.JoinType.Round, 2., 24).offset(2 * r, m3.JoinType.Round, 2., 24).offset(-r, m3.JoinType.Round, 2., 24)
circ = lambda x, z, r, n=48: CS.circle(r, n).translate([float(x), float(z)])
hull2 = lambda *q: CS.batch_hull([circ(*c, 28) for c in q])


def prism(cs, y0, y1, c=0.):
    """An outline (x, z) pulled from y0 to y1, its edges broken by c."""
    return ext(cs, y0, y1) if not c else U(ext(cs, y0 + c, y1 - c), ext(off(cs, -c), y0, y1))


# ---- belt ----
line_, LONG = e.belt_line(PATH)
assert abs(LONG / PITCH - 211) < .1, LONG / PITCH
far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(line_, -1, 0) - line_, axis=1))])
loop = np.vstack([line_, line_[:1]])
along = lambda s: np.array([np.interp(s % far[-1], far, loop[:, i]) for i in (0, 1)])
STEP = LONG / 211


def over(x, z, r, up):
    """Length along the belt where it passes right over (up = 1) or right under (-1) the middle of a wheel."""
    i = np.argmin(np.hypot(line_[:, 0] - x, line_[:, 1] - z - up * r))
    return far[i] + (x - line_[i, 0]) * np.sign(line_[(i + 1) % len(line_), 0] - line_[i - 1, 0])


# A tooth of each toothed wheel stands at its mark, and between two teeth of a wheel lies one of the belt: so the marks lie between two belt teeth. The crankshaft's mark is at the top, 12 teeth from the bottom, where the belt lies
LOW = over(0, 0, RCR, -1)
MARKS = {-1: LOW + 82 * STEP, 1: LOW + 141 * STEP}             # the solid lines over the front and the rear camshaft
OFF_ = {b: math.degrees((over(*CAMC[b], RCAM, 1) - MARKS[b]) / RCAM) for b in (1, -1)}      # what is left between line and mark, degrees at the pulley
assert max(map(abs, OFF_.values())) < .2, OFF_
S_ = LOW + (np.arange(211) + .5) * STEP
SPOTS = [along(s) for s in S_]


def tn(s):
    """Direction along the belt at length s, and the one square to it, into the loop."""
    t = along(s + .0005) - along(s - .0005)
    t /= np.linalg.norm(t)
    return t, V(t[1], -t[0])


def mark(s, w, y0, y1, n=0):
    """A printed line on the back of the belt at length s, w wide; with n it is a row of n round dots of that width."""
    t, q = tn(s)
    c, T = along(s) - q * BACK_B, np.array([[t[0], 0, q[0]], [0, 1, 0], [t[1], 0, q[1]]])
    if not n:
        return box((c[0], (y0 + y1) / 2, c[1]), (w, y1 - y0, .00016), T)
    return U([cyl((c[0] - q[0] * .00008, y, c[1] - q[1] * .00008), (c[0] + q[0] * .00008, y, c[1] + q[1] * .00008), w / 2, n=24) for y in np.linspace(y0 + w / 2, y1 - w / 2, n)])


teeth = [outline([tuple(p + tn(s)[1] * d + tn(s)[0] * w) for d, w in ((.0004, .0027), (.0004, -.0027), (.0030, -.0021), (.0038, -.0012), (.0038, .0012), (.0030, .0021))]) for s, p in zip(S_, SPOTS)]
core_ = outline(line_)
band = ext(add(off(core_, BACK_B) - off(core_, -.0007), teeth).simplify(2.5e-5), BY0, BY1)
# letters and arrow stand between the water pump and the front camshaft
bar = lambda a, b, w: CS.batch_hull([CS.circle(w / 2, 12).translate(q) for q in (a, b)])
glyph = {'F': [((0, 0), (0, 4)), ((0, 4), (2.4, 4)), ((0, 2.1), (1.9, 2.1))], 'R': [((0, 0), (0, 4)), ((0, 4), (1.7, 4)), ((1.7, 4), (2.5, 3.4)), ((2.5, 3.4), (2.5, 2.7)), ((2.5, 2.7), (1.7, 2.1)), ((1.7, 2.1), (0, 2.1)), ((1.4, 2.1), (2.6, 0))]}
sign_ = add([bar((-(y0 / 1e3 + .0035), (x0 + dx) / 1e3), (-(y1 / 1e3 + .0035), (x1 + dx) / 1e3), .0007) for c, dx in (('F', -5.0), ('R', 0)) for (x0, y0), (x1, y1) in glyph[c]], CS.square([.0018, .0070], True).translate([.0008, -.0020]), CS([[(-.0020, .0012), (.0036, .0012), (.0008, .0052)]]))


def ink_on(s, cs):
    """An outline printed on the back of the belt at length s: x along the belt, y toward its front edge."""
    t, q = tn(s)
    c = along(s) - q * BACK_B
    return put(cs.extrude(.00016).translate([0, 0, -.00008]), xf((c[0], (BY0 + BY1) / 2, c[1]), R=np.array([[t[0], 0, -q[0]], [0, 1, 0], [t[1], 0, -q[1]]])))


DOT = LOW + 8 * STEP                                           # over the sprocket's own mark, see DOT_A
ink = [mark(s, .0014, BY0 + .0010, BY1 - .0010) for s in MARKS.values()] + [mark(DOT, .0026, BY0 + .0010, BY1 - .0010, 7), ink_on(LOW + 37 * STEP, sign_)]
L('timing_belt', 'Timing belt', 'timing', [(band, 'belt'), (U(ink) - band, 'ceramic')], ENG, out=(0, .1500, 0), book='timing/belt', flex='cam_pulley_rh cam_pulley_lh crank_sprocket timing_idler_1 timing_idler_2', src='der', fn='Toothed rubber belt that keeps the crankshaft and the camshafts in step.',
  note='211 teeth and 32 mm width come from parts catalogs, the 8 mm tooth pitch is assumed. The path is scaled from Toyota’s drawing (RM917E 14-2), which fits the two camshafts and the crankshaft within 0.5 mm. 82 teeth lie between the marks of the crankshaft and the front camshaft, 59 between the two camshafts and 70 from the rear one back. That whole numbers belong there follows from Toyota’s drawings: on all three toothed wheels a tooth stands at the mark (RM917E 14-27). What is worked out and not printed is that the No. 2 idler, the No. 1 idler and the track of the water pump take up the whole correction between them. Printed on it are a solid line for each camshaft, a line of seven dots for the mark of the crankshaft sprocket and FR with an arrow to the front, as on that page. The maker’s name that stands there too is left out. The size of the letters and dots is by eye.')


def cog(x, z, r, n):
    """Outline of a timing pulley with n grooves, lined up with the belt."""
    a0, k = e.teeth_on((x, z, r), SPOTS)
    r0 = r - .0008
    return circ(x, z, r0, n * 4) - add([outline([(x + math.cos(a0 + i * k) * u - math.sin(a0 + i * k) * w, z + math.sin(a0 + i * k) * u + math.cos(a0 + i * k) * w) for u, w in ((r0 - .0036, -.0014), (r0 - .0024, -.0024), (r0 + .001, -.0033), (r0 + .001, .0033), (r0 - .0024, .0024), (r0 - .0036, .0014))]) for i in range(n)])


# ---- crankshaft sprocket with the sensor wheel, belt guide ----
GAP = 315                                                      # middle of the gap in the sensor wheel, from +x: low on the rear bank's side with the mark up (NCF209E EG-57, read to a few degrees). It lies halfway between two teeth, and a tooth stands at the top
DOT_A = math.radians(150)                                      # the sprocket's own mark, for the dotted line of the belt: on a tooth that has no hole, 60 degrees from the top toward the front bank (RM917E 14-27, A52834)
sp = prism(cog(0, 0, RCR, 24), BY0 + .0004, BY1, .0003) + fy([(0, .4270), (.0288, .4270), (.0288, .4281), (.0262, .4281), (.0262, .4300), (0, .4300)])
sp -= U(cy(0, 0, .42, .47, .01504, 64), box((0, .4450, .0150), (.0050, .06, .0056)), [cy(.0228 * math.cos(a), .0228 * math.sin(a), .42, .47, .0021, 16) for a in np.arange(12) * np.pi / 6 + np.pi / 12], cy(.0262 * math.cos(DOT_A), .0262 * math.sin(DOT_A), BY1 - .0012, .47, .0013, 20))
wheel = prism(add(circ(0, 0, WHEEL - .0036, 96), [CS([[(r * math.cos(q), r * math.sin(q)) for r, q in ((WHEEL - .0060, -.050), (WHEEL, -.044), (WHEEL, .044), (WHEEL - .0060, .050))]]).rotate(GAP + 15 + 10 * i) for i in range(34)]), .4270, .4281, .0001) - U(cy(0, 0, .42, .44, .0288, 64), cy(0, .0347, .42, .44, .0015, 24))      # the round hole at the top is the timing mark
L('crank_sprocket', 'Crankshaft timing sprocket', 'timing', [(sp, 'steel'), (wheel, 'dark_steel')], ENG, out=(0, .0700, 0), src='der', fn='Drives the timing belt. The thin wheel behind it tells the engine computer where the crankshaft is.',
  note='24 belt teeth, 34 sensor teeth on 36 places and the ring of twelve holes are counted on Toyota’s drawings. The timing mark is the round hole in the sensor wheel, under a tooth of that wheel and in line with a tooth of the sprocket (RM917E 14-27, 14-28, RM1088E 14-8). It points straight up here, to the notch of the oil pump. The small dimple in the face of the sprocket is a second mark, only for laying on the belt: the dotted line of a new belt goes there. Toyota draws it on a tooth between two of the holes, about 60 degrees from the top toward the front bank; that angle is read from a slanted view and good to about 10 degrees. The diameter follows from the 8 mm belt pitch. The thickness of the wheel and the sizes of both marks are by eye.')
L('belt_guide', 'Belt guide', 'timing', [(fy([(.01506, BY1), (.0290, BY1), (.0350, BY1 + .0020), (.0349, BY1 + .0030), (.0286, BY1 + .0012), (.01506, BY1 + .0012)], n=80) - box((0, BY1, .0150), (.0050, .01, .0056)) - U([cy(.0266 * math.cos(a), .0266 * math.sin(a), BY1 - .001, BY1 + .003, .0021, 18) for a in np.arange(24) * np.pi / 12]), 'steel')], ENG, out=(0, .2100, 0), src='est',
  fn='Dished washer that keeps the belt on the sprocket.', note='Its shape, the way it faces and the ring of small holes are Toyota’s (RM917E 14-29). Eighteen holes can be seen there, 15 degrees apart, which makes 24. The place of the ring and the size of the holes are scaled from that picture against the outside of the guide; the other sizes are by eye.')

# ---- camshaft pulleys ----
HUB_ = .4520
for b, sd, w in ((1, 'rh', 'rear'), (-1, 'lh', 'front')):
    x, z = CAMC[b]
    f0, f1 = (BY1 + .00005, BY1 + .0013) if b > 0 else (BY0 - .0012, BY0 - .00005)
    win = [soft(CS([[(r * math.cos(q0 + q), r * math.sin(q0 + q)) for r, q in ((.0225, -.20), (.0500, -.44), (.0508, -.22), (.0511, 0), (.0508, .22), (.0500, .44), (.0225, .20))]]), .0034).translate([x, z]) for q0 in np.pi / 2 + np.pi / 5 + np.arange(5) * 2 * np.pi / 5]
    g = prism(cog(x, z, RCAM, 48), BY0 - .0003 * (b < 0), BY1 + .0003 * (b > 0), .0002) - U(fy([(0, .42), (.0530, .42), (.0530, .4395), (.0520, .4412), (0, .4412)], x, z, 72), fy([(0, .47), (.0530, .47), (.0530, .4500), (.0520, .4484), (0, .4484)], x, z, 72), prism(add(win), .42, .47))
    g += fy([(0, .4400), (.0200, .4400), (.0212, .4412), (.0212, .4490), (.0195, HUB_), (0, HUB_)], x, z, 56) + fy([(.0505, f0), (.0646, f0), (.0650, f0 + .0004), (.0650, f1 - .0004), (.0646, f1), (.0505, f1)], x, z, 96)
    g -= U(cy(x, z, .43, .4440, .0195, 56), cy(x, z, .43, .4473, .01055, 40), cy(x, z, .43, .46, .0063, 28), M.batch_hull([cy(x, z + r, .43, .4490, .00305, 24) for r in (.0146, .0156)]), box((x, f1 if b > 0 else BY1, z + (.0603 if b > 0 else .0568)), (.0020, .0016, .0075 if b > 0 else .0066)))      # the last one is the timing mark
    L(f'cam_pulley_{sd}', f'Camshaft pulley, {w} bank', 'timing', [(g.simplify(3e-5), 'steel')], ENG, out=(0, .0700, 0), src='der', fn='Twice as many teeth as the crankshaft sprocket, so the camshaft turns at half speed.',
      note='48 teeth are counted on Toyota’s drawing and its center is scaled from the belt drawing. Five spokes and one flange, on the ' + ('front' if b > 0 else 'rear') + ' edge, follow RM917E 14-26. The mark is the short groove in its face. It stands straight up here, in line with a spoke and with the middle of a tooth, as on RM917E 14-27. Hub, the width of the spokes, and the slot for the pin are by eye.')
L('cam_pulley_bolt', 'Camshaft pulley bolt', 'timing', [(screwbolt(.012, .0330, .00125, .0280, af=.019, n=18), 'dark_steel')], [to_front(*CAMC[b], HUB_) for b in (1, -1)], out=.0900, thread=(.012, .00125, .0280), src='est', fn='Clamps the pulley to the exhaust camshaft.', note='125 N·m is Toyota’s. Thread and size by eye.')

# ---- idlers: roller, bearing, bolt. z forward from the middle of the belt ----
MID, BH, BRI, BRO = (BY0 + BY1) / 2, .0092, .0085, .0232        # middle of the belt, half width of the bearing, its bore and outside
roll = turn([(BRO, -.0137), (.0245, -.0152), (.0305, -.0152), (.03165, -.0142), (.03165, .0142), (.0305, .0152), (.0245, .0152), (BRO, .0137)], n=96)
row = bearing(BRI, BRO, BH, 10)
ball_ = [(m.translate([0, 0, q]), t) for q in (-BH / 2, BH / 2) for m, t in row] + [(U([turn([(.0112, a), (.0208, a), (.0208, a + .0004), (.0112, a + .0004)], n=56) for a in (-BH + .0001, BH - .0005)]), 'black')]


def idler_bolt(deep):
    """Shoulder bolt through the bearing with a 10 mm socket in its round head; the bearing's front face is z = 0."""
    s = 2 * BH
    return turn([(0, 0), (.0122, 0), (.0122, .0066), (.0114, .0076), (0, .0076)], n=48) + turn([(0, .001), (BRI - .00003, .001), (BRI - .00003, -s + .0004), (BRI - .0005, -s), (0, -s)], n=48) + thread(.010, .00125, -s - deep, -s + .0002, 20) - cyl((0, 0, .0016), (0, 0, .02), .010 / math.sqrt(3), n=6)


sizes = 'Diameter, 63 mm, and place are scaled from Toyota’s belt drawing. '
L('timing_idler_1', 'No. 1 idler roller', 'timing', [(roll, 'machined')], to_front(*ID1[:2], MID), out=.0850, book='timing/idler_1', fits='idler_1_bearing', src='der', fn='Smooth roller that the tensioner presses against the back of the belt.', note=sizes + 'It stands where a whole number of teeth lies between the marks of the crankshaft and the rear camshaft, 57 mm beside the crankshaft; Toyota’s two drawings of the belt read 54 and 58 mm (RM917E 14-2, NCF209E EG-57). This is the roller that moves to tighten the belt. The inside is by eye.')
L('idler_1_bearing', 'No. 1 idler bearing', 'timing', ball_, to_front(*ID1[:2], MID), out=.0550, book='timing/idler_1', fits='timing_idler_1 idler_1_bolt', src='est', fn='Sealed double-row ball bearing. The roller spins on it.', note='Bearing sizes and the play of the balls, 0.016 mm to each ring, are by eye. Toyota does not sell it apart from the idler.')
L('idler_1_bolt', 'No. 1 idler bolt', 'timing', [(idler_bolt(.0100), 'dark_steel')], to_front(*ID1[:2], MID + BH), out=.1100, thread=(.010, .00125, .0100), book='timing/idler_1', src='est', fn='Holds the bearing on the arm.', note='By eye, from the hexagon in the middle of the roller on Toyota’s drawing.')
L('timing_idler_2', 'No. 2 idler roller', 'timing', same='timing_idler_1', at=to_front(*ID2[:2], MID), out=.0850, book='timing/idler_2', fits='idler_2_bearing', src='der', fn='Smooth roller that leads the belt from one camshaft pulley to the other.', note=sizes + 'It is placed so that 59 whole teeth lie between the marks of the two camshafts, which stand on teeth in Toyota’s drawing (RM917E 14-27); NCF209E EG-57 puts it 1 mm higher, RM917E 14-2 2 mm higher. The slanted view on NCF209E EG-60 shows it about 50 mm nearer the rear bank. That one was not used: it puts the No. 1 idler 15 mm off as well, so it is not to scale. The inside is by eye.')
L('idler_2_bearing', 'No. 2 idler bearing', 'timing', same='idler_1_bearing', at=to_front(*ID2[:2], MID), out=.0550, book='timing/idler_2', fits='timing_idler_2 idler_2_bolt', src='est', fn='Sealed double-row ball bearing. The roller spins on it.', note='Bearing sizes and the play of the balls, 0.016 mm to each ring, are by eye. Toyota does not sell it apart from the idler.')
L('idler_2_bolt', 'No. 2 idler bolt', 'timing', [(idler_bolt(.0180), 'dark_steel')], to_front(*ID2[:2], MID + BH), out=.1100, thread=(.010, .00125, .0180), book='timing/idler_2', src='est', fn='Runs through the bearing into the idler bracket.', note='43 N·m is Toyota’s. The hexagon socket is taken over from the No. 1 idler, the only one for which the book names a 10 mm hexagon wrench (RM917E 14-3). Thread and size by eye.')
xp, zp = PIVOT
tip = TENS_O + TENS_U * .0955                                  # end of the tensioner's rod
pad = tip + TENS_U * .0065
arm_ = prism(soft(add(hull2((xp, zp, .0128), (*ID1[:2], .0150)), hull2((*ID1[:2], .0120), (pad[0], pad[2], .0068))), .004), .4232, .4278, .0005)
arm_ += U(fy([(0, .4240), (.0120, .4240), (.0120, .4276), (.0112, .4284), (.0112, MID - BH), (0, MID - BH)], *ID1[:2], 48), fy([(0, .4240), (.0066, .4240), (.0066, .4384), (.0058, .4392), (0, .4392)], pad[0], pad[2], 36))
arm_ -= U(cy(xp, zp, .42, .44, .00752, 40), screwhole((ID1[0], MID - BH, ID1[1]), (0, 1, 0), .010, .0112), cy(*ID1[:2], .42, .43, .0044, 20), cyl(tip - TENS_U * .003, tip, .0060, n=28), cy(*PUMP_12[0], .4200, .4240, .0108, 40))      # the last one clears the head of a pump bolt behind the arm
L('idler_1_arm', 'Tensioner arm', 'timing', [(arm_, 'steel')], ENG, out=(0, .0300, 0), book='timing/idler_1', src='est', fn='Swings on a bolt at its lower end. The tensioner’s rod pushes its pad and so presses the roller against the belt.', note='Shape from Toyota’s belt drawings: pivot below the roller, pad beside it. Sizes by eye.')
pv = turn([(0, 0), (.0118, 0), (.0118, .0072), (.0108, .0082), (0, .0082)], n=48) + cyl((0, 0, -.0060), (0, 0, .001), .00748, n=40) + thread(.010, .00125, -.0240, -.0058, 20) - cyl((0, 0, .0018), (0, 0, .02), .010 / math.sqrt(3), n=6)
L('idler_1_pivot', 'Tensioner arm bolt', 'timing', [(pv, 'dark_steel')], to_front(xp, zp, .4280), out=.0700, thread=(.010, .00125, .0180), book='timing/idler_1_bolt', src='est', fn='The arm swings on its shoulder.', note='The 10 mm hexagon socket and 34 N·m are Toyota’s. Thread and lengths by eye.')
L('idler_1_washer', 'Arm washer', 'timing', [(washer(.0076, .0132, .0012, n=48), 'steel')], to_front(xp, zp, PIVOT_Y), out=.0150, src='est', fn='Lets the arm swing freely on the pump body.', note='By eye.')

# ---- bracket of the No. 2 idler ----
EAR, SEATB, PUMP6 = .0070, .4150, (-.0160, .2150)              # both bolts go through the plate of the water pump; seat of the bolt heads; the pump's own top bolt, which needs room beside the second
foot = lambda i: scyl((IDLE_B[i][0], FACE + EAR - .003, IDLE_B[i][1]), (IDLE_B[i][0], SEATB + .002, IDLE_B[i][1]), (.0105, .0098)[i], e=.0010)
f = join([splate(poly(soft(add(hull2((*IDLE_B[0], .0105), (*IDLE_B[1], .0098)), hull2((.0040, .2140, .0100), (*ID2[:2], .0135))), .006)), FACE + EAR + .0010, .4140, 'xz', .0015), scyl((ID2[0], FACE + EAR + .0010, ID2[1]), (ID2[0], MID - BH + .002, ID2[1]), .0150, .0118), foot(0), foot(1)] + [srod((x, .4125, z), (ID2[0], .4160, ID2[1]), .0050) for x, z in IDLE_B], k=.004)
br = e.thin(cast(f, h=.0015, tol=.0002), 3600).trim_by_plane([0, 1, 0], FACE + EAR + .00003).trim_by_plane([0, -1, 0], -(MID - BH))
br -= U([cy(x, z, .38, .44, .0044, 24) for x, z in IDLE_B], [cy(x, z, SEATB, .44, .0104, 36) for x, z in IDLE_B], cy(*PUMP6, .39, .4140, .0070, 32), screwhole((ID2[0], MID - BH, ID2[1]), (0, 1, 0), .010, .0200))
a, c = split(br, U(box((0, FACE + EAR - .0496, .24), (.2, .1, .2)), box((0, MID - BH + .0096, .27), (.1, .02, .1)), [cy(x, z, SEATB - .0004, .44, .0104, 36) for x, z in IDLE_B]))
L('idler_bracket', 'Idler bracket', 'timing', [(c, 'alu_rough'), (a, 'machined')], ENG, out=(0, .0250, 0), src='est', fn='Small casting on the front of the block between the heads. It carries the No. 2 idler.',
  note='The book only names it. The place of the bolt beside the water pump comes from RM917E 14-2 and the open ear of the pump on RM915E 16-33; the second bolt is the likely partner among the holes of the block (RM917E 14-61). The shape is by eye.')
L('idler_bracket_bolt', 'Idler bracket bolt', 'timing', [(screwbolt(.008, .0320, threaded=.0170, n=14), 'dark_steel')], [to_front(x, z, SEATB) for x, z in IDLE_B], out=.0600, thread=(.008, .00125, .0160), src='est', fn='Two hold the idler bracket. The one beside the water pump goes through the ear of the pump as well.', note='28 N·m is Toyota’s; it suits an M8 bolt. Count and size by eye.')

# ---- covers. The rear one is traced from Toyota's front view; the upper one closes the same outline ----
def smooth(pts, n=3, lim=.0080):
    """Round a traced outline: cut each corner n times, never by more than lim."""
    p = np.asarray(pts, float)
    for _ in range(n):
        a, b = p, np.roll(p, -1, 0)
        k = np.minimum(.25, lim / np.maximum(np.linalg.norm(b - a, axis=1), 1e-9))[:, None]
        p, lim = np.stack([a + (b - a) * k, b - (b - a) * k], 1).reshape(-1, 2), lim / 2
    return outline(p)


def pan(cs, back, front, *more, keep=40000):
    """A molded cover: front plate with rounded edges and a wall 2.2 mm thick behind its rim. more: raised parts of the front."""
    f = join(splate(poly(cs), back - .010, front, 'xz', .0036), *more, k=.0016)
    m = e.thin(cast(f, h=.0019, tol=.00025), keep).trim_by_plane([0, 1, 0], back)
    return m - ext(off(cs, -.0022), .30, front - .0022)


disk = lambda x, z, r, y0, y1: scyl((x, y0, z), (x, y1, z), r, e=.0016)
PX_ = lambda q: [((516 - u) * .6238e-3, .2784 + (1290 - v) * .6238e-3) for u, v in q]
OUT3 = PX_([(76, 1168), (88, 1164), (135, 1175), (180, 1168), (230, 1180), (300, 1210), (368, 1232), (668, 1232), (700, 1215), (780, 1180), (850, 1166), (900, 1175), (940, 1200), (968, 1240), (988, 1246), (997, 1258), (988, 1270), (970, 1290), (958, 1335), (930, 1378), (900, 1400), (770, 1440), (748, 1446), (744, 1466), (728, 1473),
            (700, 1480), (665, 1455), (655, 1438), (572, 1395), (560, 1375), (545, 1366), (490, 1366), (478, 1385), (468, 1400), (410, 1430), (395, 1445), (368, 1465), (362, 1500), (348, 1527), (330, 1525), (100, 1395), (85, 1370), (70, 1310), (58, 1270), (42, 1262), (38, 1252), (46, 1242), (62, 1240), (72, 1205)])
EAR2 = PX_([(52, 1254), (409, 1254), (647, 1254), (985, 1257), (733, 1459)])      # five screws of the upper cover
TABS = PX_([(711, 1185), (464, 1199)])                          # two tabs that hold the wiring
P0, P1 = .4240, .4262                                          # rear cover plate
WALLY, TOP = .4303, .4650                                      # where the upper cover stands on the rear one, and the back of its front plate
EDGE = smooth(OUT3)
out3 = soft(add(EDGE, [circ(x, z, .0080, 28) for x, z in EAR2]), .0025)
OVAL = hull2((ID2[0], ID2[1] + .0029, .0193), (ID2[0], ID2[1] - .0029, .0193))      # middle line of the rubber strip round the idler: 133 mm long, a little higher than wide
holes3 = [circ(*CAMC[b], .0262, 72) for b in (1, -1)] + [off(OVAL, -.0023)]
slot = lambda y0=BY0 - .0006, y1=BY1 + .0024: ext(off(core_, .0050) - off(core_, -.0075), y0, y1)      # way through for the belt
c3bolts = [vp3[[0, 2]] for b in (1, -1) for t, s in COV3[b] for vp3 in [bk(b, s, t, 0)]]
rib = lambda q, h, w=.0012: ext(soft(outline(PX_(q)), .002) - off(soft(outline(PX_(q)), .002), -w), P1 - .0002, P1 + h)
plate_ = add(out3, [soft(add(CS.square([.0130, .0420], True).translate([x, z - .0140]), circ(x, z, .0065)), .002) for x, z in TABS]) - add(holes3)
wall3 = out3 - off(out3, -.0022)
rings = add([circ(*CAMC[b], r + .0014, 96) - circ(*CAMC[b], r, 96) for b in (1, -1) for r in (.0445, .0690)]) ^ off(out3, -.0010)       # the round steps about each camshaft
c3 = ext(plate_, P0, P1) + ext(wall3, P0, WALLY - .0010) + ext(add([circ(*CAMC[b], .0284, 72) for b in (1, -1)], off(OVAL, -.0003)) - add(holes3), P0, P1 + .0014) + U([cy(x, z, P0, .4338, .0078, 28) for x, z in EAR2]) + ext(rings, P0, P1 + .0009)
c3 += U([rib(q, .0016) for q in ([(290, 1300), (298, 1278), (420, 1345), (428, 1360), (418, 1374), (295, 1312)], [(275, 1345), (285, 1328), (378, 1378), (385, 1390), (372, 1398), (280, 1352)], [(250, 1385), (262, 1370), (312, 1395), (335, 1402), (350, 1420), (340, 1437), (322, 1435), (305, 1418)], [(650, 1277), (722, 1277), (738, 1340), (722, 1385), (728, 1430), (664, 1424), (620, 1404), (606, 1330)])])
c3 += U([cy(x, z, .42303, P1 + .0004, .0088, 32) for x, z in c3bolts])
c3 -= U(slot(BY0 - .0017), [cy(x, z, .42, .44, .0034, 18) for x, z in c3bolts], [cy(x, z, P1 + .0004, .4268 + .0010, .0092, 32) for x, z in c3bolts], [cy(x, z, .42, .44, .0040, 20) for x, z in EAR2], [cy(x, z, .42, .44, .0033, 18) for x, z in TABS])
TIP_ = box((.1120, .4270, .1340), (.0095, .0084, .0095))         # notch at the lower tip, where the wall of the oil pump comes in
c3 -= TIP_
# Toyota's two marks on the cover (RM917E 14-27, A05063; 14-26, A32937): over the rear pulley a diamond in the front edge of the wall, and above it a post with a triangle that points to it; over the front pulley a small V in the outside of the wall between two dips
FW = WALLY - .0010                                             # front edge of the wall
(xr, zr), (xf_, zf) = [(CAMC[b][0], (EDGE ^ CS.square([.0004, .2], True).translate([CAMC[b][0], CAMC[b][1] + .1])).bounds()[3]) for b in (1, -1)]
zd = zr - .0022                                                # middle of the diamond
post_ = soft(outline([(xr - .0110, zr - .0031), (xr + .0110, zr - .0031), (xr + .0047, zd + .0062), (xr + .0047, zd + .0150), (xr - .0047, zd + .0150), (xr - .0047, zd + .0062)]), .0010)
c3 += U(ext(post_, P0, FW), ext(CS.square([.0084, .0044], True).translate([xr, zd - .0009]), P0, FW), ext(CS.square([.0180, .0034], True).translate([xf_, zf - .0026]) ^ EDGE, P0, FW))
MARK3 = {1: outline([(xr - .0017, zd), (xr, zd - .0019), (xr + .0017, zd), (xr, zd + .0019)]), -1: outline([(xf_ - .0017, zf + .0004), (xf_, zf - .0017), (xf_ + .0017, zf + .0004)])}
c3 -= U(ext(add(MARK3[1], outline([(xr - .0027, zd + .0133), (xr + .0027, zd + .0133), (xr, zd + .0086)], .0004)), FW - .0009, FW + .001),
        ext(add(MARK3[-1], [CS.square([.0034, .0030], True).translate([xf_ + q * .0058, zf + .0007]) for q in (1, -1)]), P1, FW + .001))
# Toyota's rear view of the cover (RM917E 14-25) shows a panel, open at the top, with one of the tabs and one of the ears in it. It steps forward here, which gives room to the head of the water outlet's rear bolt. Outline traced, depth by eye.
PANEL = CS([[(a / 1000, c / 1000) for a, c in ((86.7, 325), (10, 325), (10, 318.6), (16.3, 315.1), (17.9, 310.7), (17.9, 282.2), (21, 278.2), (35.3, 279), (76.4, 305.9), (86.7, 318.6))]])
PF, PB = .4288, .4272                                          # front and back of the panel
panel, tab_ = soft(PANEL, .0015), soft(add(CS.square([.0130, .0420], True).translate([TABS[1][0], TABS[1][1] - .0140]), circ(*TABS[1], .0065)), .002)
c3 = c3 - ext(add(panel, tab_), .42, PB) + ext(add(panel ^ out3, tab_ - circ(*TABS[1], .0033, 18)), PB, PF) + ext((off(panel, .0016) - panel) ^ out3, P0, PF) + cy(*EAR2[1], P0, PF, .0078, 28) - cy(*EAR2[1], .42, .44, .0040, 20)
nuts = U([cy(x, z, P0 + .0004, .4340, .0040, 20) - screwhole((x, .4340, z), (0, 1, 0), .006, .0090) for x, z in EAR2])
# Toyota's four kinds of rubber strip on the back (RM917E 14-25): D along the lower edge, E round each camshaft, F round the idler, G an arc beside the right camshaft
way_d = PX_([(720, 1474), (704, 1474), (668, 1450), (658, 1433), (575, 1390), (563, 1370), (547, 1361), (488, 1361), (474, 1382), (465, 1395), (407, 1425), (391, 1441), (364, 1461), (357, 1497), (345, 1524)])
strip = {'D': add([hull2((*a, .0105), (*c, .0105)) for a, c in zip(way_d, way_d[1:])]) ^ (off(out3, -.0006) - off(out3, -.0080)), 'E': add([circ(*CAMC[b], .0311, 72) - circ(*CAMC[b], .02625, 72) for b in (1, -1)]),
         'F': off(OVAL, .0023) - off(OVAL, -.0023), 'G': (circ(*CAMC[1], .0614, 96) - circ(*CAMC[1], .0554, 96)) ^ CS([[tuple(np.add(CAMC[1], q)) for q in ((0, 0), *[(.1 * math.cos(math.radians(a)), .1 * math.sin(math.radians(a))) for a in (162.4, 198, 232.9)])]])}
strip = {q: (c ^ plate_) - add([circ(x, z, .0050) for x, z in c3bolts]) for q, c in strip.items()}
pads = U([ext(c, .4231, P0) for c in strip.values()]) - slot(.42) - TIP_
L('timing_cover_3', 'Rear timing cover', 'timing', [(c3.simplify(3e-5), 'plastic'), (nuts, 'steel'), (pads, 'rubber')], ENG, out=(0, .0420, 0), book='timing/cover_3', src='der', fn='Closes the belt drive toward the engine and keeps oil and grit off the belt. A diamond over the rear pulley and a notch over the front one are the timing marks.',
  note='Outline, openings, five screw places of the upper cover and the raised frames are traced from Toyota’s front view (RM917E 14-26), scaled on the distance between the camshafts. The panel at the top that steps forward is traced from Toyota’s rear view (RM917E 14-25). The places of its own six bolts come from RM1088E 14-10, good to about 7 mm. The two marks and the post with the triangle over the rear pulley are Toyota’s (RM917E 14-27, 14-26); they stand straight above the camshafts, and their size is good to about 1 mm. The rubber strips have Toyota’s lengths (14-25): 180 mm round each camshaft, 133 mm round the idler and the 72 mm arc; the one along the lower edge is 335 mm in the book but about 320 mm here, because the traced edge is some 15 mm short there: 320 is not a printed size. All depths and the rings round the camshafts are by eye.')
L('timing_cover_3_bolt', 'Rear cover bolt', 'timing', [(screwbolt(.006, .0150, n=12), 'dark_steel')], [to_front(x, z, P1 + .0004) for x, z in c3bolts], out=.0560, thread=(.006, .001, .0115), book='timing/cover_3_bolt', src='est', fn='Six hold the rear cover to the heads.', note='The count and 8.5 N·m are Toyota’s; the places come from RM1088E 14-10, good to about 7 mm. Size by eye.')

dip = [hull2((x, z, .0098), (x + q * .004, z + .034, .0170)) for (x, z), q in zip(EAR2[1:3], (1, -1))]      # the upper cover dips round its two middle screws
face2 = soft(off(smooth(OUT3[1:12] + PX_([(970, 1250), (970, 1290)]) + OUT3[18:44] + PX_([(62, 1262), (62, 1240)]) + OUT3[-1:]), -.0004) - add(dip, [circ(*EAR2[i], .0098) for i in (0, 3, 4)]), .0030)
ears2 = (add([hull2((x, z, .0078), (x + dx, z + dz, .0100)) for (x, z), (dx, dz) in zip(EAR2, ((-.012, 0), (0, -.012), (0, -.012), (.012, 0), (-.006, .012)))], [d ^ off(EDGE, -.0004) for d in dip])) - off(face2, -.0010)
c2 = pan(face2, WALLY, TOP + .0022, splate(poly(max((CS([p]) for p in off(face2, -.0085).to_polygons()), key=lambda c: c.area())), TOP - .004, TOP + .0034, 'xz', .0014), *[disk(*CAMC[b], .0575, TOP - .004, TOP + .0056) for b in (1, -1)], keep=60000)
c2 -= U([fy([(0, .4), (.0530, .4), (.0530, TOP + .0030), (0, TOP + .0030)], *CAMC[b], 72) for b in (1, -1)])
c2 += ext(ears2, .4343, .4371) + ext((off(face2, .0014) - off(face2, -.0010)) - add([circ(x, z, .0082, 28) for x, z in EAR2]), WALLY, WALLY + .0026)
c2 -= U(slot(), TIP_, [cy(x, z, .42, .45, .0034, 18) for x, z in EAR2])
eng_ = lambda cs: C_.in_f(cs).mirror((1, 0))
OPEN = U(ext(eng_(off(C_.RAISED, .0027)), .42, .52), ext(eng_(off(C_.LIP, .0016)), .4297, C_.LIP_Z + .0006), ext(eng_(CS.circle(.0160, 48).translate([float(q) for q in C_.H3])), .4297, .52))          # both covers end at the mounting bracket: they lie on its low rim and stop at the step to its face
whole = lambda m: max(m.decompose(), key=lambda c: c.volume())
c2 = whole(c2 - OPEN)
L('timing_cover_2', 'Upper timing cover', 'timing', [(c2.simplify(3e-5).refine_to_length(.012), 'plastic'), (ext(face2 - off(face2, -.0022), WALLY - .0010, WALLY) - slot() - OPEN, 'rubber')], ENG, out=(0, .2500, 0), book='timing/cover_2', src='der', fn='Keeps dirt and water off the belt and the camshaft pulleys.',
  note='Follows the outline and the five screws that Toyota draws on the rear cover, and the two round bulges and dips of RM1088E 14-8. The space between it and the lower cover is filled by the engine mounting bracket, and its edge there follows that casting. Depth and wall are by eye.')
L('timing_cover_2_bolt', 'Upper cover bolt', 'timing', [(screwbolt(.006, .0120, threaded=.0105, n=12), 'dark_steel')], [to_front(x, z, .4371) for x, z in EAR2], out=.2900, thread=(.006, .001, .0090), book='timing/cover_2_bolt', src='est', fn='Five hold the upper cover.', note='The count is from the 3.3 liter engine, 8.5 N·m from the 3.0 liter one. Size by eye.')
OUT1 = [(.0495 * math.cos(a), .0495 * math.sin(a)) for a in np.radians(np.linspace(140, 372, 40))] + [(.0797, .0470), (.1109, .0673), (.1089, .0920), (.1226, .1195), (.1095, .1300), (.0560, .1300), (.0200, .1240), (-.0480, .1240), (-.0540, .1100), (-.0532, .0924), (-.0400, .0646), (-.0372, .0525)]
face1 = soft(smooth(OUT1), .0030)
EAR1 = [COVER1[0], COVER1[2]]
ears1 = add([hull2((x, z, .0076), (x * .80, z * .80, .0090)) for x, z in EAR1]) - off(face1, -.0010)
TC = xf(TENS_O, z=TENS_U, x=np.cross((0, 1, 0), TENS_U))
c1 = pan(face1, .4303, TOP + .0022, disk(0, 0, .0345, TOP - .004, TOP + .0027), keep=4500) + ext(off(face1, .0012) - off(face1, -.0010), .4303, .4328) + ext(ears1, .4303, .4333) + U([cy(x, z, .42155, .4333, .0070, 28) for x, z in EAR1])
c1 += U([box((r * math.sin(q), TOP + .0023, r * math.cos(q)), (.0008, .0010, .0060 if i % 2 == 0 else .0036), rot('y', math.degrees(q))) for r in (.0375,) for i, q in enumerate(np.radians([-15, -10, -5, 0, 5, 10, 15]))])
c1 -= U(cy(0, 0, .4, .5, .0300, 72), box((-.0450, .4250, -.0205), (.0220, .0300, .0240)),       # hole for the crank, room for its sensor
         [cy(x, z, .42, .44, .0034, 18) for x, z in EAR1], put(cyl((0, 0, .05), (0, 0, .11), .0172, n=40), TC), ext(CS.square([.30, .05]).translate([-.15, .1190]), .42, TOP - .0001), slot())
c1 = whole(c1 - OPEN)
L('timing_cover_1', 'Lower timing cover', 'timing', [(c1.simplify(3e-5).refine_to_length(.012), 'plastic')], ENG, out=(0, .2500, 0), book='timing/cover_1', src='der', fn='Shallow pan round the crankshaft. Its scale shows the ignition timing.', note='Its edge follows the wall round the belt on the oil pump, traced from RM1088E 14-23. Depth, bolt count and the scale are by eye.')
L('timing_cover_1_bolt', 'Lower cover bolt', 'timing', [(screwbolt(.006, .0200, threaded=.0120, n=12), 'dark_steel')], [to_front(x, z, .4333) for x, z in EAR1], out=.2900, thread=(.006, .001, .0085), book='timing/cover_1', src='est', fn='Holds the lower cover to the oil pump.', note='8.5 N·m is Toyota’s. The count is not in the book; two are shown.')
bx, bz = COVER1[1]
an = math.degrees(math.atan2(bz, bx))
bp = add(CS([[(r * math.cos(math.radians(q)), r * math.sin(math.radians(q))) for r, qs in ((.0462, np.linspace(an - 16, an + 24, 14)), (.0436, np.linspace(an + 24, an - 16, 14))) for q in qs]]), circ(bx, bz, .0070, 32), hull2((bx, bz, .0021), (-.0317, -.0317, .0021)))
L('belt_plate', 'Belt plate', 'timing', [((ext(soft(bp, .0012), .42155, .4230) - cy(bx, bz, .42, .43, .0033, 18)) + ext(CS([[(r * math.cos(math.radians(q)), r * math.sin(math.radians(q))) for r, qs in ((.0462, np.linspace(an - 14, an + 22, 14)), (.0447, np.linspace(an + 22, an - 14, 14))) for q in qs]]), .4218, .4275), 'steel')], ENG, out=(0, .0300, 0), src='est',
  fn='Thin curved plate beside the crankshaft sprocket. It keeps the belt from leaving the sprocket.', note='The book only says that it is thin, curved and held by one bolt. Shape and place by eye.')
L('belt_plate_bolt', 'Belt plate bolt', 'timing', [(screwbolt(.006, .0095, threaded=.0085, h=.0040, n=12), 'dark_steel')], to_front(bx, bz, .4230), out=.0600, thread=(.006, .001, .0080), src='est', fn='Holds the belt plate.', note='8 N·m is Toyota’s. Size by eye.')

# ---- crankshaft pulley, from the section on EG-53 ----
yy = lambda px: .4614 + (1131 - px) * .346e-3
# The two belt tracks: radius over the ribs, middle along the shaft, number of grooves. The brackets take them from here.
TRACKS = dict(wide=(.07475, .4997, 6), narrow=(.06715, .4785, 4))
(RW, YW, NW), (RN, YN, NN) = TRACKS['wide'], TRACKS['narrow']
vee = lambda r, mid, n: [q for i in range(n) for q in ((r, mid + (i - n / 2) * .00356 + .0004), (r - .0023, mid + (i - n / 2 + .5) * .00356))] + [(r, mid + n / 2 * .00356 - .0004)]
Y0, Y1 = yy(1108), yy(978)
rim = fy([(.0597, Y0), (.0708, Y0), (.0708, Y0 + .0022), (RN, YN - .0074)] + vee(RN, YN, NN) + [(RN, YN + .0074), (.0782, YN + .0080), (.0784, YN + .0084), (.0784, YW - .0112)] + vee(RW, YW, NW) + [(.0784, YW + .0112), (.0784, Y1 - .0004), (.0780, Y1), (.0597, Y1)], n=120) - box((0, Y0, .0710), (.0016, .0050, .0050))
rub = fy([(.0567, Y0 + .0003), (.0597, Y0 + .0003), (.0597, Y1 - .0003), (.0567, Y1 - .0003)], n=120)      # vulcanized to rim and sleeve: the rings share their faces
slv = fy([(.0542, Y0), (.0567, Y0), (.0567, Y1), (.0542, Y1)], n=120)
hub = fy([(.0186, .4614), (.0239, .4614), (.0239, .4700), (.0258, .4712), (.0258, .4760), (.0275, .4803), (.0460, .4803), (.0486, .4790), (.0500, Y0), (.0542, Y0), (.0542, Y1), (.0500, Y1), (.0480, .4900), (.0466, .4882), (.0285, .4882), (.0252, .4923), (.0186, .4923)], n=120)
hub += U([cy(.0332 * math.cos(a), .0332 * math.sin(a), .4803, .4915, .0092, 32) for a in (np.pi / 2, -np.pi / 2)])
hub -= U([put(tapped(.008, .0200, n=12), xf((.0332 * math.cos(a), .4915, .0332 * math.sin(a)), z=(0, 1, 0))) for a in (np.pi / 2, -np.pi / 2)], [cy(.0375 * math.cos(a), .0375 * math.sin(a), .46, .50, .0052, 24) for a in np.radians((22, 68, 112, 158, 202, 248, 292, 338)) if abs(math.cos(a)) > .5])
lin = fy([(.01506, .4614), (.0186, .4614), (.0186, .4923), (.0156, .4923), (.01506, .4917)], n=120) - box((0, .4760, .0156), (.0050, .06, .0062))
L('crank_pulley', 'Crankshaft pulley', 'timing', [(rim, 'iron'), (rub, 'rubber'), (slv, 'steel'), (hub - box((0, .4760, .0156), (.0050, .06, .0062)), 'alu_rough'), (lin, 'machined')], ENG, out=(0, .3100, 0), src='der', fn='Drives the accessory belts. The rubber ring between hub and rim soaks up the crankshaft’s vibration.',
  note='Aluminum hub, steel sleeve, rubber ring and iron rim with six grooves in front and four behind follow Toyota’s section (NCF209E EG-53). No size is printed: it is scaled by the ribs, which stand 3.56 mm apart, and is good to about 1 mm. Over the ribs the wide track is 149.5 mm and the narrow one 134.3. The holes in the web are by eye.')
cb = screwbolt(.014, .0520, .002, .0300, head='hex', af=.022, h=.0120, n=24).translate([0, 0, .0040]) + turn([(0, 0), (.0210, 0), (.0215, .0005), (.0215, .0036), (.0204, .0050), (0, .0050)], n=64)      # the flange reaches past the steel sleeve onto the hub, 5 mm of seat all round
L('crank_pulley_bolt', 'Crankshaft pulley bolt', 'timing', [(cb, 'dark_steel')], to_front(0, 0, .4923), out=.3650, thread=(.014, .002, .0300), src='est', fn='Clamps pulley, belt guide and sprocket to the crankshaft.', note='215 N·m is Toyota’s. Thread, flange and size by eye, to suit the hole in the crankshaft and the hub of the pulley.')
L('tensioner_bolt', 'Tensioner bolt', 'timing', [(screwbolt(.008, .0270, threaded=.0165, n=14), 'dark_steel')], to_front(*TENS_B[0], .4280), out=.0800, thread=(.008, .00125, .0150), src='est', fn='Holds the tensioner to the oil pump.', note='Two bolts at 27 N·m are Toyota’s. Size by eye.')
L('tensioner_bolt_long', 'Tensioner bolt, long', 'timing', [(screwbolt(.008, .0440, threaded=.0200, n=14), 'dark_steel')], to_front(*TENS_B[1], .4280), out=.0800, thread=(.008, .00125, .0150), book='timing/tensioner_bolt', src='est', fn='Goes through the oil pump into the block and holds the tensioner with it.', note='The hole in the pump and the one behind it in the block are traced. 27 N·m is Toyota’s. Size by eye.')

# ---- tensioner. z along the rod, x toward the upper eye, y forward ----
TF = sit(TC[:3, 3], R=TC[:3, :3])
EYE = [np.linalg.inv(TC) @ np.array([x, .4160, z, 1.]) for x, z in TENS_B]
YE = EYE[0][1]
PIN_B, PIN_R = .0805, .0899                                    # the hole for the 1.5 mm pin in the body, and the one in the rod with the tensioner at work: pressed in by 9.4 mm they stand in line
tube = scyl((0, 0, 0), (0, 0, .1000), .01565, e=.0030)


def mouth(r=.01565, c=.0005, n=96):
    """All that is left of the body when its mouth has been cut: at a slant, highest on the side of the upper eye, the outer edge broken."""
    a = np.linspace(0, 2 * np.pi, n + 1)[:-1]
    x, y, h = np.cos(a), np.sin(a), lambda q: np.interp(q, [.0007, .0109], [.0852, .0918])
    ring = lambda k, z: np.column_stack([k * x, k * y, z])
    v = np.vstack([ring(.04, np.full(n, -.01)), ring(.04, h((r - c) * x) - .04 + r - c), ring(r - c, h((r - c) * x)), [(0, 0, -.01), (0, 0, .12)]])
    f, i, j = [], np.arange(n), np.roll(np.arange(n), -1)
    for k in (0, n):
        f += [np.column_stack([i + k, j + k, j + k + n]), np.column_stack([i + k, j + k + n, i + k + n])]
    f += [np.column_stack([j, i, np.full(n, 3 * n)]), np.column_stack([i + 2 * n, j + 2 * n, np.full(n, 3 * n + 1)])]
    return m3.Manifold(m3.Mesh64(v, np.vstack(f).astype(np.uint64))) ^ ext(outline([(-.05, -.02), (.05, -.02), (.05, .0918), (.0109, .0918), (.0007, .0852), (-.05, .0852)]), -.05, .05, 'xz')


f = join([tube] + [scyl((p[0], YE - .002, p[2]), (p[0], YE + .0120, p[2]), .0089, e=.0010) for p in EYE] + [splate([(p[0], p[2] - .0080), (p[0], p[2] + .0080), (0, p[2] + .0120), (0, p[2] - .0120)], YE - .002, YE + .0110, 'xz', .002) for p in EYE], k=.0050)
tb = e.thin(cast(f, h=.0014, tol=.00018), 3600).trim_by_plane([0, 1, 0], YE + .00003) ^ mouth()
BORE_ = [(0, .00345), (.0061, .00345), (.0061, .00435), (.0090, .00435), (.0090, .0219), (.0129, .0221), (.0129, .0761), (.01345, .0761), (.01345, .0777), (.0129, .0777), (.0129, .0837), (.0142, .0851), (.0142, .10), (0, .10)]
tb -= U(turn(BORE_, n=72), [cyl((p[0], YE - .01, p[2]), (p[0], YE + .03, p[2]), .0043, n=28) for p in EYE], [cyl((p[0], YE + .0120, p[2]), (p[0], YE + .03, p[2]), .0092, n=36) for p in EYE], cyl((0, .010, PIN_B), (0, .03, PIN_B), .0009, n=20), cyl((0, .0150, PIN_B), (0, .0165, PIN_B), .0009, .0024, n=20))
a, c = split(tb, U(turn([(0, .0030), (.0065, .0030), (.0065, .0040), (.0094, .0040), (.0094, .0216), (.0133, .0218), (.0133, .0757), (.0139, .0757), (.0139, .0781), (.0133, .0781), (.0133, .0834), (.0146, .0848), (.0146, .10), (0, .10)], n=72), [cyl((p[0], YE - .01, p[2]), (p[0], YE + .0004, p[2]), .012, n=36) + cyl((p[0], YE + .0116, p[2]), (p[0], YE + .03, p[2]), .0092, n=36) for p in EYE]))
TA = lambda s: TF @ xf((0, 0, s))
EG57 = 'Scaled from Toyota’s section (NCF209E EG-57), good to about 0.5 mm. '
L('tens_body', 'Tensioner body', 'tensioner', [(U([q for q in m.decompose() if q.volume() > 1e-12]), t) for m, t in ((c, 'alu_rough'), (a, 'machined'))], TF, out=0., src='der', fn='Oil-filled cylinder with two eyes.', note='Section, bores, the slanted mouth and the two eyes are Toyota’s drawing (NCF209E EG-57), scaled on the distance between the eyes on the oil pump. The hole for the pin faces the belt end, the way the two bolts go in (RM917E 14-28, A36238); its height, 11 mm below the highest point of the mouth, is estimated from that slanted view and good to about 2 mm. Depth of the eyes by eye.')
sleeve = turn([(0, .00347), (.0060, .00347), (.0060, .00437), (.0083, .00437), (.00895, .0050), (.00895, .0441), (.0074, .0441), (.0074, .0070), (.0064, .0060), (0, .0060)], n=64)
L('tens_sleeve', 'Tensioner sleeve', 'tensioner', [(sleeve, 'steel')], TF, out=.0950, fits='tens_body', src='der', fn='Steel cup pressed into the bottom of the body. The plunger slides in it, and the oil under the plunger holds the rod.', note=EG57 + 'Toyota draws it as a part of its own, with a low plug under its floor.')
L('tens_plunger_spring', 'Plunger spring', 'tensioner', [(spring_wire((.0064, .0049), .0005, .0061, .0259, 7, dead=.75, n=8, seg=22), 'machined')], TF, out=.1370, fits='tens_plunger tens_sleeve', src='der', fn='Holds the plunger against the rod.', note=EG57 + 'About six turns of 1 mm wire that narrow toward the plunger, as drawn there.')
L('tens_ball', 'Check ball', 'tensioner', [(ball((0, 0, .0240), .00195, 28), 'chrome')], TF, out=.1440, fits='tens_plunger', src='der', fn='Lets oil through to the spring side and stops it from flowing back.', note=EG57)
pl_ = turn([(.0017, .02498), (.0022, .02412), (.0022, .0236), (.0034, .0236), (.0034, .0219), (.0022, .0219), (.0022, .0215), (.0040, .0215), (.0040, .0256), (.0043, .0260), (.0070, .0260), (.00735, .0264), (.00735, .0364), (.0070, .0369), (.0055, .0369), (.0055, .0348), (.0042, .0336), (.0042, .03125), (.0036, .03125), (.0036, .03098), (.0021, .02938), (.0021, .0281), (.0017, .0281)], n=48)
L('tens_plunger', 'Plunger', 'tensioner', [(pl_, 'steel')], TF, out=.1520, fits='tens_rod tens_ball tens_plunger_spring', src='der', fn='Small piston between the spring and the rod. The ball closes the hole in its middle.', note=EG57 + 'Toyota makes it of a few thin parts set into each other; here it is one piece, and the cage of the ball is left open so that the ball can be taken out.')
L('tens_return_spring', 'Return spring', 'tensioner', [(spring_wire(.0102, .00085, .0222, .0578, 10.5, dead=.75, n=9, seg=24), 'machined')], TF, out=.1710, src='der', fn='Pushes the rod out against the arm.', note=EG57 + 'Ten turns, 3.6 mm apart, of 1.7 mm wire, as drawn there.')
rod_ = turn([(0, .0294), (.0021, .0294), (.0035, .0309), (.0035, .0580), (.0126, .0580), (.0126, .0615), (.0035, .0617), (.0035, .0949), (.0029, .0955), (0, .0955)], n=48) - U(cyl((0, -.01, PIN_R), (0, .01, PIN_R), .0009, n=20), [cyl((0, s * .0029, PIN_R), (0, s * .0040, PIN_R), .0009, .0020, n=20) for s in (1, -1)], [cyl((.0085 * math.cos(a), .0085 * math.sin(a), .05), (.0085 * math.cos(a), .0085 * math.sin(a), .07), .0014, n=12) for a in np.arange(4) * np.pi / 2])
L('tens_rod', 'Tensioner push rod', 'tensioner', [(rod_, 'steel')], TF, out=.2040, fits='tens_plunger tens_seal', src='der', fn='Pushes the arm of the No. 1 idler. A 1.5 mm pin through its small hole holds it in while the tensioner is off.', note=EG57 + 'Diameter 7 mm. The hole for the pin faces the belt end, like the one in the body (RM917E 14-28). At work the rod stands 10 mm out of the mouth and the two holes lie 9 mm apart; pressed in, they meet.')
# seal: a steel cup with a second one inside it, rubber round both with the lip and a dust lip, and a ring spring that hugs the lip
cups = turn([(.01115, .0705), (.01177, .0705), (.01177, .0739), (.0115, .0748), (.0044, .0748), (.0044, .0741), (.01115, .0741)], n=56) + turn([(.01066, .0705), (.01116, .0705), (.01116, .0742), (.0054, .0742), (.0054, .0735), (.01066, .0735)], n=56)
hug = oring(.0053, .0008, 1., 40, 12).translate([0, 0, .0719 - .0008])
gum = turn([(.0114, .0705), (.0122, .0704), (.01286, .0712), (.01286, .0748), (.0123, .0757), (.0118, .0762), (.0091, .0762), (.0091, .0754), (.0077, .0754), (.0077, .0762), (.0048, .0762), (.0044, .0771), (.0037, .0772), (.00346, .0768), (.0039, .0758), (.0042, .0748), (.0039, .0743), (.0041, .0737), (.00346, .0724), (.0037, .0714), (.0044, .0705), (.0054, .0705), (.0054, .0738), (.0060, .0744), (.0114, .0744)], n=56) - cups - hug
L('tens_seal', 'Tensioner rod seal', 'tensioner', [(gum, 'rubber'), (cups, 'steel'), (hug, 'machined')], TF, out=.2340, fits='tens_rod tens_body', src='der', fn='Rubber lip on a steel ring, with a small ring spring round the lip. It keeps the oil in and dirt out.', note=EG57 + 'The rounding of the lips is by eye.')
L('tens_snap_ring', 'Tensioner snap ring', 'tensioner', [(snapring(.0108, .0026, .0012, gap=44, ears=.0017, inner=True).rotate([0, 0, 225]).translate([0, 0, .0763]), 'steel')], TF, out=.2420, flex='tens_body', src='der', fn='Sits in a groove of the body in front of the seal and holds everything in.', note=EG57 + 'The section shows its thickness and width; the gap and the two eyes are the usual shape, by eye.')

APART = {i: 'a bearing: balls and cages run free between its two rings' for i in ('idler_1_bearing', 'idler_2_bearing')}

s = lambda p, *q, **o: step('timing', p, *q, **o)
s('crank_pulley_bolt', 'Hold the crankshaft pulley and undo its bolt.', back='Tighten the pulley bolt.', tool='Pulley holder, long bar', torque=(215, ''), care='Very tight.', src='RM917E 14-1, 14-29')
s('crank_pulley', 'Pull the crankshaft pulley off.', back='Line up the pulley with the key and slide it on.', tool='Puller', care='Pull on the hub, not on the rim.', src='RM917E 14-1, 14-29')
s(['timing_cover_1_bolt', 'timing_cover_1'], 'Take off the lower cover.', back='Check the lower cover for cracks and fit it.', tool='10 mm socket', torque=(8.5, ''), src='RM917E 14-2, 14-29', apart=True)
s(['timing_cover_2_bolt', 'timing_cover_2'], 'Undo five bolts and take off the upper cover.', back='Fit the upper cover with its five bolts.', tool='10 mm socket', torque=(8.5, ''), src='RM917E 14-2, 14-29; RM1088E 14-8', apart=True)
s('belt_guide', 'Slide the belt guide off the crankshaft.', back='Slide on the belt guide, cup side to the front.', src='RM917E 14-2, 14-29')
s(['tensioner_bolt', 'tensioner_bolt_long'], 'Turn the crankshaft clockwise until all three timing marks line up. Then undo the two bolts of the tensioner, a little at a time, and take it off.', back='Press the rod in, pin it with a 1.5 mm hex key, bolt the tensioner on, tightening both bolts in turn, and pull the pin. Turn the crankshaft two full turns and check the marks again.', tool='12 mm socket', torque=(27, ''), care='Press the rod in slowly, with no more than 9.8 kN, and keep the tensioner upright.', src='RM917E 14-2, 14-28')
s('timing_belt', 'The belt is slack now and bends easily. Lift it off the pulleys in turn: No. 1 idler, rear camshaft pulley, No. 2 idler, front camshaft pulley, water pump and crankshaft sprocket.', back='Set all marks. Lay the belt on, arrow to the front and its lines on the marks: crankshaft sprocket, water pump, front camshaft pulley, No. 2 idler, rear camshaft pulley, No. 1 idler.', care='Keep the belt clean and dry and do not bend it sharply.', src='RM917E 14-2, 14-27, 14-28')
s('idler_1_pivot', 'Undo the bolt of the tensioner arm.', back='Tighten the bolt of the arm and check that the arm swings freely.', tool='10 mm hex key', torque=(34, ''), src='RM917E 14-3, 14-26')
s(['idler_1_bolt', 'timing_idler_1', 'idler_1_bearing', 'idler_1_arm', 'idler_1_washer'], 'Take off the No. 1 idler with its washer. Opened up, it holds a roller, a bearing, a bolt and the arm.', back='Fit the washer and the idler and check that the roller spins smoothly.', care='Toyota replaces the idler whole; the inside is shown for learning.', src='RM917E 14-3, 14-26', apart=True)
s(['idler_2_bolt', 'timing_idler_2', 'idler_2_bearing'], 'Unscrew the No. 2 idler.', back='Fit the No. 2 idler and check that the roller spins smoothly.', tool='10 mm hex key', torque=(43, ''), src='RM917E 14-3, 14-26', apart=True)
s('cam_pulley_bolt', 'Hold each camshaft pulley and undo its bolt.', back='Tighten the pulley bolts.', tool='Pulley holder', torque=(125, ''), src='RM917E 14-3, 14-26')
s(['cam_pulley_rh', 'cam_pulley_lh'], 'Pull off the camshaft pulleys. Keep right and left apart.', back='Fit the rear pulley with its flange to the front and the front pulley with its flange to the rear, slots over the pins.', src='RM917E 14-3, 14-26')
s(['timing_cover_3_bolt', 'timing_cover_3'], 'Undo six bolts and take off the rear cover.', back='Fit the rear cover with its gasket strips.', tool='10 mm socket', torque=(8.5, ''), src='RM917E 14-3, 14-25; RM1088E 14-10', apart=True)
s(['idler_bracket_bolt', 'idler_bracket'], 'Undo two bolts and take off the idler bracket.', back='Fit the idler bracket.', tool='12 mm socket', torque=(28, ''), src='RM917E 14-3, 14-24', apart=True)
s('belt_plate_bolt', 'Undo the bolt of the belt plate.', back='Tighten the bolt of the belt plate.', tool='10 mm socket', torque=(8, ''), src='RM917E 14-3, 14-24')
s('crank_sprocket', 'Pull the crankshaft sprocket.', back='Line up the key and slide the sprocket on, sensor wheel toward the engine.', tool='Puller', care='Do not scratch the teeth of the sensor wheel.', src='RM917E 14-4, 14-24')
s('belt_plate', 'Take off the belt plate.', back='Set the belt plate in place.', src='RM917E 14-3, 14-24')

t = lambda p, *q, **o: step('tensioner', p, *q, **o)
look = 'Not a workshop step: the tensioner is sealed and Toyota replaces it whole.'
t('tens_snap_ring', 'Squeeze the snap ring in the mouth of the body and take it out.', back='Set the snap ring in its groove.', tool='Snap ring pliers', care=look, src='NCF209E EG-57')
t('tens_seal', 'Pull the seal off the rod.', back='Slide a new seal over the rod and press it in as far as the groove.', src='NCF209E EG-57')
t('tens_rod', 'Draw out the push rod.', back='Push the rod in until it meets the plunger.', src='NCF209E EG-57')
t('tens_return_spring', 'Lift out the return spring.', back='Set in the return spring.', src='NCF209E EG-57')
t('tens_plunger', 'Slide the plunger out of its sleeve.', back='Slide in the plunger.', src='NCF209E EG-57')
t(['tens_ball', 'tens_plunger_spring'], 'The check ball and the plunger spring follow.', back='Drop in the plunger spring and the check ball.', src='NCF209E EG-57', apart=True)
t('tens_sleeve', 'Draw the sleeve out of the bottom of the body.', back='Press the sleeve into the bottom of the body.', src='NCF209E EG-57')
t('tens_body', 'That leaves the body.', back='Start with the clean body.', src='NCF209E EG-57')


def turned_(m, x, z, dy=.0006, dr=.0004):
    """The room a part takes when it turns: rings, slice by slice. m has its axis on z."""
    out, n = [], int(.09 / dr)
    for y in np.arange(m.bounding_box()[2] + 1e-5, m.bounding_box()[5], dy):
        ps = [np.asarray(p) for p in m.slice(float(y)).to_polygons()]
        if not ps:
            continue
        a, b = np.vstack(ps), np.vstack([np.roll(p, -1, 0) for p in ps])
        e_ = b - a
        t = np.clip(-(a * e_).sum(1) / np.maximum((e_ ** 2).sum(1), 1e-18), 0, 1)[:, None]
        lo, hi = np.linalg.norm(a + t * e_, axis=1), np.maximum(np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1))
        r = (np.arange(n) + .5) * dr
        full = ((lo[None] < r[:, None] + dr / 2) & (hi[None] > r[:, None] - dr / 2)).any(1)      # an edge passes this ring
        up = ((a[None, :, 1] > 0) != (b[None, :, 1] > 0)) & (a[None, :, 0] - a[None, :, 1] * e_[None, :, 0] / np.where(e_[:, 1] == 0, 1, e_[:, 1])[None] > r[:, None])
        full |= up.sum(1) % 2 == 1                               # or it lies in solid metal
        k = np.flatnonzero(np.diff(np.r_[0, full.astype(int), 0]))
        out += [fy([(i * dr, y), (j * dr, y), (j * dr, y + dy), (i * dr, y + dy)], x, z, 72) for i, j in zip(k[::2], k[1::2])]
    return U(out)


mesh_up(__name__)


def moves():
    """Does the timing drive do its work? The belt sits in the teeth, everything that turns stays clear of what stands still, and the tensioner can follow a belt that stretches. Returns what is wrong."""
    import crank, oil_pump, cams
    bad, one, back = [], lambda i: U([m for m, _ in kit.geo_of(i)]), np.linalg.inv(ENG)
    here = lambda i: U([put(one(i), back @ T) for T in kit.PIECE[i]['at']])
    if abs(RCAM / RCR - 2) > 1e-9:
        bad.append('the camshafts do not turn at half the speed of the crankshaft')
    belt = band.trim_by_plane([0, 1, 0], BY0 + .010).trim_by_plane([0, -1, 0], -BY0 - .013)      # a slice is enough for the teeth
    for i, (x, z) in (('crank_sprocket', (0, 0)), ('cam_pulley_rh', CAMC[1]), ('cam_pulley_lh', CAMC[-1])):
        m, r = here(i), (RCR if i[1] == 'r' else RCAM)
        if (v := (belt ^ m).volume() * 1e9) > 6:
            bad.append(f'the belt bites {v:.1f} mm3 into {i}')
        if (belt ^ cy(x, z, 0, .6, r - .0014, 96)).volume() < 1e-8:
            bad.append(f'no belt tooth reaches between the teeth of {i}')
    # everything that turns, swept once round, against all that stands still
    still = {i: here(i) for i in ('timing_cover_1', 'timing_cover_2', 'timing_cover_3', 'idler_bracket', 'idler_bracket_bolt', 'belt_plate', 'belt_plate_bolt', 'timing_cover_3_bolt', 'timing_cover_2_bolt', 'timing_cover_1_bolt', 'oil_pump_body', 'crank_sensor')}
    still['tensioner'] = put(one('tens_body'), back @ TF)
    spin = {i: (here(i), c) for i, c in (('crank_sprocket', (0, 0)), ('belt_guide', (0, 0)), ('crank_pulley', (0, 0)), ('crank_pulley_bolt', (0, 0)), ('cam_pulley_rh', CAMC[1]), ('cam_pulley_lh', CAMC[-1]), ('timing_idler_1', ID1[:2]), ('timing_idler_2', ID2[:2]))}
    for i, (m, (x, z)) in spin.items():
        m = m.translate([-x, 0, -z]).transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)).scale([-1, 1, 1])
        sweep = turned_(m, x, z)
        bad += [f'only {g * 1000:.2f} mm of air between {i}, turning, and {k}' for k, q in still.items() if (g := sweep.min_gap(q, .01)) < {('crank_sprocket', 'crank_sensor'): .0003, ('crank_sprocket', 'oil_pump_body'): .0004}.get((i, k), .0007)]
    bad += [f'only {g * 1000:.2f} mm of air between the belt and {k}' for k, q in still.items() if (g := band.min_gap(q, .01)) < .0015]
    # the arm follows the rod
    arm, rod = here('idler_1_arm'), put(one('tens_rod'), back @ TF)
    if arm.min_gap(rod, .01) > .0002 or (arm ^ rod).volume() > 2e-9:
        bad.append(f'the rod of the tensioner does not rest on the arm: {arm.min_gap(rod, .01) * 1000:.2f} mm apart')
    turned = lambda a: arm.translate([-xp, 0, -zp]).transform(np.column_stack([rot('y', a), [0, 0, 0]])).translate([xp, 0, zp])
    way = np.sign((turned(1).bounding_box()[0] - arm.bounding_box()[0]) * TENS_U[0]) or 1
    for a in (2, 4):                                          # out by about 2 and 4 degrees: a belt grown longer
        bad += [f'the arm, {a} degrees further out, runs into {k}' for k, q in still.items() if (turned(way * a) ^ q).volume() > 1e-9]
    case = [one(i) for i in ('tens_body', 'tens_sleeve', 'tens_seal', 'tens_snap_ring')]
    if (one('tens_rod').translate([0, 0, .0080]) ^ U(case)).volume() > 3e-9:
        bad.append('the rod of the tensioner cannot come out by 8 mm')
    # pressed in until the holes meet, and pinned: a 1.5 mm key goes through both from the belt end, past belt, roller and arm
    down = one('tens_rod').translate([0, 0, PIN_B - PIN_R])
    if (down ^ U(case)).volume() > 3e-9:
        bad.append('the rod of the tensioner cannot be pressed in as far as its pin')
    if (cyl((0, -.0060, PIN_B), (0, .0400, PIN_B), .00075, n=16) ^ (down + case[0])).volume() > 1e-12:
        bad.append('the pin does not pass through the body and the rod of the tensioner')
    key = put(cyl((0, .0160, PIN_B), (0, .0900, PIN_B), .0015, n=16), back @ TF)
    bad += [f'the pin of the tensioner cannot be pulled out past {k}' for k, q in (('the belt', band), *((i, here(i)) for i in ('timing_idler_1', 'idler_1_arm', 'idler_1_pivot', 'tensioner_bolt', 'crank_sprocket'))) if (key ^ q).volume() > 1e-12]
    # all marks in one line: mark of a pulley, tooth, mark of the cover
    for i, (x, z), r in (('cam_pulley_rh', CAMC[1], RCAM), ('cam_pulley_lh', CAMC[-1], RCAM), ('crank_sprocket', (0, 0), RCR)):
        n = round(2 * math.pi * r / PITCH)
        a0, k = e.teeth_on((x, z, r), SPOTS)
        if (g := abs(((math.pi / 2 - a0) / k) % 1 - .5) * 360 / n) > .2:
            bad.append(f'the tooth of {i} stands {g:.2f} degrees beside its mark')
    return bad
