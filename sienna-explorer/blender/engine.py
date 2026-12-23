"""1MZ-FE V6 and four-speed transaxle, transverse. Bore and stroke are published; everything else is estimated."""
from registry import *

BORE, STROKE, ROD, DECK = .0875, .083, .146, .212
XC, ZC = -.175, .425                        # crankshaft centreline while modelling
SHIFT = np.array([.068, -.067, .045])        # moves the finished engine to where the reference photo puts it (see place in van, below)
S30, C30 = .5, math.sqrt(3) / 2
CYL_Y = {1: .335, 3: .230, 5: .125, 2: .297, 4: .192, 6: .087}
bank_of = lambda n: 1 if n % 2 else -1      # +1 rear bank (1-3-5), -1 front bank (2-4-6)
A = lambda b: V(b * S30, 0, C30)            # along the bore, away from the crank
O = lambda b: V(b * C30, 0, -S30)           # toward the exhaust side


def bk(b, s, t, y):
    return V(XC, y, ZC) + A(b) * s + O(b) * t


def bpoly(b, pts):
    return [tuple(bk(b, s, t, 0)[[0, 2]]) for t, s in pts]


def bext(b, pts, y0, y1, r=.0):
    return ext(bpoly(b, pts), y0, y1, 'xz', r)


def bbox(b, s, t, y, size, r=.005):
    """Rounded box centred in bank coordinates; size = (across, along crank, along bore)."""
    return rbox(bk(b, s, t, y), size, r, R=np.column_stack([O(b), [0, 1, 0], A(b)]) if b > 0 else np.column_stack([-O(b), [0, 1, 0], A(b)]))


EY = lambda b: (.040, .382) if b > 0 else (.010, .350)
hub = V(-.10, 0, .62)                        # whole-van story: engine lifts out as a group


def E(pid, name, geo, en=(0, 0, 0), system='Engine', **k):
    P(pid, name, system, geo, en=en, ex=hub + .55 * np.array(en, float), **k)


both_b = (1, -1)
nm = {1: 'rear', -1: 'front'}
sd = {1: 'r', -1: 'f'}

# ---- bottom end -------------------------------------------------------------------------------------------------
blk = U(ext([(XC - .125, ZC - .070), (XC - .135, ZC + .02), (XC - .10, ZC + .10), (XC + .10, ZC + .10), (XC + .135, ZC + .02), (XC + .125, ZC - .070)], .012, .392, 'xz', .01),
        *[bext(b, [(-.064, .02), (-.064, DECK), (.066, DECK), (.066, .02)], .012, .392, .004) for b in both_b])
blk -= U(*[cyl(bk(bank_of(n), .06, 0, y), bk(bank_of(n), .30, 0, y), BORE / 2, n=48) for n, y in CYL_Y.items()],
         cyl((XC, -.1, ZC), (XC, .5, ZC), .034, n=32), *[cyl((XC, y - .043, ZC), (XC, y + .043, ZC), .088, n=40) for y in (.316, .2115, .106)],
         box((XC, .2, ZC - .06), (.16, .34, .06)))
blk += U(*[bbox(b, .10, .070, y, (.012, .018, .13), .005) for b in both_b for y in (.05, .15, .255, .36)],
         *[cyl(bk(b, .115, .060, y), bk(b, .115, .0705, y), .017, n=24) for b in both_b for y in (.10, .20, .305)])
E('block', 'Engine block', [(blk, 'alu_rough')], tag='core', src='der', fn='Holds six cylinders in two banks at 60 degrees. Bores drawn at the published 87.5 mm.', note='Outer casting shape is estimated.')

PSI = {n: math.radians(30 * bank_of(n) + 120 * (n - 1)) for n in range(1, 7)}   # crankpin angle at rest; engine turns toward -psi
pin = lambda n: V(XC + STROKE / 2 * math.sin(PSI[n]), CYL_Y[n], ZC + STROKE / 2 * math.cos(PSI[n]))
webs = []
for n in range(1, 7):
    p, c = pin(n), V(XC, CYL_Y[n], ZC)
    d = (p - c) / np.linalg.norm(p - c)
    webs.append(cyl(p - [0, .0165, 0], p + [0, .0165, 0], .0265, n=32))
    s = .0195 if bank_of(n) > 0 else -.0195
    y0, y1 = sorted((s, s * 1.6))
    webs.append(M.batch_hull([cyl(p + [0, y0, 0], p + [0, y1, 0], .034, n=28), cyl(c + [0, y0, 0], c + [0, y1, 0], .040, n=28)]))
    webs.append(cyl(c - d * .035 + [0, y0, 0], c - d * .035 + [0, y1, 0], .056, n=32) - box(c + d * .055, (.2, .2, .09), frame(d)))
mains = [cyl((XC, a, ZC), (XC, b, ZC), .0305, n=36) for a, b in ((-.005, .058), (.148, .164), (.252, .268), (.362, .402))]
crank = U(webs, mains, cyl((XC, .40, ZC), (XC, .475, ZC), .017, n=28), cyl((XC, -.018, ZC), (XC, 0, ZC), .045, n=32))
crank += U([box((XC, (CYL_Y[a] + CYL_Y[a + 1]) / 2, ZC), (.05, .012, .05)) for a in (1, 3, 5)])
E('crankshaft', 'Crankshaft', [(crank, 'machined')], (0, 0, -.30), tag=dict(anim='crank', c=[XC, 0, ZC]), src='der', fn='Turns the pistons’ up-and-down motion into rotation. Throw radius is half the published 83 mm stroke.', note='Crankpin angles calculated from the 1-2-3-4-5-6 firing order.')


def pin_height(n, th=0.0):
    a = PSI[n] - th - math.radians(30 * bank_of(n))
    r = STROKE / 2
    return r * math.cos(a) + math.sqrt(ROD**2 - (r * math.sin(a))**2)


