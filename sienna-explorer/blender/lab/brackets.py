"""Belts, brackets and mounts on the belt end of the engine. Everything is placed by what it joins: the studs and holes of the block and the rear head, and the ears of the alternator, the pump and the compressor.

Drawn in the frame F: the crankshaft is the origin, x points to the front of the van, y up, z along the crank toward the belts, so F is what Toyota's front views show, less the lean of the engine.
No size of these pieces is printed. Outlines come from Toyota's pictures in RM915E (14-141, 14-151, 14-155, 14-156, 14-168, 17-12 to 17-19) where a piece is drawn square on, and are by eye where it is not; every note says which."""
from acc_tools import *
import alternator as AL, compressor as CO, ps_pump as PS, timing as TI
import casting_rh as C_

F = xf((-.107, -.067, .470), R=FY)
Fi = np.linalg.inv(F)
a = 'brackets'
asm(a, 'Belts, brackets and mounts', 'What drives the alternator, the compressor and the steering pump, what holds them to the engine, and what holds the engine to the van.', note='No size of these pieces is published. Where Toyota draws a piece square on, its outline is measured on that picture, scaled by the crankshaft pulley, and is good to about 3 mm. The rest is by eye, and each note says so. The pages are for the Camry with this engine; that the Sienna uses the same mounts is not proven.')
at = lambda p, z=(0, 0, 1), x=None: F @ xf(p, z=z, x=x)          # x turns a bolt so that its thread meets the thread it goes into
mv = lambda dx=0., dy=0., dz=0.: F[:3, :3] @ V(dx, dy, dz)
into = lambda T, p: (Fi @ T @ np.append(np.asarray(p, float), 1.))[:3]          # a point of another unit, in F
Z = lambda p, a_, b, r, n=28: cyl((p[0], p[1], a_), (p[0], p[1], b), r, n=n)
SZ = lambda p, a_, b, r, e=.0010: scyl((p[0], p[1], a_), (p[0], p[1], b), r, None, e)
X = lambda y, z, a_, b, r, n=28: cyl((a_, y, z), (b, y, z), r, n=n)
SX = lambda y, z, a_, b, r, e=.0010: scyl((a_, y, z), (b, y, z), r, None, e)
turned = rot('z', -LEAN)[:2, :2]
A62 = lambda *q: [turned @ V((x - 375.6) * .311, (996.65 - y) * .311) / 1000 for x, y in q]                          # dots of the front view in RM915E 14-141 with the alternator, turned back by the lean
RY = 'RM915E 14-'
EYE = 'By eye; '

# ---- what is already there ----
S1, S2, S3 = V(.1226, .1477), V(.1487, .1329), V(.1233, .0877)   # M10 studs of the block
M8S = V(.0955, .1447), V(-.0316, .1366)                          # its long M8 studs
FACE = .399                                                      # front face of the block
PA, LB = into(AL.A, (*AL.LUG[0], 0))[:2], into(AL.A, (*AL.LUG[1], 0))[:2]       # pivot and lock bolt of the alternator
ALT = into(AL.A, (0, 0, 0))[:2]
D = ALT * (1 - 1 / AL.FAR)                                        # how far the alternator stands beyond the place that the front view gives with the scale of the block's holes
far = lambda q, x0, x1: [p + D * float(np.clip((p[0] - x0) / (x1 - x0), 0, 1)) for p in q]          # an outline read there: it stays at the studs of the block (x0) and goes along with the alternator from x1 on
PUMP, PP, PL = into(PS.S, (0, 0, 0))[:2], into(PS.S, (*PS.SLOT, 0))[:2], into(PS.S, (*PS.LOCK, 0))[:2]       # pump: shaft, pivot bolt, lock bolt
COMP = into(CO.S, (0, 0, 0))[:2]
EAR = {k: (*into(CO.S, (0, y, z))[1:], into(CO.S, (x0 + .0005, 0, 0))[0], into(CO.S, (x1 - .0005, 0, 0))[0]) for k, (y, z, x0, x1) in CO.EARS.items()}       # y, z and both faces of each ear of the compressor, which are cut half a millimeter in from the ends of the raw ear
(RW, WIDE, NW), (RN, SMALL, NN) = TI.TRACKS['wide'], TI.TRACKS['narrow']          # tracks of the two belts on the crank pulley: radius over the ribs, middle along the shaft, number of grooves

# ---- belts ----


def loop(circles, step_=4.):
    """Line of a belt round pulleys given in order against the clock: points, outward normals, length."""
    n = len(circles)
    c = [np.array(q, float) for q in circles]
    d = [c[(i + 1) % n] - c[i] for i in range(n)]
    lead = [math.atan2(v[1], v[0]) - math.pi / 2 + math.asin(-v[2] / math.hypot(v[0], v[1])) for v in d]
    P, N, L_ = [], [], 0.
    for i in range(n):
        span = (lead[i] - lead[i - 1]) % (2 * math.pi)
        t = lead[i - 1] + np.linspace(0, span, max(2, int(math.degrees(span) / step_)))
        w = np.column_stack([np.cos(t), np.sin(t)])
        P.append(c[i][:2] + c[i][2] * w)
        N.append(w)
        L_ += c[i][2] * span + math.sqrt(d[i][0] ** 2 + d[i][1] ** 2 - d[i][2] ** 2)
    return np.vstack(P), np.vstack(N), L_


def ribbed(circles, z, n, p=.00356):
    """Ribbed belt, n ribs inside. The circles are the crests of the pulleys; the belt rides on the flanks, a hair above them."""
    P, N, _ = loop(circles)
    w = n * p / 2
    ribs = [q for i in range(n) for q in ((-w + i * p + .0004, .0004), (-w + (i + .5) * p - .00035, -.0016), (-w + (i + .5) * p + .00035, -.0016), (-w + (i + 1) * p - .0004, .0004))]
    prof = ribs + [(w - .0003, .0010), (w - .0003, .0024), (w - .0009, .0028), (-w + .0009, .0028), (-w + .0003, .0024), (-w + .0003, .0010)]
    k = len(prof)
    v = np.array([(*(q + m * h), z + s) for q, m in zip(P, N) for s, h in prof])
    f = []
    for i in range(len(P)):
        for j in range(k):
            q0, q1, q2, q3 = i * k + j, i * k + (j + 1) % k, (i + 1) % len(P) * k + j, (i + 1) % len(P) * k + (j + 1) % k
            f += [(q0, q1, q3), (q0, q3, q2)]
    m = solid(v, np.array(f))
    return m if m.volume() > 0 else solid(v, np.array(f)[:, ::-1])


GEN = [(0, 0, RW), (*COMP, .060325), (*ALT, .0281)]
WAY = -6.0, 8.0                                                  # how far the alternator swings about its pivot from the drawn setting, in degrees
run_ = lambda q: loop([GEN[0], GEN[1], (*(PA + rot('z', q)[:2, :2] @ (ALT - PA)), .0281)])[2] * 1000          # length of its belt then
STE = [(0, 0, RN), (*PUMP, .0525)]
PULL = 'crank_pulley alt_pulley ac_rotor'
L('br_belt_gen', 'Alternator and compressor belt', a, (ribbed(GEN, WIDE, NW), 'belt'), F, out=mv(0, 0, .30), fits=PULL, flex=PULL, src='der', fn='Runs from the crankshaft round the compressor and the alternator.', note='Six ribs, 3.56 mm apart, the standard spacing of this kind of belt. It is %.0f mm long on the line of the pulley crests, and the slot of the alternator takes %.0f to %.0f mm. The places of the pulleys are read from RM915E 14-141. Their distance from the crankshaft was made 2 percent larger than that view gives, because two listed belts ask for it: 1036 mm for the Camry, Avalon and Solara with this engine, and 949.5 mm over crankshaft and alternator alone for the 1998 to 2000 Sienna without air conditioning, which comes to %.0f mm here. These lengths come from search excerpts. The number printed on the van’s belt settles it.' % (run_(0), run_(WAY[0]), run_(WAY[1]), loop([GEN[0], GEN[2]])[2] * 1000))
L('br_belt_ps', 'Power steering belt', a, (ribbed(STE, SMALL, NN), 'belt'), F, out=mv(0, 0, .22), fits='crank_pulley ps_pulley', flex='crank_pulley ps_pulley', src='der', fn='Runs from the crankshaft to the power steering pump.', note='Four ribs, 3.56 mm apart. %.0f mm long on the line of the pulley crests; shops list 880 mm for this belt.' % (loop(STE)[2] * 1000))

# ---- alternator: bracket No. 1, the pivot, bracket No. 2 ----
B1 = .4321                                                       # where the nuts of bracket No. 1 sit
hub = scyl((*PA, .3970), (*PA, .4490), .0125, None, .0010)
nrm = lambda p, q: core.unit(V(p[1] - q[1], q[0] - p[0]))         # square to the line from p to q
KNEE = V(.1500, .1080)                                             # the lower arm goes straight down and then bends back to its stud; the oil pressure switch sits in that corner (RM915E 17-10)
arm = lambda p, q, w0, w1: [p - w0 * nrm(p, q), q - w1 * nrm(p, q), q + w1 * nrm(p, q), p + w0 * nrm(p, q)]
g = join(hub, [SZ(p, FACE - .0015, B1 + .0015, .0128) for p in (S1, S2, S3)], [splate(arm(p, q, u, w), .4040, .4240, 'xy', .0025) for p, q, u, w in ((S1, S2, .0105, .0105), (S2, KNEE, .0085, .0085), (KNEE, S3, .0085, .0090), (S2, PA, .0110, .0105))],
         [SZ(KNEE, .4040, .4240, .0085)], [splate(arm(p, q, .0026, .0026), .4010, .4275, 'xy', .0012) for p, q in ((S2, PA), (KNEE, PA), (S2, KNEE), (KNEE, S3))], splate([KNEE, S2, PA], .4100, .4165, 'xy', .0015), k=.0035)
