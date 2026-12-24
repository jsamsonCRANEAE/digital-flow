"""Belts, brackets and mounts on the belt end of the engine. Everything is placed by what it joins: the studs and holes of the block and the rear head, and the ears of the alternator, the pump and the compressor.

Drawn in the frame F: the crankshaft is the origin, x points to the front of the van, y up, z along the crank toward the belts, so F is what Toyota's front views show, less the lean of the engine.
No size of these pieces is printed. Outlines come from Toyota's pictures in RM915E (14-141, 14-151, 14-155, 14-156, 14-168, 17-12 to 17-19) where a piece is drawn square on, and are by eye where it is not; every note says which."""
from acc_tools import *
import alternator as AL, compressor as CO, ps_pump as PS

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
PUMP, PP, PL = into(PS.S, (0, 0, 0))[:2], into(PS.S, (*PS.SLOT, 0))[:2], into(PS.S, (*PS.LOCK, 0))[:2]       # pump: shaft, pivot bolt, lock bolt
COMP = into(CO.S, (0, 0, 0))[:2]
EAR = {k: (*into(CO.S, (0, y, z))[1:], into(CO.S, (x0, 0, 0))[0], into(CO.S, (x1, 0, 0))[0]) for k, (y, z, x0, x1) in CO.EARS.items()}       # y, z and both faces of each ear of the compressor
WIDE, SMALL = .4997, .4785                                       # middle of the two belts

# ---- belts ----


def loop(circles, step_=7.):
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
    prof = ribs + [(w + .0002, .0010), (w + .0002, .0024), (w - .0004, .0028), (-w + .0004, .0028), (-w - .0002, .0024), (-w - .0002, .0010)]
    k = len(prof)
    v = np.array([(*(q + m * h), z + s) for q, m in zip(P, N) for s, h in prof])
    f = []
    for i in range(len(P)):
        for j in range(k):
            q0, q1, q2, q3 = i * k + j, i * k + (j + 1) % k, (i + 1) % len(P) * k + j, (i + 1) % len(P) * k + (j + 1) % k
            f += [(q0, q1, q3), (q0, q3, q2)]
    m = solid(v, np.array(f))
    return m if m.volume() > 0 else solid(v, np.array(f)[:, ::-1])


GEN = [(0, 0, .0769), (*COMP, .0575), (*ALT, .0281)]
STE = [(0, 0, .0694), (*PUMP, .0525)]
PULL = 'crank_pulley alt_pulley ac_rotor'
L('br_belt_gen', 'Alternator and compressor belt', a, (ribbed(GEN, WIDE, 6), 'belt'), F, out=mv(0, 0, .30), fits=PULL, flex=PULL, src='der', fn='Runs from the crankshaft round the compressor and the alternator.', note='Six ribs, 3.56 mm apart, the standard spacing of this kind of belt. It is %.0f mm long on the line of the pulley crests, as the three pulleys stand on RM915E 14-141. Shops list a 1036 mm belt for the Camry, Avalon and Solara with this engine; that is not proven for the Sienna and was not used to place anything.' % (loop(GEN)[2] * 1000))
L('br_belt_ps', 'Power steering belt', a, (ribbed(STE, SMALL, 4), 'belt'), F, out=mv(0, 0, .22), fits='crank_pulley ps_pulley', flex='crank_pulley ps_pulley', src='der', fn='Runs from the crankshaft to the power steering pump.', note='Four ribs, 3.56 mm apart. %.0f mm long on the line of the pulley crests.' % (loop(STE)[2] * 1000))

# ---- alternator: bracket No. 1, the pivot, bracket No. 2 ----
B1 = .4321                                                       # where the nuts of bracket No. 1 sit
hub = scyl((*PA, .3970), (*PA, .4490), .0125, None, .0010)
nrm = lambda p, q: core.unit(V(p[1] - q[1], q[0] - p[0]))         # square to the line from p to q
KNEE = V(.1500, .1080)                                             # the lower arm goes straight down and then bends back to its stud; the oil pressure switch sits in that corner (RM915E 17-10)
arm = lambda p, q, w0, w1: [p - w0 * nrm(p, q), q - w1 * nrm(p, q), q + w1 * nrm(p, q), p + w0 * nrm(p, q)]
g = join(hub, [SZ(p, FACE - .0015, B1 + .0015, .0128) for p in (S1, S2, S3)], [splate(arm(p, q, u, w), .4040, .4240, 'xy', .0025) for p, q, u, w in ((S1, S2, .0105, .0105), (S2, KNEE, .0085, .0085), (KNEE, S3, .0085, .0090), (S2, PA, .0110, .0105))],
         [SZ(KNEE, .4040, .4240, .0085)], [splate(arm(p, q, .0026, .0026), .4010, .4275, 'xy', .0012) for p, q in ((S2, PA), (KNEE, PA), (S2, KNEE), (KNEE, S3))], splate([KNEE, S2, PA], .4100, .4165, 'xy', .0015), k=.0035)
