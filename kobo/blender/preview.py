"""Quick Cycles check renders. usage: preview.py guitar|inside|tools out.png [samples]"""
import sys, math
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from lib import *


def studio(target, dist, az, el, lens=60, res=(1200, 900), samples=32, out='x.png', bg='3a3f48'):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = res
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = srgb(bg); w.node_tree.nodes['Background'].inputs[1].default_value = .5
    for loc, e, sz in (((1.2, -1, 1.6), 60, 1.2), ((-1.6, .4, 1.2), 25, 1.6), ((0, 1.8, 1.4), 30, .8)):
        l = bpy.data.lights.new('a', 'AREA'); l.energy, l.size = e, sz
        o = bpy.data.objects.new('a', l); s.collection.objects.link(o); o.location = Vector(target) + Vector(loc)
        o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c
    a, b = math.radians(az), math.radians(el)
    c.location = Vector(target) + dist * Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    c.rotation_euler = (Vector(target) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    s.render.filepath = out; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    what, out = sys.argv[1:3]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if what == 'tools':
        import tools
        obs = tools.build()
        x = y = row = 0
        for o in obs:                                   # contact sheet, 300 mm grid
            d = o.dimensions
            bb = [Vector(c) for c in o.bound_box]
            c = sum(bb, Vector()) / 8
            if d.z > max(d.x, d.y) * 1.3: o.rotation_euler.x = math.radians(-90); c = Vector((c.x, c.z, 0))
            w = max(d.x, .12) + .05
            if x + w > 2.6: x = 0; y -= row + .05; row = 0
            o.location = Vector((x + w / 2, y, .05)) - Vector((c.x, c.y, 0)); x += w; row = max(row, .3)
        studio((1.3, y / 2, 0), 5.2, 0, 62, 62, (1800, 1300), 24, out); sys.exit()
    import guitar
    guitar.build()
    hide = lambda *k: [setattr(o, 'hide_render', True) for o in bpy.data.objects if o.name.startswith(k)]
    guitar.assemble()
    hide('billet', 'board', 'offcut', 'hole_plug', 'brace_ladder', 'brace_fan')
    if what == 'guitar':
        studio((0, -.06, 0), 2.1, 24, 52, 62, (1100, 1300), 40, out)
    elif what == 'head':
        studio((0, .43, 0), .6, 20, 45, 60, (900, 700), 40, out)
    elif what == 'inside':
        hide('top', 'rosette', 'neck', 'fret', 'nut', 'string', 'tuner', 'bridge', 'saddle', 'pin', 'truss', 'binding_top')
        [setattr(o, 'hide_render', False) for o in bpy.data.objects if o.name == 'bridge_plate']
        studio((0, -.25, -.03), 1.1, 30, 50, 55, (1000, 900), 40, out)
