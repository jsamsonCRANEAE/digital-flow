"""What should the paint shop look like in Unreal? A ray-traced answer, drawn from the transfer package alone, like preview_unreal.py for the garage.

    python preview_paint.py scene OUT                   builds the level with the editor scripts in the stand-in for Unreal, visits every station and a few moments of the ride, writes down what is near
    python preview_paint.py load OUT                    loads Import/paint*.glb into OUT/twin.blend
    python preview_paint.py draw OUT line_b 960 32      ray-traces one of these views with exactly those materials, lamps and camera
    python preview_paint.py develop OUT                 the pictures, at the brightness Unreal's automatic exposure would choose, with what the screen says

Set IMPORT=<folder> to use another package. It has no haze, steam or glow around lamps: these exist in Unreal only. It is not a picture from Unreal."""
import json
import os
import sys
import tempfile
from pathlib import Path
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import preview_unreal as V

IMPORT = Path(os.environ.get('IMPORT', V.IMPORT))
FAR, LAMPS = 7500., 4500.                                                                    # what stands farther away than this is left out, cm
RIDE = dict(ride_dip=('phosphate', .06), ride_booth=('line_b', .45), ride_oven=('oven_a', .25), ride_sand=('ed_sand', .4))      # moments in the driver's seat


def scene(out):
    sys.path[:0] = [str(V.ROOT / 'tests'), str(V.ROOT / 'unreal/SiennaTwin/Content/Python')]
    import fake_unreal as U
    sys.modules['unreal'] = U.module()
    home = Path(tempfile.mkdtemp())
    (home / 'Import').symlink_to(IMPORT.resolve())
    U.fresh(str(home) + '/')
    import twin_import, twin_look, twin_paint, twin_visit
    from PIL import ImageFont
    U.WORLD['measure'] = lambda text, px: ImageFont.truetype(V.FONT, 100).getlength(text) * px / 100
    print(twin_paint.main())
    of = {id(m): k for k, m in twin_look.BUILT.items()}
    mats, views = {}, {}

    def look(i):
        n = i._path.split('/MI_')[1]
        if n not in mats:
            a, b = of[id(i._v['parent'])]
            mats[n] = dict(name=n, look=a, kind=b, **{k: (v if isinstance(v, (int, float)) else [v.r, v.g, v.b]) for k, v in i._v.items() if k != 'parent'})
        return n

    def near(eye, ev, lens):
        rows, lamps = [], []
        for a in U.WORLD['pie']['actors']:
            if a._v.get('hidden'):
                continue
            p, q = U.world(a)
            c, w = a._v.get('static_mesh_component'), a._v.get('part', {})
            if c and c._v.get('static_mesh') and c._v.get('visible') is not False:
                sm = c._v['static_mesh']
                lo, hi = sm._v['lo'], sm._v['hi']
                if np.linalg.norm(p - eye[:3]) < FAR + max(np.abs(lo).max(), np.abs(hi).max()):
                    own = c._v.get('own', {})
                    M = [look(own.get(i) or s._v['material_interface']) for i, s in enumerate(sm._v['static_materials'])]
                    rows.append(dict(id=a._v['label'], file=sm._path.split('/')[4], mesh=sm._path.split('/')[-1], at=[*map(float, p), *map(float, q)], mats=M, data=[float(c._v['data'][i]) if 'data' in c._v else 0. for i in range(14)],
                                     face=c._v.get('affect_dynamic_indirect_lighting') is False and any(mats[m]['look'] == 'glow' for m in M)))
            if 'RectLightComponent' in w and np.linalg.norm(p - eye[:3]) < LAMPS + 900:
                v = w['RectLightComponent']._v
                lamps.append(dict(kind='Rect', at=[*map(float, p), *map(float, q)], power=v['intensity'], color=[v['light_color'].r, v['light_color'].g, v['light_color'].b], wide=v['source_width'], high=v['source_height'], mirror=v['specular_scale'] > 0))
        hud = [[*(x if isinstance(x, (str, int, float)) else [x.r, x.g, x.b, x.a] if x is not None and hasattr(x, 'r') else None for x in d)] for d in U.picture()]
        return dict(rows=rows, lamps=lamps, ev=ev, eye=eye, lens=lens, hud=hud, size=(1920, 1080))
    twin_visit.start()

    def tick(n):
        for _ in range(n):
            list(U.WORLD['clock'].values())[0](1 / 30)
    tick(6)
    g, visit = U.WORLD['pie'], twin_visit.PLAY
    look_ = visit.d['look']
    for name in [q['step'] for q in visit.d['stations']] + list(RIDE):
        if name in RIDE:
            m = next(m for m in visit.line.marks if m['name'] == RIDE[name][0])
            visit.board(m['start'] + (m['end'] - m['start']) * RIDE[name][1])
        else:
            visit.t = 22.
            visit.go([q['step'] for q in visit.d['stations']].index(name))
        visit.help, visit.text_left = False, 0.
        tick(13)                                                                             # until everything far away has had its turn
        p, q = U.world(g['eye'])
        views[name] = near([*map(float, p), *map(float, q)], [*look_['ev'], look_['bias']], 75.)
    (out / 'scene.json').write_text(json.dumps(dict(mats=mats, views=views)))
    print(len(mats), 'materials,', {k: (len(v['rows']), len(v['lamps'])) for k, v in views.items()})


def load(out):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in ('paint', 'paint_body'):
        had = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(IMPORT / (f + '.glb')), import_shading='NORMALS')
        for o in set(bpy.data.objects) - had:
            if o.type == 'MESH':
                o.data.name = f'{f}/{o.name}'
                o.data.use_fake_user = True
            bpy.data.objects.remove(o)
    for m in list(bpy.data.materials):
        m.name = 'raw ' + m.name
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'twin.blend'), compress=False)
    print(len(bpy.data.meshes), 'shapes')


if __name__ == '__main__':
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    dict(scene=scene, load=load, develop=V.develop, draw=lambda o: V.draw(o, sys.argv[3], int(sys.argv[4]), int(sys.argv[5])))[sys.argv[1]](out)
