"""Cabin."""
from registry import *
import skin
from skin import band, level

I = 'Interior'
both = lambda m: U(m, mirror(m))
N = lambda pid, name, geo, ex, **k: P(pid, name, I, geo, ex=ex, **k)
FL = .405                                   # top of floor pan

# ---- carpet -----------------------------------------------------------------------------------------------------
top = [(.455, .640), (.470, .520), (.640, FL + .010), (2.45, FL + .010), (2.62, .485), (3.78, .485)]
cp = (ext(top + [(x + .004, z - .010) for x, z in top[::-1]], -.78, .78, 'xz') ^ level(.09)) + (ext([(-.20, .41), (-.15, .475), (.15, .475), (.20, .41)], .62, 2.42, 'yz', .02) - ext([(-.17, .40), (-.13, .462), (.13, .462), (.17, .40)], .5, 2.6, 'yz', .02))
well = both(cyl((2.9, .48, .334), (2.9, 1.0, .334), .418, n=48))
N('carpet', 'Carpet', [(cp - well, 'carpet')], (0, 0, .70), fn='Molded carpet over sound-deadening pad.')
arch = (cyl((2.9, .475, .334), (2.9, .84, .334), .432, n=48) - cyl((2.9, .487, .334), (2.9, 1.0, .334), .420, n=48)) ^ box((2.9, .7, .72), (.95, .8, .47))
qtrim = band(.055, .075) ^ ext(outline([(2.66, .50), (2.69, 1.08), (3.42, 1.10), (3.60, .50)], .04), .3, 1.1, 'xz') - cyl((2.9, .4, .334), (2.9, 1.0, .334), .418, n=48)
pil = band(.050, .064) ^ U(ext(outline([(3.47, 1.12), (3.22, 1.55), (3.36, 1.55), (3.60, 1.12)], .02), .3, 1.1, 'xz'), ext(outline([(1.585, .50), (1.600, .97), (1.480, 1.55), (1.540, 1.55), (1.665, .97), (1.640, .50)], .01), .3, 1.1, 'xz'), ext(outline([(.33, 1.10), (.98, 1.575), (1.10, 1.52), (.54, 1.07)], .01), .3, 1.1, 'xz'))
pil -= ext(off(outline(skin.WS_HALF + [(-y, z) for y, z in skin.WS_HALF[::-1]], .03), -.012), .0, 1.5, 'yz')
LR('quarter_trim', 'Rear side trim and pillar covers', I, [(U(qtrim, pil), 'trim_tan'), (arch, 'trim_tan')], ex=(0, .52, .85), fn='Panels that hide the pillars, wheel arch and wiring.')

