"""Fuel: the lower intake manifold with its gaskets, the two fuel rails and what joins them, and six injectors opened up."""
from kit import *
from fittings import *
import shared as EN
from core import CY, ENG, split, mesh_up, screwhole, spin_, zeroed
import joints as J
from joints import spot, FN, FU, ZIG, TOPR, TOPY, TOPC, FZ, GT, PLB
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('fuel', 'Lower intake manifold, fuel rails and injectors', 'The lower manifold sits in the valley between the banks and leads air from the plenum to the six intake ports. Two rails hold fuel at about 3 bar over six electric valves, which spray it onto the back of the intake valves.',
    note='Seen from above, the pipe that joins the two rails goes round the transmission end, as in Toyota’s drawing (RM915E 11-57). An injector is sealed for life; it is opened here to show how it works.')

XC = EN.XC
N = [1, 3, 5, 2, 4, 6]
bank = EN.bank_of
ROW = {1: [5, 3, 1], -1: [6, 4, 2]}                                                 # each bank from the transmission end
DZ, DF = J.PZ_ - .7408, FZ - .8065                                                  # how far the two joints stand above the places the heights below were first drawn for
LEAN = math.radians(12.5)                                                           # injectors lean in at the top (RM915E 11-50, picture A62371, scaled), so they aim at the back of the valves
UX, UZ = math.sin(LEAN), math.cos(LEAN)
IU = lambda b: V(-b * UX, 0, UZ)                                                  # injector axis, tip to rail
OUTW = lambda b: V(b * UZ, 0, UX)                                                 # square to the injector, away from the V
EI, TIPH = .0165, .0060                                                             # where its axis meets the joint, up the slope from the middle of the port, and how far its tip stays off the joint: both scaled from A62371
ip = lambda b, y, l=0.: spot(b, y, EI) + IU(b) * (.0125 + TIPH + l)                 # l = -.0125 is the tip
SEATH = {k: (.7720 if k in (1, 4, 6, 7, 9) else .7590 if k > 9 else .7700) + DZ for k in J.HEADBOLTS}      # height each head or nut sits at; the inner row at .791 agrees with NCF209E EG-64
at_ = lambda ks: [(*J.HEADBOLTS[k][0][:2], SEATH[k]) for k in ks]
LONG, SHORT, STUDS = at_((1, 4, 6, 7, 9)), at_((3, 5, 8, 10)), at_((2, 11))
POST = [(J.along(y), b) for y, b in ((.2350, 1), (.1238, 1), (.1675, -1), (.0552, -1))]                           # bolts of the rails: place along the engine, bank. They lean like the injectors
KI = 76.6 / 65.5                                                                    # the injector was first drawn 65.5 mm long; the section of the sister engine 3MZ-FE (DR012N EG-2) gives 76.6
up = lambda l: -.0125 + (l + .0125) * KI                                            # the same point of the injector at its real size: the tip stays
big = lambda prof: [(x * KI, up(z)) for x, z in prof]
FL, FTH, NECK = .0515, .0080, .0044                                                 # underside of the rail's foot, 64 mm above the tip, and its thickness; neck of the spacer (all from A62371 at that scale)
POFF, PL = .0180, FL - .0231                                                        # distance of the bolts from the injectors' plane; top of the post: it follows from the foot and the 23.1 mm long body of the spacer
PT = lambda y, b, l=0.: xf(ip(b, y, l) - OUTW(b) * POFF, np.column_stack([OUTW(b), [0, b, 0], IU(b)]))      # x away from the V, z along the bolt
PZ = J.PZ_ + .0210                                                                  # middle of the coolant passage where it is highest: 21 mm over the ports' center line, 16 mm high (NCF209E EG-64, section A-A)
NIP = (XC + .0075, -.0986, PZ + .0027)                                                    # end of the cast branch for the heater hose: place and length from RM915E 14-203
CLIP, CLZ = (XC + .0280, -.0435), PZ + .0315                                         # bolt that holds the fuel pipe: under the arch of the pipe (RM915E 14-203)
SW = V(XC - .0280, -.0440, PZ + .0158)                                              # middle of the threaded seat on the passage: NCF209E EG-64 and RM915E 14-203 agree on its place within 2 mm
M_ = V(0, 0, .105)                                                                  # how far the manifold rises in the exploded view; what sits on it rises with it
RR = {1: .0116, -1: .0110}                                                          # radius of the two rails: 23 mm wide on average, 62 to 63 mm from the middle of the V (RM915E 14-203)
tr = lambda b: V(*[float(c) for c in ip(b, 0, .0638) - OUTW(b) * (.0025 if b > 0 else .0015)])      # rail axis
tb = lambda b: tr(b) + IU(b) * .0032                                                # axis of the bore: above the middle, so that the cups close below it
P_ = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)                            # +z toward the transmission end


def inv(T):
    return np.linalg.inv(T)


# ---- lower intake manifold ---------------------------------------------------------------------------------------
pol2 = lambda c, r, n=28: CS.circle(r, n).translate([float(c[0]), float(c[1])])
F6 = J.top_edge()
FP = max(F6.simplify(4e-5).to_polygons(), key=len)
RIBS = [((.0030, 0), (.0100, 0), .0185, .0150, .0090), ((-.0015, .0030), (-.0052, .0105), .0185, .0165, .0140), ((-.0015, -.0030), (-.0052, -.0105), .0185, .0165, .0140)]      # three round paths blend a circle on top into the rounded triangle of the port


def way(n, k, z0, h1, grow=0.):
    """One of the three paths through a runner: from height z0 over the plenum's face down to h1 below (-) the joint."""
    (dx, dy), (e, u), r0, rm, r1 = RIBS[k]
    b, y0, y1 = bank(n), TOPY[n] + dy, CY[n] + u
    t = V(XC + b * (ZIG + dx), y0, 0)
    y = lambda q: y0 + (y1 - y0) * q
    top = [t + V(0, 0, z0), t + V(b * .0010, 0, FZ - .0090), V(t[0] + b * .0115, y(.30), FZ - .0260)]
    if k == 0:                                                                      # the upper path stays clear of the injector's seat, then opens into the notch the spray goes through
        return stube([*top, spot(b, y(.70), -.0065, .0310), spot(b, y1, -.0045, .0185), spot(b, y1, .0035, .0070), spot(b, y1, e, h1)], [r + grow for r in (r0, r0, .0170, .0135, .0108, .0100, r1)], 4)
    end = spot(b, y1, e)
    return stube([*top, V((t[0] + end[0]) / 2 + b * .0030, y(.65), (FZ - .0260 + J.PZ_) / 2 + .0036 + e * .3), end + FN(b) * .0130, end + FN(b) * h1], [r + grow for r in (r0, r0, (r0 + rm) / 2, rm, (rm + r1) / 2, r1)], 4)


ARCH = lambda h: [spot(1, -.01275, h - .0078, -.0100), spot(1, -.01275, h - .0078, .0100), V(XC + .0400, -.0330, PZ - .0073 + h * .3), V(XC, -.0430, PZ), V(XC - .0370, -.0455, PZ - .0073 + h * .3), spot(-1, -.04955, h - .0078, .0100), spot(-1, -.04955, h - .0078, -.0100)]      # coolant passage across the valley
flange = [splate([(e, u) for e, u in max(J.side(b, 'manifold').to_polygons(), key=len)], -.0010, .0105, 'xy', .0018).at(spot(b, J.MID[b]), J.frame_(b)[:3, :3]) for b in (1, -1)]
c = join([way(n, k, FZ - .0065, -.0010, .0036) for n in N for k in range(3)], k=.004)
c = join(c, flange, k=.006)
c = join(c, [stube(ARCH(h), .0117, 4) for h in (-.0080, .0080)], k=.005)
c = join(c, [scyl(ip(bank(n), CY[n], -.0170), ip(bank(n), CY[n], .0068), .0142, .0127, e=.0008) for n in N], k=.004)
c = join(c, scyl((*CLIP, PZ + .0060), (*CLIP, CLZ + .0010), .0118, .0100, e=.0006), scyl((NIP[0], -.0400, NIP[2]), NIP, .0140, .0126, e=.0010), scyl((XC + .0240, -.0480, PZ + .0050), (XC + .0240, -.0260, PZ + .0050), .0135, e=.0040), scyl((SW[0], SW[1], PZ), SW + V(0, 0, .001), .0143, .0140, e=.0006), k=.005)
c = join(c, splate(FP, FZ - .0115, FZ + .0015, 'xy', .0012, -.0006), k=.005)
c = join(c, [scyl((*p, FZ - .0245), (*p, FZ - .0065), .0085, .0098) for p in PLB], [scyl((x, y, z - .0420 if z > .7710 + DZ else z - .0150), (x, y, z + .001), .0108, .0098, e=.0006) for x, y, z in LONG + SHORT + STUDS],
         [scyl(PT(y, b, -.0300)[:3, 3], PT(y, b, PL + .001)[:3, 3], .0106, .0094, e=.0006) for y, b in POST], k=.003)
