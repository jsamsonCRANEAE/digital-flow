"""Fuel: the lower intake manifold with its gaskets, the two fuel rails and what joins them, and six injectors opened up."""
from kit import *
from fittings import *
import engine as EN
from core import CY, split
import joints as J
from joints import spot, FN, FU, ZIG, TOPR, TOPY, TOPC, FZ, GT, PLB
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('fuel', 'Lower intake manifold, fuel rails and injectors', 'The lower manifold sits in the valley between the banks and leads air from the plenum to the six intake ports. Two rails hold fuel at about 3 bar over six electric valves, which spray it onto the back of the intake valves.',
    note='Seen from above, the pipe that joins the two rails goes round the transmission end, as in Toyota’s drawing (RM915E 11-57). An injector is sealed for life; it is opened here to show how it works.')

XC = EN.XC
N = [1, 3, 5, 2, 4, 6]
bank = EN.bank_of
ROW = {1: [5, 3, 1], -1: [6, 4, 2]}                                                 # each bank from the transmission end
LEAN = math.radians(15)                                                             # injectors lean in at the top, so they aim at the back of the valves
UX, UZ = math.sin(LEAN), math.cos(LEAN)
IU = lambda b: V(-b * UX, 0, UZ)                                                  # injector axis, tip to rail
ip = lambda b, y, l=0.: V(XC + b * .0767, y, .7642) + IU(b) * l
SEATH = {k: .7720 if k in (1, 4, 6, 7, 9) else .7590 if k > 9 else .7700 for k in J.HEADBOLTS}   # height each head or nut sits at
at_ = lambda ks: [(*J.HEADBOLTS[k][0][:2], SEATH[k]) for k in ks]
LONG, SHORT, STUDS = at_((1, 4, 6, 7, 9)), at_((3, 5, 8, 10)), at_((2, 11))
POST = [(XC + .0450, .2350, 1), (XC + .0450, .1238, 1), (XC - .0450, .1675, -1), (XC - .0450, .0552, -1)]
PZ, FOOT = .7850, .8003                                                             # top of the rail posts, underside of the rails' feet
CLIP, CLZ = (XC - .0300, -.0240), .7890                                                         # bolt that holds the fuel pipe
NIP = (XC + .0020, -.0560, .7725)                                                   # heater pipe's nipple on the coolant passage
M_ = V(0, 0, .105)                                                                  # how far the manifold rises in the exploded view; what sits on it rises with it
tr = lambda b: V(*[float(c) for c in ip(b, 0, .0588)])                              # rail axis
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
    top = [t + V(0, 0, z0), t + V(b * .0010, 0, .7975), V(t[0] + b * .0115, y(.30), .7820)]
    if k == 0:                                                                      # the upper path stays clear of the injector's seat, then opens into the notch the spray goes through
        return stube([*top, spot(b, y(.70), -.0065, .0330), spot(b, y1, -.0035, .0180), spot(b, y1, .0045, .0070), spot(b, y1, e, h1)], [r + grow for r in (r0, r0, .0170, .0135, .0108, .0100, r1)], 4)
    end = spot(b, y1, e)
    return stube([*top, V((t[0] + end[0]) / 2 + b * .0030, y(.65), .7650 + e * .3), end + FN(b) * .0130, end + FN(b) * h1], [r + grow for r in (r0, r0, (r0 + rm) / 2, rm, (rm + r1) / 2, r1)], 4)


ARCH = lambda h: [spot(1, -.01275, h - .0078, -.0100), spot(1, -.01275, h - .0078, .0100), V(XC + .0370, -.0207, .7655 + h * .8), V(XC, -.0310, .7725 + h * .55), V(XC - .0370, -.0414, .7655 + h * .8), spot(-1, -.04955, h - .0078, .0100), spot(-1, -.04955, h - .0078, -.0100)]      # coolant passage across the valley
flange = [splate([(e, u) for e, u in max(J.side(b, 'manifold').to_polygons(), key=len)], -.0010, .0105, 'xy', .0018).at(spot(b, J.MID[b]), J.frame_(b)[:3, :3]) for b in (1, -1)]
c = join([way(n, k, .8000, -.0010, .0036) for n in N for k in range(3)], k=.004)
c = join(c, flange, k=.006)
c = join(c, [stube(ARCH(h), .0117, 4) for h in (-.0080, .0080)], k=.005)
c = join(c, [scyl(ip(bank(n), CY[n], -.0120), ip(bank(n), CY[n], .0120), .0140, .0124, e=.0008) for n in N], k=.004)
c = join(c, scyl((*CLIP, .7600), (*CLIP, CLZ + .0010), .0100, .0082, e=.0006), scyl((NIP[0], -.0330, NIP[2]), NIP, .0125, .0118, e=.0010), k=.005)
c = join(c, splate(FP, .7950, .8080, 'xy', .0012, -.0006), k=.005)
c = join(c, [scyl((*p, .7820), (*p, .8000), .0085, .0098) for p in PLB], [scyl((x, y, z - .0420 if z > .7710 else z - .0150), (x, y, z + .001), .0108, .0098, e=.0006) for x, y, z in LONG + SHORT + STUDS],
         [scyl((x, y, .7280), (x, y, PZ + .001), .0094, .0078, e=.0006) for x, y, b in POST], k=.003)