one = faced(cast(g, .0007, .00002), 'alu_rough', [box((*p, FACE - .0100), (.03, .03, .0200)) for p in (S1, S2, S3)], [Z(p, B1, B1 + .02, .0119, 40) for p in (S1, S2, S3)], Z(PA, .4479, .46, .0135, 40), Z(PA, .38, .3980, .0135, 40), [Z(p, .38, .46, .0053) for p in (S1, S2, S3, PA)], n=30000)
L('br_gen_1', 'Alternator bracket No. 1', a, one, F, out=0, fits='block stud_m10 alt_frame_front alt_frame_rear alt_bush', fn='Sits on three studs of the block and carries the alternator on its long pivot bolt.', book='brackets/gen_bracket_1', note=EYE + 'RM915E 14-155 shows a cast bracket with three round bosses and a thick arm, drawn at an angle, and 17-10 the lower arm with its bend. Its place follows from the three studs and the two ears of the alternator.')
m10 = hexnut(.010, h=.0098, n=20)
L('br_gen_1_nut', 'Bracket nut', a, (hexnut(.010, h=.0080, n=20), 'steel'), [at((*p, B1), x=polar(1, 180, 0)) for p in (S1, S2, S3)], out=.050, thread=(.010, .00125, .0065), fits='stud_m10 br_gen_1', book='brackets/gen_bracket_1_nut', fn='Three nuts hold bracket No. 1.', note='Torque from Toyota, RM915E 14-155. Count from the three bosses and the three studs of the block.')
P2 = .4640                                                       # front face of the alternator's front ear
two = plate(soft(fillet(merge(CS.batch_hull([disc(.0095, M8S[0], 32), disc(.0125, PA + V(-.030, -.0030), 32)]), CS.batch_hull([disc(.0140, PA, 40), disc(.0125, PA + V(-.030, -.0030), 32)])), .010), .0015) - disc(.0046, M8S[0], 28) - CS.batch_hull([disc(.0054, PA, 28), disc(.0054, PA + V(.02, -.0060), 28)]), P2, P2 + .0040, .0005, 2)
lip = place(rbox((0, 0, 0), (.0300, .0030, .0140), .0010, 6), (*(PA + V(-.030, .0098)), P2 + .0070), rot('z', 9.2))
L('br_gen_2', 'Alternator bracket No. 2', a, (two + lip, 'dark_steel'), F, out=mv(0, .030, .070), fits='br_mount_upper stud_m8_front alt_frame_front', book='brackets/gen_bracket_2', fn='A flat brace from the front ear of the alternator to a stud of the block. Its forked end slips behind the head of the pivot bolt.', note='A bent plate with a hole, a fork and a turned-up edge, as on RM915E 14-151. Its length comes from the stud and the ear; width and thickness by eye.')
L('br_gen_2_nut', 'Bracket No. 2 nut', a, (hexnut(.008, h=.0080, n=18), 'steel'), at((*M8S[0], P2 + .0040), x=polar(1, -60, 0)), out=.110, thread=(.008, .00125, .0065), fits='stud_m8_front br_gen_2', book='brackets/gen_bracket_2_nut', fn='Holds bracket No. 2 on its stud.', note='Torque from Toyota.')
L('br_gen_washer', 'Pivot washer', a, (washer(.0054, .0125, .0030), 'steel'), at((*PA, P2 + .0040)), out=.110, fits='br_gen_2 br_gen_bolt_a', book='brackets/gen_washer', fn='Thick washer under the head of the pivot bolt.', note='Shown on RM915E 14-151. Size by eye.')
L('br_gen_bolt_a', 'Alternator pivot bolt', a, (screwbolt(.010, .0970, threaded=.0260, n=20), 'steel'), at((*PA, P2 + .0070), x=polar(1, 60, 0)), out=.190, thread=(.010, .00125, .0110), fits='alt_bush br_gen_1 br_gen_2 alt_frame_front alt_frame_rear', src='der', book='brackets/gen_bolt_a', fn='The alternator swings about it while the belt is set.', note='Torque from Toyota: 58 N·m on RM915E 14-141 and 03-19; the picture on 14-151 prints 56. Its length, 97 mm, is what the ears and the bracket call for. Thread by eye.')

