"""The factory hall: one bay of the building, modeled in full and lit in Cycles. The page repeats the bay down the line, so a long hall costs no more than one.

    python hall.py [samples]     writes web/assets/hall.jpg and cache/hall.raw.glb (then: pack.py hall)
    python hall.py look OUT.png  a quick picture of the bay instead"""
import math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from PIL import Image
import scene, garage
from geo import *

P, HALF, H, HW = 7.5, 13.0, 8.6, 6.6            # length of a bay, half the width of the hall, height at the ridge and at the walls
GM = {  # color, roughness, light
    'h_floor': ((.33, .335, .34), .30, 0), 'h_pit': ((.10, .105, .11), .5, 0), 'h_wall': ((.72, .73, .73), .7, 0), 'h_dado': ((.10, .16, .20), .6, 0), 'h_roof': ((.60, .61, .62), .8, 0),
    'h_steel': ((.50, .52, .54), .5, 0), 'h_dark': ((.05, .052, .055), .5, 0), 'h_yellow': ((.80, .50, .03), .5, 0), 'h_green': ((.035, .22, .10), .45, 0), 'h_white': ((.80, .80, .78), .5, 0),
    'h_red': ((.50, .025, .02), .4, 0), 'h_duct': ((.55, .56, .57), .35, 0), 'h_blue': ((.03, .12, .32), .4, 0), 'h_box': ((.05, .17, .38), .6, 0), 'h_card': ((.42, .29, .17), .9, 0),
    'h_lamp': ((1, .985, .95), .5, 26), 'h_tube': ((1, .985, .95), .5, 15), 'h_sky': ((.72, .85, 1), .5, 7)}
slab = lambda x0, x1, y0, y1, z0, z1: box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))
roof_z = lambda y: HW + (H - HW) * (1 - abs(y) / HALF)