c = cut(c, join([way(n, k, FZ + .0135, -.0060) for n in N for k in range(3)], [stube(ARCH(h), .0080, 4) for h in (-.0080, 0, .0080)], scyl((NIP[0], -.0430, NIP[2]), (NIP[0], -.0780, NIP[2]), .0098, .0090, e=.0010), scyl((XC + .0240, -.0445, PZ + .0050), (XC + .0240, -.0295, PZ + .0050), .0100, e=.0030), k=.0004), k=.0015)
low = cast(c, h=.0019, tol=.00016)
low = EN.thin(low, 13500)
low = low.trim_by_plane([0, 0, -1], -FZ)
for b in (1, -1):
    low = low.trim_by_plane(FN(b).tolist(), float(FN(b) @ spot(b, 0, 0, GT)))
prism = lambda b, cs_, h0, h1: put(cs_.extrude(h1 - h0).translate([0, 0, h0]), J.frame_(b))      # an outline of the joint, from h0 to h1 above it
low -= U([cyl(TOPC(n) + V(0, 0, FZ - .0065), TOPC(n) + V(0, 0, FZ + .02), TOPR, n=56) for n in N], [turn([(0, -.0008), (TOPR, -.0008), (TOPR + .0009, .0001), (0, .0001)], TOPC(n) + V(0, 0, FZ), n=56) for n in N], [prism(bank(n), J.port(bank(n), n), -.004, .0080) for n in N], [prism(b, J.window(b, 'clutch'), -.004, .0070) for b in (1, -1)],
         [cyl((x, y, z), (x, y, z + .025), .0107, n=36) for x, y, z in LONG + SHORT + STUDS], [put(cyl((0, 0, 0), (0, 0, .024), .0104, n=32) + cyl((0, 0, -NECK - .0002), (0, 0, .001), .0051, n=28), PT(y, b, PL)) for y, b in POST], cyl((*CLIP, CLZ), (*CLIP, CLZ + .0170), .0106, n=32),
         cyl(NIP, V(*NIP) - V(0, .02, 0), .02, n=24), cyl(SW, SW + V(0, 0, .02), .0165, n=32), turn([(0, -.03), (.0060, -.03), (.0060, -.0105), (.0072, -.0100), (.0072, -.0004), (.0076, 0), (.0076, .01), (0, .01)], NIP, (0, -1, 0), 32))
for b in (1, -1):                                                                   # keep the injector bosses off the edge of the cover rail, which overhangs the joint
    lip = (off(J.side(b, 'manifold'), .030) - off(J.side(b, 'manifold'), .0033)) ^ CS.square([.2, .6]).translate([.0120, -.30])
    low -= prism(b, lip, .0010, .06) - U([cyl((x, y, .70), (x, y, .84), .0130, n=36) for x, y, z in LONG + SHORT + STUDS])
HB_ = [cyl((x, y, .70), (x, y, .84), .0043, n=28) for x, y, z in LONG + SHORT + STUDS] + [turn([(0, z - .0005), (.0043, z - .0005), (.0050, z + .0002), (0, z + .0002)], (x, y, 0), n=28) for x, y, z in LONG + SHORT + STUDS]
bored = [turn([(0, up(-.0058)), (.0082, up(-.0058)), (.0082, up(-.0004)), (.0091, .0032), (.0091, .0060), (.0097, .0068), (.0097, .03), (0, .03)], ip(bank(n), CY[n]), IU(bank(n)), 40) + (turn([(0, -.030), (.0054, -.030), (.0054, up(-.0062)), (.0059, up(-.0057)), (0, up(-.0057))], ip(bank(n), CY[n]), IU(bank(n)), 28)
         - prism(bank(n), CS.square([.2, .8], True) - J.port(bank(n), n), -.02, .0045)) for n in N]      # the way of the spray ends inside the port: the metal under the rubber of the gasket stays whole
TAP = [stepped(xf((*p, FZ)), .010, .0170) for p in PLB] + [stepped(PT(y, b, PL - NECK), .006, .0125) for y, b in POST] + [stepped(xf((*CLIP, CLZ)), .008, .0120, n=12), screwhole(SW, (0, 0, 1), .016, .0150, p=.0015, x=(0, 1, 0)) + turn([(0, -.0012), (.0080, -.0012), (.0097, .0004), (0, .0004)], SW, n=32)]
low -= U(HB_, bored, [cyl(ip(bank(n), CY[n], .0070), ip(bank(n), CY[n], .06), .0108, n=32) for n in N])
skin = [box((XC, .13, FZ), (.2, .5, .0010))] + [prism(b, CS.square([.2, .6], True), GT - .0005, GT + .0005) for b in (1, -1)]
skin += [cyl(SW - V(0, 0, .0004), SW + V(0, 0, .001), .0150, n=32), cyl((*CLIP, CLZ - .0004), (*CLIP, CLZ + .001), .0102, n=28)] + [cyl((x, y, z - .0004), (x, y, z + .001), .0106, n=24) for x, y, z in LONG + SHORT + STUDS] + [put(cyl((0, 0, -.0004), (0, 0, .001), .0095, n=24), PT(y, b, PL)) for y, b in POST] + [turn([(0, up(-.0060)), (.0095, up(-.0060)), (.0095, .02), (0, .02)], ip(bank(n), CY[n]), IU(bank(n)), 32) for n in N]
low = EN.thin(low, int(low.num_tri() * .72)) - U(TAP)                                         # before it is divided into its two finishes: thinned one by one, they would no longer meet
bright, rough = split(low, U(skin))
at_m = V(XC, .1255, FZ)
own = lambda g, T: [(put(m, inv(T)), t) for m, t in g]
TM = xf(at_m)
L('intake_manifold', 'Lower intake manifold', 'fuel', own([(m.trim_by_plane([0, 0, -1], -FZ).trim_by_plane(FN(1).tolist(), float(FN(1) @ spot(1, 0, 0, GT + 2e-6))).trim_by_plane(FN(-1).tolist(), float(FN(-1) @ spot(-1, 0, 0, GT + 2e-6))), t) for m, t in ((rough, 'alu_rough'), (bright, 'machined'))], TM), [TM], out=M_, fits='plenum_stud intake_nipple passage_part',
  fn='One aluminum casting with six separate air passages. They start as six round openings under the plenum and end as three rounded ports on each head. The injectors sit in the small bosses. A coolant passage at the transmission end joins the two heads.',
  note='From Toyota’s drawings: round openings, bolt places and rail posts scaled from the view from above (RM915E 14-203); the 30 degree slope of its two faces and the coolant passage from the section (NCF209E EG-64): its middle lies 21 mm above the ports and it is 16 mm high; the branch for the heater hose from the view from above; the shape of the ports and windows from the heads’ side view (RM917E 14-43). The injectors’ lean of 12.5 degrees and where they enter come from RM915E 11-50. The ports lie 86 mm from the bores and 64 mm above the deck, scaled from the heads. The height of the round openings is a fit: laid over Toyota’s two three-quarter views it comes out 70 to 100 mm above the ports; 76 is drawn, because the plenum must still fit under the engine cover. Wall thickness is by eye.')
