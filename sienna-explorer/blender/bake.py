"""Bake the empty workshop in Cycles: diffuse lightmap for the walls and floor, and a 360 image for reflections.
    python blender/bake.py [samples] [size of the picture] [folder to write to instead of web/assets]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from PIL import Image
import scene, garage

OUT, CACHE = scene.ROOT / 'web' / 'assets', scene.ROOT / 'blender' / 'cache'
SPP, SIZE = [int(a) for a in (*sys.argv[1:3], *('64', '2048')[len(sys.argv) - 1:])][:2]
if len(sys.argv) > 3:
    OUT = Path(sys.argv[3])
GLOW = ('g_lamp', 'g_dim', 'g_sky')
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
c = bpy.data.collections.new('W')
sc.collection.children.link(c)
gm = lambda k: garage.mat(k, garage.GM[k][0], garage.GM[k][1], 0, garage.GM[k][2])
pairs = garage.room()
glow = garage.mesh_obj('glow', [p for p in pairs if p[0] in GLOW], gm, c)
room = garage.mesh_obj('room', [p for p in pairs if p[0] not in (*GLOW, 'g_line')], gm, c)
lines = garage.mesh_obj('lines', [p for p in pairs if p[0] == 'g_line'], gm, c)      # paint on the floor. It must not shade the floor right below it, or a dark rim would show beside it
lines.visible_shadow = lines.visible_diffuse = lines.visible_glossy = False
scene.cycles(sc, (1024, 512), SPP)
bpy.context.view_layer.objects.active = room
room.select_set(True)
lines.select_set(True)
glow.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0015, area_weight=0)
bpy.ops.object.mode_set(mode='OBJECT')
# the picture is spent where people look: floor and walls get more of it, the ceiling and its steel less
SHARE = {'g_floor': 1.5, 'g_line': 2.5, 'g_wall': 1.25, 'g_ceil': .22, 'g_truss': .45, 'g_rubber': .7}
for me in (room.data, lines.data):
    uv = me.uv_layers.active.data
    share = np.array([SHARE.get(m.name.split('.')[0], 1.) for m in me.materials])[np.repeat([f.material_index for f in me.polygons], [f.loop_total for f in me.polygons])]
    q = np.empty(len(uv) * 2, 'f4')
    uv.foreach_get('uv', q)
    q = (q.reshape(-1, 2) * share[:, None]).astype('f4')               # an island is one material, so it keeps its shape
    uv.foreach_set('uv', q.ravel())
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', margin_method='FRACTION', margin=.0010, shape_method='AABB')
bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('light', SIZE, SIZE, float_buffer=True)
for m in (*room.data.materials, *lines.data.materials):
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    m.node_tree.nodes.active = n
t = time.time()
b = sc.render.bake
b.use_pass_direct = b.use_pass_indirect = b.use_pass_diffuse = b.use_pass_emit = True
b.use_pass_glossy = b.use_pass_transmission = False
b.margin = 6
bpy.ops.object.bake(type='COMBINED')


def clean(img):
    """Take the grain out of the baked picture with the same denoiser the stills use."""
    s2 = bpy.data.scenes.new('clean')
    s2.render.engine, s2.cycles.samples, s2.render.resolution_x, s2.render.resolution_y = 'CYCLES', 1, SIZE, SIZE
    s2.render.compositor_device = s2.render.compositor_denoise_device = 'CPU'
    cam_ = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    s2.collection.objects.link(cam_)
    s2.camera = cam_
    g = s2.compositing_node_group = bpy.data.node_groups.new('clean', 'CompositorNodeTree')
    g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    i, d, o = g.nodes.new('CompositorNodeImage'), g.nodes.new('CompositorNodeDenoise'), g.nodes.new('NodeGroupOutput')
    i.image = img
    g.links.new(i.outputs[0], d.inputs['Image'])
    g.links.new(d.outputs[0], o.inputs[0])
    s2.render.image_settings.file_format, s2.render.filepath = 'OPEN_EXR', str(CACHE / 'light.exr')
    bpy.ops.render.render(write_still=True, scene=s2.name)
    e = bpy.data.images.load(s2.render.filepath, check_existing=False)
    return np.array(e.pixels[:], 'f4').reshape(SIZE, SIZE, -1)[::-1, :, :3]


raw = np.array(img.pixels[:], 'f4').reshape(SIZE, SIZE, 4)[::-1, :, :3]
a = clean(img)
print('grain taken out', float(np.abs(a - raw).mean()), 'of', float(raw.mean()))
print('bake', round(time.time() - t), 's; 99.9th percentile', np.percentile(a, 99.9))
srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9)**(1 / 2.4) - .055)
a = np.clip(a / 1.5, 0, 1)                       # the viewer multiplies by 1.5 again
grain = np.random.default_rng(1).random((SIZE, SIZE, 1)) - .5      # keeps soft shadows free of steps
Image.fromarray(np.clip(srgb(a) * 255 + .5 + grain, 0, 255).astype('u1')).save(OUT / 'room.jpg', quality=92, subsampling=0)
# reflections
bpy.context.window.scene = sc
cam = scene.camera(sc, (1.4, 0, 1.35), (5, 0, 1.35))
cam.data.type = 'PANO'
cam.data.panorama_type = 'EQUIRECTANGULAR'
sc.render.image_settings.file_format = 'OPEN_EXR'
sc.render.filepath = str(CACHE / 'env.exr')
bpy.ops.render.render(write_still=True)
e = bpy.data.images.load(sc.render.filepath)
q = np.array(e.pixels[:], 'f4').reshape(512, 1024, -1)[::-1, :, :3]
print('env max', q.max(), 'mean', q.mean())
Image.fromarray((np.clip(np.log2(1 + q * 64) / np.log2(1 + 16 * 64), 0, 1) * 255 + .5).astype('u1')).save(OUT / 'env.png', optimize=True)
bpy.ops.object.select_all(action='DESELECT')
for o in (room, lines, glow):
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(CACHE / 'room.raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=True, export_materials='EXPORT', export_animations=False, export_image_format='NONE')