pist = rev([(0, .021), (.036, .0225), (.0425, .0245), (.0425, .0205), (.0405, .0205), (.0405, .0185), (.0425, .0185), (.0425, .0145), (.0405, .0145), (.0405, .0125), (.0425, .0125), (.0425, .009), (.041, .009), (.041, .0065), (.0425, .0065), (.0424, -.026), (.039, -.026), (.039, .004), (.030, .012), (0, .012)], n=40)
pist -= U(box((0, .048, -.018), (.05, .03, .020)), box((0, -.048, -.018), (.05, .03, .020)))
pist += U(cyl((0, -.036, 0), (0, .036, 0), .0105, n=20), cyl((0, -.036, 0), (0, -.017, 0), .016, n=20), cyl((0, .017, 0), (0, .036, 0), .016, n=20))
rings = U([rev([(.0405, z), (.04365, z), (.04365, z + .0013), (.0405, z + .0013)], n=40) for z in (.0188, .0128, .0070)])
rod = U(ext([(-.0095, .02), (-.007, .13), (.007, .13), (.0095, .02)], -.0085, .0085, 'xz') - U(ext([(-.0055, .036), (-.0038, .120), (.0038, .120), (.0055, .036)], .003, .02, 'xz'), ext([(-.0055, .036), (-.0038, .120), (.0038, .120), (.0055, .036)], -.02, -.003, 'xz')),
        cyl((0, -.0105, 0), (0, .0105, 0), .036, n=36), cyl((0, -.0105, ROD), (0, .0105, ROD), .0165, n=28), rbox((0, 0, -.006), (.082, .019, .024), .005))
rod -= U(cyl((0, -.02, 0), (0, .02, 0), .0268, n=36), cyl((0, -.02, ROD), (0, .02, ROD), .0108, n=20), box((0, 0, -.0015), (.09, .03, .0008)))
for n in range(1, 7):
    b, y = bank_of(n), CYL_Y[n]
    h = pin_height(n)
    w = V(XC, y, ZC) + A(b) * h
    Rb = np.column_stack([np.cross([0, 1, 0], A(b)), [0, 1, 0], A(b)])
    k = dict(cyl=n, bank=b, c=[XC, y, ZC], psi=PSI[n], r=STROKE / 2, L=ROD)
    E(f'piston_{n}', f'Piston {n} and rings', [(place(pist, w, Rb), 'machined'), (place(rings, w, Rb), 'iron')], tuple(A(b) * .235 + V(b * .0, 0, 0)), src='der', tag=dict(anim='piston', **k),
      fn='Combustion pushes it down with several tons of force; three rings seal it to the bore.')
    d = w - pin(n)
    d /= np.linalg.norm(d)
    Rr = np.column_stack([np.cross([0, 1, 0], d), [0, 1, 0], d])
    E(f'rod_{n}', f'Connecting rod {n}', [(place(rod, pin(n), Rr), 'alu')], tuple(A(b) * .10 + V(0, 0, -.13)), tag=dict(anim='rod', **k), fn='Links the piston to the crankshaft.', note='Rod length of 146 mm is estimated.')

pan = M.batch_hull([rbox((XC - .020, .188, ZC - .085), (.220, .360, .03), .008), rbox((XC - .030, .16, .232), (.150, .27, .03), .014)])
pan = pan - M.batch_hull([rbox((XC - .020, .188, ZC - .066), (.200, .34, .03), .008), rbox((XC - .030, .16, .240), (.130, .25, .028), .012)]) + rbox((XC, .188, ZC - .0745), (.270, .370, .008), .003)
pan -= rbox((XC - .010, .188, ZC - .070), (.20, .335, .03), .008)
E('oil_pan', 'Oil pan', [(pan, 'dark_steel'), (cyl((XC - .030, .032, .238), (XC - .030, .014, .238), .011, n=6), 'brass')], (0, 0, -.52), fn='Reservoir for the engine oil, with the drain plug at its low point.')
pick = U(pipe([(XC + .03, .33, ZC - .05), (XC + .03, .27, ZC - .09), (XC - .02, .20, .30), (XC - .03, .17, .258)], .009, 10), cyl((XC - .03, .17, .262), (XC - .03, .17, .250), .030, .034, 28))
E('oil_pickup', 'Oil pickup and strainer', [(pick, 'steel')], (.10, 0, -.42), fn='Draws oil from the pan through a mesh screen.')
opump = U(cyl((XC, .394, ZC), (XC, .412, ZC), .062, n=40), rbox((XC, .403, ZC - .055), (.17, .018, .05), .006)) - cyl((XC, .3, ZC), (XC, .5, ZC), .021, n=24)
E('oil_pump', 'Oil pump', [(opump, 'alu')], (0, .16, -.12), fn='Driven straight off the crankshaft; pushes oil to every bearing.')
filt = U(rev([(0, 0), (.032, 0), (.033, .004), (.033, .070), (.029, .080), (0, .082)], (-.365, .205, .432), (-.62, 0, -.78), 40))
E('oil_filter', 'Oil filter', [(filt, 'blue')], (-.32, 0, -.14), fn='Spin-on filter. Replaced at every oil change.', src='pho', note='The photo shows something blue under the front manifold, where this filter sits.')
flex = rev([(.014, 0), (.150, 0), (.150, .003), (.014, .003)], (XC, -.022, ZC), (0, 1, 0), 72) - U([cyl((XC + .085 * math.cos(a), -.05, ZC + .085 * math.sin(a)), (XC + .085 * math.cos(a), 0, ZC + .085 * math.sin(a)), .017, n=20) for a in np.linspace(0, 2 * np.pi, 7)[:-1]])
flex += rev([(.148, -.004), (.157, -.004), (.157, .008), (.148, .008)], (XC, -.022, ZC), (0, 1, 0), 96)
E('flexplate', 'Flex plate and ring gear', [(flex, 'steel')], (0, -.16, 0), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='Bolts the crankshaft to the torque converter. The starter engages its rim.')

