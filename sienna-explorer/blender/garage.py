"""Workshop: a two-post lift bay. Static room gets a Cycles-baked lightmap; lift parts stay separate because they move."""
import math
import bpy, bmesh
import numpy as np
from geo import *

X0, X1, Y0, Y1, H = -5.6, 8.4, -5.2, 5.2, 5.4
LIFT_X, POST_Y = 1.45, 1.66
TRUSS = (-4.9, -2.05, .75, 3.55, 6.4)                                      # roof beams stand between the windows
LAMP_X, LAMP_Y, LAMP = (-2.4, .3, 3.0, 5.7), (-2.55, 0, 2.55), (2.34, .13)      # light lines: middles, and length and width of one. LIGHT in world.js and export_unreal.py say the same
WIN_X = (-4.4, -1.6, 1.2, 4.0)
# One quiet palette, so that the van is the only strong color: graphite, warm white, wood, and the van's own red and tan
GM = {  # name: (colour, roughness, emission strength)
    'g_floor': ((.143, .143, .141), .30, 0), 'g_wall': ((.575, .555, .520), .8, 0), 'g_dado': ((.046, .050, .056), .5, 0), 'g_ceil': ((.034, .036, .040), .9, 0),
    'g_truss': ((.050, .053, .058), .55, 0), 'g_lamp': ((1, .965, .91), .5, 42), 'g_dim': ((1, .965, .91), .5, 13), 'g_sky': ((.58, .75, 1.0), .5, 3.0), 'g_red': ((.270, .013, .008), .32, 0), 'g_dark': ((.026, .028, .031), .5, 0),
    'g_steel': ((.36, .37, .39), .4, 0), 'g_wood': ((.330, .190, .095), .5, 0), 'g_yellow': ((.60, .40, .045), .5, 0), 'g_white': ((.72, .71, .68), .5, 0), 'g_rubber': ((.016, .016, .018), .8, 0),
    'g_box': ((.345, .235, .135), .9, 0), 'g_blue': ((.085, .110, .140), .42, 0), 'g_door': ((.190, .198, .210), .5, 0), 'g_tan': ((.47, .415, .315), .5, 0), 'g_slate': ((.105, .112, .122), .45, 0), 'g_line': ((.43, .38, .29), .30, 0)}


def room():
    """(material, solid) pairs."""
    R = []
    add = lambda mat, *ms: R.extend((mat, m) for m in ms)
    slab = lambda x0, x1, y0, y1, z0, z1: box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    rng = np.random.default_rng(11)
    shell(add, slab)
    door_(add, slab)
    roof(add, slab)
    markings(add, slab)
    bench(add, slab)                                            # the hand tools on its board are real, movable objects: see tools.py
    for x, h in ((-3.6, 1.02), (-2.85, 1.02), (3.6, 1.42)):
        chest(add, x, Y0 + .34, h)
    for x in (.0, 1.35):
        rack(add, slab, rng, x)
    for x, n in ((-1.35, 4), (-2.02, 3)):
        add('g_rubber', *[tyre((x, Y0 + .48, .102 + .206 * i)) for i in range(n)])
    rear(add, slab)
    services(add, slab)
    return R


def run(pts, r, n=8):
    """Straight pipe with elbows, as a fitter lays it. pipe() would bend it into a curve."""
    P = [V(*p) for p in pts]
    return U([*[cyl(a, b, r, n=n) for a, b in zip(P, P[1:])], *[ball(p, r * 1.25, 10) for p in P[1:-1]]])


