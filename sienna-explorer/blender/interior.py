"""Cabin."""
from registry import *
from hardware import *
from cast import *
import fusebox as FB
from front import COL, COLD, LOWJ, SHAFT, TOE, TOWER
import skin
from skin import band, level

I = 'Interior'
both = lambda m: U(m, mirror(m))
N = lambda pid, name, geo, ex, tol=.0007, n=0, **k: P(pid, name, I, thin(geo, tol, n) if tol else geo, ex=ex, **k)
FL = .405                                   # top of floor pan
hull = lambda *a: M.batch_hull(list(a))


def lite(m, n):
    """Bring a soft shape down to about n triangles. Collapses edges by quadric error, which keeps curves round where simplify() leaves dents."""
    import bpy
    v, f = arrays(m)
    if len(f) <= n:
        return m
    me = bpy.data.meshes.new('lite')
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('lite', me)
    bpy.context.scene.collection.objects.link(ob)
    d = ob.modifiers.new('d', 'DECIMATE')
    d.ratio, d.use_collapse_triangulate = n / len(f), True
    q = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    q.calc_loop_triangles()
    v, f = np.empty(len(q.vertices) * 3), np.empty(len(q.loop_triangles) * 3, int)
    q.vertices.foreach_get('co', v)
    q.loop_triangles.foreach_get('vertices', f)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return solid(v.reshape(-1, 3), f.reshape(-1, 3))


def thin(geo, tol=.0007, n=0):
    """Drop detail nobody can see. A third entry in a (solid, material) pair is a triangle count for lite(), or 0 to leave the solid as it is. n shares that many triangles among the other solids."""
    g = [(m if k else m.simplify(tol), t, k) for m, t, *k in geo]
    c = n / max(sum(m.num_tri() for m, _, k in g if not k), 1)
    return [(lite(m, k[0]) if k and k[0] else lite(m, int(m.num_tri() * c)) if n and not k else m, t) for m, t, k in g]


def fold(pts, t, a, b, plane='xz', r=0.):
    """Sheet metal of thickness t folded along a 2D line, from a to b across the plane. r rounds the bends."""
    p = np.asarray(pts, float)
    d = np.diff(p, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]
    m = np.vstack([n[:1], (n[1:] + n[:-1]) / (1 + (n[1:] * n[:-1]).sum(1))[:, None], n[-1:]]) * t / 2
    return ext(outline(np.vstack([p + m, (p - m)[::-1]]), r), a, b, plane)



# ---- carpet -----------------------------------------------------------------------------------------------------
top = [(.455, .640), (.470, .520), (.640, FL + .010), (2.45, FL + .010), (2.62, .485), (3.78, .485)]
hump = [(-.17, .40), (-.13, .462), (.13, .462), (.17, .40)]                                     # the carpet lifts over the exhaust tunnel instead of crossing it
cp = (ext(top + [(x + .004, z - .010) for x, z in top[::-1]], -.78, .78, 'xz') ^ level(.09)) - ext([(-.17, .30), *hump, (.17, .30)], .62, 2.42, 'yz') + (ext([(-.20, .41), (-.15, .475), (.15, .475), (.20, .41)], .62, 2.42, 'yz', .02) - ext(hump, .5, 2.6, 'yz', .02))
well = both(U(cyl((2.9, .48, .334), (2.9, 1.0, .334), .418, n=48), cyl((2.79, .545, .4), (2.79, .545, .6), .0700, n=36)))
slits = U([box((.653, y, .468), (.024, .044, .03)) for y in (-.085, .085)], [box((x, y, .45), (.026, .030, .2)) for h, a, y0, r in ((1.32, (-.4335, .0635), .385, .15), (2.22, (-.426, .061), .36, .14), (3.10, (-.426, .061), .235, .13)) for x in (h + a[0], h + a[1]) for y in (y0 - r, y0 + r, -y0 - r, -y0 + r)],
          [cyl((x, -.655, .4), (x, -.655, .5), .0115, n=12) for x in (3.434, 3.606)], box((3.80, 0, .48), (.0480, 1.18, .04)))         # what passes through: feet of the dash beam braces, of the seats and of the jack bracket, and the rear end panel
N('carpet', 'Carpet', [(cp - well - slits - U([cyl((2.79, s_ * .545, .40), (2.79, s_ * .545, .60), .0740, n=40) for s_ in (-1, 1)]), 'carpet')], (0, 0, .70), fn='Molded carpet over sound-deadening pad.')
arch = (cyl((2.9, .475, .334), (2.9, .84, .334), .432, n=48) - cyl((2.9, .487, .334), (2.9, 1.0, .334), .420, n=48)) ^ box((2.9, .7, .72), (.95, .8, .47))
qtrim = band(.055, .075) ^ ext(outline([(2.66, .50), (2.69, 1.08), (3.42, 1.10), (3.60, .50)], .04), .3, 1.1, 'xz') - cyl((2.9, .4, .334), (2.9, 1.0, .334), .418, n=48)
pil = (band(.050, .064) ^ U(ext(outline([(3.47, 1.12), (3.22, 1.55), (3.36, 1.55), (3.60, 1.12)], .02), .3, 1.1, 'xz'), ext(outline([(.33, 1.10), (.98, 1.575), (1.10, 1.52), (.54, 1.07)], .01), .3, 1.1, 'xz'))) + (band(.0853, .0888) ^ ext(outline([(1.585, .50), (1.600, .97), (1.480, 1.55), (1.540, 1.55), (1.665, .97), (1.640, .50)], .01), .3, 1.1, 'xz'))      # the cover of the center pillar lies on the pillar
pil -= ext(off(outline(skin.WS_HALF + [(-y, z) for y, z in skin.WS_HALF[::-1]], .03), -.012), .0, 1.5, 'yz')
tower = lambda r, z: cyl((2.79, .545, .485), (2.79, .545, z), r, n=36) ^ box((2.79, .42, .55), (.2, .134, .3))      # the arch bulges over the rear spring's seat
arch = arch - cyl((2.79, .545, .40), (2.79, .545, .6165), .0735, n=36) + (tower(.0800, .6225) - tower(.0735, .6165))
neck = catmull([(3.300, .838, .865), (3.26, .80, .82), (3.05, .680, .60), (2.62, .60, .43), (2.40, .52, .33)], 6)      # path of the fuel filler in chassis.py, cap to tank
hump = lambda r, d: U(pipe(neck[:14] + [-.003, .001, .005], r, 12, smooth=False), cyl((3.281, .8015 - d, .838), (3.281, .90, .838), r + .0235, n=28))      # room for it, driver's side only
loom = lambda r: cyl((3.12, .7446, .7880), (3.32, .7446, .8030), r, n=12)
cover = ((hump(.0340, .0035) - hump(.0305, 0)) - cyl((2.9, .4, .334), (2.9, 1.0, .334), .424, n=48) - loom(.0125) + (loom(.0145) - loom(.0125) ^ hump(.0340, .0035))) ^ level(.058)        # with a groove for the harness
SPR = (3.4400, .7450)                                                    # middle of the rear speaker, x and z
gq = float(skin.half_width(np.array(SPR[0]), np.array(SPR[1])))
qtrim -= U([box((SPR[0], gq - .065, SPR[1] + d), (2 * math.sqrt(.049 ** 2 - d * d), .06, .0040)) for d in np.arange(-5, 6) * .0088])      # its grille
qtrim -= cyl((SPR[0], gq - .0510, SPR[1]), (SPR[0], gq, SPR[1]), .0745, n=40)
gs = gq + .0035                                                          # its rim stands clear of the panel
rq_ = lambda pts: turn(pts, (SPR[0], gs - .0530, SPR[1]), (0, 1, 0), 40)                     # along +y: out of the cabin
r3 = [(SPR[0] + .0640 * math.cos(a), gs - .0530, SPR[1] + .0640 * math.sin(a)) for a in np.radians((45, 135, 225, 315))]
rbas = U(rq_([(.0480, 0), (.0600, 0), (.0600, .0026), (.0530, .0036), (.0290, .0190), (.0290, .0172), (.0480, .0030)][::-1]), [M.batch_hull([cyl(V(*q), V(*q) + V(0, .0026, 0), .0065, n=14), cyl(V(SPR[0] + (q[0] - SPR[0]) * .84, q[1], SPR[1] + (q[2] - SPR[1]) * .84), V(SPR[0] + (q[0] - SPR[0]) * .84, q[1] + .0026, SPR[1] + (q[2] - SPR[1]) * .84), .0110, n=14)]) for q in r3])
rcone = rq_([(0, .0100), (.0140, .0100), (.0165, .0140), (.0450, .0022), (.0520, .0014), (.0520, .0032), (.0450, .0040), (.0170, .0156), (.0140, .0118), (0, .0118)][::-1])
rmag = rq_([(0, .0140), (.0280, .0176), (.0290, .0176), (.0290, .0240), (0, .0240)][::-1])
hwq = lambda x, z: float(skin.half_width(np.array(x), np.array(z)))
rfoot = [(x, hwq(x, z) - .0412, z) for x, z in ((SPR[0] - .0850, SPR[1] + .0560), (SPR[0] - .0850, SPR[1] - .0560), (SPR[0] + .0300, SPR[1] + .0980))]      # the feet lie on the inner body panel, 40 mm under the skin
rbrk = U((cyl((SPR[0], gs - .0504, SPR[1]), (SPR[0], gs - .0484, SPR[1]), .0730, n=36) - cyl((SPR[0], gs - .06, SPR[1]), (SPR[0], gs - .04, SPR[1]), .0540, n=36)),
         [M.batch_hull([rbox((SPR[0] + (q[0] - SPR[0]) * .66, gs - .0494, SPR[1] + (q[2] - SPR[1]) * .66), (.0160, .0020, .0160), .0008, 4), rbox((q[0], q[1] - .0014, q[2]), (.0170, .0026, .0170), .0010, 4)]) for q in rfoot]) - U([cyl(V(*q) - V(0, .05, 0), V(*q) + V(0, .01, 0), .0026, n=12) for q in rfoot] + [cyl(V(*q) - V(0, .01, 0), V(*q) + V(0, .02, 0), .0022, n=12) for q in r3])
rbrk -= band(.010, .0403)
rpl = plug((SPR[0] + .0390, gs - .0400, SPR[1] - .0100), (1, 0, 0), (0, 1, 0), .014, .010, .014, 2)
LR('speaker_r', 'Rear speaker', 'Electrical', [(rbas, 'dark_steel'), (rcone, 'black'), (rmag, 'steel'), (rbrk, 'plastic'), (rpl[0], 'white'), (rpl[1], 'loom')], ex=(0, .30, 1.15), fn='Plays behind the grille in the rear side panel.', note='After Toyota’s own drawings of speaker 86160-08040 and its bracket 86161-08010. Where it sits in the panel is estimated.', seats={0: [V(*q) for q in r3], 1: [(SPR[0] + .0550, gs - .0400, SPR[1] - .0100)], 2: [V(*q) - V(0, .0027, 0) for q in rfoot]})
for s, n in ((1, 'right'), (-1, 'left')):
    if s > 0:      # the arch cover gets a cap over the nut of the shock absorber (body.py: STM)
        _c = lambda x, y, z0, z1, r: cyl((x, y, z0), (x, y, z1), r, n=48)
        qtrim = qtrim - _c(2.79, .545, .44, .6165, .0735) - _c(2.960, .600, .700, .7860, .0275)
        arch = (arch - _c(2.960, .600, .700, .7860, .0275)) + (_c(2.960, .600, .7460, .7890, .0305) - _c(2.960, .600, .700, .7860, .0275))
    qg = [U(qtrim, pil), arch] if s > 0 else [U(qtrim - hump(.0305, 0), pil, cover), arch - hump(.0303, 0)]      # a hair apart, so that they stay two pieces
    qg = [U([c for c in m.decompose() if c.volume() > 1e-8]) for m in qg]          # no splinters
    P('quarter_trim_' + n[0], 'Rear side trim and pillar covers, ' + n, I, [(m if s > 0 else mirror(m), 'trim_tan') for m in qg], ex=(0, .52 * s, .85), fn='Panels that hide the pillars, wheel arch and wiring.')

# ---- dashboard --------------------------------------------------------------------------------------------------
unit_ = lambda v: V(*v) / np.linalg.norm(v)
axes_ = lambda n, side=(0, 1, 0): np.column_stack([n, side, np.cross(n, side)])         # x out of the panel along n, y to the passenger side, z up the panel
BX_, BZ_, YC = .60, .82, -.385                 # cross beam; column centre line
sec = [(.40, .985), (.62, 1.000), (.79, .990), (.845, .955), (.850, .905), (.815, .860), (.80, .74), (.77, .655), (.66, .63), (.60, .66), (.56, .80), (.42, .90)]
prof = outline(sec, .025)
dash = ext(prof, -.735, .735, 'xz')
inn = ext(outline([(.44, .962), (.62, .978), (.775, .966), (.815, .945), (.818, .910), (.785, .865), (.768, .75), (.745, .685), (.67, .665), (.625, .69), (.59, .80), (.45, .905)], .02), -.72, .72, 'xz')
under = ext([(.30, .93), (.437, .93), (.47, .925), (.63, .80), (.668, .71), (.692, .672), (.692, .58), (.30, .58)], -.705, .705, 'xz') + ext([(.30, .885), (.665, .885), (.665, .58), (.30, .58)], -.8, .8, 'xz')       # the molding is open toward the firewall
hood_ = hull(rbox((.70, YC, 1.005), (.20, .40, .05), .022, 10), rbox((.83, YC, .990), (.05, .36, .04), .018, 10))
# The instrument cluster and the middle of the dash stand as the drawings in Toyota's 2003 owner's manual show them: pages 3 (dash), 5 (cluster), 165 (radio), 188 (climate controls). Read off in their own units; the width of each is ours.
KC = .325 / 1465                                                                          # one unit of the cluster's drawing
cy_, cz_ = (lambda x: YC + (x - 752) * KC), (lambda y: .940 - (y - 260) * KC)
CLP = [(cy_(x), cz_(y)) for x, y in ((20, 305), (38, 205), (110, 110), (250, 62), (500, 24), (752, 12), (1000, 24), (1250, 62), (1395, 110), (1467, 205), (1485, 305), (1478, 420), (1440, 488), (1350, 505), (150, 505), (65, 488), (28, 420))]
CY = .02                                                                                  # middle of the dash
POD = rbox((.8000, .0500, .8915), (.1000, .3240, .1560), .012)                              # it stands out a little and carries the middle vents and the climate controls
dcut = [ext(off(outline(CLP, .012), .0004), .790, .930, 'yz'), rbox((.79, YC, .938), (.16, .290, .092), .012), rbox((.800, CY, .8620), (.17, .2000, .0660), .005), cyl((.70, .1720, .8620), (.90, .1720, .8620), .0215, n=36), cyl((.8488, .1720, .8620), (.90, .1720, .8620), .0249, n=36), rbox((.8550, CY, .8620), (.0183, .2076, .0730), .0020, 6), rbox((.800, CY, .7000), (.28, .2640, .2240), .006), rbox((.835, .43, .735), (.12, .40, .13), .015), rbox((.75, .43, .720), (.16, .352, .094), .010),
        rbox((.80, YC, .740), (.26, .130, .30), .020), rbox((.815, YC + .086, .8320), (.110, .104, .104), .018)]      # instruments, radio stack, glovebox, the gap around the column, and beside it the recess the gear lever swings in
vents = [(.848, -.655, .925), (.848, CY - .060, .937), (.848, CY + .060, .937), (.848, .655, .925)]
dcut += [rbox(v, (.08, .115, .052), .010) for v in vents]
CB, CB_T = V(.8027, -.592, .7650), 7.1                                                    # the small box that pulls out, and how far this part of the dash leans
sl_ = lambda z: CB[0] + (z - CB[2]) * math.tan(math.radians(CB_T))                         # the dash's face over the knees, at height z
SWZ = .8385                                                                               # row of switches left of the wheel
HZ, HZ_N = V(.8042, .0660, .9810), unit_((.537, 0, .843))                                    # hazard switch in the upper edge
OUT = [V(.8630, -.066, .6440), V(.8642, -.066, .6125)]                                        # lighter and outlet
OUT_N = V(1, 0, 0)
dcut += [rbox((.8480, YC - .1080, .8700), (.0760, .1300, .0560), .012), rbox((.785, CB[1], CB[2]), (.12, .1205, .0745), .004), *[place(rbox((-.020, 0, 0), (.080, w, h), .001, 6), V(sl_(SWZ), y, SWZ), rot('y', CB_T)) for y, w, h in ((-.6200, .0195, .0295), (-.5830, .0315, .0315))], place(rbox((-.012, 0, 0), (.050, .0230, .0125), .0015, 6), HZ, axes_(HZ_N)), place(rbox((-.0300, 0, 0), (.0350, .0230, .0190), .0015, 6), HZ, axes_(HZ_N)), place(rbox((-.010, 0, 0), (.040, .0780, .0185), .0015, 6), HZ + V(0, -.0920, 0), axes_(HZ_N))]
dash = ((dash + hood_) - inn - under + (POD - inn) - U(dcut)) ^ level(.05)
ring_ = lambda pts, plane, a, b, w=.0009: ext(off(outline(pts, .010), w) - off(outline(pts, .010), -w), a, b, plane)
skin_ = ext(prof, -.8, .8, 'xz') - ext(off(prof, -.0022), -.8, .8, 'xz')
quad = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
dash -= skin_ ^ U(ring_(quad(-.700, -.462, .675, .868), 'yz', .74, .9), ring_(quad(-.308, -.126, .675, .805), 'yz', .74, .9), ring_(quad(-.111, .211, .8160, .8990), 'yz', .74, .9))        # seams: knee panels, center panel
tray = ext([(.235, 1.095), (.34, 1.088), (.46, 1.036), (.54, 1.031), (.54, 1.010), (.44, 1.010), (.33, 1.070), (.235, 1.078)], -.72, .72, 'xz') ^ level(.014)      # shelf up to the windshield
slot_ = [rbox((.500, s * .27, 1.02), (.030, .42, .06), .012) for s in (-1, 1)]
dash += tray - U(slot_) + rbox((.4545, 0, 1.002), (.004, 1.40, .036), .0015, 6)
dash += U([rbox((.757, s * .655, .642), (.004, .050, .040), .0015, 6) for s in (-1, 1)], [ext([(.665, .652), (.690, .640), (.770, .660), (.805, .760), (.782, .760), (.752, .690)], y - .0013, y + .0013, 'xz') for y in (-.662, .19, .66)])
LID = outline(quad(.592, .746, .262, .612), .010)                                       # the lid over the passenger airbag belongs to the airbag: Toyota draws it on the module (73970-08010)
lid_ = dash ^ ext(off(LID, -.0008), .950, 1.06, 'xy')
dash -= ext(LID, .950, 1.06, 'xy')
lou = U([rbox((.832, v[1], v[2] + z), (.020, .110, .0035), .001, 6) for v in vents for z in (-.016, -.005, .006, .017)], [rbox((.815, v[1] + y, v[2]), (.016, .0022, .046), .0008, 6) for v in vents for y in (-.036, -.018, 0, .018, .036)], [rbox((.8375, v[1], v[2] - .0005), (.012, .008, .010), .002, 6) for v in vents],
        [box((.500, s * .27, 1.0235), (.034, .43, .003)) - U([box((.500, s * .27 + y, 1.02), (.020, .017, .02)) for y in np.linspace(-.185, .185, 17)]) for s in (-1, 1)])