# ---- dashboard --------------------------------------------------------------------------------------------------
sec = [(.40, .985), (.62, 1.000), (.79, .990), (.845, .955), (.850, .905), (.815, .860), (.80, .74), (.77, .655), (.66, .63), (.60, .66), (.56, .80), (.42, .90)]
dash = ext(outline(sec, .025), -.735, .735, 'xz')
inn = ext(outline([(.44, .962), (.62, .978), (.775, .966), (.815, .945), (.818, .910), (.785, .865), (.768, .75), (.745, .685), (.67, .665), (.625, .69), (.59, .80), (.45, .905)], .02), -.72, .72, 'xz')
hood_ = M.batch_hull([rbox((.70, -.385, 1.005), (.20, .40, .05), .022, 10), rbox((.83, -.385, .990), (.05, .36, .04), .018, 10)])
cut = [rbox((.86, -.385, .940), (.14, .325, .112), .025), rbox((.86, .02, .865), (.13, .235, .215), .012), rbox((.835, .43, .735), (.12, .40, .13), .015)]
vents = [(.848, y, .925) for y in (-.655, -.135, .175, .655)]
cut += [rbox(v, (.08, .115, .052), .010) for v in vents]
dash = ((dash + hood_) - inn - U(cut)) ^ level(.05)
dash += ext([(.235, 1.095), (.34, 1.088), (.46, 1.036), (.54, 1.031), (.54, 1.010), (.44, 1.010), (.33, 1.070), (.235, 1.078)], -.72, .72, 'xz') ^ level(.014)      # shelf up to the windshield
lou = U([rbox((.832, v[1], v[2] + z), (.020, .110, .0035), .001, 6) for v in vents for z in (-.016, -.005, .006, .017)])
N('dash', 'Dashboard', [(dash, 'trim_dark'), (lou, 'black')], (-.25, 0, 1.10), fn='Soft-skinned panel over a steel beam. It carries the instruments, vents and airbag.')
beam = U(cyl((.60, -.74, .82), (.60, .74, .82), .024, n=20), *[rbox((.60, y, .62), (.03, .02, .40), .004) for y in (-.10, .14)])
N('dash_beam', 'Dashboard cross beam', [(beam, 'dark_steel')], (-.10, 0, .92), fn='Steel tube between the front pillars. The steering column hangs from it.')
dials = [(-.445, .043), (-.335, .043), (-.250, .026), (-.520, .026)]
cl_ = [(rbox((.795, -.385, .940), (.012, .325, .112), .004), 'screen'), (U([rev([(r - .0022, 0), (r, 0), (r, .0025), (r - .0022, .0025)], (.8015, y, .938), (1, 0, 0), 40) for y, r in dials] + [box((.8022, y + math.cos(q) * r * .86, .938 + math.sin(q) * r * .86), (.0014, .0012, r * .16), rot('x', math.degrees(q) - 90)) for y, r in dials for q in np.linspace(-.75, 3.9, 13)]), 'dial'),
       (U([M.batch_hull([rbox((.804, y, .938), (.002, .004, .004), .0008, 6), rbox((.804, y - math.cos(.55) * r * .75, .938 - math.sin(.55) * r * .75), (.002, .0016, .0016), .0005, 6)]) for y, r in dials]), 'orange')]
N('cluster', 'Instrument cluster', cl_, (-.05, 0, 1.24), fn='Speed, engine speed, fuel and temperature.', note='Dial layout is a stand-in.')
rad = [(rbox((.812, .02, .905), (.05, .205, .052), .004), 'black'), (rbox((.8385, .02, .918), (.003, .115, .018), .001), 'screen'), (U([cyl((.838, .02 + s * .078, .905), (.853, .02 + s * .078, .905), .0125, n=20) for s in (-1, 1)] + [rbox((.839, .02 - .05 + i * .02, .892), (.006, .015, .008), .0015, 6) for i in range(6)]), 'plastic')]
N('radio', 'Radio', rad, (.12, 0, 1.22), fn='Audio head unit.')
hv = [(rbox((.812, .02, .838), (.05, .205, .056), .004), 'black'), (U([cyl((.838, .02 + y, .838), (.856, .02 + y, .838), .0175, n=24) for y in (-.066, 0, .066)]), 'plastic')]
N('climate', 'Climate controls', hv, (.12, 0, 1.10), fn='Temperature, fan speed and vent selection.')
box_ = rbox((.838, .43, .735), (.022, .385, .118), .008) + rbox((.760, .43, .720), (.14, .33, .085), .012)
N('glovebox', 'Glovebox', [(box_, 'trim_tan')], (.18, .08, 1.02), fn='Unclips to reach the cabin air path and the engine computer.')
hvac = U(rbox((.545, .03, .72), (.20, .30, .24), .03), rbox((.52, .27, .70), (.18, .22, .17), .03), cyl((.52, .42, .63), (.52, .42, .76), .075, n=32))
N('hvac', 'Heater and A/C unit', [(hvac, 'plastic')], (-.15, 0, .96), fn='Blower, evaporator and heater core. Doors inside blend hot and cold air.', note='Internal layout is estimated.')
N('airbag_p', 'Passenger airbag', [(rbox((.665, .43, .952), (.14, .30, .045), .012), 'cloth_light')], (-.05, .10, 1.36), fn='Folded cushion under a hinged dash cover.')
N('console', 'Lower center console', [(rbox((.80, .02, .59), (.13, .22, .21), .025) - rbox((.84, .02, .63), (.10, .18, .06), .012), 'trim_dark')], (.12, 0, .92), fn='Storage and cup holders below the radio.', note='Shape is estimated.')