c = cut(c, join([way(n, k, .8200, -.0060) for n in N for k in range(3)], [stube(ARCH(h), .0080, 4) for h in (-.0080, 0, .0080)], k=.0004), k=.0015)
low = cast(c, h=.0019, tol=.00016)
low = EN.thin(low, 13500)
low = low.trim_by_plane([0, 0, -1], -FZ)
for b in (1, -1):
    low = low.trim_by_plane(FN(b).tolist(), float(FN(b) @ spot(b, 0, 0, GT)))
prism = lambda b, cs_, h0, h1: put(cs_.extrude(h1 - h0).translate([0, 0, h0]), J.frame_(b))      # an outline of the joint, from h0 to h1 above it
low -= U([cyl(TOPC(n) + V(0, 0, .8000), TOPC(n) + V(0, 0, .83), TOPR, n=56) for n in N], [turn([(0, -.0008), (TOPR, -.0008), (TOPR + .0009, .0001), (0, .0001)], TOPC(n) + V(0, 0, FZ), n=56) for n in N], [prism(bank(n), J.port(bank(n), n), -.004, .0080) for n in N], [prism(b, J.window(b, 'clutch'), -.004, .0070) for b in (1, -1)],
         [cyl((x, y, z), (x, y, z + .025), .0107, n=36) for x, y, z in LONG + SHORT + STUDS], [cyl((x, y, PZ), (x, y, PZ + .012), .0100, n=32) for x, y, b in POST], cyl((*CLIP, CLZ), (*CLIP, .8060), .0106, n=32),
         cyl(NIP, V(*NIP) - V(0, .02, 0), .02, n=24), turn([(0, -.03), (.0060, -.03), (.0060, -.0105), (.0072, -.0100), (.0072, -.0004), (.0076, 0), (.0076, .01), (0, .01)], NIP, (0, -1, 0), 32))
HB_ = [cyl((x, y, .70), (x, y, .82), .0043, n=28) for x, y, z in LONG + SHORT + STUDS] + [turn([(0, z - .0005), (.0043, z - .0005), (.0050, z + .0002), (0, z + .0002)], (x, y, 0), n=28) for x, y, z in LONG + SHORT + STUDS]
bored = [turn([(0, .0030), (.0082, .0030), (.0082, .0112), (.0090, .0121), (.0090, .03), (0, .03)], ip(bank(n), CY[n]), IU(bank(n)), 40) + turn([(0, -.022), (.0048, -.022), (.0048, .0026), (.0052, .0031), (0, .0031)], ip(bank(n), CY[n]), IU(bank(n)), 28) for n in N]
TAP = [put(taphole(.010, .0170, n=14), xf((*p, FZ))) for p in PLB] + [put(taphole(.006, .0150, n=12), xf((x, y, PZ))) for x, y, b in POST] + [put(taphole(.008, .0120, n=12), xf((*CLIP, CLZ)))]
low -= U(HB_, bored, TAP, [cyl(ip(bank(n), CY[n], .0125), ip(bank(n), CY[n], .05), .0104, n=32) for n in N])
skin = [box((XC, .13, FZ), (.2, .5, .0010))] + [prism(b, CS.square([.2, .6], True), GT - .0005, GT + .0005) for b in (1, -1)]
skin += [cyl((x, y, z - .0004), (x, y, z + .001), .0106, n=24) for x, y, z in LONG + SHORT + STUDS] + [cyl((x, y, PZ - .0004), (x, y, PZ + .001), .0095, n=24) for x, y, b in POST] + [turn([(0, .0028), (.0088, .0028), (.0088, .02), (0, .02)], ip(bank(n), CY[n]), IU(bank(n)), 32) for n in N]
bright, rough = split(low, U(skin))
at_m = V(XC, .1255, FZ)
own = lambda g, T: [(put(m, inv(T)), t) for m, t in g]
TM = xf(at_m)
L('intake_manifold', 'Lower intake manifold', 'fuel', own([(m.trim_by_plane([0, 0, -1], -FZ).trim_by_plane(FN(1).tolist(), float(FN(1) @ spot(1, 0, 0, GT + 2e-6))).trim_by_plane(FN(-1).tolist(), float(FN(-1) @ spot(-1, 0, 0, GT + 2e-6))), t) for m, t in slim([(rough, 'alu_rough'), (bright, 'machined')], .68)], TM), [TM], out=M_, fits='plenum_stud intake_nipple',
  fn='One aluminum casting with six separate air passages. They start as six round openings under the plenum and end as three rounded ports on each head. The injectors sit in the small bosses. A coolant passage at the transmission end joins the two heads.',
  note='From Toyota’s drawings: round openings, bolt places and rail posts scaled from the view from above (RM915E 14-203); the 30 degree slope of its two faces and the coolant passage from the section (NCF209E EG-64); the shape of the ports and windows from the heads’ side view (RM917E 14-43). Heights are fitted to the van model and wall thickness is by eye.')
