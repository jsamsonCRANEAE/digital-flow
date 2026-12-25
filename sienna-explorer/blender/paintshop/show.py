"""Pictures of the paint shop with Blender's ray tracer, for checking shapes while they are made. The pictures for people come from preview_unreal.py, which reads the Unreal scripts"""
import math
import sys
import tempfile
from pathlib import Path
import numpy as np
import bpy
from mathutils import Matrix, Vector

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import kit

BLOCK = '''
float hash(point p) { return noise("cell", p); }
shader block(point P0 = 0, normal N0 = 0, color C = 0.5, float R = 0.5, float Edge = 1, output color Col = 0, output float Rough = 0.5, output float Bump = 0)
{
    point q = (P0 - 0.005 * N0) * 100;
    float n = hash(q + 3.1);
    Col = C * (1 + 0.10 * (n - 0.5));
    Rough = clamp(R * (1 + 0.16 * (hash(q + 77.7) - 0.5)), 0.03, 1);
    float d = 1;
    for (int i = 0; i < 3; i++) if (fabs(N0[i]) < 0.5) { float f = q[i] - floor(q[i]); d = min(d, min(f, 1 - f)); }
    Bump = Edge * (smoothstep(0, 0.10, d) - 1) * 0.0006;
}
'''


def reader():
    """Blender's own reader for compiled shaders is not part of the bpy package; the one of preview_unreal.py takes its place"""
    import types
    import preview_unreal
    q = types.ModuleType('oslquery')

    class OSLQuery:
        def __init__(self, path):
            self.parameters = [preview_unreal.Param(x) for x in Path(path).read_text().split('\n') if x.startswith(('param', 'oparam'))]
    q.OSLQuery = OSLQuery
    sys.modules['oslquery'] = q


def material(m, d):
    x = bpy.data.materials.get(m)
    if x:
        return x
    x = bpy.data.materials.new(m)
    x.use_nodes = True
    N, L = x.node_tree.nodes, x.node_tree.links
    b, look = N['Principled BSDF'], kit.look_of(m)
    b.inputs['Base Color'].default_value = (*d['c'], 1)
    b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = d['m'], d['r']
    if 'coat' in d:
        b.inputs['Coat Weight'].default_value, b.inputs['Coat Roughness'].default_value = d['coat'], .06
    if look == 'glow':
        b.inputs['Emission Color'].default_value, b.inputs['Emission Strength'].default_value = (*d['c'], 1), d['glow'] / 683 * .35
    if 'alpha' in d:
        b.inputs['Alpha'].default_value = d['alpha']
    if look == 'block':
        f = Path(tempfile.gettempdir()) / 'twin_block.osl'
        f.write_text(BLOCK)
        s = N.new('ShaderNodeScript')
        s.mode, s.filepath = 'EXTERNAL', str(f)
        assert s.inputs, 'the block shader did not compile'
        g, h = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeBump')
        L.new(g.outputs['Object'], s.inputs['P0']), L.new(g.outputs['Normal'], s.inputs['N0'])
        s.inputs['C'].default_value, s.inputs['R'].default_value = (*d['c'], 1), d['r']
        L.new(s.outputs['Col'], b.inputs['Base Color']), L.new(s.outputs['Rough'], b.inputs['Roughness'])
        h.inputs['Distance'].default_value = 1.
        L.new(s.outputs['Bump'], h.inputs['Height']), L.new(h.outputs['Normal'], b.inputs['Normal'])
    return x


def mesh(name, shape, dress=None):
    """shape: {material: faces}. dress: {material in the shape: material shown}"""
    me = bpy.data.meshes.new(name)
    q = np.concatenate(list(shape.values()))
    same = np.abs(q[:, 3] - q[:, 2]).max(1) < 1e-9                                            # triangles stand as faces with a doubled corner
    size = np.where(same, 3, 4)
    keep = np.ones((len(q), 4), bool)
    keep[same, 3] = False
    v = q.reshape(-1, 3)[keep.ravel()]
    me.vertices.add(len(v)), me.loops.add(len(v)), me.polygons.add(len(q))
    me.vertices.foreach_set('co', v.astype('f4').ravel())
    me.loops.foreach_set('vertex_index', np.arange(len(v), dtype='i4'))
    me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(size)[:-1]].astype('i4'))
    me.polygons.foreach_set('material_index', np.repeat(np.arange(len(shape), dtype='i4'), [len(x) for x in shape.values()]))
    for m in shape:
        k = (dress or {}).get(m, m)
        me.materials.append(material(k, kit.MATS[k]))
    me.update(calc_edges=True)
    return me


def place(name, me, at, heading=0., pitch=0.):
    o = bpy.data.objects.new(name, me)
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ Matrix.Rotation(-math.radians(pitch), 4, 'Y')
    bpy.context.scene.collection.objects.link(o)
    return o


def start(width=960, height=540, spp=48, exposure=0.):
    reader()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.shading_system = spp, True, True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.transparent_max_bounces = 6, 3, 24
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, height, 100
    sc.view_settings.view_transform, sc.view_settings.exposure = 'AgX', exposure
    w = bpy.data.worlds.new('w')
    sc.world, w.use_nodes = w, True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .6, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .4
    return sc


def area(at, to, wide, high, watt, color=(1, .97, .92)):
    l = bpy.data.lights.new('area', 'AREA')
    l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', wide, high, watt, color
    o = bpy.data.objects.new('area', l)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(o)


def shoot(out, eye, to, lens=28):
    sc = bpy.context.scene
    c = bpy.data.cameras.new('eye')
    c.lens, c.clip_start, c.clip_end = lens, .05, 2000
    o = bpy.data.objects.new('eye', c)
    o.location = eye
    o.rotation_euler = (Vector(to) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    sc.camera, sc.render.filepath = o, str(out)
    bpy.ops.render.render(write_still=True)
