"""Assemble the rigged Blender scene from the cached parts."""
import json, math, pickle, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from mathutils import Vector
import materials
from front import DOWN, HATCH_HINGE, STRUT

ROOT = Path(__file__).resolve().parent.parent
MODS = ['body', 'gearbox', 'engine_van', 'chassis', 'bay', 'interior', 'spare']
HINGE = {  # pivot, axis, full travel (degrees) or slide vector
    'hood': dict(p=(.19, 0, 1.03), axis=1, deg=48), 'hatch': dict(p=HATCH_HINGE, axis=1, deg=-84),
    'door_r': dict(p=(.42, .90, .9), axis=2, deg=52), 'door_l': dict(p=(.42, -.90, .9), axis=2, deg=-52),
    'slide_r': dict(p=(0, 0, 0), slide=(1.02, .115, 0)), 'slide_l': dict(p=(0, 0, 0), slide=(1.02, -.115, 0))}
CTRL = {'explode': (0, 1), 'hood': (0, 1), 'hatch': (0, 1), 'doors': (0, 1), 'slides': (0, 1), 'lift': (0, 1.85)}
PROP_TIP, PROP_OPEN = Vector((-.715, -.220, .806 - DOWN)), Vector((-.467, .470, 1.500))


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


def cycles(sc, res=(1920, 1080), spp=96, film=False):
    """Render settings. Stills get the full budget. film=True trims what a moving frame does not need, because every frame has to
    fit in well under half a minute on four CPU threads."""
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling = spp, True, True
    c.adaptive_threshold, c.adaptive_min_samples = (.05, max(4, spp // 2)) if film else (.012, max(8, spp // 3))
    c.denoiser, c.denoising_input_passes, c.denoising_prefilter, c.denoising_quality = 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL', 'ACCURATE', 'BALANCED' if film else 'HIGH'
    c.max_bounces, c.glossy_bounces, c.diffuse_bounces, c.transmission_bounces, c.transparent_max_bounces = (4, 3, 2, 3, 10) if film else (8, 5, 4, 6, 20)
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect, c.sample_clamp_direct = (3, 24) if film else (6, 60)
    c.blur_glossy = .6
    c.light_sampling_threshold = .03
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - High Contrast'
    sc.view_settings.exposure = .9
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .75, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .05


def kelvin(k):
    """Linear RGB of a black body, scaled to a peak of 1 (Tanner Helland's fit)."""
    t = k / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -.1332
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * (t - 60) ** -.0755
    b = 255 if t >= 66 else 0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04
    c = np.clip(np.array([r, g, b]) / 255, 0, 1) ** 2.2
    return tuple(float(q) for q in c / c.max())


def softbox(sc, name, loc, tgt, size, watts, k=5200, spread=130):
    """Rectangular area light that reflects as a panel but never shows in frame itself."""
    l = bpy.data.lights.new(name, 'AREA')
    l.shape, l.size, l.size_y = 'RECTANGLE', *size
    l.energy, l.color, l.spread = watts, kelvin(k), math.radians(spread)
    o = bpy.data.objects.new(name, l)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False
    sc.collection.objects.link(o)
    return o


def photo(sc, lamps=.34, sky=.9, key=300, rim=200, fill=20, work=0, work_at=(-1.55, -1.0, 2.05), work_to=(-.25, .05, .8), exposure=.30, side=-1):
    """Light the workshop like a photograph. The ceiling strips and windows stay as the visible sources, turned down to leave room for
    a large key from the open front corner, a cool rim from the back and, for close work, a small hard work light.
    side picks which front corner the key stands in: -1 the driver's, 1 the passenger's."""
    for n, e in (('g_lamp', 11 * lamps), ('g_sky', 5.5 * sky)):
        m = bpy.data.materials.get(n)
        if m:
            b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED')
            b.inputs['Emission Strength'].default_value = e
            b.inputs['Emission Color'].default_value = (*(kelvin(5400) if n == 'g_lamp' else kelvin(8500)), 1)
    if key:
        softbox(sc, 'key', (-3.6, 4.1 * side, 3.5), (.4, 0, .7), (2.6, 1.5), key, 5600)
    if rim:
        softbox(sc, 'rim', (6.2, -3.7 * side, 3.6), (1.4, .2, 1.0), (.7, 3.0), rim, 7600)
    if fill:
        softbox(sc, 'fill', (-4.6, -3.4 * side, 2.2), (.4, .3, .9), (2.4, 2.4), fill, 6500, 180)
    if work:
        softbox(sc, 'work', work_at, work_to, (.34, .20), work, 4700, 150)
    sc.view_settings.exposure = exposure


def skip(sc, lamp, *names):
    """Light linking: this lamp does not reach the named objects. Used where a rim light behind the van would burn out the bare floor."""
    c = bpy.data.collections.new(lamp + '_skip')
    for n in names:
        if o := bpy.data.objects.get(n):
            c.objects.link(o)
    for x in c.collection_objects:
        x.light_linking.link_state = 'EXCLUDE'
    bpy.data.objects[lamp].light_linking.receiver_collection = c


def rake(sc, at, side=46, front=24, top=13, fill=7, room=.75, exposure=.15):
    """Light for a casting on a stand at `at`: two tall strips that skim its left face and its front from the sides, so ribs, fillets and
    bosses throw shadows, a small top light, and just enough from the camera's side to read the dark parts. The shop itself stays dimmer."""
    photo(sc, lamps=.34 * room, sky=.9, key=0, rim=0, fill=fill, exposure=exposure, side=1)
    at = Vector(at)
    softbox(sc, 'strip_side', at + Vector((-.75, -2.10, .75)), at + Vector((-.25, .05, .02)), (.42, 1.7), side, 5200, 110)
    softbox(sc, 'strip_front', at + Vector((1.75, 1.35, .70)), at + Vector((-.10, .30, .02)), (.42, 1.6), front, 6300, 110)
    softbox(sc, 'top', at + Vector((-.55, .55, 1.75)), at, (.9, .6), top, 5600, 120)
    softbox(sc, 'back', at + Vector((2.6, -2.6, 2.2)), at + Vector((1.2, -.5, 0)), (2.4, 1.6), 150, 6800, 150)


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