nip = turn([(.0064, -.0095), (.0072, -.0095), (.0073, 0), (.0085, .0002), (.0085, .0190), (.0095, .0200), (.0095, .0215), (.0088, .0230), (.0085, .0250), (.0080, .0262), (.0064, .0262)], n=40)
L('intake_nipple', 'Heater hose nipple', 'fuel', [(nip, 'steel')], [xf(NIP, P_)], out=M_ + V(0, -.040, 0), fits='intake_manifold', fn='Hot coolant leaves here for the heater in the cabin.', note='Drawn on NCF209E EG-64 and EG-60. Sizes by eye.')
ps_ = U(zeroed(thread(.016, .0015, -.0105, -.0010, 24), .016, .0015), turn([(0, -.0120), (.0062, -.0120), (.0070, -.0110), (.0070, .0010), (0, .0010)], n=36), cyl((0, 0, 0), (0, 0, .0080), .0120 / math.cos(math.pi / 6), n=6) ^ turn([(0, 0), (.0122, 0), (.0139, .0010), (.0139, .0066), (.0121, .0080), (0, .0080)], n=48))
L('passage_part', 'Screw-in part in the coolant passage', 'fuel', [(ps_, 'steel')], [xf(SW, rot('z', 90))], out=M_ + V(0, 0, .055), thread=(.016, .0015, .0095), fits='intake_manifold', fn='Closes the threaded opening on top of the coolant passage.',
  note='Toyota draws it but does not name it: a threaded opening (NCF209E EG-64) and in it a hexagon of about 24 mm (RM915E 14-203). Place and widths are scaled from there, the rest is by eye. What it is for is not known.')

# gaskets: local x up the slope, y along the engine, z out of the head
for b, tag, nm in ((1, 'r', 'rear'), (-1, 'f', 'front')):
    grow = lambda c_, d: c_.offset(d, m3.JoinType.Round, 2., 40)
    open_ = [J.port(b, n) for n in ROW[b]] + [J.window(b, 'timing'), J.window(b, 'clutch')]
    holes = [CS.circle(.0046, 28).scale([1.11, 1]).translate((np.linalg.inv(J.frame_(b)) @ [*p, 1])[:2].tolist()) for D in (J.HEADBOLTS, J.OUTLETBOLTS) for p, kind, q in D.values() if q == b]      # longer up the slope: the bolts stand upright
    end = b * (.4225 + ENG[1, 3] - J.MID[b])                                        # the rear head ends at 423.0 and the rear timing cover starts there: the gasket stops half a millimeter before
    edge_ = J.edge(b) ^ CS.square([.4, 2.], True).translate([0, end - b * 1.])
    sheet = edge_ - CS.batch_boolean([grow(o, .0008) for o in open_] + holes, m3.OpType.Add)
    bead = (CS.batch_boolean([grow(o, .0032) - grow(o, .0014) for o in open_], m3.OpType.Add) ^ edge_) - CS.batch_boolean(holes, m3.OpType.Add)
    g = sheet.extrude(GT * .60).translate([0, 0, GT * .20])
    TG = J.frame_(b)
    L(f'intake_gasket_{tag}', f'Intake manifold gasket, {nm} bank', 'fuel', [(m.scale([1, 1, .96]).translate([0, 0, .00002]), t) for m, t in (((g - bead.extrude(GT)).simplify(5e-5), 'steel'), (bead.extrude(GT).simplify(5e-5), 'rubber'))], [TG], out=V(0, 0, .040), fn='Seals the three ports and the coolant windows between manifold and head. Its timing end also seals the water outlet.', src='der',
      note='Edge, ports, windows and holes are scaled from Toyota’s side view of the heads (RM917E 14-43) on the 105.5 mm between cylinders. Steel with rubber along the edges: NCF209E EG-64. Thickness by eye.')

L('intake_bolt_long', 'Intake manifold bolt, long', 'fuel', [(screwbolt(.008, .0640, threaded=.0200, n=14), 'dark_steel')], [xf(p) for p in LONG], out=M_ + V(0, 0, .066), thread=(.008, .00125, .018), fn='Clamps the manifold to the heads. The long ones stand along the inner edge.', note='Published: nine bolts in all, 15 N·m (RM915E 14-203). Places scaled from that page. M8 matches the studs (RM917E 14-43). Lengths by eye.')
L('intake_bolt_short', 'Intake manifold bolt, short', 'fuel', [(screwbolt(.008, .0360, threaded=.0200, n=14), 'dark_steel')], [xf(p) for p in SHORT], out=M_ + V(0, 0, .066), thread=(.008, .00125, .018), fn='Clamps the manifold to the heads.', note='See the long bolt.')
L('intake_washer', 'Plate washer', 'fuel', [(washer(.0043, .0092, .0018), 'steel')], [xf(p) for p in STUDS], out=M_ + V(0, 0, .030), fn='Spreads the load of the nut.', note='Two, as Toyota lists (RM915E 14-203). Size by eye.')
L('intake_nut', 'Intake manifold nut', 'fuel', [(hexnut(.008, af=.012, h=.0072, n=20), 'dark_steel')], [xf((x, y, z + .0018)) for x, y, z in STUDS], out=M_ + V(0, 0, .050), thread=(.008, .00125, .0072), fn='Two of the eleven fastenings are nuts on studs, so the manifold finds its place by itself.', note='Published: two nuts, 15 N·m (RM915E 14-203), on M8 studs (RM917E 14-43). Hexagon and height by eye.')
ps = U(thread(.010, .00125, -.0165, -.0010, 14), turn([(0, -.0015), (.0042, -.0015), (.0042, -.0005), (.0050, .0002), (.0050, .0040), (.0044, .0050), (0, .0050)], n=22), thread(.010, .00125, .0110, .0290, 20), cyl((0, 0, .004), (0, 0, .0115), .0045, n=20))
L('plenum_stud', 'Plenum stud', 'fuel', [(ps, 'steel')], [xf((*PLB[i], FZ)) for i in (0, 3)], out=M_ + V(0, 0, .045), thread=(.010, .00125, .0165), fits='intake_manifold', fn='The plenum is held by two studs with nuts at the ends and two bolts between.', note='Published: two nuts and two bolts (RM915E 14-149). Places scaled from RM915E 14-203. Size by eye.')

