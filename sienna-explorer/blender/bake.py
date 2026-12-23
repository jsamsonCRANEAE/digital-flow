"""Bake the empty workshop in Cycles: diffuse lightmap for the walls and floor, and a 360 image for reflections."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
from PIL import Image
import scene, garage

OUT, CACHE = scene.ROOT / 'web' / 'assets', scene.ROOT / 'blender' / 'cache'
SIZE, SPP = 2048, int(sys.argv[1]) if len(sys.argv) > 1 else 96
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
c = bpy.data.collections.new('W')
sc.collection.children.link(c)
gm = lambda k: garage.mat(k, garage.GM[k][0], garage.GM[k][1], 0, garage.GM[k][2])
pairs = garage.room()
glow = garage.mesh_obj('glow', [p for p in pairs if p[0] in ('g_lamp', 'g_sky')], gm, c)
room = garage.mesh_obj('room', [p for p in pairs if p[0] not in ('g_lamp', 'g_sky')], gm, c)
scene.cycles(sc, (1024, 512), SPP)
bpy.context.view_layer.objects.active = room
room.select_set(True)
glow.select_set(False)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0015, area_weight=0)
bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('light', SIZE, SIZE, float_buffer=True)
for m in room.data.materials:
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    m.node_tree.nodes.active = n
t = time.time()
b = sc.render.bake
b.use_pass_direct = b.use_pass_indirect = b.use_pass_diffuse = b.use_pass_emit = True
b.use_pass_glossy = b.use_pass_transmission = False
b.margin = 6
bpy.ops.object.bake(type='COMBINED')
a = np.array(img.pixels[:], 'f4').reshape(SIZE, SIZE, 4)[::-1, :, :3]
print('bake', round(time.time() - t), 's; 99.9th percentile', np.percentile(a, 99.9))
srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9)**(1 / 2.4) - .055)
a = np.clip(a / 1.5, 0, 1)                       # the viewer multiplies by 1.5 again
Image.fromarray((srgb(a) * 255 + .5).astype('u1')).save(OUT / 'room.jpg', quality=90, subsampling=0)
# reflections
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
for o in (room, glow):
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(CACHE / 'room.raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=True, export_materials='EXPORT', export_animations=False, export_image_format='NONE')
