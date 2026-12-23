"""Plenum with its flap valve (ACIS), vacuum parts, stay and the engine cover."""
import engine as EN
import joints as J
from kit import *
from fittings import *
from core import split
from joints import XC, FZ, GT, TOPR, TOPY, TOPC, PLB
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('intake_upper', 'Plenum, flap valve and engine cover', 'The plenum is the air box on top of the engine. Air comes in through the throttle, and six curved runners take it down to the lower manifold. A flap in the wall between its two chambers changes how the air swings back and forth, which adds pull at low and at high speed.',
    note='Toyota calls the plenum the intake air surge tank and the flap system ACIS. The pages at hand are for the 2002 Camry with the same engine (RM915E, NCF209E); the flap valve on this van is not confirmed by a Toyota page. Exhaust gas recirculation parts are left out, because no source shows them on this van.')

bank = EN.bank_of
inv = np.linalg.inv
own = lambda g, T: [(put(m, inv(T)), t) for m, t in g]
YP = np.column_stack([[0, 0, 1], [1, 0, 0], [0, 1, 0]]).astype(float)               # +z toward the timing end, x up, y rearward
YN = np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).astype(float)              # +z toward the transmission end, x rearward, y up
XP = np.column_stack([[0, 0, 1], [0, -1, 0], [1, 0, 0]]).astype(float)              # +z rearward, x up, y toward the transmission
Z0, TF = FZ + GT, .0130                                                             # underside of the flange, its thickness
SEAT = Z0 + TF                                                                      # what the bolts and nuts press on
CX, CZ = .0820, .8800                                                               # middle of the chambers
HW, HH, RC = .0520, .0360, .0240                                                    # half width, half height and corner radius outside
Y0, Y1 = -.0150, .2850                                                              # ends of the chambers; the timing end is open and closed by the flap valve
WT, DV = .0040, .0050                                                               # wall, and the wall between the two chambers
TX_, TZ_, TY_ = .0620, .8680, -.0405                                                # throttle flange: center and face, from throttle.py
CO, BR = .0355, .0300
POST = [(XC - .0405, .2206), (XC - .0405, .0190)]                                   # posts that carry the engine cover's back edge
PTOP = SEAT + .0030                                                                 # with the joint this high they are little more than bosses on the flange
CM = (TOPY[1] + TOPY[6]) / 2                                                        # middle of the row of openings
YC = lambda n: .1340 + (TOPY[n] - CM) * .90                                      # where each runner leaves the chamber

# ---- plenum ------------------------------------------------------------------------------------------------------
pol2 = lambda c, r, n=28: CS.circle(r, n).translate([float(c[0]), float(c[1])])
edge = J.top_edge(*[CS.batch_hull([pol2(p, .0085), pol2((XC - .010, p[1]), .0100)]) for p in POST])
EP = max(edge.simplify(4e-5).to_polygons(), key=len)


def way(n, s, grow=0., low=0.):
    """One of the two halves (s = +1 or -1) of a runner. Cylinders 1, 3 and 5 start in the upper chamber, 2, 4 and 6 in the lower one."""
    up = 1 if bank(n) > 0 else -1
    t, yc, z = TOPC(n), YC(n), CZ + up * .0172
    y = lambda q: yc + (t[1] - yc) * q
    p = [(.0600 if not grow else .0420, yc + s * .0088, z), (.0240, yc + s * .0088, z), (-.0080, y(.18) + s * .0055, CZ + .0015 + up * .0055), (-.0400, y(.50) + s * .0045, .8840 + up * .0020), (t[0] + .0250 - up * .0010, y(.94), Z0 + .0250 + up * .0020), (t[0] + .0070, t[1], Z0 + .0163), (t[0], t[1], Z0 + .0010), (t[0], t[1], Z0 - max(low, .0040))]      # flattened where they pass over the rear fuel rail, and a close elbow at the end: there is little room under the engine cover
    return stube(p, [r + grow for r in (.0142, .0142, .0170, .0172, .0202, .0210, TOPR - .0004, TOPR - .0004)], 5)


SHELL = sbox((CX, (Y0 + Y1) / 2 + .010, CZ), (2 * HW, Y1 - Y0 + .020, 2 * HH), RC)
c = join(SHELL, [way(n, s, .0036) for n in TOPY for s in (1, -1)], k=.0045)
c = join(c, stube([(TX_, TY_ + .001, TZ_), (TX_, -.0220, TZ_), (TX_ + .0060, .0050, TZ_ + .0040), (CX - .0060, .0400, CZ)], [.0360, .0365, .0370, .0340], 5), k=.012)
c = join(c, splate([(TX_ + a * CO, TZ_ + e * CO) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], TY_, TY_ + .0125, 'xz', .0015, .0080), k=.005)
c = join(c, [scyl((TX_ + a * CO, TY_, TZ_ + e * CO), (TX_ + a * CO, TY_ + .0190, TZ_ + e * CO), .0080, .0072, e=.0015) for a in (-1, 1) for e in (-1, 1)], k=.004)
STU = [(CX + a * .0478, CZ + e * .0318) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]                                                             # four studs of the flap valve
c = join(c, splate(STU, Y1 - .0100, Y1, 'xz', .0012, .0088), [scyl((x, Y1 - .0230, z), (x, Y1, z), .0070, .0084, e=.0015) for x, z in STU], k=.004)
c = join(c, [srod((CX + x, .1450, CZ + HH - .0003), (CX + x, .2700, CZ + HH - .0003), .0020) for x in (-.026, -.013, 0, .013, .026)], [srod((x, .1400, CZ + d), (x, .2600, CZ + d), .0018) for x, d in ((CX + HW - .0003, .008), (CX + HW - .0003, -.008))], k=.0025)      # ribs on the half toward the timing belt
c = join(c, splate(EP, Z0 - .0010, SEAT, 'xy', .0014), k=.0050)
c = join(c, [scyl((*p, SEAT - .003), (*p, SEAT + .0010), .0100, .0092, e=.0008) for p in PLB], [sbox((*p, (Z0 + PTOP) / 2 + .002), (.0125, .0125, PTOP - Z0 - .002), .0020) for p in POST], k=.0035)
BOO, PCV, SMALL = (CX + HW, .1840, .8900), (.0500, .0060, CZ + .0300), (CX + HW, .1040, .8890)
DP = V(-.62, 0, .785) / math.hypot(.62, .785)
STAY, HANG = V(.1480, -.0140, .8600), V(.1500, .2380, .8590)                        # bosses for the stay and the lifting hook, both facing the firewall
TANK, VSV = (CX + HW, .0430, .8800), (CX + HW, .1480, .8880)
c = join(c, scyl((BOO[0] - .004, *BOO[1:]), (BOO[0] + .0060, *BOO[1:]), .0122, .0115, e=.0010), scyl(V(*PCV) - DP * .010, V(*PCV) + DP * .0045, .0112, .0105, e=.0010), scyl((SMALL[0] - .003, *SMALL[1:]), (SMALL[0] + .0040, *SMALL[1:]), .0060, .0054, e=.0008),
         scyl(STAY - V(.0300, -.0100, -.0040), STAY, .0125, .0096, e=.0010), scyl(HANG - V(.0300, 0, -.0060), HANG, .0150, .0118, e=.0010), [scyl((x - .004, y, z), (x + .0044, y, z), .0085, .0075, e=.0008) for x, y, z in (TANK, VSV)], k=.004)