def shell(add, slab):
    add('g_floor', slab(X0, X1, Y0, Y1, -.1, 0) - slab(-3.07, -2.93, -2.22, 2.22, -.05, .02))
    add('g_ceil', slab(X0, X1, Y0, Y1, H, H + .1))
    win = [slab(x, x + 1.9, Y1 - .3, Y1 + .4, 3.35, 4.65) for x in WIN_X]
    door = slab(X0 - .3, X0 + .4, -2.3, 2.3, 0, 3.6)
    for z0, z1, m in ((0, 1.25, 'g_dado'), (1.25, H, 'g_wall')):
        add(m, slab(X0 - .15, X0, Y0, Y1, z0, z1) - door, slab(X1, X1 + .15, Y0, Y1, z0, z1), slab(X0, X1, Y0 - .15, Y0, z0, z1), slab(X0, X1, Y1, Y1 + .15, z0, z1) - U(win))
    # the van's two colors run round the room as two thin lines, and a rubber base keeps the mop off the paint
    for m, z0, z1, d in (('g_red', 1.25, 1.292, .010), ('g_tan', 1.302, 1.318, .008), ('g_rubber', 0, .10, .012)):
        add(m, slab(X0, X1, Y0, Y0 + d, z0, z1), slab(X0, X1, Y1 - d, Y1, z0, z1), slab(X1 - d, X1, Y0 + d, Y1 - d, z0, z1), slab(X0, X0 + d, Y0 + d, -2.52, z0, z1), slab(X0, X0 + d, 2.52, Y1 - d, z0, z1))
    for x in WIN_X:                                             # steel windows: a deep frame, one mullion, two bars, and a sill
        add('g_sky', slab(x, x + 1.9, Y1 + .12, Y1 + .14, 3.35, 4.65))
        fr = slab(x - .05, x + 1.95, Y1 - .035, Y1 + .11, 3.30, 4.70) - slab(x + .015, x + 1.885, Y1 - .1, Y1 + .2, 3.365, 4.635)
        add('g_dark', U([fr, *[slab(x + 1.9 * k / 3 - .016, x + 1.9 * k / 3 + .016, Y1 + .03, Y1 + .09, 3.36, 4.64) for k in (1, 2)], slab(x, x + 1.9, Y1 + .03, Y1 + .09, 4.18, 4.212)]), slab(x - .09, x + 1.99, Y1 - .11, Y1, 3.265, 3.30))


def door_(add, slab):
    """Sectional door in its steel frame: six panels, two of them glazed, on tracks."""
    for i in range(6):
        z0, z1 = i * .6 + .005, (i + 1) * .6 - .005
        body = slab(X0 - .08, X0 - .025, -2.3, 2.3, z0, z1)
        if i in (2, 3):
            pane = [slab(X0 - .1, X0, -2.24 + k * 1.125, -2.24 + k * 1.125 + 1.065, z0 + .055, z1 - .055) for k in range(4)]
            add('g_door', body - U(pane))
            add('g_sky', slab(X0 - .066, X0 - .058, -2.25, 2.25, z0 + .05, z1 - .05))
        else:
            add('g_door', body - U([slab(X0 - .032, X0, -2.24 + k * 1.125, -2.24 + k * 1.125 + 1.065, z0 + .075, z1 - .075) for k in range(4)]))      # pressed fields
        add('g_steel', *[rbox((X0 - .012, s * 2.22, z1), (.024, .07, .10), .004, 6) for s in (-1, 1)])
    add('g_rubber', slab(X0 - .085, X0 - .02, -2.3, 2.3, 0, .035))
    add('g_dark', rbox((X0 - .005, 0, .92), (.05, .22, .03), .008), *[slab(X0 - .02, X0 + .035, s * 2.41 - .11, s * 2.41 + .11, 0, 3.72) for s in (-1, 1)], slab(X0 - .02, X0 + .035, -2.52, 2.52, 3.60, 3.80))
    add('g_yellow', *[slab(X0 + .035, X0 + .040, s * 2.41 - .035, s * 2.41 + .035, .12, 1.25) for s in (-1, 1)])
    add('g_steel', *[run([(X0 + .06, s * 2.36, 3.58), (X0 + .10, s * 2.36, 3.90), (X0 + .22, s * 2.36, 4.09), (X0 + .42, s * 2.36, 4.16), (X0 + 2.6, s * 2.36, 4.20)], .022, 8) for s in (-1, 1)])