one = faced(cast(g, .0007, .00002), 'alu_rough', [box((*p, FACE - .0100), (.03, .03, .0200)) for p in (S1, S2, S3)], [Z(p, B1, B1 + .02, .0119, 40) for p in (S1, S2, S3)], Z(PA, .4479, .46, .0135, 40), Z(PA, .38, .3980, .0135, 40), [Z(p, .38, .46, .0053) for p in (S1, S2, S3, PA)], n=30000)
L('br_gen_1', 'Alternator bracket No. 1', a, one, F, out=mv(0, .016, 0), fits='block stud_m10 alt_frame_front alt_frame_rear alt_bush', fn='Sits on three studs of the block and carries the alternator on its long pivot bolt.', book='brackets/gen_bracket_1', note=EYE + 'RM915E 14-155 shows a cast bracket with three round bosses and a thick arm, drawn at an angle, and 17-10 the lower arm with its bend. Its place follows from the three studs and the two ears of the alternator.')
m10 = hexnut(.010, h=.0098, n=20)
L('br_gen_1_nut', 'Bracket nut', a, (hexnut(.010, h=.0080, n=20), 'steel'), [at((*p, B1), x=polar(1, 180, 0)) for p in (S1, S2, S3)], out=.050, thread=(.010, .00125, .0065), fits='stud_m10 br_gen_1', book='brackets/gen_bracket_1_nut', fn='Three nuts hold bracket No. 1.', note='Torque from Toyota, RM915E 14-155. Count from the three bosses and the three studs of the block.')
P2 = .4640                                                       # front face of the alternator's front ear
# Dots of the front view on RM915E 14-141 (A62387), laid on the two holes; `up2` is upright in the car on that picture.
d2 = complex(*(PA - D - M8S[0])) / complex(108.9, 53.7)
A87 = lambda *q: far([PA - D + V((w := d2 * complex(x / 6 - 149.17, 78.83 - y / 6)).real, w.imag) for x, y in q], .100, .140)
up2 = core.unit(A87((895, 373))[0] - PA)
fold = np.array(A87((120, 730), (290, 636), (500, 535), (540, 508), (558, 470), (572, 420), (596, 375), (640, 352), (740, 350), (992, 350)))
fold = np.vstack([fold[:2], catmull([(*q, 0) for q in fold[2:8]], 6)[:, :2], fold[8:]])                      # upper edge: slope, S-curve, level part 49 mm long and 17 mm above the bolt
low2 = A87((992, 380), (1006, 440), (1003, 500), (980, 545), (940, 575), (895, 583), (820, 583), (740, 603), (590, 672), (440, 752), (350, 835), (300, 878), (245, 892), (190, 870), (160, 820))
T2, TAB2 = .0040, .0310                                          # thickness, and how far the level part stands out toward the belts
sheet = lambda q: outline(np.vstack([q, (q - T2 * np.column_stack([-(e := np.gradient(q, axis=0))[:, 1], e[:, 0]]) / np.linalg.norm(e, axis=1)[:, None])[::-1]]))
lev = np.array(A87((650, 350), (992, 350)))                      # the level part from the end of its curve on
N2 = PA + up2 * (up2 @ (fold[-1] - PA) - T2) - .0231 * V(up2[1], -up2[0])      # middle of the hole in the level part, on its lower side
two = plate(soft(outline(np.vstack([fold, low2])), .0015) - disc(.0046, M8S[0], 28) - CS.batch_hull([disc(.0054, PA, 28), disc(.0054, PA + V(.02, -.0060), 28)]), P2, P2 + T2, .0005, 2)
two += plate(sheet(fold), P2, P2 + .0095, .0005, 2) + plate(sheet(lev), P2, P2 + TAB2, .0005, 2)
z2 = P2 + T2 + .0157                                              # so the bolt of the stay and its socket clear the upper timing cover
two += M.hull_points([(x, *q) for x, e in ((.1000, .0030), (.1050, 0), (.1330, 0), (.1380, .0030)) for q in ((.1565 + e, .4675), (.1625, .4675), (.1625, .4722 - e))])          # keeps the bend as thick as the sheet there
two -= ext(outline([(.1588, .4634), (.1616, .4678), (.1700, .4678), (.1700, .4600), (.1588, .4600)]), .1050, .1330, 'yz') + ext(outline([(.1838, .4634), (.1883, .4677), (.1930, .4677), (.1930, .4600), (.1838, .4600)]), .1540, .1800, 'yz')          # bevels behind the upper edge, where the timing cover comes close
two -= cyl((*(N2 - up2 * .01), z2), (*(N2 + up2 * .01), z2), .0066, n=32)
L('br_gen_2', 'Alternator bracket No. 2', a, [(two, 'dark_steel'), (put(hexnut(.012, af=.017, h=.0136, n=24), xf((*N2, z2), z=(*-up2, 0))), 'steel')], F, out=mv(.060, -.010, .080), via=[mv(0, 0, .020), mv(.036, -.012, .022)], fits='br_mount_upper stud_m8_front alt_frame_front', book='brackets/gen_bracket_2', fn='A flat brace from the front ear of the alternator to a stud of the block. Its forked end slips behind the head of the pivot bolt, and its level tab carries the stay of the control rod.', note='Outline, folded upper edge, sheet thickness, the hole in the level part and the size of the nut under it are measured on Toyota’s front view, RM915E 14-141, good to about 2 mm, and stretched by 6 mm between the stud and the alternator, whose place follows the listed belts: the fold is level in the car, 49 mm long and 17 mm above the pivot bolt. The fork and the hole are drawn on 14-151. The nut under the fold takes the one bolt of engine mounting stay No. 2, 64 N·m, from above. That is read from the pictures, no sentence says it: 14-156 shows the bolt, head up, through the foot of the stay’s strap close beside the alternator, and this tab is the only level place with a nut that any picture shows there. The stay is not modeled here. The thread, M12, is judged from the nut’s width of 17 mm; how far the fold and its hole stand out is by eye, set so that the head of that bolt stays 3 mm clear of the upper timing cover.')
L('br_gen_2_nut', 'Bracket No. 2 nut', a, (hexnut(.008, h=.0080, n=18), 'steel'), at((*M8S[0], P2 + .0040), x=polar(1, -60, 0)), out=.110, thread=(.008, .00125, .0065), fits='stud_m8_front br_gen_2', book='brackets/gen_bracket_2_nut', fn='Holds bracket No. 2 on its stud.', note='Torque from Toyota.')
L('br_gen_washer', 'Pivot washer', a, (washer(.0054, .0125, .0030), 'steel'), at((*PA, P2 + .0040)), out=.110, fits='br_gen_2 br_gen_bolt_a', book='brackets/gen_washer', fn='Thick washer under the head of the pivot bolt.', note='Shown on RM915E 14-151. Size by eye.')
L('br_gen_bolt_a', 'Alternator pivot bolt', a, (screwbolt(.010, .0970, threaded=.0260, n=20), 'steel'), at((*PA, P2 + .0070), x=polar(1, 60, 0)), out=.190, thread=(.010, .00125, .0110), fits='alt_bush br_gen_1 br_gen_2 alt_frame_front alt_frame_rear', src='der', book='brackets/gen_bolt_a', fn='The alternator swings about it while the belt is set.', note='Torque from Toyota: 58 N·m on RM915E 14-141 and 03-19; the picture on 14-151 prints 56. Its length, 97 mm, is what the ears and the bracket call for. Thread by eye.')

# ---- adjusting bar ----
BAR, THK = B1 + .0080, .0055                                           # it lies on two of the three nuts and touches the lower ear of the alternator
L_ = lambda *q: far(A62(*[(x / 3 + 560, y / 3 + 380) for x, y in q]), .165, .235)
R_ = lambda *q: far(A62(*[(x / 2 + 880, y / 2 + 300) for x, y in q]), .165, .235)
edge = L_((380, 140), (355, 200), (325, 330), (300, 365), (240, 390), (212, 440), (210, 500)) + [V(.1155, .1010), V(.1120, .0915), V(.1125, .0840), V(.1165, .0772)] + L_((820, 895), (1300, 966)) + R_((440, 850), (835, 880), (893, 855), (915, 795), (900, 740), (868, 690), (860, 640), (880, 580), (930, 520), (820, 395), (745, 520), (605, 655), (520, 680), (420, 665)) + L_((1400, 670), (1130, 520), (690, 245), (650, 215), (560, 150), (520, 115), (465, 105))
field = L_((670, 330), (1080, 590), (1530, 800), (1600, 870), (1590, 940), (1520, 970), (620, 765), (540, 700), (415, 490))
window = L_((725, 480), (790, 510), (1165, 740), (1165, 780), (1130, 795), (1000, 790), (680, 705), (625, 650), (625, 610), (675, 500))
weldnut = lambda d, p, h, q, n: put(core.zeroed(hexnut(d, h=h, flange=False, n=n), d, p), core.in_step(xf(q, z=(0, 0, -1)), p, F))          # nut under a sheet, its thread in step
END_B, BOLT_C = R_((829, 793))[0], V(.1246, .1136)               # end bolt and small bolt
RL, now = np.linalg.norm(LB - PA), math.degrees(math.atan2(*(LB - PA)[::-1]))
SLOW, FAST = now + WAY[0], now + WAY[1]                                # ends of the slot, in degrees round the pivot; the drawn setting is `now`
swing = lambda q: PA + polar(RL, q)
slot = merge(sector(RL - .0045, RL + .0045, SLOW, FAST, 14).translate([float(x) for x in PA]), [disc(.0045, swing(q), 24) for q in (SLOW, FAST)])
u_ = core.unit(R_((915, 430))[0] - R_((530, 835))[0])            # the way the adjusting screw points
n_ = V(-u_[1], u_[0])
TAB = (R_((820, 395))[0] + R_((935, 515))[0]) / 2                # middle of the bent end
OFF, SB = .0090, .0160                                           # screw beside the lock bolt; height of the block
ON = BAR + THK + SB / 2                                          # height of the screw over the bar
head_ = LB + n_ * OFF + u_ * ((TAB - LB - n_ * OFF) @ u_ + .0020)                                            # where the screw comes out of the bent end
flat = plate(soft(fillet(outline(edge), .004), .002) - merge(slot, disc(.0054, S2, 32), disc(.0054, S3, 32), disc(.0033, BOLT_C, 20), disc(.0046, END_B, 28)) - soft(outline(window), .003), BAR, BAR + THK, .0006, 2) - ext(soft(outline(field), .003), BAR + THK - .0018, .5, 'xy')
RT = np.column_stack([np.append(u_, 0), np.append(n_, 0), (0, 0, 1)])                                       # x along the screw, y to the left of it
bent = place(rbox((0, 0, .0135), (.0040, .0270, .0270), .0018, 12), (*TAB, BAR), RT)
flat = flat + bent - cyl((*(head_ - u_ * .01), ON), (*(head_ + u_ * .01), ON), .0048, n=28)
L('br_bar', 'Alternator adjusting bar', a, [(flat, 'dark_steel'), (weldnut(.006, .001, .0055, (*BOLT_C, BAR), 14), 'steel')], F, out=mv(.010, 0, .100), src='der', fits='br_gen_1_nut alt_frame_front stud_m10 br_link', book='brackets/adjusting_bar', fn='The lower ear of the alternator slides along its curved slot. A screw at its bent end pulls the belt tight.', note='Outline, window, sunk field, bent end and holes are measured on Toyota’s front view (RM915E 14-141), good to about 3 mm, and stretched by 6 mm between the studs and the alternator, whose place follows the listed belts; the edge beside the lower nut is moved out 3 mm so that the nut sits on metal. The slot is hidden there: it is an arc round the pivot bolt, and its length, %.0f mm, is by eye. Thickness by eye.' % (math.radians(FAST - SLOW) * RL * 1000))
L('br_bar_nut', 'Adjusting bar nut', a, (m10, 'steel'), [at((*p, BAR + THK), x=polar(1, 90, 0)) for p in (S2, S3)], out=.150, thread=(.010, .00125, .0080), fits='stud_m10 br_bar', book='brackets/adjusting_bar_nut', fn='Two nuts hold the wide end of the bar.', note='Count and torque from Toyota, RM915E 14-168.')
L('br_bar_bolt_c', 'Bar bolt C', a, (screwbolt(.006, .0130, n=14), 'steel'), at((*BOLT_C, BAR + THK)), out=.150, thread=(.006, .001, .0055), fits='br_bar', book='brackets/adjusting_bar_bolt_c', fn='Small bolt that holds the wiring clamp on the bar. The clamp belongs to the wiring and is not shown.', note='Place and torque from Toyota, RM915E 14-151 and 14-168.')
L('br_bar_bolt_b', 'Bar bolt B', a, (screwbolt(.008, .0170, threaded=.0140, n=18), 'steel'), at((*END_B, BAR + THK)), out=.150, thread=(.008, .00125, .0060), fits='br_bar br_link', book='brackets/adjusting_bar_bolt_b', fn='Joins the front end of the bar to the bar bracket on the compressor.', note='Place and torque from Toyota, RM915E 14-141 and 14-168.')
cube = place(rbox((0, .0040, 0), (.0190, .0230, SB), .0010, 8), (*LB, ON), RT)
cube -= U(Z(LB, .43, .48, .0043), [cone for s in (1, -1) for cone in [cyl((*LB, ON + s * (SB / 2 - .0006)), (*LB, ON + s * (SB / 2 + .0004)), .0043, .0053, 28)]], place(thread(.008, .00125, -.014, .014, 20, inner=True), (*(LB + n_ * OFF), ON), frame(np.append(u_, 0))))
L('br_block', 'Adjusting block', a, (cube, 'steel'), F, out=mv(.010, 0, .170), fits='br_bar br_screw br_gen_bolt_b', book='brackets/adjusting_block', fn='Rides on the bar with the lock bolt through it. The adjusting screw pulls it, and the alternator with it.', note='A small block with a threaded hole and a cross hole, as on RM915E 14-168. Size by eye.')
L('br_screw', 'Belt adjusting screw', a, (screwbolt(.008, .0810, threaded=.0700, n=18), 'steel'), at((*head_, ON), z=np.append(u_, 0)), out=mv(*(u_ * .110), .170), via=[mv(*(u_ * .110))], thread=(.008, .00125, .0170), fits='br_block br_bar', src='der', book='brackets/adjusting_screw', fn='Turning it draws the block toward the bent end and tightens the belt.', note='Place, direction and length are measured on RM915E 14-141. On the drawing it passes 6 mm beside the lock bolt; two 8 mm threads need 9, so it stands 3 mm further out here.')
L('br_gen_bolt_b', 'Alternator lock bolt', a, (screwbolt(.008, .0440, threaded=.0200, n=18), 'steel'), at((*LB, ON + SB / 2 + .0020), x=polar(1, 60, 0)), out=.230, thread=(.008, .00125, .0170), fits='alt_frame_front br_block br_bar', src='der', book='brackets/gen_bolt_b', fn='Goes through the block and the slot into the lower ear of the alternator and holds the setting.', note='Place and torque from Toyota. Length as the pieces call for.')
L('br_gen_bolt_b_washer', 'Lock bolt washer', a, (washer(.0043, .0088, .0020), 'steel'), at((*LB, ON + SB / 2)), out=.205, fits='br_block br_gen_bolt_b', book='brackets/gen_bolt_b', fn='Spreads the pull of the lock bolt on the block.', note='The round face under the head is drawn on RM915E 14-141. That it is a loose washer is by eye.')