# ---- driver controls --------------------------------------------------------------------------------------------
SC, sd = V(.905, -.385, .905), V(.46, 0, .30)
sd = sd / np.linalg.norm(sd)
F = frame(sd)
ring = pipe([SC + .186 * (math.cos(a) * F[:, 0] + math.sin(a) * F[:, 1]) for a in np.linspace(0, 2 * np.pi, 49)[:-1]], .0145, 14, smooth=False, closed=True)
spk = [M.batch_hull([ball(SC - sd * .012 + .165 * (math.cos(a) * F[:, 0] + math.sin(a) * F[:, 1]) * 1.06, .011, 10), rbox(SC - sd * .022 + .06 * (math.cos(a) * F[:, 0] + math.sin(a) * F[:, 1]), (.028, .028, .028), .010)]) for a in np.radians([12, 168, 215, 325])]
hubc = place(M.batch_hull([rbox((0, 0, -.004), (.150, .125, .035), .017, 10), rbox((0, 0, -.045), (.095, .090, .03), .012, 10)]), SC - sd * .006, F)
N('steering_wheel', 'Steering wheel', [(U(ring, spk), 'trim_dark')], (.25, -.05, 1.30), fn='Steers through the column and rack.')
N('airbag_d', 'Driver airbag', [(hubc, 'trim_tan')], (.42, -.05, 1.42), fn='Folded cushion and inflator in the wheel hub.', note='Disconnect the battery and wait as the manual directs before service.')
col = U(cyl(SC - sd * .05, SC - sd * .42, .022, n=20))
shr = M.batch_hull([rbox(SC - sd * .075, (.05, .10, .095), .018, R=F), rbox(SC - sd * .22, (.05, .085, .085), .018, R=F)])
stk = U(pipe([SC - sd * .085 + F[:, 0] * 0, SC - sd * .080 + V(0, -.09, .015), SC - sd * .07 + V(0, -.185, .03)], .007, 10), pipe([SC - sd * .085, SC - sd * .080 + V(0, .09, .005), SC - sd * .07 + V(0, .170, .01)], .007, 10))
N('column', 'Steering column', [(col, 'steel'), (shr, 'trim_dark'), (stk, 'black')], (.08, -.05, 1.16), fn='Collapses in a crash. Carries the ignition, turn signal and wiper switches.')
N('shifter', 'Gear selector', [(pipe([SC - sd * .13, SC - sd * .12 + V(.02, .10, .02), SC - sd * .06 + V(.02, .20, -.03)], .0075, 10), 'chrome'), (cyl(SC - sd * .06 + V(.02, .19, -.026), SC - sd * .055 + V(.025, .235, -.045), .013, n=20), 'black')], (.18, .10, 1.24), fn='Column-mounted lever: P, R, N, D and lower ranges.')
p1 = SC - sd * .42
ish = U(cyl(p1, (.36, -.36, .60), .012, n=16), cyl((.36, -.36, .60), (.195, -.335, .435), .012, n=16), *[ball(q, .024, 16) for q in (p1, (.36, -.36, .60), (.195, -.335, .435))])
P('inter_steer', 'Steering intermediate shaft', 'Suspension & steering', [(ish, 'steel')], ex=(.0, 0, .70), fn='Two universal joints carry steering through the firewall to the rack.')
ped = lambda y, w, h, x=.0: U(rbox((.545 + x, y, .545), (.012, w, h), .005, R=rot('y', -25)), pipe([(.50, y, .85), (.50, y, .72), (.535 + x, y, .575)], .008, 8, 4))
N('pedals', 'Pedals', [(U(ped(-.375, .095, .052), ped(-.245, .050, .115, .01)), 'black')], (.02, -.05, .98), fn='Accelerator and brake. The parking brake pedal sits further left.')

