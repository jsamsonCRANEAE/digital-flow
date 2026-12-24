"""Draw the Georgetown plant from data/factory/shell.json.

usage: python plant.py OUT.png [width samples ground.png]
Every wall and roof is a measured shape; nothing is added by hand. ground.png is
an optional aerial photo already turned into the plant frame.
"""
import json, math, os, sys
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = os.path.join(HERE, '..', 'data', 'factory', 'shell.json')
COLOURS = dict(assembly2=(.62, .045, .03), paint2=(.72, .36, .05), body=(.05, .2, .42), stamping=(.03, .1, .24), link=(.4, .4, .4),
               assembly1=(.55, .55, .53), paint1=(.45, .45, .43), plastics=(.1, .33, .22), powertrain=(.23, .16, .34), other=(.5, .5, .48))
PHOTO = (-760., -1330., 560., 1130.)     # u and v covered by the ground photo


def material(name, rgb, rough=.75):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    return m


def solid(poly, holes, bottom, z):
    """One closed solid: outline and holes, flat bottom, roof on the measured plane."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    rings = [poly] + holes
    flat = [p for r in rings for p in r]
    n = len(flat)
    v = [(x, y, bottom) for x, y in flat] + [(x, y, z(x, y)) for x, y in flat]
    f = []
    for a, b, c in tessellate_polygon([[Vector((x, y, 0)) for x, y in r] for r in rings]):
        (ax, ay), (bx, by), (cx, cy) = flat[a], flat[b], flat[c]
        if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0:
            b, c = c, b
        f += [(a + n, b + n, c + n), (c, b, a)]
    k = 0
    for r in rings:
        area = sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))
        ccw = area < 0
        for i in range(len(r)):
            p, q = k + i, k + (i + 1) % len(r)
            if ccw != (r is poly):
                p, q = q, p
            f.append((p, q, q + n, p + n))
        k += len(r)
    return v, f


def inside(x, y, rings):
    c = False
    for r in rings:
        for (ax, ay), (bx, by) in zip(r, r[1:] + r[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                c = not c
    return c


def mesh(name, parts, mat):
    v, f = [], []
    for pv, pf in parts:
        o = len(v)
        v += pv
        f += [tuple(i + o for i in t) for t in pf]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def build(year=2002):
    d = json.load(open(SHELL))
    zones, roof = {}, []
    for s in d['shapes']:
        if year < 2004 and s['zone'] == 'after2002':
            continue
        a, b, c = s['plane']
        z = lambda x, y, a=a, b=b, c=c: a + b * x + c * y
        x, y = s['poly'][0]
        zones.setdefault(s['zone'], []).append(solid(s['poly'], s['holes'], z(x, y) - s['above_ground'] - 1.5, z))
        roof.append((s, z))
    edges = [(min(p[0] for p in s['poly']), min(p[1] for p in s['poly']), max(p[0] for p in s['poly']), max(p[1] for p in s['poly'])) for s, _ in roof]
    boxes = []
    for x0, y0, x1, y1, h in d['units'] + [[x - .75, y - .75, x + .75, y + .75, h] for x, y, h in d['fans']]:
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        for (a, b, c, e), (s, z) in zip(edges, roof):
            if a < x < c and b < y < e and inside(x, y, [s['poly']] + s['holes']):
                t = z(x, y)
                boxes.append(solid([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], [], t - .05, lambda *_: t + h))
                break
    return d, zones, boxes


def main():
    out, width, spp = sys.argv[1], int((sys.argv + [0] * 5)[2] or 1600), int((sys.argv + [0] * 5)[3] or 48)
    photo = sys.argv[4] if len(sys.argv) > 4 else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    d, zones, boxes = build()
    for k, parts in zones.items():
        mesh(k, parts, material(k, COLOURS.get(k, (.5, .5, .5))))
    mesh('roof units', boxes, material('units', (.62, .62, .6)))
    g = d['frame']['ground_m'] - 3
    u0, v0, u1, v1 = PHOTO
    me = bpy.data.meshes.new('ground')
    me.from_pydata([(u0, v0, g), (u1, v0, g), (u1, v1, g), (u0, v1, g)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, t in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = t
    m = material('ground', (.16, .18, .12), 1)
    if photo:
        nt = m.node_tree
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.abspath(photo))
        hs = nt.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = .55, .8
        nt.links.new(t.outputs[0], hs.inputs['Color'])
        nt.links.new(hs.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    me.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new('ground', me))
    sc = bpy.context.scene
    from mathutils import Vector
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    aim, eye = Vector((5, -10, 280)), Vector((-960, -960, 1180))
    cam.location, cam.rotation_euler = eye, (aim - eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens, cam.data.clip_end = 41, 9000
    sc.camera = cam
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3.6, .02, (math.radians(52), 0, math.radians(-60))
    sc.collection.objects.link(sun)
    w = sc.world = bpy.data.worlds.new('sky')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .68, .9, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .55
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.filepath = 'CYCLES', width, int(width * .62), os.path.abspath(out)
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = spp, True, 3
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    spots = {}
    for k in zones:
        q = [s for s in d['shapes'] if s['zone'] == k]
        s = max(q, key=lambda s: s['area'])
        x = [p[0] for p in s['poly']]
        y = [p[1] for p in s['poly']]
        c = Vector(((min(x) + max(x)) / 2, (min(y) + max(y)) / 2, s['plane'][0]))
        v = world_to_camera_view(sc, cam, c)
        spots[k] = [round(v.x * width), round((1 - v.y) * r.resolution_y)]
    json.dump(spots, open(os.path.splitext(os.path.abspath(out))[0] + '.json', 'w'))
    bpy.ops.render.render(write_still=True)
    print('shapes', sum(map(len, zones.values())), 'roof boxes', len(boxes))


if __name__ == '__main__':
    main()