# ---- compressor bracket ----
FT = {k: EAR[k][2] for k in EAR}                                  # face of the bracket at each ear
HOLES = (V(.0690, .3890), .1500), (V(.0710, .3465), .1360)       # its two bolts in the block: y, z and the face
zf, zr = EAR['top_front'][1], EAR['top_rear'][1]
slab = lambda q, z0, z1, r=.0014: splate(q, z0, z1, 'xy', r)       # side view of the bracket, z0 to z1 along the crank
face_ = catmull([(*q, 0) for q in ((.1600, .0300), (.1578, .0130), (.1500, 0.), (.1442, -.0150), (.1430, -.0264), (.1448, -.0400), (.1510, -.0550), (.1545, -.0640), (.1545, -.0946))], 5)[:, :2]      # toward the compressor, 2.5 mm off its body
back_y = catmull([(*q, 0) for q in ((.1472, -.0946), (.1465, -.0700), (.1425, -.0570), (.1372, -.0450), (.1355, -.0264), (.1370, -.0050), (.1425, .0150), (.1440, .0300))], 5)[:, :2]
FWD = COMP[0] - .1963                                            # the compressor stands 4 mm further forward than the place these curves were drawn for; the back goes along except beside the block
face_[:, 0] += FWD
back_y[:, 0] += FWD * np.clip((.0150 - back_y[:, 1]) / .0300, 0, 1)
full, sheet_ = np.vstack([face_, back_y]), np.vstack([face_ - V(.0036, 0) * np.clip((face_[:, 1:] + .0750) / .0080, 0, 1), back_y])        # the ribs reach out to `full`, the shell between them does not
part = lambda y0, y1: [tuple(q) for q in (outline(full) ^ CS([np.array([(.1, y0), (.2, y0), (.2, y1), (.1, y1)])])).to_polygons()[0]]
LEFT, RIGHT, WAIST = .4393, .3325, .3405                           # edges of the casting: belt end, gearbox end above and below the lugs. The belt end lies close behind the adjusting bar
arc_ = lambda y, z, r, a, b: [(y + r * math.sin(math.radians(q)), z + r * math.cos(math.radians(q))) for q in np.linspace(a, b, 13)]
shoulder = [(.0100, WAIST), (.0230, RIGHT)] + arc_(.0630, RIGHT + .0250, .0250, 180, 90) + arc_(.0480, LEFT - .0400, .0400, 90, 0) + [(.0100, LEFT)]      # rounded on top: 25 mm at the gearbox end, 40 mm at the belt end (A36749, RM915E 17-14)
rim = lambda t: [tuple(q) for q in (grow2(outline(shoulder), -t) ^ CS([np.array([(.0200, .30), (.2, .30), (.2, .5), (.0200, .5)])])).to_polygons()[0]]
g = join(slab(sheet_, WAIST, LEFT), [slab(full, *q) for q in ((WAIST, .3482), (.3700, .3768), (.4160, .4192), (.4342, LEFT))], [slab(part(*q), WAIST, LEFT) for q in ((-.0085, .0300), (-.0560, -.0460))], slab(part(-.0380, -.0335), WAIST, .3740), slab(part(-.0190, 0.), .4030, .4225),
         cut(join(splate(shoulder, .1500, .1570, 'yz', .0016), splate(shoulder, .1360, .1435, 'yz', .0016), slab([(.1360, .0605), (.1570, .0605), (.1570, .0880), (.1360, .0880)], .3630, .3690), k=.0020), sbox((.1430, .0400, .4060), (.0140, .1200, .0760), .0010), sbox((.1400, .0100, .3900), (.0090, .0600, .1200), .0010), sbox((.1400, .0460, .3630), (.0090, .0200, .0100), .0010), sbox((.1540, .0400, .3480), (.0190, .1200, .0310), .0010), k=.0015),
         cut(splate(shoulder, .1440, .1600, 'yz', .0016), splate(rim(.0044), .10, .20, 'yz', .0010), k=.0010),
         [slab([(.1440, .0100), (.1590 + FWD, .0150), (.1600 + FWD, .0560), (.1570 + FWD, .0650), (.1500, .0650), (.1440, .0480)], *q, .0020) for q in ((RIGHT, zr + .0115), (zf - .0115, LEFT))],
         splate([(.0320, .3600), (.0060, .3600), (.0060, .3960)], .1495, .1552, 'yz', .0015),
         [SX(*p, x, x + .0112, .0102) for p, x in HOLES], [SX(EAR[k][0], EAR[k][1], FT[k] - .0200, FT[k] + .0012, .0108) for k in ('top_front', 'top_rear')], [sbox((FT[k] - .0070, EAR[k][0] + .0010, EAR[k][1]), (.0160, .0180, .0200), .002) for k in ('low_front', 'low_rear')], SX(*EAR['low_rear'][:2], FT['low_rear'] - .0240, FT['low_rear'] - .0040, .0065), k=.0028)
g = cut(g, SZ((.1353, 0), .39, .4245, .0088), [slab(q, *z, .0004) for q, *z in (([(.1300, -.0748), (.1420, -.0850), (.1460, -.0884), (.1500, -.0922), (.1545, -.0946), (.1640, -.0960), (.1640, -.1000), (.1300, -.1000)], .3300, .3407), ([(.1300, -.0705), (.1425, -.0828), (.1555, -.0925), (.1640, -.0943), (.1640, -.1000), (.1300, -.1000)], .4105, .4240),
        ([(.1200, .0320), (.1472, .0320), (.1472, -.0060), (.1450, -.0090), (.1450, -.0660), (.1200, -.0660)], .3768, .3970), ([(.1200, .0320), (.1472, .0320), (.1472, -.0100), (.1440, -.0130), (.1200, -.0130)], .3950, .4215), ([(.1200, -.0160), (.1396, -.0190), (.1396, -.0380), (.1200, -.0420)], .3690, .3790))])      # room for a bolt of the oil pump, two bosses of the oil pan, the block and the oil pump