# ---- heads and valve train --------------------------------------------------------------------------------------
sprocket = lambda c, r, w, n: (rev([(.012, 0), (r, 0), (r, w), (.012, w)], c, (0, 1, 0), 64) - U([box(V(*c) + V(r * math.cos(a), w / 2, r * math.sin(a)), (.006, .1, .0034), rot('y', -math.degrees(a))) for a in np.linspace(0, 2 * np.pi, n + 1)[:-1]]))
CAMS = {b: bk(b, .318, -.022, 0)[[0, 2]] for b in both_b}
for b in both_b:
    y0, y1 = EY(b)
    ys = [CYL_Y[n] for n in ((1, 3, 5) if b > 0 else (2, 4, 6))]
    a = A(b)
    gsk = bext(b, [(-.066, DECK + .0002), (-.066, DECK + .0014), (.068, DECK + .0014), (.068, DECK + .0002)], y0, y1) - U([cyl(bk(b, .2, 0, y), bk(b, .23, 0, y), BORE / 2 + .001, n=40) for y in ys])
    E(f'gasket_{sd[b]}', f'Head gasket, {nm[b]} bank', [(gsk, 'dark_steel')], tuple(a * .31), fn='Seals combustion pressure, oil and coolant from each other.')
    head = bext(b, [(-.082, DECK + .0016), (-.088, .300), (-.080, .3155), (.084, .3155), (.090, .300), (.082, DECK + .0016)], y0 - .004, y1 + .004, .004)
    head -= U(*[rev([(0, -.002), (.0435, -.002), (.034, .012), (.012, .018), (0, .018)], bk(b, DECK + .0016, 0, y), a, 36) for y in ys],
              *[cyl(bk(b, .22, 0, y), bk(b, .33, 0, y), .0125, n=20) for y in ys],
              *[cyl(bk(b, .262, s * .12, y), bk(b, .240, s * .02, y), .0185, n=20) for y in ys for s in (-1, 1)],
              bext(b, [(-.068, .292), (-.068, .33), (-.020, .33), (-.020, .292)], y0 + .008, y1 - .008), bext(b, [(.020, .292), (.020, .33), (.068, .33), (.068, .292)], y0 + .008, y1 - .008))
    E(f'head_{sd[b]}', f'Cylinder head, {nm[b]} bank', [(head, 'alu')], tuple(a * .42), fn='Contains the combustion chambers, ports and 12 valves for this bank.')
    vs = U([U(cyl(bk(b, .2165, s * .021, y + e), bk(b, .2195, s * .0215, y + e), r, r * .8, 20), cyl(bk(b, .2195, s * .0215, y + e), bk(b, .306, s * .044, y + e), .0028, n=10)) for y in ys for s, r in ((-1, .0165), (1, .0138)) for e in (-.0185, .0185)])
    spr = U([coil(bk(b, .272, s * .0352, y + e), bk(b, .303, s * .0432, y + e), .0105, .0016, 4.5, 6, 12) for y in ys for s in (-1, 1) for e in (-.0185, .0185)])
    E(f'valves_{sd[b]}', f'Valves and springs, {nm[b]} bank', [(vs, 'machined'), (spr, 'steel')], tuple(a * .60), fn='Two intake and two exhaust valves per cylinder let the engine breathe.')
    lob = []
    for s in (-1, 1):
        c = bk(b, .318, s * .044, 0)
        lob.append(cyl(c + [0, y0 + .004, 0], c + [0, y1 + (.035 if s < 0 else -.004), 0], .0115, n=20))
        lob.append(cyl(c + [0, y0 + .008, 0], c + [0, y0 + .018, 0], .030, n=40))
        for i, y in enumerate(ys):
            n = 2 * i + (1 if b > 0 else 2)
            ang = math.radians(120 * (n - 1) / 2 + s * 55)
            for e in (-.0185, .0185):
                q = c + [0, y + e, 0]
                tip = V(math.sin(ang), 0, math.cos(ang)) * .0085
                lob.append(M.batch_hull([cyl(q - [0, .007, 0], q + [0, .007, 0], .016, n=24), cyl(q + tip - [0, .007, 0], q + tip + [0, .007, 0], .0095, n=16)]))
    E(f'cams_{sd[b]}', f'Camshafts, {nm[b]} bank', [(U(lob), 'iron')], tuple(a * .74), fn='Two shafts per bank open the valves at half crankshaft speed.', note='The belt drives one cam; gears drive the other.')
    cov = bext(b, [(-.084, .3165), (-.078, .352), (-.050, .372), (.052, .372), (.080, .350), (.086, .3165)], y0 - .004, y1 + .004, .010) - bext(b, [(-.078, .31), (-.072, .349), (-.047, .367), (.049, .367), (.074, .347), (.080, .31)], y0 + .002, y1 - .002, .008)
    cov += U([cyl(bk(b, .345, 0, y), bk(b, .382, 0, y), .021, n=28) for y in ys] + [bbox(b, .371, t, (y0 + y1) / 2, (.006, y1 - y0 - .06, .008), .003) for t in (-.034, .036)])
    cov -= U([cyl(bk(b, .30, 0, y), bk(b, .40, 0, y), .0145, n=20) for y in ys])
    g = [(cov, 'alu_rough')]
    if b < 0:
        g.append((U(cyl(bk(b, .366, .018, .072), bk(b, .392, .018, .072), .021, n=28)), 'plastic'))
    E(f'valve_cover_{sd[b]}', f'Valve cover, {nm[b]} bank', g, tuple(a * .92), fn='Keeps oil on the camshafts.' + (' The oil filler neck is on this one.' if b < 0 else ''))
for n, y in CYL_Y.items():
    b = bank_of(n)
    pl = [(U(cyl(bk(b, .246, 0, y), bk(b, .262, 0, y), .0085, n=6), cyl(bk(b, .220, 0, y), bk(b, .246, 0, y), .0065, n=16), cyl(bk(b, .2155, 0, y), bk(b, .221, 0, y), .0013, n=8)), 'steel'), (cyl(bk(b, .262, 0, y), bk(b, .296, 0, y), .0052, n=16), 'ceramic'), (cyl(bk(b, .296, 0, y), bk(b, .303, 0, y), .003, n=12), 'machined')]
    E(f'plug_{n}', f'Spark plug {n}', pl, tuple(A(b) * 1.02 + V(0, 0, 0)), fn='Ignites the air and fuel mixture.' + (' The rear three sit against the firewall and are the hard ones to reach.' if b > 0 else ''))
    co = [(U(cyl(bk(b, .300, 0, y), bk(b, .385, 0, y), .0115, .0125, 20), bbox(b, .398, .006, y, (.052, .030, .026), .006), bbox(b, .398, .040, y, (.024, .020, .018), .004)), 'plastic')]
    E(f'coil_{n}', f'Ignition coil {n}', co, tuple(A(b) * 1.18), system='Electrical', fn='Turns 12 volts into the tens of thousands needed to jump the plug gap.')

# ---- timing side ------------------------------------------------------------------------------------------------
crs = sprocket((XC, .414, ZC), .0310, .026, 22)
E('crank_sprocket', 'Crankshaft timing sprocket', [(crs, 'steel')], (0, .24, -.04), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='Drives the timing belt.')
for b in both_b:
    c = (CAMS[b][0], .414, CAMS[b][1])
    g = sprocket(c, .0620, .026, 44) - U([cyl((c[0] + .038 * math.cos(q), .3, c[2] + .038 * math.sin(q)), (c[0] + .038 * math.cos(q), .5, c[2] + .038 * math.sin(q)), .011, n=16) for q in np.linspace(0, 2 * np.pi, 6)[:-1]])
    E(f'cam_pulley_{sd[b]}', f'Camshaft pulley, {nm[b]} bank', [(g, 'steel')], tuple(V(b * .08, .24, .08)), tag=dict(anim='cam', c=[c[0], 0, c[2]]), fn='Twice as many teeth as the crank sprocket, so the cams turn at half speed.')