def roof(add, slab):
    for x in TRUSS:
        ch = lambda z0, z1: U(slab(x - .055, x + .055, Y0, Y1, z0, z1))
        add('g_truss', ch(H - .13, H - .02), ch(H - .60, H - .52), *[pipe([(x, y, H - .1), (x, y + .52, H - .56), (x, y + 1.04, H - .1)], .018, 6, smooth=False) for y in np.arange(Y0, Y1 - .9, 1.04)])
        for y, s in ((Y0, 1), (Y1, -1)):                        # the beams sit on brackets
            low = 0 if x in (TRUSS[0], TRUSS[-1]) and (s > 0 or x < 0) else 2.92
            add('g_truss', slab(x - .07, x + .07, min(y, y + s * .10), max(y, y + s * .10), low, H - .02) if low else U(slab(x - .07, x + .07, min(y, y + s * .10), max(y, y + s * .10), .02, H - .02), slab(x - .11, x + .11, min(y, y + s * .14), max(y, y + s * .14), 0, .02)))
    add('g_truss', *[slab(X0, X1, y - .03, y + .03, H - .24, H - .16) for y in (-3.9, -1.3, 1.3, 3.9)])                           # purlins
    L, W = LAMP
    for x in LAMP_X:
        for y in LAMP_Y:
            add('g_lamp' if x in LAMP_X[1:3] else 'g_dim', rbox((x, y, H - .72), (L, W, .022), .008))        # full light over the van, less toward the walls
            add('g_dark', rbox((x, y, H - .694), (L + .06, W + .07, .046), .014), *[cyl((x + s * L * .38, y, H - .67), (x + s * L * .38, y, H - .13), .0035, n=6) for s in (-1, 1)])
    add('g_dark', *[run([(X0 + .4, y + .16, H - .16), (X1 - .3, y + .16, H - .16)], .013, 6) for y in LAMP_Y])                   # conduit along each line


def markings(add, slab):
    """The bay's outline, 45 mm wide, and a drain in front of it."""
    w = .045
    add('g_line', slab(-2.1, 5.2, -2.4, 2.4, 0, .0012) - slab(-2.1 + w, 5.2 - w, -2.4 + w, 2.4 - w, -1, 1))
    add('g_steel', slab(-3.10, -2.90, -2.25, 2.25, -.03, .0015) - slab(-3.075, -2.925, -2.225, 2.225, -.1, .1), U([slab(-3.078, -2.922, y, y + .010, -.022, .0004) for y in np.arange(-2.2, 2.2, .026)]))
    add('g_dark', slab(-3.07, -2.93, -2.22, 2.22, -.06, -.032))