# ---- adjusting bar ----
BAR, THK = B1 + .0080, .0055                                           # it lies on two of the three nuts and touches the lower ear of the alternator
L_ = lambda *q: A62(*[(x / 3 + 560, y / 3 + 380) for x, y in q])
R_ = lambda *q: A62(*[(x / 2 + 880, y / 2 + 300) for x, y in q])
edge = L_((380, 140), (355, 200), (325, 330), (300, 365), (240, 390), (212, 440), (210, 500)) + [V(.1155, .1010), V(.1120, .0915), V(.1125, .0840), V(.1165, .0772)] + L_((820, 895), (1300, 966)) + R_((440, 850), (835, 880), (893, 855), (915, 795), (900, 740), (868, 690), (860, 640), (880, 580), (930, 520), (820, 395), (745, 520), (605, 655), (520, 680), (420, 665)) + L_((1400, 670), (1130, 520), (690, 245), (650, 215), (560, 150), (520, 115), (465, 105))
field = L_((670, 330), (1080, 590), (1530, 800), (1600, 870), (1590, 940), (1520, 970), (620, 765), (540, 700), (415, 490))
window = L_((725, 480), (790, 510), (1165, 740), (1165, 780), (1130, 795), (1000, 790), (680, 705), (625, 650), (625, 610), (675, 500))
END_B, BOLT_C = R_((829, 793))[0], V(.1246, .1136)               # end bolt and small bolt
RL, now = np.linalg.norm(LB - PA), math.degrees(math.atan2(*(LB - PA)[::-1]))
SLOW, FAST = now - 6.0, now + 8.0                                # ends of the slot, in degrees round the pivot; the drawn setting is `now`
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
L('br_bar', 'Alternator adjusting bar', a, [(flat, 'dark_steel'), (place(hexnut(.006, h=.0055, flange=False, n=14), (*BOLT_C, BAR), rot('x', 180)), 'steel')], F, out=mv(.010, 0, .100), src='der', fits='br_gen_1_nut alt_frame_front stud_m10 br_link', book='brackets/adjusting_bar', fn='The lower ear of the alternator slides along its curved slot. A screw at its bent end pulls the belt tight.', note='Outline, window, sunk field, bent end and holes are measured on Toyota’s front view (RM915E 14-141), good to about 3 mm; the edge beside the lower nut is moved out 3 mm so that the nut sits on metal. The slot is hidden there: it is an arc round the pivot bolt, and its length, %.0f mm, is by eye. Thickness by eye.' % (math.radians(FAST - SLOW) * RL * 1000))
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
shape = [(.1600, .0880), (.1605, .0480), (.1590, .0300), (.1580, .0130), (.1525, 0.), (.1470, -.0150), (.1452, -.0264), (.1470, -.0400), (.1525, -.0550), (.1575, -.0660), (.1583, -.0720), (.1583, -.0946), (.1435, -.0946), (.1425, -.0700), (.1385, -.0520), (.1372, -.0264), (.1385, -.0050), (.1430, .0150), (.1450, .0450), (.1450, .0880)]
shape = [tuple(q[:2]) for side in (shape[:11], shape[12:]) for q in catmull([(*q, 0) for q in side], 6)]
legs = [splate(shape, *q, 'xy', .0016) for q in ((.3385, .3625), (.4168, .4393))]
rail = lambda y, h, x0, x1: sbox(((x0 + x1) / 2, y, .3885), (x1 - x0, h, .1000), .002)
g = join(legs, sbox((.1555, .0670, .4040), (.0110, .0420, .0690), .003), sbox((.1430, .0670, .3525), (.0135, .0420, .0290), .003), rail(.0060, .0120, .1475, .1560), rail(-.0855, .0170, .1440, .1560), rail(.0420, .0080, .1520, .1600),
         [SX(EAR[k][0], EAR[k][1], FT[k] - .0200, FT[k] + .0012, .0108) for k in ('top_front', 'top_rear')], [sbox((FT[k] - .0070, EAR[k][0] + .0010, EAR[k][1]), (.0160, .0180, .0200), .002) for k in ('low_front', 'low_rear')], k=.0032)
g = cut(g, SZ((.1353, 0), .39, .4245, .0088), [splate([(.1300, -.0705), (.1425, -.0828), (.1555, -.0925), (.1640, -.0943), (.1640, -.1000), (.1300, -.1000)], *q, 'xy', .0008) for q in ((.3300, .3522), (.4105, .4240))])      # room for a bolt of the oil pump and for two bosses of the oil pan
cuts = [box((x - .0100, .0660, z), (.0200, .0480, w)) for x, z, w in ((.1500, .3947, .0645), (.1360, .3455, .0340))]
face = [box((FT[k] + .0100, EAR[k][0], EAR[k][1]), (.0200, .024, .024)) for k in EAR] + [X(p[0], p[1], x + .0100, x + .04, .0100) for p, x in HOLES] + [box((.15, -.1000, .39), (.06, .0110, .12))]
vent = [ext(soft(outline([(-.0550, z - .0050), (-.0550, z + .0050), (-.0690, z + .0050), (-.0690, z - .0050)]), .0015), .13, .17, 'yz') for z in (.3505, .4305)]
seat = [put(tapped(.008, .0150, n=18), xf((FT[k], *EAR[k][:2]), z=(1, 0, 0))) for k in EAR]
L('br_comp', 'Compressor bracket', a, faced(cast(g, .0011, .00004) - U(vent), 'alu_rough', cuts, face, [X(*p, .12, .18, .0044) for p, _ in HOLES], holes=seat, n=40000), F, out=mv(.020, -.090, 0), fits='block', book='brackets/comp_bracket_1', fn='Carries the compressor on the front of the block.', note='Its shape follows RM915E 14-155 and 17-14, drawn at an angle: a tall curved plate with a step between its two bolts, two windows, two round bosses above and two pads below. Place and the four threads follow from the block and the ears of the compressor. Thickness and windows by eye.')
L('br_comp_bolt', 'Compressor bracket bolt', a, (screwbolt(.008, .0260, threaded=.0180, n=18), 'steel'), [at((x + .0100, *p), z=(1, 0, 0)) for p, x in HOLES], out=mv(.080, -.090, 0), via=[mv(.060)], thread=(.008, .00125, .0150), fits='block br_comp', book='brackets/comp_bracket_1_bolt', fn='Two bolts hold the bracket to the block.', note='Count and place from RM915E 17-14, torque from 14-155.')
HH = .0078
long_ = U(screwbolt(.008, .0688, threaded=.0170, h=HH, grade=False, n=18), thread(.008, .00125, HH - .0004, HH + .0190, 18), cyl((0, 0, HH - .002), (0, 0, HH), .0034, n=18))
L('br_comp_stud_bolt', 'Compressor bolt with stud', a, (long_, 'steel'), [at((EAR[k][3], *EAR[k][:2]), z=(1, 0, 0)) for k in ('top_front', 'top_rear')], out=mv(.140, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0140), fits='br_comp ac_front_cylinder ac_rear_housing', book='brackets/comp_bolt', src='der', fn='The two upper bolts of the compressor. A stud grows out of each head; the front one carries the bar bracket.', note='Drawn with a stud on RM915E 14-151 and 17-13. Length as the ears of the compressor call for.')
low = screwbolt(.008, .0730, threaded=.0170, n=18)
L('br_comp_low_bolt', 'Lower compressor bolt', a, (low, 'steel'), at((EAR['low_rear'][3], *EAR['low_rear'][:2]), z=(1, 0, 0)), out=mv(.140, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0120), fits='br_comp ac_rear_housing', book='brackets/comp_bolt', src='der', fn='Holds the lower rear ear of the compressor.', note='Place from RM915E 17-13. Length as the ear calls for.')