idl = [(XC - .092, .520, .026), (XC + .092, .520, .027)]
WP = (XC, .578, .029)
TB = [(XC, ZC, .0330, 1), (*idl[0], 1), (*CAMS[-1], .0640, 1), (*WP, -1), (*CAMS[1], .0640, 1), (*idl[1], 1)]
E('timing_belt', 'Timing belt', [(belt(TB, .416, .439, .0055), 'belt')], (0, .40, .02), fn='Toothed rubber belt that keeps the crankshaft and camshafts in step.', note='Sources disagree on whether valves hit pistons if it breaks. Treat it as a must-not-fail part.')
for k, (pid, label, q, txt) in enumerate((('idler', 'Timing belt idler pulley', idl[0], 'Guides the belt.'), ('tensioner', 'Timing belt tensioner', idl[1], 'Keeps constant tension using a hydraulic plunger.'))):
    g = rev([(.006, 0), (q[2], 0), (q[2], .024), (.006, .024)], (q[0], .415, q[1]), (0, 1, 0), 36)
    ex = [(g, 'machined')]
    if k:
        ex.append((U(cyl((q[0] + .02, .425, q[1] - .085), (q[0] + .012, .425, q[1] - .03), .011, n=18), rbox((q[0] + .012, .405, q[1] - .01), (.05, .012, .06), .005)), 'alu'))
    E(pid, label, ex, (-.10 if not k else .10, .28, -.02), fn=txt)
wp = U(rev([(.006, 0), (WP[2], 0), (WP[2], .024), (.006, .024)], (WP[0], .415, WP[1]), (0, 1, 0), 36), rbox((XC, .400, .575), (.105, .016, .095), .008), cyl((XC, .372, WP[1]), (XC, .395, WP[1]), .033, n=28))
E('water_pump', 'Water pump', [(wp, 'alu')], (0, .19, .10), system='Cooling', fn='Driven by the back of the timing belt, which is why the two are usually replaced together.')
cs = lambda pts, r=.02: outline(pts, r)
upper = [cs([tuple(V(CAMS[b][0], CAMS[b][1]) + V(math.cos(q), math.sin(q)) * .076) for q in np.linspace(0, 2 * np.pi, 41)[:-1]]) for b in both_b]
up_cs = (upper[0] + upper[1]) + cs([(XC - .145, .60), (XC - .145, .72), (XC + .145, .72), (XC + .145, .60)], .02)
lo_cs = cs([(XC - .085, .365), (XC - .145, .50), (XC - .145, .598), (XC + .145, .598), (XC + .145, .50), (XC + .085, .365)], .03)
def tcover(c):
    return ext(c, .4430, .4465, 'xz') + ext(c - off(c, -.0035), .408, .445, 'xz')
uc = tcover(up_cs) - box((XC, .42, .600), (.29, .05, .02))
lc = tcover(lo_cs) - box((XC, .42, .598), (.27, .06, .02)) - cyl((XC, .3, ZC), (XC, .6, ZC), .026, n=24)
ic = ext(off(up_cs, -.012), .3925, .3952, 'xz') - U(box((XC, .39, .56), (.4, .05, .13)), *[cyl((CAMS[b][0], .3, CAMS[b][1]), (CAMS[b][0], .5, CAMS[b][1]), .034, n=32) for b in both_b])
E('timing_cover_i', 'Inner timing cover', [(ic, 'plastic')], (0, .13, .10), fn='Back plate behind the cam pulleys. It keeps oil and grit off the belt from the engine side.', note='Shape is estimated.')
E('timing_cover_u', 'Upper timing cover', [(uc, 'plastic')], (0, .56, .16), fn='Keeps dirt off the belt.')
E('timing_cover_l', 'Lower timing cover', [(lc, 'plastic')], (0, .56, -.06), fn='Sits behind the crankshaft pulley.')
cp = rev([(.012, 0), (.068, 0), (.072, .003), (.069, .006), (.072, .009), (.069, .012), (.072, .015), (.069, .018), (.072, .021), (.060, .022), (.056, .012), (.030, .010), (.026, .020), (.012, .020)], (XC, .4485, ZC), (0, 1, 0), 64) + cyl((XC, .445, ZC), (XC, .474, ZC), .0135, n=6)
E('crank_pulley', 'Crankshaft pulley', [(cp, 'dark_steel')], (0, .74, -.06), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='Drives the accessory belts and damps crankshaft vibration.')

# ---- accessories ------------------------------------------------------------------------------------------------
ALT, AC_, PS = (-.475, .605), (-.445, .385), (.045, .600)
pul = lambda c, r, y0=.4495, w=.020: rev([(.006, 0), (r, 0), (r, w), (r - .004, w), (r - .006, .006), (.006, .006)], (c[0], y0, c[1]), (0, 1, 0), 40)
alt = rev([(0, 0), (.050, 0), (.060, .012), (.062, .03), (.062, .085), (.055, .098), (.02, .102), (0, .102)], (ALT[0], .338, ALT[1]), (0, 1, 0), 40)
alt -= U([box((ALT[0] + .054 * math.cos(q), .39, ALT[1] + .054 * math.sin(q)), (.022, .03, .006), rot('y', -math.degrees(q))) for q in np.linspace(0, 2 * np.pi, 15)[:-1]])
alt += U(rbox((ALT[0] + .02, .39, ALT[1] - .070), (.03, .06, .025), .005), rbox((ALT[0] + .02, .39, ALT[1] + .068), (.025, .02, .022), .005))
E('alternator', 'Alternator', [(alt, 'alu'), (pul(ALT, .029), 'steel')], (-.50, .22, .16), system='Electrical', fn='Charges the battery and runs the electrics while the engine turns.')
comp = U(rev([(0, 0), (.050, 0), (.056, .006), (.056, .15), (.045, .158), (0, .158)], (AC_[0], .275, AC_[1]), (0, 1, 0), 40), rbox((AC_[0] + .01, .33, AC_[1] + .058), (.055, .08, .03), .008), *[rbox((AC_[0] + .05, y, AC_[1]), (.05, .022, .035), .006) for y in (.30, .40)])
E('ac_compressor', 'A/C compressor', [(comp, 'alu_rough'), (rev([(.008, 0), (.058, 0), (.058, .032), (.008, .032)], (AC_[0], .4385, AC_[1]), (0, 1, 0), 40), 'dark_steel')], (-.46, .20, -.14), system='Cooling', fn='Pumps refrigerant for the air conditioning. Its clutch cycles on and off.')
psp = U(cyl((PS[0], .398, PS[1]), (PS[0], .447, PS[1]), .042, n=32), cyl((PS[0], .390, PS[1]), (PS[0], .399, PS[1]), .034, n=28), cyl((PS[0] + .01, .420, PS[1] + .03), (PS[0] + .01, .420, PS[1] + .065), .010, n=16))
E('ps_pump', 'Power steering pump', [(psp, 'alu_rough'), (pul(PS, .052), 'steel')], (.32, .30, .06), system='Suspension & steering', fn='Supplies hydraulic pressure to the steering rack.')
E('belt_alt', 'Alternator and A/C belt', [(belt([(XC, ZC, .0735, 1), (*AC_, .0595, 1), (*ALT, .0305, 1)], .4505, .4660, .0045), 'belt')], (-.30, .92, .06), fn='Ribbed belt off the crank pulley.')
E('belt_ps', 'Power steering belt', [(belt([(XC, ZC, .0735, 1), (*PS, .0535, 1)], .4500, .4600, .0045).translate([0, .0165, 0]), 'belt')], (.14, .96, .0), fn='Second ribbed belt off the crank pulley.')
st = U(cyl((-.345, -.045, .435), (-.345, -.175, .435), .038, n=32), cyl((-.345, -.008, .435), (-.345, -.045, .435), .030, .036, 28), cyl((-.375, -.055, .490), (-.375, -.150, .490), .024, n=24), rbox((-.340, -.035, .435), (.11, .012, .09), .006))
E('starter', 'Starter motor', [(st, 'dark_steel'), (cyl((-.375, -.15, .49), (-.375, -.162, .49), .008, n=12), 'copper')], (-.40, -.12, .02), system='Electrical', fn='Electric motor that spins the engine through the flex plate.')