def bench(add, slab):
    """Workbench along the +Y wall, with the tool board and its own light over it."""
    f = Y1 - .72
    add('g_wood', rbox((.9, Y1 - .37, .915), (4.22, .70, .050), .006))
    add('g_dark', slab(-1.2, 3.0, Y1 - .035, Y1 - .012, .94, 1.13))
    add('g_dark', U([*[slab(x, x + .07, f + .05, f + .12, 0, .89) for x in (-1.14, .85, 2.87)], *[slab(x, x + .07, Y1 - .14, Y1 - .07, 0, .89) for x in (-1.14, .85, 2.87)], slab(-1.14, 2.94, f + .05, f + .10, .82, .89), slab(-1.14, 2.94, Y1 - .12, Y1 - .07, .82, .89), *[slab(x, x + .05, f + .05, Y1 - .07, .82, .89) for x in (-1.13, .86, 2.88)]]))
    add('g_slate', slab(-1.10, 2.90, f + .09, Y1 - .10, .24, .27))
    for i in range(3):                                          # three drawers
        x = -.72 + .66 * i
        add('g_slate', rbox((x, Y1 - .40, .70), (.62, .52, .22), .008), rbox((x, f + .058, .70), (.60, .018, .19), .005))
        add('g_steel', rbox((x, f + .036, .765), (.36, .022, .012), .005, 6))
    # below: bins and a floor jack's worth of boxes; on top, a vise
    for i, m in enumerate(('g_slate', 'g_blue', 'g_slate', 'g_box')):
        tote(add, m, (1.22 + .42 * i, Y1 - .38, .27), (.38, .46, .24 + .05 * (i % 2)))
    v = 2.45
    add('g_slate', rbox((v, Y1 - .50, .955), (.20, .24, .03), .008), rbox((v, Y1 - .48, 1.005), (.11, .20, .09), .018), rbox((v, Y1 - .60, 1.065), (.17, .055, .085), .010), rbox((v, Y1 - .70, 1.065), (.17, .050, .085), .010), cyl((v, Y1 - .60, 1.025), (v, Y1 - .76, 1.025), .024, n=20))
    add('g_steel', cyl((v, Y1 - .74, 1.025), (v, Y1 - .86, 1.025), .012), cyl((v - .11, Y1 - .85, 1.025), (v + .11, Y1 - .85, 1.025), .0075), rbox((v, Y1 - .6285, 1.092), (.165, .006, .030), .001, 4), rbox((v, Y1 - .6735, 1.092), (.165, .006, .030), .001, 4))
    # tool board: a dark panel in a thin frame, lit from its top edge
    add('g_dark', slab(-1.2, 3.0, Y1 - .034, Y1 - .005, 1.40, 2.75))
    add('g_slate', slab(-1.225, 3.025, Y1 - .046, Y1 - .003, 1.375, 2.775) - slab(-1.2, 3.0, Y1 - .1, Y1, 1.40, 2.75), rbox((.9, Y1 - .15, 2.845), (4.10, .11, .040), .010), *[slab(x, x + .03, Y1 - .15, Y1 - .003, 2.82, 2.85) for x in (-.9, .9, 2.65)])
    add('g_dim', rbox((.9, Y1 - .15, 2.822), (3.96, .035, .008), .003))


def tote(add, m, at, s, lid=True):
    """A plastic bin: walls that lean in toward the floor, a rim, a lid, and a white label."""
    x, y, z = at
    w, d, h = s
    add(m, M.batch_hull([box((x, y, z + .005), (w * .90, d * .92, .01)), box((x, y, z + h - .02), (w * .97, d * .97, .01))]), rbox((x, y, z + h - .010), (w, d, .020), .006, 6))
    if lid and m != 'g_box':
        add('g_dark', rbox((x, y, z + h + .006), (w * .985, d * .985, .014), .005, 6))
    f = 1 if y < 0 else -1
    add('g_white', rbox((x, y + f * d * .474, z + h * .52), (min(.12, w * .42), .003, .050), .001, 4))


def bottle(c, h=.24, r=.052):
    return rev([(0, 0), (r * .94, 0), (r, .006), (r, h * .66), (r * .82, h * .78), (.020, h * .88), (.020, h), (0, h)], c, (0, 0, 1), 14)


def chest(add, x, y, h):
    """Roll cabinet: drawers with full-width pulls, corner posts, a rubber mat on top, casters."""
    w, d, z0 = .70, .52, .13
    add('g_red', rbox((x, y, z0 + h / 2), (w, d, h), .010))
    n = 5 if h < 1.2 else 7
    cut = np.r_[0, np.cumsum([1.0, 1.0, 1.0, 1.35, 1.9, 1.9, 2.1][:n])]
    z = z0 + h - .035 - cut / cut[-1] * (h - .075)
    for a, b in zip(z, z[1:]):
        add('g_red', rbox((x, y + d / 2 + .007, (a + b) / 2), (w - .075, .016, a - b - .010), .004, 6))
        add('g_steel', rbox((x, y + d / 2 + .020, a - .020), (w - .095, .018, .014), .005, 6))
    add('g_dark', rbox((x, y, z0 + h + .008), (w + .012, d + .012, .016), .006), rbox((x, y, z0 - .012), (w - .03, d - .04, .024), .004))
    add('g_dark', *[rbox((x + s * (w / 2 - .006), y + d / 2 + .004, z0 + .05), (.022, .022, .09), .006, 6) for s in (-1, 1)])
    for a in (-.27, .27):
        for b in (-.18, .18):
            add('g_rubber', cyl((x + a - .018, y + b, .052), (x + a + .018, y + b, .052), .052, n=16))
            add('g_steel', rbox((x + a, y + b, .098), (.055, .05, .022), .004, 6))
    add('g_steel', pipe([(x + w / 2, y - .16, z0 + h - .09), (x + w / 2 + .05, y - .16, z0 + h - .09), (x + w / 2 + .05, y + .16, z0 + h - .09), (x + w / 2, y + .16, z0 + h - .09)], .011, 8))


