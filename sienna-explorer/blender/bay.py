"""Everything bolted around the engine: cooling, brakes, air intake, fluids, electrical, cowl and wipers.

Positions come from the owner's engine bay photo. Its camera was solved from the published radiator and battery sizes and the body
model, then each part was traced to a point in van coordinates. The engine compartment drawing in Toyota's 2003 owner's manual
(OM45410U) names the parts it labels. Anything neither source identifies says so in its note.
"""
from registry import *
from engine import AC_, ALT, PS, DX, DZ, PHO, W2C
from skin import value, half_width

C_, B_, F_, L_, S_ = 'Cooling', 'Brakes', 'Fuel & exhaust', 'Electrical', 'Suspension & steering'
OWNER = 'Traced from the engine bay photo. Name confirmed by the owner’s manual drawing.'
K = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=C_, **k: P(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
Q = lambda pid, name, geo, ex, src='pho', note=PHO, sys_=L_, **k: P(pid, name, sys_, geo, ex=ex, src=src, note=note, **k)
hose = lambda pts, r=.010, n=12, sub=6: pipe(pts, r, n, sub)


def clamp(p, d, r, w=.009):
    """Spring clamp: a flat ring with two squeeze ears."""
    p, d = V(*p), V(*d) / np.linalg.norm(d)
    F = frame(d)
    e = F[:, 1] * (r + .007)
    return U(rev([(r - .0005, -w / 2), (r + .0016, -w / 2), (r + .0016, w / 2), (r - .0005, w / 2)], p, d, 32), *[rbox(p + e + F[:, 0] * q, (.0025, .014, .007), .001, 6, R=F) for q in (-.0055, .0055)])


# ---- radiator, condenser, fans ----------------------------------------------------------------------------------
RX, RW, RH, RT_ = -.625, .7176, .4493, .0254            # published core of a replacement radiator for this van
R1 = .795                                                # height of the crimped seam under the top tank
RC = R1 - RH / 2
core = lambda x, w, h, z, t, n, dz: U([box((x, 0, z - h / 2 + (i + .5) * h / n), (t, w, dz)) for i in range(n)])
tank = lambda z0, z1: U(M.batch_hull([rbox((RX + .007, .002, (z0 + z1) / 2), (.070, .572, z1 - z0), .016, 10)]), rbox((RX, 0, (z0 + z1) / 2 - .008 * (1 if z1 > RC else -1)), (.056, .716, (z1 - z0) - .016), .012))
crimp = lambda z: U(rbox((RX, 0, z), (.058, .722, .008), .002), *[box((RX - .029, y, z), (.003, .008, .014)) for y in np.linspace(-.35, .35, 41)])
port = lambda p, L=.055, r=.0165: U(cyl(p, V(*p) + [L, 0, 0], r, n=24), cyl(V(*p) + [L - .012, 0, 0], V(*p) + [L - .006, 0, 0], r + .0025, n=24))
IN, OUT = V(RX + .034, .262, .820), V(RX + .034, -.270, .323)
K('radiator', 'Radiator', [(core(RX, RW, RH, RC, .0254, 40, .0032), 'alu'), (box((RX, 0, RC), (.007, RW, RH)), 'dark_steel'), (U(tank(R1 + .002, R1 + .050), tank(R1 - RH - .046, R1 - RH - .002), port(IN), port(OUT)), 'plastic'), (U(crimp(R1), crimp(R1 - RH)), 'alu')],
  (-.62, 0, 0), src='pub', fn='Sheds engine heat to the passing air.', note='Core is drawn at the published 718 × 449 × 25 mm of a replacement unit. The hose ports are placed from the photo.')
mt = lambda y: (U(rev([(.006, 0), (.022, 0), (.024, .005), (.020, .010), (.014, .010), (.012, .014), (.006, .014)], (-.622, y, R1 + .036), (0, 0, 1), 32)), U(M.batch_hull([rbox((-.628, y, R1 + .046), (.050, .036, .0035), .0015), rbox((-.664, y, R1 + .040), (.012, .030, .0035), .0015)]) - cyl((-.622, y, .7), (-.622, y, 1), .0205, n=28), rbox((-.669, y, R1 + .022), (.0035, .030, .040), .0015), rbox((-.688, y, R1 + .004), (.040, .030, .0035), .0015), cyl((-.690, y, R1 + .004), (-.690, y, R1 + .013), .0065, n=6)))
m1, m2 = mt(.324), mt(-.306)
K('radiator_mounts', 'Radiator top mounts', [(U(m1[0], m2[0]), 'rubber'), (U(m1[1], m2[1]), 'rust')], (-.70, 0, .34), fn='Rubber bushings that let the radiator float while the body shakes.')
CX = RX - .047
K('condenser', 'A/C condenser', [(core(CX, .66, .38, RC, .012, 34, .0026), 'alu'), (U(box((CX, 0, RC), (.004, .66, .38)), *[cyl((CX, s * .335, RC - .195), (CX, s * .335, RC + .195), .010, n=14) for s in (-1, 1)]), 'dark_steel')], (-.90, 0, 0), src='est', fn='Cools compressed refrigerant back to a liquid.', note='The owner’s manual drawing shows it ahead of the radiator. Size is estimated.')
FX_ = -.565


def fan(y, r):
    c = V(FX_, y, RC - .02)
    ring = rev([(r + .004, -.018), (r + .010, -.018), (r + .010, .018), (r + .004, .018)], c, (1, 0, 0), 56)
    bl = [place(M.batch_hull([rbox((r * .24, 0, 0), (.02, .035, .003), .001, 6), rbox((r * .95, .010, 0), (.012, .060, .003), .001, 6)]), c, frame((1, 0, 0)) @ rot('z', 360 / 7 * i) @ rot('x', 26)) for i in range(7)]
    return ring, U(bl, cyl(c - [.012, 0, 0], c + [.016, 0, 0], r * .27, n=28)), U(cyl(c + [.016, 0, 0], c + [.048, 0, 0], .034, n=28), *[rbox(c + [.020, 0, 0], (.008, 2 * r + .01, .012), .003, R=rot('x', q)) for q in (0, 60, 120)])


f1, f2 = fan(-.180, .150), fan(.180, .140)
fz_ = RC - .02
shroud = (rbox((FX_ - .020, 0, fz_), (.022, .70, .385), .008) - rbox((FX_ - .028, 0, fz_), (.022, .685, .37), .006)) - U(cyl((-.8, -.180, fz_), (-.5, -.180, fz_), .154, n=48), cyl((-.8, .180, fz_), (-.5, .180, fz_), .144, n=48))
tab = lambda y, h=.050: rbox((FX_ - .014, y, fz_ + .185 + h / 2), (.005, .030, h), .002) - rbox((FX_ - .014, y, fz_ + .185 + h - .014), (.02, .014, .014), .004)
K('fan_shroud', 'Fan shroud', [(U(shroud, f1[0], f2[0], tab(.045), tab(-.035), tab(-.262, .072)), 'plastic')], (-.42, 0, .02), src='est', fn='Makes the fans pull through the whole radiator core.', note='Only its top tabs show in the photo.')
P('fan_l', 'Radiator fan, left', C_, [(f1[1], 'black'), (f1[2], 'dark_steel')], ex=(-.27, -.06, .03), tag=dict(anim='fan', c=[FX_, -.180, float(fz_)]), fn='Electric fan for low speed and idle.', note='The owner’s manual drawing shows two. Size is estimated.')
P('fan_r', 'Radiator fan, right', C_, [(f2[1], 'black'), (f2[2], 'dark_steel')], ex=(-.27, .06, .03), tag=dict(anim='fan', c=[FX_, .180, float(fz_)]), fn='Second fan, mainly for the air conditioning.', note='The owner’s manual drawing shows two. Size is estimated.')

# ---- coolant ----------------------------------------------------------------------------------------------------
NK = V(-.110, .300, .872)                                # filler neck
K('water_outlet', 'Water outlet and filler neck', [(U(rbox((-.111, .291, .811), (.060, .046, .012), .004), pipe([(-.111, .297, .812), (-.111, .299, .840), NK], [.0185, .0165, .0145], 18, 6), cyl(NK, NK + [0, 0, .006], .0185, n=32), hose([(-.113, .302, .832), (-.130, .3095, .840), (-.165, .3125, .845)], .0175, 18), cyl(NK + [.0, .012, -.012], NK + [.004, .032, -.010], .0045, n=12)), 'alu')], (.02, .20, 1.20),
  fn='Hot coolant leaves the engine here on its way to the radiator.', note='Position traced from the photo. On this engine the pressure cap sits here, not on the radiator.')
K('radiator_cap', 'Radiator cap', [(U(rev([(0, 0), (.0195, 0), (.0210, .003), (.0210, .009), (.0175, .012), (0, .0125)], NK + [0, 0, .005], (0, 0, 1), 40), rbox(NK + [0, 0, .0185], (.012, .044, .006), .0025, R=rot('z', 20))), 'yellow')], (.02, .20, 1.38), fn='Holds the cooling system under pressure so the coolant boils later.', note='Traced from the photo. Never open it on a hot engine.')
up = [IN + [.026, 0, 0], (-.538, .264, .820), (-.492, .278, .818), (-.442, .322, .824), (-.392, .336, .834), (-.300, .334, .843), (-.215, .322, .846), (-.150, .3115, .844)]
K('hose_upper', 'Upper radiator hose', [(hose(up, .0218, 20, 7), 'rubber')], (-.30, .14, .85), fn='Hot coolant from engine to radiator.', note='Traced from the photo. Port size from a published replacement radiator.')
K('hose_clamps', 'Hose clamps', [(U(clamp((-.548, .2630, .820), (1, 0, 0), .0222), clamp((-.166, .3135, .8455), (-.9, .16, .03), .0222), clamp((-.342, -.0990, .6675), (-1, -.2, .05), .0222), clamp(OUT + [.042, 0, 0], (1, 0, 0), .0222)), 'copper')], (-.34, .04, 1.02), fn='Spring clamps that keep squeezing as the hoses heat, cool and age.')
lo = [OUT + [.026, 0, 0], (-.540, -.270, .325), (-.500, -.268, .385), (-.480, -.255, .495), (-.460, -.226, .585), (-.425, -.170, .645), (-.382, -.118, .669), (-.325, -.096, .667)]
K('hose_lower', 'Lower radiator hose', [(hose(lo, .0218, 20, 7), 'rubber')], (-.42, -.20, .16), fn='Cooled coolant back to the engine.', note='The top half is traced from the photo. The run down to the radiator is hidden.')
th = U(hose([(-.345, -.0995, .666), (-.300, -.0985, .669), (-.268, -.0980, .670)], .0175, 18), rev([(0, 0), (.034, 0), (.034, .010), (.028, .016), (.018, .026), (0, .026)], (-.262, -.0975, .672), (-1, 0, 0), 32), M.batch_hull([cyl((-.262, -.0975, .672), (-.240, -.0975, .672), .032, n=28), rbox((-.222, -.0800, .672), (.050, .034, .056), .008)]))
K('thermostat', 'Water inlet and thermostat housing', [(th, 'alu')], (-.24, -.20, .62), fn='Stays shut until the engine warms, then lets coolant circulate through the radiator.', note='The photo shows the lower hose ending here. The housing shape is estimated.')
K('heater_hoses', 'Heater hoses', [(U(hose([(-.055, -.055, .705), (.05, -.105, .735), (.18, -.10, .74), (.33, -.05, .72)]), hose([(-.055, -.050, .675), (.05, -.130, .690), (.18, -.135, .69), (.33, -.09, .68)])), 'rubber')], (.12, 0, .98), src='est', fn='Send hot coolant to the heater core behind the dash.', note='Routing is estimated.')
K('bypass_hose', 'Slim hose beside the upper hose', [(hose([(-.150, .405, .772), (-.208, .432, .800), (-.258, .428, .812), (-.345, .398, .805), (-.425, .362, .790), (-.462, .338, .750), (-.462, .326, .690)], .0082), 'rubber')], (-.12, .30, .92), note='Traced from the photo. Where each end goes is hidden, so its job is not identified.')
K('overflow_hose', 'Overflow hose', [(hose([NK + [.004, .034, -.010], (-.112, .390, .884), (-.146, .462, .882), (-.196, .522, .872), (-.243, .566, .856), (-.272, .588, .838)], .0062), 'rubber')], (-.10, .34, 1.12), fn='When hot coolant expands past the cap, it travels through this hose and is drawn back later.')
bt = U(M.batch_hull([rbox((-.288, .578, .800), (.050, .068, .030), .012), rbox((-.330, .556, .700), (.052, .066, .030), .012)]), cyl((-.284, .582, .810), (-.274, .587, .832), .013, n=20), cyl((-.274, .587, .826), (-.271, .589, .846), .0075, n=16))
K('overflow_bottle', 'Narrow bottle on the overflow hose', [(bt, 'tank')], (-.18, .46, .98), fn='Catches coolant pushed out through the radiator cap.', note='Clear in the photo, but the owner’s manual drawing does not label it. It may be one unit with the coolant reservoir.')
co = U(M.batch_hull([rbox((-.376, .651, .800), (.092, .070, .040), .016), rbox((-.378, .650, .690), (.096, .072, .040), .016)]), M.batch_hull([cyl((-.350, .653, .812), (-.345, .654, .846), .020, n=28), rbox((-.360, .652, .812), (.050, .050, .02), .008)]))
K('overflow', 'Coolant reservoir', [(co, 'tank'), (U(rev([(0, 0), (.0225, 0), (.0225, .014), (.018, .018), (0, .018)], (-.345, .654, .844), (.08, .03, 1), 36), rbox((-.324, .640, .858), (.022, .016, .008), .003)), 'plastic')], (-.30, .55, .84), fn='Takes up coolant as it expands and returns it as it cools. The system holds 10.4 liters.', note=OWNER)
wa = U(M.batch_hull([rbox((-.440, .563, .768), (.080, .094, .034), .014), rbox((-.458, .562, .700), (.088, .100, .040), .014)]), M.batch_hull([rbox((-.458, .562, .700), (.088, .100, .040), .014), rbox((-.460, .590, .585), (.090, .10, .05), .016)]), cyl((-.438, .582, .775), (-.434, .586, .802), .0225, n=30))
K('washer', 'Washer fluid tank', [(wa, 'tank'), (U(rev([(0, 0), (.029, 0), (.030, .004), (.027, .011), (0, .012)], (-.434, .586, .800), (.15, .04, 1), 40), rbox((-.431, .587, .814), (.010, .038, .006), .0025, R=rot('z', 25))), 'plastic')], (-.44, .60, .52), fn='Feeds the windshield and rear window washers.', note=OWNER + ' The lower half is hidden.')

# ---- power steering ---------------------------------------------------------------------------------------------
pr = M.batch_hull([rbox((-.186, .620, .800), (.098, .112, .050), .014), rbox((-.196, .606, .756), (.074, .084, .030), .012)])
K('ps_reservoir', 'Power steering reservoir', [(pr, 'aged'), (U(rev([(0, 0), (.036, 0), (.038, .004), (.038, .014), (.030, .022), (0, .022)], (-.158, .628, .826), (0, 0, 1), 44) - U([cyl((-.158 + .0385 * math.cos(t), .628 + .0385 * math.sin(t), .82), (-.158 + .0385 * math.cos(t), .628 + .0385 * math.sin(t), .86), .0018, n=6) for t in np.linspace(0, 2 * np.pi, 33)[:-1]])), 'plastic')],
  (.04, .55, 1.06), sys_=S_, fn='Holds the hydraulic fluid for the steering.', note=OWNER + ' The plastic has yellowed in the photo.')
bo_ = [V(-.158, .628, .848) + V(.10, .0, 1) * t for t in np.linspace(0, .046, 17)]
K('ps_boot', 'Corrugated boot and clamp', [(pipe(bo_, [.031, .019], 24, smooth=False, ribs=.14), 'rubber'), (U(cyl((-.1535, .628, .892), (-.150, .628, .930), .0185, n=30), rev([(.018, 0), (.0205, 0), (.0205, .006), (.018, .006)], (-.1508, .628, .920), (.1, 0, 1), 32), rbox((-.1505, .605, .923), (.010, .012, .009), .002)), 'alu')], (.10, .60, 1.30), sys_=S_, note='Clear in the photo above the power steering cap, but neither source says what it does.')
K('ps_hoses', 'Power steering hoses', [(U(hose([(-.170, .568, .772), (-.186, .540, .776), (-.208, .520, .764), (-.230, .524, .735), (-.232, .548, .690), (-.200, .560, .662), (-.130, .562, .648), (-.030, .545, .650), (.070, .450, .690), (.115, .375, .735), (PS[0] + .010, .353, PS[1] + .064)], .0085), hose([(PS[0] + .030, .345, PS[1] - .020), (.195, .310, .580), (.240, .16, .480), (.232, -.10, .420), (.207, -.215, .386)], .0070)), 'rubber'), (U(clamp((-.179, .555, .775), (-.4, -.9, .1), .0088, .007), clamp((-.2215, .521, .718), (0, -.2, 1), .0088, .007)), 'steel')], (.16, .42, .80), sys_=S_, fn='Return fluid to the pump and send pressure to the rack.', note='The top of the return hose is traced from the photo; the rest is estimated.')

# ---- air conditioning lines -------------------------------------------------------------------------------------
fit_ = lambda p, d, r=.014, L=.030: U(cyl(V(*p) - V(*d) * L / 2, V(*p) + V(*d) * L / 2, r, n=20), cyl(V(*p) - V(*d) * L * .18, V(*p) + V(*d) * L * .18, r * 1.25, n=6))
K('ac_lines', 'A/C refrigerant lines', [
  (U(pipe([(AC_[0] - .020, .300, AC_[1] + .050), (-.470, .350, .510), (-.495, .425, .590), (-.450, .468, .690), (-.360, .476, .735), (-.300, .488, .748)], .0085, 12, 6), pipe([(-.385, .508, .705), (-.440, .488, .700), (-.480, .468, .694), (-.560, .440, .690), (-.630, .405, .690), (CX, .350, .680)], .0075, 12, 6), pipe([(.33, .30, .82), (.24, .42, .80), (.13, .50, .74), (-.03, .535, .712), (-.17, .530, .712), (-.270, .508, .708), (-.330, .508, .703), (-.385, .508, .705)], .0065, 12, 6)), 'alu'),
  (U(hose([(-.300, .488, .748), (-.360, .494, .750), (-.430, .493, .756), (-.495, .494, .762), (-.545, .486, .735), (-.555, .470, .690), (-.545, .450, .640)], .0125, 16), hose([(-.300, .468, .718), (-.330, .455, .722), (-.372, .436, .720), (-.402, .408, .706), (-.440, .378, .680), (-.480, .355, .640)], .0115, 16)), 'rubber'),
  (U(fit_((-.335, .4915, .749), (-1, .1, .03)), fit_((-.372, .4940, .7505), (-1, .0, .03)), fit_((-.305, .4665, .7185), (-.8, -.4, .1), .0125, .024)), 'alu_rough'), (cyl((-.442, .487, .700), (-.446, .487, .726), .0085, n=18), 'purple')], (-.22, .44, .72), fn='Carry refrigerant between compressor, condenser and evaporator.', note='The hoses, fittings and purple service cap near the front are traced from the photo. The rest is hidden.')

# ---- brake booster, master cylinder, ABS ------------------------------------------------------------------------
BX, BY, BZ = .240, -.450, .795
bo = rev([(0, 0), (.055, 0), (.108, .016), (.114, .040), (.108, .062), (.060, .078), (.030, .082), (0, .082)], (BX + .078, BY, BZ), (-1, 0, 0), 48)
P('booster', 'Brake booster', B_, [(bo, 'dark_steel')], ex=(-.10, -.20, 1.10), fn='Uses engine vacuum to multiply your pedal effort.', note='Hidden behind the air cleaner in the photo. Position is estimated from the reservoir cap.')
mc = U(cyl((BX - .002, BY, BZ), (BX - .145, BY, BZ), .0185, n=24), rbox((BX - .010, BY, BZ), (.012, .085, .055), .004))
rv = rbox((BX - .080, BY, BZ + .046), (.115, .058, .050), .012)
nk = U(pipe([(BX - .085, BY - .015, BZ + .062), (BX - .100, BY - .070, BZ + .098), (.118, -.605, .930), (.104, -.650, .950)], [.013, .013, .017, .022], 16, 6), cyl((.104, -.650, .945), (.102, -.653, .972), .025, n=32))
P('master_cyl', 'Brake master cylinder and reservoir', B_, [(mc, 'alu'), (rv, 'reservoir'), (nk, 'black'), (U(rev([(0, 0), (.0285, 0), (.0295, .004), (.027, .018), (0, .021)], (.102, -.653, .970), (-.1, 0, 1), 36), rbox((.100, -.653, .993), (.008, .036, .006), .002)), 'plastic')], ex=(-.42, -.24, 1.14), src='pho', fn='Turns pedal force into hydraulic pressure for two separate circuits.', note='The filler cap at the driver corner of the cowl is traced from the photo and named in the owner’s manual. The cylinder below it is hidden, so its place is estimated.')
P('abs', 'ABS actuator', B_, [(U(rbox((.110, -.475, .605), (.10, .070, .080), .008), cyl((.110, -.475, .64), (.110, -.475, .700), .027, n=26)), 'alu'), (rbox((.110, -.475, .557), (.105, .075, .022), .006), 'plastic')], ex=(-.22, -.62, .60), fn='Pulses brake pressure many times a second to stop a wheel locking.', note='Not visible in the photo. Position is estimated.')

# ---- air intake -------------------------------------------------------------------------------------------------
ax0, ax1, ay0, ay1 = -.172, -.030, -.594, -.286
prof = [(ax0 - .004, .806), (ax0 + .006, .910), (ax0 + .018, .924), (ax1 - .020, .950), (ax1 - .006, .938), (ax1, .806)]
low_ = [(ax0 - .004, .806), (ax0 + .006, .910), (ax0 + .018, .924), (ax1 - .020, .931), (ax1 - .006, .919), (ax1, .806)]
lid = U(ext(prof, ay0, -.400, 'xz', .006), ext(low_, -.402, ay1, 'xz', .006)) - U(ext(off(outline(prof, .006), -.0028), ay0 + .003, -.403, 'xz'), ext(off(outline(low_, .006), -.0028), -.404, ay1 - .003, 'xz')) + rbox(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .806), (.158, .322, .008), .003)
lid -= box(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .800), (ax1 - ax0 - .010, ay1 - ay0 - .008, .020))
wedge = M.batch_hull([cyl((-.100, -.392, .90), (-.100, -.392, 1.0), .006, n=14), cyl((-.02, -.322, .90), (-.02, -.322, 1.0), .006, n=14), cyl((-.02, -.462, .90), (-.02, -.462, 1.0), .006, n=14)])
floor_ = M.batch_hull([cyl((-.100, -.392, .898), (-.100, -.392, .902), .0088, n=14), cyl((-.034, -.330, .898), (-.034, -.330, .902), .0088, n=14), cyl((-.034, -.454, .898), (-.034, -.454, .902), .0088, n=14)])
lid = (lid - wedge) + (floor_ ^ ext(low_, ay0, ay1, 'xz', .006))
low = rbox(((ax0 + ax1) / 2 - .004, (ay0 + ay1) / 2, .740), (.132, .300, .118), .022) - rbox(((ax0 + ax1) / 2 - .004, (ay0 + ay1) / 2, .755), (.125, .293, .118), .020)
low += rbox(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .796), (.158, .322, .008), .003) - box(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .796), (.132, .292, .05))
low += U([rbox((ax0 - .001, y, .776), (.012, .003, .034), .001) for y in np.linspace(ay0 + .012, ay1 - .012, 13)])
P('airbox', 'Air cleaner box', F_, [(U(lid, low), 'plastic')], ex=(-.10, -.45, .95), src='pho', fn='Holds the engine air filter.', note='Traced from the photo, including the notch in its rear edge.')
pl = U([box((ax0 + .012 + i * .0098, (ay0 + ay1) / 2, .801), (.0035, .272, .026)) for i in range(13)])
P('air_filter', 'Engine air filter', F_, [(pl, 'filter'), (rbox(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .801), (.131, .290, .010), .004) - box(((ax0 + ax1) / 2, (ay0 + ay1) / 2, .8), (.114, .272, .1)), 'rubber')], ex=(-.10, -.45, 1.24), fn='Pleated paper that stops grit reaching the cylinders. A wear item.', note='Inside the box, so its size is estimated.')
ih = [(.062, -.106, .868), (.064, -.170, .864), (.054, -.240, .858), (.044, -.310, .854), (.026, -.360, .852), (-.004, -.384, .852), (-.030, -.388, .852)]
P('intake_hose', 'Intake hose and air flow meter', F_, [(pipe(catmull(ih, 8), .034, 22, smooth=False, ribs=.09), 'rubber'), (U(cyl((-.046, -.392, .900), (-.046, -.392, .916), .020, n=26), rbox((-.046, -.392, .918), (.030, .040, .010), .004)), 'plastic'), (rbox((-.046, -.350, .915), (.020, .026, .018), .004), 'white')], ex=(-.02, -.30, 1.12), src='pho', fn='The meter measures incoming air so the computer can match it with fuel.', note='The ribbed hose and the plug in the air cleaner notch are traced from the photo. That the plug is the air flow meter is likely, not confirmed.')
P('breather_hose', 'Large hose from the air cleaner', F_, [(hose([(-.052, -.292, .884), (-.062, -.262, .888), (-.098, -.218, .892), (-.150, -.182, .884), (-.194, -.166, .850), (-.212, -.162, .790), (-.214, -.160, .725)], .0205, 20, 7), 'rubber')], ex=(-.10, -.34, 1.36), src='pho', note='Traced from the photo down to where it passes behind the engine cover. Its lower end is hidden, so its job is not identified.')
rs_ = M.batch_hull([rbox((.022, -.135, .938), (.030, .040, .030), .008), rbox((.022, -.268, .938), (.030, .040, .030), .008), rbox((-.052, -.200, .928), (.020, .070, .022), .007), rbox((-.030, -.268, .938), (.030, .030, .026), .007)])
P('resonator', 'Black box behind the throttle', F_, [(rs_ - rbox((-.062, -.195, .930), (.02, .055, .012), .004), 'plastic'), (U([cyl((.018 - .014 * (i % 2), -.130 - i * .018, .948), (.018 - .014 * (i % 2), -.130 - i * .018, .9545), .0035, n=10) for i in range(8)]), 'steel'), (rbox((-.004, -.318, .946), (.034, .056, .012), .003, R=rot('y', -14)), 'yellow'), (rbox((.006, -.300, .934), (.030, .080, .006), .002), 'dark_steel')], ex=(.06, -.20, 1.52), src='pho', note='Traced from the photo with the yellow label beside it. Probably an intake silencer; not confirmed.')
P('rear_box', 'Ribbed black box', L_, [(U(M.batch_hull([rbox((-.092, .535, .836), (.072, .112, .040), .006), rbox((-.090, .535, .812), (.062, .098, .02), .005)]), rbox((-.096, .562, .860), (.070, .058, .014), .004), rbox((-.090, .505, .865), (.070, .050, .022), .004), *[rbox((-.128, y, .846), (.005, .004, .030), .001) for y in (.485, .505, .545, .565, .585)]), 'plastic')], ex=(.12, .52, 1.36), src='pho', note='Clear in the photo beside the strut tower. The owner’s manual drawing does not label it, so its contents are not identified.')