# ---- seats ------------------------------------------------------------------------------------------------------
Rb = rot('y', 20)


def seat(x, y, z, w=.50, back=.62, head=True, arm=0, belt_=1, leg=.17):
    """Hip point at (x, y); z is the floor height under it. Returns cushions, frame, plastics."""
    s = z + leg
    q = w / 2
    cu = [M.batch_hull([rbox((x - .20, y, s + .085), (.46, w - .13, .10), .040, 12), rbox((x - .20, y, s + .060), (.50, w - .10, .08), .035, 12)])]
    cu += [M.batch_hull([rbox((x - .37, y + e * (q - .045), s + .100), (.08, .075, .09), .034, 12), rbox((x - .03, y + e * (q - .045), s + .105), (.10, .080, .10), .036, 12)]) for e in (-1, 1)]
    o = V(x + .035, y, s + .12)
    b = lambda dx, dy, dz, sz, r: rbox(o + Rb @ V(dx, dy, dz), sz, r, 12, R=Rb)
    bk_ = [M.batch_hull([b(.0, 0, .06, (.11, w - .14, .10), .040), b(.015, 0, back - .10, (.085, w - .17, .12), .038)])]
    bk_ += [M.batch_hull([b(-.030, e * (q - .050), .10, (.12, .075, .10), .034), b(-.004, e * (q - .070), back - .15, (.09, .065, .12), .030)]) for e in (-1, 1)]
    if head:
        bk_.append(M.batch_hull([b(.012, 0, back + .075, (.095, .25, .10), .040), b(.020, 0, back + .125, (.075, .21, .07), .032)]))
    ins = [rbox((x - .20, y, s + .137), (.40, w - .24, .012), .005), M.batch_hull([b(-.050, 0, .10, (.018, w - .26, .08), .008), b(-.024, 0, back - .13, (.018, w - .28, .08), .008)])]
    fr = [rbox((x - .19, y + e * (q - .10), z + .030), (.44, .030, .030), .006) for e in (-1, 1)] + [rbox((x + dx, y + e * (q - .10), z + .09), (.030, .024, .12), .005) for e in (-1, 1) for dx in (-.36, -.03)] + [rbox((x - .20, y, s + .010), (.42, w - .10, .024), .008)]
    if head:
        fr += [cyl(o + Rb @ V(.012, e * .06, back - .03), o + Rb @ V(.012, e * .06, back + .06), .006, n=12) for e in (-1, 1)]
    pl = [rbox((x + .03, y + e * (q + .004), s + .055), (.24, .016, .085), .007) for e in (-1, 1)]
    if arm:
        pl += [M.batch_hull([rbox(o + V(-.03, e * (q + .010), .22), (.07, .042, .05), .018, 10), rbox(o + V(-.33, e * (q + .010), .215), (.06, .042, .036), .016, 10)]) for e in ((-1, 1) if arm == 2 else (arm,))]
    return U(cu, bk_), U(ins), U(fr), U(pl)


def S(pid, name, geo, ex, fn, **k):
    c, i, f_, p = geo
    N(pid, name, [(c, 'cloth'), (i, 'cloth_dark'), (f_, 'dark_steel'), (p, 'trim_dark')], ex, fn=fn, **k)