hole_ = lambda q, r: ext(soft(outline(q), r), .12, .18, 'yz')
window = hole_([(.0560, zr + .0125), (.0560, zf - .0125), (.0125, zf - .0125), (.0125, .3960), (.0320, .3635)], .0030)      # large opening under the two bolts; a gusset fills its lower corner
vent = [box((.15, .0720, .4493), (.06, .0560, .0200)), window, *[box((FT[k] + .0093, EAR[k][0] - .0133, EAR[k][1]), (.0200, .0100, .0300)) for k in ('top_front', 'top_rear')], hole_([(-.0105, .3785), (-.0105, .4025), (-.0455, .4025), (-.0455, .3785)], .0030)] + [hole_([(-.0490, z - w), (-.0490, z + w), (-.0690, z + w), (-.0690, z - w)], .0015) for z, w in ((EAR['low_rear'][1] + .0010, .0046), (EAR['low_front'][1] - .0030, .0046))]      # window in the middle, slots over the two lower threads
vent += [ext([(.1300, -.0748), (.1420, -.0850), (.1460, -.0881), (.1500, -.0917), (.1540, -.0939), (.1640, -.0950), (.1640, -.1000), (.1300, -.1000)], .3300, .3417, 'xy')]          # room for a rib of the oil pan, whose near side lies at .3407
face = [box((FT[k] + .0100, EAR[k][0], EAR[k][1]), (.0200, .024, .024)) for k in EAR] + [X(p[0], p[1], x + .0100, x + .04, .0100) for p, x in HOLES] + [box((.15, -.1000, .39), (.06, .0110, .12)) - X(*EAR['low_rear'][:2], .10, FT['low_rear'], .0066)]          # clear of the shelf of the oil pan; the round boss of the lower rear thread just passes it
back = [box((x - .0100, .0660, z), (.0200, .0480, w)) for x, z, w in ((.1500, .4035, .0790), (.1360, .3455, .0340))]
seat = [core.screwhole((FT[k], *EAR[k][:2]), (1, 0, 0), .008, dict(low_front=.0150, low_rear=.0185).get(k, .0165), W=F) for k in EAR]
L('br_comp', 'Compressor bracket', a, faced(cast(g, .0011, .00004) - U(vent), 'alu_rough', back, face, [X(*p, .12, .18, .0044) for p, _ in HOLES], holes=seat, n=40000), F, out=mv(.020, -.090, 0), fits='block', book='brackets/comp_bracket_1', fn='Carries the compressor on the front of the block.', note='One closed casting, as on RM915E 14-155 and 17-14, both drawn at an angle: a plate with a rim round its two bolts and a step between them, a large opening below, then a curved shell with ribs, a window in the middle and a slot over each lower thread. The two bolts follow from the block, the four threads from the ears of the compressor. Both bolts stand between the two upper bosses, as on Toyota’s pictures, the one at the gearbox end by 3 mm. A36749 differs by about 11 mm along the engine, but it also draws the two bolts in the block 35 mm apart that are 42.5 mm apart, so it cannot settle the place. The rounding of the top, 40 and 25 mm, is read there too, good to about 5 mm. Thickness, ribs and the size of the openings are read by eye.')
L('br_comp_bolt', 'Compressor bracket bolt', a, (screwbolt(.008, .0260, threaded=.0180, n=18), 'steel'), [at((x + .0100, *p), z=(1, 0, 0)) for p, x in HOLES], out=mv(.080, -.090, 0), via=[mv(.060)], thread=(.008, .00125, .0150), fits='block br_comp', book='brackets/comp_bracket_1_bolt', fn='Two bolts hold the bracket to the block.', note='Count and place from RM915E 17-14, torque from 14-155.')
HH = .0078
long_ = U(core.zeroed(screwbolt(.008, .0700, threaded=.0185, h=HH, grade=False, n=18), .008, .00125), core.zeroed(thread(.008, .00125, HH - .0004, HH + .0190, 18), .008, .00125), cyl((0, 0, HH - .002), (0, 0, HH), .0034, n=18))
long_ = long_ ^ cyl((0, 0, -.1), (0, 0, .1), .0084, n=48)          # the flange passes the root of the ear
L('br_comp_stud_bolt', 'Compressor bolt with stud', a, (long_, 'steel'), [at((EAR[k][3], *EAR[k][:2]), z=(1, 0, 0)) for k in ('top_front', 'top_rear')], out=mv(.140, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0140), fits='br_comp ac_front_cylinder ac_rear_housing', book='brackets/comp_bolt', src='der', fn='The two upper bolts of the compressor. A stud grows out of each head; the front one carries the bar bracket.', note='Drawn with a stud on RM915E 14-151 and 17-13. Length as the ears of the compressor call for.')
low = screwbolt(.008, .0760, threaded=.0200, n=18)
L('br_comp_low_bolt', 'Lower compressor bolt', a, (low, 'steel'), at((EAR['low_rear'][3], *EAR['low_rear'][:2]), z=(1, 0, 0)), out=mv(.140, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0150), fits='br_comp ac_rear_housing', book='brackets/comp_bolt', src='der', fn='Holds the lower rear ear of the compressor.', note='Place from RM915E 17-13. Length, 76 mm, as the ear calls for: 15 mm of it hold in the bracket, as with the two upper bolts.')

# ---- bar bracket ----
tf, lf = EAR['top_front'], EAR['low_front']
XT, XL, ZP = tf[3] + HH, lf[3], BAR - .0030                      # its two folded faces, and the back of its flat
hollow = disc(.0543, COMP, 64)
upper = outline([(XT, .0125), (XT, .0205), (.2520, .0185), (.2650, .0150), tuple(V(.2720, .0110) + D), tuple(V(.2880, .0110) + D)] + [tuple(END_B + polar(.0108, q)) for q in range(100, -60, -20)] + [(.2900, -.0200), (.2390, -.0200), (.2390, .0125)]) - hollow
lower = outline([(.2920, -.0170), (.2840, -.0290), (.2370, -.0976), (XL, -.0976), (XL, -.0746), (.2390, -.0600), (.2390, -.0170)]) - hollow
g = plate(soft(upper, .002) - disc(.0046, END_B, 28), ZP, BAR, .0004) + plate(soft(lower, .002), ZP + .0052, BAR + .0052, .0004)
g += place(rbox((0, 0, 0), (.0330, .0032, .0082), .0010, 6), (.2705, -.0185, BAR + .0011))
g += rbox((XT + .0015, tf[0] - .0031, (tf[1] - .0090 + BAR) / 2), (.0030, .0290, BAR - tf[1] + .0090), .0012, 8) + rbox((XL + .0015, lf[0] + .0029, (lf[1] - .0100 + BAR + .0052) / 2), (.0030, .0225, BAR + .0052 - lf[1] + .0100), .0012, 8)
g -= U(X(*tf[:2], XT - .01, XT + .01, .0046), X(*lf[:2], XL - .01, XL + .01, .0046), Z((.2840, -.0060), .42, .45, .0040), box((XT - .0200, 0, .43), (.0400, .2, .1)) ^ box((XT, .03, .43), (.09, .0410, .1)))
L('br_link', 'Adjusting bar bracket', a, [(g, 'dark_steel'), (weldnut(.008, .00125, .0065, (*END_B, ZP), 18), 'steel')], F, out=mv(.190, -.090, 0), fits='br_bar br_comp_stud_bolt ac_front_cylinder', src='der', book='brackets/adj_bar_bracket', fn='Ties the front end of the adjusting bar to the compressor, so the bar cannot shake.', note='A folded plate on two bolts of the compressor with a welded nut for the bar and one more hole, as on RM915E 17-12 and 14-168. Its three holes follow from what it joins; outline and folds by eye.')
L('br_link_nut', 'Bar bracket nut', a, (hexnut(.008, h=.0075, n=18), 'steel'), at((XT + .0030, *tf[:2]), z=(1, 0, 0)), out=mv(.240, -.090, 0), via=[mv(.060)], thread=(.008, .00125, .0060), fits='br_comp_stud_bolt br_link', book='brackets/adj_bar_bracket_nut', fn='Holds the bar bracket on the stud of the front compressor bolt.', note='Torque from Toyota, RM915E 14-168.')
L('br_link_bolt', 'Bar bracket bolt', a, (screwbolt(.008, .0750, threaded=.0140, n=18), 'steel'), at((XL + .0030, *lf[:2]), z=(1, 0, 0)), out=mv(.250, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0120), fits='br_comp br_link ac_front_cylinder', src='der', book='brackets/adj_bar_bracket_bolt', fn='Goes through the bar bracket and the lower front ear of the compressor into the compressor bracket.', note='Place and torque from Toyota, RM915E 14-168.')

# ---- power steering pump: bracket on the rear head ----
SWING = 7.2                                                      # the pump swings so many degrees either way in the slot of its plate
T0, T1, EYEZ = (into(PS.S, (0, 0, z))[2] for z in (PS.EAR, PS.STOP, PS.EYE_))                                  # the bracket fills the gap between the pump's ear and its open hook; front face of the pump's eye
about = lambda p, q: PP + rot('z', q)[:2, :2] @ (V(*p[:2]) - PP)             # a point of the pump when it is swung q degrees
by = lambda x, y: tuple(PP + V(x, y))                                         # a point beside the pivot
HEAD = (-.2430, .2320, .4050, .0110), (-.2360, .2315, .3460, .0110), (-.1880, .1750, .3970, .0080)           # pads of the head: x, y, z, and how thick the bracket is there
side_ = [(-.2600, .2420), (-.2525, .2440), (-.2480, .2310), (-.2462, .2200), (-.2425, .2060), (-.2350, .1975), by(.0034, 0), by(-.0066, -.0050), by(-.0106, .0010), (-.2540, .2010), (-.2570, .2230)]          # the plate from the side: it follows the flank of the head down to the eye
face_ = [(.2425, .3460), (.2420, .4080), (.2320, .4165), (.2180, .4160), (.2030, .4140), (.1975, .4300), (.1830, .4310), (.1830, .3775), (.1985, .3775), (.2070, .3715), (.2200, .3580), (.2250, .3460)]          # and from behind, (y, z)
flank = [(-.2620, .2560), (-.2540, .2443), (-.2440, .2285), (-.2353, .2132), (-.2320, .2115), (-.2000, .2115), (-.2000, .2560)]
g = join([SX(y, z, x - t - .0012, x + .0012, r) for (x, y, z, t), r in zip(HEAD, (.0125, .0125, .0106))], SZ(PP, T0 - .0012, T1 + .0012, .0107),
         cut(meet(splate(side_, .33, .44, 'xy', .0014), splate(face_, -.28, -.21, 'yz', .0030), k=.0030), splate(flank, .3835, .4300, 'xy', .0008)),
         srod((-.2545, .2215, .3570), (-.2485, .1985, .3830), .0046), srod((-.2545, .2200, .4105), (-.2485, .1965, .4085), .0046),          # ribs along both edges
         splate([by(-.0020, .0095), by(.0100, .0095), (-.1990, .1868), (-.1880, .1862), (-.1880, .1640), (-.1960, .1640), (-.1972, .1840), (-.2130, .1846), by(.0060, -.0050)], .3890, .4075, 'xy', .0018), k=.0035)
g = cut(g, splate([(-.2700, .2403), (-.2543, .2403), (-.2543, .2433), (-.2530, .2425), (-.2470, .2403), (-.2400, .2403), (-.2400, .2560), (-.2700, .2560)], .3790, .4250, 'xy', .0006),
        splate([(-.2700, .2403), (-.2543, .2403), (-.2543, .2428), (-.2533, .2418), (-.2485, .2383), (-.2400, .2385), (-.2400, .2560), (-.2700, .2560)], .3790, .3975, 'xy', .0006),
        cut(sbox((-.2415, .2363, .4030), (.0120, .0324, .0440), .0005), SX(.2320, .4050, -.27, -.23, .0106)),      # the pad of the head is round and lies in a hollow
        splate([(-.2350, .2279), (-.2460, .2212), (-.2460, .2050), (-.2100, .2050), (-.2100, .2279)], .3250, .3775, 'xy', .0008), scyl((-.2570, .1982, .3596), (-.2300, .2135, .3596), .0098, None, .0008),
        [SZ(about(into(PS.S, (*PS.H[2], 0)), q), .37, .41, .0098) for q in np.linspace(-SWING, SWING, 15)], sbox((-.2115, .1750, .3970), (.0310, .0182, .0194), .0005),
        cut(join(sbox((-.1905, .1850, .3866), (.0110, .0300, .0098), .0004), sbox((-.1885, .1850, .3895), (.0076, .0300, .0110), .0004)), SX(.1750, .3970, -.21, -.18, .0104)), splate([(-.2388, .2560), (-.2388, .2428), (-.2350, .2402), (-.2300, .2402), (-.2300, .2560)], .3300, .3620, 'xy', .0006),
        splate([(-.2515, .2560), (-.2515, .2402), (-.2477, .2345), (-.2455, .2345), (-.2455, .2560)], .3800, .3962, 'xy', .0004))                  # room for the edge of the exhaust manifold, its last stud and nut, the housing of the pump and the lower bolt
