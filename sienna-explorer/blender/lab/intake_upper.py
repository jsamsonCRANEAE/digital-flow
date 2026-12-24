"""Plenum with its flap valve (ACIS), vacuum parts, stay and the engine cover."""
import shared as EN
import joints as J
from kit import *
from fittings import *
from core import split, mesh_up
from joints import XC, FZ, GT, TOPR, TOPY, TOPC, PLB, THR, TCO as CO, EAR, throttle_edge
from valve_covers import NK                             # the oil filler: its seat, z out of the neck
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
CX, CZ = .0820, .9350                                                               # middle of the chambers. Height: 85 mm over the seat of the flange, read from NCF209E EG-63, which gives 75 to 101, about 91 at the distance used here; good to 15 mm. The bay photo gives 410 mm over the crank in the car, where the engine leans back by 16 degrees: 450 to 465 in the engine's own axes, the same place
HW, HH, RC = .0520, .0360, .0240                                                    # half width, half height and corner radius outside
Y0, Y1 = -.0150, .2850                                                              # ends of the chambers; the timing end is open and closed by the flap valve
WT, DV = .0040, .0050                                                               # wall, and the wall between the two chambers
BR = .0300                                                                          # opening for the throttle
THF = THR @ xf((0, .0007, 0))                                                       # the face for the throttle stands back by the thickness of its gasket
t_ = lambda e, d, z: (THR @ [e, d, z, 1])[:3]                                       # a point at the throttle flange: along the throttle shaft, into the plenum, up
NECK = [t_(0, .0220, 0), V(.0772, -.0620, THR[2, 3] + .0020), V(.0815, -.0380, THR[2, 3] + .0050)]      # the way from the turned flange to the end of the chambers
POST = [(XC - .0405, .2206), (XC - .0405, .0190)]                                   # posts that carry the engine cover's back edge
PTOP = SEAT + .0250                                                                 # 23 to 28 mm on NCF209E EG-63
CM = (TOPY[1] + TOPY[6]) / 2                                                        # middle of the row of openings
YC = lambda n: .1340 + (TOPY[n] - CM) * .90                                      # where each runner leaves the chamber

# ---- plenum ------------------------------------------------------------------------------------------------------
pol2 = lambda c, r, n=28: CS.circle(r, n).translate([float(c[0]), float(c[1])])
edge = J.top_edge(*[CS.batch_hull([pol2(p, .0085), pol2((XC - .010, p[1]), .0100)]) for p in POST])
EP = max(edge.simplify(4e-5).to_polygons(), key=len)


LEAN = {4: V(.0020, .0032, 0)}                                                      # runner 4 leans away from the bolt beside it, so that the bolt's head has room


def way(n, s, grow=0., low=0.):
    """One of the two halves (s = +1 or -1) of a runner. Cylinders 1, 3 and 5 start in the upper chamber, 2, 4 and 6 in the lower one.
    Its middle line leaves the box level and turns down to the flange in one sweep; the oval mouth grows into the round opening."""
    up = bank(n) > 0
    T, yc, z = TOPC(n), YC(n), CZ + (.0172 if up else -.0172)
    B = np.array([(.0240, yc, z), (-.0520 if up else -.0700, yc + (T[1] - yc) * .9, z), (*(T + LEAN.get(n, 0))[:2], z - (0 if up else .0120)), (*(T + LEAN.get(n, 0))[:2], Z0 + .0130)])
    t = np.linspace(0, 1, 9)[:, None]
    p = (1 - t) ** 3 * B[0] + 3 * (1 - t) ** 2 * t * B[1] + 3 * (1 - t) * t * t * B[2] + t ** 3 * B[3]
    q = np.clip(t[:, 0] / .8, 0, 1)
    q = q * q * (3 - 2 * q)
    end = TOPR - .0004
    half = .0088 * (1 - q)                                                          # half the distance between the two circles that make the oval
    area = 1133e-6 + (math.pi * end ** 2 - 1133e-6) * q                             # opens steadily toward the engine
    r = (-4 * half + np.sqrt(16 * half ** 2 + 4 * math.pi * area)) / (2 * math.pi)
    p[:, 1] += s * half
    p = np.vstack([[.0600 if not grow else .0420, yc + s * .0088, z], p, [T[0], T[1], Z0 + .0010 - low * .1], [T[0], T[1], Z0 - .0040 - low]])
    return stube(p, [float(a) + grow for a in (r[0], *r, end, end)], 5)


SHELL = sbox((CX, (Y0 + Y1) / 2 + .010, CZ), (2 * HW, Y1 - Y0 + .020, 2 * HH), RC)
c = join(SHELL, [way(n, s, .0036) for n in TOPY for s in (1, -1)], k=.0045)
c = join(c, stube([t_(0, .001, 0), *NECK, (CX, -.0080, CZ - .0040), (CX - .0040, .0400, CZ)], [.0346, .0346, .0350, .0355, .0360, .0340], 5), k=.012)
TED = max(throttle_edge().simplify(3e-5).to_polygons(), key=len)
c = join(c, splate(TED, 0, .0125, 'xz', .0015).at(THR[:3, 3], THR[:3, :3]), k=.008)
c = join(c, [scyl(t_(a * CO, 0, e * CO), t_(a * CO, .0205, e * CO), .0102, .0088, e=.0020) for a in (-1, 1) for e in (-1, 1)], k=.008)
c = join(c, scyl(t_(-.0140, .0330, .0250), t_(-.0140, .0330, .0560), .0086, .0082, e=.0012), k=.005)                                             # post on the neck, right behind the flange
QC = ((-1, -1), (1, -1), (1, 1), (-1, 1))
PLC = [(CX + a * .0442, CZ + e * .0318) for a, e in QC]                              # corners of the flap valve's plate, 8.8 mm inside its edge
STU = [(CX + a * .0295, CZ + e * .0215) for a, e in QC]                              # its four studs stand well inside: 53 to 62 mm apart along the plate and 41 to 46 across it, with the plate of 106 x 81 as the scale (RM915E 13-2 and 13-4, NCF209E EG-63)
c = join(c, splate(PLC, Y1 - .0100, Y1, 'xz', .0012, .0088), k=.004)
c = join(c, [srod((CX + x, .1450, CZ + HH - .0003), (CX + x, .2700, CZ + HH - .0003), .0020) for x in (-.026, -.013, 0, .013, .026)], [srod((x, .1400, CZ + d), (x, .2600, CZ + d), .0018) for x, d in ((CX + HW - .0003, .008), (CX + HW - .0003, -.008))], k=.0025)      # ribs on the half toward the timing belt
c = join(c, splate(EP, Z0 - .0010, SEAT, 'xy', .0014), k=.0050)
c = join(c, [scyl((*p, SEAT - .003), (*p, SEAT + .0010), .0100, .0092, e=.0008) for p in PLB], [sbox((*p, (Z0 + PTOP) / 2 + .002), (.0125, .0125, PTOP - Z0 - .002), .0020) for p in POST], k=.0035)
BOO, PCV, SMALL = (CX + HW, .1840, CZ + .0100), (.0500, .0060, CZ + .0300), (CX + HW, .1040, CZ + .0090)
DP = V(-.62, 0, .785) / math.hypot(.62, .785)
STAY, HANG = V(.1480, -.0140, CZ - .0200), V(.1540, .2380, CZ - .0210)                        # bosses for the stay and the lifting hook, both facing the firewall
TANK, VSV = (CX + HW, .0430, CZ), (CX + HW, .1480, CZ + .0080)
c = join(c, scyl((BOO[0] - .004, *BOO[1:]), (BOO[0] + .0060, *BOO[1:]), .0122, .0115, e=.0010), scyl(V(*PCV) - DP * .010, V(*PCV) + DP * .0045, .0112, .0105, e=.0010), scyl((SMALL[0] - .003, *SMALL[1:]), (SMALL[0] + .0040, *SMALL[1:]), .0060, .0054, e=.0008),
         scyl(STAY - V(.0300, -.0100, -.0040), STAY, .0125, .0096, e=.0010), scyl(HANG - V(.0300, 0, -.0060), HANG, .0150, .0118, e=.0010), [scyl((x - .004, y, z), (x + .0044, y, z), .0085, .0075, e=.0008) for x, y, z in (TANK, VSV)], k=.004)