duct_ = lambda *p: U([hull(rbox(a[:3], a[3:], .008, 6), rbox(b[:3], b[3:], .008, 6)) for a, b in zip(p[:-1], p[1:])])
air = U(duct_((.700, .02, .882, .070, .170, .012), (.700, .02, .930, .060, .180, .040)), duct_((.700, -.06, .930, .046, .05, .040), (.728, -.18, .928, .044, .030, .044), (.728, -.56, .928, .044, .030, .044), (.765, -.655, .925, .050, .105, .046), (.810, -.655, .925, .020, .112, .050)),
        [duct_((.715, y * .55, .930, .030, .080, .040), (.768, y, .930, .030, .100, .046), (.810, y, .925, .020, .112, .050)) for y in ()], duct_((.700, .02, .930, .030, .180, .040), (.768, CY, .936, .030, .215, .046), (.806, CY, .937, .020, .238, .051)), duct_((.700, .09, .915, .050, .03, .040), (.738, .175, .845, .034, .03, .052), (.762, .28, .817, .040, .030, .052), (.762, .600, .817, .040, .030, .052), (.768, .655, .870, .040, .090, .040), (.785, .655, .925, .040, .108, .048), (.810, .655, .925, .020, .112, .050)))
N('dash', 'Dashboard', [(dash, 'trim_dark'), (lou, 'black', 1500), (air, 'black', 560)], (-.25, 0, 1.10), fn='Soft-skinned panel over a steel beam. It carries the instruments, vents and airbag.',
  seats={0: [(.776, .43 + s * .1865, z) for s in (-1, 1) for z in (.705, .765)] + [(.759, s * .655, .640) for s in (-1, 1)], 1: [(x, YC + s * .1475, z) for s in (-1, 1) for x, z in ((.7945, .965), (.7860, .700))] + [(.850, CY + s * .1060, .862) for s in (-1, 1)]})

LEG = [(.612, .806), (.652, .778), (.668, .740), (.668, .500), (.652, .4575), (.620, .4570)]
leg_ = U(fold(LEG, .0025, -.018, .018, 'xz'), [fold([(x - .004, z) for x, z in LEG[:-1]], .0110, s * .018 - .0012, s * .018 + .0012, 'xz') for s in (-1, 1)]) - U([cyl((.64, 0, z), (.70, 0, z), .0036, n=12) for z in (.71, .58)] + [cyl((.632, 0, .44), (.632, 0, .48), .0052, n=12)])
end_ = U(ext(outline([(.676, .758), (.740, .758), (.740, .872), (.712, .884), (.690, .872), (.676, .850)], .006), .6245, .6275, 'yz'), hull(cyl((BX_, .708, BZ_), (BX_, .711, BZ_), .034, n=28), rbox((.622, .7095, .82), (.010, .003, .100), .0012, 6)), rbox((.612, .7095, .873), (.030, .0030, .018), .0012, 6)) - U([cyl((.6, .722, z), (.65, .722, z), .0036, n=12) for z in (.776, .862)])
colb = U(ext(outline([(YC - .090, .740), (YC - .090, .852), (YC + .090, .852), (YC + .090, .740), (YC + .046, .740), (YC + .030, .775), (YC - .030, .775), (YC - .046, .740)], .006), .6300, .6332, 'yz') - U([cyl((.6, YC + s * .063, z), (.7, YC + s * .063, z), .0036, n=12) for s in (-1, 1) for z in (.762, .806)]),
         [ext(outline([(.6315, .742), (.6315, .851), (.590, .846), (.582, .80), (.605, .795)], .004), YC + s * .088 - .0014, YC + s * .088 + .0014, 'xz') for s in (-1, 1)], rbox((.612, YC, .8505), (.040, .176, .003), .0012, 6))
bagb = [U(fold([(.594, .845), (.640, .8555), (.7335, .8555), (.7335, .895)], .0025, y - .019, y + .019, 'xz'), ext(outline([(.60, .842), (.64, .8545), (.72, .8545), (.70, .842), (.62, .828)], .003), y - .0012, y + .0012, 'xz')) for y in (.335, .525)]
beam = U(cyl((BX_, -.710, BZ_), (BX_, .710, BZ_), .0238, n=28) - cyl((BX_, -.8, BZ_), (BX_, .8, BZ_), .0215, n=20), end_, mirror(end_), colb, bagb, [leg_.translate([0, y, 0]) for y in (-.085, .085)], [rbox((.6245, y, .806), (.003, .030, .050), .0012, 6) - cyl((.6, y, .793), (.7, y, .793), .0035, n=10) for y in (-.62, .235)],
         [turn([(.0236, 0), (.0252, .0005), (.0252, .005), (.0236, .0055)], (BX_, y, BZ_), (0, 1, 0), 28) for y in (-.22, -.15)])
N('dash_beam', 'Dashboard cross beam', [(beam, 'dark_steel')], (-.10, 0, .92), n=2400, fn='Steel tube between the front pillars. The steering column hangs from it.',
  seats={0: [(.6275, s * .722, z) for s in (-1, 1) for z in (.776, .862)] + [(.66925, y, z) for y in (-.085, .085) for z in (.71, .58)]})
def word(s, y, z, size, x=.0, h=.0005):
    """A word or number on a panel: x out of the panel, y and z its middle on it"""
    q = text2d(s).simplify(.006)
    b = q.bounds()
    m = q.translate([-(b[0] + b[2]) / 2, -(b[1] + b[3]) / 2]).scale([size, size]).extrude(h)
    return m.transform(np.column_stack([np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), (x, y, z)]))


XF = .8000                                                                                # face of the dials
TACH, SPEED = V(XF, cy_(487), cz_(295)), V(XF, cy_(1018), cz_(295))
RD = 217 * KC
round_ = lambda c: ext(outline([(c[1] + RD * math.cos(q), c[2] + RD * math.sin(q)) for q in np.radians(np.linspace(-57.4, 237.4, 60))], .0012), XF - .0012, XF, 'yz')      # a disk with its foot cut off
ear_in = lambda s: ext(outline([(YC + s * (x - 752) * KC, cz_(y)) for x, y in ((50, 290), (62, 215), (110, 160), (200, 132), (245, 121), (266, 140), (246, 215), (234, 300), (236, 400), (248, 455), (238, 473), (110, 473), (72, 440), (58, 390))], .002), XF - .0012, XF, 'yz')
face_ = U(round_(TACH), round_(SPEED), ear_in(1), ear_in(-1))
frame_c = ext(outline(CLP, .012), .7890, XF - .0004, 'yz') + (ext(outline(CLP, .012), XF - .0006, .8090, 'yz') - ext(off(outline(CLP, .012), -.0050), XF - .001, .82, 'yz'))
edge = U([(ext(off(q, .0011), XF - .0006, XF + .0030, 'yz') - ext(q, XF - .01, XF + .01, 'yz')) for q in (outline([(c[1] + RD * math.cos(a), c[2] + RD * math.sin(a)) for a in np.radians(np.linspace(-57.4, 237.4, 60))], .0012) for c in (TACH, SPEED))],
         [(ext(off(q, .0011), XF - .0006, XF + .0030, 'yz') - ext(q, XF - .01, XF + .01, 'yz')) for q in (outline([(YC + s * (x - 752) * KC, cz_(y)) for x, y in ((50, 290), (62, 215), (110, 160), (200, 132), (245, 121), (266, 140), (246, 215), (234, 300), (236, 400), (248, 455), (238, 473), (110, 473), (72, 440), (58, 390))], .002) for s in (1, -1))])
tick = lambda c, a, r0, r1, w: place(box((0, (r0 + r1) / 2, 0), (.0006, r1 - r0, w)), c + V(.0002, 0, 0), rot('x', a))
TA, SA = [208] + [183.8 - 30.1 * i for i in range(8)], [207] + [199 - 22.6 * i for i in range(11)]      # where the marks of the drawing stand, 0 to 8 and 0 to 110
TEMP, FUEL = V(XF, cy_(107), cz_(276)), V(XF, cy_(1397), cz_(276))
arc_in = lambda c, s: U([place(box((0, .0215, 0), (.0006, .0009, .0022)), c + V(.0002, 0, 0), rot('x', a if s > 0 else 180 - a)) for a in np.linspace(-36, 36, 12)])
at_ = lambda c, a, k: (c[1] + math.cos(math.radians(a)) * k, c[2] + math.sin(math.radians(a)) * k)
marks_ = U([tick(TACH, a, RD - .0068, RD - .0010, .0016) for a in TA], [tick(TACH, (a + b) / 2, RD - .0040, RD - .0010, .0009) for a, b in zip(TA[1:-1], TA[2:])], [tick(SPEED, a, RD - .0068, RD - .0010, .0016) for a in SA], [tick(SPEED, (a + b) / 2, RD - .0040, RD - .0010, .0009) for a, b in zip(SA[1:-1], SA[2:])],
           [word(str(i), *at_(TACH, a, RD - .0125), .0062, XF) for i, a in enumerate(TA) if i], [word(str(i * 10), *at_(SPEED, a, RD - .0125), .0050, XF) for i, a in enumerate(SA) if i and not i % 2], word('x1000 rpm', TACH[1], TACH[2] + .0150, .0034, XF), word('MPH', SPEED[1], SPEED[2] + .0150, .0036, XF),
           arc_in(TEMP, 1), arc_in(FUEL, -1), word('H', TEMP[1] + .0175, TEMP[2] + .0190, .0048, XF), word('C', TEMP[1] + .0175, TEMP[2] - .0190, .0048, XF), word('F', FUEL[1] - .0175, FUEL[2] + .0190, .0048, XF), word('E', FUEL[1] - .0175, FUEL[2] - .0190, .0048, XF))
hand = lambda c, a, L, w: place(hull(rbox((.0030, 0, 0), (.0018, .0060, w * 1.5), .0006, 6), rbox((.0030, L, 0), (.0016, .0030, w * .55), .0004, 6)), c, rot('x', a))
hands = [hand(TACH, 208, RD - .0100, .0024), hand(SPEED, 207, RD - .0100, .0024), hand(TEMP, -36, .0195, .0020), hand(FUEL, 180 + 8, .0195, .0020)]
cap_ = lambda c, q: turn([(0, .0010), (q, .0010), (q * .92, .0056), (0, .0062)], c, (1, 0, 0), 24)
odo = rbox((XF + .0002, SPEED[1], cz_(393)), (.0012, 180 * KC, 32 * KC), .0004, 4)
lampbox = [rbox((XF + .0002, cy_(752), cz_(y)), (.0014, 34 * KC, 27 * KC), .0004, 4) for y in (152, 198, 245, 291, 338, 385, 432)]
lamprow = [rbox((XF + .0002, cy_(x), cz_(y)), (.0010, 40 * KC, 24 * KC), .0003, 4) for x, y in [(x, 424) for x in (352, 407, 461, 515, 570, 625)] + [(x, 396) for x in (96, 150, 204, 1300, 1354, 1408)] + [(x, 449) for x in (150, 204, 1300, 1354)]]
arrow = lambda s: ext([(cy_(752 + s * a), cz_(b)) for a, b in ((104, 75), (80, 52), (80, 64), (60, 64), (60, 87), (80, 87), (80, 98))], XF - .0004, XF + .0010, 'yz')
strip_ = ext(off(outline([(cy_(a), cz_(b)) for a, b in ((730, 136), (775, 136), (775, 448), (730, 448))], .001), .0012), XF - .0004, XF + .0004, 'yz') 
cl_ = [(U(frame_c, edge), 'black'), (U(face_, odo, strip_), 'screen'), (marks_, 'dial'), (U(hands), 'orange'), (U(cap_(TACH, .0072), cap_(SPEED, .0072), cap_(TEMP, .0058), cap_(FUEL, .0058), cyl((XF - .001, cy_(1228), cz_(432)), (XF + .0085, cy_(1228), cz_(432)), .0030, n=18)), 'plastic'),
       (U(arrow(1), arrow(-1)), 'green'), (rbox((XF + .0002, cy_(752), cz_(75)), (.0014, 50 * KC, 34 * KC), .0010, 4), 'blue'), (U(lampbox, lamprow), 'plastic'),
       (U(rbox((.778, YC, .936), (.022, .282, .086), .008), [rbox((.7655, YC + y, .945), (.012, .060, .034), .003, 6) for y in (-.085, .085)], [turn([(0, 0), (.0070, 0), (.0070, .003), (0, .003)], (.7670, YC + y, .912), (-1, 0, 0), 12) for y in (-.11, -.05, 0, .05, .11)]), 'white')]
N('cluster', 'Instrument cluster', cl_, (-.05, 0, 1.24), tol=.0002, fn='Engine speed, road speed, fuel, temperature, and the warning lamps.', note='Shape, dials, marks and lamps after the drawing of the cluster with tachometer in Toyota’s 2003 owner’s manual, page 5. The drawing has no numbers: ours are worked out from its marks. Its width is estimated. The CE has one without tachometer.')
# radio with CD and cassette (type 1-1, page 165), and the manual climate controls (page 188) with the rear fan knob beside them (page 201). The LE and CE have manual controls, the XLE automatic ones
KR, KA = .200 / 1350, .207 / 1350
RT = rot('y', -9.6)
RC = V(.8505, CY, .7480)
rpt = lambda x, y: ((x - 697) * KR, (386 - y) * KR)
rkey = lambda x0, x1, y0, y1, d=.0022, q=.0022: rbox((d / 2, *rpt((x0 + x1) / 2, (y0 + y1) / 2)), (d, (x1 - x0) * KR, (y1 - y0) * KR), min(q, d * .48), 6)
rface = rbox((-.0030, 0, 0), (.0060, .2000, .1078), .0022, 6)
rface = rface - rbox((0, *rpt(700, 97)), (.006, 890 * KR, 20 * KR), .0010, 4) - rbox((0, *rpt(700, 245)), (.0030, 792 * KR, 150 * KR), .0012, 6) - (rbox((0, *rpt(700, 540)), (.0024, 806 * KR, 124 * KR), .0011, 6))
rknob = lambda x, y, q: knurl(turn([(0, -.001), (q, -.001), (q, .0110), (q * .90, .0130), (0, .0130)], (0, *rpt(x, y)), (1, 0, 0), 32), (0, *rpt(x, y)), (1, 0, 0), q, .0125, 24, .0005)
rbut = U(rknob(162, 236, 82 * KR), rknob(1241, 230, 74 * KR), [rkey(297 + i * 138.6, 409 + i * 138.6, 356, 431) for i in range(6)], rkey(74, 247, 364, 431), rkey(1218, 1328, 68, 121), [rkey(1155, 1326, a, a + 68) for a in (367, 458, 549, 640)], rkey(80, 234, 490, 700, .0014), [rkey(98, 212, a, a + 62, .0030, .0014) for a in (513, 620)], rkey(312, 422, 492, 585, .0018), rkey(973, 1084, 492, 585, .0018), rkey(455, 945, 500, 580, .0010, .0004))
rtxt = U([word(str(i + 1), *rpt(353 + i * 138.6, 394), .0052, .0022) for i in range(6)], [word(s_, *rpt(1240, y), .0040, .0022) for s_, y in (('CD', 401), ('AM', 492), ('FM', 583), ('TAPE', 674))], word('SCAN', *rpt(160, 398), .0038, .0022), word('VOL', *rpt(160, 125), .0030, 0), word('TUNE', *rpt(1190, 146), .0030, 0), word('SEEK', *rpt(158, 465), .0030, 0))
rat = lambda m: place(m, RC, RT)
rad = [(rat(U(rface, rbox((-.0750, 0, 0), (.1400, .1820, .0980), .002, 4))), 'black'), (rat(rbox((-.0008, *rpt(700, 245)), (.0008, 780 * KR, 140 * KR), .0002, 4)), 'screen'), (rat(rbut), 'plastic'), (rat(rtxt), 'dial')]
N('radio', 'Radio', rad, (.14, 0, 1.04), tol=.0002, fn='AM, FM, cassette and compact disc in one steel box. It drives the speakers in the doors and side panels.', note='Face after the drawing in Toyota’s 2003 owner’s manual, page 165 (type 1-1). The catalog lists three makers and the JBL radio looks different, so yours may too. Its depth is estimated.', seats={0: [RC + RT @ V(-.0060, s * .0960, z) for s in (-1, 1) for z in (-.040, .040)], 1: [RC + RT @ V(-.1450, .030, .010)]})
AC_ = V(.8505, CY, .8620)
apt = lambda x, y: ((x - 700) * KA, (264 - y) * KA)
knob_a = lambda q, a: place(knurl(turn([(0, -.001), (q, -.001), (q, .0035), (q * .92, .0045), (0, .0045)], (0, 0, 0), (1, 0, 0), 36), (0, 0, 0), (1, 0, 0), q, .0035, 30, .0004) + hull(rbox((.0060, 0, 0), (.0070, q * 1.94, q * .50), .0016, 6), rbox((.0105, 0, 0), (.0060, q * 1.80, q * .36), .0014, 6)), (0, 0, 0), rot('x', a))
line_a = lambda q, a: place(box((.0137, -q * .62, 0), (.0006, q * .40, .0011)), (0, 0, 0), rot('x', a))
AK = [(*apt(262, 302), 125 * KA, -14), (*apt(575, 348), 88 * KA, -45), (*apt(1125, 302), 125 * KA, -14), (.1520, 0., .0165, -30)]      # temperature, front fan, air flow; and the rear fan's own knob
aface = rbox((-.0020, 0, 0), (.0050, .2070, .0724), .0020, 6)
abar = [rbox((.0018, *apt((a + b) / 2, 125)), (.0024, (b - a) * KA - .0004, 98 * KA), .0010, 6) for a, b in ((462, 698), (698, 936))]
abutton = turn([(0, -.001), (86 * KA, -.001), (86 * KA, .0030), (82 * KA, .0040), (0, .0036)], (0, *apt(825, 348)), (1, 0, 0), 36)
adot = lambda k, a, q: (AK[k][0] + math.cos(math.radians(a)) * q, AK[k][1] + math.sin(math.radians(a)) * q)
amark = U([place(line_a(q, a), (0, y, z)) for y, z, q, a in AK], [box((.0007, *adot(0, a, .0250)), (.0006, .0014, .0030), rot('x', a)) for a in np.linspace(168, -35, 15) if min(abs(a - 98), abs(a - 28)) > 5], [box((.0007, *adot(2, a, .0258)), (.0006, .0016, .0016), rot('x', a)) for a in (163, 118, 62, 17, -32)],
          word('A/C', *apt(825, 360), .0052, .0036), box((.0039, *apt(825, 319)), (.0006, .0060, .0016)), word('OFF', *apt(475, 262), .0034, .0005), word('LO', *apt(516, 236), .0034, .0005), word('HI', *apt(657, 238), .0034, .0005), [box((.0007, *apt(x, 232)), (.0006, .0012, .0012)) for x in (563, 611)],
          [box((.0032, *apt(x, 97)), (.0006, .0046, .0015)) for x in (580, 817)], word('REAR', .1385, .0238, .0030, .0005), word('OFF', .1300, .0120, .0026, .0005), word('HI', .1690, .0215, .0026, .0005))