LP = xf((-.2540, .2010, 0), R=np.column_stack([(math.cos(.146), math.sin(.146), 0), (-math.sin(.146), math.cos(.146), 0), (0, 0, 1)]))      # the outer face of the plate, which leans 8 degrees
def hollow_(q, r, deep):
    """Opening in that face from its outline (y, z), corners rounded by r, its edge broken by 2 mm. deep: where it ends, in from the face"""
    o = soft(outline([((y - .2010) / math.cos(.146), z) for y, z in q]), r)
    lip = lambda x, t: [(x, *p) for c in grow2(o, t).to_polygons() for p in c]
    return put(U(ext(o, -.02, deep, 'yz'), M.hull_points(lip(-.0030, .0050) + lip(.0010, .0010) + lip(.0020, .0002))), LP)
pocket = [(.2174, .4000), (.2174, .4058), (.2125, .4066), (.2076, .4045), (.2058, .3940), (.2088, .3914), (.2130, .3930)]
window_ = [(.2296, .3622), (.2306, .3912), (.2268, .3926), (.2152, .3832), (.2142, .3790), (.2150, .3758), (.2232, .3616)]          # the three-cornered window and the shallow pocket under the boss, laid over A05189
pb = faced(cast(g, .0006, .00003) - U(hollow_(window_, .0042, .05), hollow_(pocket, .0030, .0022)), 'alu_rough', [X(y, z, x, x + .02, .0135, 40) for x, y, z, _ in HEAD], [X(y, z, x - t - w, x - t, q, 40) for (x, y, z, t), w, q in zip(HEAD, (.04, .04, .0050), (.0128, .0128, .0086))], Z(PP, T0 - .02, T0, .0150, 40), Z(PP, T1, T1 + .02, .0135, 40), [X(y, z, x - .04, x + .02, .0054) for x, y, z, _ in HEAD], Z(PP, T0 - .01, T1 + .01, .0054), n=40000)
back_ = (-1, 0, 0)
L('br_pump_bracket', 'Steering pump bracket', a, pb, F, out=mv(-.080, .060, 0), fits='head', book='brackets/pump_bracket', fn='Sits on the rear cylinder head and carries the pump on its pivot bolt.', note='Shape read from RM915E 14-166, drawn at an angle: two bosses above, a plate with a three-cornered window, a long eye and the third boss low behind it. The height of the pivot, 185 mm above the crankshaft, is good to about 6 to 8 mm. The lower bolt sits 10 mm below the pivot; read as a height of its own in the same view it comes out at 182 to 184 mm, 7 to 9 mm higher. Thickness and ribs by eye.')
L('br_pump_bracket_bolt', 'Pump bracket bolt', a, (screwbolt(.010, .0290, threaded=.0220, n=20), 'steel'), [at((x - t, y, z), z=back_) for x, y, z, t in HEAD[:2]], out=mv(-.160, .060, 0), via=[mv(-.060)], thread=(.010, .00125, .0180), fits='head br_pump_bracket', book='brackets/pump_bracket_bolt', fn='The two upper bolts of the pump bracket.', note='Count and torque from Toyota, RM915E 14-166. Length and thread by eye.')
L('br_pump_bracket_bolt_low', 'Lower pump bracket bolt', a, (screwbolt(.010, .0210, threaded=.0170, head='hex', n=20), 'steel'), at((HEAD[2][0] - HEAD[2][3], *HEAD[2][1:3]), z=back_, x=(0, 0, 1)), out=mv(-.160, 0, 0), via=[mv(-.0218), mv(-.0218, -.050)], thread=(.010, .00125, .0120), fits='head br_pump_bracket', book='brackets/pump_bracket_bolt', fn='The third bolt, below the eye. The hole behind it is shallower, so it is shorter.', note='Torque from Toyota, RM915E 14-166. Its height is read from the pivot in that view, good to about 6 to 8 mm. Along the engine it stands 8 to 18 mm nearer the flywheel than the view shows, where the head has metal for its hole. Length by eye.')
L('br_pump_bolt_a', 'Pump pivot bolt', a, (screwbolt(.010, T1 + PS.BT - T0 + .0128, threaded=.0230, n=20), 'steel'), at((*PP, T1 + PS.BT), x=polar(1, 42, 0)), out=.120, thread=(.010, .00125, .0080), fits='br_pump_bracket ps_front_bracket ps_rear_bracket', book='brackets/pump_bolt_a', src='der', fn='The pump swings about it while its belt is set. Its nut is welded to the ear of the pump.', note='Bolt A of RM915E 14-168, with its torque. Its length, %.0f mm, is what the hook, the bracket and the ear call for. Thread by eye.' % (1000 * (T1 + PS.BT - T0 + .0128)))

# ---- slotted plate of the pump ----
A41 = lambda *q: [PUMP + turned @ V((x - 496) * .2762, (362 - y) * .2762) / 1000 for x, y in q]              # dots of the front view on RM915E 14-168, from the shaft of the pump
FOOT, PT = V(-.1494, .0490), .0040
RP, P0_ = np.linalg.norm(PL - PP), math.degrees(math.atan2(*(PL - PP)[::-1]))
TIGHT, SLACK = P0_ - SWING, P0_ + SWING                          # ends of the slot in degrees round the pivot; swung toward TIGHT the pump draws its belt tight
swing_p = lambda q: PP + polar(RP, q)
out_ = outline(A41((843, 240), (870, 252), (930, 250), (957, 285), (957, 300)) + [FOOT + polar(.0118, q) for q in range(-22, -190, -14)] + A41((775, 500), (759, 500), (759, 385)))
flat = plate(soft(fillet(out_, .003), .0025) - merge(sector(RP - .0055, RP + .0055, TIGHT, SLACK, 16).translate([float(x) for x in PP]), [disc(.0055, swing_p(q), 28) for q in (TIGHT, SLACK)]) - disc(.0054, FOOT, 32), EYEZ, EYEZ + PT, .0006, 3)
band = merge([CS.batch_hull([disc(.0060, p, 20), disc(.0060, q, 20)]) for p, q in zip(A41((826, 269), (759, 385)), A41((759, 385), (759, 474)))])
edge_ = soft(fillet(out_, .003), .0025)
flat += plate((edge_ - grow2(edge_, -.0025)) ^ band, EYEZ + .0008, EYEZ + .0125, .0006, 3)        # the folded edge
L('br_pump_plate', 'Slotted plate of the pump', a, (flat, 'dark_steel'), F, out=mv(0, 0, .110), src='der', fits='ps_front_bracket br_mount_lower', fn='The lock bolt of the pump slides in its slot. Swinging the pump down and back draws the belt tight.', note='On the Sienna Toyota lists an adjusting strut, 44446-AC010, a small slotted plate like this one. What its foot is bolted to there is open, because the bracket below it is missing on that van. Outline, folded edge and slot are measured on Toyota’s front views (RM915E 14-168 and 14-155), good to about 3 mm; the slot shows on both sides of the washer there and lets the pump swing 7.2 degrees either way; it is %.0f mm long, an arc round the pivot bolt. Toyota calls it PS pump bracket: the table on RM915E 03-24 gives 43 N·m for its joint with the engine mounting bracket, and RM1087E 03-20 lists that joint as bolt C. The “adjusting strut” of 03-19, also 43 N·m to the pump, is probably a second name for it. Thickness by eye.' % (1000 * math.radians(SLACK - TIGHT) * RP))
L('br_pump_washer', 'Pump lock washer', a, (washer(.0053, .0145, .0030), 'steel'), at((*PL, EYEZ + PT)), out=.150, fits='br_pump_plate br_pump_bolt_b', book='brackets/pump_bolt_b', fn='Wide washer that bridges the slot.', note='29 mm across, measured on RM915E 14-168. Thickness by eye.', src='der')
L('br_pump_bolt_b', 'Pump lock bolt', a, (screwbolt(.010, .0155, threaded=.0140, n=20), 'steel'), at((*PL, EYEZ + PT + .0030)), out=.190, thread=(.010, .00125, .0080), fits='ps_front_bracket br_pump_plate', book='brackets/pump_bolt_b', src='der', fn='Holds the setting of the pump. It is screwed into the arm of the pump.', note='Bolt B of RM915E 14-168, with its torque. Length as the pieces call for. Thread by eye.')

# ---- lower engine mount ----
SB_, A1, A2, A3 = V(-.0993, .0371), V(-.1291, .0399), V(-.1280, .0055), V(-.1270, -.0514)                    # stud and three holes of the block
MT = .4185                                                       # where the heads sit
MU, MW = V(math.cos(math.radians(LEAN)), -math.sin(math.radians(LEAN))), V(math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN)))      # level and upright in the car
M0, MZ, MT3 = V(-.1190, -.0385), .5105, .4585                   # stud of the rubber mount, in front of the steering belt; where the head of the lowest bolt sits
MR = np.column_stack([np.append(MU, 0), (0, 0, -1), np.append(MW, 0)])                                       # x level, z upright
RM = xf((*M0, MZ), R=MR)
tilt = np.column_stack([np.append(MU, 0), np.append(MW, 0), (0, 0, 1)])
base = [(-.0850, .0480), (-.0850, .0300), (-.1000, .0100), (-.1000, -.0400), (-.1080, -.0600), (-.1240, -.0645), (-.1340, -.0635), (-.1392, -.0540), (-.1388, -.0200), (-.1402, .0050), (-.1455, .0190), (-.1600, .0370), (-.1590, .0450), (-.1530, .0500), (-.1240, .0500), (-.0960, .0490)]
OILP = [(-.0890, .0700), (-.0862, .0375), (-.0990, .0310), (-.1042, .0165), (-.1093, .0095), (-.1107, .0030), (-.1101, -.0015), (-.1071, -.0085), (-.1071, -.0330), (-.1087, -.0368), (-.1132, -.0415), (-.1147, -.0525), (-.1165, -.0580), (-.1220, -.0610), (-.1280, -.0650), (-.1280, -.0750), (-.0500, -.0750), (-.0500, .0700)]      # edge of the oil pump next to it, 1.5 mm off
TH, SF = .0150, .0045                                            # thickness of the shelf; the floor its nut sits on
run = V(*PUMP) / math.hypot(*PUMP)                               # lower run of the steering belt: from the crankshaft to the pump, and the way its back faces
nb = rot('z', 90 - math.degrees(math.asin((STE[0][2] - STE[1][2]) / math.hypot(*PUMP))))[:2, :2] @ run
under = lambda gap: [nb * (STE[0][2] + .0028 + gap), PUMP + nb * (STE[1][2] + .0028 + gap)]      # a line that far below the back of the belt
free = under(.0116) + [q - nb * .05 for q in under(.0116)[::-1]]      # what the shelf leaves open below the belt
tilted = lambda q: q.at((*M0, 0), tilt)
shelf = cut(splate([(-.0390, .4030), (-.0390, .4330), (-.0215, .5180), (-.0150, .5257), (.0125, .5257), (.0190, .5190), (.0215, .4700), (.0230, .4250), (.0230, .4030)], -TH / 2, .0205, 'xz', .0025),
            splate([(TH / 2, .4640), (.0215, .4270), (.0400, .4270), (.0400, .5500), (TH / 2, .5500)], -.06, .05, 'yz', .0010), k=.0030)