# ---- bar bracket ----
tf, lf = EAR['top_front'], EAR['low_front']
XT, XL, ZP = tf[3] + HH, lf[3], BAR - .0030                      # its two folded faces, and the back of its flat
hollow = disc(.0520, COMP, 64)
upper = outline([(XT, .0100), (XT, .0185), (.2480, .0185), (.2610, .0150), (.2720, .0110), (.2880, .0110)] + [tuple(END_B + polar(.0108, q)) for q in range(100, -60, -20)] + [(.2860, -.0200), (.2350, -.0200), (.2350, .0100)]) - hollow
lower = outline([(.2880, -.0170), (.2800, -.0290), (.2330, -.0950), (XL, -.0950), (XL, -.0720), (.2350, -.0600), (.2350, -.0170)]) - hollow
g = plate(soft(upper, .002) - disc(.0046, END_B, 28), ZP, BAR, .0004) + plate(soft(lower, .002), ZP + .0052, BAR + .0052, .0004)
g += place(rbox((0, 0, 0), (.0330, .0032, .0082), .0010, 6), (.2665, -.0185, BAR + .0011))
g += rbox((XT + .0015, .0245, tf[1] + .0016), (.0030, .0290, .0166), .0012, 8) + rbox((XL + .0015, -.0835, lf[1] + .0015), (.0030, .0225, .0215), .0012, 8)
g -= U(X(*tf[:2], XT - .01, XT + .01, .0046), X(*lf[:2], XL - .01, XL + .01, .0046), Z((.2800, -.0060), .42, .45, .0040), box((XT - .0200, 0, .43), (.0400, .2, .1)) ^ box((XT, .03, .43), (.09, .0410, .1)))
L('br_link', 'Adjusting bar bracket', a, [(g, 'dark_steel'), (place(hexnut(.008, h=.0065, flange=False, n=18), (*END_B, ZP), rot('x', 180)), 'steel')], F, out=mv(.190, -.090, 0), fits='br_bar br_comp_stud_bolt ac_front_cylinder', src='der', book='brackets/adj_bar_bracket', fn='Ties the front end of the adjusting bar to the compressor, so the bar cannot shake.', note='A folded plate on two bolts of the compressor with a welded nut for the bar and one more hole, as on RM915E 17-12 and 14-168. Its three holes follow from what it joins; outline and folds by eye.')
L('br_link_nut', 'Bar bracket nut', a, (hexnut(.008, h=.0075, n=18), 'steel'), at((XT + .0030, *tf[:2]), z=(1, 0, 0)), out=mv(.240, -.090, 0), via=[mv(.060)], thread=(.008, .00125, .0060), fits='br_comp_stud_bolt br_link', book='brackets/adj_bar_bracket_nut', fn='Holds the bar bracket on the stud of the front compressor bolt.', note='Torque from Toyota, RM915E 14-168.')
L('br_link_bolt', 'Bar bracket bolt', a, (screwbolt(.008, .0760, threaded=.0170, n=18), 'steel'), at((XL + .0030, *lf[:2]), z=(1, 0, 0)), out=mv(.250, -.090, 0), via=[mv(.110)], thread=(.008, .00125, .0120), fits='br_comp br_link ac_front_cylinder', src='der', book='brackets/adj_bar_bracket_bolt', fn='Goes through the bar bracket and the lower front ear of the compressor into the compressor bracket.', note='Place and torque from Toyota, RM915E 14-168.')

# ---- power steering pump: bracket on the rear head ----
T0, T1, EYEZ = (into(PS.S, (0, 0, z))[2] for z in (PS.EAR, PS.STOP, PS.EYE_))                                  # the bracket fills the gap between the pump's ear and its open hook; front face of the pump's eye
about = lambda p, q: PP + rot('z', q)[:2, :2] @ (V(*p[:2]) - PP)             # a point of the pump when it is swung q degrees
by = lambda x, y: tuple(PP + V(x, y))                                         # a point beside the pivot
HEAD = (-.2430, .2320, .4050, .0110), (-.2360, .2315, .3460, .0110), (-.1960, .1630, .3890, .0090)           # pads of the head: x, y, z, and how thick the bracket is there
g = join([SX(y, z, x - t - .0012, x + .0012, r) for (x, y, z, t), r in zip(HEAD, (.0125, .0125, .0104))], SZ(PP, T0 - .0012, T1 + .0012, .0107),
         cut(join(splate([(-.2580, .2395), (-.2538, .2438), (-.2438, .2280), (-.2350, .2125), by(.0079, .0030), by(.0044, -.0070), by(-.0056, -.0050), by(-.0141, .0060), (-.2560, .2150)], .3850, .4215, 'xy', .0022), sbox((-.2500, .2330, .3755), (.0085, .0180, .0600), .0022), k=.0030),
             splate([(-.2610, .2530), (-.2530, .2443), (-.2430, .2285), (-.2343, .2132), (-.2310, .2115), (-.2000, .2115), (-.2000, .2530)], .3835, .4300, 'xy', .0008)),      # the web follows the flank of the head
         srod((-.2490, .2260, .3520), (-.2450, .2120, .3890), .0044), splate([by(-.0056, .0080), (-.2010, .1745), (-.1975, .1740), (-.1975, .1540), (-.2045, .1540), (-.2070, .1640), by(.0004, -.0080)], .3818, .3995, 'xy', .0020), k=.0040)