# ---- rails -------------------------------------------------------------------------------------------------------
RY = {1: (J.along(-.0050), J.along(.3055)), -1: (J.along(-.0430), J.along(.2665))}          # ends of each rail, scaled from RM915E 14-203: port toward the transmission, cap toward the timing belt
for b, tag, nm, more in ((1, 'r', 'rear', 'This one takes the fuel in, so the pulsation damper sits on its end.'), (-1, 'f', 'front', 'It is fed from the rear rail through the pipe.')):
    c0, (y0, y1) = tr(b), RY[b]
    YA = lambda y: c0 + V(0, y, 0)
    R_ = RR[b]
    rib = M.batch_hull([box(YA((y0 + y1) / 2) + IU(b) * d, (w, y1 - y0 - .026, .0020), np.column_stack([np.cross([0, 1, 0], IU(b)), [0, 1, 0], IU(b)])) for d, w in ((R_ - .003, .0120), (R_ + .0002, .0074))])      # flat on top, as in A62371
    m = [cyl(YA(y0 + .010), YA(y1 - .004), R_, n=48), rib, turn([(0, 0), (.0122, 0), (.0132, .0010), (.0132, .0150), (.0122, .0162), (R_, .0175), (0, .0175)], YA(y0), (0, 1, 0), 48)]
    m += [turn([(R_ - .001, 0), (R_ + .0006, .0003), (R_ + .0006, .0027), (R_ - .001, .0030)], YA(y), (0, 1, 0), 48) for y in (y0 + .1000, y0 + .1045, y1 - .0900)]
    m = U(m) - U([cyl(ip(b, CY[n], .040), ip(b, CY[n], .0544), .0108, n=36) for n in ROW[b]])      # flat below, where the cups stand out
    m = [m]
    for n in ROW[b]:
        p, u = ip(b, CY[n]), IU(b)
        if b > 0:
            m.append(turn([(0, .0544), (.0090, .0544), (.0095, .0549), (.0095, .0600), (.0101, .0660), (0, .0660)], p, u, 44))
        else:
            m.append(put(bar(rr(.0186, .0200, .0026), .0544, .0670, .0006), xf(p, z=u, x=(u[2], 0, -u[0]))))
    for y, q in POST:
        if q == b:
            foot = M.batch_hull([cyl((0, 0, FL), (0, 0, FL + FTH), .0092, n=32), box((.0090, 0, FL + FTH / 2), (.0040, .0190, FTH))])
            rise = M.batch_hull([box((.0090, 0, FL + FTH / 2), (.0040, .0190, FTH)), box((POFF - .0030, 0, .0610), (.0060, .0210, .0090))])
            m.append(put(foot + rise, PT(y, b)))
    m = U(m)
    BO = lambda y: tb(b) + V(0, y, 0)
    m -= U(cyl(BO(y0 + .0140), BO(y1 - .0075), .0050, n=32), cyl(YA(y1 - .0080), YA(y1 + .01), .0078, n=32),
           [turn([(0, .048), (.0076, .048), (.0076, .0545), (.0063, .0562), (.0063, .0647), (0, .0647)], ip(b, CY[n]), IU(b), 36) for n in ROW[b]], [put(cyl((0, 0, .03), (0, 0, .07), .0034, n=24), PT(y, b)) for y, q in POST if q == b],
           [put(cyl((0, 0, FL + FTH), (0, 0, FL + FTH + .0024), .0089, n=28) + cyl((0, 0, FL + FTH), (0, 0, .09), .0072, n=28), PT(y, b)) for y, q in POST if q == b], stepped(xf(YA(y0), z=(0, -1, 0)), .012, .0150, n=18))
    end = [cyl(YA(y0 - .0001), YA(y0 + .0005), .0134, n=32)] + [turn([(0, .0538), (.0150, .0538), (.0150, .0548), (.0069, .0548), (.0069, .0651), (0, .0651)], ip(b, CY[n]), IU(b), 32) for n in ROW[b]]
    m0, m1 = m - U(end), m ^ U([cyl(YA(y0 - .0002), YA(y0 + .00055), .0135, n=32)] + [turn([(0, .0537), (.0151, .0537), (.0151, .05485), (.00695, .05485), (.00695, .0652), (0, .0652)], ip(b, CY[n]), IU(b), 32) for n in ROW[b]])      # the machined skin reaches .05 mm into the rest, so no crack opens between the two
    cap = turn([(0, 0), (.0068, 0), (.00785, .0008), (.00785, .0070), (.0086, .0074), (.0086, .0092), (.0078, .0098), (.0040, .0098), (.0036, .0086), (0, .0086)], YA(y1 - .0078), (0, 1, 0), 36)
    TR = xf(YA(CY[ROW[b][1]]), z=IU(b), x=(IU(b)[2], 0, -IU(b)[0]))
    L(f'rail_{tag}', f'Fuel rail, {nm} bank', 'fuel', own([(m0.simplify(4e-5), 'alu'), (m1.simplify(5e-5), 'machined'), (cap, 'steel')], TR), [TR], out=M_ + V(-b * .034, 0, IU(b)[2] * .300), via=[IU(b) * .06], fits='injector_oring injector_core pulsation_damper union_bolt',
      fn='A tube full of fuel at about 3 bar, with a cup over each injector. ' + more, note=('Toyota calls it the fuel delivery pipe. Round cups and two feet' if b > 0 else 'Toyota calls it fuel delivery pipe No. 2. Square cups and two feet') + ' follow its drawing (RM915E 11-57). Length, place along the engine, width of the tube and the spots of its bolts are scaled from RM915E 14-203. The feet, 8 mm thick and 64 mm above the tip of the injector, come from RM915E 11-50, scaled with an injector of 76.6 mm; that length is from the section of the sister engine 3MZ-FE (DR012N EG-2). The bore inside is by eye. Fuel pressure of 304 to 343 kPa is published.')
HS = FL - PL
sp = turn([(.0033, -NECK), (.0046, -NECK), (.0050, -NECK + .0004), (.0050, 0), (.0082, 0), (.00895, .0008), (.00895, HS - .0008), (.0082, HS), (.0033, HS)], n=40)
L('rail_spacer', 'Rail spacer', 'fuel', [(sp, 'plastic')], [PT(y, b, PL) for y, b in POST], out=[M_ + IU(b) * .022 for y, b in POST], fits='rail_r rail_f intake_manifold', fn='Stands between manifold and rail and keeps engine heat out of the fuel. Its neck sits in the post.', note='A wide round sleeve, 18 mm across and 23 mm long, with a neck of 10 by 4.4 mm at its lower end: scaled from RM915E 11-50 with an injector of 76.6 mm. How high the four posts of the manifold stand follows from foot and spacer; it is not in any drawing and may be off by 5 mm.')
L('rail_bolt', 'Fuel rail bolt', 'fuel', [(screwbolt(.006, .0452, threaded=.0150, n=18), 'dark_steel')], [PT(y, b, FL + FTH) for y, b in POST], out=[M_ + V(-b * .034, 0, IU(b)[2] * .358) for y, b in POST], via=[.050], thread=(.006, .001, .0098), fn='Two bolts hold each rail down on the injectors.', note='Two per rail and the torque are Toyota’s; that they lean like the injectors is from RM915E 11-50. The length, 45 mm, follows from foot and spacer; thread and head by eye.')