# ---- intake and fuel --------------------------------------------------------------------------------------------
ports = {n: bk(bank_of(n), .264, -.088, y) for n, y in CYL_Y.items()}
lim = [rbox((XC, .212, .742), (.150, .330, .034), .010)]
for n, y in CYL_Y.items():
    b = bank_of(n)
    lim.append(pipe([ports[n], ports[n] - O(b) * .010 + A(b) * .012, V(XC + b * .038, y, .742)], .0215, 14, 4))
lim.append(U([bext(b, [(-.0890, .238), (-.0890, .288), (-.0970, .288), (-.0970, .238)], EY(b)[0] + .01, EY(b)[1] - .01, .002) for b in both_b]))
E('intake_lower', 'Lower intake manifold', [(U(lim), 'alu')], (0, 0, .56), fn='Feeds air from the plenum to all six intake ports.')
inj, conn = [], []
for n, y in CYL_Y.items():
    b = bank_of(n)
    p = V(XC + b * .083, y, .752)
    inj.append(U(cyl(p, p + V(-b * .016, 0, -.034), .0065, .005, 14), cyl(p + V(b * .004, 0, .0), p + V(b * .010, 0, .014), .0082, n=14)))
    conn.append(rbox(p + V(b * .018, 0, -.002), (.018, .014, .012), .003))
E('injectors', 'Fuel injectors', [(U(inj), 'brass'), (U(conn), 'blue')], (0, 0, .70), system='Fuel & exhaust', fn='Six electric valves that spray a timed dose of fuel into each port.')
fr = [rbox((XC + b * .092, .212, .772), (.018, .32, .018), .005) for b in both_b] + [pipe([(XC - .092, .385, .772), (XC - .06, .405, .776), (XC + .06, .405, .776), (XC + .092, .385, .772)], .005, 8)]
E('fuel_rail', 'Fuel rails', [(U(fr), 'alu')], (0, 0, .82), system='Fuel & exhaust', fn='Hold pressurised fuel ready for the injectors.')
# ---- transaxle --------------------------------------------------------------------------------------------------
DX, DZ = 0.0 - SHIFT[0], .334 - SHIFT[2]              # differential, on the front axle line once the engine is placed
T = lambda pid, name, geo, en, **k: P(pid, name, 'Transmission', geo, en=en, ex=V(-.10, -.18, .45) + .55 * np.array(en, float), **k)
bell = rev([(.150, 0), (.168, 0), (.168, .010), (.160, .014), (.150, .075), (.128, .125), (.118, .125), (.140, .070), (.150, .012)], (XC, .008, ZC), (0, -1, 0), 56)
lobe = M.batch_hull([cyl((DX, -.030, DZ), (DX, -.115, DZ), .100, n=40), cyl((XC, -.05, ZC), (XC, -.115, ZC), .115, n=40)])
case = U(M.batch_hull([cyl((XC, -.115, ZC), (XC, -.405, ZC), .118, n=44), cyl((XC + .12, -.115, ZC - .035), (XC + .12, -.300, ZC - .035), .066, n=36)]), lobe - cyl((XC, .02, ZC), (XC, -.112, ZC), .128, n=40), cyl((DX, -.10, DZ), (DX, -.235, DZ), .095, .070, 40), cyl((DX, -.02, DZ), (DX, -.245, DZ), .042, n=32),
         *[rbox((XC, y, ZC), (.246, .010, .246), .004) ^ cyl((XC, y - .01, ZC), (XC, y + .01, ZC), .124, n=44) for y in (-.15, -.205, -.26, -.315, -.37)], M.batch_hull([rbox((XC - .030, -.26, ZC - .115), (.185, .26, .05), .012)]))
case_hollow = U(cyl((XC, -.08, ZC), (XC, -.395, ZC), .108, n=40), cyl((DX, -.045, DZ), (DX, -.20, DZ), .082, n=36), cyl((DX, .05, DZ), (DX, -.3, DZ), .021, n=20), cyl((XC + .12, -.12, ZC - .035), (XC + .12, -.290, ZC - .035), .060, n=30))
T('trans_case', 'Transaxle case', [(U(bell, case - case_hollow), 'alu_rough')], (0, -.34, 0), fn='Houses the four-speed automatic and the differential in one aluminum case.', note='A Toyota bulletin for 2003 covers the A541E; other listings say A540E. Check the code on a real van.')
tc = rev([(.02, .012), (.055, .004), (.110, .008), (.132, .028), (.134, .050), (.120, .082), (.070, .098), (.026, .100), (.026, .125), (.02, .125)], (XC, -.026, ZC), (0, -1, 0), 64)
T('torque_converter', 'Torque converter', [(tc, 'steel')], (0, -.16, 0), tag=dict(anim='crank', c=[XC, 0, ZC]), fn='A fluid coupling. It lets the engine idle while the van stands still and multiplies torque from rest.')