nip = turn([(.0064, -.0095), (.0072, -.0095), (.0073, 0), (.0085, .0002), (.0085, .0190), (.0095, .0200), (.0095, .0215), (.0088, .0230), (.0085, .0250), (.0080, .0262), (.0064, .0262)], n=40)
L('intake_nipple', 'Heater hose nipple', 'fuel', [(nip, 'steel')], [xf(NIP, P_)], out=M_ + V(0, -.040, 0), fits='intake_manifold', fn='Hot coolant leaves here for the heater in the cabin.', note='Drawn on NCF209E EG-64 and EG-60. Sizes by eye.')

# gaskets: local x up the slope, y along the engine, z out of the head
for b, tag, nm in ((1, 'r', 'rear'), (-1, 'f', 'front')):
    grow = lambda c_, d: c_.offset(d, m3.JoinType.Round, 2., 40)
    open_ = [J.port(b, n) for n in ROW[b]] + [J.window(b, 'timing'), J.window(b, 'clutch')]
    holes = [pol2((np.linalg.inv(J.frame_(b)) @ [*p, 1])[:2], .0046, 24) for D in (J.HEADBOLTS, J.OUTLETBOLTS) for p, kind, q in D.values() if q == b]
    sheet = J.edge(b) - CS.batch_boolean([grow(o, .0008) for o in open_] + holes, m3.OpType.Add)
    bead = (CS.batch_boolean([grow(o, .0032) - grow(o, .0014) for o in open_], m3.OpType.Add) ^ J.edge(b)) - CS.batch_boolean(holes, m3.OpType.Add)
    g = sheet.extrude(GT * .60).translate([0, 0, GT * .20])
    TG = J.frame_(b)
    L(f'intake_gasket_{tag}', f'Intake manifold gasket, {nm} bank', 'fuel', [((g - bead.extrude(GT)).simplify(5e-5), 'steel'), (bead.extrude(GT).simplify(5e-5), 'rubber')], [TG], out=V(0, 0, .040), fn='Seals the three ports and the coolant windows between manifold and head. Its timing end also seals the water outlet.', src='der',
      note='Edge, ports, windows and holes are scaled from Toyota’s side view of the heads (RM917E 14-43) on the 105.5 mm between cylinders. Steel with rubber along the edges: NCF209E EG-64. Thickness by eye.')

L('intake_bolt_long', 'Intake manifold bolt, long', 'fuel', [(screwbolt(.008, .0640, threaded=.0200, n=14), 'dark_steel')], [xf(p) for p in LONG], out=M_ + V(0, 0, .066), thread=(.008, .00125, .018), fn='Clamps the manifold to the heads. The long ones stand along the inner edge.', note='Published: nine bolts in all, 15 N·m (RM915E 14-203). Places scaled from that page. M8 matches the studs (RM917E 14-43). Lengths by eye.')
L('intake_bolt_short', 'Intake manifold bolt, short', 'fuel', [(screwbolt(.008, .0360, threaded=.0200, n=14), 'dark_steel')], [xf(p) for p in SHORT], out=M_ + V(0, 0, .066), thread=(.008, .00125, .018), fn='Clamps the manifold to the heads.', note='See the long bolt.')
L('intake_washer', 'Plate washer', 'fuel', [(washer(.0043, .0092, .0018), 'steel')], [xf(p) for p in STUDS], out=M_ + V(0, 0, .030), fn='Spreads the load of the nut.', note='Two, as Toyota lists (RM915E 14-203). Size by eye.')
L('intake_nut', 'Intake manifold nut', 'fuel', [(hexnut(.008, af=.012, h=.0072, n=20), 'dark_steel')], [xf((x, y, z + .0018)) for x, y, z in STUDS], out=M_ + V(0, 0, .050), thread=(.008, .00125, .012), fn='Two of the eleven fastenings are nuts on studs, so the manifold finds its place by itself.', note='Published: two nuts, 15 N·m (RM915E 14-203), on M8 studs (RM917E 14-43). Hexagon and height by eye.')
ps = U(thread(.010, .00125, -.0165, -.0010, 14), turn([(0, -.0015), (.0044, -.0015), (.0050, -.0005), (.0050, .0040), (.0044, .0050), (0, .0050)], n=22), thread(.010, .00125, .0110, .0290, 14), cyl((0, 0, .004), (0, 0, .0115), .0045, n=20))
L('plenum_stud', 'Plenum stud', 'fuel', [(ps, 'steel')], [xf((*PLB[i], FZ)) for i in (0, 3)], out=M_ + V(0, 0, .045), thread=(.010, .00125, .0165), fits='intake_manifold', fn='The plenum is held by two studs with nuts at the ends and two bolts between.', note='Published: two nuts and two bolts (RM915E 14-149). Places scaled from RM915E 14-203. Size by eye.')