# ---- pipe between the rails, damper, union bolt --------------------------------------------------------------------
GK = .0012                                                                          # sealing washer
EYE = .0120
RZ = float(tr(1)[2])
eye = {b: tr(b) + V(0, RY[b][0] - GK - EYE / 2, 0) for b in (1, -1)}
D1, D3 = (V(*q) / np.linalg.norm(q) for q in ((-.55, -.06, .83), (-.50, -.10, -.86)))      # the way each tube leaves the rear eye
bend_ = V(XC + .0345, eye[-1][1], RZ + .0135)                                       # seen from above it turns here and then runs straight across to the front eye (RM915E 14-203), sloping down (11-57)
D2 = (bend_ - eye[-1]) / np.linalg.norm(bend_ - eye[-1])
over = bent([eye[1] + D1 * .0050, eye[1] + D1 * .0165, bend_, eye[-1] + D2 * .0050], [.0080, .0110])
zt, yt = CLZ + .0075, eye[-1][1] - .0155                                              # lower run of the tail
feed = bent([eye[1] + D3 * .0050, eye[1] + D3 * .0190, V(XC + .0430, -.0230, zt), V(XC + .0430, yt, zt), V(XC + .0205, yt, zt - .0030), V(XC + .0205, yt - .0145, zt - .0030)], [.0080, .0080, .0060, .0052])      # the tail, seen from above in RM915E 14-203: beside the rear rail toward the transmission, in toward the middle, and on to the hose coupling
tubes = pipe(over, .0040, 16, smooth=False) + pipe(feed, .0040, 16, smooth=False)
end_ = np.array(feed[-1])
dr = (np.array(feed[-1]) - np.array(feed[-2])) / np.linalg.norm(np.array(feed[-1]) - np.array(feed[-2]))
tubes += turn([(0, -.001), (.0040, -.001), (.0040, .0080), (.0052, .0086), (.0052, .0098), (.0040, .0104), (.0040, .0230), (.0034, .0240), (0, .0240)], end_, dr, 24)
eyes = U([place(turn([(0, -EYE / 2), (.0106, -EYE / 2), (.0114, -EYE / 2 + .0008), (.0114, EYE / 2 - .0008), (.0106, EYE / 2), (0, EYE / 2)], n=44), eye[b], P_) for b in (1, -1)])
ring_ = U([place(turn([(0, -.007), (.0064, -.007), (.0064, -.0030), (.0078, -.0022), (.0078, .0022), (.0064, .0030), (.0064, .007), (0, .007)], n=36), eye[b], P_) for b in (1, -1)])
joint = U([turn([(.0038, 0), (.0056, 0), (.0050, .0014), (.0042, .0024), (.0038, .0024)], eye[b] + d * .0110, d, 24) for b, d in ((1, D1), (-1, D2), (1, D3))])
bore_ = pipe(over, .0028, 12, smooth=False) + pipe(feed, .0028, 12, smooth=False) + cyl(end_ - dr * .0004, end_ + dr * .03, .0028, n=12)      # through the walls of the eyes, into the groove round each hollow screw
tab = M.batch_hull([cyl((*CLIP, CLZ), (*CLIP, CLZ + .0026), .0100, n=36), box((XC + .0440, CLIP[1], CLZ + .0013), (.0040, .0260, .0026))]) + rbox((XC + .0430, CLIP[1], CLZ + .0030), (.0060, .0200, .0060), .0010, 8) - cyl((*CLIP, CLZ - .02), (*CLIP, CLZ + .03), .0043, n=24)      # flat under the lower run, brazed to it
TP = xf((XC, 0, RZ), P_)
L('fuel_pipe', 'Fuel pipe', 'fuel', own([(U(tubes, eyes) - U(ring_, bore_), 'steel'), (joint, 'brass'), (tab - tubes, 'steel')], TP), [TP], out=V(0, -.115, 0), via=[V(0, -.030, 0)],
  fn='Brings fuel to the rear rail and carries it across to the front one. The screws at both ends are hollow, so fuel flows through them.', note='Two eyes, the arch between them, the bracket and the tail follow Toyota’s drawing (RM915E 11-57); their course across the engine and the place of the bracket’s bolt are scaled from the view from above (RM915E 14-203). Heights and thickness by eye.')
WG = [xf(tr(b) + V(0, RY[b][0] - k, 0), P_) for b, k in ((1, GK + EYE), (1, 0), (-1, GK + EYE), (-1, 0))]
L('union_gasket', 'Sealing washer', 'fuel', [(washer(.0063, .0098, GK, n=40), 'copper')], WG, out=[V(0, -.150, 0), V(0, -.030, 0), V(0, -.150, 0), V(0, -.030, 0)], fits='pulsation_damper union_bolt', fn='Soft metal ring, one on each side of each pipe eye. Always fitted new.', note='Four, as Toyota lists. Size by eye.')
SEAT_ = [xf(tr(b) + V(0, RY[b][0] - 2 * GK - EYE, 0), P_) for b in (1, -1)]
hollow = lambda m, ln: m - cyl((0, 0, -ln - .001), (0, 0, -.0040), .0028, n=20) - U([cyl((-.02, 0, -GK - EYE / 2), (.02, 0, -GK - EYE / 2), .0016, n=14), cyl((0, -.02, -GK - EYE / 2), (0, .02, -GK - EYE / 2), .0016, n=14)])
UL = 2 * GK + EYE + .0130
L('union_bolt', 'Union bolt', 'fuel', [(hollow(screwbolt(.012, UL, threaded=.0135, head='flange', af=.017, h=.0085, waist=.0108, n=24), UL), 'steel')], [SEAT_[1]], out=.200, thread=(.012, .00125, .0130), fits='rail_f', fn='Hollow screw. Fuel comes in through the cross holes and goes down its middle into the front rail.', note='Torque is Toyota’s. Size by eye.')
db = U(screwbolt(.012, UL, threaded=.0135, head='stud', waist=.0108, n=24), turn([(0, 0), (.0098, 0), (.0100, .0002), (.0100, .0060), (0, .0060)], n=40),
       cyl((0, 0, .0055), (0, 0, .0125), .0127, n=6) ^ turn([(0, .0040), (.0110, .0050), (.0128, .0064), (.0128, .0116), (.0112, .0125), (0, .0125)], n=48),
       turn([(0, .0120), (.0098, .0120), (.0098, .0135), (.0128, .0143), (.0134, .0150), (.0134, .0178), (.0126, .0186), (.0118, .0188), (.0112, .0250), (.0100, .0262), (.0030, .0268), (0, .0268)], n=52)) - turn([(0, .0255), (.0018, .0255), (.0022, .0275), (0, .0275)], n=20)
L('pulsation_damper', 'Fuel pulsation damper', 'fuel', [(hollow(db, UL), 'steel')], [SEAT_[0]], out=.200, thread=(.012, .00125, .0130), fits='rail_r', fn='A spring-loaded diaphragm in a small can. It soaks up the little pressure waves each injector makes, and its hollow shank is also the screw that holds the pipe to the rear rail.', note='Torque is Toyota’s. Shape follows its drawing (RM915E 11-57); sizes by eye.')
L('fuel_pipe_bolt', 'Fuel pipe bracket bolt', 'fuel', [(screwbolt(.008, .0140, threaded=.0120, n=18), 'dark_steel')], [xf((*CLIP, CLZ + .0026))], out=V(-.030, -.115, .070), via=[V(0, 0, .0140), V(-.050, .010, .0160), V(-.060, 0, .080)], thread=(.008, .00125, .0110), fn='Holds the pipe’s bracket on the manifold. It stands under the arch of the pipe.', note='Torque is Toyota’s. Place scaled from RM915E 14-203. Size by eye.')

# quick connector on the hose from the tank, with the clip that locks it
TQ = xf(end_ + dr * .0005, z=dr, x=(0, 0, 1))
qc = U(turn([(.0042, .0110), (.0082, .0110), (.0088, .0116), (.0088, .0200), (.0076, .0212), (.0076, .0300), (.0066, .0316), (.0060, .0330), (.0060, .0360), (.0042, .0360)], n=40), rbox((0, 0, .0155), (.0125, .0212, .0070), .0016, 8)) - cyl((0, 0, 0), (0, 0, .0262), .0043, n=28)
qc -= U([box((0, s * .0098, .0155), (.0070, .0030, .0036)) for s in (-1, 1)])
nyl = U(turn([(.0030, .0355), (.0044, .0355), (.0044, .0365), (.0050, .0370), (.0044, .0385), (.0030, .0385)], n=28), pipe([(0, 0, .036), (0, 0, .055), (.004, 0, .075), (.012, 0, .092)], .0046, 18, 6) - pipe([(0, 0, .030), (0, 0, .055), (.004, 0, .075), (.012, 0, .092), (.018, 0, .104)], .0032, 14, 6))
L('fuel_connector', 'Fuel hose connector', 'fuel', [(qc, 'plastic'), (nyl, 'black')], [TQ], out=V(0, -.200, 0), via=[.030], fn='Push-on coupling between the fuel hose from the tank and the pipe on the engine.', note='Follows Toyota’s drawings of the coupling (RM915E 11-50) by eye.')
cring = turn([(.0079, .0222), (.0098, .0222), (.0101, .0226), (.0101, .0266), (.0098, .0270), (.0079, .0270)], n=44) - box((-.0100, 0, .0246), (.0110, .0128, .01)) + U([rbox((-.0052, s * .0098, .0246), (.0032, .0034, .0048), .0007, 6) for s in (-1, 1)])      # open ring, a block at each tip
hood_ = rbox((.0015, 0, .0157), (.0150, .0256, .0112), .0010, 8) - rbox((-.0035, 0, .0157), (.0204, .0222, .0200), .0010, 8) + U([rbox((-.0055, s * .0104, z), (.0016, .0022, .0014), .0004, 6) for s in (-1, 1) for z in (.0118, .0196)], [box((.0014, s * .0132, z), (.0130, .0010, .0012)) for s in (-1, 1) for z in (.0128, .0158, .0188)], box((.0094, 0, .0157), (.0012, .0100, .0080)))      # box over the square collar, with ribs outside and small teeth that catch its lower edge
neck_ = M.batch_hull([box((.0080, 0, .0212), (.0020, .0200, .0008)), box((.0088, 0, .0226), (.0020, .0100, .0008))]) + U([M.batch_hull([box((.0040, s * .0115, .0208), (.0100, .0022, .0010)), box((.0030, s * .0088, .0230), (.0070, .0016, .0010))]) for s in (-1, 1)])
fork = U([M.batch_hull([box((.0006, s * .0100, .0104), (.0110, .0050, .0012)), box((-.0010, s * .0072, .0070), (.0076, .0026, .0012))]) + M.batch_hull([box((-.0010, s * .0072, .0070), (.0076, .0026, .0012)), box((-.0016, s * .0066, -.0100), (.0040, .0024, .0010))]) + rbox((-.0016, s * .0058, -.0092), (.0040, .0020, .0024), .0005, 6) for s in (-1, 1)], M.batch_hull([box((.0072, 0, .0104), (.0016, .0230, .0012)), box((.0062, 0, .0074), (.0014, .0150, .0010))]))      # two long prongs astride the steel pipe
cl = U(cring, hood_, neck_, fork) - rbox((0, 0, .0155), (.0129, .0216, .0074), .0016, 8) - turn([(0, .0060), (.0056, .0060), (.0056, .0108), (.0091, .0108), (.0091, .0202), (.0079, .0214), (.0079, .03), (0, .03)], n=44)
L('fuel_clamp', 'Fuel pipe clamp', 'fuel', [(cl, 'yellow')], [TQ], out=V(0, -.200, .045), via=[V(0, 0, .025)], flex='fuel_connector', fn='Snap-on lock that keeps the hose connector from being pressed open by accident.', note='Toyota calls it fuel pipe clamp No. 1. The open ring, the box and the two long prongs follow its drawing (RM915E 11-50); sizes and colour by eye.')