core = meet(sbox((CX, (Y0 + Y1) / 2 + .020, CZ), (2 * (HW - WT), Y1 - Y0 + .040 - 2 * WT, 2 * (HH - WT)), RC - WT), k=0)
_w = [(-.0080, -.0095), (.0300, 0), (.3300, 0)]                                       # y, height over the middle of the chambers: behind the throttle, which sits lower, the wall runs down to the middle of the bore
wall = splate([(y, CZ + z - DV / 2) for y, z in _w] + [(y, CZ + z + DV / 2) for y, z in _w[::-1]], CX - .1, CX + .1, 'yz', .0004, .0004)      # begins right behind the throttle, so that cylinder 6, the first one there, gets its air from the lower chamber only
core = join(core, stube([t_(0, -.02, 0), *NECK, (CX, -.0080, CZ - .0040), (CX - .0040, .0340, CZ - .0010)], [BR, BR, BR, .0304, .0310, .0290], 5), k=.004)
core = cut(core, wall, k=.002)
core = cut(core, [sbox((x, Y1 - .0010, z + np.sign(z - CZ) * .0070), (.0152, .0420, .0170), .0020) for x, z in STU], [scyl((x, Y1 - .0220, z), (x, Y1 + .02, z), .0078, e=.0015) for x, z in STU], k=.0025)
core = join(core, [cut(way(n, s, low=.012), meet(wall, sbox((.0800, .16, CZ), (.0920, .40, .06), .0004), k=0), k=.002) for n in TOPY for s in (1, -1)], k=.0015)
c = cut(c, core, k=.0015)
box_ = cast(c, h=.0021, tol=.00017)
box_ = EN.thin(box_, 14500)
box_ = (box_ - box((-.140, .13, Z0 - .05), (.304, .8, .1))) - put(box((0, -.03, 0), (.14, .06, .14)), THF) - box((CX, Y1 + .05, CZ), (.150, .1, .090))      # the end face of the chambers; runner 1 and its stud lobe reach further
FW, FD = .0430, .0062                                                               # flap frame: half width at the plate, half height; the slot for it is a little bigger
FN_, FL = .0380, .0920                                                              # half width near its end, length. Both widths and the length of the plate from RM915E 13-4, measured in flap diameters
FRAME = [(.0080, FW), (-.0120, FW), (-.0800, FN_), (-FL + .0040, FN_ - .0006), (-FL, FN_ - .0050)]      # (along the shaft, half width)
taper = lambda g: M.hull_points(np.array([[CX + s * (w + g), Y1 + .0007 + z - (.0010 if z < -.05 else 0), CZ + q * (FD + g)] for z, w in FRAME for s in (-1, 1) for q in (-1, 1)]))      # its shape with g of air all round
box_ -= U([cyl(TOPC(n) + V(0, 0, FZ - .02), TOPC(n) + V(0, 0, Z0 + .0060), TOPR, n=56) for n in TOPY], [turn([(0, -.0002), (TOPR + .0008, -.0002), (TOPR, .0007), (0, .0007)], TOPC(n) + V(0, 0, Z0), n=56) for n in TOPY],
          [cyl((*p, SEAT), (*p, SEAT + h), r, n=32) for p, r, h in zip(PLB, (.0126, .0091, .0091, .0126), (.020, .090, .090, .020))], [cyl((*p, PTOP), (*p, PTOP + .02), .0100, n=16) for p in POST], [cyl((*p, FZ - .02), (*p, SEAT + .01), .0054, n=28) for p in PLB], [turn([(0, SEAT - .0005), (.0054, SEAT - .0005), (.0060, SEAT + .0002), (0, SEAT + .0002)], (*p, 0), n=28) for p in PLB],
          taper(.0004), put(cyl((0, -.01, 0), (0, .010, 0), BR, n=72) + turn([(0, -.0002), (BR + .0007, -.0002), (BR, .0006), (0, .0006)], (0, 0, 0), (0, 1, 0), 72) + cyl((EAR[0], -.01, EAR[1]), (EAR[0], .0085, EAR[1]), .0030, n=20), THF))
SM = (SMALL[0] + .0036, *SMALL[1:])
TAP = U([stepped(THR @ xf((a * CO, 0, e * CO), YN), .008, .0170, n=16) for a in (-1, 1) for e in (-1, 1)], [stepped(xf((x, Y1, z), YP), .006, .0150) for x, z in STU], [stepped(xf((*p, PTOP)), .006, .0130) for p in POST], stepped(xf(STAY, XP), .008, .0150), stepped(xf(HANG, XP), .010, .0190),
          [stepped(xf((x + .0040, y, z), XP), .006, .0060) for x, y, z in (TANK, VSV)])