# ---- rails -------------------------------------------------------------------------------------------------------
RY = {1: (-.0050, .3055), -1: (-.0430, .2665)}          # ends of each rail, scaled from RM915E 14-203: port toward the transmission, cap toward the timing belt
RR = .0094
for b, tag, nm, more in ((1, 'r', 'rear', 'This one takes the fuel in, so the pulsation damper sits on its end.'), (-1, 'f', 'front', 'It is fed from the rear rail through the pipe.')):
    c0, (y0, y1) = tr(b), RY[b]
    YA = lambda y: c0 + V(0, y, 0)
    rib = M.batch_hull([box(YA((y0 + y1) / 2) + IU(b) * d, (w, y1 - y0 - .026, .0020), np.column_stack([np.cross([0, 1, 0], IU(b)), [0, 1, 0], IU(b)])) for d, w in ((RR - .003, .0110), (RR + .0006, .0064))])
    m = [cyl(YA(y0 + .010), YA(y1 - .004), RR, n=44), rib, turn([(0, 0), (.0112, 0), (.0122, .0010), (.0122, .0150), (.0112, .0162), (RR, .0175), (0, .0175)], YA(y0), (0, 1, 0), 44)]
    m += [turn([(RR - .001, 0), (RR + .0006, .0003), (RR + .0006, .0027), (RR - .001, .0030)], YA(y), (0, 1, 0), 44) for y in (y0 + .1000, y0 + .1045, y1 - .0900)]
    for n in ROW[b]:
        p, u = ip(b, CY[n]), IU(b)
        if b > 0:
            m.append(turn([(0, .0446), (.0086, .0446), (.0092, .0452), (.0092, .0500), (.0098, .0560), (0, .0560)], p, u, 40))
        else:
            m.append(put(bar(rr(.0188, .0200, .0026), .0446, .0570, .0006), xf(p, z=u, x=(u[2], 0, -u[0]))))
    for x, y, q in POST:
        if q == b:
            foot = M.batch_hull([cyl((x, y, FOOT), (x, y, FOOT + .0040), .0088, n=32), box((x + b * .0100, y, FOOT + .0020), (.0040, .0180, .0040))])
            rise = M.batch_hull([box((x + b * .0100, y, FOOT + .0020), (.0040, .0180, .0040)), box(YA(y) - IU(b) * .0045 - V(b * .0035, 0, 0), (.0050, .0180, .0040))])
            web_ = M.batch_hull([box(YA(y) + V(0, 0, -.004), (.0100, .0190, .004)), box((x + b * .0115, y, FOOT + .0018), (.0030, .0180, .0036))])
            m += [foot, rise, web_]
    m = U(m)
    m -= U(cyl(YA(y0 + .004), YA(y1 - .0075), .0064, n=32), cyl(YA(y1 - .0080), YA(y1 + .01), .0078, n=32), [cyl(ip(b, CY[n], .0400), ip(b, CY[n], .0588), .0028, n=20) for n in ROW[b]],
           [turn([(0, .040), (.0075, .040), (.0075, .0446), (.0066, .0456), (.0066, .0532), (0, .0532)], ip(b, CY[n]), IU(b), 36) for n in ROW[b]], [cyl((x, y, .79), (x, y, .82), .0034, n=24) for x, y, q in POST if q == b],
           [cyl((x, y, FOOT + .0040), (x, y, .83), .0092, n=28) for x, y, q in POST if q == b], place(taphole(.012, .0150, n=18), YA(y0), np.column_stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]])))
    end = [cyl(YA(y0 - .0001), YA(y0 + .0005), .0124, n=32)] + [turn([(0, .044), (.0100, .044), (.0100, .0451), (.0070, .0451), (.0070, .054), (0, .054)], ip(b, CY[n]), IU(b), 32) for n in ROW[b]]
    m1, m0 = split(m, U(end))
    cap = turn([(0, 0), (.0068, 0), (.0078, .0008), (.0078, .0070), (.0086, .0074), (.0086, .0092), (.0078, .0098), (.0040, .0098), (.0036, .0086), (0, .0086)], YA(y1 - .0078), (0, 1, 0), 36)
    TR = xf(YA(CY[ROW[b][1]]), z=IU(b), x=(IU(b)[2], 0, -IU(b)[0]))
    L(f'rail_{tag}', f'Fuel rail, {nm} bank', 'fuel', own([(m0.simplify(4e-5), 'alu'), (m1.simplify(5e-5), 'machined'), (cap, 'steel')], TR), [TR], out=M_ + IU(b) * .300, via=[IU(b) * .06], fits='injector_oring injector_core pulsation_damper union_bolt',
      fn='A tube full of fuel at about 3 bar, with a cup over each injector. ' + more, note=('Toyota calls it the fuel delivery pipe. Round cups and two feet' if b > 0 else 'Toyota calls it fuel delivery pipe No. 2. Square cups and two feet') + ' follow its drawing (RM915E 11-57). Length, place along the engine and the spots of its bolts are scaled from RM915E 14-203; other sizes by eye. Fuel pressure of 304 to 343 kPa is published.')