def rack(add, slab, rng, x):
    """Steel shelving with what a small shop keeps: bins, oil in bottles, filters in boxes, cartons."""
    post = [slab(x + a, x + a + .035, Y0 + b, Y0 + b + .035, 0, 2.2) for a in (0, 1.215) for b in (.03, .465)]
    add('g_dark', U(post), *[cyl((x + .02, Y0 + .046 + b, .12), (x + 1.23, Y0 + .046 + b, 2.1), .004, n=6) for b in (0,)])
    for z in (.15, .75, 1.35, 1.95):
        add('g_slate', U(slab(x, x + 1.25, Y0 + .03, Y0 + .50, z, z + .006), slab(x, x + 1.25, Y0 + .03, Y0 + .042, z - .035, z + .006), slab(x, x + 1.25, Y0 + .488, Y0 + .50, z - .035, z + .006)))
    y, left = Y0 + .265, x < 1
    # lowest: large bins. Then bottles and filters, cartons, small bins
    for i in range(3):
        tote(add, ('g_slate', 'g_blue', 'g_slate')[i] if left else ('g_blue', 'g_slate', 'g_blue')[i], (x + .225 + .40 * i, y, .157), (.38, .42, .30 + .06 * (i == 1)))
    if left:
        for i in range(8):
            for j in range(2):
                b = bottle((x + .115 + .125 * i, Y0 + .20 + .17 * j, .757), .235)
                add('g_white' if i < 4 else 'g_dark', b)
                add('g_red' if i < 4 else 'g_tan', rbox((x + .115 + .125 * i, Y0 + .252 + .17 * j, .757 + .078), (.060, .004, .085), .001, 4))
    else:
        for i in range(5):
            for j in range(2 + (i % 2)):
                add('g_white', rbox((x + .16 + .23 * i, y, .757 + .058 + .118 * j), (.215, .30, .112), .003, 4))
                add('g_red', box((x + .16 + .23 * i, y, .757 + .030 + .118 * j), (.2162, .3012, .022)))
    u = x + .07
    for w, h in ((.36, .30), (.28, .21), (.40, .34)) if left else ((.44, .26), (.30, .36), (.30, .24)):
        add('g_box', rbox((u + w / 2, y + rng.uniform(-.02, .02), 1.357 + h / 2), (w, .36, h), .004, 4))
        add('g_tan', box((u + w / 2, y, 1.357 + h), (.045, .30, .0016)))
        u += w + .025
    for i in range(4):
        tote(add, ('g_slate', 'g_slate', 'g_blue', 'g_slate')[i] if left else ('g_blue', 'g_slate', 'g_slate', 'g_blue')[i], (x + .18 + .295 * i, y, 1.957), (.275, .38, .17))


def tyre(c):
    p = [(.198, -.088), (.225, -.100), (.285, -.103), (.318, -.092)]
    for z in (-.066, -.030, .030, .066):
        p += [(.334, z - .0045), (.326, z - .0040), (.326, z + .0040), (.334, z + .0045)]
    p += [(.318, .092), (.285, .103), (.225, .100), (.198, .088)]
    return rev(p, c, (0, 0, 1), 40)


