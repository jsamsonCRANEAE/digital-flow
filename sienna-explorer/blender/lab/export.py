"""Write the engine lab for the browser: every piece once as a mesh (cache/lab.raw.glb), and lab.json with where the copies sit, how they come apart and what the book says.

    python export.py [assembly ...]      all assemblies, or only these while working
    python export.py --inspected         the assemblies whose inspection left nothing to correct (what the page gets)"""
import json, sys
from pathlib import Path
import numpy as np
import labtool, kit

ROOT = Path(__file__).resolve().parents[2]
BOOK = ROOT / 'data' / 'engine'


def quat(R):
    from mathutils import Matrix
    q = Matrix(R[:3, :3].tolist()).to_quaternion()
    return [q.x, q.y, q.z, q.w]


def pose(T):
    return [round(float(x), 6) for x in T[:3, 3]] + [round(float(x), 6) for x in quat(T)]


def flat(v):
    return [round(float(x), 5) for q in v for x in q]


def book():
    out = {}
    for f in BOOK.glob('*.json'):
        d = json.loads(f.read_text())
        for p in d.get('pieces', []):
            out[f"{d['id']}/{p['id']}"] = p
    return out


def audits():
    """What the inspector measured on each finished piece (data/engine/audit). A piece whose shape changed since then is marked so."""
    out = {}
    for f in (BOOK / 'audit').glob('*.json'):
        for p in json.loads(f.read_text()).get('pieces', []):
            if p['id'] not in kit.PIECE:
                continue
            out[p['id']] = dict(verdict=p.get('verdict', 'unconfirmed') if labtool.sign(p['id']) == p.get('sign') else 'changed', eye=p.get('eye', []), fix=p.get('fix', ''),
                                sizes=[[s.get('what', ''), str(s.get('book', '')), str(s.get('measured', '')), s.get('unit', ''), s.get('class', 'eye'), s.get('ok'), s.get('src', '')] for s in p.get('sizes', [])])
    return out


# Steel that lives in oil never rusts, so pieces from inside the engine get the same oiled finish as in the van (engine.py)
WET = {'machined': 'oiled', 'steel': 'oiled', 'dark_steel': 'oiled_dark', 'iron': 'oiled_dark'}
INSIDE = {'pistons', 'crank', 'cams', 'vvt', 'oil_pump', 'heads'}
DRY = ('flex_', 'crank_sensor', 'retainer_', 'stud_', 'head_rh', 'head_lh', 'screw_plug', 'pcv_', 'rear_retainer', 'ocv', 'vvt_sensor', 'front_seal', 'bolt_')


def finish(i, m):
    p = kit.PIECE[i]
    if m == 'friction':                                                 # resin on the piston skirt, carbon brushes: dark, and nothing there can rust
        return 'black'
    if p['asm'].rsplit('_', 1)[0] not in INSIDE and p['asm'] not in INSIDE or i.startswith(DRY):
        return 'oiled_dark' if m == 'iron' and p['asm'] == 'block' else m
    return WET.get(m, m)


def main(only):
    import bpy
    sys.path.insert(0, str(ROOT / 'blender'))
    from garage import mesh_obj
    labtool.load({a for a in only} | {a.rsplit('_', 1)[0] for a in only})
    import whole
    A = [a for a in kit.ASM if not only or a in only]
    P = [p for p in kit.PIECE.values() if p['asm'] in A]
    need = list(dict.fromkeys(p['same'] or p['id'] for p in P))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = bpy.data.collections.new('lab')
    bpy.context.scene.collection.children.link(c)
    mat = lambda k: bpy.data.materials.get(k) or bpy.data.materials.new(k)
    objs = [mesh_obj(i, [(finish(i, m), g) for g, m in kit.PIECE[i]['geo']], mat, c, 38) for i in need]
    for o in objs:
        o.select_set(True)
    out = ROOT / 'blender' / 'cache' / 'lab.raw.glb'
    bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=False, export_materials='EXPORT', export_animations=False)
    B, C = book(), audits()
    pieces, lost = [], []
    for p in P:
        key = p['book'] or f"{p['asm']}/{p['id']}"
        b = B.get(key) or B.get(f"{p['asm'].rsplit('_', 1)[0]}/{p['id'].rsplit('_', 1)[0]}")
        if b is None:
            lost.append(p['id'])
        bb = np.array(labtool.ONE[p['id']].bounding_box())
        q = dict(id=p['id'], name=p['name'], asm=p['asm'], src=p['src'], fn=p['fn'], note=p['note'], at=[pose(T) for T in p['at']], out=flat(p['out']), via=[flat(v) for v in p['via']],
                 th=p['thread'] and [float(x) for x in p['thread']], mesh=p['same'], lean=1 if p['lean'] else None, size=[round(float(x) * 1000, 1) for x in bb[3:] - bb[:3]], box=[round(float(x), 5) for x in bb])
        if b:
            q['toyota'] = b.get('toyota', '')
            q['sizes'] = [[s.get('label', ''), str(s.get('value', '')), s.get('unit', ''), s.get('kind', ''), s.get('src', '')] for s in b.get('sizes', [])]
            q['about'] = b.get('about', '')
        q['check'] = C.get(p['id'])
        pieces.append({k: v for k, v in q.items() if v not in (None, '', [], [[]])})
    asms = []
    for a in A:
        s = kit.ASM[a]
        steps = [dict(p=[[i, n if len(n) < len(kit.PIECE[i]['at']) else None] for i, n in t['p']], **{k: t[k] for k in ('do', 'back', 'tool', 'torque', 'care', 'src', 'apart') if t[k]}) for t in kit.STEP[a]]
        w = next((o for o in whole.ORDER if o['asm'] == a), None)
        asms.append(dict(id=a, name=s['name'], about=s['about'], note=s['note'], unit=s['unit'], **({'lean': [pose(T) for T in s['lean']]} if s['lean'] else {}), places=[pose(T) for T in s['places']], steps=steps, **({'off': {k: w[k] for k in ('out', 'do', 'back')}} if w else {})))
    order = [o['asm'] for o in whole.ORDER if o['asm'] in A]
    (ROOT / 'web' / 'assets' / 'lab.json').write_text(json.dumps(dict(asm=asms, order=order, pieces=pieces), separators=(',', ':'), ensure_ascii=False).replace('{"id"', '\n{"id"'))
    t = sum(m.num_tri() for i in need for m, _ in kit.PIECE[i]['geo'])
    print(f'{len(asms)} assemblies, {len(pieces)} pieces, {sum(len(p["at"]) * len(kit.ASM[p["asm"]]["places"]) for p in P)} with copies, {t} triangles')
    if lost:
        print('not in the book:', ' '.join(lost))


def inspected():
    out = []
    for f in sorted((BOOK / 'audit').glob('*.json')):
        a = json.loads(f.read_text())
        bad = [p['id'] for p in a['pieces'] if p.get('verdict') == 'fix']
        print(f"{a['id']}: " + (f'waits for {len(bad)} corrections' if bad else 'ready'))
        out += [] if bad else [a['id']]
    return out


if __name__ == '__main__':
    main(inspected() if '--inspected' in sys.argv else sys.argv[1:])
