"""Assemble the rigged Blender scene from the cached parts."""
import json, math, pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Vector
import materials

ROOT = Path(__file__).resolve().parent.parent
MODS = ['body', 'engine', 'chassis', 'interior', 'spare']
HINGE = {  # pivot, axis, full travel (degrees) or slide vector
    'hood': dict(p=(.19, 0, 1.03), axis=1, deg=48), 'hatch': dict(p=(3.49, 0, 1.585), axis=1, deg=-84),
    'door_r': dict(p=(.42, .90, .9), axis=2, deg=52), 'door_l': dict(p=(.42, -.90, .9), axis=2, deg=-52),
    'slide_r': dict(p=(0, 0, 0), slide=(1.02, .115, 0)), 'slide_l': dict(p=(0, 0, 0), slide=(1.02, -.115, 0))}
CTRL = {'explode': (0, 1), 'hood': (0, 1), 'hatch': (0, 1), 'doors': (0, 1), 'slides': (0, 1), 'lift': (0, 1.85)}
PROP_TIP, PROP_OPEN = (Vector((-.715, .27, .785)), Vector((-.410, -.60, 1.610)))


def load():
    return [p for m in MODS for p in pickle.load(open(Path(__file__).parent / 'cache' / f'{m}.pkl', 'rb'))]


def drive(ob, path, idx, expr, names, ctrl):
    d = ob.driver_add(path, idx).driver if idx is not None else ob.driver_add(path).driver
    for n in names:
        v = d.variables.new()
        v.name = n
        v.targets[0].id = ctrl
        v.targets[0].data_path = f'["{n}"]'
    d.expression = expr


def build(garage=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    mats = materials.build()
    ctrl = bpy.data.objects.new('CONTROLS', None)
    ctrl.empty_display_type = 'CIRCLE'
    ctrl.empty_display_size = .5
    ctrl.location = (-3, 0, .01)
    sc.collection.objects.link(ctrl)
    for k, (a, b) in CTRL.items():
        ctrl[k] = 0.0
        ctrl.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b)
    van = bpy.data.objects.new('VAN', None)
    sc.collection.objects.link(van)
    drive(van, 'location', 2, 'lift', ['lift'], ctrl)
    hinges = {}
    for h, d in HINGE.items():
        e = bpy.data.objects.new('hinge_' + h, None)
        e.empty_display_size = .15
        e.parent = van
        e.location = d['p']
        sc.collection.objects.link(e)
        cn = 'hood' if h == 'hood' else 'hatch' if h == 'hatch' else 'doors' if h.startswith('door') else 'slides'
        if 'deg' in d:
            drive(e, 'rotation_euler', d['axis'], f'{cn}*{math.radians(d["deg"]):.5f}', [cn], ctrl)
        else:
            sx, sy, _ = d['slide']
            drive(e, 'location', 0, f'{cn}*{sx}', [cn], ctrl)
            drive(e, 'location', 1, f'min(1,{cn}*4)*{sy}', [cn], ctrl)
        hinges[h] = e
    parts, colls = load(), {}
    for p in parts:
        c = colls.get(p['system'])
        if not c:
            c = colls[p['system']] = bpy.data.collections.new(p['system'])
            sc.collection.children.link(c)
        vs, fs, ns, mi, o = [], [], [], [], 0
        names = list(dict.fromkeys(m[3] for m in p['meshes']))
        for v, f, n, mt in p['meshes']:
            vs.append(v), fs.append(f + o), ns.append(n.reshape(-1, 3))
            mi += [names.index(mt)] * len(f)
            o += len(v)
        v, f, n = np.vstack(vs), np.vstack(fs), np.vstack(ns)
        org = np.array(p['pivot'] if p['pivot'] else (v.min(0) + v.max(0)) / 2, float)
        p['origin'] = [round(float(q), 5) for q in org]
        p['size'] = [round(float(q), 4) for q in v.max(0) - v.min(0)]
        me = bpy.data.meshes.new(p['id'])
        me.from_pydata((v - org).tolist(), [], f.tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        me.normals_split_custom_set(n.tolist())
        for k in names:
            me.materials.append(mats[k])
        me.polygons.foreach_set('material_index', mi)
        ob = bpy.data.objects.new(p['id'], me)
        par = hinges[p['hinge']] if p['hinge'] else van
        ob.parent = par
        ob.location = Vector(org) - (Vector(HINGE[p['hinge']]['p']) if p['hinge'] else Vector())
        for k in ('name', 'system', 'src', 'fn', 'note'):
            ob['part_' + k] = p[k]
        for i, e in enumerate(p['ex']):
            if abs(e) > 1e-6:
                drive(ob, 'delta_location', i, f'explode*{e:.4f}', ['explode'], ctrl)
        if p['tag'] == 'prop':
            a, b = (PROP_TIP - Vector(org)).normalized(), (PROP_OPEN - Vector(org)).normalized()
            ax = a.cross(b).normalized()
            ob.rotation_mode = 'AXIS_ANGLE'
            ob.rotation_axis_angle = (0, *ax)
            drive(ob, 'rotation_axis_angle', 0, f'hood*{a.angle(b):.5f}', ['hood'], ctrl)
        c.objects.link(ob)
    room = lift = None
    if garage:
        import garage as g
        c = bpy.data.collections.new('Workshop')
        sc.collection.children.link(c)
        room, lift = g.build(c)
        for k, o in lift.items():
            s = 1 if k.endswith('_r') else -1
            drive(o, 'location', 1, f'min(1,explode*2.5)*{1.7 * s}', ['explode'], ctrl)
            if k.startswith('carriage'):
                drive(o, 'location', 2, 'lift', ['lift'], ctrl)
    return sc, ctrl, parts, room, lift


def cycles(sc, res=(1920, 1080), spp=96):
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_denoising, c.adaptive_threshold = spp, True, .02
    c.max_bounces, c.transparent_max_bounces, c.glossy_bounces, c.diffuse_bounces = 7, 16, 4, 4
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = .9
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .75, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .05


def camera(sc, loc, tgt, lens=35, dof=None, fstop=4):
    c = bpy.data.cameras.new('cam')
    c.lens, c.clip_start = lens, .02
    o = bpy.data.objects.new('cam', c)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if dof:
        c.dof.use_dof, c.dof.focus_distance, c.dof.aperture_fstop = True, dof, fstop
    sc.collection.objects.link(o)
    sc.camera = o
    return o


def set_controls(ctrl, **k):
    for a, b in k.items():
        ctrl[a] = float(b)
    ctrl.update_tag()
    bpy.context.view_layer.update()