def rear(add, slab):
    """Back wall: drums, extinguisher, job board, two steel cabinets."""
    for y, m in ((-3.95, 'g_slate'), (-3.28, 'g_slate')):
        r, x = .285, X1 - .42
        add(m, rev([(0, .012), (r - .02, .012), (r - .018, 0), (r, .004), (r, .282), (r + .010, .290), (r + .010, .302), (r, .310), (r, .572), (r + .010, .580), (r + .010, .592), (r, .600), (r, .876), (r - .018, .880), (r - .020, .866), (0, .866)], (x, y, 0), (0, 0, 1), 48))
        add('g_steel', cyl((x - .16, y - .08, .864), (x - .16, y - .08, .882), .032, n=20), cyl((x + .17, y + .05, .864), (x + .17, y + .05, .876), .018, n=16))
        add('g_white', place(rbox((0, 0, 0), (.003, .20, .13), .001, 4), (x - r - .001, y, .44)))
    for y, z1, w in ((1.2, 2.0, 1.1), (2.55, 1.1, .95)):            # cabinets on feet: two doors with a gap, recessed handles, louvers
        x, d = X1 - .28, .50
        add('g_slate', rbox((x, y, .05 + z1 / 2), (d, w, z1 - .02), .006))
        for s in (-1, 1):
            add('g_slate', rbox((x - d / 2 - .008, y + s * (w / 4 - .001), .05 + z1 / 2), (.018, w / 2 - .012, z1 - .06), .004, 6))
            add('g_steel', rbox((x - d / 2 - .024, y + s * .045, .05 + z1 * .55), (.014, .014, .17), .005, 6))
            add('g_dark', *[box((x - d / 2 - .0172, y + s * w / 4, .05 + z1 - .13 - .022 * k), (.002, w * .24, .008)) for k in range(4)])
        add('g_dark', *[slab(x + a - .025, x + a + .025, y + b - .025, y + b + .025, 0, .06) for a in (-.2, .2) for b in (-w / 2 + .05, w / 2 - .05)])
    y = -1.75                                                        # extinguisher on its bracket, under its sign
    add('g_red', rev([(0, 0), (.070, 0), (.076, .008), (.076, .40), (.055, .445), (.022, .465), (.022, .49), (0, .49)], (X1 - .10, y, .95), (0, 0, 1), 28), rbox((X1 - .008, y, 1.86), (.008, .20, .20), .002, 4))
    add('g_dark', rbox((X1 - .10, y, 1.46), (.04, .035, .045), .008, 6), rbox((X1 - .125, y, 1.50), (.10, .016, .014), .004, 6), pipe([(X1 - .10, y + .03, 1.45), (X1 - .11, y + .12, 1.40), (X1 - .12, y + .115, 1.15), (X1 - .12, y + .10, 1.05)], .009, 8), slab(X1 - .03, X1 - .012, y - .03, y + .03, 1.0, 1.42))
    add('g_white', rbox((X1 - .0135, y, 1.86), (.004, .035, .12), .001, 4))
    # job board and a clock
    add('g_white', slab(X1 - .022, X1 - .008, -1.05, .35, 1.62, 2.52))
    add('g_steel', slab(X1 - .030, X1 - .004, -1.075, .375, 1.595, 2.545) - slab(X1 - .1, X1, -1.05, .35, 1.62, 2.52), rbox((X1 - .05, -.35, 1.60), (.06, .50, .012), .004, 6))
    add('g_dark', *[slab(X1 - .0236, X1 - .0215, .26 - q, .26, 2.36 - .115 * i, 2.372 - .115 * i) for i, q in enumerate((.95, .62, .80, .45, .88, .55))], slab(X1 - .0236, X1 - .0215, -.98, .28, 2.425, 2.429))
    add('g_red', *[slab(X1 - .0236, X1 - .0215, -.95, -.92, 2.352 - .115 * i, 2.380 - .115 * i) for i in (0, 2, 3)])
    c = (X1 - .02, -.35, 2.92)
    add('g_white', cyl((X1, c[1], c[2]), (X1 - .030, c[1], c[2]), .150, n=48))
    add('g_dark', rev([(.150, -.034), (.166, -.034), (.166, 0), (.150, 0)], (X1, c[1], c[2]), (1, 0, 0), 48), *[place(box((0, 0, l / 2 - .012), (.002, wd, l)), (X1 - .032, c[1], c[2]), rot('x', a)) for a, l, wd in ((-52, .085, .011), (58, .122, .008))],
        *[place(box((0, 0, .128), (.002, .006, .020)), (X1 - .031, c[1], c[2]), rot('x', 30 * k)) for k in range(12)])