abody = U(rbox((-.0290, 0, 0), (.0520, .1960, .0620), .003, 6), turn([(0, -.040), (.0190, -.040), (.0190, -.0016), (.0245, -.0008), (.0245, .0006), (.0165, .0006), (.0165, -.0006), (0, -.0006)], (0, .1520, 0), (1, 0, 0), 36))
aat = lambda m: m.translate(tuple(AC_))
hv = [(aat(U(aface, abody)), 'black'), (aat(U([place(knob_a(q, a), (0, y, z)) for y, z, q, a in AK], abar, abutton)), 'plastic'), (aat(amark), 'dial')]
N('climate', 'Climate controls', hv, (.12, 0, 1.24), tol=.0002, fn='Temperature on the left, fan speed, the A/C button, and on the right where the air goes. The knob beside them is the fan in the rear.', note='Face after the drawing of the manual controls in Toyota’s 2003 owner’s manual, pages 188 and 201. The XLE has automatic controls with keys and a display.', seats={0: [AC_ + V(.0004, s * .0990, z) for s in (-1, 1) for z in (-.0300, .0300)]})


door_ = hull(rbox((.838, .43, .742), (.020, .385, .104), .008, 8), rbox((.8425, .43, .742), (.016, .360, .080), .008, 8))
door_ -= U(ring_(quad(.254, .606, .700, .784), 'yz', .8485, .86, .0008), rbox((.850, .43, .772), (.020, .092, .026), .006), ext(outline(quad(.262, .598, .702, .782), .008), .82, .8310, 'yz'))
door_ += U([box((.8310, .43 + y, .742), (.006, .0020, .078)) for y in np.linspace(-.13, .13, 6)])
box_ = rbox((.757, .43, .7205), (.146, .334, .083), .012) - rbox((.757, .43, .738), (.140, .328, .110), .010)
box_ += U([rbox((.757, .43 + y, .6805), (.120, .0022, .0035), .001, 6) for y in np.linspace(-.12, .12, 5)], rbox((.757, .43, .7605), (.150, .342, .0030), .001, 6) - rbox((.757, .43, .7605), (.138, .326, .02), .008))
hin = U(rbox((.8245, .43, .6795), (.0030, .372, .0165), .0012, 6), [box((.7722, .43 + s * .1748, .7605), (.0050, .0086, .0040)) for s in (-1, 1)], cyl((.829, .265, .6885), (.829, .595, .6885), .0034, n=10), [hull(cyl((.829, .43 + y, .6885), (.829, .43 + y + .018, .6885), .0052, n=12), rbox((.836, .43 + y + .009, .698), (.008, .018, .012), .002, 6)) for y in (-.155, -.009, .137)], [hull(rbox((.822, .43 + s * .1695, .705), (.012, .003, .020), .0012, 6), rbox((.716, .43 + s * .1695, .755), (.018, .003, .012), .0012, 6)) for s in (-1, 1)])
lat = U(rbox((.8437, .43, .7705), (.0095, .082, .019), .0018, 6), hull(rbox((.8475, .43, .7630), (.0060, .078, .0035), .0014, 6), rbox((.8462, .43, .775), (.0035, .078, .006), .0014, 6)))
N('glovebox', 'Glovebox', [(door_, 'trim_tan'), (U(box_, lat, hin), 'trim_dark'), (U(cyl((.846, .492, .772), (.8515, .492, .772), .0078, n=20) - box((.8515, .492, .772), (.004, .0016, .009)), [rbox((.8285, .43 + s * .030, .790), (.012, .010, .006), .0015, 6) for s in (-1, 1)]), 'steel')],
  (.18, .08, 1.02), fn='Unclips to reach the cabin air path and the engine computer.', seats={0: [(.826, .43 + y, .6790) for y in (-.178, -.078, .078, .178)]})


def seam_(m, axis, at, g=.006, t=.003, screws=0):
    """Flange where two halves of a molded case meet: the outline of m at a plane, grown by g. Returns the flange and the clip screws round it."""
    T = {'y': np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float), 'z': np.eye(3)}[axis]
    q = max(m.transform(np.column_stack([T, np.zeros(3)])).slice(at).decompose(), key=lambda c: c.area())
    o = off(q.simplify(.0012), g).simplify(.0008)
    back = lambda k: k.transform(np.column_stack([T.T, np.zeros(3)]))
    r, s = back(o.extrude(t).translate([0, 0, at - t / 2])), []
    p = np.asarray(o.to_polygons()[0])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))]
    c = p.mean(0)
    for w in np.linspace(0, L[-1], screws + 1)[:-1]:
        k = min(np.searchsorted(L, w, 'right') - 1, len(p) - 1)
        e = p[k] + (p[(k + 1) % len(p)] - p[k]) * (w - L[k]) / max(L[k + 1] - L[k], 1e-9)
        e = e + (c - e) / np.linalg.norm(c - e) * .0015
        s.append(back(cyl((*e, at - .009), (*e, at + .007), .0050, n=10)))
    return U(r, s)


hvac = join(sbox((.553, .03, .695), (.170, .276, .188), .024), sbox((.510, .03, .772), (.114, .262, .128), .018), sbox((.520, .245, .700), (.160, .180, .160), .018), k=.012)
hvac = join(hvac, slathe([(0, .634), (.070, .634), (.076, .640), (.076, .752), (.070, .758), (0, .758)], (.522, .420, 0), (0, 0, 1)), sbox((.468, .385, .696), (.040, .120, .110), .012), sbox((.512, .418, .797), (.110, .146, .084), .010), k=.010)
hvac = join(hvac, *[sbox((.612, y, .628), (.050, .052, .060), .012) for y in (-.100, .160)], sbox((.520, .245, .625), (.090, .100, .030), .012), k=.014)
hvac = lite(cast(hvac, h=.0036, tol=.0005), 1900)
hvac -= U([rbox((.614, y, .600), (.036, .038, .050), .008) for y in (-.100, .160)], rbox((.512, .03, .845), (.080, .220, .050), .006), rbox((.512, .418, .850), (.086, .118, .060), .006))
hvac += U(seam_(hvac, 'y', .030, screws=9), seam_(hvac, 'y', .1580, screws=7), seam_(hvac, 'z', .6965, .005, screws=0) ^ box((.52, .43, .70), (.3, .19, .1)), seam_(hvac, 'y', .3370, .005, screws=6))
hvac += U([box((.512, .4905, z), (.092, .006, .0022)) for z in (.780, .800, .820)], [box((.512 + x, .4905, .798), (.0022, .006, .066)) for x in (-.036, -.012, .012, .036)], [box((.568, .418, z), (.006, .118, .0022)) for z in (.780, .800, .820)], [box((.568, .418 + y, .798), (.006, .0022, .066)) for y in (-.045, -.015, .015, .045)],
        [box((.638, y, .70), (.010, .0024, .140)) for y in (-.066, -.018, .078, .118)], [box((.638, .03, z), (.010, .220, .0024)) for z in (.665, .735)], box((.512, .03, .838), (.004, .22, .006)), [box((.512, .03 + y, .836), (.080, .003, .010)) for y in (-.055, 0, .055)])
EARS = [(-.135, .782), (-.128, .624), (.100, .852), (.290, .800), (.418, .853), (.330, .612)]
hvac += U([hull(rbox((.500, y, z), (.0045, .026, .026), .002, 8), rbox((.500, y - np.sign(y - .2) * .022 * (abs(z - .7) < .095 and z != .800) if z != .800 else y, z - np.sign(z - .7) * .020), (.0045, .030, .030), .002, 6)) for y, z in EARS]) - U([cyl((.49, y, z), (.51, y, z), .0036, n=12) for y, z in EARS])
servo = U(rbox((.505, -.116, .772), (.052, .022, .040), .004), rbox((.578, -.116, .742), (.046, .020, .036), .004), rbox((.545, .4960, .800), (.036, .016, .040), .004), turn([(0, 0), (.0170, 0), (.0170, .004), (.0060, .005), (.0060, .008), (0, .008)], (.540, -.125, .772), (0, -1, 0), 24), rbox((.556, -.1275, .757), (.050, .003, .008), .0012, 6, R=rot('y', 38)))
fan_ = U(turn([(0, .600), (.024, .600), (.030, .603), (.030, .622), (.046, .625), (.052, .628), (.052, .6345), (0, .6345)], (.522, .420, 0), n=30), rbox((.555, .452, .628), (.040, .022, .008), .003, 6), rbox((.470, .330, .642), (.034, .028, .010), .003, 6), pipe([(.552, .420, .612), (.560, .420, .616), (.572, .428, .632), (.580, .428, .650)], .0058, 8, 3))
cons = [plug((.522, .394, .611), (0, -1, 0), (0, 0, 1), .014, .009, .014), plug((.470, .330, .638), (0, 0, -1), (1, 0, 0), .016, .010, .014), plug((.490, -.126, .784), (0, -1, 0), (0, 0, 1), .012, .008, .012, 3), plug((.592, -.125, .752), (0, -1, 0), (0, 0, 1), .012, .008, .012, 3)]
hpipe = U(pipe([(.3335, -.0515, .7205), (.385, -.0515, .7205), (.418, -.072, .724), (.440, -.128, .728), (.475, -.139, .722), (.520, -.139, .700), (.549, -.117, .690)], .0082, 12, 4), pipe([(.3335, -.091, .680), (.385, -.091, .680), (.420, -.105, .682), (.444, -.132, .680), (.480, -.139, .672), (.525, -.139, .655), (.550, -.117, .650)], .0082, 12, 4), rbox((.556, -.112, .670), (.040, .014, .078), .004),
          [turn([(.0080, 0), (.0094, .001), (.0094, .003), (.0080, .004)], (x, y, z), (1, 0, 0), 16) for x, y, z in ((.337, -.0515, .7205), (.337, -.091, .680))])
apipe = U(rbox((.3395, .307, .819), (.010, .036, .046), .003, 6), pipe([(.342, .307, .826), (.370, .306, .822), (.392, .300, .786), (.408, .284, .752), (.432, .272, .745)], .0052, 10, 4), pipe([(.342, .307, .808), (.362, .303, .800), (.380, .288, .762), (.400, .258, .728), (.432, .250, .722)], .0074, 12, 4), rbox((.436, .261, .734), (.026, .040, .052), .004, 6))
clampp = rbox((.452, -.1285, .702), (.012, .012, .072), .002, 6)
N('hvac', 'Heater and A/C unit', [(hvac.simplify(.0002), 'plastic', 2400), (U(servo, fan_, clampp), 'black'), (U(hpipe, apipe), 'alu', 900), (U([c[0] for c in cons]), 'white'), (U([c[1] for c in cons]), 'loom'), (pipe([(.520, .245, .618), (.508, .245, .600), (.494, .245, .582), (.484, .245, .562)], .0075, 10, 3), 'rubber')],
  (-.15, 0, .96), tol=.0009, n=1250, fn='Blower, evaporator and heater core. Doors inside blend hot and cold air.', note='Case shape is estimated, after the way Toyota builds these units. Internal layout is estimated.',
  seats={0: [(.50225, y, z) for y, z in EARS], 1: [(.3335, -.0515, .7205), (.3335, -.091, .680)]})

can = fold([(.606, .950), (.606, .912), (.609, .900), (.616, .888), (.627, .8785), (.642, .8735), (.691, .8735), (.706, .8785), (.717, .888), (.724, .900), (.727, .912), (.727, .950)], .0024, .292, .568, 'xz')
capp = [ext(outline([(.606, .950), (.606, .908), (.617, .884), (.640, .8705), (.692, .8705), (.715, .884), (.727, .908), (.727, .950)], .004), y - .0012, y + .0012, 'xz') for y in (.291, .569)]
bagr = [U(fold([(.728, .915), (.7365, .905), (.7365, .866)], .0024, y - .020, y + .020, 'xz')) - cyl((.72, y, .8785), (.75, y, .8785), .0050, n=12) for y in (.335, .525)] + [rbox((.7365, y, .8985), (.0024, .018, .0165), .001, 6) for y in ()]
lip = rbox((.6665, .43, .9565), (.140, .300, .0130), .003) - rbox((.6665, .43, .9565), (.120, .278, .03), .006)
hook = U([hull(rbox((x, y, .950), (.006, .014, .006), .001, 6), rbox((x - s * .003, y, .936), (.0030, .014, .003), .001, 6)) for x, s in ((.603, -1), (.730, 1)) for y in np.linspace(.32, .54, 5)])
fold_ = U([rbox((x, .43, .945), (.0215, .262, .022), .0095, 8) for x in (.6265, .6465, .6665, .6865, .7065)], rbox((.6665, .43, .930), (.108, .264, .020), .006))
infl = turn([(0, 0), (.0105, 0), (.0105, .010), (.0200, .012), (.0215, .016), (.0215, .288), (.0200, .292), (.0105, .294), (.0105, .302), (0, .302)], (.6665, .279, .898), (0, 1, 0), 28) + U([turn([(.0212, 0), (.0224, .001), (.0224, .004), (.0212, .005)], (.6665, y, .898), (0, 1, 0), 28) for y in (.33, .525)])
bagp = plug((.6665, .5805, .898), (.25, 1, 0), (0, 0, 1), .013, .010, .012)
bcon = plug((.706, .592, .880), (1, 0, 0), (0, 0, 1), .018, .012, .018)
lid_ += rbox((.6665, .43, .9680), (.1185, .2765, .0320), .003) - rbox((.6665, .43, .9680), (.1125, .2705, .05), .003)          # its walls stand in the mouth of the can
N('airbag_p', 'Passenger airbag', [(lid_, 'trim_dark'), (fold_, 'cloth_light'), (U(can, capp, bagr, rbox((.690, .578, .881), (.036, .020, .003), .0012, 6), rbox((.700, .585, .872), (.016, .008, .020), .0012, 6)), 'dark_steel'), (infl, 'steel', 460), (U(lip, hook), 'black'), (U(bagp[0], bcon[0]), 'yellow'), (U(bagp[1], bcon[1], pipe([(.669, .5925, .898), (.678, .600, .899), (.692, .598, .888), (.700, .5925, .8805)], .0028, 6, 3)), 'loom')],
  (-.05, .10, 1.36), n=1600, fn='Folded cushion under its own lid in the top of the dash.', note='Toyota’s drawing of this van’s part shows lid and airbag as one, so it lifts out upward. Sizes and place are by eye.', seats={0: [(.7377, y + s * .0115, .8785) for y in (.335, .525) for s in (-1, 1)], 1: [(.706 + .0162, .598, .880)]})