# ---- battery ----------------------------------------------------------------------------------------------------
QC, QR = V(-.366, -.444, 0), rot('z', -7.4)
QZ0, QZ1 = .5754, .804
qp = lambda x, y, z: QC + QR @ V(x, y, z)
qb = lambda c, s, r: rbox(qp(*c), s, r, R=QR)
qh = QZ1 - QZ0
bat = U(qb((0, 0, QZ0 + qh * .43), (.166, .264, qh * .86), .006), qb((0, 0, QZ1 - .018), (.173, .2707, .036), .006))
Q('battery', 'Battery', [(bat, 'plastic'), (qb((-.036, .0, QZ1 + .0002), (.060, .236, .0016), .0006), 'white'), (U(*[qb((.040 + .018 * i, 0, QZ1 + .001), (.004, .20, .005), .0015) for i in range(1)], *[cyl(qp(.012, y, QZ1), qp(.012, y, QZ1 + .004), .010, n=20) for y in np.linspace(-.10, .10, 6)]), 'black'), (U(*[rev([(0, 0), (r, 0), (r - .001, .018), (0, .018)], qp(.060, s * .100, QZ1), (0, 0, 1), 24) for s, r in ((1, .0098), (-1, .0090))]), 'machined')], (-.55, -.40, .74), src='pub', fn='Stores the energy that cranks the engine.', note='Drawn as a group 24F battery, 271 × 173 × 229 mm. Fitment lists also name groups 35 and 34R. Position and angle come from the photo.')
flat = lambda pts, w, t: U([M.batch_hull([rbox(p, (t, w, t), t / 2.1, 6) for p in (V(*a), V(*b))]) for a, b in zip(pts[:-1], pts[1:])])
sp = [(-.258, -.472, .745), (-.264, -.470, .806), (-.276, -.468, .8125), (-.452, -.457, .8125), (-.466, -.460, .800), (-.504, -.474, .706), (-.530, -.482, .694)]
Q('battery_clamp', 'Battery hold-down strap', [(U(flat(sp, .022, .004), rbox((-.262, -.480, .8125), (.014, .110, .004), .0015), cyl((-.522, -.480, .690), (-.522, -.480, .706), .007, n=6)), 'rust')], (-.62, -.42, 1.10), fn='A loose battery vibrates itself to death. The strap matters.')
Q('battery_tray', 'Battery tray', [(U(qb((0, 0, QZ0 - .008), (.186, .284, .012), .004), *[qb((s * .091, 0, QZ0 + .006), (.004, .284, .030), .0015) for s in (-1, 1)], rbox((-.522, -.492, .672), (.030, .050, .030), .004), rbox((-.502, -.525, .600), (.056, .030, .070), .006), rbox((-.330, -.505, .5425), (.12, .06, .040), .006)), 'dark_steel')], (-.42, -.36, .32), src='est', fn='Bolted shelf that carries the battery’s weight.', note='Mostly hidden under the battery.')
cab = lambda pts, r=.0065, sub=5: pipe(pts, r, 10, sub)
pp, pn = qp(.060, .100, QZ1 + .012), qp(.060, -.100, QZ1 + .012)
term = lambda c, a: U(rev([(.0085, -.008), (.0145, -.008), (.0145, .008), (.0085, .008)], c, (0, 0, 1), 24), rbox(c + [math.cos(a) * .020, math.sin(a) * .020, 0], (.022, .018, .013), .003, R=rot('z', math.degrees(a))), cyl(c + [math.cos(a) * .026, math.sin(a) * .026, -.012], c + [math.cos(a) * .026, math.sin(a) * .026, .014], .0045, n=6))
Q('battery_cables', 'Battery cables', [(term(pp, 2.0), 'alu_rough'), (U(M.batch_hull([rbox(pp + [.020, .020, .010], (.012, .034, .024), .005), rbox(pp + [.018, .042, .002], (.014, .022, .016), .005)]), cab([pp + [-.002, .040, 0], (-.296, -.302, .800), (-.268, -.292, .745), (-.262, -.285, .640), (-.290, -.255, .565), (-.315, -.235, .538)])), 'red_plastic'), (cab([pp + [.004, .036, 0], (-.330, -.300, .822), (-.400, -.284, .800), (-.455, -.300, .768)], .0050), 'loom'), (term(pn, -2.2), 'copper'), (U(cab([pn + [-.014, -.022, 0], (-.312, -.594, .815), (-.262, -.600, .800), (-.250, -.598, .700), (-.262, -.585, .600)]), cab([pn + [-.012, -.022, .002], (-.345, -.597, .818), (-.352, -.5985, .770), (-.356, -.600, .690), (-.360, -.660, .630)], .0050)), 'loom')], (-.45, -.30, 1.02), fn='Heavy cables to the starter, the fuse box and the body ground.', note='The terminals are placed from the photo; the hidden runs are estimated.')