g = join(splate(base, FACE - .0030, MT - .0020, 'xy', .0018), [SZ(p, FACE - .0030, MT + .0012, .0125) for p in (SB_, A1, A2)], SZ(A3, FACE - .0030, MT3 + .0012, .0125), SZ(FOOT, .4040, EYEZ + .0012, .0110), splate([(-.1590, .0450), (-.1482, .0170), (-.1487, -.0290), (-.1412, -.0290), (-.1412, .0170), (-.1410, .0430)], .4030, .4640, 'xy', .0025),
         splate([(-.1165, .0230), (-.1118, .0230), (-.1118, -.0500), (-.1165, -.0500)], .4080, .4310, 'xy', .0015), splate([(-.1165, .0225), (-.0930, .0250), (-.0930, -.0300), (-.0985, -.0525), (-.1165, -.0560)], .4250, .4315, 'xy', .0018),
         cut(tilted(shelf), splate(free, SMALL - .0125, SMALL + .0130, 'xy', .0015), k=.0030), splate([(-.1475, -.0330), (-.1400, -.0330), (-.1375, -.0520), (-.1425, -.0560)], .4030, .4350, 'xy', .0020), k=.0045)
g = cut(g, splate(OILP, .38, .4160, 'xy', .0008), splate([p for p in OILP if p[1] < .02] + [(-.05, .0195)], .41, .4240, 'xy', .0010), sbox((-.1100, -.0708, .4000), (.0560, .0200, .0340), .0010), splate([(-.2000, .0184), (-.1000, .0844), (-.1000, .1200), (-.2000, .1200)], .4140, .4503, 'xy', .0010), SZ((-.1322, .0622), .38, .43, .0128), SZ(A3, MT3 + .0040, .56, .0112))
lm = faced(cast(g, .0010, .00003), 'iron', box((-.13, 0, FACE - .0100), (.12, .16, .0200)), [Z(p, z, z + d, .0119, 40) for p, z, d in ((SB_, MT, .0070), (A1, MT, .03), (A2, MT, .03), (A3, MT3, .0060))], Z(FOOT, EYEZ, EYEZ + .02, .0130, 40),
           place(Z((0, 0), SF, .04, .0140, 44), (*M0, MZ), MR), place(Z((0, 0), -.04, -TH / 2, .0160, 44), (*M0, MZ), MR), place(Z((0, 0), -.02, .02, .0066, 32), (*M0, MZ), MR), [Z(p, .39, .47, .0054) for p in (SB_, A1, A2, A3)], holes=[core.screwhole((*FOOT, EYEZ), (0, 0, 1), .010, .0230, W=F)], n=40000)
SL = 'RM915E 17-19'
L('br_mount_lower', 'Lower engine mount bracket (Camry)', a, lm, F, out=mv(0, -.060, .080), via=[mv(0, 0, .045)], fits='block br_mount_lower_stud', book='brackets/mount_bracket_lower', fn='Carries this end of the engine: its shelf rests on the rubber mount.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Plate, shelf with one big hole and a long boss at the upper corner, as on ' + SL + ' and, off the engine, on RM1087E 14-23. Its four holes follow from the block. Read from ' + SL + ', good to about 6 mm: the right edge of the plate, which runs straight down from nut B, the hole 9 mm nearer the crankshaft than the line of the three bolts, and the head of the lowest bolt, about 40 mm in front of the others. The hole lies in front of the steering belt, which passes over the shelf with more than 10 mm of air. The shelf is level when the engine leans 16 degrees. Thickness and ribs by eye.')
L('br_mount_lower_bolt', 'Lower mount bolt A (Camry)', a, (screwbolt(.010, .0355, threaded=.0230, n=20), 'steel'), [at((*p, MT)) for p in (A1, A2)], out=.080, thread=(.010, .00125, .0160), fits='block br_mount_lower', book='brackets/mount_lower_bolt_a', fn='The two short ones of the three bolts that hold the bracket to the block.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Count and torque from Toyota, ' + SL + '. Length by eye.')
L('br_mount_lower_bolt_long', 'Lower mount bolt A, long (Camry)', a, (screwbolt(.010, .0355 + MT3 - MT, threaded=.0260, n=20), 'steel'), at((*A3, MT3)), out=.110, thread=(.010, .00125, .0160), fits='block br_mount_lower', book='brackets/mount_lower_bolt_a', fn='The lowest of the three bolts. It passes through a long boss under the shelf.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Torque from Toyota, ' + SL + '. RM1087E 14-23 draws one of the three about two and a half times as long as the others. How far its head stands out is read from ' + SL + ', good to about 10 mm.')
L('br_mount_lower_stud', 'Lower mount stud (Camry)', a, (stud(.010, .0160, MT - FACE - .0005, .0135, n=20), 'steel'), at((*SB_, FACE)), out=.120, thread=(.010, .00125, .0160), fits='block br_mount_lower', book='brackets/mount_lower_nut_b', fn='Stays in the block; nut B goes on it.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Nut B on ' + SL + ' turns on a stud end, so there is a stud here; its length is by eye. The page of the block studs, RM917E 14-61, does not mark one in this hole.')
L('br_mount_lower_nut', 'Lower mount nut B (Camry)', a, (m10, 'steel'), at((*SB_, MT)), out=.080, thread=(.010, .00125, .0080), fits='br_mount_lower_stud br_mount_lower', book='brackets/mount_lower_nut_b', fn='The fourth fastening, on a stud of the block.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Torque from Toyota, ' + SL + '.')
L('br_mount_lower_bolt_c', 'Lower mount bolt C', a, (screwbolt(.010, .0230, threaded=.0190, n=20), 'steel'), at((*FOOT, EYEZ + PT)), out=.140, thread=(.010, .00125, .0190), fits='br_mount_lower br_pump_plate', book='brackets/mount_lower_bolt_c', fn='Goes into the upper corner of the lower mount bracket. Here it also holds the foot of the slotted plate.', note='Torque from Toyota, ' + SL + '. The tables on RM915E 03-24 and RM1087E 03-20 name what it joins: the engine mounting bracket and the PS pump bracket, our slotted plate. Length and thread by eye.')

# ---- rubber mount, drawn in its own frame: z is upright in the car, 0 the middle of the stud's hole ----
DR, CR = .0425, .0265                                            # radius of the two drums and of the cup below them
B3 = [polar(.0680, 45), polar(.0500, 140), polar(.0200, 280)]    # its three studs below: one far out on the arm, one behind the drums, one under the cup
bend = lambda r, x, z, a, b, n=6: [(x + r * math.cos(math.radians(q)), z + r * math.sin(math.radians(q))) for q in np.linspace(a, b, n)]
can = turn([(0, -.0150), (.0125, -.0150), (.0125, -.0080), (.0120, -TH / 2), (0, -TH / 2)], n=64)          # short collar against the shelf
can += turn([(0, -.0165), (.0345, -.0165)] + bend(.0060, .0345, -.0225, 90, 0) + [(.0405, -.0345), (DR, -.0345)] + bend(.0080, DR - .0080, -.0225, 0, 90) + [(0, -.0145)], n=96)
stud12 = put(core.zeroed(thread(.012, .00125, -.0150, SF + .0132, 24), .012, .00125), core.in_step(np.eye(4), .00125, F @ RM))
rim_ = [(.0385, -.0520), (.0402, -.0565), (.0416, -.0615), (DR, -.0670), (DR, -.0770)] + bend(.0060, DR - .0060, -.0775, 0, -90)          # the lower drum from its rim down, 2 mm thick
low_ = turn([(.0365, -.0520)] + rim_ + [(CR, -.0835), (CR, -.1160)] + bend(.0020, CR - .0020, -.1160, 0, -90, 3) + [(0, -.1180), (0, -.1160), (CR - .0020, -.1160), (CR - .0020, -.0815)] + bend(.0040, DR - .0060, -.0775, -90, 0) + [(DR - .0020, -.0670), (.0396, -.0615), (.0382, -.0565)], n=96)
arm_ = lambda p, r=.0125: CS.batch_hull([disc(r, p, 32), disc(r, (0, 0), 32)])
sole_ = soft(fillet(merge(disc(CR + .0035, n=96), arm_(B3[0]), arm_(B3[1])), .0200), .0040)          # the strap from above: under the cup and out to two studs
edge2 = sole_ - grow2(sole_, -.0028)
along = lambda q: put(ext(q, -.1, .1, 'xz'), xf((0, 0, 0), R=rot('z', 45)[:3, :3]))          # a wall seen from the side, along the long arm
front2 = plate(edge2 ^ sector(0, .1, 200, 398), -.1257, -.0990, .0004) ^ along([(-.1, -.13), (-.1, -.0990), (.0270, -.0990), (.0360, -.1010), (.0540, -.1165), (.1, -.1165), (.1, -.13)])          # turned up in front, close round the cup and falling along the arm
back2 = plate(edge2 ^ sector(0, .1, 52, 135), -.1215, -.0950, .0004) ^ along([(-.1, -.13), (-.1, -.1080), (-.0100, -.0970), (.0360, -.0970), (.0500, -.1050), (.0720, -.1070), (.0720, -.13)])          # and behind, higher at the cup
foot_ = plate(sole_, -.1215, -.1180, .0006, 3) + plate(edge2, -.1257, -.1180, .0004) + back2 + front2          # one bent strap, its edge turned down all round
sole = [put(core.zeroed(thread(.012, .00125, -.0290, 0, 24), .012, .00125), core.in_step(xf((*p, -.1200)), .00125, F @ RM)) for p in B3] + [Z(p, -.1185, -.1150, .0088, 32) for p in B3[:2]]
gum = turn([(0, -.1160), (CR - .0020, -.1160), (CR - .0020, -.0815)] + bend(.0040, DR - .0060, -.0775, -90, 0) + [(DR - .0020, -.0670), (.0396, -.0615), (.0382, -.0565), (.0365, -.0520), (.0378, -.0500), (.0372, -.0430), (.0380, -.0345), (.0405, -.0345)] + bend(.0060, .0345, -.0225, 0, 90) + [(0, -.0165)], n=96)
L('br_rubber', 'Right rubber mount (Camry)', a, [(can + stud12, 'steel'), (gum, 'rubber'), (U(low_, foot_, *sole), 'steel')], F @ RM, out=mv(0, -.170, .080), via=[mv(*(MW * -.110))], fits='br_mount_lower', book='brackets/mount_rubber_rh', fn='A soft foot between the engine and the van. The rubber keeps the shake of the engine out of the cabin.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Shape from the view of this mount off the frame, RM915E 17-14 (A52016): a flat drum right under the shelf on a collar 7 mm high, a deeper drum below it, a narrower cup, and one bent strap under the cup with the three studs. The picture is drawn at an angle. Its scale comes from the nut above the mount, so all sizes are good to about 10 mm. The drums measure 86 to 92 mm there and are 85 mm wide here, because the head of the lowest bolt of the bracket leaves no room for more. One stud stands far out on the arm of the strap, 68 mm from the middle, one 20 mm from the middle under the cup; the third is hidden behind the drums and is placed by eye. It hangs from the hole in the shelf, so its place is as good as that. The inside is not shown and is drawn as solid rubber.')
L('br_rubber_nut_a', 'Rubber mount top nut (Camry)', a, (hexnut(.012, h=.0110, n=24), 'steel'), F @ RM @ xf((0, 0, SF)), out=mv(*(MW * .060), .080), via=[mv(*(MW * .050))], thread=(.012, .00125, .0090), fits='br_rubber br_mount_lower', book='brackets/mount_rubber_nut_a', fn='Joins the rubber mount to the shelf of the lower bracket.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. Torque from Toyota, ' + SL + '. Thread by eye.')
L('br_rubber_nut_b', 'Rubber mount lower nut (Camry)', a, (hexnut(.012, h=.0110, n=24), 'steel'), [F @ RM @ xf((*p, -.1290), z=(0, 0, -1)) for p in B3], out=mv(0, -.240, .080), via=[mv(*(MW * -.040))], thread=(.012, .00125, .0090), fits='br_rubber', book='brackets/mount_rubber_nut_b', fn='Three nuts hold the mount to the front frame of the van, which is not part of the engine and not shown. The gap above the nuts is where it lies.', note='Not on this van: Toyota’s parts list for the 2003 Sienna has no such part. It belongs to the same engine in the Camry of 2002. The three nuts touch nothing here, because the frame of the van is not modeled. Count and torque from Toyota, ' + SL + '. The size, M12, is read from the picture and the torque: RM915E 17-14 (A52016) draws these nuts as wide as the one on top, and 87 N·m is far too much for M10. No page prints it.')

