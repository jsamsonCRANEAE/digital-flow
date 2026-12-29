"""Export the van and lift as raw GLB, plus parts.json. bake.py writes the room, lightmap and reflections; build.sh packs them for the web."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import numpy as np
import scene, materials, garage, tools

OUT, CACHE = scene.ROOT / 'web' / 'assets', scene.ROOT / 'blender' / 'cache'


def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=True,
                              export_materials='EXPORT', export_animations=False, export_extras=False, export_apply=False, export_skins=False, export_morph=False)


sc, ctrl, parts, _, _ = scene.build(garage=False)
flat = []
for p in parts:                                # unparent so every node sits at its own origin in van space
    o = bpy.data.objects[p['id']]
    for d in list(o.animation_data.drivers if o.animation_data else []):
        o.animation_data.drivers.remove(d)
    m = o.matrix_world.copy()
    o.parent = None
    o.rotation_mode = 'QUATERNION'
    o.matrix_world = m
    o.location, o.delta_location = p['origin'], (0, 0, 0)
    o.rotation_quaternion = (1, 0, 0, 0)
    flat.append(o)
bpy.context.view_layer.update()
export(CACHE / 'van.raw.glb', flat)
c = bpy.data.collections.new('L')
sc.collection.children.link(c)
lm = lambda q: garage.mat(q, garage.LM[q][0], garage.LM[q][2], garage.LM[q][1])
export(CACHE / 'lift.raw.glb', [garage.mesh_obj('lift_' + k, g, lm, c) for k, g in garage.lift().items()])
names = set(materials.MATS)
tm = lambda q: bpy.data.materials[q] if q in names else lm(q)
objs = [garage.mesh_obj('tool_' + k, [(m, g) for g, m in t['geo']], tm, c) for k, t in tools.T.items()] + [garage.mesh_obj(k, [(m, g) for g, m in f], tm, c) for k, f in tools.FX.items()] + [garage.mesh_obj('tables', tools.tables(), tm, c)]
export(CACHE / 'tools.raw.glb', objs)
keep = ('id', 'name', 'system', 'src', 'fn', 'note', 'ex', 'en', 'hinge', 'tag', 'origin', 'size')
data = dict(units='metres; x rearward from front axle, y toward passenger side, z up', hinges=scene.HINGE, prop=[list(scene.PROP_TIP), list(scene.PROP_OPEN)], strut=[[x, 0, z] for x, z in scene.STRUT],
            materials={k: dict(c=c, m=m, r=r, **x) for k, (c, m, r, x) in materials.MATS.items()} | {k: dict(c=c, m=m, r=r) for k, (c, m, r) in garage.LM.items()},
            parts=[{k: p[k] for k in keep if p[k] not in (None, '')} for p in parts])
(OUT / 'parts.json').write_text(json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('{"id"', '\n{"id"'))
print('parts', len(parts), {s: sum(p['src'] == s for p in parts) for s in ('meas', 'pub', 'pho', 'der', 'est')})