# ---- fuse boxes, computer ---------------------------------------------------------------------------------------
Q('fuse_box', 'Fuse and relay box, front', [(U(M.batch_hull([rbox((-.507, -.328, .745), (.088, .172, .040), .006), rbox((-.507, -.328, .690), (.074, .158, .030), .006)]), rbox((-.507, -.300, .768), (.082, .112, .022), .006), rbox((-.507, -.385, .763), (.078, .050, .012), .005), rbox((-.520, -.420, .735), (.040, .020, .014), .004)) - box((-.507, -.324, .7515), (.072, .148, .030)), 'plastic')], (-.44, -.46, .92), fn='Protects and switches the high-current circuits.', note=OWNER)
fz = [rbox((-.533 + i * .014, -.360 + j * .021, .752), (.005, .014, .014), .001, 6) for i in range(4) for j in range(4)]
Q('fuses', 'Fuses and relays', [(U(fz[:9]), 'coolant'), (U(fz[9:]), 'blue'), (U([rbox((-.516 + i * .026, -.268, .752), (.022, .022, .022), .003, 6) for i in range(2)]), 'dark_steel')], (-.44, -.46, 1.10), src='est', fn='Each fuse melts before its wire can.', note='Layout inside the box is simplified.')
P('fuse_box_2', 'Fuse and relay box, side', L_, [(U(M.batch_hull([rbox((-.330, -.6365, .838), (.200, .063, .034), .007), rbox((-.330, -.638, .770), (.190, .058, .030), .007)]), rbox((-.155, -.654, .836), (.160, .056, .016), .004), rbox((-.155, -.676, .800), (.150, .010, .080), .003), *[rbox((-.415 + i * .043, -.6365, .856), (.004, .058, .006), .0015) for i in range(5)]), 'plastic'), (rbox((-.351, -.632, .8565), (.030, .024, .0045), .0005), 'white')], ex=(-.20, -.66, 1.00), src='pho', fn='A second block of fuses and relays along the driver fender.', note='The owner’s manual drawing shows two engine bay fuse blocks. Traced from the photo.')
Q('cruise_actuator', 'Cruise control actuator', [(U(M.batch_hull([rbox((-.300, -.238, .790), (.060, .100, .030), .012), rbox((-.352, -.238, .748), (.012, .092, .020), .005), cyl((-.316, -.238, .700), (-.316, -.238, .755), .051, n=44)]), rbox((-.318, -.238, .690), (.084, .104, .022), .008), rbox((-.318, -.238, .664), (.074, .092, .034), .008)), 'plastic')], (-.32, -.40, .80), fn='Pulls the throttle for you to hold a set speed.', note='The black dome and its cables are clear in the photo. Its name is judged from the cables, not confirmed.')
Q('throttle_cables', 'Throttle and cruise cables', [(U(cab([(.010, -.112, .888), (-.050, -.190, .872), (-.100, -.222, .846), (-.190, -.236, .826), (-.262, -.240, .812), (-.300, -.238, .792)], .0045), cab([(.014, -.108, .880), (-.060, -.180, .858), (-.140, -.206, .822), (-.215, -.202, .796), (-.285, -.182, .776), (-.330, -.172, .766), (-.405, -.166, .722), (-.456, -.164, .670), (-.470, -.168, .600), (-.466, -.172, .530)], .0048), cab([(-.110, -.200, .790), (-.200, -.194, .778), (-.262, -.176, .772), (-.330, -.161, .757), (-.402, -.154, .716), (-.454, -.152, .664), (-.468, -.155, .600), (-.464, -.159, .530)], .0048), cab([(.012, -.098, .894), (.030, -.115, .910), (.085, -.200, .914), (.200, -.300, .895), (.332, -.345, .845)], .0045)), 'rubber')], (-.18, -.32, 1.16), fn='Steel wires in sleeves. One runs from the pedal, one from the cruise control.', note='The three cables beside the engine cover are traced from the photo. Where two of them end is hidden.')
Q('ecu', 'Engine computer', [(rbox((.52, .620, .74), (.035, .20, .15), .004), 'alu'), (rbox((.500, .620, .675), (.03, .17, .022), .004), 'white')], (.0, .30, 1.10), src='est', fn='Reads the sensors and sets spark and fuel for every combustion event.', note='Position is estimated: behind the glovebox.')
run = [cab([(.33, .20, .80), (.20, .330, .78), (.13, .310, .825), (.02, .290, .840), (-.045, .269, .842)], .0080), cab([(-.045, .269, .842), (-.200, .269, .842), (-.250, .250, .840), (-.262, .165, .838), (-.264, .045, .838), (-.262, -.100, .800), (-.250, -.165, .720), (-.255, -.270, .660)], .0075), cab([(.33, .18, .80), (.182, .27, .76), (.172, .05, .80), (.10, -.150, .74), (-.16, -.240, .690), (-.255, -.270, .660)], .008),
       cab([(-.505, -.400, .690), (-.560, -.470, .680), (-.690, -.500, .690), (-.728, -.40, .722), (-.728, .40, .722), (-.690, .50, .690), (-.560, .665, .700)], .0070), cab([(-.262, -.100, .800), (-.300, -.098, .745), (-.345, -.076, .700), (-.352, -.040, .660)], .0045), cab([(-.262, .165, .838), (-.300, .257, .834), (-.350, .292, .790), (-.395, .300, .722)], .0045)]