def beam(a, b, h=.20, w=.10, t=.012, up=(0, 0, 1)):
    """I-beam from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    z = (b - a) / np.linalg.norm(b - a)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    L = float(np.linalg.norm(b - a))
    m = U(slab(-w / 2, w / 2, h / 2 - t, h / 2, 0, L), slab(-w / 2, w / 2, -h / 2, -h / 2 + t, 0, L), slab(-t / 3, t / 3, -h / 2, h / 2, 0, L))
    return place(m, tuple(a), np.column_stack([x, y, z]))


def highbay(x, y, z):
    """LED high-bay lamp: finned housing, driver box, lens and hanger."""
    body = [slab(x - .30, x + .30, y - .16, y + .16, z + .035, z + .055), *[slab(x - .28 + .04 * k, x - .272 + .04 * k, y - .15, y + .15, z + .055, z + .115) for k in range(15)], rbox((x, y, z + .15), (.26, .10, .07), .01)]
    frame = [slab(x - .32, x + .32, y + s * .17 - .012, y + s * .17 + .012, z, z + .06) for s in (-1, 1)] + [slab(x + s * .31 - .012, x + s * .31 + .012, y - .17, y + .17, z, z + .06) for s in (-1, 1)]
    hang = [cyl((x + s * .24, y, z + .11), (x + s * .24, y, roof_z(y) - .10), .005, n=6) for s in (-1, 1)]
    return body, frame, hang, slab(x - .295, x + .295, y - .155, y + .155, z + .022, z + .034)


def bay(i=0):
    """(material, solid) pairs of the bay between x = i P and (i + 1) P. The steel frame stands at its start."""
    R, X, E = [], i * P, i * P + P
    add = lambda m, *s: R.extend((m, q) for q in s)
    # floor: polished slab with sawn joints, a pit for the carrier, lines and walkways
    add('h_floor', *[slab(a + .003, b - .003, y0 + (.003 if y0 > -HALF else 0), y1 - .003, -.1, 0) for a, b in ((X, X + P / 2), (X + P / 2, E)) for y0, y1 in ((-HALF, -6.5), (-6.5, -1.45), (1.45, 6.5), (6.5, HALF))])
    add('h_dark', slab(X, E, -HALF, HALF, -.12, -.1))
    add('h_pit', slab(X, E, -1.45, 1.45, -.12, -.06))
    add('h_steel', *[slab(X, E, s * 1.43 - .02, s * 1.43 + .02, -.1, .004) for s in (-1, 1)], *[slab(X, E, s * .62 - .05, s * .62 + .05, -.08, -.012) for s in (-1, 1)])
    line = lambda m, x0, x1, y0, y1: add(m, slab(x0, x1, y0, y1, 0, .0016))
    for s in (-1, 1):
        lo, hi = lambda a: min(s * a[0], s * a[1]), lambda a: max(s * a[0], s * a[1])
        for m, a in (('h_yellow', (1.75, 1.87)), ('h_yellow', (6.1, 6.2)), ('h_yellow', (8.9, 9.0)), ('h_white', (10.55, 10.63))):
            line(m, X, E, lo(a), hi(a))
        line('h_green', X, E, lo((9.0, 10.5)), hi((9.0, 10.5)))
        add('h_yellow', *[place(slab(-.05, .05, -.28, .28, 0, .0016), (X + P * (k + .5) / 8, s * 1.63, 0), rot('z', 40 * s)) for k in range(0)])
    # walls: painted kick wall, ribbed sheet, a band of windows, wall rails
    for s in (-1, 1):
        y = s * HALF
        add('h_dado', slab(X, E, *sorted((y, y + s * .2)), 0, 1.4))
        add('h_yellow', slab(X, E, *sorted((y - s * .008, y)), 1.4, 1.48))
        ribs = [(X, 0), (X, .06)] + [q for k in range(25) for q in ((X + .3 * k + .05, .06), (X + .3 * k + .08, .025), (X + .3 * k + .22, .025), (X + .3 * k + .25, .06))] + [(E, .06), (E, 0)]
        sheet = [(x, y + s * (.10 - d)) for x, d in ribs]
        for z0, z1 in ((1.48, 4.0), (5.45, HW + .1)):
            add('h_wall', ext(sheet, z0, z1, 'xy'))
        add('h_sky', slab(X, E, *sorted((y + s * .16, y + s * .18)), 4.0, 5.45))
        add('h_dark', *[slab(X + P * k / 5 - .03, X + P * k / 5 + .03, *sorted((y - s * .02, y + s * .1)), 3.97, 5.48) for k in range(1, 5)], *[slab(X, E, *sorted((y - s * .02, y + s * .1)), z - .035, z + .035) for z in (3.98, 4.72, 5.46)])
        # column, brace foot, bumper paint
        c = s * (HALF - .28)
        add('h_steel', slab(X - .15, X + .15, c - .16, c - .143, 0, HW), slab(X - .15, X + .15, c + .143, c + .16, 0, HW), slab(X - .008, X + .008, c - .143, c + .143, 0, HW), slab(X - .26, X + .26, c - .26, c + .26, 0, .03))
        add('h_dark', *[cyl((X + a, c + b, .03), (X + a, c + b, .065), .022, n=6) for a in (-.21, .21) for b in (-.21, .21)])
        add('h_yellow', slab(X - .156, X + .156, c - s * .17 - .004, c - s * .17 + .004, .05, 1.25))
        add('h_dark', *[place(slab(-.05, .05, -.0045, .0045, -.24, .24), (X, c - s * .1745, .25 + .32 * k), rot('y', 45)) ^ slab(X - .156, X + .156, c - 1, c + 1, .05, 1.25) for k in range(4)])
    # roof: sheet, purlins, ridge skylight, a truss at the frame
    for s in (-1, 1):
        for y0, y1 in ((.9, HALF),):
            a, b = (s * y0, roof_z(y0)), (s * y1, roof_z(y1))
            add('h_roof', ext([a, b, (b[0], b[1] + .06), (a[0], a[1] + .06)], X, E, 'yz'))
        add('h_steel', *[beam((X, s * y, roof_z(y) - .09), (E, s * y, roof_z(y) - .09), .15, .07, .008) for y in (.95, 3.0, 5.1, 7.2, 9.3, 11.4)])
    add('h_sky', slab(X, E, -.9, .9, H + .02, H + .04))
    add('h_steel', *[slab(X + P * k / 5 - .02, X + P * k / 5 + .02, -.9, .9, H - .05, H + .02) for k in range(5)])
    low = HW - .55
    top = [(y, roof_z(y) - .27) for y in np.linspace(-HALF + .3, HALF - .3, 13)]
    add('h_steel', *[beam((X, *p), (X, *q), .13, .13, .010) for p, q in ((top[0], top[6]), (top[6], top[12]))], beam((X, -HALF + .3, low), (X, HALF - .3, low), .13, .13, .010))
    bot = [(y, low) for y in np.linspace(-HALF + 1.3, HALF - 1.3, 12)]
    for k, (y, z) in enumerate(bot):
        add('h_steel', *[cyl((X, y, z), (X, *top[k + d]), .030, n=8) for d in (0, 1)])
    add('h_steel', *[slab(X - .012, X + .012, y - .16, y + .16, z - .07, z + .16) for y, z in bot[1:-1:2]])
    # light: high-bays in two rows each side, and a continuous row of tubes over each edge of the line
    for x in (X + P * .25, X + P * .75):
        for y in (-9.7, -4.4, 4.4, 9.7):
            b_, f_, h_, l_ = highbay(x, y, 5.85)
            add('h_duct', *b_), add('h_white', *f_), add('h_dark', *h_), add('h_lamp', l_)
    for s in (-1, 1):
        y = s * 2.35
        add('h_steel', slab(X, E, y - .06, y + .06, 3.62, 3.66), slab(X, E, y - .06, y - .052, 3.55, 3.62), slab(X, E, y + .052, y + .06, 3.55, 3.62))
        add('h_tube', *[cyl((X + .10 + 1.25 * k, y, 3.575), (X + 1.25 + 1.25 * k, y, 3.575), .017, n=10) for k in range(6)])
        add('h_white', *[slab(X + .06 + 1.25 * k, X + .11 + 1.25 * k, y - .03, y + .03, 3.55, 3.62) for k in range(6)])
        add('h_steel', *[cyl((x, y, 3.66), (x, y, low + .06), .012, n=8) for x in (X + .02,)], slab(X, E, y - .035, y + .035, 3.80, 3.87))
    add('h_steel', slab(X - .05, X + .05, -2.6, 2.6, 3.87, 3.97))
    # services: spiral duct with outlets, sprinkler main, cable tray, air drops
    ribs = [cyl((X + P * k / 12, 7.4, 5.35), (X + P * k / 12 + .03, 7.4, 5.35), .345, n=28) for k in range(12)]
    add('h_duct', cyl((X, 7.4, 5.35), (E, 7.4, 5.35), .33, n=28), *ribs, *[cyl((X + P * k, 7.4, 5.1), (X + P * k, 7.4, 4.75), .17, .24, n=20) for k in (.3, .8)])
    add('h_dark', *[slab(X + P * k - .01, X + P * k + .01, 7.05, 7.07, 5.35, roof_z(7.4) - .1) for k in (.02, .52)], *[slab(X + P * k - .01, X + P * k + .01, 7.73, 7.75, 5.35, roof_z(7.4) - .1) for k in (.02, .52)])
    add('h_red', cyl((X, -7.4, 5.75), (E, -7.4, 5.75), .057, n=14), *[cyl((X + P * k, -7.4, 5.75), (X + P * k, -7.4, 5.50), .013, n=8) for k in (.2, .7)], *[cyl((X + P * k, -7.4, 5.74), (X + P * k + .09, -7.4, 5.74), .072, n=14) for k in (.02, .5)])
    add('h_steel', slab(X, E, -6.62, -6.2, 5.0, 5.006), slab(X, E, -6.62, -6.612, 5.0, 5.09), slab(X, E, -6.208, -6.2, 5.0, 5.09), *[slab(X + .3 * k, X + .3 * k + .03, -6.62, -6.2, 4.985, 5.0) for k in range(25)])
    add('h_dark', *[cyl((X, -6.55 + .045 * k, 5.03 + .012 * (k % 2)), (E, -6.55 + .045 * k, 5.03 + .012 * (k % 2)), .016 + .004 * (k % 3), n=8) for k in range(7)])
    add('h_blue', cyl((X, 6.0, 4.6), (E, 6.0, 4.6), .03, n=12), cyl((X + 2.2, 6.0, 4.6), (X + 2.2, 6.0, 3.2), .011, n=8), rbox((X + 2.2, 6.0, 3.12), (.07, .07, .17), .012))
    # beside the line: a flow rack with bins, a tool cabinet, a fire extinguisher at the column
    for s, x in ((-1, X + 1.0), (1, X + 3.9)):
        y0, y1 = sorted((s * 7.0, s * 8.1))
        add('h_steel', *[cyl((a, b, 0), (a, b, 1.95), .018, n=10) for a in (x, x + 1.25, x + 2.5) for b in (y0, y1)])
        for lv, z in enumerate((.45, .95, 1.45)):
            t = lambda y, z=z: z + .10 * (y - y0) / (y1 - y0) * (1 if s > 0 else -1) + (0 if s > 0 else .10)
            add('h_steel', *[cyl((a, y0, t(y0)), (a, y1, t(y1)), .014, n=8) for a in np.linspace(x, x + 2.5, 9)], *[cyl((x, b, t(b) - .02), (x + 2.5, b, t(b) - .02), .015, n=8) for b in (y0, y1)])
            for k in range(6):
                for r in range(2):
                    if (k * 7 + r * 3 + lv * 5 + (s > 0)) % 6 == 0:
                        continue
                    y = y0 + .29 + .52 * r
                    c = (x + .21 + .417 * k, y, t(y) + .115)
                    m = 'h_box' if (k + lv) % 3 else 'h_card'
                    add(m, rbox(c, (.36, .46, .20), .012) - box((c[0], c[1], c[2] + .06), (.33, .43, .16)))
    add('h_red', rbox((X + 1.0, -HALF + .35, .60), (1.1, .55, 1.0), .015))
    add('h_steel', *[rbox((X + 1.0, -HALF + .635, .20 + .15 * k), (.9, .02, .018), .005) for k in range(6)])
    add('h_red', cyl((X + .24, HALF - .50, .95), (X + .24, HALF - .50, 1.38), .075, n=18), ball((X + .24, HALF - .50, 1.38), .075))
    add('h_dark', cyl((X + .24, HALF - .50, 1.42), (X + .24, HALF - .50, 1.52), .02, n=10), rbox((X + .24, HALF - .53, 1.52), (.05, .15, .03), .008))
    add('h_white', rbox((X + .24, HALF - .28, 1.95), (.30, .012, .30), .004))
    return R


def end(x, s):
    """Gable wall at x, facing the hall from the side s, with a tall door."""
    R = []
    add = lambda m, *q: R.extend((m, w) for w in q)
    a, b = sorted((x, x + s * .15))
    door = slab(a - 1, b + 1, -2.7, 2.7, -.2, 3.9)
    gable = ext([(-HALF, 1.4), (HALF, 1.4), (HALF, HW), (0, H + .05), (-HALF, HW)], a, b, 'yz')
    add('h_wall', gable - door)
    add('h_dado', slab(a, b, -HALF, HALF, 0, 1.4) - door)
    f, g = sorted((x - s * .03, x))
    add('h_yellow', slab(f, g, -2.95, -2.7, 0, 4.15), slab(f, g, 2.7, 2.95, 0, 4.15), slab(f, g, -2.95, 2.95, 3.9, 4.15))
    add('h_steel', *[beam((x - s * .12, y, 0), (x - s * .12, y, roof_z(y) - .2), .2, .1, .01, (0, 1, 0)) for y in (-8, -4, 4, 8)])
    add('h_sky', slab(*sorted((x + s * 1.6, x + s * 1.62)), -4, 4, -.1, 4.6))
    add('h_floor', slab(*sorted((x, x + s * 1.6)), -4, 4, -.1, 0))
    return R


def build(n):
    """Bay 0 and the two gable walls carry the baked light; the bays round it only take part in lighting it."""
    c = bpy.data.collections.new('H')
    bpy.context.scene.collection.children.link(c)
    gm = lambda k: garage.mat(k, GM[k][0], GM[k][1], 0, GM[k][2])
    light = lambda p: p[0] in ('h_lamp', 'h_tube', 'h_sky')
    whole = bay(0)
    ob = {'bay': garage.mesh_obj('bay', [p for p in whole if not light(p)], gm, c), 'bay_light': garage.mesh_obj('bay_light', [p for p in whole if light(p)], gm, c)}
    for k in range(-n, n + 1):
        if k:
            for q in ('bay', 'bay_light'):
                o = bpy.data.objects.new(f'{q}{k}', ob[q].data.copy() if q == 'bay' else ob[q].data)
                o.location.x = k * P
                c.objects.link(o)
    for nm, x, s in (('end_in', (n + 1) * P, 1), ('end_out', -n * P, -1)):
        e = end(x, s)
        ob[nm] = garage.mesh_obj(nm, [p for p in e if not light(p)], gm, c)
        ob[nm + '_light'] = garage.mesh_obj(nm + '_light', [p for p in e if light(p)], gm, c)
    return ob


if __name__ == '__main__':
    OUT, CACHE = scene.ROOT / 'web' / 'assets', scene.ROOT / 'blender' / 'cache'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    look = sys.argv[1] == 'look' if len(sys.argv) > 1 else False
    ob = build(2)
    if look:
        scene.cycles(sc, (640, 360), 8, True)
        sc.render.threads_mode, sc.render.threads = 'FIXED', 2
        cam = scene.camera(sc, (14.0, -3.6, 1.75), (-10, 1.2, 2.6))
        cam.data.lens = 22
        sc.render.filepath = sys.argv[2]
        bpy.ops.render.render(write_still=True)
        sys.exit()
    N, SPP = 2048, int(sys.argv[1]) if len(sys.argv) > 1 else 96
    scene.cycles(sc, (64, 64), SPP)
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 5, 4
    baked = [ob[k] for k in ('bay', 'end_in', 'end_out')]
    for o in bpy.context.scene.objects:
        o.select_set(o in baked)
    bpy.context.view_layer.objects.active = baked[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0008, area_weight=0)
    bpy.ops.object.mode_set(mode='OBJECT')
    img = bpy.data.images.new('light', N, N, float_buffer=True)
    for m in {m for o in baked for m in o.data.materials}:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = img
        m.node_tree.nodes.active = t
    t0 = time.time()
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = b.use_pass_diffuse = b.use_pass_emit = True
    b.use_pass_glossy = b.use_pass_transmission = False
    b.margin = 4
    bpy.ops.object.bake(type='COMBINED')
    a = np.array(img.pixels[:], 'f4').reshape(N, N, 4)[::-1, :, :3]
    np.save(CACHE / 'hall_light.npy', a.astype('f2'))
    lit = a[a.max(2) > .004]
    print('bake', round(time.time() - t0), 's; median', np.median(lit), '99th', np.percentile(lit, 99))
    srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9)**(1 / 2.4) - .055)
    a = np.clip(a / 1.5, 0, 1)                                          # the viewer multiplies by 1.5 again
    Image.fromarray((srgb(a) * 255 + .5).astype('u1')).save(OUT / 'hall.jpg', quality=88, subsampling=0)
    bpy.ops.object.select_all(action='DESELECT')
    for o in ob.values():
        o.select_set(True)
    ob['end_in'].location.x = ob['end_in_light'].location.x = -3 * P    # both gables at x = 0 in the file
    ob['end_out'].location.x = ob['end_out_light'].location.x = 2 * P
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(CACHE / 'hall.raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=True, export_materials='EXPORT', export_animations=False, export_extras=False)
    print('done', sum(len(o.data.polygons) for o in ob.values()), 'triangles')