def services(add, slab):
    """Compressed air round the walls, a hose reel, sockets, and a switch panel by the door."""
    z = 2.98
    add('g_slate', run([(X0 + .5, Y0 + .06, z), (X1 - .06, Y0 + .06, z), (X1 - .06, 3.7, z), (X1 - .06, 3.7, 1.55)], .015, 8), rbox((X1 - .075, 3.7, 1.50), (.09, .07, .15), .010, 6))
    add('g_dark', *[rbox((x, Y0 + .035, z), (.022, .07, .05), .004, 4) for x in np.arange(X0 + .9, X1 - .3, 1.55)], *[rbox((X1 - .035, y, z), (.07, .022, .05), .004, 4) for y in np.arange(Y0 + 1.0, 3.5, 1.55)])
    for x in (-4.3, 2.95):
        add('g_slate', run([(x, Y0 + .06, z), (x, Y0 + .06, 1.55)], .011, 8))
        add('g_slate', rbox((x, Y0 + .075, 1.50), (.07, .09, .15), .010, 6))
        add('g_red', cyl((x, Y0 + .12, 1.50), (x, Y0 + .135, 1.50), .020, n=20))
    at = (5.4, Y0 + .24, 2.55)                                       # reel: a drum between two cheeks on a bracket
    add('g_dark', *[cyl((at[0] + s * .075, at[1], at[2]), (at[0] + s * .087, at[1], at[2]), .225, n=48) for s in (-1, 1)], slab(at[0] - .05, at[0] + .05, Y0, at[1], at[2] - .02, at[2] + .02), slab(at[0] - .10, at[0] + .10, Y0, Y0 + .012, at[2] - .14, at[2] + .14))
    add('g_red', *[rev([(.150 + .024 * (k % 2), -.012), (.162 + .024 * (k % 2), 0), (.150 + .024 * (k % 2), .012), (.138 + .024 * (k % 2), 0)], (at[0] - .060 + .024 * k, at[1], at[2]), (1, 0, 0), 48) for k in range(6)], pipe([(5.4, Y0 + .425, 2.52), (5.4, Y0 + .44, 2.1), (5.41, Y0 + .42, 1.72)], .011, 8))
    add('g_steel', cyl((5.41, Y0 + .42, 1.73), (5.41, Y0 + .42, 1.64), .013, n=12), cyl((at[0] - .10, at[1], at[2]), (at[0] + .10, at[1], at[2]), .028, n=20))
    for x in (-2.0, 3.35):                                           # sockets over the bench line, and light switches
        add('g_white', rbox((x, Y1 - .008, 1.52), (.15, .016, .085), .004, 6))
        add('g_dark', *[cyl((x + s * .036, Y1 - .0175, 1.52), (x + s * .036, Y1 - .015, 1.52), .017, n=20) for s in (-1, 1)])
    add('g_slate', rbox((X0 + .05, 3.05, 1.62), (.10, .26, .36), .008))
    add('g_dark', rbox((X0 + .104, 3.05, 1.62), (.010, .22, .32), .004, 6))
    add('g_red', cyl((X0 + .105, 3.05, 1.70), (X0 + .128, 3.05, 1.70), .022, n=20))
    add('g_steel', cyl((X0 + .105, 3.05, 1.60), (X0 + .120, 3.05, 1.60), .016, n=20), run([(X0 + .04, 3.05, 1.80), (X0 + .04, 3.05, H - .16)], .011, 8))