# ---- injectors: x away from the V, z toward the rail, tip at -12.5 mm. Proportions scaled from the section on NCF209E EG-67, drawn at 65.5 mm and enlarged to 76.6 (see KI) -----
IN = [xf(ip(bank(n), CY[n]), np.column_stack([OUTW(bank(n)), [0, bank(n), 0], IU(bank(n))])) for n in N]
W_, T_, DP = .0135, .0104, .0090
SD_ = V(math.cos(math.radians(46)), 0, math.sin(math.radians(46)))
TS = xf((.0167, 0, .0397), z=SD_, x=(SD_[2], 0, -SD_[0]))                           # mouth of its socket: 46 degrees up, on the outer side, lock underneath
UPS, _z = {}, .0200
for i, z0, z1 in (('insulator', -.0058, -.0006), ('cap', -.0125, -.0050), ('nozzle', -.0105, -.0046), ('shell', -.0104, .0237), ('stop', -.0046, -.0036), ('plunger', -.0087, .0078), ('spring', .0071, .0186), ('coil', .0032, .0184), ('core', .0080, .0530), ('adjuster', .0187, .0342), ('body', .0199, .0487), ('filter', .0412, .0506), ('grommet', .0389, .0443), ('oring', .0486, .0510)):
    UPS['injector_' + i], _z = _z - z0, _z + z1 - z0 + .0042                        # exploded view: one after the other along the axis
SAME = 'Proportions scaled from Toyota’s section (NCF209E EG-67, for the 2002 Camry). The whole injector is drawn 76.6 mm long, scaled from the section of the sister engine 3MZ-FE (DR012N EG-2); not confirmed for the van.'


def j(id, name, geo, **k):
    grown = lambda m: m.translate([0, 0, .0125]).scale([KI] * 3).translate([0, 0, -.0125])
    L(id, name, 'fuel', [(grown(m), t) for m, t in geo], IN, out=[M_ + IU(bank(n)) * UPS[id] * KI for n in N], via=[.100], **k)


j('injector_insulator', 'Injector insulator', [(turn([(.0043, -.0058), (.0063, -.0058), (.0067, -.0053), (.0067, -.0012), (.0063, -.0006), (.0060, -.0006), (.0059, -.0008), (.0059, -.0046), (.0043, -.0046)], n=40), 'rubber')], fits='intake_manifold', fn='Rubber ring the injector stands on. It keeps vibration out and seals the port.', note='Toyota calls it the injector vibration insulator and replaces it every time. Its place, close to the tip, follows RM915E 11-50; size by eye.')
j('injector_cap', 'Spray cap', [(turn([(.0034, -.0050), (.0041, -.0050), (.0041, -.0119), (.0036, -.0125), (.0022, -.0125), (.0017, -.0119), (.0017, -.0113), (.0022, -.0107), (.0034, -.0107)], n=36), 'black')], fits='injector_shell', fn='Plastic lip that protects the spray holes from deposits.', note=SAME)
seat = turn([(0, -.0105), (.0029, -.0105), (.0029, -.0046), (.00175, -.0046), (.00170, -.0078), (.0006, -.0091), (.0006, -.0096), (.0016, -.0098), (.0016, -.0101), (0, -.0101)], n=32) - U([cyl((x * 1.06, y * 1.06, -.0115), (x, y, -.0099), .00012, n=8) for y, xs in ((.0011, (.00045,)), (.00041, (.00045, .0012)), (-.00041, (.00045, .0012)), (-.0011, (.00045,))) for q in xs for x in (q, -q)])
j('injector_nozzle', 'Nozzle and valve seat', [(seat, 'machined')], fits='injector_shell injector_plunger', fn='A cone the needle seals on, and below it a thin plate with twelve fine holes that shape the spray.', note='Twelve holes in this pattern: NCF209E EG-67, for the 2002 Camry; not confirmed for the van. Sizes by eye. Toyota’s test is 60 to 73 cubic centimeters in 15 seconds, and no more than one drop in 12 minutes when shut.')
sh = turn([(.0029, -.0104), (.0032, -.0104), (.0033, -.0100), (.0033, -.0045), (.0053, -.0045), (.0058, -.0040), (.0058, -.0028), (.0053, -.0026), (.0053, -.0016), (.0058, -.0014), (.0058, -.0006), (.0069, .0018), (.0071, .0023), (.0071, .0232), (.0069, .0237), (.0062, .0237), (.0062, .0030), (.0037, .0030), (.0037, .0074), (.0027, .0074), (.0027, -.0034), (.0029, -.0034)], n=48)
j('injector_shell', 'Injector shell', [(sh, 'steel')], fits='injector_nozzle injector_body', fn='Steel can around the coil. It carries the magnet’s field round to the plunger and holds the nozzle.', note=SAME + ' Wall thickness by eye.')
j('injector_stop', 'Stop plate', [(washer(.0011, .0028, .0010, n=32).translate([0, 0, -.0046]) - box((.0030, 0, -.0041), (.0060, .0021, .003)), 'machined')], fits='injector_plunger', fn='Sets how far the needle can lift: the collar on the needle stops against it.', note='By eye.')
ndl = U(turn([(0, -.0060), (.0009, -.0060), (.0009, -.0055), (.0016, -.0054), (.0016, -.0048), (.0009, -.0047), (.0009, .0022), (.0024, .0030), (.0024, .0076), (.0022, .0078), (.0018, .0078), (.0018, .0070), (0, .0070)], n=32), turn([(0, -.0086), (.0007, -.0084), (.0013, -.0079), (.0016, -.0071), (.0013, -.0062), (.0009, -.0057), (0, -.0055)], n=28)) - U([cyl((-.005, 0, .0046), (.005, 0, .0046), .0006, n=12), cyl((0, 0, .0042), (0, 0, .0080), .0008, n=12)])
j('injector_plunger', 'Needle and plunger', [(ndl, 'machined')], fits='injector_nozzle', fn='When the coil is on, the iron plunger jumps up a fraction of a millimeter, the ball at its tip leaves the seat, and fuel sprays.', note=SAME)
j('injector_spring', 'Injector spring', [(spring_wire(.0014, .00028, .0071, .0186, 10, n=6, seg=14), 'steel')], fits='injector_plunger', fn='Snaps the needle shut as soon as the current stops.', note=SAME)
bob = turn([(.0038, .0032), (.0060, .0032), (.0060, .0042), (.0044, .0042), (.0044, .0174), (.0060, .0174), (.0060, .0184), (.0038, .0184)], n=36)
q = [(.0044, .0043)] + [p for k in range(10) for p in ((.0055, .0043 + k * .0013), (.0058, .0043 + k * .0013 + .00065), (.0055, .0043 + k * .0013 + .00126))] + [(.0044, .0173)]
j('injector_coil', 'Injector coil', [(bob, 'black'), (turn(q, n=28), 'copper')], fits='injector_shell', fn='Copper winding on a plastic reel. Its resistance is 13.4 to 14.2 ohms at 20 °C.', note='The resistance is published. ' + SAME)
cor = turn([(.0018, .0080), (.0030, .0080), (.0037, .0092), (.0037, .0186), (.0061, .0186), (.0061, .0198), (.0037, .0198), (.0037, .0486), (.0034, .0488), (.0034, .0508), (.0042, .0511), (.0043, .0516), (.0042, .0521), (.0036, .0530), (.0030, .0530), (.0026, .0525), (.0026, .0387), (.0018, .0343)], n=40)
j('injector_core', 'Core and inlet tube', [(cor, 'machined')], fits='injector_shell injector_body', fn='Fixed iron core the plunger is pulled up to. Fuel flows down through it; the groove at the top holds the O-ring.', note=SAME)
adj = turn([(.0010, .0187), (.0016, .0187), (.00178, .0191), (.00178, .0338), (.0016, .0342), (.0010, .0342)], n=24) - box((.0015, 0, .0265), (.0024, .0005, .03))
j('injector_adjuster', 'Spring adjuster', [(adj, 'brass')], fits='injector_core', fn='Pressed in at the factory to set the spring’s force, and with it the dose.', note=SAME)
s_, pn = socket_(2, W_, T_, back=.0035, deep=DP, wall=.0014, r=.0024)
mould = U(turn([(.0038, .0199), (.0061, .0199), (.0061, .0238), (.0068, .0238), (.0068, .0382), (.0064, .0388), (.0047, .0388), (.0047, .0485), (.0045, .0487), (.0038, .0487)], n=48),
          M.batch_hull([put(bar(rr(T_, W_, .0024), -DP - .0035, -DP - .0012), TS), box((.0050, 0, .0325), (.0030, .0112, .0086))]) - cyl((0, 0, 0), (0, 0, .06), .0055, n=36), put(s_, TS))