g = cut(g, sbox((-.2540, .2080, .4030), (.0090, .0200, .0200), .003), splate([(-.2700, .2390), (-.2540, .2390), (-.2530, .2425), (-.2470, .2403), (-.2400, .2403), (-.2400, .2560), (-.2700, .2560)], .3790, .4250, 'xy', .0006),
        splate([(-.2700, .2380), (-.2538, .2380), (-.2526, .2408), (-.2485, .2385), (-.2400, .2385), (-.2400, .2560), (-.2700, .2560)], .3790, .3975, 'xy', .0006),
        cut(sbox((-.2415, .2375, .4030), (.0120, .0300, .0440), .0005), SX(.2320, .4050, -.27, -.23, .0106)),      # the pad of the head is round and lies in a hollow
        splate([(-.2350, .2279), (-.2460, .2212), (-.2460, .2050), (-.2100, .2050), (-.2100, .2279)], .3250, .3775, 'xy', .0008),
        sbox((0, 0, .3770), (.0200, .0400, .0150), .0008).at((-.2083, .1863, 0), rot('z', 30)), [SZ(about(into(PS.S, (*PS.H[2], 0)), q), .37, .41, .0098) for q in np.linspace(-6.5, 6.5, 14)], sbox((-.2207, .1603, .3890), (.0310, .0200, .0194), .0005))                  # a pocket in the web, and room for the edge of the exhaust manifold, for the pump's housing and for the lower bolt
pb = faced(cast(g, .0009, .00003), 'alu_rough', [X(y, z, x, x + .02, .0135, 40) for x, y, z, _ in HEAD], [X(y, z, x - t - w, x - t, q, 40) for (x, y, z, t), w, q in zip(HEAD, (.04, .04, .0050), (.0119, .0119, .0084))], Z(PP, T0 - .02, T0, .0135, 40), Z(PP, T1, T1 + .02, .0135, 40), [X(y, z, x - .04, x + .02, .0054) for x, y, z, _ in HEAD], Z(PP, T0 - .01, T1 + .01, .0054), n=40000)
back_ = (-1, 0, 0)
L('br_pump_bracket', 'Steering pump bracket', a, pb, F, out=mv(-.080, .060, 0), fits='head', book='brackets/pump_bracket', fn='Sits on the rear cylinder head and carries the pump on its pivot bolt.', note='Shape read from RM915E 14-166, drawn at an angle: two bosses above with a three-cornered window below them, a web, and a long eye with the third boss under it. Its places follow from the head and the pump. Thickness and ribs by eye.')
L('br_pump_bracket_bolt', 'Pump bracket bolt', a, (screwbolt(.010, .0290, threaded=.0220, n=20), 'steel'), [at((x - t, y, z), z=back_) for x, y, z, t in HEAD[:2]], out=mv(-.160, .060, 0), via=[mv(-.060)], thread=(.010, .00125, .0180), fits='head br_pump_bracket', book='brackets/pump_bracket_bolt', fn='The two upper bolts of the pump bracket.', note='Count and torque from Toyota, RM915E 14-166. Length and thread by eye.')
L('br_pump_bracket_bolt_low', 'Lower pump bracket bolt', a, (screwbolt(.010, .0210, threaded=.0170, head='hex', n=20), 'steel'), at((HEAD[2][0] - HEAD[2][3], *HEAD[2][1:3]), z=back_, x=(0, 0, 1)), out=mv(-.160, 0, 0), via=[mv(-.0240), mv(-.0240, -.040)], thread=(.010, .00125, .0120), fits='head br_pump_bracket', book='brackets/pump_bracket_bolt', fn='The third bolt, below the eye. The hole behind it is shallower, so it is shorter.', note='Place and torque from Toyota, RM915E 14-166. Length by eye.')
L('br_pump_bolt_a', 'Pump pivot bolt', a, (screwbolt(.010, T1 + PS.BT - T0 + .0128, threaded=.0230, n=20), 'steel'), at((*PP, T1 + PS.BT), x=polar(1, 30, 0)), out=.120, thread=(.010, .00125, .0080), fits='br_pump_bracket ps_front_bracket ps_rear_bracket', book='brackets/pump_bolt_a', src='der', fn='The pump swings about it while its belt is set. Its nut is welded to the ear of the pump.', note='Bolt A of RM915E 14-168, with its torque. Its length, %.0f mm, is what the hook, the bracket and the ear call for. Thread by eye.' % (1000 * (T1 + PS.BT - T0 + .0128)))