# The lower center panel (55434-08011): it carries the radio, the row of switches, lighter, outlet and ashtray, and at the bottom a box that pulls out (55441-08020). Order from pages 2 and 3 of the owner's manual
FZ, FX = [.4752, .500, .600, .690, .770, .808], [.850, .860, .8640, .8605, .8495, .8400]
fx_ = lambda z: float(np.interp(z, FZ, FX))                                                # its face at height z
cprof = [(.738, .4752), (.738, .626), (.756, .640), (.756, .8080)] + [(x, z) for x, z in zip(FX[::-1], FZ[::-1])]
cons_ = lite(cast(splate(cprof, CY - .1300, CY + .1300, 'xz', .008, .0), h=.0030, tol=.0003), 900)
cons_ -= ext(outline([(.70, .44), (.70, .632), (.7605, .644), (.7605, .8035)] + [(x - .0042, z - (.0045 if z > .8 else 0)) for x, z in zip(FX[::-1], FZ[::-1])] + [(.8458, .44)], .003), CY - .1262, CY + .1262, 'xz')
cons_ -= U(place(rbox((0, 0, 0), (.09, .1850, .1000), .003, 6), RC, RT), place(rbox((-.0800, 0, 0), (.2200, .1850, .1000), .002, 6), RC, RT), rbox((.862, CY, .6745), (.06, .1520, .0225), .002, 6), rbox((.862, .0480, .6285), (.06, .1130, .0330), .003, 6), rbox((.862, CY, .5450), (.06, .1960, .0920), .005, 6), [cyl(q - V(.05, 0, 0), q + V(.02, 0, 0), .0131, n=28) for q in OUT], [rbox((.858, CY + y, .4900), (.06, .0100, .0060), .0015, 6) for y in np.linspace(-.075, .075, 7)])
RCUT = place(rbox((.0170, 0, 0), (.0464, .2006, .1084), .0022, 6), RC, RT)                  # the radio's face is let in
cons_ -= RCUT
N('console', 'Lower center panel', [(cons_, 'trim_dark', 1300)], (.12, 0, .90), fn='Holds the radio, the switches, lighter, outlet and ashtray. The slots at its foot let air through.', note='Order and proportions from the dash drawings in Toyota’s 2003 owner’s manual, form after the catalog’s drawing (55434-08011). Its height over the floor is estimated.', seats={0: [(.8405, CY + s * .1160, .7960) for s in (-1, 1)] + [(.8490, CY + s * .1160, .4900) for s in (-1, 1)]})
bx_ = rbox((.8130, CY, .5450), (.0980, .1900, .0860), .005, 6) - rbox((.8110, CY, .5560), (.0920, .1840, .0860), .004, 6)
N('aux_box', 'Auxiliary box', [(U(bx_, rbox((.8651, CY, .5450), (.0044, .2020, .0980), .0018, 6)) - hull(cyl((.85, CY, .5960), (.88, CY, .5960), .0170, n=28), cyl((.85, CY, .5900), (.88, CY, .5900), .0170, n=28)), 'trim_dark'), (rbox((.8110, CY, .5055), (.0860, .1780, .0016), .0005, 4), 'rubber')], (.26, 0, .84), tol=.0004, n=700,
  fn='A deep box that pulls out by the notch in its upper edge.', note='Place from the owner’s manual, form after Toyota’s drawing (55441-08020). Size estimated.', seats={0: [(.8655, CY, .5700)]})
N('ashtray', 'Ashtray', [(U(rbox((.8390, .0480, .6285), (.0480, .1080, .0290), .003, 6) - rbox((.8370, .0480, .6360), (.0420, .1020, .0290), .003, 6), rbox((.8658, .0480, .6285), (.0036, .1170, .0365), .0014, 6), rbox((.8685, .0480, .6400), (.0040, .0600, .0050), .0014, 6)), 'trim_dark'), (rbox((.8370, .0480, .6165), (.0400, .1000, .0010), .0003, 4), 'steel')], (.22, 0, .82), tol=.0003, n=500,
  fn='Slides out. Lift it to empty it.', note='Place from the dash drawing in the owner’s manual. Size estimated.', seats={0: [(.8680, .0480, .6285)]})
# ---- driver controls --------------------------------------------------------------------------------------------
SC, sd = V(.905, -.385, .905), V(.46, 0, .30)
sd = sd / np.linalg.norm(sd)
WO = .050                                    # the wheel stands this much further out on its shaft than the switches were drawn for: closer, its rim ran into the hood over the instruments
SCW = SC + sd * WO
F = frame(sd)
W = lambda m: place(m, SC, F)                # wheel, airbag and column are drawn square to the shaft: x to the right, y up, z toward the driver, 0 at the rim's centre
WW = lambda m: place(m, SCW, F)               # the same, for the wheel and its airbag
flat_ = lambda p, q, w0, w1, t: (lambda g, s: SD(lambda x: g(x / [1, 1, s]) * s, g.lo * [1, 1, s], g.hi * [1, 1, s]))(srod(V(*p) / [1, 1, 2 * t / (w0 + w1)], V(*q) / [1, 1, 2 * t / (w0 + w1)], w0 / 2, w1 / 2), 2 * t / (w0 + w1))      # tapered bar, flattened to thickness t
arcp = lambda r, a, b, n=9: [(r * math.cos(t), r * math.sin(t), 0) for t in np.radians(np.linspace(a, b, n))]
PAD = catmull([(-.058, .064), (0, .067), (.058, .064), (.084, .048), (.090, .010), (.084, -.034), (.064, -.066), (.030, -.077), (-.030, -.077), (-.064, -.066), (-.084, -.034), (-.090, .010), (-.084, .048)], 3, True)
EAR = [(-.0985, .012), (.0985, .012)]       # airbag screws, one at the root of each upper spoke
ring = join(sring((0, 0, 0), (0, 0, 1), .186, .0145), *[stube(arcp(.1855, a, b), [.0140, .0162, .0162, .0140]) for a, b in ((-8, 34), (146, 188))], k=.006)
spk = [flat_((.082 * math.cos(a), .082 * math.sin(a) - .006, -.030), (.176 * math.cos(a), .176 * math.sin(a), -.004), w, w * .72, .019) for a, w in zip(np.radians([12, 168, 215, 325]), (.052, .052, .038, .038))]
cup_ = join(splate(PAD, -.056, -.014, 'xy', .010, .0100), scyl((0, 0, -.1235), (0, 0, -.045), .0445, .070, .006), *[scyl((x, y, -.050), (x, y, -.014), .0175, e=.005) for x, y in EAR],
            sbox((.074, -.052, -.056), (.044, .036, .030), .010, rot('z', -35)), sbox((-.074, -.052, -.056), (.044, .036, .030), .010, rot('z', 35)), k=.012)       # back cover with a screw cover each side; the right one carries the cruise lever
whl = cut(join(ring, *spk, cup_, k=.022), splate(PAD, -.048, .05, 'xy', .004, .0030), *[scyl((x, y, -.031), (x, y, .05), .0115) for x, y in EAR], k=.003)
whl = lite(cast(whl, h=.0028, tol=.0004), 3300) - U(cyl((0, 0, -.09), (0, 0, -.03), .024, n=32), cyl((0, 0, -.14), (0, 0, -.0660), .0400, n=40), [rbox((x, 0, -.050), (.022, .040, .02), .004) for x in (-.050, .050)])
whl -= U([rev([(.0137, -.0007), (.022, -.0007), (.022, .0007), (.0137, .0007)], (.186 * math.cos(a), .186 * math.sin(a), 0), (-math.sin(a), math.cos(a), 0), 24) for a in np.radians([-10, 36, 144, 190])])       # seams where the grips meet the plain rim
hub_ = U(ext(outline([(-.066, .030), (-.030, .044), (.030, .044), (.066, .030), (.066, -.030), (.034, -.054), (-.034, -.054), (-.066, -.030)], .008), -.0505, -.0455, 'xy') - U([cyl((x, y, -.06), (x, y, -.04), r, n=20) for x, y, r in ((-.047, .004, .012), (.047, .004, .012), (0, -.040, .008), (0, 0, .0165))]),
         turn([(0, -.082), (.021, -.082), (.023, -.060), (.027, -.050), (.027, -.045), (.018, -.045), (.0165, -.058), (0, -.058)], n=40), [rbox((s * .046, y, -.043), (.034, .004, .007), .0015, 6) for s in (-1, 1) for y in (-.014, .022)],
         [turn([(0, -.052), (.0095, -.052), (.0095, -.031), (.0035, -.031), (.0035, -.046), (0, -.046)], (x, y, 0), n=20) for x, y in EAR]) - cyl((0, 0, -.09), (0, 0, -.03), .0072, n=24)       # die-cast hub: spline bore, webs and the two airbag screw bosses
crz = (U(pipe([(.082, -.060, -.058), (.100, -.076, -.052), (.128, -.094, -.040)], [.0062, .0052, .0058], 10, 4), hull(cyl((.126, -.0927, -.041), (.146, -.105, -.033), .0068, n=16), cyl((.144, -.1038, -.0338), (.149, -.107, -.0315), .0052, n=16))), 'black')
clk = plug((-.020, -.030, -.0465), (0, 0, 1), (0, 1, 0), .012, .008, .008)
N('steering_wheel', 'Steering wheel', [(WW(whl), 'trim_dark', 3300), (WW(hub_), 'alu_rough'), (WW(crz[0]), crz[1]), (WW(clk[0]), 'yellow'), (WW(clk[1]), 'loom')], (.25, -.05, 1.30), n=1150, fn='Steers through the column and rack.',
  seats={0: [SCW - sd * .058], 1: [SCW - sd * .058]})
hubc = lite(cast(meet(splate(PAD, -.024, .03, 'xy', .010, .0), sball((0, -.004, -.300), .312), k=.008), h=.0028, tol=.0003), 620)
ova = lambda a, b, t, x=0., y=0.: (lambda e: e(0) - e(t))(lambda k: outline([(x + (a - k) * math.cos(q), y + (b - k) * math.sin(q)) for q in np.linspace(0, 2 * np.pi, 33)[:-1]]))
mark = (ova(.0200, .0135, .0026) + ova(.0136, .0052, .0020, 0, .0036) + ova(.0056, .0112, .0020)).extrude(.03).translate([0, .010, -.012]) ^ ball((0, -.004, -.300), .3132, 96)
skirt = ext(off(outline(PAD), -.006), -.034, -.018, 'xy') - ext(off(outline(PAD), -.0085), -.04, -.026, 'xy')
ret = U(ext(off(outline(PAD), -.004), -.0325, -.0305, 'xy') - U([rbox((x, y, -.031), (.030, .008, .02), .003, 6) for x in (-.045, .045) for y in (.040, -.052)]), [rbox((s * .090, .012, -.0300), (.030, .020, .0022), .001, 6) for s in (-1, 1)],
        [cyl((x, y, -.0308), (x, y, -.0282), .0092, n=24) for x, y in EAR], [rbox((s * .050, 0, -.0345), (.004, .050, .006), .001, 6) for s in (-1, 1)]) - U([cyl((x, y, -.04), (x, y, -.02), .0032, n=14) for x, y in EAR])
inf = turn([(0, -.0455), (.028, -.0455), (.0315, -.0435), (.0325, -.0385), (.0340, -.0375), (.0340, -.0355), (.0365, -.0345), (.0365, -.0320), (0, -.0320)], n=44)
sq = plug((.004, 0, -.0440), (.6, 0, -.8), (0, 1, 0), .011, .008, .010)
N('airbag_d', 'Driver airbag', [(WW(U(hubc, skirt)), 'trim_tan', 850), (WW(mark), 'chrome'), (WW(U(ret, [nut((.0325 * 1.35 * math.cos(a), .0325 * 1.35 * math.sin(a), -.0325), (0, 0, -1), .008, stud=.003) for a in np.radians([45, 135, 225, 315])])), 'dark_steel'), (WW(inf), 'steel'), (WW(sq[0]), 'yellow'), (WW(sq[1]), 'loom')],
  (.42, -.05, 1.42), n=1500, fn='Folded cushion and inflator in the wheel hub.', note='Disconnect the battery and wait as the manual directs before service.', seats={0: [SCW + F @ V(x, y, -.0282) for x, y in EAR], 1: [SCW + F @ V(.010, 0, -.0520)]})
arc_ = lambda p: SC + F @ V(*p)

col = U(turn([(0, -.115), (.0068, -.115), (.0068, -.058 + WO), (.0058, -.057 + WO), (.0058, -.049 + WO), (0, -.0485 + WO)], n=16), turn([(0, -.300), (.0225, -.300), (.0225, -.110), (0, -.110)], n=32), turn([(0, -.376), (.0185, -.376), (.0185, -.306), (.0255, -.302), (.0255, -.290), (0, -.290)], n=32), turn([(0, -.402), (.0088, -.402), (.0088, -.380), (.0125, -.378), (.0125, -.374), (0, -.374)], n=20))
spool = turn([(.0245, -.0905), (.0390, -.0905), (.0390, -.0825), (.0370, -.0795), (.0270, -.0795), (.0245, -.0815)], n=36) + turn([(.0, -.125), (.040, -.125), (.040, -.0895), (.012, -.0895), (.012, -.100), (0, -.100)], n=28)          # coiled ribbon cable for the airbag, on the switch body
shr = join(sbox((0, -.006, -.116), (.112, .086, .066), .020), sbox((0, -.005, -.160), (.084, .080, .116), .018), scyl((.034, -.020, -.150), (.066, -.024, -.126), .0215, e=.004), sbox((0, -.042, -.165), (.046, .014, .080), .006), k=.022)
shr = lite(cast(shr, h=.0032, tol=.0004), 800) - hull(rbox((0, -.006, -.116), (.104, .078, .060), .016), rbox((0, -.006, -.150), (.096, .074, .02), .014)) - hull(rbox((0, -.005, -.150), (.076, .072, .04), .014), rbox((0, -.005, -.245), (.076, .072, .04), .014)) - cyl((0, 0, -.12), (0, 0, -.06), .0455, n=40)
shr = shr - box((0, -.006, -.15), (.2, .0011, .2)) - U([cyl((.0445, .0043, -.1108), (.0660, .0052, -.1062), .0158, .0108, n=20), cyl((-.0445, .0050, -.1090), (-.0670, .0112, -.0935), .0164, .0112, n=20)]) - U([cyl((x, -.06, z), (x, -.041, z), .0045, n=16) for x, z in ((-.013, -.190), (.013, -.190), (0, -.140))]) - cyl((.034, -.020, -.150), (.080, -.0258, -.1155), .0172, n=28) - hull(cyl((.02, .003, -.146), (.08, .006, -.146), .0085, n=12), cyl((.02, .003, -.156), (.08, .006, -.156), .0085, n=12))
kd = V(.066, -.024, -.126) - V(.034, -.020, -.150)
lock = U(cyl((.012, -.0175, -.1665), (.066, -.024, -.126), .0162, n=28), rbox((.010, -.012, -.170), (.050, .034, .034), .008))
bez = turn([(.0085, 0), (.0168, 0), (.0168, .0015), (.0140, .0040), (.0085, .0040)], (.066, -.024, -.126), kd, 28) - place(box((0, 0, 0), (.002, .010, .02)), (.066, -.024, -.126), frame(kd))
barrel = turn([(0, 0), (.0088, 0), (.0088, .0028), (0, .0028)], (.066, -.024, -.126), kd, 20) - place(box((0, 0, .003), (.0018, .0100, .006)), (.066, -.024, -.126), frame(kd))


def stk(s, e):
    """Switch stalk: rubber gaiter, tapered arm, and a twist knob with grip rings and a push cap."""
    a, b = V(s * .040, .004, -.112), V(*e)
    q = [(-.062, .010, -.095), (-.100, .017, -.069)] if s < 0 else [(.062, .005, -.106), (.100, .008, -.095)]      # the left one bends toward the driver, clear of the dash
    d = (b - V(*q[1])) / np.linalg.norm(b - V(*q[1]))
    k = turn([(0, 0), (.0070, 0), (.0104, .004), (.0104, .0085), (.0090, .0095), (.0090, .0115), (.0104, .0125), (.0104, .027), (.0088, .029), (.0088, .0315), (0, .0325)], b - d * .032, d, 16)
    arm = U(pipe([a, *q, b - d * .030], [.0085, .0066, .0056, .0070], 10, 3), k, bellows(a + V(s * .008, 0, 0), a + V(s * .024, .001 if s > 0 else .006, .004 if s > 0 else .016), .0140, .0085, 1, n=14), rbox((s * .0446, .004 if s < 0 else .0115, -.1210), (.0090, .032 if s < 0 else .0235, .0215), .0015, 6))
    return arm - cyl((0, 0, -.13), (0, 0, -.08), .0440, n=48)


stalk_ = lambda s: (lambda q: ([(W(stk(s, (-.178, .022, -.036) if s < 0 else (.170, .0084, -.0645))), 'black')] + [(W(q[0]), 'white'), (W(q[1]), 'loom')]))(plug((-.0400, .010, -.1320), (0, 0, -1), (0, 1, 0), .014, .0085, .013, 4) if s < 0 else plug((.0430, .0220, -.1190), (0, 1, 0), (0, 0, 1), .0080, .0080, .0050, 2))


ear_ = lambda s: rbox((.635, YC + s * .058, .783), (.003, .050, .082), .0014, 6) - U([cyl((.62, YC + s * .063, z), (.65, YC + s * .063, z), .0036, n=12) for z in (.762, .806)])
cheek = ext(outline([(.6335, .824), (.655, .824), (.705, .782), (.712, .758), (.698, .735), (.672, .712), (.6335, .738)], .008), -.0015, .0015, 'xz') - cyl((.655, -.1, .790), (.655, .1, .790), .011, n=20)
brk = U([cheek.translate([0, YC + s * .034, 0]) + ear_(s) for s in (-1, 1)], rbox((.645, YC, .8225), (.022, .070, .003), .0014, 6), [cyl((.690, YC + s * .031, .752), (.690, YC + s * .040, .752), .010, .008, n=20) for s in (-1, 1)], cyl((.690, YC - .044, .752), (.690, YC + .044, .752), .0055, n=12), rbox((.681, YC, .7345), (.034, .066, .003), .0014, 6, R=rot('y', -33)))        # breakaway bracket: two cheeks and four ears that hang from the dash beam
tilt = [(U(cyl((-.046, -.030, -.190), (-.030, -.030, -.190), .0085, n=18), pipe([(-.048, -.030, -.190), (-.052, -.044, -.178), (-.056, -.060, -.158), (-.060, -.074, -.138)], [.0042, .0042, .0036], 8, 3)), 'steel'), (hull(ball((-.0575, -.0645, -.152), .0055, 10), rbox((-.0615, -.079, -.131), (.011, .008, .016), .0036, 6)), 'black')]
cn = [plug((x, -.046, -.305), (0, -.5462, .8376), (1, 0, 0), .018, .012, .015, 3) for x in (-.015, .015)]
lug = hull(rbox((0, -.0420, -.303), (.056, .010, .0045), .002, 6), rbox((0, -.020, -.300), (.030, .010, .006), .002, 6))
N('column', 'Steering column', tol=.0009, n=3200, geo=[(U(W(col), W(barrel)), 'steel'), (U(brk, W(U(lock, lug))), 'dark_steel'), (W(shr), 'trim_dark', 1250), (W(U(spool, bez)), 'black'), (W(tilt[0][0]), 'steel'), (W(tilt[1][0]), 'black'), (W(U(cn[0][0], cn[1][0])), 'white'), (W(U(cn[0][1], cn[1][1])), 'loom')], ex=(.08, -.05, 1.16),
  fn='Collapses in a crash. Carries the key lock and the switches for lights and wipers.', seats={0: [(.6365, YC + s * .063, z) for s in (-1, 1) for z in (.762, .806)], 1: [arc_((x, -.046 - .5462 * .0135, -.305 + .8376 * .0135)) for x in (-.008, .021)]})