run += [cab([(-.263, y - .012, .838), (-.312, y - .012, .834)], .004) for y in (.230, .125, .020)] + [cab([(.172, y, .800), (.140, y, .812)], .004) for y in (.268, .163, .058)]
Q('harness_engine', 'Engine wiring harness', [(U(run), 'loom'), (U(rbox((-.350, -.034, .645), (.026, .030, .016), .004), rbox((-.352, -.024, .628), (.022, .010, .020), .003), rbox((-.352, -.044, .628), (.022, .010, .020), .003)), 'orange'), (rbox((-.206, .487, .742), (.050, .032, .024), .005, R=rot('z', 30)), 'plastic')], (-.10, 0, 1.30), src='est', fn='Connects the engine computer to every sensor, coil and injector.', note='The orange plug under the engine cover is traced from the photo. Routing is estimated.')
fl = [cab([(.40, s * .70, .62), (.50, s * .795, .425), (1.5, s * .80, .415), (2.5, s * .78, .420), (2.62, s * .70, .52), (3.3, s * .72, .52), (3.72, s * .74, .82)], .009) for s in (-1, 1)] + [cab([(.42, -.66, .82), (.435, -.3, .84), (.435, .3, .84), (.42, .66, .82)], .012)]
Q('harness_body', 'Body wiring harness', [(U(fl), 'loom')], (0, 0, .82), src='est', fn='Runs along both sills to the lights, doors and rear accessories.', note='Routing is estimated.')
hn = lambda y: U(rev([(0, 0), (.042, 0), (.044, .010), (.030, .022), (0, .026)], (-.782, y, .50), (-1, 0, 0), 32), rbox((-.774, y, .53), (.006, .016, .08), .002))
Q('horns', 'Horns', [(U(hn(-.11), hn(.11)), 'dark_steel')], (-.98, 0, .30), src='est', fn='A high and a low note, sounded together.', note='Position is estimated.')