def lift():
    """Moving hoist, as {name: [(material, solid)]}; +Y side, the other is mirrored."""
    c = POST_Y
    post = ext([(-.15, -.13), (-.15, .13), (.15, .13), (.15, -.13), (.055, -.13), (.055, -.10), (.12, -.10), (.12, .10), (-.12, .10), (-.12, -.10), (-.055, -.10), (-.055, -.13)], 0, 3.05, 'xy').translate([LIFT_X, c, 0])
    foot = rbox((LIFT_X, c + .05, .012), (.52, .50, .024), .006)
    car = U(rbox((LIFT_X, c - .035, .42), (.21, .12, .72), .012), rbox((LIFT_X, c - .16, .155), (.34, .16, .11), .012))
    arms, pads = [], []
    for px in (.72, 2.28):
        a, b = V(LIFT_X + (.10 if px > LIFT_X else -.10), c - .17, .155), V(px, .745, .165)
        m = a * .45 + b * .55
        arms += [M.batch_hull([rbox(a, (.10, .10, .085), .01), rbox(m, (.075, .075, .085), .01)]), M.batch_hull([rbox(a * .6 + b * .4, (.05, .05, .055), .008), rbox(b, (.06, .06, .055), .008)]), cyl(b + [0, 0, -.03], b + [0, 0, .065], .030, n=24)]
        pads.append(cyl(b + [0, 0, .065], b + [0, 0, .100], .060, n=32))
    s = {'post': [('l_blue', post), ('l_dark', foot)], 'carriage': [('l_blue', U(car)), ('l_steel', U(arms)), ('l_rubber', U(pads))]}
    out = {}
    for k, g in s.items():
        out[k + '_r'] = g
        out[k + '_l'] = [(t, mirror(m)) for t, m in g]
    out['post_r'].append(('l_dark', rbox((LIFT_X + .19, c, 1.45), (.10, .16, .30), .012)))
    out['post_r'].append(('l_red', cyl((LIFT_X + .24, c, 1.52), (LIFT_X + .262, c, 1.52), .025, n=24)))
    return out


LM = {'l_blue': ((.070, .077, .088), .35, .36), 'l_dark': ((.026, .028, .031), .4, .5), 'l_steel': ((.30, .31, .33), .8, .42), 'l_rubber': ((.03, .03, .03), 0, .8), 'l_red': ((.6, .02, .02), 0, .4)}


def mat(name, col, rough, metal=0, emit=0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1)
        b.inputs['Emission Strength'].default_value = emit
    if name == 'g_floor':                    # subtle wear so reflections are not perfectly even
        nt = m.node_tree
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = 1.6
        n.inputs['Detail'].default_value = 6
        r = nt.nodes.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .16, .46
        nt.links.new(n.outputs[0], r.inputs['Value'])
        nt.links.new(r.outputs[0], b.inputs['Roughness'])
        c = nt.nodes.new('ShaderNodeMix')
        c.data_type = 'RGBA'
        c.inputs['A'].default_value, c.inputs['B'].default_value = (.108, .109, .110, 1), (.178, .177, .173, 1)
        nt.links.new(n.outputs[0], c.inputs['Factor'])
        nt.links.new(c.outputs['Result'], b.inputs['Base Color'])
    return m


def mesh_obj(name, pairs, mats, coll, angle=35, normals=None, keep=None):
    vs, fs, ns, mi, o = [], [], [], [], 0
    names = list(dict.fromkeys(m for m, _ in pairs))
    for k, (mt, s) in enumerate(pairs):
        v, f = arrays(s)
        n = corner_normals(v, f, angle) if normals is None else normals[k]
        if keep is not None:
            f, n = f[keep[k]], n[keep[k]]
        ns.append(n)
        vs.append(v)
        fs.append(f + o)
        mi += [names.index(mt)] * len(f)
        o += len(v)
    v, f, n = np.vstack(vs), np.vstack(fs), np.vstack(ns)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], f.tolist())
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    me.normals_split_custom_set(n.reshape(-1, 3).tolist())
    for k in names:
        me.materials.append(mats(k))
    me.polygons.foreach_set('material_index', mi)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


def build(coll):
    g = mesh_obj('garage', room(), lambda k: mat(k, GM[k][0], GM[k][1], 0, GM[k][2]), coll)
    parts = {k: mesh_obj('lift_' + k, p, lambda q: mat(q, LM[q][0], LM[q][2], LM[q][1]), coll) for k, p in lift().items()}
    return g, parts