def gear(c, r, y0, y1, n, ri=.012, seg=3):
    pts = []
    for i in range(n):
        for k, q in ((0, .955), (.25, 1.0), (.5, 1.0), (.75, .955)):
            a = 2 * math.pi * (i + k) / n
            pts.append((c[0] + r * q * math.cos(a), c[1] + r * q * math.sin(a)))
    return ext(pts, y0, y1, 'xz') - cyl((c[0], y0 - .01, c[1]), (c[0], y1 + .01, c[1]), ri, n=20)


gs = [cyl((XC, -.10, ZC), (XC, -.38, ZC), .013, n=20)]
for y in (-.165, -.235, -.305):
    ring = cyl((XC, y - .014, ZC), (XC, y + .014, ZC), .100, n=56) - gear((XC, ZC), .088, y - .02, y + .02, 48, .001)
    sun = gear((XC, ZC), .034, y - .012, y + .012, 20)
    pls = [gear((XC + .0605 * math.cos(q), ZC + .0605 * math.sin(q)), .0265, y - .011, y + .011, 16, .006) for q in (0.3, 0.3 + 2.094, 0.3 + 4.189)]
    gs += [ring, sun] + pls
gs += [gear((XC, ZC), .062, -.352, -.332, 36)]
T('planetary', 'Planetary gear sets', [(U(gs), 'machined')], (0, -.62, .0), fn='Sun, planet and ring gears. Clutches and bands lock different members to make each ratio.', note='Internal arrangement is simplified.')
packs = U([rev([(.052, 0), (.096, 0), (.096, .0016), (.052, .0016)], (XC, y, ZC), (0, 1, 0), 48) for y in np.arange(-.215, -.185, .0036)] + [rev([(.052, 0), (.096, 0), (.096, .0016), (.052, .0016)], (XC, y, ZC), (0, 1, 0), 48) for y in np.arange(-.285, -.255, .0036)])
T('clutches', 'Clutch packs', [(packs, 'friction')], (0, -.86, .0), fn='Stacks of friction plates squeezed by fluid pressure to select a gear.')
ctr = U(cyl((XC + .12, -.13, ZC - .035), (XC + .12, -.295, ZC - .035), .014, n=20), gear((XC + .12, ZC - .035), .058, -.292, -.272, 34, .001), gear((XC + .12, ZC - .035), .030, -.165, -.130, 18, .001))
T('countershaft', 'Counter shaft', [(ctr, 'machined')], (.24, -.62, -.05), fn='Carries drive from the gear sets back to the differential.')
dif = U(gear((DX, DZ), .080, -.150, -.127, 52, .020), rev([(.022, 0), (.050, .006), (.052, .05), (.030, .075), (.022, .075)], (DX, -.127, DZ), (0, 1, 0), 36), cyl((DX - .035, -.09, DZ), (DX + .035, -.09, DZ), .009, n=16))
T('differential', 'Differential', [(dif, 'machined')], (.42, -.16, -.12), fn='Splits torque between the front wheels and lets them turn at different speeds in a corner.')
vb = rbox((XC - .030, -.268, ZC - .118), (.150, .200, .035), .006) - U([box((XC - .030 + x, -.268, ZC - .135), (.008, .17, .012)) for x in np.linspace(-.06, .06, 6)])
T('valve_body', 'Valve body', [(vb, 'alu'), (U([cyl((XC - .081 + i * .034, -.17, ZC - .118), (XC - .081 + i * .034, -.146, ZC - .118), .010, n=16) for i in range(4)]), 'dark_steel')], (0, -.34, -.24), fn='Hydraulic brain. Solenoids steer fluid to the right clutch.')
tp = rbox((XC - .030, -.26, ZC - .156), (.187, .262, .034), .012) - rbox((XC - .030, -.26, ZC - .146), (.173, .248, .040), .010)
T('trans_pan', 'Transmission fluid pan', [(tp, 'dark_steel')], (0, -.34, -.36), fn='Drains and refills at fluid service.')

# ---- place in van ------------------------------------------------------------------------------------------------
# Everything above was drawn around its own crankshaft. The reference photo, checked against the radiator and battery sizes,
# puts the exhaust ports and filler neck here, so the finished group moves as one. Below this line all numbers are van coordinates.
for p_ in [p for p in PARTS.values() if p['mod'] == __name__]:
    p_['geo'] = [(m.translate([float(c) for c in SHIFT]), t) for m, t in p_['geo']]
    p_['seats'] = {k: [tuple(np.array(q) + SHIFT) for q in v] for k, v in p_['seats'].items()}
    if isinstance(p_['tag'], dict) and 'c' in p_['tag']:
        p_['tag']['c'] = [float(a + b) for a, b in zip(p_['tag']['c'], SHIFT)]
XC, ZC, DX, DZ = XC + SHIFT[0], ZC + SHIFT[2], 0.0, .334
CYL_Y = {n: y + SHIFT[1] for n, y in CYL_Y.items()}
EY = lambda b: (.040 + SHIFT[1], .382 + SHIFT[1]) if b > 0 else (.010 + SHIFT[1], .350 + SHIFT[1])
ALT, AC_, PS = [(a[0] + SHIFT[0], a[1] + SHIFT[2]) for a in (ALT, AC_, PS)]
PHO = 'Traced from the engine bay photo.'

# ---- upper intake -----------------------------------------------------------------------------------------------
pl = [rbox((.088, .130, .8680), (.125, .310, .054), .024, 12), rbox((XC, .128, .8125), (.130, .264, .012), .004), cyl((.062, -.015, .868), (.062, -.040, .868), .034, n=32), rbox((.062, -.036, .868), (.085, .010, .085), .008)]
for y in (.222, .152, .082):
    pl += [pipe([(.050, y + e, .868), (.0, y + e, .880), (-.055, y + e, .874), (-.095, y + e, .846), (-.108, y + e, .814)], .0225, 14, 5) for e in (-.0115, .0115)]
E('plenum', 'Upper intake plenum', [(U(pl), 'plenum')], (0, 0, 1.16), src='pho', fn='Shared air chamber. On many of these jobs it comes off first, to reach the rear spark plugs.', note='The photo shows its three wide aluminum runners behind the engine cover. The chamber itself is hidden, so its shape is estimated.')
tb = U(cyl((.062, -.041, .868), (.062, -.105, .868), .035, n=36), rbox((.062, -.072, .868), (.092, .028, .082), .008), cyl((.012, -.072, .868), (-.010, -.072, .868), .022, n=28), rev([(0, 0), (.026, 0), (.026, .004), (.010, .005), (.010, .012), (0, .012)], (.062, -.072, .909), (0, 0, 1), 28)) - cyl((.062, .0, .868), (.062, -.2, .868), .0295, n=36)
E('throttle_body', 'Throttle body', [(tb, 'alu'), (cyl((.062, -.071, .868), (.062, -.0725, .868), .0293, n=36), 'brass')], (0, -.30, 1.12), src='pho', fn='The butterfly valve your right foot controls.', note='Position from the photo; shape simplified.')