sp = turn([(.0033, 0), (.0058, 0), (.0062, .0004), (.0062, .0125), (.0052, .0133), (.0052, FOOT - PZ), (.0033, FOOT - PZ)], n=32)
L('rail_spacer', 'Rail spacer', 'fuel', [(sp, 'plastic')], [xf((x, y, PZ)) for x, y, b in POST], out=M_ + V(0, 0, .022), fn='Stands between manifold and rail and keeps engine heat out of the fuel.', note='Shape follows Toyota’s drawing by eye.')
L('rail_bolt', 'Fuel rail bolt', 'fuel', [(screwbolt(.006, .0330, threaded=.0150, n=18), 'dark_steel')], [xf((x, y, FOOT + .0040)) for x, y, b in POST], out=[M_ + V(0, 0, .055) + IU(b) * .29 for x, y, b in POST], via=[V(0, 0, .050)], thread=(.006, .001, .0135), fn='Two bolts hold each rail down on the injectors.', note='Two per rail and the torque are Toyota’s. Size by eye.')

# ---- pipe between the rails, damper, union bolt --------------------------------------------------------------------
GK = .0012                                                                          # sealing washer
EYE = .0120
eye = {b: tr(b) + V(0, RY[b][0] - GK - EYE / 2, 0) for b in (1, -1)}
over = [eye[1] + V(-.002, 0, .010), eye[1] + V(-.007, -.002, .0175), V(XC + .040, -.0290, .8400), V(XC + .010, -.0460, .8395), V(XC - .025, -.0545, .8370), eye[-1] + V(.010, -.0015, .0150), eye[-1] + V(.004, 0, .0095)]
feed = [eye[1] + V(-.009, 0, -.004), eye[1] + V(-.0200, -.0100, -.0130), V(XC + .0280, -.0375, .7995), V(XC, -.0430, .7990), V(CLIP[0], -.0450, .7985), V(XC - .0400, -.0540, .7985), V(XC - .0410, -.0720, .7985)]
tubes = pipe(over, .0040, 16, 5) + pipe(feed, .0040, 16, 5)
end_ = np.array(feed[-1])
dr = (np.array(feed[-1]) - np.array(feed[-2])) / np.linalg.norm(np.array(feed[-1]) - np.array(feed[-2]))
tubes += turn([(0, -.001), (.0040, -.001), (.0040, .0080), (.0052, .0086), (.0052, .0098), (.0040, .0104), (.0040, .0230), (.0034, .0240), (0, .0240)], end_, dr, 24)
eyes = U([place(turn([(0, -EYE / 2), (.0106, -EYE / 2), (.0114, -EYE / 2 + .0008), (.0114, EYE / 2 - .0008), (.0106, EYE / 2), (0, EYE / 2)], n=44), eye[b], P_) for b in (1, -1)])
ring_ = U([place(turn([(0, -.007), (.0064, -.007), (.0064, -.0030), (.0078, -.0022), (.0078, .0022), (.0064, .0030), (.0064, .007), (0, .007)], n=36), eye[b], P_) for b in (1, -1)])
joint = U([turn([(.0038, 0), (.0056, 0), (.0050, .0014), (.0042, .0024), (.0038, .0024)], p, d, 24) for p, d in ((eye[1] + V(-.0022, 0, .0110), V(-.25, 0, 1)), (eye[-1] + V(.0022, 0, .0110), V(.25, 0, 1)), (eye[1] + V(-.0098, 0, -.0050), V(-1, -.1, -.72)))])
bore_ = pipe(over, .0028, 10, 5) + pipe([*feed, end_ + dr * .03], .0028, 10, 5)
tab = M.batch_hull([cyl((*CLIP, CLZ), (*CLIP, CLZ + .0026), .0095, n=32), box((CLIP[0], -.0355, CLZ + .0013), (.0150, .0040, .0026))]) + M.batch_hull([box((CLIP[0], -.0355, CLZ + .0013), (.0150, .0040, .0026)), box((CLIP[0], -.0435, CLZ + .0046), (.0130, .0040, .0022))]) - cyl((*CLIP, .77), (*CLIP, .82), .0043, n=24)
TP = xf((XC, 0, .8210), P_)
L('fuel_pipe', 'Fuel pipe', 'fuel', own([(U(tubes, eyes) - U(ring_, bore_), 'steel'), (joint, 'brass'), (tab - tubes, 'steel')], TP), [TP], out=V(0, -.115, 0), via=[V(0, -.030, 0)],
  fn='Brings fuel to the rear rail and carries it across to the front one. The screws at both ends are hollow, so fuel flows through them.', note='Two eyes, the arch between them, the bracket and the tail follow Toyota’s drawing (RM915E 11-57) by eye.')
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
L('fuel_pipe_bolt', 'Fuel pipe bracket bolt', 'fuel', [(screwbolt(.008, .0145, threaded=.0125, n=18), 'dark_steel')], [xf((*CLIP, CLZ + .0026))], out=V(0, -.115, .045), via=[V(0, 0, .030)], thread=(.008, .00125, .0115), fn='Holds the pipe’s bracket on the manifold.', note='Torque is Toyota’s. Size by eye.')