N('stalk_light', 'Light and turn signal stalk', stalk_(-1), (.02, -.30, 1.10), tol=.0006, n=900, fn='Headlights, high beams, turn signals and, where fitted, fog lights.', note='After Toyota’s drawing (84140) of the switch on its side of the column. Size by eye.', src='est', seats={0: [arc_((-.0460, -.0165, -.1100)), arc_((-.0460, .0235, -.1100))], 1: [arc_((-.0400, .0180, -.1400))]})
N('stalk_wiper', 'Wiper and washer stalk', stalk_(1), (.02, .22, 1.10), tol=.0006, n=900, fn='Speeds of the front wipers, the washer, and the rear wiper on the knob.', note='After Toyota’s drawing (84652) of the switch on its side of the column. Size by eye.', src='est', seats={0: [arc_((.0460, -.0165, -.1100)), arc_((.0460, .0235, -.1100))], 1: [arc_((.0430, .0260, -.1190))]})
ig = plug((-.0292, -.0090, -.1860), (0, 0, -1), (1, 0, 0), .020, .009, .013, 5)
N('ignition_switch', 'Ignition switch', [(W(U(cyl((-.0360, -.0120, -.1700), (-.0240, -.0120, -.1700), .0140, n=32), rbox((-.0305, -.0120, -.1760), (.0100, .0240, .0220), .002, 6), [rbox((-.0265, -.0120 + e * .0150, -.1700), (.0040, .0080, .0100), .0015, 6) for e in (-1, 1)])), 'white'), (W(cyl((-.0366, -.0120, -.1700), (-.0352, -.0120, -.1700), .0060, n=24)), 'black'), (W(ig[0]), 'white'), (W(ig[1]), 'loom')], (.02, -.22, .98), tol=.0004, n=1300,
  fn='The key turns it. It wakes the van in steps: accessories, on, start.', note='A round white switch on the end of the key lock, as on Toyota’s part (84450-12200). Size by eye.', src='est', seats={0: [arc_((-.0286, -.0120 + e * .0170, -.1700)) for e in (-1, 1)], 1: [arc_((-.0305, -.0040, -.1960))]})
lev = pipe([(.026, .004, -.160), (.040, .027, -.142), (.060, .036, -.124), (.105, .024, -.104), (.150, -.018, -.092), (.200, -.058, -.066)], [.0085, .0080, .0070, .0065], 14, 5)
kd_ = V(.0560, -.0260, .0275) / np.linalg.norm((.0560, -.0260, .0275))
kw_ = np.cross((0, 0, 1), kd_) / np.linalg.norm(np.cross((0, 0, 1), kd_))
kF = np.column_stack([kd_, kw_, np.cross(kd_, kw_)])
kpt = lambda s, w=0.: V(.1760, -.0520, -.0705) + kd_ * s + kw_ * w
paddle = [((0, 0), .0150, .0140), ((.0140, .0010), .0230, .0170), ((.0360, .0030), .0340, .0165), ((.0560, .0010), .0330, .0140), ((.0680, -.0030), .0240, .0100)]      # broad flat grip, as in Toyota's drawing of 33055-08011: how far out, off to the side, width, thickness
knob = cast(join(*[sbox((0, 0, 0), (.001, .001, .001), .0004)][:0], *[stube([kpt(*a[0], ) + kw_ * s * (a[1] - a[2]) / 2, kpt(*b[0]) + kw_ * s * (b[1] - b[2]) / 2], [a[2] / 2, b[2] / 2], 2) for a, b in zip(paddle, paddle[1:]) for s in (-1, 0, 1)], k=.006), h=.0018, tol=.0003)
knob = lite(knob, 320)
kn2 = turn([(0, 0), (.0062, 0), (.0062, .0032), (.0052, .0045), (0, .0045)], kpt(.0330, .0175), kw_, 16)            # overdrive switch in the edge of the grip
piv = U(cyl((.031, .012, -.232), (.031, .012, -.146), .0050, n=14), rbox((.030, .006, -.156), (.020, .026, .018), .005, 8))
arm_ = U(hull(cyl((.031, .012, -.228), (.031, .012, -.224), .0095, n=16), cyl((.036, -.030, -.228), (.036, -.030, -.224), .0075, n=16)), hull(cyl((.036, -.030, -.228), (.036, -.030, -.224), .0075, n=16), cyl((.036, -.075, -.228), (.036, -.075, -.224), .0070, n=16)))
strap_ = turn([(.0226, -.243), (.0250, -.243), (.0250, -.228), (.0226, -.228)], n=32) + hull(rbox((.027, .010, -.236), (.018, .014, .014), .003, 6), rbox((.0245, .004, -.236), (.004, .012, .014), .0015, 6)) - cyl((0, 0, -.30), (0, 0, -.1), .0226, n=32)
swv = arc_((.036, -.075, -.226))                                      # the cable's end block on the lever arm
flg = fold([(.7235, .7535), (.7350, .742), (.7350, .690)], .003, -.411, -.327, 'xz') - U([cyl((.72, y, z), (.75, y, z), .0022, n=12) for y, z in ((-.400, .731), (-.369, .731), (-.385, .700))]) - cyl((.72, swv[1], swv[2]), (.75, swv[1], swv[2]), .0070, n=20)
blk = U(box(swv, (.012, .014, .014)), cyl(swv - V(.050, 0, 0), swv + V(.006, 0, 0), .0032, n=12), cyl(swv + V(-.006, .010, 0), swv + V(-.006, -.010, 0), .0040, n=12))
cab = U(pipe([swv - V(.040, 0, 0), swv - V(.062, 0, .002), (.655, -.340, .702), (.600, -.330, .684)], .0048, 10, 5), cyl(swv - V(.052, 0, 0), swv - V(.018, 0, 0), .0085, n=20), cyl(swv - V(.0245, 0, 0), swv - V(.0165, 0, 0), .0115, n=6))
N('shifter', 'Gear selector', tol=.0009, n=1900, geo=[(W(lev), 'chrome'), (W(U(knob, bellows((.053, .0340, -.1300), (.070, .0355, -.1190), .0135, .0085, 2, n=16))), 'black'), (W(kn2), 'plastic'), (W(U(piv, arm_)), 'steel'), (blk, 'steel'), (U(W(strap_), flg), 'dark_steel'), (cab, 'black')], ex=(.18, .10, 1.24),
  fn='Column-mounted lever: P, R, N, D and lower ranges.', note='The cable is shown as a short length.', seats={0: [(.7365, -.400, .731), (.7365, -.369, .731), (.7365, -.385, .700)], 1: [swv + V(.006, 0, 0)]})


def ujoint(p, a, b, r=.0135):
    """Universal joint at p between shafts leaving along a and b: two forks and the cross. Returns (forks, cross)."""
    p, a, b = V(*p), V(*a) / np.linalg.norm(a), V(*b) / np.linalg.norm(b)
    u = np.cross(a, b)
    u /= np.linalg.norm(u)
    v = np.cross(b, u)
    fork = lambda d, w: U(cyl(p + d * .0185, p + d * .036, r, n=24), [hull(cyl(p + s * w * .0112, p + s * w * .0158, .0095, n=20), place(rbox((0, 0, .0205), (.0050, .018, .006), .0015, 6), p + s * w * .0122, np.column_stack([w, np.cross(d, w), d]))) for s in (-1, 1)])
    return U(fork(a, u), fork(b, v)), U(cyl(p - u * .0165, p + u * .0165, .0052, n=16), cyl(p - v * .0165, p + v * .0165, .0052, n=16), ball(p, .0078, 12))


# steering shaft after Toyota's drawing of 45220-08011: a joint at each end, a rubber coupling under the upper one, two halves that slide into each other, and a round dust seal where it goes through the floor
e1, e2 = SHAFT, -TOWER                                                 # down the shaft, down the pinion
assert np.abs(COL - (SC - sd * .42)).max() < .001 and np.abs(COLD - sd).max() < .001, 'front.py and the steering column do not meet'
sq = lambda s: COL + e1 * s
sl = float(np.linalg.norm(LOWJ - COL))
j1, j2 = ujoint(COL, sd, e1), ujoint(LOWJ, -e1, e2)
c1, c2 = COL + sd * .0285 + V(.0085, 0, -.0130), LOWJ + e2 * .0285 + V(.0130, 0, -.0085)       # pinch bolts, square to the shaft
pin = lambda c: rbox(c, (.018, .030, .017), .004)
slot = lambda c, q, d: place(box((0, 0, 0), (.040, .0022, .032)), (c + q) / 2, np.column_stack([np.cross((0, 1, 0), d), (0, 1, 0), d]))
sU = np.cross(e1, (0, 1, 0)) / np.linalg.norm(np.cross(e1, (0, 1, 0)))
sW = np.cross(e1, sU)
cbolt = [sU * .0205 * math.cos(a) + sW * .0205 * math.sin(a) for a in np.radians((45, 135, 225, 315))]
ish = U(j1[0], j2[0], pin(c1), cyl(COL + sd * .030, COL + sd * .040, .0135, n=24), cyl(LOWJ + e2 * .030, LOWJ + e2 * .040, .0135, n=24), pin(c2),
        turn([(0, .0340), (.0290, .0340), (.0290, .0375), (0, .0375)], COL, e1, 36), turn([(0, .0465), (.0290, .0465), (.0290, .0500), (.0130, .0500), (.0130, .0620), (0, .0620)], COL, e1, 36), [cyl(sq(.0305) + q, sq(.0535) + q, .0055, n=6) for q in cbolt],
        cyl(sq(.055), sq(sl * .56), .0092, n=20) - U([place(box((0, 0, 0), (.02, .02, .5)), sq(sl * .5) + sU * s * .0175, np.column_stack([sU, sW, e1])) for s in (-1, 1)]), turn([(0, 0), (.0150, 0), (.0150, .0120), (.0125, .0150), (.0125, sl * .52 - .0340), (0, sl * .52 - .0340)], sq(sl * .48), e1, 28))
ish = ish - cyl(COL + sd * .0185, COL + sd * .06, .0089, n=20) - cyl(LOWJ + e2 * .0185, LOWJ + e2 * .06, .0085, n=20) - slot(c1, COL + sd * .0285, sd) - slot(c2, LOWJ + e2 * .0285, e2) - U([cyl(c - V(0, .03, 0), c + V(0, .03, 0), .0036, n=12) for c in (c1, c2)])
seal_ = turn([(.0126, -.0160), (.0190, -.0160), (.0190, -.0040), (.0335, -.0030), (.0342, 0), (.0335, .0030), (.0190, .0040), (.0190, .0100), (.0155, .0160), (.0126, .0160)], TOE, e1, 40)
P('inter_steer', 'Steering intermediate shaft', 'Suspension & steering', thin([(ish, 'steel'), (U(j1[1], j2[1]), 'dark_steel')], .001, 1900) + [(U(seal_, turn([(0, .0375), (.0270, .0375), (.0270, .0465), (0, .0465)], COL, e1, 32)), 'rubber')], ex=(.0, 0, .70), fn='Two universal joints carry steering through the floor to the rack.', note='After Toyota’s own drawing (45220-08011): a joint at each end, a rubber coupling, two halves that slide into each other, a round dust seal. It ships in a box 19.2 inches long. The way through the floor is estimated.', seats={0: [c1 + V(0, .015, 0), c2 + V(0, .015, 0)]})

BP, GP = V(.480, -.450, .878), V(.395, -.300, .768)                  # brake and accelerator pivots
bw = ext(outline([(.3435, .735), (.3435, .915), (.42, .915), (.495, .900), (.503, .880), (.495, .860), (.474, .852), (.466, .802), (.444, .784), (.39, .772)], .010), -.0015, .0015, 'xz') - cyl((.4285, -.1, .8315), (.4285, .1, .8315), .026, n=28) - rbox((.385, 0, .893), (.050, .1, .018), .008)
bf = ext(outline([(BP[1] + y, z) for y, z in ((-.064, .735), (-.064, .768), (-.040, .790), (-.040, .872), (-.064, .884), (-.064, .912), (.064, .912), (.064, .884), (.040, .872), (.040, .790), (.064, .768), (.064, .735), (.032, .735), (.022, .752), (-.022, .752), (-.032, .735))], .006), .3435, .3465, 'yz') - cyl((.33, BP[1], .795), (.36, BP[1], .795), .026, n=28) - U([cyl((.33, BP[1] + y, z), (.36, BP[1] + y, z), .0036, n=12) for y in (-.050, .050) for z in (.752, .897)])
bk = U([bw.translate([0, BP[1] + s * .024, 0]) for s in (-1, 1)], bf, rbox((.455, BP[1], .9085), (.05, .050, .003), .0014, 6), cyl(BP - V(0, .030, 0), BP + V(0, .031, 0), .0050, n=14), nut(BP + V(0, .0255, 0), (0, 1, 0), .012), bolt(BP - V(0, .0255, 0), (0, -1, 0), .012),
       ext(outline([(.480, .894), (.500, .892), (.541, .850), (.541, .822), (.534, .822), (.512, .852), (.480, .866)], .004), BP[1] - .0255, BP[1] - .0225, 'xz'), rbox((.5395, BP[1] - .008, .834), (.003, .034, .026), .0014, 6) - cyl((.53, BP[1] - .004, .834), (.55, BP[1] - .004, .834), .0053, n=20), rbox((.3595, BP[1], .9135), (.032, .050, .003), .0014, 6))
AP = [(.480, -.450, .878), (.489, -.450, .835), (.499, -.450, .790), (.511, -.450, .725), (.521, -.440, .660), (.528, -.418, .605), (.534, -.402, .568)]
ped = U([hull(rbox(p, (w, .0075, .016), .0028, 6), rbox(q, (w, .0075, .016), .0028, 6)) for p, q, w in zip(AP[:-1], AP[1:], (.026, .028, .026, .023, .021, .020))], cyl(BP - V(0, .020, 0), BP + V(0, .020, 0), .0110, n=24))
def tread(c, w, h, n, R, nar=0.):
    """Rubber pedal pad: thick rim around a ribbed face, nar narrower at the bottom."""
    o = outline([(-w / 2, h / 2), (w / 2, h / 2), (w / 2 - nar, -h / 2), (-w / 2 + nar, -h / 2)], .006)
    m = o.extrude(.0095) - off(o, -.005).extrude(.02).translate([0, 0, .0070]) + U([box((0, z, .0076), (w - .009 - nar, h / n * .40, .0036)) for z in (np.arange(n) - (n - 1) / 2) * (h - .012) / n])
    return place(m, c, np.column_stack([R @ V(0, 1, 0), R @ V(0, 0, 1), R @ V(1, 0, 0)]))



Rp = rot('y', -25)
rod_ = U(cyl((.322, BP[1], .795), (.478, BP[1], .795), .0058, n=14), cyl((.446, BP[1], .795), (.458, BP[1], .795), .0090, n=6), [rbox((.490, BP[1] + s * .0075, .795), (.036, .0030, .020), .0014, 6) for s in (-1, 1)], rbox((.4735, BP[1], .795), (.004, .018, .020), .0014, 6), cyl((.499, BP[1] - .013, .795), (.499, BP[1] + .013, .795), .0045, n=14))
gb = U(rbox((.345, -.296, .768), (.003, .128, .058), .0014, 6), [ext(outline([(.3435, .744), (.3435, .792), (.388, .780), (.404, .775), (.404, .760), (.388, .756)], .004), GP[1] + s * .030 - .0012, GP[1] + s * .030 + .0012, 'xz') for s in (-1, 1)])
ga = U(pipe([(.3735, -.344, .849), (.378, -.344, .830), (.391, -.341, .785), (.395, -.338, .768)], .0052, 10, 3), cyl(GP - V(0, .043, 0), GP + V(0, .040, 0), .0052, n=14), pipe([(.395, -.262, .768), (.404, -.260, .752), (.440, -.257, .690), (.500, -.249, .610), (.542, -.245, .575)], .0056, 10, 4), rbox((.3735, -.344, .848), (.009, .012, .016), .003, 6), rbox((.5445, -.245, .5715), (.007, .030, .030), .0025, 6, R=Rp))
spr = U(coil((.4635, BP[1] + .013, .795), (.449, BP[1] + .013, .9085), .0058, .0012, 9, 4, 9), pipe([(.499, BP[1] + .004, .772), (.480, BP[1] + .013, .772), (.466, BP[1] + .010, .788), (.4635, BP[1] + .0072, .7955)], .0012, 5, 2), coil(GP + V(0, -.018, 0), GP + V(0, .018, 0), .0085, .0012, 5, 4, 9), pipe([GP + V(-.0085, -.018, 0), GP + V(-.030, -.018, .006), GP + V(-.049, -.018, .006)], .0012, 5, 2))
gpad = U(rbox((.555, -.245, .545), (.008, .048, .112), .0035, 8, R=Rp), hull(rbox(V(.555, -.245, .545) + Rp @ V(-.006, 0, .026), (.008, .034, .030), .003, 6, R=Rp), rbox(V(.555, -.245, .545) + Rp @ V(-.002, 0, -.040), (.004, .034, .010), .0015, 6, R=Rp)))
ys = BP[1] - .004
stop_ = (U(cyl((.519, ys, .834), (.553, ys, .834), .0050, n=14), cyl((.533, ys, .834), (.538, ys, .834), .0095, n=6), cyl((.541, ys, .834), (.546, ys, .834), .0095, n=6)), U(cyl((.5005, ys, .834), (.520, ys, .834), .0030, n=10), cyl((.546, ys, .834), (.560, ys, .834), .0100, n=18)), plug((.559, ys, .834), (.3, 0, 1), (1, 0, 0), .012, .010, .016))      # stop lamp switch with its lock nuts
cb = U(turn([(0, 0), (.0125, 0), (.0125, .003), (.0085, .004), (.0085, .013), (.0045, .016), (0, .016)], (.3440, -.3435, .847), (1, 0, 0), 20))
N('pedals', 'Pedals', [(U(bk, gb), 'dark_steel'), (U(ped, rbox((.541, -.388, .553), (.004, .078, .046), .0018, 6, R=Rp)), 'dark_steel'), (rod_, 'steel'), (spr, 'steel'), (U(ga, cyl((.355, -.3435, .847), (.374, -.344, .849), .0014, n=8)), 'steel'), (tread((.541, -.388, .553), .095, .054, 5, Rp, .010), 'rubber'), (U(tread(V(.555, -.245, .545) + Rp @ V(.001, 0, 0), .050, .115, 9, Rp)), 'rubber'), (gpad, 'black'), (cb, 'black')],
  (.02, -.05, .98), tol=.0009, n=3250, fn='Accelerator and brake. The parking brake has a pedal of its own, further left.', seats={0: [(.3465, BP[1] - .050, .897), (.3465, BP[1] + .050, .897), (.3465, -.351, .752), (.3465, -.243, .780)]})