# ---- slotted plate of the pump ----
A41 = lambda *q: [PUMP + turned @ V((x - 496) * .2762, (362 - y) * .2762) / 1000 for x, y in q]              # dots of the front view on RM915E 14-168, from the shaft of the pump
FOOT, PT = V(-.1525, .0385), .0040
RP, P0_ = np.linalg.norm(PL - PP), math.degrees(math.atan2(*(PL - PP)[::-1]))
TIGHT, SLACK = P0_ - 6.5, P0_ + 6.5                            # ends of the slot in degrees round the pivot; swung toward TIGHT the pump draws its belt tight
swing_p = lambda q: PP + polar(RP, q)
out_ = outline(A41((843, 240), (870, 252), (930, 250), (957, 285), (957, 300)) + [FOOT + polar(.0118, q) for q in range(-22, -190, -14)] + A41((775, 500), (759, 500), (759, 385)))
flat = plate(soft(fillet(out_, .003), .0025) - merge(sector(RP - .0055, RP + .0055, TIGHT, SLACK, 16).translate([float(x) for x in PP]), [disc(.0055, swing_p(q), 28) for q in (TIGHT, SLACK)]) - disc(.0054, FOOT, 32), EYEZ, EYEZ + PT, .0006, 3)
band = merge([CS.batch_hull([disc(.0060, p, 20), disc(.0060, q, 20)]) for p, q in zip(A41((843, 240), (759, 385)), A41((759, 385), (759, 497)))])
edge_ = soft(fillet(out_, .003), .0025)
flat += plate((edge_ - grow2(edge_, -.0025)) ^ band, EYEZ + .0008, EYEZ + .0125, .0006, 3)        # the folded edge
L('br_pump_plate', 'Slotted plate of the pump', a, (flat, 'dark_steel'), F, out=mv(0, 0, .110), src='der', fits='ps_front_bracket br_mount_lower', fn='The lock bolt of the pump slides in its slot. Swinging the pump down and back draws the belt tight.', note='Outline, folded edge and slot are measured on Toyota’s front views (RM915E 14-168 and 14-155), good to about 3 mm; the slot is %.0f mm long, an arc round the pivot bolt. Toyota calls it PS pump bracket: the table on RM915E 03-24 gives 43 N·m for its joint with the engine mounting bracket, and RM1087E 03-20 lists that joint as bolt C. The “adjusting strut” of 03-19, also 43 N·m to the pump, is probably a second name for it. Thickness by eye.' % (1000 * math.radians(SLACK - TIGHT) * RP))
L('br_pump_washer', 'Pump lock washer', a, (washer(.0053, .0145, .0030), 'steel'), at((*PL, EYEZ + PT)), out=.150, fits='br_pump_plate br_pump_bolt_b', book='brackets/pump_bolt_b', fn='Wide washer that bridges the slot.', note='29 mm across, measured on RM915E 14-168. Thickness by eye.', src='der')
L('br_pump_bolt_b', 'Pump lock bolt', a, (screwbolt(.010, .0155, threaded=.0140, n=20), 'steel'), at((*PL, EYEZ + PT + .0030)), out=.190, thread=(.010, .00125, .0080), fits='ps_front_bracket br_pump_plate', book='brackets/pump_bolt_b', src='der', fn='Holds the setting of the pump. It is screwed into the arm of the pump.', note='Bolt B of RM915E 14-168, with its torque. Length as the pieces call for. Thread by eye.')

# ---- lower engine mount ----
SB_, A1, A2, A3 = V(-.0993, .0371), V(-.1291, .0399), V(-.1280, .0055), V(-.1270, -.0514)                    # stud and three holes of the block
MT = .4185                                                       # where the heads sit
MU, MW = V(math.cos(math.radians(LEAN)), -math.sin(math.radians(LEAN))), V(math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN)))      # level and upright in the car
M0, MZ = V(-.1340, -.0325), .4850                                # stud of the rubber mount
MR = np.column_stack([np.append(MU, 0), (0, 0, -1), np.append(MW, 0)])                                       # x level, z upright
RM = xf((*M0, MZ), R=MR)
tilt = np.column_stack([np.append(MU, 0), np.append(MW, 0), (0, 0, 1)])
base = [(-.0850, .0480), (-.0850, .0300), (-.1000, .0100), (-.1000, -.0400), (-.1080, -.0600), (-.1240, -.0645), (-.1340, -.0635), (-.1392, -.0540), (-.1388, -.0200), (-.1402, .0050), (-.1455, .0190), (-.1640, .0370), (-.1630, .0460), (-.1560, .0500), (-.1240, .0500), (-.0960, .0490)]
OILP = [(-.0890, .0700), (-.0862, .0375), (-.0990, .0310), (-.1042, .0165), (-.1093, .0095), (-.1107, .0030), (-.1101, -.0015), (-.1071, -.0085), (-.1071, -.0330), (-.1087, -.0368), (-.1132, -.0415), (-.1147, -.0525), (-.1165, -.0580), (-.1220, -.0610), (-.1280, -.0650), (-.1280, -.0750), (-.0500, -.0750), (-.0500, .0700)]      # edge of the oil pump next to it, 1.5 mm off
TH, SF = .0150, .0045                                            # thickness of the shelf; the floor its nut sits on
g = join(splate(base, FACE - .0030, MT - .0020, 'xy', .0018), [SZ(p, FACE - .0030, MT + .0012, .0125) for p in (SB_, A1, A2, A3)], SZ(FOOT, .4040, EYEZ + .0012, .0110), splate([(-.1600, .0360), (-.1482, .0170), (-.1487, -.0200), (-.1412, -.0200), (-.1412, .0170), (-.1475, .0400)], .4030, .4640, 'xy', .0025),
         sbox((-.0015, 0, (.4000 + MZ + .0150) / 2), (.0570, TH, MZ + .0150 - .4000), .0025).at((*M0, 0), tilt), splate([(-.1475, -.0330), (-.1400, -.0330), (-.1375, -.0520), (-.1425, -.0560)], .4030, .4350, 'xy', .0020), k=.0045)
g = cut(g, splate(OILP, .38, .4160, 'xy', .0008), splate([p for p in OILP if p[1] < .02] + [(-.05, .0195)], .41, .4210, 'xy', .0015), SZ((-.1322, .0622), .38, .43, .0128))
lm = faced(cast(g, .0010, .00003), 'iron', box((-.13, 0, FACE - .0100), (.12, .16, .0200)), [Z(p, MT, MT + .03, .0119, 40) for p in (SB_, A1, A2, A3)], Z(FOOT, EYEZ, EYEZ + .02, .0130, 40),
           place(Z((0, 0), SF, .04, .0140, 44), (*M0, MZ), MR), place(Z((0, 0), -.04, -TH / 2, .0160, 44), (*M0, MZ), MR), place(Z((0, 0), -.02, .02, .0066, 32), (*M0, MZ), MR), [Z(p, .39, .43, .0054) for p in (SB_, A1, A2, A3)], holes=[put(tapped(.010, .0230, n=20), xf((*FOOT, EYEZ)))], n=40000)