# ---- upper engine mount: Toyota 12315, cast aluminum. Drawn in u, v, z of casting_rh.py, where the evidence for its place and outline stands ----
WP = .40601                                                      # front of the water pump's two ears, which sit on the long studs
TAIL_Z = .4180                                                   # front of the tail of the pump body, which takes the bolt
one_ = lambda cs: max(cs.simplify(4e-5).to_polygons(), key=len)
at_ = lambda p, a_, b, r, e=.0010, r1=None: scyl((p[0], p[1], a_), (p[0], p[1], b), r, r1, e)
P1Z, P2Z = .4702, .4690                                          # seats of the nut on the left and of the bolt
q1, q2, q3 = C_.H1, C_.H2, C_.H3
(ul, ur), vt, zp = C_.POST_U, C_.POST_V, C_.POST_Z
g = join(splate(one_(C_.LIP), C_.BACK, C_.LIP_Z, 'xy', .0010), splate(one_(C_.RAISED), C_.BACK, C_.FRONT_Z, 'xy', .0014), k=.0012)
g = join(g, slathe([(0, C_.BACK), (.0440, C_.BACK), (.0436, .4672), (.0408, .4716), (.0338, .4800), (.0300, .4824), (.0265, .4832), (0, .4832)], (0, 0, 0), (0, 0, 1), .0012), k=.0030)          # the dish that clears the pump's pulley
g = join(g, at_(q1, WP - .0012, P1Z + .0008, .0100, r1=.0112), at_(q2, TAIL_Z - .0012, P2Z + .0008, .0100, r1=.0112), at_(q3, WP - .0012, .4650, .0104), at_(q1, C_.BACK, P1Z + .0008, .0124), at_(q2, C_.BACK, P2Z + .0008, .0124), at_(q3, C_.BACK, .4648, .0128), k=.0025)
wall = splate([(ul - .0090, C_.WALL_V[0]), (ur + .0090, C_.WALL_V[0]), (ur + .0090, C_.WALL_V[1]), (ul - .0090, C_.WALL_V[1])], .4630, .5335, 'xy', .0014)
g = join(g, wall, k=.0050)
for u in (ul, ur):                                                # a post: the screwed boss in front, a dome behind it, and the web that carries both
    g = join(g, scyl((u, .0110, zp), (u, vt + .0010, zp), .0118, None, .0016), scyl((u, .0180, zp - .0290), (u, vt - .0010, zp - .0270), .0125, .0105, .0040), sbox((u, .0290, zp - .0290), (.0150, .0200, .0560), .0030), k=.0040)
rib = lambda u0, u1, v0, v1, z0, z1, w=.0026: [srod((u0, v0, z0), (u1, v1, z1), w), srod((u0, v0, z0 - .018), (u1, v1, z1 - .002), w), srod((u0, v0, z0 - .034), (u1, v1, z1 - .003), w)]
web = lambda u0, u1, v0, v1, z0, z1: meet(splate([(u0 - .0026, v0), (u0 + .0026, v0), (u1 + .0026, v1), (u1 - .0026, v1)], .4625, z0 + .002, 'xy', .0010), splate([(v0, .4600), (v1, .4600), (v1, z1), (v0, z0)], min(u0, u1) - .02, max(u0, u1) + .02, 'yz', .0010), k=.0010)
g = join(g, web(ul + .0020, q1[0], .0200, q1[1] + .0060, .5120, .4712), web(ur - .0060, q2[0] - .0010, .0200, q2[1] + .0060, .5120, .4712), k=.0035)
skirt = lambda q, z0, w: splate(strap([(*p, 0) for p in q], w).to_polygons()[0], z0, .4630, 'xy', .0012)
left_ = C_.ph((62, 250), (50, 330), (62, 400), (92, 445))
leg_ = C_.ph((930, 770), (1010, 752), (1090, 735), (1150, 690), (1185, 625))
g = join(g, skirt(left_, .4365, .0030), at_(C_.ph((112, 300))[0], .4365, .4630, .0088), k=.0040)
g = join(g, meet(skirt(leg_, .4210, .0032), cut(sbox((.0550, -.0400, .4450), (.0900, .0600, .0400), .002), scyl((.0300, -.0520, .4150), (.0560, -.0420, .4150), .0170, None, .001), k=.0010), k=.0010), k=.0040)          # curved leg beside the bolt
g = join(g, at_(C_.EAR_P, .4614, .4650, .0068), k=.0015)
g = cut(g, slathe([(0, .3950), (.0392, .3950), (.0392, .4600), (.0384, .4655), (.0310, .4760), (.0265, .4790), (0, .4790)], (0, 0, 0), (0, 0, 1), .0010), k=.0008)
up = faced(cast(g, .0008, .00005), 'alu_rough', [Z(p, .38, z, .0140, 40) for p, z in ((q1, WP), (q3, WP), (q2, TAIL_Z))], Z(q1, P1Z, .5000, .0118, 44), Z(q2, P2Z, .5000, .0118, 44), Z(q3, P2, .4730, .0128, 44), [Z(p, .38, .50, .0046) for p in (q1, q2, q3)],
           [cyl((u, vt, zp), (u, vt + .01, zp), .0135, n=44) for u in (ul, ur)], Z(C_.EAR_P, .45, .48, .0031), cyl((.0105, .02, .5050), (.0105, .05, .5050), .0036, n=24), holes=[put(tapped(.010, .0270), xf((u, vt, zp), z=(0, 1, 0))) for u in (ul, ur)] + [plate([(.0652, -.0135), (.0652, .0165), (.0710, .0182), (.0800, .0228), (.1000, .0340), (.1120, .0340), (.1120, -.0135)], P2, .4748, .0002), box((0, 0, C_.BACK - .0015), (.0800, .1100, .0030)) ^ U([box((q[0], q[1], .46), (.0300, .0300, .02)) for q in ((.0160, .0390), (-.0100, -.0420), (.0060, .0420), (-.0160, -.0370))])], n=52000)          # room for alternator bracket No. 2, and 1 mm of air to the timing belt
up = [(put(m, C_.TO_F), k) for m, k in up]
L('br_mount_upper', 'Upper engine mount bracket', a, up, F, out=mv(0, .060, .160), via=[mv(0, 0, .100)], fits='pump_body stud_m8_front', src='pho', book='brackets/mount_bracket_upper', fn='Stands across the timing belt on two studs and one bolt. Its two posts carry engine mounting bracket No. 2, and with it the control rod that keeps the top of the engine from rocking. It must come off to change the timing belt.', note='Shape from two dealer photos of this very part, 12315-0A010 and its successor 12315-20020. Its place follows from three things that agree to about 3 mm: the two long studs of the block, the dish round the water pump and the screw in Toyota’s front view (RM915E 14-141), and the tapped tail of the pump body. The posts are 112 mm apart like the holes of bracket No. 2. Depth, walls and the ribs behind it are by eye. What the small ear at the side holds is not shown anywhere.')
L('br_mount_upper_bolt', 'Upper mount bolt', a, (screwbolt(.008, .0620, threaded=.0220, n=18), 'steel'), F @ C_.TO_F @ xf((*q2, P2Z)), out=mv(0, .060, .260), via=[mv(0, 0, .120)], thread=(.008, .00125, .0105), fits='pump_body br_mount_upper', book='brackets/mount_bracket_upper_bolt', fn='Goes through the bracket into the tail of the water pump body.', note='The screw shows on RM915E 14-141, below the stud beside the alternator. Torque from Toyota. Size from that torque; length follows the parts.')
L('br_mount_upper_nut', 'Upper mount nut', a, (hexnut(.008, h=.0080, n=18), 'steel'), at((*M8S[1], P1Z), x=polar(1, 0, 0)), out=mv(0, .060, .250), via=[mv(0, 0, .120)], thread=(.008, .00125, .0065), fits='stud_m8_front br_mount_upper', book='brackets/mount_bracket_upper_nut', fn='Holds the upper bracket on a stud of the block.', note='Torque from Toyota. The other long stud carries the nut of alternator bracket No. 2, which presses on the same casting.')

linked(a, 'belt_gen belt_ps pump_plate')