N('stop_switch', 'Stop light switch', [(stop_[0], 'steel'), (cyl((.5005, ys, .834), (.520, ys, .834), .0030, n=10), 'white'), (cyl((.546, ys, .834), (.5600, ys, .834), .0100, n=28), 'steel'), (stop_[2][0], 'blue'), (stop_[2][1], 'loom')], (.12, -.10, 1.02), tol=.0002, n=1100, src='est',
  fn='As soon as the pedal leaves its plunger, the brake lights come on, and the shift lock and the cruise control hear of it.', note='After photos of Toyota’s part (84340-06010): a steel can with a threaded neck and a blue plug. Drawn shorter than it is, to pass the cross beam.', seats={0: [(.5400, ys, .8420)], 1: [(.5590, ys, .8460)]})
# parking brake pedal (Toyota 46200-08020): a pressed bracket on the firewall, the pedal's arm on its pivot, and a toothed sector that holds it. The cable hangs in front of the pivot, so pressing the pad pulls it up
QP, QY = V(.4520, 0, .8000), -.6550
qdisc = lambda r, y0, y1, n=28: cyl((QP[0], y0, QP[2]), (QP[0], y1, QP[2]), r, n=n)
qside = ext(outline([(.3445, .7060), (.3445, .8860), (.3900, .8860), (.4700, .8420), (.4900, .8080), (.4820, .7700), (.4300, .7280), (.3900, .7060)], .008), QY - .0240, QY - .0215, 'xz') - ext(outline([(.3640, .7700), (.3640, .8560), (.4000, .8480), (.4100, .8000), (.3960, .7600)], .010), QY - .04, QY, 'xz')
qbr = U(qside, box((.3457, QY - .0010, .7960), (.0024, .0460, .1800)), box((.4000, QY - .0110, .7270), (.0300, .0250, .0024)) - cyl((.402, QY, .70), (.402, QY, .75), .0045, n=14))
qbolt = [V(.3469, QY + .0060, z) for z in (.7240, .8020, .8700)]
qbr -= U([cyl(q - V(.02, 0, 0), q + V(.02, 0, 0), .0046, n=14) for q in qbolt])
qpath = [((.3980, .8060), .0090), ((.4520, .8000), .0170), ((.4740, .7450), .0125), ((.5200, .6700), .0120), ((.5700, .6180), .0110)]
qarm = U([M.batch_hull([cyl((x, QY - .0030, z), (x, QY + .0030, z), r, n=20) for (x, z), r in (a, b)]) for a, b in zip(qpath[:-1], qpath[1:])])
qsec = (ext(outline([(QP[0] + r * math.cos(math.radians(a)), QP[2] + r * math.sin(math.radians(a))) for a, r in [(20 + i * 3, .0480 - .0032 * (i % 2)) for i in range(31)]] + [(QP[0], QP[2])]), QY - .0110, QY - .0075, 'xz'))
Rq = rot('y', -38)
qpaw = M.batch_hull([cyl((.4760, QY - .0110, .8480), (.4760, QY - .0070, .8480), .0070, n=16), cyl((.4640, QY - .0110, .8490), (.4640, QY - .0070, .8490), .0035, n=12)]) + cyl((.4300, QY - .0220, .8390), (.4300, QY - .0070, .8390), .0030, n=12)
N('parking_pedal', 'Parking brake pedal', [(qbr, 'dark_steel'), (U(qarm, qsec, rbox((.5810, QY, .6090), (.0040, .0420, .0580), .0018, 6, R=Rq)), 'dark_steel'), (qpaw, 'steel'),
                                            (U(qdisc(.0070, QY - .0260, QY + .0080), qdisc(.0125, QY - .0285, QY - .0240, 6), qdisc(.0125, QY + .0035, QY + .0065), cyl((.3980, QY - .0080, .8060), (.3980, QY + .0080, .8060), .0040, n=14), pipe([(.3980, QY + .0060, .8060), (.4000, QY + .0050, .7800), (.4020, QY, .7500), (.4020, QY, .7280)], .0016, 6, 3), cyl((.402, QY, .7215), (.402, QY, .7330), .0070, n=6), coil(QP + V(0, QY + .0070, 0), QP + V(0, QY + .0230, 0), .0105, .0012, 6, 4, 9)), 'steel'),
                                            (tread((.5835, QY, .6090), .0480, .0640, 4, Rq), 'rubber')],
  (.02, -.05, .98), tol=.0009, n=2600, fn='Pressing it pulls the cable to the rear shoes. A toothed sector holds it down.', note='After Toyota’s own drawing (46200-08020), which has no scale. It ships in a box of 16.5 x 9.5 x 5.6 inches. Its place left of the brake pedal is estimated.', seats={0: qbolt})
# ---- seats ------------------------------------------------------------------------------------------------------
Rb = rot('y', 20)


def groove(s, *planes, w=.0045, depth=.0045):
    """Sewn seams: press shallow lines into a soft shape where it crosses each plane. A plane is (point, normal) or (point, normal, mask over points)."""
    def f(p):
        d = s(p)
        for q, n, *k in planes:
            e = depth * np.exp(-(((p - np.asarray(q, float)) @ np.asarray(n, float)) / w) ** 2)
            d = d + (e * k[0](p) if k else e)
        return d
    return SD(f, s.lo, s.hi)


def cushions(w, back):
    """Foam and cloth, drawn once for each width. Seat part: x rearward from the hip point, z up from the seat pan. Back part: the same axes before it leans."""
    q, i, B = w / 2, w / 2 - .108, back / .62
    base = splate([(-.440, .045), (-.450, .085), (-.428, .122), (-.36, .136), (-.22, .130), (-.06, .113), (.02, .108), (.050, .095), (.055, .045), (-.40, .018)], -q + .026, q - .026, 'xz', .026)
    base = meet(base, splate([(-.415, -q + .040), (-.445, -q + .085), (-.456, 0), (-.445, q - .085), (-.415, q - .040), (-.33, q - .024), (.08, q - .028), (.08, -q + .028), (-.33, -q + .024)], -.05, .25, 'xy', .01), k=.030)
    lower = join(base, *[stube([(-.392, e * (q - .050), .098), (-.27, e * (q - .046), .119), (-.08, e * (q - .046), .119), (.02, e * (q - .048), .106)], [.030, .037, .038, .032], 4) for e in (-1, 1)], k=.030)
    panel = lambda pts, pl, a, b: splate(pts, a, b, pl, .010, -.0012)
    sq = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]
    seat_in = [panel(sq(a, b, -i, i), 'xy', .085, .160) for a, b in ((-.372, -.255), (-.255, -.130), (-.130, .030))]
    lower = groove(cut(lower, splate(sq(-.372, .030, -i, i), .114, .2, 'xy', .004, .0012), k=.006), ((-.392, 0, 0), (1, 0, 0)), *[((0, e * (q - .022), 0), (0, 1, 0), lambda p: p[:, 2] > .05) for e in (-1, 1)])
    lin = meet(grow(base, .0045), join(*seat_in, k=0), k=.010)
    bp = [(-.046, .015), (-.058, .12), (-.054, .22), (-.042, .36), (-.031, .50), (-.022, .575), (-.004, .610), (.026, .617), (.050, .600), (.060, .50), (.062, .30), (.062, .08), (.052, .008), (-.03, -.005)]
    fp = [(-q + .040, 0), (-q + .028, .20), (-q + .030, .42), (-q + .050, .545), (-q + .090, .617)]
    spine = meet(splate([(a, c * B) for a, c in bp], -q, q, 'xz', .012), splate([(a, c * B) for a, c in fp + [(-a, c) for a, c in fp[::-1]]], -.2, .2, 'yz', .012), k=.030)
    upper = join(spine, *[stube([(a, e * v, c * B) for a, v, c in ((-.042, q - .056, .055), (-.064, q - .052, .17), (-.064, q - .053, .33), (-.046, q - .062, .47), (-.028, q - .085, .555))], [.028, .037, .036, .029, .022], 4) for e in (-1, 1)], k=.032)
    back_in = [panel(sq(-i, i, a * B, b * B), 'yz', -.2, .0) for a, b in ((.045, .205), (.205, .365), (.365, .530))]
    upper = groove(cut(upper, meet(splate(sq(-i, i, .045 * B, .530 * B), -.2, .02, 'yz', .004, .0012), SD(lambda p: -spine(p) - .014, spine.lo - .1, spine.hi + .1), k=.001), k=.006), ((.030, 0, 0), (1, 0, 0)))
    uin = meet(grow(spine, .0045), join(*back_in, k=0), k=.010)
    head = join(sbox((.014, 0, .714 * B), (.080, .236, .132), .036), stube([(-.004, -.072, .712 * B), (-.004, .072, .712 * B)], .036, 1), k=.030)
    head = groove(head, *[((0, e * .088, 0), (0, 1, 0)) for e in (-1, 1)], ((.034, 0, 0), (1, 0, 0)))
    pouch = meet(grow(spine, .0060), splate([(-q + .070, .075 * B), (q - .070, .075 * B), (q - .062, .325 * B), (0, .312 * B), (-q + .062, .325 * B)], .030, .2, 'yz', .006), k=.004)
    g = lambda s, h, n: lite(cast(s, h=h, tol=.0006), n)
    return [g(lower, .0055, 760), g(lin, .0055, 300), g(upper, .0060, 700), g(uin, .0060, 300), g(head, .0050, 260), g(pouch, .0050, 130)]


def seat(x, y, z, w=.50, back=.62, arm=0, leg=.17, slide=True, pocket=False, shield=(-1, 1), knob=0, floor=.40365):
    """Hip point at (x, y); z is the floor height under it. arm: -1, 1 or 2 for both sides. slide: on tracks, otherwise on legs that hook to the floor. floor: height of the steel under the carpet, which the feet stand on. knob: side of the recliner lever."""
    q, B, s = w / 2, back / .62, leg
    pad = lambda a, y: box((a, y, (floor - z + .003) / 2), (.022, .026, z - floor + .003))         # foot, down through the carpet
    if (w, back) not in SOFT:
        SOFT[w, back] = cushions(w, back)
    lo, li, up, ui, hd, po = SOFT[w, back]
    O = V(.035, 0, s + .12)
    L = lambda m: place(m, O, Rb)                                       # onto the leaning back
    lo, li = lo.translate([0, 0, s]), li.translate([0, 0, s])
    r = q - .100                                                        # tracks and legs run this far from the middle
    fr = [rbox((-.19, 0, s + .012), (.40, w - .13, .014), .005, 6), *[ext(outline([(-.415, s + .030), (-.415, s - .002), (-.10, s - .010), (.03, s - .006), (.075, s + .050), (.085, s + .130), (.050, s + .165), (.020, s + .130), (.010, s + .055)], .012), e * (q - .034) - .0016, e * (q - .034) + .0016, 'xz') for e in (-1, 1)],
          cyl((.035, -q + .03, s + .12), (.035, q - .03, s + .12), .0095, n=14), cyl((-.375, -q + .035, s + .008), (-.375, q - .035, s + .008), .0100, n=12)]
    fb = [L(rbox((.030, e * (q - .036), .075), (.040, .004, .150), .0018, 6)) for e in (-1, 1)]                # what leans back with the backrest is kept apart: the page lets it recline
    post = [L(cyl((.012, e * .060, back - .03), (.012, e * .060, .66 * B), .0055, n=10)) for e in (-1, 1)]
    pl, pb = [], [L(turn([(0, 0), (.0125, 0), (.0125, .004), (.0095, .009), (0, .009)], (.012, e * .060, .608 * B), (0, 0, 1), 14)) for e in (-1, 1)]
    if slide:
        cc = outline([(-.020, 0), (.020, 0), (.020, .022), (.011, .022), (.011, .019), (.0165, .019), (.0165, .003), (-.0165, .003), (-.0165, .019), (-.011, .019), (-.011, .022), (-.020, .022)])
        for e in (-1, 1):
            fr += [ext(cc, -.415, .045, 'yz').translate([0, e * r, 0]), rbox((-.185, e * r, .0195), (.400, .0170, .034), .002, 6)]
            fr += [U(rbox((a, e * r, .0035), (.050, .034, .0055), .0015, 6), pad(b, e * r)) - cyl((b, e * r, -.03), (b, e * r, .02), .0036, n=12) for a, b in ((-.424, -.4335), (.054, .0635))]
            fr += [ext(outline([(a - .030, .034), (a + .030, .034), (a + .020, s + .012), (a - .020, s + .012)], .004), e * r - .0016, e * r + .0016, 'xz') + hull(rbox((a, e * (r + .011), .038), (.056, .022, .003), .0012, 6), rbox((a, e * r, .046), (.050, .004, .003), .0012, 6)) for a in (-.350, -.020)]
        fr.append(pipe([(-.355, -r, .042), (-.425, -r + .004, .044), (-.447, -r + .028, .050), (-.450, 0, .052), (-.447, r - .028, .050), (-.425, r - .004, .044), (-.355, r, .042)], .0055, 8, 3))
    else:
        for e in (-1, 1):
            fr += [pipe([(-.395, e * r, .012), (-.385, e * r, .040), (-.360, e * r, s + .008)], .0125, 10, 2), pipe([(.030, e * r, .012), (.022, e * r, .045), (-.015, e * r, s + .008)], .0125, 10, 2), cyl((-.383, e * r, .045), (.022, e * r, .045), .0085, n=10)]
            fr += [U(rbox((a, e * r, .0045), (.066, .036, .007), .002, 6), pad(a + f, e * r), rbox((a - .4 * f, e * r, .013), (.034, .026, .022), .004, 6)) - cyl((a + f, e * r, -.03), (a + f, e * r, .03), .0036, n=12) for a, f in ((-.404, -.022), (.039, .022))]
        fr += [cyl((-.383, -r, .045), (-.383, r, .045), .0085, n=10), pipe([(-.380, -.10, s - .004), (-.425, -.095, s - .012), (-.432, 0, s - .014), (-.425, .095, s - .012), (-.380, .10, s - .004)], .0050, 8, 3)]
    for e in shield:
        o = [(-.415, s - .032), (-.432, s - .004), (-.425, s + .022), (-.22, s + .032), (-.045, s + .052), (.000, s + .112), (.030, s + .150), (.070, s + .152), (.098, s + .118), (.096, s + .050), (.066, s - .012), (-.02, s - .038), (-.22, s - .046)]
        a, t = e * (q - .012), .006 if e == -knob else .017          # thinner beside the console
        pl += [ext(c, min(a, a + e * w_), max(a, a + e * w_), 'xz') for c, w_ in ((outline(o, .018), t), (off(outline(o, .018), -.004), t + .0025))]
        pl += [cyl((a_, e * (q - .036), b_), (a_, e * (q - .008), b_), .007, n=10) for a_, b_ in ((-.30, s + .008), (.045, s + .100))]
        pl.append(turn([(0, 0), (.030, 0), (.030, .0015), (.026, .0040), (0, .0040)], (.038, e * (q + t - .011 if t > .01 else q - .006), s + .092), (0, e, 0), 22))
    lv = []
    if knob:
        lv = [hull(cyl((.030, knob * (q + .003), s + .030), (.030, knob * (q + .0155), s + .030), .0135, n=16), rbox((-.030, knob * (q + .0125), s + .022), (.030, .0075, .016), .003, 6)), hull(rbox((-.030, knob * (q + .0125), s + .022), (.030, .0075, .016), .003, 6), rbox((-.085, knob * (q + .0135), s + .010), (.020, .0065, .018), .003, 6)),
              knurl(turn([(0, 0), (.0205, 0), (.0205, .010), (.0180, .013), (0, .013)], (-.240, knob * (q + .006), s - .004), (0, knob, 0), 24), (-.240, knob * (q + .006), s - .004), (0, knob, 0), .0208, .014, 10, .0016)]
    for e in (() if not arm else (-1, 1) if arm == 2 else (arm,)):
        p, t = O + V(.000, e * (q + .006), .222), O + V(-.318, e * (q + .006), .214)
        pb.append(hull(cyl(p - V(0, .0235, 0), p + V(0, .0235, 0), .0205, n=18), rbox(p + V(-.080, 0, .006), (.050, .047, .040), .012, 8)))
        pb.append(hull(rbox(p + V(-.080, 0, .006), (.050, .047, .040), .012, 8), rbox(t + V(-.004, 0, .002), (.050, .046, .034), .014, 8)))
        pb.append(L(cyl((-.010, e * (q - .070), .226), (-.010, e * (q - .010), .226), .013, n=14)))
    mv = lambda m: (U(m) if isinstance(m, list) else m).translate([x, y, z])
    soft = [(mv(lo), 'cloth', 0), (mv(L(up)), 'cloth', 0), (mv(L(hd)), 'cloth', 0), (mv(li), 'cloth_dark', 0), (mv(L(ui)), 'cloth_dark', 0)] + ([(mv(L(po)), 'cloth_dark', 0)] if pocket else [])
    return soft + [(mv(U(fr)), 'dark_steel', 810), (mv(U(fb)), 'dark_steel', 40)] + ([(mv(U(pl)), 'trim_dark', 270 + 60 * len(shield))] if pl else []) + [(mv(U(pb)), 'trim_dark', 60 + 130 * abs(arm)), (mv(post), 'steel')] + ([(mv(lv), 'black', 190)] if lv else []), {0: [(x + a, y + e * r, z + (.00625 if slide else .008)) for a in ((-.4335, .0635) if slide else (-.426, .061)) for e in (-1, 1)]}