zf = FL + .012
S('seat_driver', 'Driver seat', seat(1.32, -.385, zf, arm=1), (0, -.15, .85), 'Slides and reclines. The frame bolts straight to the floor.')
S('seat_pass', 'Front passenger seat', seat(1.32, .385, zf, arm=-1), (0, .15, .85), 'Slides and reclines.')
S('seat_2l', 'Second-row chair, left', seat(2.22, -.36, zf, arm=2, w=.48), (.05, -.12, .85), 'Captain’s chair. Lifts out for cargo.', note='Some trims had a bench here.')
S('seat_2r', 'Second-row chair, right', seat(2.22, .36, zf, arm=2, w=.48), (.05, .12, .85), 'Captain’s chair. Lifts out for cargo.', note='Some trims had a bench here.')
S('seat_3l', 'Third-row seat, left half', seat(3.10, -.235, .487, w=.46, back=.55, leg=.13), (.10, -.08, .85), 'One half of the split third row.')
S('seat_3r', 'Third-row seat, right half', seat(3.10, .235, .487, w=.46, back=.55, leg=.13), (.10, .08, .85), 'One half of the split third row.')
bs = lambda y: [pipe([(1.63, y * 1.02, 1.42), (1.56, y * .93, 1.27), (1.42, y * .66, .98), (1.28, y * .32, .73)], .004, 6, 6).scale([1, 1, 1])]


def strap(p, w=.045, t=.0022):
    p = catmull(p, 6)
    return U([M.batch_hull([rbox(a, (w, t, t), t * .45, 6), rbox(b, (w, t, t), t * .45, 6)]) for a, b in zip(p[:-1], p[1:])])


belts = U([strap([(1.545, s * .640, 1.36), (1.590, s * .705, 1.12), (1.630, s * .760, .80), (1.620, s * .775, .53)]) for s in (-1, 1)])
buck = U([rbox((1.36, s * .135, .72), (.028, .022, .085), .006) for s in (-1, 1)] + [rbox((1.620, s * .770, .51), (.07, .05, .09), .010) for s in (-1, 1)] + [rbox((1.542, s * .637, 1.375), (.03, .02, .05), .006) for s in (-1, 1)])
N('seat_belts', 'Front seat belts', [(belts, 'trim_dark'), (buck, 'black')], (0, 0, 1.05), fn='The most effective safety device in the van.')
mir = [(U(M.batch_hull([rbox((.945, 0, 1.445), (.035, .235, .062), .015, 10), rbox((.930, 0, 1.445), (.03, .19, .045), .012, 10)]), pipe([(.93, 0, 1.46), (.915, 0, 1.50), (.94, 0, 1.525)], .008, 10, 4)), 'black'), (rbox((.9625, 0, 1.445), (.003, .220, .050), .001), 'mirror')]
N('rear_mirror', 'Rearview mirror', mir, (-.10, 0, 2.3), fn='Interior mirror, bonded to the glass or roof.')
vis = lambda y: rbox((1.17, y * .94, 1.535), (.16, .34, .016), .007, R=rot('y', 14))
N('visors', 'Sun visors', [(U(vis(-.32), vis(.32)), 'cloth_light')], (-.05, 0, 2.3), fn='Fold down against low sun.')
hnd = lambda x, y: pipe([(x - .09, y, 1.530), (x - .07, y * .955, 1.510), (x + .07, y * .955, 1.510), (x + .09, y, 1.530)], .008, 10, 4)
N('dome', 'Dome lights and grab handles', [(U(rbox((1.85, 0, 1.588), (.13, .09, .018), .006), rbox((2.85, 0, 1.582), (.12, .08, .018), .006)), 'dial'), (both(U(hnd(1.30, .575), hnd(2.10, .585))), 'trim_tan')], (0, 0, 2.3), fn='Cabin lighting and roof handles.')
N('jack', 'Jack and tools', [(U(rbox((3.52, -.655, .56), (.24, .10, .12), .012), cyl((3.42, -.655, .63), (3.62, -.655, .63), .012, n=16)), 'dark_steel')], (.3, -.25, .75), fn='Scissor jack and wheel wrench in the rear side trim.', note='Position is estimated.')
