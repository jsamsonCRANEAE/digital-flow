"""Workshop: a two-post lift bay. Static room gets a Cycles-baked lightmap; lift parts stay separate because they move."""
import math
import bpy, bmesh
import numpy as np
from geo import *

X0, X1, Y0, Y1, H = -5.6, 8.4, -5.2, 5.2, 5.4
LIFT_X, POST_Y = 1.45, 1.66
GM = {  # name: (colour, roughness, emission strength)
    'g_floor': ((.30, .31, .32), .30, 0), 'g_wall': ((.70, .69, .66), .8, 0), 'g_dado': ((.055, .135, .165), .55, 0), 'g_ceil': ((.42, .43, .44), .9, 0),
    'g_truss': ((.16, .17, .18), .6, 0), 'g_lamp': ((1, .98, .94), .5, 11), 'g_sky': ((.70, .84, 1.0), .5, 5.5), 'g_red': ((.42, .022, .018), .35, 0), 'g_dark': ((.05, .052, .055), .5, 0),
    'g_steel': ((.42, .43, .45), .4, 0), 'g_wood': ((.36, .215, .115), .6, 0), 'g_yellow': ((.78, .50, .03), .5, 0), 'g_white': ((.80, .80, .78), .5, 0), 'g_rubber': ((.02, .02, .022), .8, 0),
    'g_box': ((.40, .28, .165), .9, 0), 'g_blue': ((.04, .13, .32), .4, 0), 'g_door': ((.56, .58, .60), .5, 0)}