SOFT = {}


def S(pid, name, geo, ex, fn, **k):
    N(pid, name, geo[0], ex, fn=fn, seats=geo[1], **k)


zf = FL + .012
S('seat_driver', 'Driver seat', seat(1.32, -.385, zf, arm=1, pocket=True, knob=-1), (0, -.15, .85), 'Slides and reclines. The frame bolts straight to the floor.')
S('seat_pass', 'Front passenger seat', seat(1.32, .385, zf, arm=-1, pocket=True, knob=1), (0, .15, .85), 'Slides and reclines.')
S('seat_2l', 'Second-row chair, left', seat(2.22, -.36, zf, arm=2, w=.48, slide=False), (.05, -.12, .85), 'Captain’s chair. Lifts out for cargo.', note='Some trims had a bench here.')
S('seat_2r', 'Second-row chair, right', seat(2.22, .36, zf, arm=2, w=.48, slide=False), (.05, .12, .85), 'Captain’s chair. Lifts out for cargo.', note='Some trims had a bench here.')
S('seat_3l', 'Third-row seat, left half', seat(3.10, -.235, .487, w=.46, back=.55, leg=.13, slide=False, shield=(), floor=.4700), (.10, -.08, .85), 'One half of the split third row.')
S('seat_3r', 'Third-row seat, right half', seat(3.10, .235, .487, w=.46, back=.55, leg=.13, slide=False, shield=(), floor=.4700), (.10, .08, .85), 'One half of the split third row.')
def strap(pts, w=.046, t=.0024, sub=5):
    """Webbing: a flat strip w wide (along x) and t thick, following a path."""
    p = catmull(pts, sub)
    d = np.gradient(p, axis=0)
    n = np.cross(d, (1, 0, 0))
    n = n / np.linalg.norm(n, axis=1)[:, None] * t / 2
    a = V(w / 2, 0, 0)
    v = np.stack([p - a - n, p + a - n, p + a + n, p - a + n], 1).reshape(-1, 3)
    k = len(p)
    f = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4) for i in range(k - 1) for j in range(4)] + [(4 * i + j, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(k - 1) for j in range(4)] + [(0, 2, 1), (0, 3, 2), (4 * k - 4, 4 * k - 3, 4 * k - 2), (4 * k - 4, 4 * k - 2, 4 * k - 1)]
    m = solid(v, f)
    return m if m.volume() > 0 else solid(v, [q[::-1] for q in f])


# right-hand belt: retractor at the foot of the center pillar, guide loop at the top, tongue on the free run, buckle on the seat
UP = np.column_stack([(1, 0, 0), (0, -.2588, .9659), (0, -.9659, -.2588)])      # leans in with the pillar
loop_ = place(rbox((0, 0, 0), (.072, .030, .011), .0050, 8) - rbox((0, -.003, 0), (.052, .0075, .03), .003, 6) + hull(rbox((0, .008, .001), (.040, .012, .008), .003, 6), cyl((0, .034, -.002), (0, .034, .005), .0135, n=18)), (1.543, .6350, 1.366), UP)
top_ = V(1.543, .6240, 1.3995)
belts = U(strap([(1.543, .6385, 1.357), (1.590, .705, 1.12), (1.630, .760, .80), (1.621, .768, .55)]), strap([(1.543, .6315, 1.355), (1.578, .682, 1.12), (1.604, .727, .84), (1.599, .741, .60), (1.594, .7435, .512)]), strap([(1.543, .6385, 1.357), (1.543, .6375, 1.3645), (1.543, .6325, 1.3630), (1.543, .6315, 1.355)], sub=3))
tw = V(1.6035, .7255, .845)
tng = U(rbox(tw, (.062, .011, .030), .0045, 8), rbox(tw + V(0, -.001, -.018), (.030, .008, .016), .003, 6))
blade = rbox(tw + V(0, -.001, -.040), (.024, .0026, .036), .001, 6) - box(tw + V(0, 0, -.045), (.013, .02, .009))
bs = V(1.620, .7705, .515)
rtr = U([rbox(bs + V(s * .031, 0, 0), (.0025, .044, .066), .001, 6) for s in (-1, 1)], rbox(bs + V(0, -.0235, -.010), (.064, .0025, .050), .001, 6), rbox(bs + V(0, .0215, -.004), (.064, .0025, .058), .001, 6), rbox((1.611, .7465, .4745), (.044, .0028, .030), .0012, 6), rbox((1.594, .7440, .5010), (.050, .0026, .028), .0012, 6))
rtr = U(rtr, cyl((1.611, .7445, .4735), (1.611, .7482, .4735), .0105, n=18), rbox((1.605, .8070, .4860), (.028, .0330, .0030), .001, 6), rbox((1.603, .8218, .4870), (.026, .0026, .028), .001, 6), cyl((1.543, .634, 1.3995), (1.543, .6568, 1.3995), .0055, n=12))       # tabs that reach the pillar
spo = cyl(bs + V(-.030, .001, .006), bs + V(.030, .001, .006), .0205, n=22)
rcv = U(turn([(0, 0), (.0245, 0), (.0245, .007), (.020, .010), (0, .010)], bs + V(.031, 0, .004), (1, 0, 0), 22), rbox(bs + V(-.0355, 0, -.004), (.009, .038, .050), .003, 6), rbox(bs + V(0, .002, .0335), (.060, .020, .006), .002, 6) - box(bs + V(0, .002, .0335), (.050, .008, .02)))
bk0, bk1 = V(1.388, .1020, .500), V(1.362, .0985, .690)
bd = (bk1 - bk0) / np.linalg.norm(bk1 - bk0)
BF = np.column_stack([np.cross((0, 1, 0), bd), (0, 1, 0), bd])
buck = place(U(rbox((0, 0, .030), (.033, .022, .078), .006, 8), rbox((0, 0, -.018), (.022, .014, .040), .005, 8)) - rbox((0, .0045, .068), (.026, .0045, .03), .001, 6), bk1, BF)
btn = place(rbox((0, -.0035, .0660), (.024, .0100, .010), .002, 6), bk1, BF)
stk_ = U(pipe([bk0 + bd * .012, bk0 + bd * .09, bk1 - bd * .020], .0060, 10, 2), [cyl(bk0 + bd * z, bk0 + bd * (z + .010), .0082, n=12) for z in (.014, .158)])
anc = hull(cyl(bk0 + V(0, .0052, 0), bk0 + V(0, .0082, 0), .0145, n=18), rbox(bk0 + V(-.003, .0062, .030), (.018, .0032, .020), .001, 6)) + hull(rbox(bk0 + V(-.0035, .0050, .032), (.018, .0045, .014), .001, 6), rbox(bk0 + V(-.004, .0, .040), (.014, .010, .010), .002, 6))
anc += U(rbox((bk0[0], .1040, .4765), (.044, .020, .0035), .001, 6), rbox((bk0[0], .1087, .4830), (.020, .0030, .014), .001, 6))       # foot on the tunnel
bwr = pipe([bk0 + bd * .150 + V(.005, 0, 0), bk0 + bd * .09 + V(.016, 0, 0), bk0 + V(.030, 0, .020), bk0 + V(.040, .004, -.020)], .0022, 6, 3)
spots = [(1.543, top_[1] - .0035, top_[2]), (1.611, .7445, .4735), tuple(bk0 + V(0, .0052, 0))]
cap_ = cyl((1.543, top_[1], top_[2]), (1.543, top_[1] + .012, top_[2]), .0130, n=18)
N('seat_belts', 'Front seat belts', [(both(belts), 'trim_dark'), (both(spo), 'trim_dark'), (both(U(tng, loop_, cap_, rcv, buck)), 'black'), (both(U(rtr, anc)), 'dark_steel'), (both(U(blade, stk_)), 'steel'), (both(btn), 'red_plastic'), (both(bwr), 'loom')], (0, 0, 1.05), n=2800, fn='The most effective safety device in the van.',
  seats={0: [(x, -y, z) for x, y, z in spots], 1: spots})
mir = join(sbox((.9470, 0, 1.445), (.034, .234, .061), .015), sbox((.932, 0, 1.446), (.026, .150, .044), .012), scyl((.915, 0, 1.452), (.935, 0, 1.450), .013, .020, .003), k=.016)
mir = lite(cast(mir, h=.0024, tol=.0003), 420) - rbox((.9655, 0, 1.445), (.010, .2225, .0505), .0035)
wn = V(.4226, 0, -.9063)                                         # square to the windshield, pointing into the cabin
wp = V(.9315, 0, 1.5190)
wdz = wn * (.0122 + float(skin.value(wp[None])[0]))                    # from there to the inner face of the glass
mnt = U(turn([(0, -.0044), (.0155, -.0044), (.0155, .0035), (.0125, .0070), (0, .0070)], wp, wn, 22), hull(rbox(wp + V(-.002, 0, -.0115), (.018, .022, .014), .003, 6), rbox(wp + V(-.004, 0, -.0205), (.013, .018, .006), .0025, 6)))
stm = U(ball((.9235, 0, 1.4965), .0088, 16), cyl((.9235, 0, 1.4965), (.9150, 0, 1.4590), .0052, n=14), ball((.9130, 0, 1.4530), .0105, 16))
N('rear_mirror', 'Rearview mirror', [(q[0].translate(wdz), *q[1:]) for q in [(mir, 'black', 0), (U(mnt, stm), 'black'), (rbox((.9615, 0, 1.445), (.0030, .2215, .0495), .001), 'mirror'), (hull(rbox((.952, 0, 1.4145), (.007, .026, .006), .002, 6), rbox((.955, 0, 1.4065), (.004, .020, .008), .0018, 6)), 'plastic')]], (-.10, 0, 2.3), fn='Interior mirror, bonded to the glass or roof.', seats={0: [(wp[0] + .007, 0, wp[2] - .0115)]})
Vr = rot('y', 14)
vo = outline([(-.080, -.170), (.074, -.166), (.080, -.150), (.080, .150), (.070, .168), (-.050, .170), (-.054, .148), (-.078, .146), (-.078, -.128), (-.060, -.130), (-.060, -.150), (-.080, -.152)], .007)
vis = U(ext(vo, -.0035, .0035, 'xy'), ext(off(vo, -.0035), -.0065, .0065, 'xy'), ext(off(vo, -.0075), -.0080, .0080, 'xy'))
arm_v = U(cyl((-.069, -.168, 0), (-.069, .172, 0), .0042, n=12), ball((-.069, .172, 0), .0075, 12))
van_ = U(rbox((.010, -.010, -.0085), (.082, .150, .0050), .0020, 8) - rbox((.010, -.010, -.0115), (.058, .118, .006), .0015, 6), rbox((.010, .0620, -.0118), (.030, .0040, .0024), .001, 6))
vpos = V(1.172, .300, 1.5305)
piv_ = U(rbox((1.107, .4760, 1.5445), (.052, .030, .0080), .0030, 8), hull(cyl((1.107, .4745, 1.545), (1.107, .4745, 1.530), .0095, n=16), rbox((1.107, .4740, 1.538), (.018, .016, .010), .003, 6)))
clip_ = U(rbox((1.107, .1435, 1.5440), (.020, .026, .0070), .0025, 6), hull(rbox((1.107, .1435, 1.5400), (.012, .014, .004), .0015, 6), rbox((1.104, .1435, 1.5395), (.018, .012, .004), .0015, 6)), rbox((1.0965, .1435, 1.5450), (.004, .012, .014), .0015, 6))
at_ = lambda m: place(m, vpos, Vr)
N('visors', 'Sun visors', [(both(at_(vis)), 'cloth_light'), (both(U(at_(arm_v), piv_, clip_)), 'black'), (both(at_(van_)), 'trim_tan'), (both(at_(rbox((.010, -.010, -.0092), (.059, .119, .0020), .0008, 6))), 'mirror')], (-.05, 0, 2.3), n=1250, fn='Fold down against low sun.',
  seats={0: [(1.107 + d, s * .4835 if d else s * .4835, 1.5405) for s in (-1, 1) for d in (-.0185, .0185)]})


qsw = plug((.3860, QY - .0310, .8790), (0, 0, 1), (0, 1, 0), .012, .009, .012, 1)
N('parking_switch', 'Parking brake switch', [(U(rbox((.3900, QY - .0310, .8650), (.0260, .0135, .0260), .0015, 6), rbox((.4080, QY - .0310, .8580), (.0100, .0110, .0110), .0015, 6)), 'black'), (cyl((.4120, QY - .0310, .8580), (.4210, QY - .0310, .8580), .0024, n=12), 'white'), (qsw[0], 'black'), (qsw[1], 'loom')], (.02, -.16, 1.02), tol=.0002, n=500, src='est',
  fn='Lights the red brake lamp in the dash as long as the pedal is down.', note='Shape after Toyota’s part (84550-16060). Where on the bracket it sits is estimated.', seats={0: [(.3950, QY - .0380, .8640)], 1: [(.3860, QY - .0310, .8890)]})

FLR = V(.3740, -.1950, .8750)                                                             # turn signal flasher, up on the firewall
flash = U(rbox(FLR, (.0260, .0250, .0280), .0012, 6), rbox(FLR + V(-.0010, 0, .0160), (.0130, .0140, .0060), .0010, 6), rbox(FLR - V(0, 0, .0200), (.0200, .0160, .0140), .0010, 6))
flp = plug(FLR - V(0, 0, .0240), (0, 0, -1), (0, 1, 0), .020, .013, .014, 3)
N('flasher', 'Turn signal flasher', [(flash, 'black'), (U(rbox(FLR + V(0, -.0128, 0), (.0130, .0006, .0120), .0002, 4)), 'white'), (fold([(FLR[0] - .0290, FLR[2] + .0400), (FLR[0] - .0290, FLR[2] + .0215), (FLR[0] + .0060, FLR[2] + .0215)], .0020, FLR[1] - .0080, FLR[1] + .0080, 'xz') - cyl((.33, FLR[1], FLR[2] + .0330), (.36, FLR[1], FLR[2] + .0330), .0033, n=12), 'dark_steel'), (flp[0], 'white'), (flp[1], 'loom')], (.02, .04, 1.10), tol=.0002, n=900, src='est',
  fn='Switches the turn signals on and off, over and over. The clicking you hear is this part.', note='Shape after photos of Toyota’s part (81980-32010). Two repair tips on the web place it high on the firewall behind the dash, between steering column and radio. Exactly where is estimated.', seats={0: [(FLR[0] - .0279, FLR[1], FLR[2] + .0330)], 1: [FLR - V(0, 0, .0330)]})
KP = [V(.4350, -.8560, z) for z in (.7050, .6550)]
hold = lambda q: U(rbox(q + V(0, .0010, -.0090), (.0300, .0270, .0140), .0015, 6), fold([(q[0] - .0170, q[1] - .0130), (q[0] + .0170, q[1] - .0130)], .0020, q[2] - .0200, q[2] + .0140, 'xy'))
N('relay_holders', 'Relays at the cowl side', [(U([hold(q) for q in KP]), 'black'), (U([rbox(q + V(0, .0010, .0110), (.0225, .0215, .0270), .0014, 6) for q in KP]), 'dark_steel'), (U([plug(q + V(0, .0010, -.0150), (0, 0, -1), (0, 1, 0), .018, .012, .012, 4)[0] for q in KP]), 'white'), (U([plug(q + V(0, .0010, -.0150), (0, 0, -1), (0, 1, 0), .018, .012, .012, 4)[1] for q in KP]), 'loom')], (.02, -.42, .92), tol=.0002, n=1000, src='est',
  fn='Two relays in holders of their own, in the footwell. Vans with seat heaters have one more, with fog lights another.', note='Toyota’s catalog lists two such holders “cowl side” (82660-20340), three with seat heaters, four with fog lights as well. On which side they sit, and what these two switch, waits for the wiring manual.', seats={0: [(q[0], q[1] - .0110, q[2] + .0120) for q in KP], 1: [q + V(0, .0010, -.0220) for q in KP]})

# ---- fuses and switches in the dash --------------------------------------------------------------------------------------------
# Left to right as the instrument panel drawings in Toyota's 2003 owner's manual (pages 2 and 3) show them. The dash of the model is simpler than the real one, so their places are good to a few centimeters.
JB = FB.DASH
jy0, jy1, jz0, jz1 = (JB.at(50, 0)[1], JB.at(1130, 0)[1], JB.at(0, 960)[2], JB.at(0, 0)[2])
jf = FB.fill(JB, h=.0210, board=.0100)
jbody = U(rbox((.6580, (jy0 + jy1) / 2, (jz0 + jz1) / 2), (.0390, jy1 - jy0 - .006, jz1 - jz0 - .006), .003, 6), [rbox((.6600, y, z), (.0300, .0080, .0120), .0015, 6) for y in (jy0 - .001, jy1 + .001) for z in (.735, .795)])
jp = [plug((.6400, y, .7925), (-1, 0, 0), (0, 0, 1), w, .011, .010, k) for y, w, k in ((-.6320, .020, 5), (-.6060, .024, 6), (-.5760, .026, 6), (-.5500, .018, 4))]
jb_ = U([fold([(.6262, .8480), (.6262, .8060), (.6440, .8060)], .0022, y - .0100, y + .0100, 'xz') for y in (-.586, -.550)]) - U([cyl((.60, y, .8360), (.65, y, .8360), .0036, n=12) for y in (-.586, -.550)])
stand_ = U([rbox((.6245, y, .8380), (.0014, .0190, .0190), .0004, 4) for y in (-.586, -.550)])
seen = lambda g, no=(): [(m, c) for m, c, w in g if w not in no]
OMF = 'Which fuse sits where, and what it feeds, is from Toyota’s 2003 owner’s manual. '
N('junction_dash', 'Junction block behind the dash', [(jbody, 'plastic'), (next(m for m, _, w in jf if w == 'board'), 'black'), (U(jb_, stand_), 'dark_steel'), (U([q[0] for q in jp]), 'white'), (U([q[1] for q in jp]), 'loom')], (.10, -.10, 1.16), tol=.0003, n=2400, src='est',
  fn='Hands the current out to the cabin. Fuses in front, plugs behind.', note=OMF + 'It sits left of the steering column behind a small box, says the manual. How deep, how large and how it is held is estimated.', seats={0: [(.6273, y, .8360) for y in (-.586, -.550)], 1: [(.6340, y, .7980) for y in (-.6320, -.6060, -.5760, -.5500)]})
N('fuses_3', 'Fuses behind the dash', seen(jf, ('board',)), (.22, -.10, 1.16), tol=.0002, n=2600, src='der', fn='The fuses of the cabin: gauges, wipers, brake lights, door locks, radio, windows.', note=OMF + 'Two of the large gray blocks are noise filters, the third is a plug of the main harness, says Toyota’s drawing for the 2001 Sienna.')
brl = [place(FB.relay(w, d, h), (FB.BACK_X - .0002, y, z), np.column_stack([(0, -1, 0), (0, 0, 1), (-1, 0, 0)])) for (y, z), (w, d, h) in FB.BACK]
N('relays_dash', 'Relays behind the junction block', [(U(brl[:3]), 'dark_steel'), (brl[3], 'plastic')], (-.06, -.10, 1.16), tol=.0002, n=600, src='est', fn='Power for the windows, the rear window defogger and the tail lights, and the integration relay, a small computer.', note='Names and places on the block are from Toyota’s drawing for the 2001 Sienna. How far they stand out is estimated.')
af = FB.fill(FB.AC, h=.0190, board=.0140)
N('ac_fuse', 'A/C fuse and its relay', [(m, c) for m, c, _ in af] + [(fold([(.6288, .7960), (.6288, .7440), (.6810, .7440), (.6810, .7340)], .0022, -.7010, -.6830, 'xz') - cyl((.60, -.692, .7820), (.65, -.692, .7820), .0036, n=12), 'dark_steel')], (.16, -.20, 1.10), tol=.0002, n=900, src='est',
  fn='One fuse on its own for the clutch of the A/C compressor and the front air conditioning.', note=OMF + 'It sits far left, behind the lower panel, on top of a gray block. We take that for a relay. Its exact place is estimated.', seats={0: [(.6299, -.692, .7820)]})
lean = rot('y', CB_T)
cbx = lambda m: place(m, CB, lean)
bin_ = rbox((-.0235, 0, 0), (.0430, .1130, .0670), .004, 6) - rbox((-.0190, 0, .0060), (.0400, .1080, .0500), .004, 6)
N('coin_box', 'Small box in the driver’s panel', [(cbx(U(bin_, rbox((.0000, 0, 0), (.0036, .1180, .0720), .0012, 6)) - rbox((-.0050, 0, .0090), (.0300, .1020, .0400), .004, 6)), 'trim_dark')], (.34, -.10, 1.16), tol=.0003, n=700, src='est',
  fn='Room for coins and a parking ticket. Pull it out, and you see the fuses.', note='The owner’s manual says to pull it out to reach the fuses. Shape and size are estimated.')


def key(p, w, h, deep, n=None, face=(), wires=True):
    """Switch in a panel: a frame at p, a housing deep behind it, w x h in front. n: way the panel faces. face: solids on the front, x out of the panel"""
    A = lean if n is None else axes_(n)
    c = plug((-deep, 0, 0), (-1, 0, 0), (0, 0, 1), min(w, .020) * .8, .008, .011, 4)
    return [(place(U(rbox((.0010, 0, 0), (.0026, w + .0020, h + .0020), .0010, 6), rbox((-deep / 2, 0, 0), (deep, w - .0024, h - .0024), .0012, 6)), p, A), 'black')] + [(place(U(m) if isinstance(m, list) else m, p, A), k) for m, k in face] + [(place(c[0], p, A), 'white' if wires else 'black')] + ([(place(c[1], p, A), 'loom')] if wires else [])


sp_ = lambda y: V(sl_(SWZ), y, SWZ)
wheel_ = lambda: U([cyl((.0010, -.0030, 0), (.0010, .0030, 0), .0085, n=28)], [box((.0010 + .0085 * math.cos(a), 0, .0085 * math.sin(a)), (.0012, .0058, .0010), rot('y', -math.degrees(a))) for a in np.linspace(-1.2, 1.2, 9)])
N('dimmer', 'Instrument light dimmer', key(sp_(-.6200), .0205, .0305, .030, face=[(wheel_(), 'plastic')]), (.30, -.22, 1.20), tol=.0002, n=700, src='est', fn='Turns the lights of the instruments up and down.', note='Place from the dash drawing in the 2003 owner’s manual, shape after Toyota’s drawing (84119-08010). Size by eye.', seats={0: [sp_(-.6200) - lean @ V(.0360, 0, 0)]})
N('mirror_switch', 'Mirror switch', key(sp_(-.5830), .0325, .0325, .028, face=[(U(rbox((.0028, 0, .0095), (.0040, .0200, .0080), .0015, 6), rbox((.0030, 0, -.0050), (.0050, .0220, .0170), .0035, 8)), 'plastic'), (U([box((.0056, y, z - .0050), (.0004, w, h)) for y, z, w, h in ((0, .0062, .0030, .0010), (0, -.0062, .0030, .0010), (.0085, 0, .0010, .0030), (-.0085, 0, .0010, .0030))]), 'dial')]), (.30, -.16, 1.20), tol=.0002, n=900, src='est',
  fn='Choose left or right, then tilt the glass.', note='Place from the dash drawing in the 2003 owner’s manual, shape after photos of Toyota’s part (84870-08010). Size by eye.', seats={0: [sp_(-.5830) - lean @ V(.0340, 0, 0)]})
tri_ = [(.0052, -.0040), (0, .0050), (-.0052, -.0040)]
N('hazard_switch', 'Emergency flasher switch', key(HZ, .0220, .0115, .012, HZ_N, wires=False, face=[(rbox((.0022, 0, 0), (.0034, .0195, .0092), .0012, 6), 'red_plastic'), (ext([(y * .62, z * .62) for y, z in tri_], .0036, .0043, 'yz') - ext([(y * .34, z * .34) for y, z in tri_], .0030, .0050, 'yz'), 'white')]), (.10, .06, 1.42), tol=.0002, n=600, src='est',
  fn='All four turn signals blink together, key or no key.', note='Place from the dash drawing in the 2003 owner’s manual: above the middle vents. Size by eye.', seats={0: [HZ - HZ_N * .0190]})
rows = [CY + (i - 2) * .0305 for i in range(5)]
rock = lambda y: hull(rbox((.8655, y, .6745), (.0030, .0275, .0180), .0012, 6), rbox((.8668, y, .6800), (.0026, .0265, .0060), .0010, 6))
N('clock', 'Clock', key(HZ + V(0, -.0920, 0), .0780, .0175, .010, HZ_N, wires=False, face=[(rbox((.0024, 0, 0), (.0014, .0500, .0120), .0005, 4), 'screen'), (U([word(c, y, 0, .0088, .0031, .0003) for c, y in (('10:08', -.0030),)]), 'dial'), (U([cyl((.0016, y, 0), (.0036, y, 0), .0020, n=12) for y in (.0290, .0350)]), 'plastic')]), (.10, -.06, 1.42), tol=.0002, n=900, src='est',
  fn='Digital clock. It keeps running with the key out, through fuse number 14.', note='Place from the dash drawing in the 2003 owner’s manual: above the middle vents, left of the flasher switch. Size by eye.', seats={0: [HZ + V(0, -.0920, 0) - HZ_N * .0170]})
N('switch_row', 'Row of switches under the radio', [(U(rbox((.8640, CY, .6745), (.0040, .1600, .0265), .0015, 6), rbox((.8420, CY, .6745), (.0420, .1500, .0210), .002, 6)) - U([rbox((.8660, y, .6745), (.0050, .0283, .0190), .001, 6) for y in rows]), 'black'), (U([rock(y) for y in rows]), 'plastic'), (U([rbox((.8686, y, .6690), (.0006, .0060, .0014), .0002, 4) for y in rows]), 'dial')], (.22, 0, .96), tol=.0003, n=1100, src='est',
  fn='Depending on equipment: rear quarter windows, sliding doors, seat heaters. A van without them has blank covers.', note='Order from the dash drawing in the 2003 owner’s manual: quarter windows, sliding doors, seat heaters. Which of them your van has is open. Size by eye.', seats={0: [(.8180, CY, .6745)]})
sock = lambda p, m: place(m, p, axes_(OUT_N))
ring_o = lambda: turn([(.0108, -.0300), (.0128, -.0300), (.0128, -.0004), (.0158, 0), (.0156, .0022), (.0108, .0026)], (0, 0, 0), (1, 0, 0), 32)
N('outlets', 'Cigarette lighter and power outlet', [(U(sock(OUT[0], ring_o()), sock(OUT[1], ring_o()), [sock(q, turn([(0, -.0330), (.0118, -.0330), (.0118, -.0295), (0, -.0295)], (0, 0, 0), (1, 0, 0), 24)) for q in OUT]), 'black'), (sock(OUT[0], U(turn([(0, .0002), (.0100, .0002), (.0100, .0052), (.0088, .0066), (0, .0066)], (0, 0, 0), (1, 0, 0), 28), turn([(0, -.0240), (.0086, -.0240), (.0086, .0004), (0, .0004)], (0, 0, 0), (1, 0, 0), 24))), 'chrome'), (sock(OUT[1], turn([(.0098, -.0280), (.0107, -.0280), (.0107, .0010), (.0098, .0010)], (0, 0, 0), (1, 0, 0), 28)), 'steel')], (.22, 0, .84), tol=.0003, n=1100, src='est',
  fn='Two round sockets with 12 volts, each on its own fuse.', note='Left of the ashtray, one above the other, as in the dash drawing of the 2003 owner’s manual. Size by eye.')
ON = unit_((-.2216, 0, .975))
OP, OA = V(.7120, -.4800, .6418), rot('y', -12.8)
obd = ext(outline([(-.0205, -.0215), (.0205, -.0215), (.0185, -.0095), (-.0185, -.0095)], .002), -.012, .0125, 'yz')
obd_in = ext(outline([(-.0182, -.0198), (.0182, -.0198), (.0165, -.0112), (-.0165, -.0112)], .001), -.006, .02, 'yz')
N('obd_plug', 'Plug for the code reader', [(place(U(obd - obd_in, rbox((-.0010, 0, -.0155), (.0160, .0300, .0022), .0004, 4)), OP, OA), 'black'), (place(U([box((.0020, (i - 3.5) * .0040, z), (.0120, .0014, .0006)) for i in range(8) for z in (-.0138, -.0172)]), OP, OA), 'brass'), (place(U(rbox((-.0020, 0, -.0010), (.0140, .0640, .0018), .0006, 4), [rbox((-.0020, e * .0190, -.0052), (.0120, .0020, .0090), .0006, 4) for e in (-1, 1)]), OP, OA), 'dark_steel')], (.16, -.12, .90), tol=.0001, n=900, src='est',
  fn='Sixteen contacts in two rows. Here a code reader asks the engine computer what is wrong.', note='The shape is the standard one of all cars since 1996. Under the dash on the driver’s side, but exactly where is estimated.', seats={0: [OP + OA @ V(-.0020, e * .0280, -.0019) for e in (-1, 1)]})


def hnd(x, y, z0, z1):
    """Roof handle: bowed grip between two screw covers. z0 and z1 are the roof rail heights at its front and rear foot."""
    m = U(pipe([(-.088, y, -.013), (-.070, y * .962, -.026), (0, y * .950, -.030), (.070, y * .962, -.026), (.088, y, -.013)], [.0085, .0072, .0088, .0072, .0085], 10, 3), [hull(rbox((s * .091, y, -.006), (.034, .020, .012), .004, 6), rbox((s * .089, y * .985, -.015), (.026, .016, .008), .003, 6)) for s in (-1, 1)])
    return place(m, (x, 0, (z0 + z1) / 2), rot('y', -math.degrees(math.atan2(z1 - z0, .182))))


def lamp(x, z, w, d):
    b = hull(rbox((x, 0, z + .002), (w + .022, d + .018, .010), .004, 8), rbox((x, 0, z - .004), (w + .012, d + .008, .008), .003, 8)) - rbox((x, 0, z - .008), (w - .018, d - .004, .012), .003)
    return b, U(rbox((x, 0, z - .0045), (w - .019, d - .005, .0100), .004, 8), [box((x + k, 0, z - .0096), (.0012, d - .018, .0010)) for k in np.linspace(-.036, .036, 5)]), U(rbox((x - w / 2 + .001, 0, z - .0085), (.0070, .020, .0050), .0015, 6), cyl((x + w / 2 + .001, 0, z - .0084), (x + w / 2 + .001, 0, z - .004), .0040, n=12))


la, lb = lamp(1.85, 1.588, .130, .080), lamp(2.85, 1.582, .118, .070)
N('dome', 'Dome lights and grab handles', [(U(la[1], lb[1]), 'dial'), (U(both(U(hnd(1.30, .575, 1.5455, 1.5625), hnd(2.10, .585, 1.5905, 1.5770))), la[0], lb[0]), 'trim_tan'), (U(la[2], lb[2]), 'black')], (0, 0, 2.3), n=1800, fn='Cabin lighting and roof handles.')
JX, JY, JZ = 3.52, -.655, .560                 # jack: middle of the lead screw
link = lambda a, b, w: [ext(CS.batch_hull([CS.circle(.0105, 16).translate(a), CS.circle(.0125, 16).translate(b)]), JY + s * w - .0013, JY + s * w + .0013, 'xz') for s in (-1, 1)]
LK = [((JX + e * .013, JZ + f * (.044 if f > 0 else .043)), (JX + e * .098, JZ), .0195 if f < 0 else .0160, e, f) for e in (-1, 1) for f in (-1, 1)]
web_ = [hull(*[rbox((p[0] + (q[0] - p[0]) * t, JY, p[1] + (q[1] - p[1]) * t + f * .0100), (.004, w * 2, .0024), .001, 6) for t in (.10, .72)]) for p, q, w, e, f in LK]
tray_ = U(fold([(3.424, .4865), (3.448, .4865), (3.462, .4990), (3.578, .4990), (3.592, .4865), (3.616, .4865)], .0026, JY - .0375, JY + .0375, 'xz'), [rbox((JX, JY + s * .0365, .5060), (.060, .0024, .016), .001, 6) for s in (-1, 1)],
          [cyl((x, JY, .4395), (x, JY, .4870), .0100, n=14) + bolt((x, JY, .4878), (0, 0, 1), .010, shank=.004) for x in (3.434, 3.606)])       # floor bracket the jack sits in
jarm = [U(link(p, q, w), m) for (p, q, w, *_), m in zip(LK, web_)]                                    # lower and upper arm at the front, then at the rear
jfoot = U(fold([(JX - .048, .512), (JX - .044, .5012), (JX + .044, .5012), (JX + .048, .512)], .0026, JY - .034, JY + .034, 'xz'), [ext(outline([(JX - .036, .501), (JX + .036, .501), (JX + .026, .527), (JX - .026, .527)], .004), JY + s * .0225 - .0013, JY + s * .0225 + .0013, 'xz') for s in (-1, 1)])
jhead = U(fold([(JX - .029, .588), (JX - .029, .6155), (JX + .029, .6155), (JX + .029, .588)], .0026, JY - .0185, JY + .0185, 'xz'), [rbox((JX + e * .022, JY, .6185), (.008, .036, .0060), .0018, 6) for e in (-1, 1)])
jpin = [U([cyl((p[0], JY - .0255, p[1]), (p[0], JY + .0255, p[1]), .0048, n=12) for p, _, _, _, f in LK if f == g]) for g in (-1, 1)]
pins = U([cyl((JX + e * .098, JY - .0225, JZ), (JX + e * .098, JY + .0225, JZ), .0088, n=18) for e in (-1, 1)])
thr = [(0, 0), (.0052, 0)] + [p for i in range(16) for p in ((.0052, .012 + i * .0092), (.0064, .0145 + i * .0092), (.0064, .0165 + i * .0092), (.0052, .019 + i * .0092))] + [(.0052, .200), (0, .200)]
scr = U(turn(thr, (JX - .100, JY, JZ), (1, 0, 0), 10), turn([(0, 0), (.0110, 0), (.0110, .006), (.0080, .010), (0, .010)], (JX + .1055, JY, JZ), (1, 0, 0), 18), rbox((JX + .1175, JY, JZ), (.012, .006, .022), .0025, 6) - cyl((JX + .118, JY - .01, JZ), (JX + .118, JY + .01, JZ), .0042, n=12))
wr = U(pipe([(JX + .104, JY, .6275), (JX - .070, JY, .6275), (JX - .088, JY + .006, .6275), (JX - .092, JY + .020, .6275), (JX - .092, JY + .030, .6275)], .0062, 12, 3), turn([(0, 0), (.0080, 0), (.0135, .008), (.0135, .024), (.0115, .024), (.0115, .010), (0, .010)], (JX - .092, JY + .022, .6275), (0, 1, 0), 24), hull(cyl((JX + .098, JY, .6275), (JX + .106, JY, .6275), .0062, n=12), rbox((JX + .118, JY, .6275), (.004, .013, .0030), .0012, 6)))
band_ = U(rbox((JX + .004, JY, .6340), (.016, .022, .0022), .001, 6), [rbox((JX + .004, JY + s * .0100, .6245), (.016, .0022, .0190), .001, 6) for s in (-1, 1)])
N('jack', 'Jack and tools', [(tray_, 'dark_steel'), *[(m, 'dark_steel') for m in jarm], (jfoot, 'dark_steel'), (jhead, 'dark_steel'), (jpin[0], 'steel'), (jpin[1], 'steel'), (pins, 'steel'), (scr, 'steel'), (wr, 'steel'), (band_, 'rubber')], (.3, -.25, .75), n=2000, fn='Scissor jack and wheel wrench in the rear side trim.', note='Position and floor bracket are estimated.', seats={0: [(JX + .098, JY + .0225, JZ)]})