# quick connector on the hose from the tank, with the clip that locks it
TQ = xf(end_ + dr * .0005, z=dr, x=(0, 0, 1))
qc = U(turn([(.0042, .0110), (.0082, .0110), (.0088, .0116), (.0088, .0200), (.0076, .0212), (.0076, .0300), (.0066, .0316), (.0060, .0330), (.0060, .0360), (.0042, .0360)], n=40), rbox((0, 0, .0155), (.0125, .0212, .0070), .0016, 8)) - cyl((0, 0, 0), (0, 0, .0262), .0043, n=28)
qc -= U([box((0, s * .0098, .0155), (.0070, .0030, .0036)) for s in (-1, 1)])
nyl = U(turn([(.0030, .0355), (.0044, .0355), (.0044, .0365), (.0050, .0370), (.0044, .0385), (.0030, .0385)], n=28), pipe([(0, 0, .036), (0, 0, .055), (.004, 0, .075), (.012, 0, .092)], .0046, 18, 6) - pipe([(0, 0, .030), (0, 0, .055), (.004, 0, .075), (.012, 0, .092), (.018, 0, .104)], .0032, 14, 6))
L('fuel_connector', 'Fuel hose connector', 'fuel', [(qc, 'plastic'), (nyl, 'black')], [TQ], out=V(0, -.200, 0), via=[.030], fn='Push-on coupling between the fuel hose from the tank and the pipe on the engine.', note='Follows Toyota’s drawings of the coupling (RM915E 11-50) by eye.')
cl = U(turn([(.0090, .0118), (.0106, .0118), (.0106, .0198), (.0090, .0198)], n=40) - box((-.012, 0, .0158), (.0140, .0150, .03)), [rbox((.0040, s * .0112, .0158), (.0130, .0016, .0070), .0006, 6) for s in (-1, 1)], rbox((.0116, 0, .0158), (.0030, .0100, .0060), .0010, 6))
cl -= rbox((0, 0, .0155), (.0129, .0216, .0074), .0016, 8) + turn([(0, .010), (.00895, .010), (.00895, .022), (0, .022)], n=40)
L('fuel_clamp', 'Fuel pipe clamp', 'fuel', [(cl, 'yellow')], [TQ], out=V(0, -.200, .045), via=[V(0, 0, .025)], flex='fuel_connector', fn='Snap-on lock that keeps the hose connector from being pressed open by accident.', note='Toyota calls it fuel pipe clamp No. 1. Shape and colour by eye.')

# ---- injectors: z = 0 is a point 3 mm below the insulator's seat, +z toward the rail ------------------------------------
IN = [xf(ip(bank(n), CY[n]), np.column_stack([[UZ, 0, bank(n) * UX], [0, 1, 0], IU(bank(n))])) for n in N]
W_, T_, DP = .0135, .0102, .0118
SD_ = V(0, -.995, .100) / math.hypot(.995, .100)
TS = xf(V(0, 0, .0292) + SD_ * .0250, z=SD_, x=(0, 0, 1))                             # mouth of its socket


def j(id, name, geo, up, **k):
    L(id, name, 'fuel', geo, IN, out=[M_ + IU(bank(n)) * up for n in N], via=[.090], **k)


