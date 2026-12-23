"""Renders the harness scene in Blender Cycles and saves its raw light values as reference.json.

python reference.py scene.json out.json   (scene.json comes from check.cjs --scene)
"""
import json, math, sys, os, tempfile
import bpy
from mathutils import Matrix, Vector

S = json.load(open(sys.argv[1])); W, H = S['size']; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(name, kind, col, rough=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial')
    n = t.nodes.new({'matt': 'ShaderNodeBsdfDiffuse', 'metal': 'ShaderNodeBsdfPrincipled', 'lamp': 'ShaderNodeEmission'}[kind]); (n.inputs['Base Color'] if kind == 'metal' else n.inputs['Color']).default_value = (*col, 1)
    if kind == 'metal': n.inputs['Metallic'].default_value = 1; n.inputs['Roughness'].default_value = rough; n.distribution = 'GGX'
    t.links.new(n.outputs[0], o.inputs['Surface']); return m
def add(name, verts, faces, m, at=(0, 0, 0), smooth=False):
    d = bpy.data.meshes.new(name); d.from_pydata(verts, [], faces); d.materials.append(m); o = bpy.data.objects.new(name, d); o.location = at; sc.collection.objects.link(o)
    if smooth: d.polygons.foreach_set('use_smooth', [True] * len(d.polygons))
add('floor', [(-6, 0, -6), (-6, 0, 6), (6, 0, 6), (6, 0, -6)], [(0, 1, 2, 3)], mat('floor', 'matt', (.5, .5, .5)))
x, y, z = .5, .7, .5; add('box', [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)], mat('box', 'matt', (.7, .12, .08)), (-.9, .7, -.6))
n, k, v, f = 128, 96, [], []
for i in range(k + 1):
    for j in range(n): a, b = math.pi * i / k, 2 * math.pi * j / n; v.append((.5 * math.sin(a) * math.cos(b), .5 * math.cos(a), .5 * math.sin(a) * math.sin(b)))
for i in range(k):
    for j in range(n): q = (j + 1) % n; f.append((i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j))
add('ball', v, f, mat('ball', 'metal', (.9, .6, .4), .35), (.5, .5, .5), True)
h = S['lamp']['size'] / 2; g = S['lamp']['glow']; add('lamp', [(0, -h, -h), (0, -h, h), (0, h, h), (0, h, -h)], [(0, 1, 2, 3)], mat('lamp', 'lamp', g), S['lamp']['at'])
l = bpy.data.lights.new('sun', 'SUN'); l.energy = S['sun']['power']; l.color = S['sun']['color']; l.angle = math.radians(2 * S['sun']['size']); o = bpy.data.objects.new('sun', l); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(S['sun']['dir']).to_track_quat('Z', 'Y'); sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); w.use_nodes = True; b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs['Color'].default_value = (1, 1, 1, 1); b.inputs['Strength'].default_value = S['sky']; sc.world = w
c = bpy.data.cameras.new('c'); c.sensor_fit = 'VERTICAL'; c.angle = math.radians(S['cam']['fov']); o = bpy.data.objects.new('c', c); e = S['matrix']; o.matrix_world = Matrix([[e[r + 4 * q] for q in range(4)] for r in range(4)]); sc.collection.objects.link(o); sc.camera = o
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; y = sc.cycles; y.device = 'CPU'; y.samples = 1024; y.use_adaptive_sampling = False; y.use_denoising = False; y.pixel_filter_type = 'BOX'; y.sample_clamp_indirect = 0; y.max_bounces = y.diffuse_bounces = y.glossy_bounces = 5; r.film_transparent = True
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '32'; p = os.path.join(tempfile.mkdtemp(), 'ref.exr'); r.filepath = p; bpy.ops.render.render(write_still=True)
i = bpy.data.images.load(p); i.colorspace_settings.name = 'Non-Color'; px = list(i.pixels); json.dump([round(px[q], 4) for q in range(len(px)) if q % 4 != 3], open(sys.argv[2], 'w'))