box_ -= U(cyl((BOO[0] - .008, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .0060, n=28), cyl((BOO[0] - .0026, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .0075, n=28), cyl(V(*PCV) - DP * .014, V(*PCV) + DP * .02, .0055, n=28), cyl(V(*PCV) - DP * .0032, V(*PCV) + DP * .02, .0070, n=28), cyl((SMALL[0] - .008, *SMALL[1:]), (SMALL[0] + .02, *SMALL[1:]), .0018, n=16), cyl((SMALL[0] - .0026, *SMALL[1:]), (SMALL[0] + .02, *SMALL[1:]), .0028, n=18))
box_ -= U(cyl((BOO[0] + .0055, *BOO[1:]), (BOO[0] + .02, *BOO[1:]), .014, n=24), cyl(V(*PCV) + DP * .0040, V(*PCV) + DP * .02, .013, n=24), cyl(SM, (SMALL[0] + .02, *SMALL[1:]), .008, n=20), cyl(STAY, STAY + V(.01, 0, 0), .0125, n=24), cyl(HANG, HANG + V(.01, 0, 0), .0145, n=24), [cyl((x + .0040, y, z), (x + .02, y, z), .0095, n=24) for x, y, z in (TANK, VSV)])
skin = [box((XC, CM, Z0), (.12, .42, .0010)), put(box((0, 0, 0), (.115, .0008, .115)), THF), box((CX, Y1, CZ), (.14, .0010, .1)), taper(.0007)]
skin += [cyl((*p, SEAT - .0004), (*p, SEAT + .001), .0090, n=24) for p in PLB] + [box((*p, PTOP), (.0116, .0116, .0008)) for p in POST] + [cyl(STAY - V(.0004, 0, 0), STAY + V(.001, 0, 0), .0094, n=24), cyl(HANG - V(.0004, 0, 0), HANG + V(.001, 0, 0), .0116, n=28)] + [cyl((x + .0036, y, z), (x + .0050, y, z), .0073, n=24) for x, y, z in (TANK, VSV)]
box_ = EN.thin(box_, int(box_.num_tri() * .82)) - TAP                                     # before it is divided into its two finishes: thinned one by one, they would no longer meet
bright, rough = split(box_, U(skin))
TP = xf((CX, .1340, CZ))
UPP = V(0, 0, .110)
L('plenum', 'Plenum', 'intake_upper', own([(m - box((-.140, .13, Z0 - .05 + 2e-6), (.304, .8, .1)), t) for m, t in ((rough, 'plenum'), (bright, 'machined'))], TP), [TP], out=UPP, fits='booster_nipple pcv_nipple plenum_nipple cover_stud acis_stud throttle_stud throttle_bolt',
  fn='Shared air box for all six cylinders. A wall inside divides it into an upper and a lower chamber, three runners each. The flap valve sits in a slot in that wall.',
  note='The ribbed box, six runners side by side, the square throttle flange with its ear, on a neck of its own and turned toward the front, the open end for the flap valve and the wavy lower flange with its two posts follow Toyota’s drawings (NCF209E EG-63, RM915E 14-154). Openings and bolt places are scaled from RM915E 14-203. How high the box stands over the flange, 85 mm from seat to middle, is read from NCF209E EG-63 and good to about 15 mm only: that drawing gives 75 to 101 mm depending on how far back the box sits, about 91 at the distance used here, and the 3.3 liter engine has 117. Its size and how far back it sits come from the engine bay photo. How high the lower flange sits is a fit to Toyota’s two three-quarter views of the lower manifold. Which runner starts in which chamber and the walls are by eye. The flange is turned by 35 degrees, good to 5: that drawing gives 35 to 50, the view of the throttle body on ACRM033V2 10-9 33 to 39, and the engine bay photo, of another Sienna with this engine, at least 30. The post right behind the flange is drawn there too and shows in the photo; what it is for is not known. The EGR flange of that drawing is left out, as the photo does not show it. The four lugs for the studs of the flap valve inside the open end are an estimate: the plate’s nuts sit there, but no picture shows the plenum without the plate.')

# gasket under it
holes = CS.batch_boolean([pol2(TOPC(n), TOPR + .0008, 44) for n in TOPY] + [pol2(p, .0056, 28) for p in PLB], m3.OpType.Add)
gs = J.top_edge() - holes
bd = CS.batch_boolean([pol2(TOPC(n), TOPR + .0034, 44) - pol2(TOPC(n), TOPR + .0016, 44) for n in TOPY], m3.OpType.Add) ^ gs
TG = xf((XC, CM, FZ))
L('plenum_gasket', 'Plenum gasket', 'intake_upper', own([((gs - bd).extrude(GT * .6).translate([0, 0, FZ + GT * .2]).simplify(5e-5), 'steel'), (bd.extrude(GT).translate([0, 0, FZ]), 'rubber')], TG), [TG], out=(0, 0, .035), src='der', fn='Seals the six round openings between plenum and lower manifold. Always fitted new.',
  note='Six round holes in a zigzag row, scaled from RM915E 14-203; its look follows RM915E 14-154. Thickness by eye.')
pb = screwbolt(.010, .0290, threaded=.0230, head='stud', n=20) + (turn([(0, 0), (.0086, 0), (.0088, .0004), (.0088, .0016), (.0082, .0024), (.0080, .0092), (.0074, .0098), (0, .0098)], n=48) - cyl((0, 0, .0030), (0, 0, .02), .008 / math.sqrt(3), n=6) - turn([(0, .0094), (.0046, .0094), (.0051, .0100), (0, .0100)], n=24))
L('plenum_bolt', 'Plenum bolt', 'intake_upper', [(pb, 'dark_steel')], [xf((*PLB[i], SEAT)) for i in (1, 2)], out=(0, 0, .245), thread=(.010, .00125, .0150), fits='intake_manifold', fn='Two of the four fastenings of the plenum.', note='Published: two bolts with an 8 mm hex key, 43 N·m (RM915E 14-144, 14-149). Places scaled from RM915E 14-203. Thread size and length by eye.')
L('plenum_nut', 'Plenum nut', 'intake_upper', [(hexnut(.010, af=.014, h=.0090, n=22), 'dark_steel')], [xf((*PLB[i], SEAT)) for i in (0, 3)], out=(0, 0, .245), thread=(.010, .00125, .0090), fn='The other two fastenings are nuts on studs in the lower manifold.', note='Published: two nuts, 43 N·m (RM915E 14-149). Size by eye.')

# press-in nipples
L('booster_nipple', 'Brake booster nipple', 'intake_upper', [(turn([(.0055, -.0080), (.0072, -.0080), (.0075, -.0074), (.0075, 0), (.0092, .0002), (.0092, .0022), (.0080, .0024), (.0080, .0170), (.0090, .0182), (.0090, .0196), (.0080, .0226), (.0070, .0240), (.0055, .0240)], n=40), 'steel')], [xf((BOO[0] + .0055, *BOO[1:]), XP)], out=UPP + V(.045, 0, 0), fits='plenum', fn='The brake booster draws its vacuum here.', note='By eye.')
L('pcv_nipple', 'Crankcase vent nipple', 'intake_upper', [(turn([(.0050, -.0070), (.0067, -.0070), (.0070, -.0064), (.0070, 0), (.0086, .0002), (.0086, .0020), (.0065, .0022), (.0065, .0140), (.0074, .0150), (.0074, .0162), (.0065, .0186), (.0058, .0198), (.0050, .0198)], n=36), 'steel')], [xf(V(*PCV) + DP * .0040, z=DP)], out=UPP + DP * .040, fits='plenum', fn='Oil mist from the crankcase is drawn in here and burned.', note='By eye.')
L('plenum_nipple', 'Vacuum nipple', 'intake_upper', [(turn([(.0014, -.0060), (.0026, -.0060), (.0028, -.0056), (.0028, 0), (.0040, .0001), (.0040, .0012), (.0026, .0014), (.0026, .0090), (.0032, .0098), (.0032, .0106), (.0026, .0122), (.0020, .0130), (.0014, .0130)], n=28), 'brass')], [xf(SM, XP)], out=UPP + V(.040, 0, 0), fits='plenum vacuum_hose_1', fn='Feeds the vacuum tank.', note='By eye.')

# ---- flap valve (ACIS). In its frame z = 0 is the inner face of the end plate and points out of the plenum, x is up, y rearward ---------------------------------------
GA = .0007
TA = xf((CX, Y1 + GA, CZ), YP)
RA = TA[:3, :3]
PLQ, SQ = ([(z - CZ, x - CX) for x, z in q] for q in (PLC, STU))                  # corners of the plate, and the four nuts
TH, FR, FC = .0095, .0306, -.0465                                                   # plate thickness, flap radius, middle of the flap
SR = .0040
FEET = [(-.0240, -.0445), (-.0040, -.0440)]                                         # where the actuator's bracket is screwed on
ADJ = (.0150, TH + .0045)                                                           # line of the adjusting screw
f = splate(PLQ, 0, TH * .62, 'xy', .0014, .0088)
f = join(f, splate([(-.020, -.034), (.020, -.034), (.026, -.018), (.026, .018), (.020, .034), (-.020, .034), (-.026, .018), (-.026, -.018)], .001, TH, 'xy', .0030, .0040), [scyl((x, y, 0), (x, y, TH), .0084, .0078, e=.0010) for x, y in SQ], k=.004)
f = join(f, scyl((0, 0, 0), (0, 0, TH + .0080), .0105, .0095, e=.0010), scyl((.0150, .0150, 0), (.0150, .0150, TH + .0030), .0060, e=.0008), srod((0, -.030, TH - .0010), (0, .030, TH - .0010), .0022), srod((-.024, 0, TH - .0010), (.024, 0, TH - .0010), .0022), k=.003)
f = join(f, splate([(s * w, z) for s, q in ((1, FRAME), (-1, FRAME[::-1])) for z, w in q if z < .001] + [(-FW, .0010), (FW, .0010)], -FD, FD, 'yz', .0022), k=.003)
f = join(f, scyl((0, 0, -.0905), (0, 0, .004), .0078, e=.0010), k=.004)
f = join(f, [scyl((x, y, .001), (x, y, TH + .0045), .0056, e=.0008) for x, y in FEET], sbox((-.0100, ADJ[0], TH + .0020), (.0100, .0092, .0118), .0010), k=.0025)
fr = cast(f, h=.0014, tol=.00014)
fr = EN.thin(fr, 5200)
fr = fr.trim_by_plane([0, 0, -1], -(TH + .0080)) - (box((0, 0, -.0030), (.2, .2, .0060)) - box((0, 0, 0), (2 * FD, 2 * FW + .0002, .02)))
flat_ = lambda p: xf(p, z=(1, 0, 0), x=(0, 0, 1))                                   # +z up, out of the closed flap's plane
HOLE = lambda r: put(cyl((0, 0, -.02), (0, 0, .02), r, n=80), flat_((0, 0, FC)))
fr -= U(HOLE(FR + .0004), cyl((0, 0, -.0850), (0, 0, .03), SR + .00006, n=32), turn([(0, TH + .0030), (.0068, TH + .0030), (.0068, TH + .0076), (.0073, TH + .0082), (0, TH + .0082)], n=32), [cyl((x, y, -.001), (x, y, .02), .0034, n=24) for x, y in SQ], [cyl((x, y, TH - .0004), (x, y, .03), .0078, n=24) for x, y in SQ],
        [cyl((x, y, TH + .0040), (x, y, .03), .0064, n=20) for x, y in FEET], [stepped(xf((x, y, TH + .0040)), .005, .0085, TA) for x, y in FEET], stepped(xf((.0200, *ADJ), z=(1, 0, 0), x=(0, 0, 1)), .0035, .0400, TA, n=20, p=.0006))
b1, r1 = split(fr, U([HOLE(FR + .0008), box((0, 0, -.0005), (.12, .14, .0010))], [cyl((x, y, TH - .0008), (x, y, TH + .001), .0076, n=24) for x, y in SQ], [cyl((x, y, TH + .0036), (x, y, TH + .005), .0054, n=20) for x, y in FEET]))
OUTA = lambda y, *q: V(*(q or (0, 0, 0))) + V(0, y, 0)
SLIDE = [V(0, .115, 0)]
L('acis_frame', 'Flap valve frame', 'intake_upper', [(r1.simplify(4e-5), 'alu_rough'), (b1.simplify(4e-5), 'machined')], [TA], out=OUTA(.130), via=SLIDE, fits='acis_seal acis_adjuster', book='acis_valve',
  fn='Slides into a slot in the wall between the two chambers. Its hole joins them when the flap is open, and its plate closes the end of the plenum.', note='Frame with a round flap, cover plate with four fastenings, bosses and an adjusting screw follow Toyota’s drawings (NCF209E EG-63, RM915E 13-4), and so do the proportions of frame and plate and the places of the four nuts. Sizes in millimeters, the small bosses and the two screws of the bracket by eye.')
gk = off(outline(PLQ), .0088) - (off(outline([(a * (HH - RC), b * (HW - RC)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), RC - WT + .0004) - CS.batch_boolean([CS.batch_hull([CS.circle(.0074, 32).translate(list(q)), CS.square([.0010, .0148], True).translate([q[0] + math.copysign(.0125, q[0]), q[1]])]) for q in SQ], m3.OpType.Add)) - CS.batch_boolean([CS.circle(.0034, 24).translate(list(q)) for q in SQ], m3.OpType.Add)
L('acis_gasket', 'Flap valve gasket', 'intake_upper', [(gk.extrude(GA).translate([0, 0, -GA]), 'gasket')], [TA], out=OUTA(.018), fits='plenum acis_frame', fn='Seals the flap valve against the plenum. Always fitted new.', note='Thin frame, as RM915E 13-4 shows. Size by eye.')
OPEN = math.radians(90)                                                             # at rest the flap stands open
RO = np.array([[math.cos(OPEN), -math.sin(OPEN), 0], [math.sin(OPEN), math.cos(OPEN), 0], [0, 0, 1]])
TS = TA @ xf((0, 0, 0), RO)                                                         # turns with the shaft: x square to the flap
LZ = TH + .0084                                                                     # underside of the lever
SF = U([box((s * .0052, 0, LZ + .0050), (.0044, .0100, .0100)) for s in (-1, 1)])   # two flats where the lever sits
sh = turn([(0, -.0846), (.0034, -.0846), (SR, -.0840), (SR, LZ + .0022), (.0036, LZ + .0026), (0, LZ + .0026)], n=32) - box((.0050, 0, FC), (.0100, .0100, 2 * FR + .0010)) - SF
sh -= U([stepped(flat_((0, 0, FC + s * .0165)), .003, .0060, TS, p=.0005) for s in (-1, 1)])      # threaded right through
L('acis_shaft', 'Flap shaft', 'intake_upper', [(sh, 'steel')], [TS], out=OUTA(.262), via=SLIDE, fits='acis_flap_screw', book='acis_valve', fn='Turns in the frame. The flap is screwed to its flat side.', note='By eye.')
fl = put(turn([(0, 0), (FR - .0003, 0), (FR, .0003), (FR, .0013), (FR - .0003, .0016), (0, .0016)], n=80), flat_((0, 0, FC))) - U([cyl((-.006, 0, FC + s * .0165), (.006, 0, FC + s * .0165), .0017, n=16) + turn([(0, .0011), (.0017, .0011), (.0021, .0017), (0, .0017)], (0, 0, FC + s * .0165), (1, 0, 0), 16) for s in (-1, 1)])
NF = RA @ RO @ V(1, 0, 0)                                                           # square to the open flap, away from the shaft
L('acis_flap', 'Flap', 'intake_upper', [(fl, 'brass')], [TS], out=OUTA(.130) + V(0, 0, .055), via=SLIDE, book='acis_valve', fn='Closed, it makes the air path long for pull at low speed. Open, the path is short for high speed.', note='A round flap held by two screws: NCF209E EG-63. Size by eye.')
L('acis_flap_screw', 'Flap screw', 'intake_upper', [(screwbolt(.003, .0052, pitch=.0005, threaded=.0046, head='pan', h=.0018, n=14), 'steel')], [TS @ flat_((.0016, 0, FC + s * .0165)) for s in (-1, 1)], out=OUTA(.130) + V(0, 0, .055) + NF * .020, via=SLIDE, thread=(.003, .0005, .0032), book='acis_valve', fn='Holds the flap on its shaft.', note='By eye.')
sl = turn([(SR + .00006, TH + .0032), (.0067, TH + .0032), (.00685, TH + .0036), (.00685, TH + .0070), (.0050, TH + .0072), (.0046, TH + .0064), (SR + .00006, TH + .0056)], n=36)                                   # pressed into its bore
L('acis_seal', 'Shaft seal', 'intake_upper', [(sl, 'rubber')], [TA], out=OUTA(.152), via=SLIDE, book='acis_valve', fn='Keeps outside air from leaking in along the shaft.', note='By eye.')
LV, ZR = .0125, .0260                                                               # length of the lever, plane the rod moves in
PIN = V(LV * math.cos(math.radians(45)), LV * math.sin(math.radians(45)), 0)
z_ = lambda a: V(0, 0, a)
lv = M.batch_hull([cyl(z_(LZ), z_(LZ + .0020), .0072, n=32), cyl(PIN + z_(LZ), PIN + z_(LZ + .0020), .0045, n=24)]) - (cyl((0, 0, 0), (0, 0, .04), .0041, n=28) - put(SF, xf((0, 0, 0), RO)))
lv += turn([(0, LZ), (.0030, LZ), (.0030, LZ + .0026), (.0020, LZ + .0034), (.0020, ZR - .0028), (.0029, ZR - .0016), (.0031, ZR), (.0029, ZR + .0014), (.0018, ZR + .0027), (0, ZR + .0031)], PIN, n=28)
L('acis_lever', 'Flap lever', 'intake_upper', [(lv, 'steel')], [TA], out=OUTA(.290), via=SLIDE, book='acis_valve', fn='Riveted on the shaft. The actuator’s rod snaps on its ball.', note='By eye.')
aj = U(thread(.0035, .0006, -.0165, 0, 18), hexnut(.0035, pitch=.0006, af=.0055, h=.0024, flange=False, n=12).translate([0, 0, -.0050]), turn([(0, -.0010), (.00175, -.0010), (.00175, 0), (0, 0)], n=14), cyl((0, 0, 0), (0, 0, .0030), .0055 / math.sqrt(3), n=6))
L('acis_adjuster', 'Adjusting screw', 'intake_upper', [(aj, 'steel')], [TA @ xf((.0002, *ADJ), z=(1, 0, 0), x=(0, 0, 1))], out=OUTA(.130) + V(0, 0, .055), via=SLIDE, thread=(.0035, .0006, .012), book='acis_valve', fn='Sets where the flap stops. Set at the factory.', note='Toyota draws it on the plate (NCF209E EG-63) and says not to touch it (RM915E 13-4). Size by eye.')
st = lambda d, a, b, n=20: U(thread(d, PITCH[round(d * 1000)], -a, -.0010, n), turn([(0, -.0015), (d * .395, -.0015), (d * .395, -.0003), (d / 2, .0004), (d / 2, .0030), (d * .42, .0040), (0, .0040)], n=n), thread(d, PITCH[round(d * 1000)], .0030, b, n))
L('acis_stud', 'Flap valve stud', 'intake_upper', [(st(.006, .0130, .0180), 'steel')], [xf((x, Y1, z), YP) for x, z in STU], out=UPP + V(0, .035, 0), thread=(.006, .001, .013), fits='plenum', fn='Stays in the plenum.', note='The four stand 59 mm apart along the plate and 43 mm across it, scaled from three of Toyota’s pictures (RM915E 13-2, 13-4; NCF209E EG-63), which give 53 to 62 and 41 to 46. Size by eye.')
L('acis_nut', 'Flap valve nut', 'intake_upper', [(hexnut(.006, af=.010, h=.0060, n=18), 'dark_steel')], [TA @ xf((x, y, TH - .0004)) for x, y in SQ], out=OUTA(.050), thread=(.006, .001, .0060), fn='Four nuts hold the flap valve.', note='Published: four nuts, 15 N·m (RM915E 13-4). Size by eye.')

# actuator: a vacuum can that pulls the lever through a rod
RL = .0625                                                                          # length of the rod, ball to can
DR = V(-.191, -.982, 0) / math.hypot(.191, .982)
wide = lambda q: [(x * 1.104 if x > .0100 else x, z) for x, z in q]                 # rim 53 mm across, .87 of the flap (RM915E 13-4)
TC = TA @ xf(PIN + z_(ZR) + DR * RL, z=DR, x=(0, 0, 1))                          # z = 0 on the outside of the can's bracket, z toward the nipple
DV_ = RA @ DR
OUTC = lambda k, y=.062: V(0, y, 0) + DV_ * k
edge_ = box((-.0150, 0, -.0011), (.0022, .0260, .0022))
wallp = M.batch_hull([edge_, box((-.0040, 0, -.0011), (.0060, .0300, .0022)), cyl((0, 0, -.0022), (0, 0, 0), .0165, n=40)])
t0 = inv(TC) @ TA
foot = put(M.batch_hull([cyl((x, y, TH + .0040), (x, y, TH + .0062), .0056, n=28) for x, y in FEET] + [box((-.0100, -.0505, TH + .0051), (.0220, .0026, .0022))]), t0)
web = M.batch_hull([put(box((-.0100, -.0505, TH + .0051), (.0220, .0026, .0022)), t0), edge_])
low_ = turn(wide([(.0042, -.0002), (.0150, -.0002), (.0190, .0026), (.0202, .0100), (.0212, .0112), (.0236, .0116), (.0240, .0122), (.0240, .0138), (.0234, .0144), (.0222, .0144), (.0222, .0128), (.0206, .0124), (.0194, .0112), (.0182, .0034), (.0147, .0008), (.0042, .0008)]), n=64)
can = U(wallp, foot, web, low_) - U([put(cyl((x, y, 0), (x, y, TH + .00401), .0068, n=28), t0) for x, y in FEET], cyl((0, 0, -.01), (0, 0, .002), .0042, n=28), [put(cyl((x, y, 0), (x, y, .03), .0028, n=20), t0) for x, y in FEET])
L('acis_actuator', 'Actuator can and bracket', 'intake_upper', [(can, 'steel')], [TC], out=OUTC(.030), via=[V(0, .050, 0)], fits='acis_can_cap acis_diaphragm', fn='Front half of the vacuum can, with the bracket that holds it on the flap valve.', note='A saucer-shaped can on a bracket, with a rod to the lever, follows Toyota’s drawing (NCF209E EG-63, RM915E 14-154). It is crimped shut and opened here to show the inside. Sizes by eye.')
L('acis_actuator_screw', 'Actuator screw', 'intake_upper', [(screwbolt(.005, .0100, threaded=.0088, h=.0040, n=16), 'steel')], [TA @ xf((x, y, TH + .0062)) for x, y in FEET], out=OUTA(.170), thread=(.005, .0008, .0078), book='acis_actuator', fn='Holds the bracket.', note='By eye.')
di = turn(wide([(.0030, .0034), (.0110, .0034), (.0150, .0050), (.0168, .0062), (.0178, .0100), (.0186, .0116), (.0194, .0122), (.0221, .0129), (.0221, .0140), (.0190, .0132), (.0178, .0124), (.0168, .0104), (.0160, .0070), (.0144, .0060), (.0108, .0044), (.0030, .0044)]), n=64)
L('acis_diaphragm', 'Diaphragm', 'intake_upper', [(di, 'rubber')], [TC], out=OUTC(.128), via=[V(0, .050, 0)], fits='acis_can_cap', book='acis_actuator', fn='Rubber wall across the can. Vacuum on one side pulls it, and the rod with it.', note='By eye. Toyota’s test: 26.7 kPa of vacuum must move the rod, and it must stay for a minute (RM915E 13-2).')
ey = put(turn([(.0033, -.0022), (.0052, -.0022), (.0056, -.0016), (.0056, .0016), (.0052, .0022), (.0033, .0022)], n=32), xf((0, 0, -RL), z=(1, 0, 0), x=(0, 0, 1)))
rd = U(cyl((0, 0, -RL + .0049), (0, 0, .0038), .0020, n=20), turn([(0, .0014), (.0095, .0014), (.0100, .0018), (.0100, .0032), (0, .0032)], n=40), turn([(0, .0030), (.0028, .0030), (.0028, .0046), (.0072, .0046), (.0078, .0052), (.0078, .0070), (.0070, .0070), (.0070, .0058), (.0036, .0058), (.0034, .0066), (0, .0068)], n=40))
L('acis_rod', 'Actuator rod', 'intake_upper', [(rd, 'steel'), (U(ey, cyl((0, 0, -RL + .0047), (0, 0, -RL + .0105), .0034, n=20)) - cyl((0, 0, -RL + .0065), (0, 0, -RL + .0115), .0020, n=20), 'black')], [TC], out=OUTC(.112), via=[V(0, .050, 0)], fits='acis_lever acis_diaphragm', book='acis_actuator', fn='Snapped on the lever’s ball at one end, riveted to the diaphragm at the other.', note='By eye.')
def cone_spring(ra, rb, w, z0, z1, turns, n=8, seg=20):
    """Spring from radius ra at z0 to rb at z1. Pressed together, its turns lie inside one another."""
    t = np.linspace(0, 1, int(turns * seg) + 1)
    e = 1 / turns                                                                   # the first and the last turn lie flat
    k = np.clip((t - e) / (1 - 2 * e), 0, 1)
    k = k * k * (3 - 2 * k) * .35 + k * .65
    rr_, a = ra + (rb - ra) * t, 2 * np.pi * turns * t
    return pipe(np.column_stack([rr_ * np.cos(a), rr_ * np.sin(a), z0 + w + (z1 - z0 - 2 * w) * k]), w, n, smooth=False)


L('acis_spring', 'Actuator spring', 'intake_upper', [(cone_spring(.0062, .0117, .0004, .0058, .0272, 4.5), 'steel')], [TC], out=OUTC(.146), via=[V(0, .050, 0)], fits='acis_rod', book='acis_actuator', fn='Pushes the rod back when the vacuum is let off, which opens the flap.', note='A guess: the can is crimped shut and no page shows the inside. Drawn as a cone, so its turns sink into one another and the flap can shut all the way.')
cp = turn(wide([(.0222, .0132), (.0222, .0142), (.0206, .0146), (.0198, .0156), (.0186, .0240), (.0160, .0262), (.0130, .0268), (.0120, .0282), (.0050, .0286), (.0036, .0294), (.0030, .0310), (.0030, .0410), (.0036, .0418), (.0036, .0426), (.0030, .0444), (.0024, .0450), (.0016, .0450), (.0016, .0276), (.0110, .0272), (.0120, .0258), (.0154, .0252), (.0176, .0234), (.0188, .0152), (.0198, .0138), (.0206, .0132)]), n=64)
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
L('vacuum_screw', 'Screw for valve and tank', 'intake_upper', [(screwbolt(.006, .0086, threaded=.0072, h=.0046, n=16), 'steel')], [T @ xf((0, 0, .0030)) for T in (TK, TV)], out=[V(.100, 0, 0), V(.095, 0, 0)], thread=(.006, .001, .0054), book='acis_vsv', fn='Holds the vacuum tank and the solenoid valve.', note='By eye.')
at = lambda T, p: (T @ [*p, 1])[:3]
A1, A2 = [at(TK, V(*p) - V(0, .0030, 0)) for p in TN]
S2, S3 = at(TV, (-.0318, .0126, .0110)), at(TV, (-.0318, -.0126, .0110))
EY = lambda a: V(0, a, 0)
S1 = V(*SM) + V(.0022, 0, 0)
NC = at(TC, (0, 0, .0325))
HR = .0052
paths = {1: ('plenum to tank', [S1, S1 + V(.010, 0, 0), S1 + V(.0190, -.0030, -.0060), A1 + EY(.012), A1]),
         2: ('tank to solenoid valve', [A2, A2 + EY(.013), S2 - EY(.013), S2]),
         3: ('solenoid valve to actuator', [S3, S3 + EY(.013), *[V(x, y, CZ + z) for x, y, z in ((.1500, .2000, -.0180), (.1430, .2240, .0050), (.1430, .2520, .0090), (.1530, .2960, 0), (.1470, .3260, .0240), (.1150, .3480, .0400), (.0600, .3520, .0410), (.0050, .3480, .0320), (-.0270, .3370, .0160))], NC + DV_ * .0280 + V(0, .004, .006), NC + DV_ * .0140, NC])}
for k, (nm, p) in paths.items():
    p = np.array([np.asarray(q, float) for q in p])
    TH_ = xf(p[len(p) // 2])
    L(f'vacuum_hose_{k}', f'Vacuum hose, {nm}', 'intake_upper', [(put(pipe(p, HR, 16, 4) - pipe(np.vstack([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]), .0027, 10, 4), inv(TH_)), 'rubber')], [TH_], out={1: V(.110, 0, .020), 2: V(.110, 0, -.030), 3: V(.040, .110, .060)}[k], flex='plenum acis_vsv vacuum_tank acis_can_cap acis_actuator acis_frame vacuum_hose_1 vacuum_hose_2 plenum_nipple booster_nipple vacuum_screw', book='vacuum_tank', fn='Small rubber hose for vacuum.', note='Its two ends follow Toyota’s hose diagram; its path is by eye.')

# ---- stay --------------------------------------------------------------------------------------------------------
FOOT_, NF_ = V(*J.STAYT['p']), V(*J.STAYT['z'])                                    # where its lower end sits on the exhaust side of the rear head, and which way that seat faces
UA = V(.5, 0, math.sqrt(3) / 2)                                                     # up along the bores of the rear bank
st_ = lambda s, t: V(XC, 0, float(EN.ZC)) + UA * s + NF_ * t                        # s up the bore from the crank, t out toward the exhaust
FS, FT = float((FOOT_ - V(XC, 0, float(EN.ZC))) @ UA), float((FOOT_ - V(XC, 0, float(EN.ZC))) @ NF_)
bow = lambda h, d, up=0: [st_(FS + up - d, FT + h), st_(FS + up * .3 + .0170, FT + h), st_(FS + .0480, FT + .0110 + h), st_(FS + .0780, FT + .0040 + h)]      # flat on the head, then out round the edge of the valve cover, as in Toyota's section of the 3.3 liter engine (DR012N EG-2)
LINE = bent([*bow(.0015, .0100), V(STAY[0] + .0015, 0, STAY[2] - .0150), V(STAY[0] + .0015, 0, STAY[2])], [.018, .030, .030, .022])
sy_ = lambda z: STAY[1] + (FOOT_[1] - STAY[1]) * (STAY[2] - z) / (STAY[2] - FOOT_[2])
rod_ = lambda p, w=.0190: cyl(V(p[0], sy_(p[2]) - w / 2, p[2]), V(p[0], sy_(p[2]) + w / 2, p[2]), .0015, n=12)
eye_ = lambda p, n: cyl(p, p + n * .0030, .0100, n=36)
X1 = V(1, 0, 0)
sy = U(M.batch_hull([eye_(STAY, X1), rod_(LINE[-2])]), M.batch_hull([eye_(FOOT_, NF_), rod_(bow(.0015, .0100)[1])]), [M.batch_hull([rod_(p), rod_(q)]) for p, q in zip(LINE[1:-2], LINE[2:-1])])
mid_ = [(p, q) for p, q in zip(LINE, LINE[1:]) if np.linalg.norm(q - p) > .012][-2 if len(LINE) > 8 else -1]
nr = np.cross(mid_[1] - mid_[0], [0, 1, 0]); nr = nr / np.linalg.norm(nr); nr = nr * (1 if nr[0] > 0 else -1)
rib_ = [mid_[0] * (1 - k) + mid_[1] * k + nr * .0014 for k in (.12, .88)]
sy += M.batch_hull([cyl(V(p[0], sy_(p[2]) - .0030, p[2]), V(p[0], sy_(p[2]) + .0030, p[2]), .0013, n=10) for p in rib_])      # pressed rib
sy -= U([cyl(p - n * .01, p + n * .01, .0045, n=28) for p, n in ((STAY, X1), (FOOT_, NF_))])
TY2 = xf(STAY, XP)
L('stay_1', 'Plenum stay', 'intake_upper', own([(sy.simplify(1e-5), 'steel')], TY2), [TY2], out=V(.045, 0, 0), fn='Props the plenum on the rear cylinder head, so it does not shake.', note='Bent strip with one hole at each end (RM915E 14-154). It runs from the plenum’s transmission end down and toward the timing belt, and both bolts go in from behind (RM915E 14-149). That it lies flat on the head just above the exhaust flange, bows out round the valve cover and then turns in to the plenum is from the section on DR012N EG-2 (3.3 liter engine); our plenum sits lower than the one drawn there, so the upper half is shorter. Sizes by eye.')
L('stay_bolt', 'Stay bolt', 'intake_upper', [(screwbolt(.008, .0140, threaded=.0125, n=18), 'dark_steel')], [xf(STAY + V(.0030, 0, 0), XP), xf(FOOT_ + NF_ * .0030, z=NF_, x=UA)], out=[V(.075, 0, 0), V(.045, 0, 0) + NF_ * .030], via=[[V(.030, 0, 0), NF_ * .030]], thread=(.008, .00125, .0110), fn='One at each end of the stay.', note='Published: two bolts, 20 N·m (RM915E 14-149). Size by eye.')

# ---- lifting hook No. 1: a folded strip between the rear head and the plenum -----------------------------------------------
LOW = V(FOOT_[0] + .0045, .2390, FOOT_[2] + .0078)                                  # M10 hole in the rear head, beside the one of the stay and 9 mm higher up: read from the picture of the rear head on RM915E 14-166, good to about 5 mm
HT, HWD = .0035, .0300                                                              # sheet, width
HL = [*bow(HT / 2, .0103, .0090), V(HANG[0] + HT / 2, 0, HANG[2] - .0140), V(HANG[0] + HT / 2, 0, HANG[2] + .0130), V(HANG[0] + .0078, 0, CZ + .0130), V(HANG[0] + .0168, 0, CZ + .0260), V(HANG[0] + .0278, 0, CZ + .0290), V(HANG[0] + .0358, 0, CZ + .0220)]
HP = np.array([(p[0], p[2]) for p in bent(HL[:6], [.018, .030, .030, .022], 20)] + [(p[0], p[2]) for p in HL[6:]])      # middle of the sheet, x and z
hy_ = lambda z: LOW[1] + (HANG[1] - LOW[1]) * min(max((z - LOW[2]) / (HANG[2] - LOW[2]), 0), 1)
ln = lambda p, w: cyl((p[0], hy_(p[1]) - w / 2, p[1]), (p[0], hy_(p[1]) + w / 2, p[1]), HT / 2, n=12)
NB = len(HP) - 5                                                                    # the last five points make the narrow top
WID = [HWD] * NB + [.0270, .0230, .0210, .0200, .0190]
hk = U([M.batch_hull([ln(p, w), ln(q, v)]) for p, q, w, v in zip(HP, HP[1:], WID, WID[1:])])
def edge_way(k):
    """Square to the sheet at point k of the path, away from the engine."""
    d = HP[min(k + 1, len(HP) - 1)] - HP[max(k - 1, 0)]
    return np.array([d[1], -d[0]]) / np.linalg.norm(d)


fold = lambda k, s, h: [ball((HP[k][0] + edge_way(k)[0] * e, hy_(HP[k][1]) + s * (HWD / 2 - HT / 2), HP[k][1] + edge_way(k)[1] * e), HT / 2, 10) for e in (0, h)]
rise = [.0005, *[.0080] * (NB - 3), .0030, .0005]                                   # how far the edges are folded out
hk += U([M.batch_hull(fold(k, s, rise[k]) + fold(k + 1, s, rise[k + 1])) for s in (-1, 1) for k in range(NB - 1)])
at_z = lambda z: float(np.interp(z, HP[:NB, 1], HP[:NB, 0])) - HT / 2
for z, x in ((CZ - .0320, HANG[0]), (.7900, at_z(.7900))):                                     # two small ears for pipes
    y = hy_(z) - HWD / 2
    ear = M.batch_hull([cyl((x, y - .0090, z), (x + .0025, y - .0090, z), .0062, n=24), box((x + .00125, y + .0010, z), (.0025, .0020, .0130))])
    hk += ear - cyl((x - .01, y - .0090, z), (x + .01, y - .0090, z), .0033, n=20)
hk -= U([cyl(p - n * .01, p + n * .01, .0055, n=28) + cyl(p + n * HT, p + n * .02, .0113, n=32) for p, n in ((LOW, NF_), (HANG, X1))])
hk -= put(box((-.0165, 0, 0), (.0400, .0600, .0400)) - cyl((.0035, 0, -.03), (.0035, 0, .03), HWD / 2, n=72), xf(LOW, z=NF_, x=UA))      # the lower end is round, so it stays clear of the edge of the exhaust manifold
TH1 = xf(HANG, XP)
L('hanger_1', 'Lifting hook No. 1', 'intake_upper', own([(hk.simplify(1e-5), 'dark_steel')], TH1), [TH1], out=V(.060, 0, 0), book='block/hanger_1', fn='The hoist hooks in at its top to lift the engine out. In the van it also props the plenum.', note='A folded strip with a curled top, two small ears and one bolt at each end (RM915E 14-154). Its place at the timing end behind the engine, and both bolts going in from behind, are from RM915E 14-149. The lower bolt hole stands where RM915E 14-166 shows it, measured from that slanted view, good to 5 mm; how the strip bends from there to the upper bolt is by eye. How far it bows out, its size and the round lower end, which keeps it off the exhaust manifold, are by eye.')
L('hanger_1_bolt', 'Lifting hook bolt', 'intake_upper', [(screwbolt(.010, .0205, threaded=.0180, n=16), 'dark_steel')], [xf(LOW + NF_ * HT, z=NF_, x=UA), xf(HANG + V(HT, 0, 0), XP)], out=[V(.060, 0, 0) + NF_ * .040, V(.100, 0, 0)], via=[[NF_ * .040, V(.040, 0, 0)]], thread=(.010, .00125, .0165), book='block/hanger_1_bolt', fn='One in the rear head, one in the plenum.', note='Published: two bolts, 39 N·m (RM915E 14-149, 14-154). M10 is worked out from the torque; length by eye.')

# ---- engine cover --------------------------------------------------------------------------------------------------
# Its shape is read from the engine bay photo. Its place comes from the oil filler: Toyota's pictures give that, and in the photo the cap fills its hole. The cover's own frame: x to the rear along the lid, y along the engine, z out of the lid, origin at the lid's front top edge.
TE = xf((-.2600, .0570, .9000))
SLOPE = math.radians(22.0)                                                          # 6 degrees up to the rear in the van; the engine leans back 15.8 degrees there and stands upright here. With the camera tied to the cap and to three nuts of the front manifold (their places from RM915E 14-162) the photo gives 21 to 26 and the size of the cover within 3 percent. More than 22 would press the front lip against the valve cover
CAPX = V(.0437, -.0680, -.0275)                                                     # middle of the hole for the filler cap, on top of the lid
CAPUP = .0185                                                                       # and its height above the seat of the filler neck: the rim of the hole stands 9 mm above the cap's plate, and the grip 2 mm above the rim. The photo gives 6 to 9
turn_ = rot('y', -math.degrees(SLOPE))
LID = (NK @ [0, 0, CAPUP, 1])[:3] - turn_ @ CAPX
topc = xf(LID, turn_)
CAPD = turn_.T @ NK[:3, 2]                                                          # way of the cap's axis, seen from the lid
GZ = PTOP + .0300                                                                   # height of the ball that holds each back corner
WALL = .0026
EC = lambda pts, r=.004, n=None: max(outline(pts, r).to_polygons(), key=len)        # an outline with round corners
RISE = [(-.0230, -.0300), (-.0230, -.0355), (-.0240, -.0620), (-.0415, -.0813), (-.0415, -.1500), (.2520, -.1500)]      # front below the stairs, upright, then a sloping ledge for the fasteners and an upright lip, which passes 3 mm in front of the bolts of the valve cover
deck = meet(splate([(.2520, -.0010), (.0050, -.0010), (.0045, -.0095), (-.0067, -.0095), (-.0067, -.0208), (-.0152, -.0208), (-.0152, -.0300), *RISE], -.2000, .4000, 'xz', .001),
            splate([(-.0105, -.0010), (.2590, -.0010), (.2720, -.0360), (.2856, -.0620), (.2866, -.1500), (-.1413, -.1500), (-.1390, -.0620), (-.1385, -.0360), (-.0182, -.0360)], -.1000, .2520, 'yz', .002), k=.004)      # the lid with three stairs in front of it
low_ = meet(splate([(.2520, -.0013), (-.0205, -.0357), (-.0205, -.1500), (.2520, -.1500)], -.2000, .4000, 'xz', .001), splate(EC([(-.0800, -.1405), (.1980, -.1550), (.2367, -.0412), (.2520, -.0080), (.2520, .0600), (-.0800, .0600)], .010), -.2000, .0500, 'xy', .002), k=.004)      # beside it the lower part, which falls toward the front
full_ = join(deck, low_, k=.003)
RING = [scyl(CAPX - CAPD * .0060, CAPX + CAPD * .0014, .0332, .0325, e=.0012)]
skin_ = cut(join(full_, *RING, k=.003), join(grow(full_, -WALL), k=0), k=.0012)
lid = cast(skin_, h=.0018, tol=.00015)
keep = ext([(-.0800, -.1030), (-.0240, -.1030), (.0350, -.0290), (.3000, -.0290), (.3000, .0500), (-.0800, .0500)], -.3000, .4000, 'xz')      # how far down the edges reach: free of the runners behind
keep -= ext(EC([(-.0350, -.1200), (-.0350, -.0790), (.0360, -.0480), (.0360, -.0140), (.0800, -.0140), (.0800, -.1200)], .0060), .2300, .3200, 'xz')      # the wall at the timing end stops above the corner screw of the valve cover and leaves an arch for the plug of the coil there
lid = EN.thin(lid ^ keep, 9000)
fall = math.degrees(math.atan2(.0347, .2752))
low_f = xf((-.0232, 0, -.0360), rot('y', -fall))                                    # on top of the lower part: x up the slope
lid += put(U([rbox((.1130, y, .0004), (.1900, .0036, .0040), .0017, 6) for y in np.linspace(-.0400, -.1210, 8)]), low_f) ^ ext(EC([(-.0100, -.1340), (.1870, -.1460), (.2230, -.0420), (.2230, -.0300), (-.0100, -.0300)], .003), -.1, .1, 'xy') - cyl(CAPX - CAPD * .1, CAPX + CAPD * .1, .0364, n=64)
lid += U([rbox((x + .0030, .1270 + dy, z - .0021), (.0080, .2720 + 2 * dy, .0042), .0018, 6) for x, z, dy in ((-.0050, -.0085, 0), (-.0135, -.0198, .0025), (-.0215, -.0290, .0050))])      # rounded noses of the stairs
lid -= cyl(CAPX - CAPD * .1, CAPX + CAPD * .1, .0302, n=96)
LEDGE = V(RISE[3][1] - RISE[2][1], 0, RISE[2][0] - RISE[3][0]) / math.dist(RISE[2], RISE[3])      # way out of the ledge
hx = lambda y: V((RISE[2][0] + RISE[3][0]) / 2, y, (RISE[2][1] + RISE[3][1]) / 2) - LEDGE * .0003      # a flat spot .3 mm deep, on which the head of a fastener lies
fronts = (.2144, .0727, -.1278)
lid -= U([cyl(hx(y) - LEDGE * .02, hx(y) + LEDGE * .02, .0034, n=28) + cyl(hx(y), hx(y) + LEDGE * .02, .0084, n=40) for y in fronts])
panel_ = off(outline([(.0098, .2510), (.0085, -.0022), (.2395, -.0050), (.2440, .2520)], .0050), 0)
lid -= ext(panel_, -.0022, .02, 'xy')
silver = splate(max(panel_.to_polygons(), key=len), -.0022, .0002, 'xy', .0010)
silver = EN.thin(cast(silver, h=.0011, tol=.00008), 1800)
BADGE = (.1700, .1255)
line_ = U([rbox((x, .1230, 0), (.0056, .2360, .0032), .0014, 6) for x in (.2205, .1940, .1680, .1410)])
silver += line_ - ext(off(outline([(BADGE[0] + .0290 * math.sin(t), BADGE[1] - .0400 * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 49)[:-1]]), 0), -.1, .1, 'xy') - box((0, 0, -.0522), (2, 2, .1))
silver -= U([ext(outline(q, .0015), -.0014, .01, 'xy') for q in ([(.1170, .2400), (.1160, .1722), (.0972, .1789), (.0982, .2430)], [(.1158, .1620), (.1146, .0836), (.0960, .0940), (.0971, .1697)], [(.1144, .0723), (.1133, .0030), (.0948, .0090), (.0958, .0801)])])      # three shallow fields
oval = lambda c, a, b, w: (lambda o: off(o, 0) - off(o, -w))(outline([(c[0] + b * math.sin(t), c[1] - a * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 49)[:-1]]))
badge = (oval(BADGE, .0325, .0225, .0040) + oval((BADGE[0] + .0054, BADGE[1]), .0195, .0103, .0034) + oval((BADGE[0] + .0002, BADGE[1]), .0086, .0198, .0032)).extrude(.0016).translate((0, 0, -.0001))


def word(s, w, c):
    """Lettering read from the front of the van: text runs toward the driver side, its top points at the windshield."""
    cs = off(text2d(s), .034)
    x0, y0, x1, y1 = cs.bounds()
    k = w / (x1 - x0)
    m = cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k, k)).extrude(.0010)
    return m.transform(np.array([[0, 1, 0, c[0]], [-1, 0, 0, c[1]], [0, 0, 1, -.0001]], float))


marks = [(silver, 'cover_silver'), (badge, 'chrome'), (word('V6 3000  FOUR CAM 24', .2364, (.0700, .1260)), 'white'), (word('VVT-i', .0781, (.0345, .1254)), 'orange')]
lid = put(lid, topc)
UPL = topc[:3, :3].T @ V(0, 0, 1)                                                   # straight up, seen in the cover's frame
seats_ = [(inv(topc) @ [*p, GZ, 1])[:3] for p in POST]                              # the balls, seen the same way
tops_ = [q + UPL * (.0138 / UPL[2]) for q in seats_]                                # middle of the roof of each cup
cups = U([turn([(.0092, GZ - .0085), (.0112, GZ - .0085), (.0118, GZ - .0070), (.0118, GZ + .0300), (.0092, GZ + .0300)], (*p, 0), n=40) for p in POST])
under = put(U([box((q[0], q[1], q[2] - .05), (.1, .1, .1)) for q in tops_]), topc)
roofs = put(U([cyl(q - V(0, 0, .0012), q + V(0, 0, .0012), .0124, n=40) for q in tops_]), topc)
webs = put(U([box((q[0] - .0110, q[1] + s * .0100, q[2] / 2 - .0010), (.0300, .0022, -q[2] + .0010)) for q in tops_ for s in (-1, 1)]) ^ box((.12, 0, 0), (.2632, 2, .2)), topc)
lid = lid - U([cyl((*p, GZ - .1), (*p, GZ + .0130), .0112, n=40) for p in POST]) + (cups ^ under) + roofs + webs
L('engine_cover', 'Engine cover', 'intake_upper', own([(lid, 'plastic')] + [(put(m, topc), t) for m, t in marks], TE), [TE], out=(0, 0, .330), src='pho', fits='cover_grommet', fn='Plastic lid over the front bank and the valley. It hides the wiring and quiets the injectors.', note='Outline, stairs, ledge, ribs, badge, lettering and the hole for the oil filler cap are read from the engine bay photo, good to about 5 mm. The cover sits where the oil filler cap fills its hole, as in the photo; the cap’s place comes from Toyota’s pictures (RM915E 14-162, 14-153). Its slope is read from the photo too, good to 3 degrees. How far its edges reach down inside, its walls and the two cups at the back are by eye. No Toyota page on hand shows this cover.')
gm = turn([(.0030, -.0094), (.0062, -.0100), (.0104, -.0100), (.0104, -.0085), (.0091, -.0082), (.0091, .0050), (.0084, .0058), (.0044, .0058), (.0046, .0036), (.0050, 0), (.0044, -.0028), (.0032, -.0044)], n=40)
L('cover_grommet', 'Engine cover grommet', 'intake_upper', [(gm, 'rubber')], [xf((*p, GZ)) for p in POST], out=(0, 0, .265), fits='cover_stud', flex='cover_stud engine_cover', fn='Rubber cup that snaps over a ball and holds the back of the cover without rattling.', note='A guess. Toyota’s page for the 2002 Camry speaks of two hidden clips (RM915E 14-157); how the van’s cover is held at the back is not confirmed.')
bs = U(thread(.006, .001, -.0110, -.0004, 16), turn([(0, -.0010), (.00237, -.0010), (.00237, -.0004), (.0028, 0), (0, 0)], n=16), cyl((0, 0, 0), (0, 0, .0050), .010 / math.sqrt(3), n=6), turn([(0, .0040), (.0048, .0040), (.0030, .0062), *((x, z + GZ - .0300 - PTOP) for x, z in ((.0028, .0262), (.0036, .0270), (.0046, .0288), (.0049, .0302), (.0046, .0322), (.0034, .0342), (.0020, .0350), (0, .0350)))], n=32))
L('cover_stud', 'Engine cover ball stud', 'intake_upper', [(bs, 'steel')], [xf((*p, PTOP)) for p in POST], out=UPP + V(0, 0, .055), thread=(.006, .001, .011), fits='plenum', fn='Screwed into a post of the plenum. The cover snaps on it.', note='The two posts are in Toyota’s drawing of the plenum (NCF209E EG-63). That they carry the cover, and the ball, are a guess.')
RX_ = topc[:3, :3] @ frame(LEDGE)
seat_c = lambda y: (topc @ [*hx(y), 1])[:3]
L('engine_cover_bolt', 'Engine cover fastener', 'intake_upper', [(screwbolt(.006, .0220, threaded=.0130, h=.0055, n=16), 'dark_steel')], [xf(seat_c(y), RX_) for y in fronts], out=RX_[:, 2] * .060, book='engine_cover_nut', fits='engine_cover', fn='Holds the front edge of the cover.',
  note='The three round places along the front edge are in the engine bay photo. What sits in them is a guess: kind, size and count are not confirmed, and no picture shows what they screw into, so that is left out. On the 2002 Camry Toyota uses two cap nuts instead (5 mm hex key, 7.9 N·m) and two clips (RM915E 14-157).')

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


for i_, b_ in dict(engine_cover='engine_cover', plenum='plenum', plenum_gasket='plenum_gasket', plenum_bolt='plenum_bolt', plenum_nut='plenum_nut', acis_gasket='acis_gasket', acis_nut='acis_nut', acis_vsv='acis_vsv', acis_actuator='acis_actuator', vacuum_tank='vacuum_tank', stay_1='stay_1', stay_bolt='stay_bolt').items():
    PIECE[i_]['book'] = PIECE[i_]['book'] or b_
for p_ in PIECE.values():                                                           # the same piece under its name in data/engine/intake_upper.json
    if p_['asm'] == 'intake_upper' and p_['book'] and '/' not in p_['book']:
        p_['book'] = 'intake_upper/' + p_['book']

# Every screw and nut is turned about its own axis until its thread runs in step with its hole or stud.
mesh_up(__name__)


def moves(say=print):
    """Shut the flap, and follow the air. Returns what does not work."""
    bad = []
    turning = {i: stands(i)[0] for i in ('acis_shaft', 'acis_flap', 'acis_lever')} | {'acis_flap_screw': U(stands('acis_flap_screw'))}
    still = {i: U(stands(i)) for i in ('acis_frame', 'plenum', 'acis_seal', 'acis_gasket', 'acis_nut', 'acis_stud', 'acis_adjuster', 'acis_actuator', 'acis_actuator_screw')}
    rod, dia = stands('acis_rod')[0], stands('acis_diaphragm')[0]
    axis = RA[:, 2]
    mid = TA[:3, 3]
    pull = 0.
    for a in range(0, 91, 10):                                                      # from open to shut
        c, s = math.cos(math.radians(a)), -math.sin(math.radians(a))
        R = RA @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ RA.T
        T = xf(mid, R) @ xf(-mid)
        for i, m in turning.items():
            w = put(m, T)
            for j, q in still.items():
                v = (w ^ q).volume() * 1e9
                if v > .3 and (a or v > 3):
                    bad.append(f'{i} runs into {j} {a} degrees from open ({v:.1f} mm3)')
        ball_ = (T @ TA @ [*(PIN + z_(ZR)), 1])[:3]
        pull = max(pull, float((ball_ - (TA @ [*(PIN + z_(ZR)), 1])[:3]) @ DV_))
    # how far the rod may move until the spring lies flat: its turns sink into one another, so two thicknesses of wire are left
    room = (.0272 - .0058) - 2 * .0008 - pull
    if room < .0005:
        bad.append(f'the spring is pressed solid {-room * 1000:.1f} mm before the flap is shut')
    piston = U(rod.translate((DV_ * pull).tolist()))
    v = (piston ^ stands('acis_can_cap')[0]).volume() * 1e9
    if v > .1:
        bad.append(f'the rod meets the lid of the can before the flap is shut ({v:.1f} mm3)')
    # air: from the throttle into both chambers (the first lid stands for the lip of the shaft seal); three runners belong to each, and only the hole of the flap joins them further on
    man = [still[i] for i in ('plenum', 'acis_frame', 'acis_seal')] + [turning['acis_shaft']] + [still['acis_gasket'].translate([0, s * 6e-5, 0]) for s in (-1, 1)]      # the gasket is pressed into both faces
    lids = [put(turn([(.0030, TH + .0040), (.0060, TH + .0040), (.0060, TH + .0050), (.0030, TH + .0050)], n=40), TA), put(cyl((0, -.0010, 0), (0, .0010, 0), BR + .0040, n=48) + cyl((EAR[0], -.0010, EAR[1]), (EAR[0], .0002, EAR[1]), .0050, n=20), THF), cyl((BOO[0] + .0050, *BOO[1:]), (BOO[0] + .0070, *BOO[1:]), .0110, n=24), cyl(V(*PCV) + DP * .0035, V(*PCV) + DP * .0060, .0100, n=24), cyl((SMALL[0] + .0030, *SMALL[1:]), (SMALL[0] + .0060, *SMALL[1:]), .0055, n=20)]
    bb = np.array(U(man).bounding_box())
    lo, hi = np.array([bb[0] - .002, bb[1] - .002, Z0 + 5e-5]), bb[3:] + .002
    plug = put(cyl((0, 0, -.0050), (0, 0, .0050), FR + .0010, n=80), TA @ flat_((0, 0, FC)))
    throat = box((CX, -.0075, CZ), (.2, .0020, .2))                                 # a lid across the way in, where the wall between the chambers begins
    at = lambda n: TOPC(n) + V(0, 0, Z0 + .0040)
    r_ = rooms(U(man, lids), lo, hi)
    way_ = [r_.of(at(n)) for n in TOPY]
    if None in way_ or len(set(way_)) > 1:
        bad.append('air from the throttle does not reach all six runners')
    if way_[0] == r_.of(hi - .001):
        bad.append('the plenum leaks')
    paste = taper(.0011) - taper(-.0030) - put(HOLE(FR + .0020), TA)                   # the sealant Toyota has put on the edges of the frame, where it slides into its slot (RM915E 13-4)
    paste += U([box((CX + s * (FW + HW - WT) / 2, Y1 + GA / 2 - .0002, CZ), (HW - WT - FW + .0024, GA + .0006, DV + .0010)) for s in (-1, 1)])      # and where it ends, between the wall and the plate, as thick as the gasket
    paste += box((CX, Y1 - FL - .0003, CZ), (2 * FN_, .0040, DV + .0010))              # and across its front end, where it meets the wall
    r_ = rooms(U(man, lids, plug, throat, paste), lo, hi)
    way_ = {n: r_.of(at(n)) for n in TOPY}
    if not way_[1] == way_[3] == way_[5] != way_[2] == way_[4] == way_[6]:
        bad.append(f'with the flap shut the two chambers are not separate: {way_}')
    say(f'  the flap turns 90 degrees, the rod {pull * 1000:.1f} mm; {room * 1000:.1f} mm left in the spring')
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'works')