core = meet(sbox((CX, (Y0 + Y1) / 2 + .020, CZ), (2 * (HW - WT), Y1 - Y0 + .040 - 2 * WT, 2 * (HH - WT)), RC - WT), k=0)
wall = sbox((CX, .1300, CZ), (.2, .4, DV), .0004)
core = cut(core, wall, k=.004)
core = join(core, stube([(TX_, TY_ - .02, TZ_), (TX_, -.0220, TZ_), (TX_ + .0060, .0050, TZ_ + .0040), (CX - .0040, .0300, CZ)], [BR, BR, .0310, .0290], 5), k=.004)
core = join(core, [cut(way(n, s, low=.012), sbox((.0800, YC(n), CZ), (.0920, .2, DV), .0004), k=.002) for n in TOPY for s in (1, -1)], k=.0015)
c = cut(c, core, k=.0015)
box_ = cast(c, h=.0021, tol=.00017)
box_ = EN.thin(box_, 14500)
box_ = box_.trim_by_plane([0, 0, 1], Z0).trim_by_plane([0, 1, 0], TY_) - box((CX, Y1 + .05, CZ), (.150, .1, .090))      # the end face of the chambers; runner 1 and its stud lobe reach further
FW, FD = .0410, .0062                                                               # flap frame: half width, half height; the slot for it is a little bigger
box_ -= U([cyl(TOPC(n) + V(0, 0, FZ - .02), TOPC(n) + V(0, 0, Z0 + .0060), TOPR, n=56) for n in TOPY], [turn([(0, -.0002), (TOPR + .0008, -.0002), (TOPR, .0007), (0, .0007)], TOPC(n) + V(0, 0, Z0), n=56) for n in TOPY],
          [cyl((*p, SEAT), (*p, SEAT + .020), r, n=32) for p, r in zip(PLB, (.0126, .0098, .0098, .0126))], [cyl((*p, PTOP), (*p, PTOP + .02), .0100, n=16) for p in POST], [cyl((*p, FZ - .02), (*p, SEAT + .01), .0054, n=28) for p in PLB], [turn([(0, SEAT - .0005), (.0054, SEAT - .0005), (.0060, SEAT + .0002), (0, SEAT + .0002)], (*p, 0), n=28) for p in PLB],
          box((CX, .2400, CZ), (2 * FW + .0008, .1000, 2 * FD + .0008)), cyl((TX_, TY_ - .01, TZ_), (TX_, TY_ + .010, TZ_), BR, n=72), turn([(0, -.0002), (BR + .0007, -.0002), (BR, .0006), (0, .0006)], (TX_, TY_, TZ_), (0, 1, 0), 72))