# ---- order ----
Q = 'RM915E '
step(a, ['br_gen_bolt_b', 'br_gen_bolt_b_washer'], 'Loosen the pivot bolt of the alternator and take out its lock bolt.', back='Pull the belt tight with the adjusting screw, then tighten the lock bolt after the pivot bolt.', tool='12 mm socket', torque=(18,), src=Q + '14-141, 14-168', apart=True)
step(a, 'br_belt_gen', 'Turn the adjusting screw back, swing the alternator in and lift off the outer belt.', back='Lay the belt round crankshaft, compressor and alternator, each rib in its groove.', care='If it goes on again, mark which way it runs.', src=Q + '14-141')
step(a, ['br_pump_bolt_b', 'br_pump_washer'], 'Loosen the pivot bolt of the pump and take out its lock bolt with the wide washer.', back='Pull the pump back until its belt is tight, then tighten lock bolt and pivot bolt in that order.', tool='14 mm socket', torque=(43,), src=Q + '14-152, 14-168', apart=True)
step(a, 'br_belt_ps', 'Swing the pump in and lift off the inner belt.', back='Lay the belt round crankshaft and pump.', src=Q + '14-152')
step(a, 'br_screw', 'Turn the adjusting screw out of its block.', back='Screw it through the bent end into the block, a few turns only.', tool='12 mm socket', src=Q + '14-168')
step(a, 'br_block', 'Take the block off the bar.', back='Set the block over the slot.', src=Q + '14-168')
step(a, ['br_gen_bolt_a', 'br_gen_washer'], 'Pull out the pivot bolt. The alternator comes off with it.', back='Hang the alternator on bracket No. 1 and push the pivot bolt through.', tool='14 mm socket', torque=(58,), care='Hold the alternator while the bolt comes out.', src=Q + '14-141, 14-151', apart=True)
step(a, 'br_gen_2_nut', 'Undo the nut of alternator bracket No. 2.', back='Tighten the nut.', tool='12 mm socket', torque=(28,), src=Q + '14-151')
step(a, 'br_gen_2', 'Pull bracket No. 2 off its stud, then slide it out to the front, past the post of the mount bracket.', back='Slide the bracket in from the front and set it on its stud.', src=Q + '14-151')
step(a, 'br_bar_bolt_c', 'Take out the small bolt of the wiring clamp.', back='Fit the wiring clamp with its bolt.', tool='10 mm socket', torque=(8,), src=Q + '14-151, 14-168')
step(a, 'br_bar_bolt_b', 'Take out the bolt that ties the bar to its bracket.', back='Fit the bolt at the front end of the bar.', tool='12 mm socket', torque=(18,), src=Q + '14-151, 14-168')
step(a, 'br_bar_nut', 'Undo the two nuts of the adjusting bar.', back='Tighten the two nuts.', tool='14 mm socket', torque=(43,), src=Q + '14-151, 14-168')
step(a, 'br_bar', 'Lift off the adjusting bar.', back='Set the bar on its two studs.', src=Q + '14-151')
step(a, 'br_link_nut', 'Undo the nut of the bar bracket.', back='Tighten the nut.', tool='12 mm socket', torque=(26,), src=Q + '14-168, 17-12')
step(a, 'br_link_bolt', 'Pull out the long bolt of the bar bracket. It also holds the compressor.', back='Push the bolt through bracket and compressor and tighten it.', tool='12 mm socket', torque=(25,), src=Q + '14-168, 17-12')
step(a, 'br_link', 'Take off the bar bracket.', back='Set the bar bracket on the stud of the compressor bolt.', src=Q + '17-12')
step(a, ['br_comp_stud_bolt', 'br_comp_low_bolt'], 'Take out the three bolts of the compressor and lift it off.', back='Hold the compressor against its bracket and fit the three bolts.', tool='12 mm socket', torque=(25,), care='Support the compressor. Its hoses can stay on.', src=Q + '17-13')
step(a, 'br_comp_bolt', 'Undo the two bolts of the compressor bracket.', back='Tighten the two bolts.', tool='12 mm socket', torque=(25,), src=Q + '17-14, 14-155')
step(a, 'br_comp', 'Take off the compressor bracket.', back='Hold the bracket against the block.', src=Q + '17-14')
step(a, 'br_gen_1_nut', 'Undo the three nuts of alternator bracket No. 1.', back='Tighten the three nuts.', tool='14 mm socket', torque=(58,), src=Q + '14-155')
step(a, 'br_gen_1', 'Slide bracket No. 1 off its studs.', back='Set the bracket on its three studs.', src=Q + '14-155')
step(a, 'br_pump_bolt_a', 'Pull out the pivot bolt of the pump. The pump comes off with it.', back='Hang the pump on its bracket and push the pivot bolt through.', tool='14 mm socket', torque=(43,), care='Support the pump. Its hoses can stay on.', src=Q + '14-152, 14-168')
step(a, 'br_mount_lower_bolt_c', 'Take out bolt C at the foot of the slotted plate.', back='Tighten bolt C.', tool='14 mm socket', torque=(43,), src=Q + '17-19')
step(a, 'br_pump_plate', 'Take off the slotted plate.', back='Stand the plate on its foot.', src=Q + '14-168')
step(a, ['br_pump_bracket_bolt', 'br_pump_bracket_bolt_low'], 'Undo the three bolts of the pump bracket.', back='Tighten the three bolts.', tool='14 mm socket', torque=(32,), src=Q + '14-164, 14-166')
step(a, 'br_pump_bracket', 'Take the pump bracket off the rear head.', back='Hold the pump bracket against the rear head.', src=Q + '14-164')
step(a, 'br_rubber_nut_a', 'With the engine hanging from the hoist, undo the top nut of the rubber mount.', back='Tighten the top nut.', tool='17 mm socket', torque=(95,), src=Q + '17-19')
step(a, 'br_rubber_nut_b', 'Undo the three nuts below.', back='Tighten the three nuts.', tool='17 mm socket', torque=(87,), src=Q + '17-19')
step(a, 'br_rubber', 'Lower the rubber mount out of the bracket.', back='Push its stud up through the shelf of the bracket.', src=Q + '17-19')
step(a, ['br_mount_lower_bolt', 'br_mount_lower_bolt_long', 'br_mount_lower_nut'], 'Undo the three bolts and the nut of the lower mount bracket.', back='Tighten the three bolts and the nut.', tool='14 mm socket', torque=(54,), src=Q + '17-19')
step(a, 'br_mount_lower', 'Take the lower mount bracket off the block.', back='Set the bracket on its stud.', src=Q + '17-19')
step(a, 'br_mount_lower_stud', 'Turn the stud out of the block, only if the block is being changed.', back='Turn the stud into the block.', tool='Stud puller', src=SL)
step(a, ['br_mount_upper_nut', 'br_mount_upper_bolt'], 'Undo the nut and the bolt of the upper mount bracket.', back='Tighten the nut and the bolt.', tool='12 mm socket', torque=(28,), src=Q + '03-18')
step(a, 'br_mount_upper', 'Pull the upper mount bracket straight off its studs. Now the timing belt can come off.', back='Set the bracket on its studs.', src=Q + '03-18')

# These screws are turned about their own axis until their thread runs in step with the hole or stud they sit on, which belongs to another module or is cut in step above.
core.mesh_up(__name__, only='br_comp_bolt br_comp_stud_bolt br_comp_low_bolt br_link_bolt br_link_nut br_pump_bracket_bolt br_pump_bracket_bolt_low br_mount_lower_bolt br_mount_lower_bolt_long br_mount_lower_stud br_mount_lower_nut br_mount_lower_bolt_c br_rubber_nut_a br_rubber_nut_b br_bar_bolt_b br_bar_bolt_c br_gen_1_nut br_gen_2_nut br_bar_nut br_mount_upper_nut br_mount_upper_bolt br_gen_bolt_b')


def moves(say=print):
    """Swing alternator and pump through their whole slots and see that bolts and pieces pass, that each belt is tight inside its slot, and that every bolt has metal round its thread. Returns what does not work."""
    bad = []
    own = shapes(F, [i for i, p in PIECE.items() if p['asm'] == a and not i.startswith('br_belt')])
    turn_ = lambda m, c, q: m.translate([-float(c[0]), -float(c[1]), 0]).rotate([0, 0, float(q)]).translate([float(c[0]), float(c[1]), 0])
    for word, asm_, piv, bolt, grips, ride, loose, slot_, ends_, tight in (
            ('alternator', 'alternator', PA, 'br_gen_bolt_a', 'alt_bush', ('br_gen_bolt_b', 'br_gen_bolt_b_washer', 'br_block'), ('br_screw', 'br_gen_washer'), 'br_bar', (SLOW - now, FAST - now), lambda q: loop([GEN[0], GEN[1], (*(PA + rot('z', q)[:2, :2] @ (ALT - PA)), .0281)])[2]),
            ('pump', 'ps_pump', PP, 'br_pump_bolt_a', 'ps_rear_bracket', ('br_pump_bolt_b', 'br_pump_washer'), (), 'br_pump_plate', (TIGHT - P0_, SLACK - P0_), lambda q: loop([STE[0], (*about(PUMP, q), STE[1][2])])[2])):
        unit_ = shapes(F, [i for i, p in PIECE.items() if p['asm'] == asm_])
        rest = {i: v for i, v in own.items() if i not in ride + loose}
        for q in np.linspace(*ends_, 7):
            for i, v in {**unit_, **{k: own[k] for k in ride}}.items():
                for m in v:
                    m = turn_(m, piv, q)
                    for j, w in rest.items():
                        if (i in ride and j not in (slot_, bolt)) or (j == bolt and i == grips):
                            continue
                        x = sum(shared(m, n) for n in w)
                        if x > (.5 if i in ride else 1.):
                            bad.append('%s swung %.1f degrees: %s cuts %s by %.1f mm3' % (word, q, i, j, x))
        for i in PIECE[bolt]['fits'] - {grips}:
            if i in {**unit_, **own} and (x := max(shared(own[bolt][0], m) for m in {**unit_, **own}[i])) > .5:
                bad.append('%s: its pivot bolt cuts %s by %.1f mm3' % (word, i, x))
        l0, l1, ln = tight(ends_[0]), tight(ends_[1]), tight(0)
        if not min(l0, l1) + .004 < ln < max(l0, l1) - .004:
            bad.append('%s: its belt is not tight inside the slot' % word)
        say('  %s swings %.0f degrees in its slot; its belt can be %.0f to %.0f mm long and is %.0f' % (word, ends_[1] - ends_[0], 1000 * min(l0, l1), 1000 * max(l0, l1), 1000 * ln))
    # what is screwed into the block or the head, or right through a piece, is looked at by the thread test of labtool
    return bad + grip('brackets', skip=('br_comp_bolt', 'br_pump_bracket_bolt', 'br_pump_bracket_bolt_low', 'br_mount_lower_bolt', 'br_mount_lower_bolt_long', 'br_mount_lower_stud', 'br_rubber', 'br_screw'))