mould -= U([M.batch_hull([cyl((0, s * .0060, z), (0, s * .0080, z), .0014, n=16) for z in (.0283, .0338)]) for s in (-1, 1)])      # long hollow in each side
j('injector_body', 'Moulded body and socket', [(mould, 'blue'), (put(pn, TS), 'brass')], fits='injector_shell injector_core', fn='Plastic cast round the coil, with the two-pin socket at its side.', note=SAME + ' The socket sits just under the rail, 46 degrees up and turned away from the V (NCF209E EG-67, RM915E 11-50). Colour and width of the socket by eye.')
fr_ = U(turn([(.0020, .0490), (.00255, .0490), (.00255, .0506), (.0020, .0506)], n=28), turn([(0, .0412), (.0016, .0412), (.0020, .0417), (.0020, .0424), (0, .0424)], n=24), [box((.0019 * math.cos(a), .0019 * math.sin(a), .0457), (.0006, .0006, .0076), rot('z', math.degrees(a))) for a in np.arange(6) * math.pi / 3], [turn([(.0016, z), (.0021, z), (.0021, z + .0004), (.0016, z + .0004)], n=24) for z in np.arange(.0434, .0488, .0014)])
j('injector_filter', 'Filter basket', [(fr_, 'aged'), (turn([(.0015, .0419), (.0017, .0419), (.0018, .0496), (.0016, .0496)], n=24), 'filter')], fits='injector_core', fn='Fine mesh that catches the last bits of dirt before the needle.', note=SAME)
j('injector_grommet', 'Injector grommet', [(turn([(.0048, .0389), (.0066, .0389), (.0068, .0393), (.0068, .0404), (.0063, .0410), (.0063, .0419), (.0068, .0425), (.0068, .0437), (.0064, .0443), (.0048, .0443)], n=40), 'rubber')], fits='injector_core injector_body', fn='Rubber collar under the rail’s cup. It centers the injector and damps its ticking.', note='Ribbed collar follows Toyota’s drawings (RM915E 11-50, NCF209E EG-67). Size scaled with the injector.')
j('injector_oring', 'Injector O-ring', [(oring(.00438, .00100, 1., n=40, k=12).translate([0, 0, .0488]), 'rubber')], fits='injector_core rail_r rail_f', flex='injector_core', fn='Seals the injector in the rail’s cup. Always fitted new, wetted with a little fuel.', note='Size scaled with the injector.')
near = put(turn([(0, .02), (.0078, .02), (.0078, .0440), (.0092, .0444), (.0092, .06), (0, .06)], n=36), inv(TS))      # room for the injector and the rail's cup
hp = [(m - near, t) for m, t in harness_plug(2, W_, T_, DP, wall=.0014, r=.0024, body=.0100, lead=.0085, bend=-.0025)]
away = [IN[N.index(n)][:3, :3] @ SD_ for n in N]                                    # the way each plug comes off
TB = xf((TS[0, 3] * KI, 0, up(TS[2, 3])), TS[:3, :3])
L('injector_connector', 'Injector connector', 'fuel', [(m.scale([KI] * 3), t) for m, t in hp], [T @ TB for T in IN], out=[M_ + IU(bank(n)) * UPS['injector_body'] * KI + d * .040 for n, d in zip(N, away)], via=[.0150, [d * .015 + V(bank(n) * .0300, 0, .0100) for n, d in zip(N, away)], [d * .015 + V(bank(n) * .0300, 0, .110) for n, d in zip(N, away)]], fits='injector_body', fn='The harness end that plugs into each injector.', note='It follows the socket: outward and up. Shape by eye. Wires are cut short here.')

# ---- order ---------------------------------------------------------------------------------------------------------
step('fuel', ['fuel_clamp'], 'Release the fuel pressure first, with the pump relay out and the engine run until it stops. Then unclip the clamp on the hose connector.', back='Snap the clamp back over the connector.', care='No flames or sparks. Let the engine cool.', src='RM915E 11-49')
step('fuel', ['fuel_connector'], 'Squeeze the connector’s two sides and pull it off by hand. Catch the fuel that runs out, and bag the open end.', back='Push the connector on until it clicks, then pull to check it holds.', care='No tools on the connector, and do not twist the nylon tube.', src='RM915E 11-50')
step('fuel', ['pulsation_damper', ('union_gasket', [0])], 'Unscrew the pulsation damper from the end of the rear rail and take its outer washer.', back='Fit the damper with two new washers, one on each side of the pipe’s eye.', tool='22 mm wrench', torque=(33, ''), src='RM915E 11-58, 11-59')
step('fuel', ['union_bolt', ('union_gasket', [2])], 'Unscrew the union bolt from the end of the front rail and take its outer washer.', back='Fit the union bolt with two new washers.', tool='17 mm socket', torque=(33, ''), src='RM915E 11-58, 11-59')
step('fuel', ['fuel_pipe_bolt'], 'Unscrew the bolt of the pipe’s bracket.', back='Bolt the bracket to the manifold.', tool='12 mm socket', torque=(20, ''), src='RM915E 11-58, 11-59')
step('fuel', ['fuel_pipe'], 'Lift the fuel pipe away.', back='Hold the pipe’s eyes against the ends of the rails, with a new washer behind each.', src='RM915E 11-58')
step('fuel', [('union_gasket', [1, 3])], 'Take the two inner washers off the rails.', back='Put a new washer on the end of each rail.', src='RM915E 11-58')
step('fuel', ['injector_connector'], 'Pull the connector off each injector.', back='Push each connector on until it clicks.', src='RM915E 11-58')
step('fuel', ['rail_bolt'], 'Unscrew the two bolts of each rail.', back='Fit two bolts to each rail, then check that every injector still turns freely.', tool='10 mm socket', torque=(10, ''), src='RM915E 11-58')
step('fuel', ['rail_r', 'rail_f'], 'Pull each rail off with both ends at the same time. On the car the injectors come up with it; here they stay in place for a moment.', back='Lower each rail over its three injectors, both ends together.', care='Do not drop the injectors.', src='RM915E 11-58')
step('fuel', ['injector_oring', 'injector_grommet', 'injector_filter', 'injector_body', 'injector_adjuster', 'injector_core', 'injector_coil', 'injector_spring', 'injector_plunger', 'injector_stop', 'injector_shell', 'injector_nozzle', 'injector_cap'],
     'Twist each injector back and forth and draw it out. Take off its O-ring and grommet. The rest of the injector is shown opened; in service it stays closed.', back='Fit a new O-ring, wet it with a little fuel, and twist each injector into the rail. It must turn smoothly; if not, the O-ring is pinched.', care='New O-rings every time, and never engine oil on them.', src='RM915E 11-50, 11-58')