SL = 'RM915E 17-19'
L('br_mount_lower', 'Lower engine mount bracket', a, lm, F, out=mv(0, -.060, .080), via=[mv(0, 0, .045)], fits='block br_mount_lower_stud', book='brackets/mount_bracket_lower', fn='Carries this end of the engine: its shelf rests on the rubber mount.', note='Upright plate, shelf with one big hole and a long boss at the upper corner, as on ' + SL + ', drawn at an angle. Its four holes in the block and the place of the shelf over the rubber mount follow from the block; the shelf is level when the engine leans 16 degrees. Thickness, height of the boss and ribs by eye.')
L('br_mount_lower_bolt', 'Lower mount bolt A', a, (screwbolt(.010, .0355, threaded=.0230, n=20), 'steel'), [at((*p, MT)) for p in (A1, A2, A3)], out=.080, thread=(.010, .00125, .0160), fits='block br_mount_lower', book='brackets/mount_lower_bolt_a', fn='Three bolts hold the bracket to the block.', note='Count and torque from Toyota, ' + SL + '. Length by eye.')
L('br_mount_lower_stud', 'Lower mount stud', a, (stud(.010, .0160, MT - FACE - .0005, .0130, n=20), 'steel'), at((*SB_, FACE)), out=.120, thread=(.010, .00125, .0160), fits='block br_mount_lower', book='brackets/mount_lower_nut_b', fn='Stays in the block; nut B goes on it.', note='Nut B on ' + SL + ' turns on a stud end, so there is a stud here; its length is by eye. The page of the block studs, RM917E 14-61, does not mark one in this hole.')
L('br_mount_lower_nut', 'Lower mount nut B', a, (m10, 'steel'), at((*SB_, MT)), out=.080, thread=(.010, .00125, .0080), fits='br_mount_lower_stud br_mount_lower', book='brackets/mount_lower_nut_b', fn='The fourth fastening, on a stud of the block.', note='Torque from Toyota, ' + SL + '.')
L('br_mount_lower_bolt_c', 'Lower mount bolt C', a, (screwbolt(.010, .0230, threaded=.0190, n=20), 'steel'), at((*FOOT, EYEZ + PT)), out=.140, thread=(.010, .00125, .0190), fits='br_mount_lower br_pump_plate', book='brackets/mount_lower_bolt_c', fn='Goes into the upper corner of the lower mount bracket. Here it also holds the foot of the slotted plate.', note='Torque from Toyota, ' + SL + '. The tables on RM915E 03-24 and RM1087E 03-20 name what it joins: the engine mounting bracket and the PS pump bracket, our slotted plate. Length and thread by eye.')

# ---- rubber mount, drawn in its own frame: z is upright in the car, 0 the middle of the stud's hole ----
DR = .0370
can = turn([(0, -.0610), (.0120, -.0610), (.0120, -TH / 2 - .0015), (.0145, -TH / 2 - .0010), (.0145, -TH / 2), (0, -TH / 2)], n=64) + turn([(0, -.0600), (.0300, -.0600), (.0355, -.0610), (DR, -.0640), (DR, -.0790), (.0348, -.0790), (.0348, -.0650), (.0340, -.0632), (0, -.0632)][::-1], n=96)
stud12 = thread(.012, .00125, -.0140, SF + .0140, 24)
low_ = turn([(DR + .0010, -.1190), (DR + .0010, -.0900), (DR - .0012, -.0900), (DR - .0012, -.1160), (0, -.1160), (0, -.1190)], n=96)
foot_ = plate(soft(merge(disc(DR + .0010, n=96), [CS.batch_hull([disc(.0135, polar(.0500, q), 32), disc(.0160, polar(.0200, q), 32)]) for q in (20, 140, 260)]), .004), -.1220, -.1180, .0006, 3)
sole = [thread(.010, .00125, -.0290, 0, 20).translate([*polar(.0500, q), -.1200]) for q in (20, 140, 260)] + [Z(polar(.0500, q), -.1180, -.1145, .0085, 32) for q in (20, 140, 260)]
gum = turn([(0, -.1160), (.0358, -.1160), (.0358, -.0905), (.0325, -.0850), (.0348, -.0800), (.0348, -.0650), (.0340, -.0632), (0, -.0632)], n=96)
L('br_rubber', 'Right rubber mount', a, [(can + stud12, 'steel'), (gum, 'rubber'), (U(low_, foot_, *sole), 'steel')], F @ RM, out=mv(0, -.170, .080), via=[mv(*(MW * -.110))], fits='br_mount_lower br_mount_lower_bolt', book='brackets/mount_rubber_rh', fn='A soft foot between the engine and the van. The rubber keeps the shake of the engine out of the cabin.', note='Two short drums one over the other, one stud on top and a foot with three studs below, as on RM915E 17-18. Sizes by eye. The inside is not shown by Toyota and is drawn as solid rubber.')
L('br_rubber_nut_a', 'Rubber mount top nut', a, (hexnut(.012, h=.0110, n=24), 'steel'), F @ RM @ xf((0, 0, SF)), out=mv(*(MW * .060), .080), via=[mv(*(MW * .050))], thread=(.012, .00125, .0090), fits='br_rubber br_mount_lower', book='brackets/mount_rubber_nut_a', fn='Joins the rubber mount to the shelf of the lower bracket.', note='Torque from Toyota, ' + SL + '. Thread by eye.')
L('br_rubber_nut_b', 'Rubber mount lower nut', a, (m10, 'steel'), [F @ RM @ xf((*polar(.0500, q), -.1290), z=(0, 0, -1)) for q in (20, 140, 260)], out=mv(0, -.240, .080), via=[mv(*(MW * -.040))], thread=(.010, .00125, .0080), fits='br_rubber', book='brackets/mount_rubber_nut_b', fn='Three nuts hold the mount to the front frame of the van, which is not part of the engine and not shown. The gap above the nuts is where it lies.', note='Count and torque from Toyota, ' + SL + '. Thread by eye.')