def room():
    """(material, solid) pairs."""
    R = []
    add = lambda mat, *ms: R.extend((mat, m) for m in ms)
    slab = lambda x0, x1, y0, y1, z0, z1: box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
    add('g_floor', slab(X0, X1, Y0, Y1, -.1, 0))
    add('g_ceil', slab(X0, X1, Y0, Y1, H, H + .1))
    win = [slab(x, x + 1.9, Y1 - .3, Y1 + .4, 3.35, 4.65) for x in (-4.4, -1.6, 1.2, 4.0)]
    door = slab(X0 - .3, X0 + .4, -2.3, 2.3, 0, 3.6)
    for z0, z1, m in ((0, 1.25, 'g_dado'), (1.25, H, 'g_wall')):
        add(m, slab(X0 - .15, X0, Y0, Y1, z0, z1) - door, slab(X1, X1 + .15, Y0, Y1, z0, z1), slab(X0, X1, Y0 - .15, Y0, z0, z1), slab(X0, X1, Y1, Y1 + .15, z0, z1) - U(win))
    add('g_yellow', slab(X0, X1, Y0, Y0 + .012, 1.25, 1.31), slab(X0, X1, Y1 - .012, Y1, 1.25, 1.31), slab(X1 - .012, X1, Y0, Y1, 1.25, 1.31))
    for x in (-4.4, -1.6, 1.2, 4.0):
        add('g_sky', slab(x, x + 1.9, Y1 + .12, Y1 + .14, 3.35, 4.65))
        add('g_dark', *[slab(x + .95 * i - .025, x + .95 * i + .025, Y1 - .03, Y1 + .08, 3.33, 4.67) for i in range(3)], *[slab(x, x + 1.9, Y1 - .03, Y1 + .08, z - .025, z + .025) for z in (3.35, 4.0, 4.65)])
    # sectional door with a glazed row
    for i in range(6):
        z0, z1 = i * .6 + .006, (i + 1) * .6 - .006
        if i in (2, 3):
            add('g_door', *[slab(X0 - .08, X0 - .02, -2.3 + k * 1.15 - .05, -2.3 + k * 1.15 + .05, z0, z1) for k in range(5)], slab(X0 - .08, X0 - .02, -2.3, 2.3, z0, z0 + .05), slab(X0 - .08, X0 - .02, -2.3, 2.3, z1 - .05, z1))
            add('g_sky', slab(X0 - .07, X0 - .06, -2.28, 2.28, z0 + .03, z1 - .03))
        else:
            add('g_door', slab(X0 - .08, X0 - .02, -2.3, 2.3, z0, z1))
    add('g_yellow', *[slab(X0 - .01, X0 + .02, s * 2.36 - .06, s * 2.36 + .06, 0, 3.7) for s in (-1, 1)])
    # roof steel and lamps
    for x in (-3.6, -.9, 1.8, 4.5, 7.2):
        add('g_truss', slab(x - .05, x + .05, Y0, Y1, H - .13, H - .02), slab(x - .05, x + .05, Y0, Y1, H - .60, H - .52), *[pipe([(x, y, H - .1), (x, y + .5, H - .56), (x, y + 1.0, H - .1)], .018, 6, smooth=False) for y in np.arange(Y0 + .1, Y1 - .9, 1.0)])
    for x in (-2.4, .3, 3.0, 5.7):
        for y in (-2.55, 0, 2.55):
            add('g_lamp', rbox((x, y, H - .72), (1.75, .16, .03), .01))
            add('g_white', rbox((x, y, H - .690), (1.85, .24, .04), .012))
    # bay markings
    ln = lambda x0, x1, y0, y1: slab(x0, x1, y0, y1, 0, .0015)
    add('g_yellow', ln(-2.1, 5.2, -2.42, -2.32), ln(-2.1, 5.2, 2.32, 2.42), ln(-2.1, -2.0, -2.42, 2.42), ln(5.1, 5.2, -2.42, 2.42))
    # workbench along the +Y wall
    add('g_wood', slab(-1.2, 3.0, Y1 - .72, Y1 - .02, .88, .94))
    add('g_dark', *[slab(x, x + .06, Y1 - .68, Y1 - .62, 0, .88) for x in (-1.15, .85, 2.9)], slab(-1.15, 2.95, Y1 - .60, Y1 - .1, .25, .28))
    add('g_blue', *[rbox((-.75 + .62 * i, Y1 - .40, .72), (.58, .50, .26), .01) for i in range(3)])
    add('g_steel', *[rbox((-.75 + .62 * i, Y1 - .665, .76), (.30, .02, .02), .006) for i in range(3)], rbox((2.45, Y1 - .5, 1.02), (.13, .26, .10), .02), rbox((2.45, Y1 - .70, 1.05), (.16, .05, .10), .01), cyl((2.45, Y1 - .62, 1.03), (2.45, Y1 - .86, 1.03), .012), cyl((2.36, Y1 - .85, 1.03), (2.54, Y1 - .85, 1.03), .008))
    add('g_dark', slab(-1.2, 3.0, Y1 - .03, Y1 - .005, 1.40, 2.75))                      # tool board
    rng = np.random.default_rng(3)
    for i in range(30):
        x, z, L = -1.0 + (i % 15) * .265, 1.75 + .62 * (i // 15), rng.uniform(.16, .42)
        add('g_steel' if i % 3 else 'g_red', cyl((x, Y1 - .045, z + L / 2), (x, Y1 - .045, z - L / 2), .011, n=10), rbox((x, Y1 - .045, z + L / 2), (.045, .018, .055), .008, 6))
    # roll cabinets, shelves, tires, drums along the -Y wall
    for x, h in ((-3.6, 1.05), (-2.85, 1.05), (3.6, 1.45)):
        add('g_red', rbox((x, Y0 + .33, h / 2 + .08), (.70, .52, h), .012))
        add('g_dark', rbox((x, Y0 + .33, h + .10), (.72, .54, .035), .012), *[cyl((x + a, Y0 + .33 + b, .0), (x + a, Y0 + .33 + b, .10), .045, n=14) for a in (-.28, .28) for b in (-.2, .2)])
        add('g_steel', *[rbox((x, Y0 + .600, .20 + (h - .12) * k / 6), (.58, .018, .018), .006, 6) for k in range(1, 7)])
    for x in (.0, 1.35):
        add('g_steel', *[slab(x, x + 1.25, Y0 + .03, Y0 + .50, z, z + .03) for z in (.15, .75, 1.35, 1.95)], *[slab(x + a, x + a + .04, Y0 + b, Y0 + b + .04, 0, 2.2) for a in (0, 1.21) for b in (.03, .46)])
        for z in (.18, .78, 1.38, 1.98):
            u = x + .08
            while u < x + 1.05:
                w, h = rng.uniform(.16, .34), rng.uniform(.14, .42)
                if u + w < x + 1.2:
                    add(('g_box', 'g_box', 'g_white', 'g_blue', 'g_red')[rng.integers(5)], rbox((u + w / 2, Y0 + .26, z + h / 2), (w, .34, h), .008, 6))
                u += w + .04
    ty = lambda c: rev([(.20, -.10), (.30, -.10), (.335, -.07), (.335, .07), (.30, .10), (.20, .10)], c, (0, 0, 1), 40)
    add('g_rubber', *[ty((-1.35, Y0 + .48, .10 + .205 * i)) for i in range(4)], *[ty((-2.02, Y0 + .48, .10 + .205 * i)) for i in range(3)])
    for y, m in ((-3.9, 'g_blue'), (-3.25, 'g_red')):
        add(m, cyl((X1 - .45, y, 0), (X1 - .45, y, .88), .285, n=40))
        add('g_dark', *[rev([(.28, -.012), (.296, 0), (.28, .012)], (X1 - .45, y, z), (0, 0, 1), 40) for z in (.02, .30, .58, .87)])
    add('g_steel', rbox((X1 - .30, 1.2, 1.1), (.55, 1.1, 2.0), .02), rbox((X1 - .30, 2.6, .55), (.55, .9, 1.1), .02))
    add('g_red', cyl((X1 - .12, -1.4, .95), (X1 - .12, -1.4, 1.40), .075, n=24), cyl((X1 - .12, -1.4, 1.40), (X1 - .12, -1.4, 1.47), .03, n=16))
    add('g_white', slab(X1 - .02, X1 - .005, -.9, .3, 1.7, 2.6))
    add('g_dark', *[slab(X1 - .025, X1 - .019, -.8, -.8 + q, 2.45 - .12 * i, 2.47 - .12 * i) for i, q in enumerate((.95, .7, .85, .5, .9, .65))])
    reel = (5.4, Y0 + .25, 3.0)
    add('g_yellow', cyl((reel[0] - .09, reel[1], reel[2]), (reel[0] + .09, reel[1], reel[2]), .23, n=36))
    add('g_red', pipe([(5.4, Y0 + .45, 2.95), (5.4, Y0 + .47, 2.2), (5.42, Y0 + .42, 1.5), (5.38, Y0 + .45, 1.2)], .014, 8))
    return R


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


LM = {'l_blue': ((.03, .12, .30), .4, .35), 'l_dark': ((.06, .06, .065), .5, .5), 'l_steel': ((.36, .37, .39), .8, .45), 'l_rubber': ((.03, .03, .03), 0, .8), 'l_red': ((.6, .02, .02), 0, .4)}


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
        c.inputs['A'].default_value, c.inputs['B'].default_value = (.24, .25, .26, 1), (.36, .37, .38, 1)
        nt.links.new(n.outputs[0], c.inputs['Factor'])
        nt.links.new(c.outputs['Result'], b.inputs['Base Color'])
    return m


def mesh_obj(name, pairs, mats, coll, angle=35):
    vs, fs, ns, mi, o = [], [], [], [], 0
    names = list(dict.fromkeys(m for m, _ in pairs))
    for mt, s in pairs:
        v, f = arrays(s)
        ns.append(corner_normals(v, f, angle))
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