step('fuel', ['injector_insulator', 'rail_spacer'], 'Pick the six insulators out of the manifold and lift off the four rail spacers.', back='Set the spacers on their posts and press a new insulator into each boss.', src='RM915E 11-57')
step('fuel', ['intake_nut', 'intake_bolt_long', 'intake_bolt_short'], 'Loosen the nine bolts and two nuts a little at a time, then take them out.', back='Tighten bolts and nuts in several passes, from the middle outward.', tool='12 mm socket', torque=(15, ''), care='Tighten the bolts and nuts of the water outlet again afterwards.', src='RM915E 14-198, 14-203')
step('fuel', ['intake_washer'], 'Take the two plate washers off the studs.', back='Put a plate washer on each stud.', src='RM915E 14-203')
step('fuel', ['intake_manifold', 'plenum_stud', 'intake_nipple', 'passage_part'], 'Lift the manifold straight up out of the valley. The two studs for the plenum, the heater nipple and the screw-in part stay in it.', back='Lower the manifold over the two studs in the heads.', src='RM915E 14-198')
step('fuel', ['intake_gasket_r', 'intake_gasket_f'], 'Take off both gaskets and cover the open ports.', back='Lay a new gasket on each head.', care='Their timing ends also seal the water outlet, so that has to come off first.', src='RM915E 14-154')

for i_, b_ in dict(intake_manifold='manifold', intake_gasket_r='gasket_1', intake_gasket_f='gasket_2', intake_bolt_long='manifold_bolt', intake_bolt_short='manifold_bolt', intake_washer='manifold_washer', intake_nut='manifold_nut', rail_r='rail_1', rail_f='rail_2', fuel_pipe='crossover', pulsation_damper='damper', fuel_pipe_bolt='crossover_bolt').items():
    PIECE[i_]['book'] = 'fuel/' + b_                                                # the same piece under its name in data/engine/fuel.json

# These screws are turned about their own axis until their thread runs in step with the hole or stud they sit on.
mesh_up(__name__, only='intake_bolt_short intake_nut plenum_stud rail_bolt union_bolt pulsation_damper fuel_pipe_bolt')
PIECE['intake_bolt_short']['at'][3] = PIECE['intake_bolt_short']['at'][3] @ spin_(math.radians(10))      # as far as the play of the thread lets it, so that a corner of its hexagon stays off the head


def moves(say=print):
    """Follow the fuel, the air and the coolant through the finished parts. Returns what does not work."""
    bad = []
    # fuel: from the end of the hose, through the rear eye into the rear rail, over the arch into the front rail, down to each injector. The O-rings and the injectors shut the cups, the washers the eyes.
    grown = lambda T: put(washer(.00605, .0099, GK + .00006, n=40).translate([0, 0, -.00003]), T)
    shut = [cyl(ip(bank(n), CY[n], .0585), ip(bank(n), CY[n], .0614), .0067, n=40) for n in N]
    solid_ = U([m for i in ('fuel_pipe', 'rail_r', 'rail_f', 'union_bolt', 'pulsation_damper') for m in stands(i)], [grown(T) for T in WG], shut)
    tail = end_ + dr * .0235
    lo, hi = np.array(solid_.bounding_box()[:3]) - .004, np.array(solid_.bounding_box()[3:]) + .004
    r_ = rooms(solid_ + cyl(tail, tail + dr * .003, .0045, n=20), lo, hi)
    start = tail - dr * .010
    if r_.of(start) is None:
        bad.append('the end of the fuel pipe is not hollow')
    for b, nm in ((1, 'rear'), (-1, 'front')):
        if not r_.same(start, tb(b) + V(0, CY[ROW[b][1]] + .02, 0)):
            bad.append(f'no fuel reaches the {nm} rail')
    n_ = sum(r_.same(start, ip(bank(n), CY[n], .0632)) for n in N)
    if n_ < 6:
        bad.append(f'fuel reaches only {n_} of the six injectors')
    if r_.same(start, lo + .001):
        bad.append('fuel leaks into the open')
    # air and coolant through the manifold
    man = stands('intake_manifold')[0]
    shut = [cyl(ip(bank(n), CY[n], up(-.0045)), ip(bank(n), CY[n], up(-.0012)), .0090, n=32) for n in N] + [cyl(SW - V(0, 0, .0020), SW + V(0, 0, .0020), .0120, n=32), cyl(V(*NIP) + V(0, .0005, 0), V(*NIP) - V(0, .0018, 0), .0125, n=32)]      # the insulators under the injectors, the screw-in part, the nipple
    bb = np.array(man.bounding_box())
    ring_ = lambda b: CS.batch_boolean([o.offset(.0032, m3.JoinType.Round, 2., 40) - o.offset(.0014, m3.JoinType.Round, 2., 40) for o in [J.port(b, n) for n in ROW[b]] + [J.window(b, 'clutch')]], m3.OpType.Add)
    hall = U(man, shut, *[prism(b, CS.square([.3, .8], True), -.20, GT - .0004) + prism(b, ring_(b), GT - .0005, GT + .00004) for b in (1, -1)])      # closed below, and only the rubber of the gaskets touches the manifold
    air = rooms(hall, bb[:3] - .002, [*(bb[3:5] + .002), FZ - 5e-5])
    ducts = [air.of(TOPC(n) + V(0, 0, FZ - .010)) for n in N]
    if None in ducts or len(set(ducts)) < 6:
        bad.append('the six air passages are not separate')
    for n, d in zip(N, ducts):
        if d != air.of(spot(bank(n), CY[n], -.004, GT + .004)):
            bad.append(f'air does not get through to cylinder {n}')
    mid = [spot(b, y, -.0078, GT + .004) for b, y in ((1, -.01275), (-1, -.04955))]
    if not (air.same(*mid) and air.same(mid[0], V(*NIP) + V(0, .010, 0))):
        bad.append('coolant does not get across to the other bank and to the heater')
    open_ = air.of([XC, .311, FZ - .004])
    if open_ in ducts:
        bad.append('air leaks in')
    if air.of(mid[0]) in ducts or air.of(mid[0]) == open_:
        bad.append('coolant leaks')
    area = lambda i: air.parts[i].volume() * 1e6
    say('  fuel reaches %d of 6 injectors; air passages of %s cm3; coolant passage %.0f cm3' % (n_, ', '.join('%.0f' % area(d) for d in ducts if d is not None), area(air.of(mid[0])) if air.of(mid[0]) is not None else 0))
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'works')