# ---- upper engine mount ----
UZ = .4640, .4710                                                # back and front of the beam, which passes in front of the timing belt
ridge = lambda q: strap(q, .0025).to_polygons()[0]
WP = .4060                                                       # front of the water pump's two ears, which sit on the same studs
beam = [(.1075, .1355), (.1085, .1500), (.0820, .1575), (.0300, .1590), (-.0150, .1520), (-.0410, .1480), (-.0430, .1290), (-.0180, .1265), (.0350, .1310), (.0800, .1335)]
g = join(splate(beam, *UZ, 'xy', .0016), [SZ(p, WP - .0012, UZ[0] + .002, .0098) for p in M8S], sbox((.0800, .1460, .4600), (.0420, .0200, .0110), .002), splate(ridge([(.0830, .1545), (.0300, .1555), (-.0150, .1485), (-.0330, .1455)]), UZ[0], .4780, 'xy', .0012), splate(ridge([(.0800, .1370), (.0350, .1345), (-.0180, .1300)]), UZ[0], .4780, 'xy', .0012), k=.0030)
up = faced(cast(g, .0006, .00002), 'alu_rough', [Z(p, .38, WP, .0125, 40) for p in M8S], Z(M8S[0], P2, .50, .0165, 44), box((.1100, .1450, .4840), (.0450, .06, .0400)), Z(M8S[1], UZ[1] - .0003, .50, .0095, 40), [Z(p, .38, .50, .0046) for p in M8S], n=30000)
L('br_mount_upper', 'Upper engine mount bracket', a, up, F, out=mv(0, .110, .080), fits='pump_body stud_m8_front', book='brackets/mount_bracket_upper', fn='Sits across the timing belt on the front of the block and carries the stay of the control rod. It must come off to change the timing belt.', note='Estimate. No Toyota page we have draws this bracket or says how many bolts hold it; “two bolts and one nut” comes from a web search excerpt. Toyota gives its torque, 28 N·m, on RM915E 03-18. It is placed on the two long studs of the block, in front of the ears of the water pump and between the timing covers. Shape and thickness by eye. Because neither their number nor their place is documented, no bolts are drawn.')
L('br_mount_upper_nut', 'Upper mount nut', a, (hexnut(.008, h=.0080, n=18), 'steel'), at((*M8S[1], UZ[1] - .0003), x=polar(1, 0, 0)), out=mv(0, .110, .150), via=[mv(0, 0, .040)], thread=(.008, .00125, .0065), fits='stud_m8_front br_mount_upper', book='brackets/mount_bracket_upper_nut', fn='Holds the upper bracket on a stud of the block.', note='Torque from Toyota. That it sits on this stud is by eye.')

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
step(a, 'br_gen_2', 'Lift bracket No. 2 off its stud.', back='Set the bracket on its stud.', src=Q + '14-151')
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
step(a, 'br_rubber_nut_b', 'Undo the three nuts below.', back='Tighten the three nuts.', tool='14 mm socket', torque=(87,), src=Q + '17-19')
step(a, 'br_rubber', 'Lower the rubber mount out of the bracket.', back='Push its stud up through the shelf of the bracket.', src=Q + '17-19')
step(a, ['br_mount_lower_bolt', 'br_mount_lower_nut'], 'Undo the three bolts and the nut of the lower mount bracket.', back='Tighten the three bolts and the nut.', tool='14 mm socket', torque=(54,), src=Q + '17-19')
step(a, 'br_mount_lower', 'Take the lower mount bracket off the block.', back='Set the bracket on its stud.', src=Q + '17-19')
step(a, 'br_mount_lower_stud', 'Turn the stud out of the block, only if the block is being changed.', back='Turn the stud into the block.', tool='Stud puller', src=SL)
step(a, 'br_mount_upper_nut', 'Undo the nut of the upper mount bracket.', back='Tighten the nut.', tool='12 mm socket', torque=(28,), src=Q + '03-18')
step(a, 'br_mount_upper', 'Take off the upper mount bracket. Now the timing belt can come off.', back='Set the bracket on its studs.', src=Q + '03-18')

# These screws are turned about their own axis until their thread runs in step with the hole or stud they sit on, which belongs to another module.
core.mesh_up(__name__, only='br_comp_bolt br_pump_bracket_bolt br_pump_bracket_bolt_low br_mount_lower_bolt br_mount_lower_stud br_gen_1_nut br_gen_2_nut br_bar_nut br_mount_upper_nut')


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
    return bad + grip('brackets', skip=('br_comp_bolt', 'br_pump_bracket_bolt', 'br_pump_bracket_bolt_low', 'br_mount_lower_bolt', 'br_mount_lower_stud', 'br_rubber', 'br_screw'))