SM = (SMALL[0] + .0036, *SMALL[1:])
box_ -= U([put(taphole(.008, .0170, n=16), xf((TX_ + a * CO, TY_, TZ_ + e * CO), YN)) for a in (-1, 1) for e in (-1, 1)], [put(taphole(.006, .0150, n=14), xf((x, Y1, z), YP)) for x, z in STU], [put(taphole(.006, .0130, n=14), xf((*p, PTOP))) for p in POST], put(taphole(.008, .0150, n=14), xf(STAY, XP)), put(taphole(.010, .0190, n=14), xf(HANG, XP)),
          [put(taphole(.006, .0070, n=14), xf((x + .0040, y, z), XP)) for x, y, z in (TANK, VSV)],
          cyl((BOO[0] - .008, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .0060, n=28), cyl((BOO[0] - .0026, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .0075, n=28), cyl(V(*PCV) - DP * .014, V(*PCV) + DP * .02, .0055, n=28), cyl(V(*PCV) - DP * .0032, V(*PCV) + DP * .02, .0070, n=28), cyl((SMALL[0] - .008, *SMALL[1:]), (SMALL[0] + .02, *SMALL[1:]), .0018, n=16), cyl((SMALL[0] - .0026, *SMALL[1:]), (SMALL[0] + .02, *SMALL[1:]), .0028, n=18))
box_ -= U(cyl((BOO[0] + .0055, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .014, n=24), cyl(V(*PCV) + DP * .0040, V(*PCV) + DP * .02, .013, n=24), cyl(SM, (SMALL[0] + .02, *SMALL[1:]), .008, n=20), cyl(STAY, STAY + V(.01, 0, 0), .0125, n=24), cyl(HANG, HANG + V(.01, 0, 0), .0145, n=24), [cyl((x + .0040, y, z), (x + .02, y, z), .0095, n=24) for x, y, z in (TANK, VSV)])
skin = [box((XC, CM, Z0), (.12, .42, .0010)), box((TX_, TY_, TZ_), (.1, .0010, .1)), box((CX, Y1, CZ), (.14, .0010, .1)), box((CX, .2400, CZ), (2 * FW + .0014, .0980, 2 * FD + .0014))]
skin += [cyl((*p, SEAT - .0004), (*p, SEAT + .001), .0097, n=24) for p in PLB] + [box((*p, PTOP), (.0116, .0116, .0008)) for p in POST] + [cyl(STAY - V(.0004, 0, 0), STAY + V(.001, 0, 0), .0094, n=24), cyl(HANG - V(.0004, 0, 0), HANG + V(.001, 0, 0), .0116, n=28)] + [cyl((x + .0036, y, z), (x + .0050, y, z), .0073, n=24) for x, y, z in (TANK, VSV)]
bright, rough = split(box_, U(skin))
TP = xf((CX, .1340, CZ))
UPP = V(0, 0, .110)
L('plenum', 'Plenum', 'intake_upper', own([(m.trim_by_plane([0, 0, 1], FZ + GT + 2e-6), t) for m, t in slim([(rough, 'plenum'), (bright, 'machined')], .68)], TP), [TP], out=UPP, fits='booster_nipple pcv_nipple plenum_nipple cover_stud acis_stud throttle_stud throttle_bolt',
  fn='Shared air box for all six cylinders. A wall inside divides it into an upper and a lower chamber, three runners each. The flap valve sits in a slot in that wall.',
  note='The ribbed box, six runners side by side, the square throttle flange, the open end for the flap valve and the wavy lower flange with its two posts follow Toyota’s drawings (NCF209E EG-63, RM915E 14-154). Openings and bolt places are scaled from RM915E 14-203. The box and its place come from the engine bay photo; how high the lower flange sits is a fit to Toyota’s two three-quarter views of the lower manifold. Which runner starts in which chamber and the walls are by eye.')

# gasket under it
holes = CS.batch_boolean([pol2(TOPC(n), TOPR + .0008, 44) for n in TOPY] + [pol2(p, .0056, 28) for p in PLB], m3.OpType.Add)
gs = J.top_edge() - holes
bd = CS.batch_boolean([pol2(TOPC(n), TOPR + .0034, 44) - pol2(TOPC(n), TOPR + .0016, 44) for n in TOPY], m3.OpType.Add) ^ gs
TG = xf((XC, CM, FZ))
L('plenum_gasket', 'Plenum gasket', 'intake_upper', own([((gs - bd).extrude(GT * .6).translate([0, 0, FZ + GT * .2]).simplify(5e-5), 'steel'), (bd.extrude(GT).translate([0, 0, FZ]), 'rubber')], TG), [TG], out=(0, 0, .035), src='der', fn='Seals the six round openings between plenum and lower manifold. Always fitted new.',
  note='Six round holes in a zigzag row, scaled from RM915E 14-203; its look follows RM915E 14-154. Thickness by eye.')
pb = screwbolt(.010, .0290, threaded=.0230, head='stud', n=20) + (turn([(0, 0), (.0094, 0), (.0096, .0004), (.0096, .0018), (.0082, .0026), (.0080, .0092), (.0074, .0098), (0, .0098)], n=48) - cyl((0, 0, .0030), (0, 0, .02), .008 / math.sqrt(3), n=6) - turn([(0, .0094), (.0046, .0094), (.0051, .0100), (0, .0100)], n=24))
L('plenum_bolt', 'Plenum bolt', 'intake_upper', [(pb, 'dark_steel')], [xf((*PLB[i], SEAT)) for i in (1, 2)], out=(0, 0, .245), thread=(.010, .00125, .0150), fn='Two of the four fastenings of the plenum.', note='Published: two bolts with an 8 mm hex key, 43 N·m (RM915E 14-144, 14-149). Places scaled from RM915E 14-203. Thread size and length by eye.')
L('plenum_nut', 'Plenum nut', 'intake_upper', [(hexnut(.010, af=.014, h=.0090, n=22), 'dark_steel')], [xf((*PLB[i], SEAT)) for i in (0, 3)], out=(0, 0, .245), thread=(.010, .00125, .0100), fn='The other two fastenings are nuts on studs in the lower manifold.', note='Published: two nuts, 43 N·m (RM915E 14-149). Size by eye.')

# press-in nipples
L('booster_nipple', 'Brake booster nipple', 'intake_upper', [(turn([(.0055, -.0080), (.0072, -.0080), (.0075, -.0074), (.0075, 0), (.0092, .0002), (.0092, .0022), (.0080, .0024), (.0080, .0170), (.0090, .0182), (.0090, .0196), (.0080, .0226), (.0070, .0240), (.0055, .0240)], n=40), 'steel')], [xf((BOO[0] + .0055, *BOO[1:]), XP)], out=UPP + V(.045, 0, 0), fits='plenum', fn='The brake booster draws its vacuum here.', note='By eye.')
L('pcv_nipple', 'Crankcase vent nipple', 'intake_upper', [(turn([(.0050, -.0070), (.0067, -.0070), (.0070, -.0064), (.0070, 0), (.0086, .0002), (.0086, .0020), (.0065, .0022), (.0065, .0140), (.0074, .0150), (.0074, .0162), (.0065, .0186), (.0058, .0198), (.0050, .0198)], n=36), 'steel')], [xf(V(*PCV) + DP * .0040, z=DP)], out=UPP + DP * .040, fits='plenum', fn='Oil mist from the crankcase is drawn in here and burned.', note='By eye.')
L('plenum_nipple', 'Vacuum nipple', 'intake_upper', [(turn([(.0014, -.0060), (.0026, -.0060), (.0028, -.0056), (.0028, 0), (.0040, .0001), (.0040, .0012), (.0026, .0014), (.0026, .0090), (.0032, .0098), (.0032, .0106), (.0026, .0122), (.0020, .0130), (.0014, .0130)], n=28), 'brass')], [xf(SM, XP)], out=UPP + V(.040, 0, 0), fits='plenum vacuum_hose_1', fn='Feeds the vacuum tank.', note='By eye.')

# ---- flap valve (ACIS). In its frame z = 0 is the inner face of the end plate and points out of the plenum, x is up, y rearward ---------------------------------------
GA = .0007
TA = xf((CX, Y1 + GA, CZ), YP)
RA = TA[:3, :3]
SQ = [(z - CZ, x - CX) for x, z in STU]
TH, FR, FC = .0095, .0306, -.0465                                                   # plate thickness, flap radius, middle of the flap
SR = .0040
FEET = [(-.0180, -.0290), (.0060, -.0290)]                                          # where the actuator's bracket is screwed on
ADJ = (.0150, TH + .0045)                                                           # line of the adjusting screw
f = splate(SQ, 0, TH * .62, 'xy', .0014, .0088)
f = join(f, splate([(-.020, -.034), (.020, -.034), (.026, -.018), (.026, .018), (.020, .034), (-.020, .034), (-.026, .018), (-.026, -.018)], .001, TH, 'xy', .0030, .0040), [scyl((x, y, 0), (x, y, TH), .0084, .0078, e=.0010) for x, y in SQ], k=.004)
f = join(f, scyl((0, 0, 0), (0, 0, TH + .0080), .0105, .0095, e=.0010), scyl((.0190, .0200, 0), (.0190, .0200, TH + .0030), .0060, e=.0008), srod((0, -.030, TH - .0010), (0, .030, TH - .0010), .0022), srod((-.024, 0, TH - .0010), (.024, 0, TH - .0010), .0022), k=.003)
f = join(f, sbox((0, 0, -.0455), (2 * FD, 2 * FW, .0930), .0022), k=.003)
f = join(f, scyl((0, 0, -.0905), (0, 0, .004), .0078, e=.0010), k=.004)
f = join(f, [scyl((x, y, .001), (x, y, TH + .0045), .0056, e=.0008) for x, y in FEET], sbox((-.0100, ADJ[0], TH + .0020), (.0100, .0075, .0110), .0012), k=.0025)
fr = cast(f, h=.0014, tol=.00014)
fr = EN.thin(fr, 5200)
fr = fr.trim_by_plane([0, 0, -1], -(TH + .0080)) - (box((0, 0, -.0030), (.2, .2, .0060)) - box((0, 0, 0), (2 * FD, 2 * FW, .02)))
flat_ = lambda p: xf(p, z=(1, 0, 0), x=(0, 0, 1))                                   # +z up, out of the closed flap's plane
HOLE = lambda r: put(cyl((0, 0, -.02), (0, 0, .02), r, n=80), flat_((0, 0, FC)))
fr -= U(HOLE(FR + .0004), cyl((0, 0, -.0850), (0, 0, .03), SR + .00006, n=32), turn([(0, TH + .0030), (.0068, TH + .0030), (.0068, TH + .0076), (.0073, TH + .0082), (0, TH + .0082)], n=32), [cyl((x, y, -.001), (x, y, .02), .0034, n=24) for x, y in SQ], [cyl((x, y, TH - .0004), (x, y, .03), .0078, n=24) for x, y in SQ],
        [cyl((x, y, TH + .0040), (x, y, .03), .0064, n=20) for x, y in FEET], [put(taphole(.005, .0085, n=14), xf((x, y, TH + .0040))) for x, y in FEET], cyl((-.03, *ADJ), (.02, *ADJ), .00175, n=18))
b1, r1 = split(fr, U([HOLE(FR + .0008), box((0, 0, -.0005), (.12, .14, .0010))], [cyl((x, y, TH - .0008), (x, y, TH + .001), .0076, n=24) for x, y in SQ], [cyl((x, y, TH + .0036), (x, y, TH + .005), .0054, n=20) for x, y in FEET]))
OUTA = lambda y, *q: V(*(q or (0, 0, 0))) + V(0, y, 0)
SLIDE = [V(0, .115, 0)]
L('acis_frame', 'Flap valve frame', 'intake_upper', [(r1.simplify(4e-5), 'alu_rough'), (b1.simplify(4e-5), 'machined')], [TA], out=OUTA(.130), via=SLIDE, fits='acis_seal acis_adjuster', book='acis_valve',
  fn='Slides into a slot in the wall between the two chambers. Its hole joins them when the flap is open, and its plate closes the end of the plenum.', note='Frame with a round flap, cover plate with four fastenings, bosses and an adjusting screw follow Toyota’s drawing (NCF209E EG-63). Sizes by eye.')
gk = off(outline(SQ), .0088) - off(outline([(a * (HH - RC), b * (HW - RC)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), RC - WT + .0004) - CS.batch_boolean([CS.circle(.0034, 24).translate(list(q)) for q in SQ], m3.OpType.Add)
L('acis_gasket', 'Flap valve gasket', 'intake_upper', [(gk.extrude(GA).translate([0, 0, -GA]), 'gasket')], [TA], out=OUTA(.018), fn='Seals the flap valve against the plenum. Always fitted new.', note='Thin frame, as RM915E 13-4 shows. Size by eye.')
OPEN = math.radians(74)                                                             # at rest the flap stands open
RO = np.array([[math.cos(OPEN), -math.sin(OPEN), 0], [math.sin(OPEN), math.cos(OPEN), 0], [0, 0, 1]])
TS = TA @ xf((0, 0, 0), RO)                                                         # turns with the shaft: x square to the flap
SF = U([box((s * .0052, 0, TH + .0150), (.0044, .0100, .0078)) for s in (-1, 1)])   # two flats where the lever sits
sh = turn([(0, -.0846), (.0034, -.0846), (SR, -.0840), (SR, TH + .0142), (.0036, TH + .0146), (0, TH + .0146)], n=32) - box((.0050, 0, FC), (.0100, .0100, 2 * FR + .0010)) - SF
sh -= U([cyl((-.006, 0, FC + s * .0165), (.006, 0, FC + s * .0165), .0013, n=14) for s in (-1, 1)])
L('acis_shaft', 'Flap shaft', 'intake_upper', [(sh, 'steel')], [TS], out=OUTA(.262), via=SLIDE, fits='acis_flap_screw', book='acis_valve', fn='Turns in the frame. The flap is screwed to its flat side.', note='By eye.')
fl = put(turn([(0, 0), (FR - .0003, 0), (FR, .0003), (FR, .0013), (FR - .0003, .0016), (0, .0016)], n=80), flat_((0, 0, FC))) - U([cyl((-.006, 0, FC + s * .0165), (.006, 0, FC + s * .0165), .0017, n=16) for s in (-1, 1)])
NF = RA @ RO @ V(1, 0, 0)                                                           # square to the open flap, away from the shaft
L('acis_flap', 'Flap', 'intake_upper', [(fl, 'brass')], [TS], out=OUTA(.130) + V(0, 0, .055), via=SLIDE, book='acis_valve', fn='Closed, it makes the air path long for pull at low speed. Open, the path is short for high speed.', note='A round flap held by two screws: NCF209E EG-63. Size by eye.')
L('acis_flap_screw', 'Flap screw', 'intake_upper', [(screwbolt(.003, .0052, pitch=.0005, threaded=.0046, head='pan', h=.0018, n=14), 'steel')], [TS @ flat_((.0016, 0, FC + s * .0165)) for s in (-1, 1)], out=OUTA(.130) + V(0, 0, .055) + NF * .020, via=SLIDE, thread=(.003, .0005, .0046), book='acis_valve', fn='Holds the flap on its shaft.', note='By eye.')
sl = turn([(SR + .00006, TH + .0032), (.0067, TH + .0032), (.0068, TH + .0036), (.0068, TH + .0070), (.0050, TH + .0072), (.0046, TH + .0064), (SR + .00006, TH + .0056)], n=36)
L('acis_seal', 'Shaft seal', 'intake_upper', [(sl, 'rubber')], [TA], out=OUTA(.152), via=SLIDE, book='acis_valve', fn='Keeps outside air from leaking in along the shaft.', note='By eye.')
LV, ZR = .0125, .0360                                                               # length of the lever, plane the rod moves in
PIN = V(LV * math.cos(math.radians(37)), LV * math.sin(math.radians(37)), 0)
z_ = lambda a: V(0, 0, a)
lv = M.batch_hull([cyl(z_(TH + .0113), z_(TH + .0138), .0072, n=32), cyl(PIN + z_(TH + .0113), PIN + z_(TH + .0138), .0045, n=24)]) - (cyl((0, 0, 0), (0, 0, .04), .0041, n=28) - put(SF, xf((0, 0, 0), RO)))
lv += turn([(0, TH + .0113), (.0026, TH + .0113), (.0026, TH + .0180), (.0036, TH + .0186), (.0036, TH + .0200), (.0020, TH + .0212), (.0020, ZR - .0028), (.0029, ZR - .0016), (.0031, ZR), (.0029, ZR + .0014), (.0018, ZR + .0027), (0, ZR + .0031)], PIN, n=28)
L('acis_lever', 'Flap lever', 'intake_upper', [(lv, 'steel')], [TA], out=OUTA(.290), via=SLIDE, book='acis_valve', fn='Riveted on the shaft. The actuator’s rod snaps on its ball.', note='By eye.')
aj = U(thread(.0035, .0008, -.0165, 0, 12), hexnut(.0035, pitch=.0008, af=.0055, h=.0024, flange=False, n=12).translate([0, 0, -.0050]), turn([(0, -.0010), (.00175, -.0010), (.00175, 0), (0, 0)], n=14), cyl((0, 0, 0), (0, 0, .0030), .0055 / math.sqrt(3), n=6))
L('acis_adjuster', 'Adjusting screw', 'intake_upper', [(aj, 'steel')], [TA @ xf((.0002, *ADJ), z=(1, 0, 0), x=(0, 0, 1))], out=OUTA(.130) + V(0, 0, .055), via=SLIDE, thread=(.0035, .0008, .012), book='acis_valve', fn='Sets where the flap stops. Set at the factory.', note='Toyota draws it on the plate (NCF209E EG-63) and says not to touch it (RM915E 13-4). Size by eye.')
st = lambda d, a, b, n=16: U(thread(d, PITCH[round(d * 1000)], -a, -.0010, n), turn([(0, -.0015), (d * .42, -.0015), (d / 2, -.0005), (d / 2, .0030), (d * .42, .0040), (0, .0040)], n=n), thread(d, PITCH[round(d * 1000)], .0030, b, n))
L('acis_stud', 'Flap valve stud', 'intake_upper', [(st(.006, .0130, .0180), 'steel')], [xf((x, Y1, z), YP) for x, z in STU], out=UPP + V(0, .035, 0), thread=(.006, .001, .013), fits='plenum', fn='Stays in the plenum.', note='By eye.')
L('acis_nut', 'Flap valve nut', 'intake_upper', [(hexnut(.006, af=.010, h=.0060, n=18), 'dark_steel')], [TA @ xf((x, y, TH - .0004)) for x, y in SQ], out=OUTA(.050), thread=(.006, .001, .008), fn='Four nuts hold the flap valve.', note='Published: four nuts, 15 N·m (RM915E 13-4). Size by eye.')

# actuator: a vacuum can that pulls the lever through a rod
DR = V(-.191, -.982, 0) / math.hypot(.191, .982)
TC = TA @ xf(PIN + z_(ZR) + DR * .0605, z=DR, x=(0, 0, 1))                          # z = 0 on the outside of the can's bracket, z toward the nipple
DV_ = RA @ DR
OUTC = lambda k, y=.062: V(0, y, 0) + DV_ * k
edge_ = box((-.0214, 0, -.0011), (.0022, .0260, .0022))
wallp = M.batch_hull([edge_, box((-.0040, 0, -.0011), (.0060, .0300, .0022)), cyl((0, 0, -.0022), (0, 0, 0), .0165, n=40)])
t0 = inv(TC) @ TA
foot = put(M.batch_hull([cyl((x, y, TH + .0040), (x, y, TH + .0062), .0056, n=28) for x, y in FEET] + [box((-.0060, -.0350, TH + .0051), (.0250, .0040, .0022))]), t0)
web = M.batch_hull([put(box((-.0060, -.0350, TH + .0051), (.0250, .0040, .0022)), t0), edge_])
low_ = turn([(.0042, -.0002), (.0150, -.0002), (.0190, .0026), (.0202, .0100), (.0212, .0112), (.0236, .0116), (.0240, .0122), (.0240, .0138), (.0234, .0144), (.0222, .0144), (.0222, .0128), (.0206, .0124), (.0194, .0112), (.0182, .0034), (.0147, .0008), (.0042, .0008)], n=64)
can = U(wallp, foot, web, low_) - U(cyl((0, 0, -.01), (0, 0, .002), .0042, n=28), [put(cyl((x, y, 0), (x, y, .03), .0028, n=20), t0) for x, y in FEET])
L('acis_actuator', 'Actuator can and bracket', 'intake_upper', [(can, 'steel')], [TC], out=OUTC(.030), via=[V(0, .050, 0)], fits='acis_can_cap acis_diaphragm', fn='Front half of the vacuum can, with the bracket that holds it on the flap valve.', note='A saucer-shaped can on a bracket, with a rod to the lever, follows Toyota’s drawing (NCF209E EG-63, RM915E 14-154). It is crimped shut and opened here to show the inside. Sizes by eye.')
L('acis_actuator_screw', 'Actuator screw', 'intake_upper', [(screwbolt(.005, .0100, threaded=.0088, h=.0040, n=16), 'steel')], [TA @ xf((x, y, TH + .0062)) for x, y in FEET], out=OUTA(.110), thread=(.005, .0008, .0078), book='acis_actuator', fn='Holds the bracket.', note='By eye.')
di = turn([(.0030, .0034), (.0110, .0034), (.0150, .0050), (.0168, .0062), (.0178, .0100), (.0186, .0116), (.0194, .0122), (.0221, .0129), (.0221, .0140), (.0190, .0132), (.0178, .0124), (.0168, .0104), (.0160, .0070), (.0144, .0060), (.0108, .0044), (.0030, .0044)], n=64)
L('acis_diaphragm', 'Diaphragm', 'intake_upper', [(di, 'rubber')], [TC], out=OUTC(.128), via=[V(0, .050, 0)], fits='acis_can_cap', book='acis_actuator', fn='Rubber wall across the can. Vacuum on one side pulls it, and the rod with it.', note='By eye. Toyota’s test: 26.7 kPa of vacuum must move the rod, and it must stay for a minute (RM915E 13-2).')
ey = put(turn([(.0033, -.0022), (.0052, -.0022), (.0056, -.0016), (.0056, .0016), (.0052, .0022), (.0033, .0022)], n=32), xf((0, 0, -.0605), z=(1, 0, 0), x=(0, 0, 1)))
rd = U(cyl((0, 0, -.0556), (0, 0, .0038), .0020, n=20), turn([(0, .0014), (.0095, .0014), (.0100, .0018), (.0100, .0032), (0, .0032)], n=40), turn([(0, .0030), (.0028, .0030), (.0028, .0046), (.0072, .0046), (.0078, .0052), (.0078, .0070), (.0070, .0070), (.0070, .0058), (.0036, .0058), (.0034, .0066), (0, .0068)], n=40))
L('acis_rod', 'Actuator rod', 'intake_upper', [(rd, 'steel'), (U(ey, cyl((0, 0, -.0558), (0, 0, -.0500), .0034, n=20)) - cyl((0, 0, -.054), (0, 0, -.049), .0020, n=20), 'black')], [TC], out=OUTC(.112), via=[V(0, .050, 0)], fits='acis_lever acis_diaphragm', book='acis_actuator', fn='Snapped on the lever’s ball at one end, riveted to the diaphragm at the other.', note='By eye.')
L('acis_spring', 'Actuator spring', 'intake_upper', [(spring_wire(.0088, .0006, .0058, .0272, 5, n=8, seg=18), 'steel')], [TC], out=OUTC(.146), via=[V(0, .050, 0)], fits='acis_rod', book='acis_actuator', fn='Pushes the rod back when the vacuum is let off, which opens the flap.', note='By eye.')
cp = turn([(.0222, .0132), (.0222, .0142), (.0206, .0146), (.0198, .0156), (.0186, .0240), (.0160, .0262), (.0130, .0268), (.0120, .0282), (.0050, .0286), (.0036, .0294), (.0030, .0310), (.0030, .0410), (.0036, .0418), (.0036, .0426), (.0030, .0444), (.0024, .0450), (.0016, .0450), (.0016, .0276), (.0110, .0272), (.0120, .0258), (.0154, .0252), (.0176, .0234), (.0188, .0152), (.0198, .0138), (.0206, .0132)], n=64)
L('acis_can_cap', 'Can lid with nipple', 'intake_upper', [(cp, 'steel')], [TC], out=OUTC(.172), via=[V(0, .050, 0)], fits='vacuum_hose_3 acis_actuator', book='acis_actuator', fn='Vacuum from the solenoid valve comes in here.', note='By eye.')

# ---- solenoid valve, tank and hoses ----------------------------------------------------------------------------------
TV = xf((VSV[0] + .0040, *VSV[1:]), XP)
TSO = xf((-.0185, -.0225, .0110), z=(0, -1, 0), x=(1, 0, 0))
sk, pn = socket_(2, .0135, .0105, back=.0030, deep=.0115, wall=.0013, r=.0022)
vb = U(rbox((-.0235, 0, .0110), (.0270, .0210, .0160), .0022, 8), M.batch_hull([cyl((0, 0, 0), (0, 0, .0030), .0078, n=28), box((-.0130, 0, .0015), (.0040, .0190, .0030))]), box((-.0220, 0, .0018), (.0220, .0190, .0036)), put(sk, TSO),
       put(turn([(0, 0), (.0070, 0), (.0070, .0040), (.0064, .0050), (0, .0050)], n=32), xf((-.0368, 0, .0110), z=(-1, 0, 0), x=(0, 0, 1))))
vb -= U(cyl((0, 0, -.01), (0, 0, .0031), .0033, n=24), box((-.0380, 0, .0110), (.0022, .0020, .02)))
vn = U([put(turn([(.0012, -.0010), (.0040, -.0010), (.0040, .0010), (.0026, .0012), (.0026, .0090), (.0032, .0098), (.0032, .0106), (.0026, .0122), (.0020, .0130), (.0012, .0130)], n=28), xf((-.0318, s * .0104, .0110), z=(0, s, 0), x=(1, 0, 0))) for s in (-1, 1)])
L('acis_vsv', 'Flap solenoid valve', 'intake_upper', [(U(vb, vn), 'black'), (put(pn, TSO), 'brass')], [TV], out=V(.055, 0, 0), fits='vacuum_hose_2 vacuum_hose_3', fn='Electric valve. The engine computer uses it to send vacuum to the actuator.', note='A small box with a plug, two hose nipples and a filter cap: RM915E 13-3. Published: 33 to 39 ohms at 20 °C. Shape, place and size by eye.')
L('acis_vsv_connector', 'Solenoid valve connector', 'intake_upper', harness_plug(2, .0135, .0105, .0115, wall=.0013, r=.0022, body=.0090, lead=.0090, bend=.0030), [TV @ TSO], out=V(.055, .040, 0), via=[V(0, .016, 0)], fits='acis_vsv', fn='Plug of the engine harness.', note='By eye.')
TK = xf((TANK[0] + .0040, *TANK[1:]), XP)
TKX, TKZ, TKR = -.0225, .0212, .0180
tb = place(turn([(0, -.0310), (.0120, -.0310), (.0166, -.0280), (TKR, -.0240), (TKR, -.0012), (TKR + .0014, -.0010), (TKR + .0014, .0010), (TKR, .0012), (TKR, .0240), (.0166, .0280), (.0120, .0310), (0, .0310)], n=56) - turn([(0, -.0290), (.0112, -.0290), (.0160, -.0236), (.0160, .0236), (.0112, .0290), (0, .0290)], n=48), (TKX, 0, TKZ), np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).astype(float))
tb += U(M.batch_hull([cyl((0, 0, 0), (0, 0, .0030), .0078, n=28), box((-.0130, 0, .0015), (.0040, .0220, .0030))]), M.batch_hull([box((-.0130, 0, .0015), (.0040, .0220, .0030)), box((TKX + .0010, 0, TKZ - TKR + .0008), (.0090, .0220, .0014))])) - U(place(cyl((0, 0, -.02), (0, 0, .02), .0170, n=48), (TKX, 0, TKZ), np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).astype(float)), cyl((0, 0, -.01), (0, 0, .01), .0033, n=24))
TN = [(TKX + s * .0070, -.0300, TKZ) for s in (1, -1)]
tb += U([put(turn([(.0012, -.0008), (.0044, -.0008), (.0044, .0004), (.0026, .0008), (.0026, .0095), (.0032, .0103), (.0032, .0111), (.0026, .0127), (.0020, .0135), (.0012, .0135)], n=28), xf(p, z=(0, -1, 0), x=(1, 0, 0))) for p in TN]) - U([put(cyl((0, 0, -.004), (0, 0, .002), .0012, n=16), xf(p, z=(0, -1, 0), x=(1, 0, 0))) for p in TN])
L('vacuum_tank', 'Vacuum tank', 'intake_upper', [(tb, 'plastic')], [TK], out=V(.060, 0, 0), fits='vacuum_hose_1 vacuum_hose_2', fn='Stores vacuum, so the flap still moves when the throttle is wide open and the plenum has none to give.', note='A small sealed can with nipples: RM915E 14-172. Shape, place and size by eye.')
L('vacuum_screw', 'Screw for valve and tank', 'intake_upper', [(screwbolt(.006, .0100, threaded=.0086, h=.0046, n=16), 'steel')], [T @ xf((0, 0, .0030)) for T in (TK, TV)], out=[V(.100, 0, 0), V(.095, 0, 0)], thread=(.006, .001, .0070), book='acis_vsv', fn='Holds the vacuum tank and the solenoid valve.', note='By eye.')
at = lambda T, p: (T @ [*p, 1])[:3]
A1, A2 = [at(TK, V(*p) - V(0, .0030, 0)) for p in TN]
S2, S3 = at(TV, (-.0318, .0126, .0110)), at(TV, (-.0318, -.0126, .0110))
EY = lambda a: V(0, a, 0)
S1 = V(*SM) + V(.0022, 0, 0)
NC = at(TC, (0, 0, .0325))
HR = .0052
paths = {1: ('plenum to tank', [S1, S1 + V(.010, 0, 0), S1 + V(.0190, -.0030, -.0060), A1 + EY(.012), A1]),
         2: ('tank to solenoid valve', [A2, A2 + EY(.013), S2 - EY(.013), S2]),
         3: ('solenoid valve to actuator', [S3, S3 + EY(.013), V(.1500, .2000, .8620), V(.1430, .2240, .8850), V(.1430, .2520, .8890), V(.1530, .2960, .8800), V(.1470, .3260, .9040), V(.1150, .3480, .9200), (.0600, .3520, .9210), (.0050, .3480, .9120), (-.0270, .3370, .8960), NC + DV_ * .0280 + V(0, .004, .006), NC + DV_ * .0140, NC])}
for k, (nm, p) in paths.items():
    p = np.array([np.asarray(q, float) for q in p])
    TH_ = xf(p[len(p) // 2])
    L(f'vacuum_hose_{k}', f'Vacuum hose, {nm}', 'intake_upper', [(put(pipe(p, HR, 16, 4) - pipe(np.vstack([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]), .0027, 10, 4), inv(TH_)), 'rubber')], [TH_], out={1: V(.110, 0, .020), 2: V(.110, 0, -.030), 3: V(.040, .110, .060)}[k], flex='plenum acis_vsv vacuum_tank acis_can_cap acis_actuator acis_frame vacuum_hose_1 vacuum_hose_2 plenum_nipple booster_nipple vacuum_screw', book='vacuum_tank', fn='Small rubber hose for vacuum.', note='Its two ends follow Toyota’s hose diagram; its path is by eye.')

# ---- stay --------------------------------------------------------------------------------------------------------
FOOT_ = V(*J.STAYT['p'])                                                            # where its lower end sits on the exhaust side of the rear head, facing the firewall
SP = [(STAY[0], STAY[2] - .0130), (.1590, .8000), (.1590, .7480), (FOOT_[0], FOOT_[2] + .0125)]      # x, z of the bends: it bows out round the edge of the valve cover
sy_ = lambda z: STAY[1] + (FOOT_[1] - STAY[1]) * (STAY[2] - z) / (STAY[2] - FOOT_[2])
rod_ = lambda x, z, w=.0190: cyl((x + .0015, sy_(z) - w / 2, z), (x + .0015, sy_(z) + w / 2, z), .0015, n=12)
eye_ = lambda p: cyl(p, p + V(.0030, 0, 0), .0100, n=36)
sy = U(M.batch_hull([eye_(STAY), rod_(*SP[0])]), M.batch_hull([eye_(FOOT_), rod_(*SP[3])]), [M.batch_hull([rod_(*p), rod_(*q)]) for p, q in zip(SP, SP[1:])])
sy += M.batch_hull([cyl((.1618, sy_(z) - .0030, z), (.1618, sy_(z) + .0030, z), .0013, n=10) for z in (.7930, .7550)])      # pressed rib
sy -= U([cyl(p - V(.01, 0, 0), p + V(.01, 0, 0), .0045, n=28) for p in (STAY, FOOT_)])
TY2 = xf(STAY, XP)
L('stay_1', 'Plenum stay', 'intake_upper', own([(sy.simplify(1e-5), 'steel')], TY2), [TY2], out=V(.045, 0, 0), fn='Props the plenum on the rear cylinder head, so it does not shake.', note='Bent strip with one hole at each end (RM915E 14-154). It runs from the plenum’s transmission end down and toward the timing belt, and both bolts go in from behind (RM915E 14-149). How far it bows out and its size are by eye.')
L('stay_bolt', 'Stay bolt', 'intake_upper', [(screwbolt(.008, .0140, threaded=.0125, n=18), 'dark_steel')], [xf(p + V(.0030, 0, 0), XP) for p in (STAY, FOOT_)], out=V(.075, 0, 0), thread=(.008, .00125, .0110), fn='One at each end of the stay.', note='Published: two bolts, 20 N·m (RM915E 14-149). Size by eye.')

# ---- lifting hook No. 1: a folded strip between the rear head and the plenum -----------------------------------------------
LOW = V(FOOT_[0], .2330, FOOT_[2])                                                  # M10 hole in the rear head, beside the one of the stay
HT, HWD = .0035, .0300                                                              # sheet, width
HP = np.array([(LOW[0], LOW[2] - .0130), (LOW[0], LOW[2] + .0130), (.1600, .7520), (.1615, .8000), (HANG[0], HANG[2] - .0140), (HANG[0], HANG[2] + .0130), (.1560, .8930), (.1650, .9060), (.1760, .9090), (.1840, .9020)])
hy_ = lambda z: LOW[1] + (HANG[1] - LOW[1]) * min(max((z - LOW[2]) / (HANG[2] - LOW[2]), 0), 1)
ln = lambda p, w: cyl((p[0] + HT / 2, hy_(p[1]) - w / 2, p[1]), (p[0] + HT / 2, hy_(p[1]) + w / 2, p[1]), HT / 2, n=12)
WID = [HWD] * 5 + [.0270, .0230, .0210, .0200, .0190]
hk = U([M.batch_hull([ln(p, w), ln(q, v)]) for p, q, w, v in zip(HP, HP[1:], WID, WID[1:])])
fold = lambda p, s, d: [ball((p[0] + HT / 2 + d[0] * k, hy_(p[1]) + s * (HWD / 2 - HT / 2), p[1] + d[1] * k), HT / 2, 10) for k in (0, 1)]
out_ = [(.0080, -.0010), (.0085, -.0050), (.0085, -.0030), (.0085, .0010), (.0030, .0010)]                 # how far the edges are folded out, away from the engine
hk += U([M.batch_hull(fold(p, s, d) + fold(q, s, e)) for s in (-1, 1) for p, q, d, e in zip(HP[:4], HP[1:5], out_, out_[1:])])
for z, x in ((.8480, HANG[0]), (.7620, .1603)):                                     # two small ears for pipes
    y = hy_(z) - HWD / 2
    ear = M.batch_hull([cyl((x, y - .0090, z), (x + .0025, y - .0090, z), .0062, n=24), box((x + .00125, y + .0010, z), (.0025, .0020, .0130))])
    hk += ear - cyl((x - .01, y - .0090, z), (x + .01, y - .0090, z), .0033, n=20)
hk -= U([cyl(p - V(.01, 0, 0), p + V(.01, 0, 0), .0055, n=28) for p in (LOW, HANG)], [cyl(p + V(HT, 0, 0), p + V(.02, 0, 0), .0113, n=32) for p in (LOW, HANG)])
TH1 = xf(HANG, XP)
L('hanger_1', 'Lifting hook No. 1', 'intake_upper', own([(hk.simplify(1e-5), 'dark_steel')], TH1), [TH1], out=V(.060, 0, 0), book='block/hanger_1', fn='The hoist hooks in at its top to lift the engine out. In the van it also props the plenum.', note='A folded strip with a curled top, two small ears and one bolt at each end (RM915E 14-154). Its place at the timing end behind the engine, and both bolts going in from behind, are from RM915E 14-149. How far it bows out and its size are by eye.')
L('hanger_1_bolt', 'Lifting hook bolt', 'intake_upper', [(screwbolt(.010, .0205, threaded=.0180, n=16), 'dark_steel')], [xf(p + V(HT, 0, 0), XP) for p in (LOW, HANG)], out=V(.100, 0, 0), thread=(.010, .00125, .0165), book='block/hanger_1_bolt', fn='One in the rear head, one in the plenum.', note='Published: two bolts, 39 N·m (RM915E 14-149, 14-154). M10 is worked out from the torque; length by eye.')

# ---- engine cover --------------------------------------------------------------------------------------------------
TE = xf((-.2300, .0570, .8800))
skinc = EN.PARTS['engine_cover']['geo']
lid = [m for m, t in skinc if t == 'plastic'][0]
GZ = .8800                                                                          # height of the ball that holds each back corner
cups = U([turn([(.0092, .8715), (.0112, .8715), (.0118, .8730), (.0118, .8960), (.0092, .8960)], (*p, 0), n=40) for p in POST])
topc = xf(EN.CP, EN.CR)
under = put(box((.13, .06, -.2140), (.5, .6, .4)), topc)                            # everything below the underside of the lid
lid = lid + (cups ^ under)
lid -= put(U([box((.0400, y, -.0730), (.0200, .0045, .0450)) for y in (-.1203, .2603)]), topc)      # the two small cheeks that close the ends of the front lip: in the van model they reach 10 mm further back, by eye and out of sight in the photo, and there they cut into the plug of coil 2
lid -= box((-.0980, .06, .8370), (.0220, .6, .1000)) + box((-.1120, .2610, .8260), (.0300, .0080, .1000))                                # the lip along its back edge reaches 8 mm less far down than in the van model, to clear the runners: also by eye, the photo looks over it
L('engine_cover', 'Engine cover', 'intake_upper', own([(lid, 'plastic')] + slim(skinc[1:], .75, 800), TE), [TE], out=(0, 0, .330), src='pho', fits='cover_grommet', fn='Plastic lid over the front bank and the valley. It hides the wiring and quiets the injectors.', note='Outline, ribs, badge and lettering traced from the engine bay photo. The two cups under its back edge are a guess. So is how far down its back lip goes, and how far back the two end pieces of its front lip reach: the photo does not show them.')
gm = turn([(.0030, .8706), (.0062, .8700), (.0104, .8700), (.0104, .8715), (.0091, .8718), (.0091, .8850), (.0084, .8858), (.0044, .8858), (.0046, .8836), (.0050, .8800), (.0044, .8772), (.0032, .8756)], n=40)
L('cover_grommet', 'Engine cover grommet', 'intake_upper', [(gm.translate([0, 0, -GZ]), 'rubber')], [xf((*p, GZ)) for p in POST], out=(0, 0, .265), fits='cover_stud', flex='cover_stud engine_cover', fn='Rubber cup that snaps over a ball and holds the back of the cover without rattling.', note='A guess. Toyota’s page for the 2002 Camry speaks of two hidden clips (RM915E 14-157); how the van’s cover is held at the back is not confirmed.')
bs = U(thread(.006, .001, -.0110, -.0004, 16), turn([(0, -.0010), (.0030, -.0010), (.0030, 0), (0, 0)], n=16), cyl((0, 0, 0), (0, 0, .0050), .010 / math.sqrt(3), n=6), turn([(0, .0040), (.0048, .0040), (.0030, .0062), *((x, z + .8500 - PTOP) for x, z in ((.0028, .0262), (.0036, .0270), (.0046, .0288), (.0049, .0302), (.0046, .0322), (.0034, .0342), (.0020, .0350), (0, .0350)))], n=32))
L('cover_stud', 'Engine cover ball stud', 'intake_upper', [(bs, 'steel')], [xf((*p, PTOP)) for p in POST], out=UPP + V(0, 0, .055), thread=(.006, .001, .011), fits='plenum', fn='Screwed into a post of the plenum. The cover snaps on it.', note='The two posts are in Toyota’s drawing of the plenum (NCF209E EG-63). That they carry the cover, and the ball, are a guess.')
XM = np.column_stack([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]).astype(float)              # +z toward the front of the van
fronts = (.205, .066, -.110)
hx = lambda y: (topc @ [-.0230, y, -.0710, 1])[:3]
RX_ = topc[:3, :3] @ XM
L('engine_cover_bolt', 'Engine cover fastener', 'intake_upper', [(screwbolt(.006, .0220, threaded=.0130, h=.0055, n=16), 'dark_steel')], [xf(hx(y), RX_) for y in fronts], out=V(-.060, 0, 0), thread=(.006, .001, .012), book='engine_cover_nut', fits='engine_cover', fn='Holds the front edge of the cover.',
  note='The three round places along the front edge are in the engine bay photo. What sits in them is a guess: kind, size and count are not confirmed. On the 2002 Camry Toyota uses two cap nuts instead (5 mm hex key, 7.9 N·m) and two clips (RM915E 14-157).')

# ---- order -------------------------------------------------------------------------------------------------------
S = lambda *a, **k: step('intake_upper', *a, **k)
S(['engine_cover_bolt'], 'Undo the three fasteners along the front edge of the engine cover.', back='Fit the three fasteners.', tool='10 mm socket', care='A guess from the photo. The 2002 Camry has two cap nuts instead.')
S(['engine_cover', 'cover_grommet'], 'Pull the back of the cover straight up off its two balls and lift it away.', back='Press the cover down on its two balls.', src='RM915E 14-157')
S(['stay_bolt'], 'Unscrew the two bolts of the stay.', back='Bolt the stay on.', tool='12 mm socket', torque=(20, ''), src='RM915E 14-144, 14-149')
S(['stay_1'], 'Take the stay away.', back='Hold the stay in place.', src='RM915E 14-144')
S(['hanger_1_bolt'], 'Unscrew the two bolts of lifting hook No. 1.', back='Bolt the lifting hook on.', tool='14 mm socket', torque=(39, ''), src='RM915E 14-144, 14-149')
S(['hanger_1'], 'Take the lifting hook away.', back='Hold the lifting hook in place.', src='RM915E 14-144')
S(['acis_vsv_connector', 'vacuum_hose_3', 'vacuum_hose_2', 'vacuum_hose_1'], 'Unplug the solenoid valve and pull off the three vacuum hoses.', back='Push the hoses and the plug back on.', care='Mark each hose, so it goes back to the same nipple.', src='RM915E 14-143, 14-172')
S([('vacuum_screw', [0]), 'vacuum_tank'], 'Unscrew the vacuum tank.', back='Screw the vacuum tank on.', tool='10 mm socket', src='RM915E 14-144')
S([('vacuum_screw', [1]), 'acis_vsv'], 'Unscrew the solenoid valve.', back='Screw the solenoid valve on.', tool='10 mm socket', src='RM915E 14-144')
S(['acis_actuator_screw', 'acis_actuator', 'acis_rod', 'acis_diaphragm', 'acis_spring', 'acis_can_cap'], 'Unscrew the actuator and unsnap its rod from the lever. It is crimped shut; here it opens to show the inside.', back='Snap the rod on the lever and screw the actuator on.', care='In the workshop the actuator stays on the flap valve.', src='RM915E 13-4')
S(['acis_nut'], 'Undo the four nuts of the flap valve. Toyota does this with the plenum on the bench; the way out is the same.', back='Fit the four nuts.', tool='10 mm socket', torque=(15, ''), src='RM915E 13-4')
S(['acis_frame', 'acis_gasket', 'acis_flap', 'acis_flap_screw', 'acis_shaft', 'acis_seal', 'acis_lever', 'acis_adjuster'], 'Draw the flap valve straight out of the plenum. Its flap, shaft and lever stay together in service; here they come apart.', back='Seal the edges of the frame where Toyota shows it, then slide the valve in with a new gasket.', care='Do not touch the adjusting screw.', src='RM915E 13-4')
S(['plenum_bolt', 'plenum_nut'], 'Undo the two bolts and two nuts of the plenum.', back='Tighten the two bolts and two nuts evenly, in several rounds.', tool='8 mm hex key, 14 mm socket', torque=(43, ''), src='RM915E 14-144, 14-149')
S(['plenum', 'booster_nipple', 'pcv_nipple', 'plenum_nipple', 'acis_stud', 'cover_stud'], 'Lift the plenum off. Its nipples and studs stay in it.', back='Lower the plenum over the two studs.', care='Stuff clean rags into the open ports.', src='RM915E 14-144')
S(['plenum_gasket'], 'Take off the gasket.', back='Lay on a new gasket.', src='RM915E 14-144, 14-149')