j('injector_insulator', 'Injector insulator', [(turn([(.0048, .0030), (.0078, .0030), (.0081, .0036), (.0081, .0058), (.0076, .0064), (.0050, .0064), (.0048, .0060)], n=40), 'rubber')], .018, fits='intake_manifold', fn='Rubber ring the injector stands on. It keeps vibration out and seals the port.', note='Toyota calls it the injector vibration insulator and replaces it every time. Size by eye.')
j('injector_cap', 'Spray cap', [(turn([(.0031, -.0125), (.0042, -.0125), (.0045, -.0120), (.0045, -.0068), (.0038, -.0066), (.0038, -.0108), (.0031, -.0112)], n=36), 'black')], .040, fits='injector_shell', fn='Plastic lip that protects the spray holes from deposits.', note='By eye.')
seat = turn([(0, -.0105), (.0029, -.0105), (.0029, -.0046), (.00175, -.0046), (.00170, -.0078), (.0006, -.0091), (.0006, -.0096), (.0016, -.0098), (.0016, -.0101), (0, -.0101)], n=32) - U([cyl((x * 1.06, y * 1.06, -.0115), (x, y, -.0099), .00012, n=8) for y, xs in ((.0011, (.00045,)), (.00041, (.00045, .0012)), (-.00041, (.00045, .0012)), (-.0011, (.00045,))) for q in xs for x in (q, -q)])
j('injector_nozzle', 'Nozzle and valve seat', [(seat, 'machined')], .0465, fits='injector_shell injector_plunger', fn='A cone the needle seals on, and below it a thin plate with twelve fine holes that shape the spray.', note='Twelve holes in this pattern: NCF209E EG-67, for the 2002 Camry; not confirmed for the van. Sizes by eye. Toyota’s test is 60 to 73 cubic centimeters in 15 seconds, and no more than one drop in 12 minutes when shut.')
sh = turn([(.0029, -.0104), (.0034, -.0104), (.0037, -.0098), (.0037, .0048), (.0046, .0052), (.0046, .0066), (.0076, .0066), (.0078, .0070), (.0078, .0252), (.0074, .0262), (.0066, .0264), (.0066, .0254), (.0070, .0250), (.0070, .0086), (.0037, .0086), (.0037, .0060), (.0029, .0060)], n=44)
j('injector_shell', 'Injector shell', [(sh, 'steel')], .0540, fits='injector_nozzle injector_body', fn='Steel can around the coil. It carries the magnet’s field round to the plunger and holds the nozzle.', note='By eye.')
j('injector_stop', 'Stop plate', [(washer(.0014, .0036, .0010, n=32).translate([0, 0, .0061]) - box((.0030, 0, .0066), (.0060, .0027, .003)), 'machined')], .0795, fits='injector_plunger', fn='Sets how far the needle can lift.', note='By eye.')
ndl = U(turn([(0, -.0060), (.0012, -.0060), (.0012, .0080), (.0012, .0076), (.0035, .0076), (.0035, .0165), (.0018, .0165), (.0018, .0128), (0, .0128)], n=32), turn([(0, -.0086), (.0007, -.0084), (.0013, -.0079), (.0016, -.0071), (.0013, -.0062), (.0009, -.0057), (0, -.0055)], n=28)) - U([cyl((-.005, 0, .0115), (.005, 0, .0115), .0007, n=12), cyl((0, 0, .0095), (0, 0, .0130), .0008, n=12)])
j('injector_plunger', 'Needle and plunger', [(ndl, 'machined')], .0960, fits='injector_nozzle', fn='When the coil is on, the iron plunger jumps up a fraction of a millimeter, the ball at its tip leaves the seat, and fuel sprays.', note='By eye.')
j('injector_spring', 'Injector spring', [(spring_wire(.0014, .00028, .0129, .0250, 8, n=6, seg=14), 'steel')], .1065, fits='injector_plunger', fn='Snaps the needle shut as soon as the current stops.', note='By eye.')
bob = turn([(.0040, .0092), (.0068, .0092), (.0068, .0101), (.0046, .0101), (.0046, .0226), (.0068, .0226), (.0068, .0235), (.0040, .0235)], n=36)
q = [(.0046, .0102)] + [p for k in range(10) for p in ((.0062, .0102 + k * .00122), (.0065, .0102 + k * .00122 + .0006), (.0062, .0102 + k * .00122 + .00118))] + [(.0046, .0225)]
j('injector_coil', 'Injector coil', [(bob, 'black'), (turn(q, n=28), 'copper')], .1270, fits='injector_shell', fn='Copper winding on a plastic reel. Its resistance is 13.4 to 14.2 ohms at 20 °C.', note='The resistance is published. Shape by eye.')
cor = turn([(.0019, .0168), (.0035, .0168), (.0035, .0237), (.0066, .0237), (.0066, .0252), (.0046, .0252), (.0046, .0461), (.0037, .0464), (.0037, .0490), (.0046, .0493), (.0046, .0520), (.0041, .0530), (.0033, .0530), (.0032, .0402), (.0026, .0398), (.0026, .0332), (.0019, .0328)], n=40)
j('injector_core', 'Core and inlet tube', [(cor, 'machined')], .1360, fits='injector_shell injector_body', fn='Fixed iron core the plunger is pulled up to. Fuel flows down through it; the groove at the top holds the O-ring.', note='By eye.')
adj = turn([(.0010, .0252), (.0017, .0252), (.00188, .0256), (.00188, .0322), (.0017, .0326), (.0010, .0326)], n=24) - box((.0015, 0, .029), (.0024, .0005, .02))
j('injector_adjuster', 'Spring adjuster', [(adj, 'brass')], .1680, fits='injector_core', fn='Pressed in at the factory to set the spring’s force, and with it the dose.', note='By eye.')
s_, pn = socket_(2, W_, T_, back=.0060, deep=DP, wall=.0014, r=.0024)
mould = U(turn([(.0047, .0266), (.0079, .0266), (.0079, .0205), (.0091, .0205), (.0093, .0209), (.0093, .0285), (.0084, .0298), (.0080, .0345), (.0066, .0372), (.0062, .0384), (.0047, .0384)], n=44), M.batch_hull([put(bar(rr(T_, W_, .0024), -.0240, -DP - .0010), TS), box((0, -.0040, .0305), (.0110, .0040, .0100))]) - cyl((0, 0, 0), (0, 0, .06), .0079, n=36))
mould = mould - put(bar(rr(T_ - .0030, W_ - .0030, .001), -DP - .0001, .01), TS) + put(s_, TS)
mould -= U([box((0, -.0165, .0302 + s * .0064), (.0070, .0050, .0014)) for s in (-1, 1)])
j('injector_body', 'Moulded body and socket', [(mould - cyl((0, 0, .0), (0, 0, .0266), .0079, n=44) - cyl((0, 0, .0), (0, 0, .06), .0047, n=40), 'blue'), (put(pn, TS), 'brass')], .1890, fits='injector_shell injector_core', fn='Plastic cast round the coil, with the two-pin socket at its side.', note='The square socket at the side follows Toyota’s drawing. Colour and sizes by eye.')
fr_ = U(turn([(.0021, .0506), (.0031, .0506), (.0031, .0526), (.0021, .0526)], n=28), turn([(0, .0408), (.0016, .0408), (.0020, .0413), (.0020, .0420), (0, .0420)], n=24), [box((.0019 * math.cos(a), .0019 * math.sin(a), .0464), (.0006, .0006, .0100), rot('z', math.degrees(a))) for a in np.arange(6) * math.pi / 3], [turn([(.0016, z), (.0021, z), (.0021, z + .0004), (.0016, z + .0004)], n=24) for z in np.arange(.0430, .0506, .0016)])
j('injector_filter', 'Filter basket', [(fr_, 'aged'), (turn([(.0015, .0415), (.0017, .0415), (.0018, .0510), (.0016, .0510)], n=24), 'filter')], .1935, fits='injector_core', fn='Fine mesh that catches the last bits of dirt before the needle.', note='By eye.')
j('injector_grommet', 'Injector grommet', [(turn([(.0048, .0386), (.0074, .0386), (.0080, .0392), (.0080, .0404), (.0075, .0411), (.0075, .0420), (.0080, .0427), (.0080, .0438), (.0076, .0444), (.0048, .0444)], n=40), 'rubber')], .2110, fits='injector_core injector_body', fn='Rubber collar under the rail’s cup. It centers the injector and damps its ticking.', note='Ribbed collar follows Toyota’s drawing. Size by eye.')
j('injector_oring', 'Injector O-ring', [(oring(.0052, .00148, .98, n=40, k=12).translate([0, 0, .0463]), 'rubber')], .2150, fits='injector_core rail_r rail_f', flex='injector_core', fn='Seals the injector in the rail’s cup. Always fitted new, wetted with a little fuel.', note='Size by eye.')
L('injector_connector', 'Injector connector', 'fuel', harness_plug(2, W_, T_, DP, wall=.0014, r=.0024, body=.0100, lead=.0085, bend=-.0025), [T @ TS for T in IN], out=[M_ + IU(bank(n)) * .189 + (IN[N.index(n)][:3, :3] @ SD_) * .040 for n in N], via=[.0130, [(IN[N.index(n)][:3, :3] @ SD_) * .013 + V(bank(n) * .0270, 0, .0060) for n in N], [(IN[N.index(n)][:3, :3] @ SD_) * .013 + V(bank(n) * .0270, 0, .110) for n in N]], fits='injector_body', fn='The harness end that plugs into each injector.', note='By eye. Wires are cut short here.')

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
step('fuel', ['intake_manifold', 'plenum_stud', 'intake_nipple'], 'Lift the manifold straight up out of the valley. The two studs for the plenum and the heater nipple stay in it.', back='Lower the manifold over the two studs in the heads.', src='RM915E 14-198')
step('fuel', ['intake_gasket_r', 'intake_gasket_f'], 'Take off both gaskets and cover the open ports.', back='Lay a new gasket on each head.', src='RM915E 14-154')