# ---- exhaust manifolds ------------------------------------------------------------------------------------------
COLL = {1: V(.150, .098, .500), -1: V(-.425, .005, .470)}
ys = [CYL_Y[n] for n in (2, 4, 6)]
fx, fz = bk(-1, .252, .096, 0)[[0, 2]]
lx, lz = fx - .054, fz - .026                               # centre of the log at the timing end
g = [pipe([(fx + .012, ys[0], fz + .004), (fx - .018, ys[0], fz - .001), (fx - .044, ys[0] - .008, fz - .018), (lx - .002, ys[0] - .040, lz - .002), (lx - .006, ys[1], lz - .008), (lx - .010, ys[2] + .055, lz - .015), (lx - .014, ys[2] + .015, lz - .032), (lx - .022, ys[2] - .008, lz - .075), COLL[-1]], [.0240, .0240, .0265, .0295, .0305, .0315, .0310, .0295, .0280], 22, 6)]
g += [pipe([(fx + .012, y, fz + .004), (fx - .018, y, fz - .001), (fx - .040, y - .003, fz - .012), (lx - .004, y - .010, lz - .012)], .0240, 18, 5) for y in ys[1:]]
g += [M.batch_hull([cyl(bk(-1, .252 + s * .026, .0905, y - s * .026), bk(-1, .252 + s * .026, .0985, y - s * .026), .012, n=16) for s in (-1, 1)] + [cyl(bk(-1, .252, .0905, y), bk(-1, .252, .0985, y), .031, n=28)]) for y in ys]
g += [bext(-1, [(.0905, .240), (.0905, .262), (.0985, .262), (.0985, .240)], ys[2], ys[0], .002), rbox(COLL[-1] - [0, 0, .010], (.095, .078, .011), .004)]
nuts = [cyl(bk(-1, .252 + s * .026, .098, y - s * .026), bk(-1, .252 + s * .026, .114, y - s * .026), .0068, n=6) for y in ys for s in (-1, 1)]
E('exhaust_manifold_f', 'Exhaust manifold, front bank', [(U(g), 'rust'), (U(nuts), 'iron')], (-.42, 0, .02), system='Fuel & exhaust', src='pho', fn='Collects hot exhaust from the three front cylinders.', note='Traced from the photo: three short runners into a log that leaves at the driver end.')
s0 = [(fx - .004, fz - .040), (fx - .010, fz - .066), (fx - .050, fz - .074), (fx - .094, fz - .060)]
cc = s0 + [(x - .0014, z - .0018) for x, z in s0[::-1]]
E('manifold_shield_f', 'Manifold lower heat shield, front', [(ext(cc, ys[2] + .030, ys[0] + .022, 'xz'), 'shield')], (-.56, 0, -.16), system='Fuel & exhaust', src='pho', fn='Keeps radiant heat off the oil filter and block.', note='The photo shows its edge under the manifold. There is no shield in front of the manifold.')
ys = [CYL_Y[n] for n in (1, 3, 5)]
g = [pipe([bk(1, .252, .090, y), bk(1, .252, .118, y), COLL[1] + V(-.012, (y - COLL[1][1]) * .45, .075), COLL[1]], [.0185, .0185, .0185, .021], 14, 5) for y in ys]
g += [cyl(COLL[1] + [0, 0, .02], COLL[1] - [0, 0, .035], .031, .026, 28), rbox(COLL[1] - [0, 0, .038], (.095, .075, .010), .004), bext(1, [(.0905, .228), (.0905, .278), (.0985, .278), (.0985, .228)], ys[2] - .035, ys[0] + .035, .002)]
E('exhaust_manifold_r', 'Exhaust manifold, rear bank', [(U(g), 'rust')], (.42, 0, .02), system='Fuel & exhaust', fn='Collects hot exhaust from the three rear cylinders.', note='Hidden in the photo; shape is estimated.')
s0 = [bk(1, .300, .105, 0), bk(1, .285, .140, 0), COLL[1] + V(.040, 0, .095), COLL[1] + V(.044, 0, .035)]
cc = [tuple(q[[0, 2]]) for q in s0] + [tuple((q + V(.0022, 0, .0012))[[0, 2]]) for q in s0[::-1]]
E('manifold_shield_r', 'Manifold heat shield, rear', [(ext(cc, ys[2] - .025, ys[0] + .025, 'xz'), 'shield')], (.66, 0, .10), system='Fuel & exhaust', fn='Keeps radiant heat off hoses and wiring.', note='Hidden in the photo; shape is estimated.')

# ---- mounts -----------------------------------------------------------------------------------------------------
bush = lambda c, d, r=.034, h=.05: [(rev([(r * .5, -h / 2), (r, -h / 2), (r, h / 2), (r * .5, h / 2)], c, d, 32), 'rubber'), (cyl(V(*c) - V(*d) * h * .55, V(*c) + V(*d) * h * .55, r * .5, n=24), 'steel')]
mx, my = -.115, .478
E('mount_right', 'Engine mount, timing side', [(U(M.batch_hull([rbox((XC + .015, .400, .690), (.115, .038, .030), .006), rbox((mx, my, .690), (.056, .056, .022), .006)]), rbox((XC + .015, .3905, .655), (.110, .018, .075), .005)), 'alu_rough'),
  (rev([(0, .600), (.030, .600), (.033, .608), (.033, .672), (.030, .680), (0, .680)], (mx, my, 0), (0, 0, 1), 32), 'rubber'), (U(cyl((mx, my, .700), (mx, my, .772), .025, n=28), cyl((mx, my, .772), (mx, my, .786), .008, n=6)), 'alu'),
  (U(rbox((mx, .497, .560), (.085, .055, .085), .006), M.batch_hull([rbox((mx + .004, my - .030, .800), (.026, .004, .020), .0015), rbox((mx + .014, my - .030, .705), (.050, .004, .020), .0015)]), rbox((mx + .002, my - .014, .8085), (.028, .036, .004), .0015)), 'rust')], (.10, .62, .34), src='pho',
  fn='Holds the timing end of the engine. It has to come off for a timing belt change.', note='The photo shows a silver cylinder in a rusty bracket here. The parts below it are estimated.')
