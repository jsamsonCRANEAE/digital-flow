"""Exports from the CAD: export.py web <dir>               live tools for the browser bench, plus thumbnails, and every station
                          export.py station <dir> togi    only these stations, each into <dir>/st_<id>/
                          export.py full <dir>              the finished guitar and every tool as GLB for Unreal, with textures"""
import sys, os, glob, importlib
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from lib import *
import guitar, tools


def glb(path, obs, images):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=False, export_image_format='AUTO' if images else 'NONE', export_morph=True, export_animations=False, export_yup=True, export_extras=True)
    print(os.path.basename(path), os.path.getsize(path) // 1024, 'KB')


def thumb(o, path, az=30, el=25, roll=0, res=(240, 420), rot=(0, 0, 0)):
    s = bpy.context.scene
    for q in bpy.data.objects:
        if q.type == 'MESH': q.hide_render = q is not o and q.parent is not o
    o.location = (0, 0, 0); o.rotation_euler = [math.radians(a) for a in rot]; bpy.context.view_layer.update()
    P = np.array([o.matrix_world @ v.co for v in o.data.vertices]); mid = Vector((P.max(0) + P.min(0)) / 2)
    c = s.camera; a, b = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.location = mid + d * 3
    bpy.context.view_layer.update(); L = np.array(c.matrix_world.inverted()); Q = P @ L[:3, :3].T + L[:3, 3]; w, h = np.ptp(Q[:, 0]), np.ptp(Q[:, 1]); mx, my = (Q[:, 0].max() + Q[:, 0].min()) / 2, (Q[:, 1].max() + Q[:, 1].min()) / 2
    c.location = c.matrix_world @ Vector((mx, my, 0)); c.data.ortho_scale = max(h, w * res[1] / res[0]) * 1.06; s.render.resolution_x, s.render.resolution_y = res; s.render.filepath = path; bpy.ops.render.render(write_still=True)


CUTTING = (tools.nata, tools.kizuchi, tools.kebiki, tools.ryoba_300, tools.mawashibiki, tools.hole_cutter, tools.shooting_board)


LAST = (tools.action_gauge, tools.tampo, tools.nut_file, tools.string_winder, tools.bridge_clamp)


def last_icons(out):
    O = bpy.data.objects; thumb(O['tampo'], f'{out}/t_coat.png', 25, 18); thumb(O['nut_file'], f'{out}/t_nut.png', 25, 40, rot=(0, 62, 0)); thumb(O['string_winder'], f'{out}/t_wind.png', 60, 25); thumb(O['bridge_clamp'], f'{out}/t_glue.png', 62, 18)
    thumb(tools.allen_key(), f'{out}/t_rod.png', 70, 25, rot=(80, 0, 0)); thumb(O['action_gauge'], f'{out}/t_bone.png', 20, 15); thumb(tools.strobe_tuner(), f'{out}/t_true.png', 25, 18, res=(300, 300)); thumb(O['bridge'], f'{out}/t_seat.png', 0, 75, rot=(0, 0, 90))


def cutting_icons(out):
    O = bpy.data.objects; thumb(O['nata'], f'{out}/t_rive.png', 20, 25, rot=(0, 58, 0)); thumb(O['ryoba_300'], f'{out}/t_resaw.png', 12, 65); thumb(O['mawashibiki'], f'{out}/t_rim.png', 15, 60); thumb(O['hole_cutter'], f'{out}/t_hole.png', 25, 35); thumb(O['kebiki'], f'{out}/t_pair.png', 35, 35)


# A station is any blender/st_<id>.py with models() and icons(out, thumb)
STATIONS = sorted(os.path.basename(p)[3:-3] for p in glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/st_*.py'))


def station(i, out):
    s = importlib.import_module('st_' + i); d = f'{out}/st_{i}'; os.makedirs(d, exist_ok=True); [os.remove(p) for p in glob.glob(d + '/*')]
    for n, obs in s.models().items():
        assert n.startswith(i + '_'), f"{n}: the names of a station's models begin with {i}_"; glb(f'{d}/{n}.glb', obs, False)
    s.icons(d, thumb)


def studio():
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.use_denoising = True; s.render.film_transparent = True
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c; c.data.type = 'ORTHO'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = srgb('d8d2c4'); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    l = bpy.data.lights.new('l', 'SUN'); l.energy = 4; l.angle = .3; lo = bpy.data.objects.new('l', l); s.collection.objects.link(lo); lo.rotation_euler = (math.radians(40), math.radians(-30), 0)


if __name__ == '__main__':
    what, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); collection('Export')
    if what == 'station':
        assert sys.argv[3:] and set(sys.argv[3:]) <= set(STATIONS), f'the stations are {", ".join(STATIONS)}'; studio()
        for i in sys.argv[3:]: station(i, out)
        sys.exit()
    if what == 'web':
        k, n, b = tools.kanna(), tools._nomi(24), tools.bending_iron()
        for o in (k, n, b): glb(f'{out}/{o.name}.glb', [o], False)
        small = lambda *a: [bpy.data.objects.remove(o) for o in a]
        for f in (tools.spool_clamp, tools.fret_hammer, tools.dozuki, tools.straightedge, tools.fret_rocker, tools.levelling_beam, tools.radius_dish, tools.mould, *CUTTING, *LAST): o = f(); glb(f'{out}/{o.name}.glb', [o], False)
        was = set(bpy.data.objects); guitar.box_parts(); keep = [o for o in bpy.data.objects if o not in was and not o.name.startswith('binding')]; glb(f'{out}/box_inside.glb', keep, False)
        was = set(bpy.data.objects); guitar.neck(ends=True); new = [o for o in bpy.data.objects if o not in was]; glb(f'{out}/neck_ends.glb', [o for o in new if o.name.startswith(('neck', 'nut'))], False); glb(f'{out}/tuners.glb', [o for o in new if o.name.startswith('tuner')], False)
        was = set(bpy.data.objects); guitar.bridge(); glb(f'{out}/bridge.glb', [o for o in bpy.data.objects if o not in was and not o.name.startswith('end_pin')], False)
        studio()
        thumb(k, f'{out}/t_plane.png', 35, 45, rot=(90, 0, 0)); thumb(n, f'{out}/t_carve.png', 10, 5, rot=(180, 0, 0)); thumb(b, f'{out}/t_bend.png', 30, 20)
        O = bpy.data.objects; thumb(O['radius_dish'], f'{out}/t_dish.png', 20, 72); thumb(O['spool_clamp'], f'{out}/t_clamp.png', 25, 15); thumb(O['straightedge'], f'{out}/t_set.png', 25, 30, rot=(0, 62, 0)); thumb(O['dozuki'], f'{out}/t_saw.png', 15, 60); thumb(O['fret_hammer'], f'{out}/t_fret.png', 70, 20, rot=(-72, 0, 0)); thumb(O['levelling_beam'], f'{out}/t_level.png', 25, 30, rot=(0, -62, 0))
        cutting_icons(out); last_icons(out); thumb(tools.tuning_fork(), f'{out}/t_tap.png', 15, 60); thumb(tools.hygrometer(), f'{out}/t_air.png', 0, 85)
        guitar.brace_set('x'); bs = [o for o in bpy.data.objects if o.name.startswith('brace_x')]
        for o in bs: o.data.shape_keys.key_blocks['carved'].value = 1
        top = slab('bt', guitar.OUT, -2.9, 0, 'wood:sitka', holes=[circle(50, 60, (0, guitar.G.HOLE_Y))], mirror=True)
        for o in bs: o.parent = top; o.matrix_parent_inverse.identity()
        thumb(top, f'{out}/t_brace.png', 0, 50, rot=(0, 180, 0))
        for i in STATIONS: station(i, out)
    else:
        guitar.build(patterns=('x',)); guitar.assemble()
        for o in list(bpy.data.objects):
            if o.name.startswith(('billet', 'offcut', 'hole_plug')) or o.name == 'board': bpy.data.objects.remove(o)
        G_ = [o for o in bpy.data.objects if o.type == 'MESH']; glb(f'{out}/guitar.glb', G_, True); T = tools.build() + [o for i in STATIONS for obs in importlib.import_module('st_' + i).models().values() for o in obs]; glb(f'{out}/tools.glb', T, True)