# ---- cowl, seal, wipers -----------------------------------------------------------------------------------------
_z = np.arange(.70, 1.40, .001)


def top_z(x, y):
    """Height of the body skin above a point."""
    v = value(np.column_stack([np.full_like(_z, x), np.full_like(_z, y), _z]))
    return float(_z[np.nonzero(v < 0)[0].max()])


SX = lambda y: .023 - .042 * (y / .70) ** 2              # line of the weatherstrip
sl = [V(SX(y), y, top_z(SX(y), y) - .0440) for y in np.linspace(-.690, .690, 29)]
P('hood_seal', 'Hood weatherstrip', 'Body', [(U(pipe(sl, .0085, 12, 3), pipe([p + V(.012, 0, -.005) for p in sl], .0070, 10, 3)), 'rubber')], ex=(-.40, 0, 1.36), src='pho', fn='Seals the hood against the cowl so engine heat and fumes stay out of the cabin air intake.', note=PHO)
gp = [(.655, .875), (.246, .908), (.0, .934), (-.150, .985), (-.150, .990), (.0, .996), (.30, .990), (.655, .955)]
P('cowl_shield', 'Panel under the cowl', 'Body', [(U(ext(gp, -.022, -.018, 'yz', .004), rbox((-.012, .10, .993), (.030, .50, .004), .001), cyl((-.026, .455, .915), (-.018, .455, .915), .006, n=6)), 'panel')], ex=(-.30, .06, 1.18), src='pho', fn='Closes the gap between the engine bay and the cowl on the passenger side.', note=PHO)
nz = lambda y: U(rbox((.146, y, top_z(.146, y) + .004), (.022, .013, .016), .004), rbox((.140, y, top_z(.14, y) + .013), (.012, .009, .008), .003))
P('washer_nozzles', 'Washer nozzles', 'Body', [(U(nz(.322), nz(-.372)), 'black')], ex=(-.44, 0, 1.86), src='pho', fn='Spray washer fluid onto the glass.', note=PHO)
wm = U(cyl((.235, .06, .995), (.235, .06, 1.035), .030, n=24), rbox((.235, .095, 1.01), (.06, .05, .03), .008), pipe([(.235, .06, 1.040), (.215, -.115, 1.055), (.195, -.600, 1.045)], .006, 8, smooth=False))
Q('wiper_motor', 'Wiper motor and linkage', [(wm, 'dark_steel')], (-.10, 0, 1.40), src='est', fn='Turns motor rotation into a sweep for both arms.', note='Hidden under the cowl. Position is estimated.')


def glass_pt(y, z):
    """Point on the windshield at height z (centre line of the fitted skin, swept back toward the sides)."""
    return V(np.interp(z, [1.133, 1.240, 1.372], [.200, .392, .630]) + .205 * y * y, y, z - .010 * y * y)


def wiper(y0, y1):
    a = V(.156 + .15 * y0 * y0, y0, 0)
    a[2] = top_z(a[0], y0) + .004
    bl = [glass_pt(y1 - .29 + .58 * t, 1.136 + .014 * t) + V(-.010, 0, .012) for t in np.linspace(0, 1, 9)]
    return U(cyl(a - [0, 0, .010], a + [0, 0, .014], .016, n=24), rbox(a + [0, .010, .012], (.026, .046, .012), .005), pipe([a + [0, .02, .012], a * .5 + bl[4] * .5 + [-.012, 0, .018], bl[4] + [-.006, 0, .010]], [.0120, .0098, .0070], 10), pipe(bl, .0062, 8, 3))


Q('wipers', 'Windshield wipers', [(U(wiper(-.600, -.250), wiper(-.115, .250)), 'black')], (-.52, 0, 2.02), fn='Sweep the windshield. The rubber edges are a wear item.', note='Pivots at the center and the driver side, as in the photo.')