E('mount_front', 'Engine mount, front', bush((-.400, -.047, .300), (0, 1, 0)) + [(M.batch_hull([rbox((-.360, -.047, .312), (.05, .035, .05), .008), rbox((-.255, -.047, .372), (.03, .060, .05), .008)]), 'steel')], (-.36, 0, -.24), fn='Rubber-isolated mount on the front of the subframe.', note='Not visible in the photo. Position is estimated.')
E('mount_rear', 'Engine mount, rear', bush((.105, -.007, .300), (0, 1, 0)) + [(M.batch_hull([rbox((.070, -.007, .312), (.05, .035, .05), .008), rbox((.022, -.007, .372), (.03, .060, .05), .008)]), 'steel')], (.36, 0, -.24), fn='Controls how far the engine rocks under power.', note='Not visible in the photo. Position is estimated.')
eye = lambda c, d: [cyl(V(*c) - V(*d) * .014, V(*c) + V(*d) * .014, .019, n=24), cyl(V(*c) - V(*d) * .022, V(*c) + V(*d) * .022, .007, n=6)]
a_, b_ = V(-.004, .418, .842), V(.030, .520, .826)
E('control_rod', 'Upper engine bracket and link', [(U(eye(a_, (0, 0, 1)), eye(b_, (0, 0, 1)), M.batch_hull([rbox(a_, (.018, .018, .014), .004), rbox(b_, (.018, .018, .014), .004)])), 'rust'), (U(M.batch_hull([rbox(a_ - [0, 0, .022], (.045, .045, .006), .002), rbox((-.045, .386, .800), (.05, .012, .05), .003)])), 'dark_steel')], (.16, .50, .62), src='pho',
  fn='Limits how far the engine can rock.', note='The photo shows a bolted bracket here. Its job is judged from its position, not confirmed.')

# ---- dipstick, engine cover -------------------------------------------------------------------------------------
E('dipstick', 'Oil dipstick', [(pipe([(-.315, .236, .455), (-.345, .250, .560), (-.366, .2615, .660), (-.373, .2620, .735)], .0045, 8), 'steel'), (U(pipe([(-.373 + .0145 * math.sin(t), .262 + .0145 * math.sin(t) * .55, .7625 - .0225 * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 21)[:-1]], .0045, 8, 2, closed=True), cyl((-.373, .262, .728), (-.373, .262, .744), .0075, n=12)), 'yellow')], (-.30, .10, .42), src='pho', fn='Shows the oil level.', note='Yellow loop traced from the photo.')

CP, CR = V(-.365, 0, .884), rot('y', -5.8)                 # cover: origin at the front top edge, tilted up toward the windshield
W2C = lambda m: place(m, CP, CR)
cov_top = [(0, .262), (0, -.118), (.012, -.124), (.196, -.150), (.268, .0), (.268, .262)]
face = [(.012, -.012), (.0, -.020), (-.002, -.034), (-.018, -.050), (-.020, -.0905), (-.0165, -.0905), (-.0145, -.053), (.0025, -.038), (.004, -.024), (.014, -.016)]
base = U(ext(outline(cov_top, .014), -.016, -.012, 'xy'), (ext(outline(cov_top, .014), -.050, -.012, 'xy') - ext(off(outline(cov_top, .014), -.0035), -.06, -.014, 'xy')) - box((-.05, 0, -.04), (.13, 1, .1)), ext(face, -.122, .262, 'xz'), *[ext([(.012, -.012), (-.020, -.052), (-.020, -.0905), (.04, -.0905), (.04, -.012)], a, a + .0035, 'xz') for a in (-.122, .2585)])
base += U([rbox((-.004 - i * .0055, .070, -.0225 - i * .0105), (.010, .380, .0045), .002) for i in range(3)], [rbox((.098, y, -.0115), (.176, .0036, .0060), .0017, 6) for y in np.linspace(-.008, -.118, 13)])
hole = U([cyl((-.10, y, -.071), (.05, y, -.071), .0062, n=16) for y in (.205, .066, -.110)])
sil = outline([(.008, .243), (.008, .003), (.262, .003), (.262, .252)], .010)
panel = ext(sil, -.0125, 0, 'xy') - U([box((x, .125, .0012), (.0055, .236, .0065)) for x in (.098, .128, .158, .208, .238)])
lip = rbox((-.0205, .070, -.0705), (.004, .380, .034), .0015) - hole
ell = lambda c, a, b, w: (lambda o: off(o, 0) - off(o, -w))(outline([(c[0] + b * math.sin(t), c[1] - a * math.cos(t)) for t in np.linspace(0, 2 * np.pi, 49)[:-1]]))
em = (.182, .128)
badge = ell(em, .036, .0240, .0042) + ell((em[0] + .0058, em[1]), .0215, .0110, .0036) + ell((em[0] + .0002, em[1]), .0094, .0212, .0034)


def word(s, w, c):
    """Lettering read from the front of the van: text runs toward the driver side, its top points at the windshield."""
    cs = off(text2d(s), .034)
    x0, y0, x1, y1 = cs.bounds()
    k = w / (x1 - x0)
    m = cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).scale((k, k)).extrude(.0010)
    return m.transform(np.array([[0, 1, 0, c[0]], [-1, 0, 0, c[1]], [0, 0, 1, -.0002]], float))


letters, vvt = word('V6 3000  FOUR CAM 24', .205, (.066, .118)), word('VVT-i', .072, (.030, .118))
capc = V(.036, -.058, -.012)
cap = U(rev([(0, 0), (.027, 0), (.029, .004), (.029, .010), (.026, .013), (0, .013)], capc, (0, 0, 1), 40), rbox(capc + [0, 0, .015], (.013, .046, .010), .004)) - U([cyl(capc + V(.0295 * math.cos(t), .0295 * math.sin(t), -.01), capc + V(.0295 * math.cos(t), .0295 * math.sin(t), .03), .0022, n=8) for t in np.linspace(0, 2 * np.pi, 19)[:-1]])
E('engine_cover', 'Engine cover', [(W2C(U(base, lip) - hole - cyl(capc - [0, 0, .05], capc + [0, 0, .05], .0305, n=40)), 'plastic'), (W2C(panel), 'cover_silver'), (W2C(badge.extrude(.0016).translate((0, 0, -.0002))), 'chrome'), (W2C(letters), 'white'), (W2C(vvt), 'orange')], (0, 0, 1.44), src='pho',
  fn='Trim over the front bank and the valley between the banks. It quiets the injectors and hides the wiring.', note='Outline, ribs, badge and lettering traced from the photo.')
E('oil_cap', 'Oil filler cap', [(W2C(cap), 'plastic')], (0, -.10, 1.62), src='pho', fn='Fresh oil goes in here: 4.7 liters with a filter change, 5W-30, per the owner’s manual.')
