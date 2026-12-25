"""Write the transfer package for Unreal: unreal/SiennaTwin/Import/*.glb and twin.json.

    python export_unreal.py [folder with the lab_*.raw.glb files]        (default: cache)

twin.json carries, for every part, where it goes, how big it must be, and what backs its size. The editor scripts in unreal/SiennaTwin/Content/Python place the parts from it and
then measure what Unreal really holds against it. Lengths are in Unreal's units and axes: centimetres, X to the rear, Y to the driver side, Z up, zero at the middle of the front axle on the floor."""
import json, struct, sys
from pathlib import Path
import numpy as np
import surface

ROOT = Path(__file__).resolve().parents[1]
WEB, CACHE, DATA = ROOT / 'web' / 'assets', ROOT / 'blender' / 'cache', ROOT / 'data' / 'engine'
OUT = ROOT / 'unreal' / 'SiennaTwin' / 'Import'
SRC = {'meas': 'measured on this van', 'pub': 'at least one published size', 'pho': 'placed from a photo', 'der': 'worked out from published sizes', 'est': 'estimated by eye'}


def read(path):
    b = Path(path).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def write(path, j, blob):
    t = json.dumps(j, separators=(',', ':')).encode()
    t += b' ' * (-len(t) % 4)
    Path(path).write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob)


def arr(j, blob, i):
    a = j['accessors'][i]
    v = j['bufferViews'][a['bufferView']]
    t, k = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(blob, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)


def shape(j, blob, mesh):
    """Box in Unreal's axes (cm), triangles, open edges and volume (cm3) of a mesh"""
    V, F, n = [], [], 0
    for p in mesh['primitives']:
        v = arr(j, blob, p['attributes']['POSITION']).astype('f8')
        V.append(v)
        F.append(arr(j, blob, p['indices']).reshape(-1, 3).astype('i8') + n)
        n += len(v)
    v, f = np.concatenate(V)[:, [0, 2, 1]] * 100, np.concatenate(F)                       # glTF (x, up, z) to Unreal (x, z, up): the same solid, seen in a left-handed frame
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    vol = -np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6                             # minus: the axes change hands
    _, w = np.unique(np.round(v * 1e4).astype('i8'), axis=0, return_inverse=True)
    q = w.ravel()[f]
    q = q[(q[:, 0] != q[:, 1]) & (q[:, 1] != q[:, 2]) & (q[:, 0] != q[:, 2])]
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]])
    _, m = np.unique(e.min(1) * (q.max() + 1) + e.max(1), return_counts=True)
    return [round(float(x), 5) for x in (*v.min(0), *v.max(0))], int(len(f)), int((m % 2).sum()), round(float(vol), 4)


def package(path, name, rename=None):
    """Copy a GLB: one node per mesh, both named after the part, no transforms (twin.json places the parts), so it cannot matter whether an importer bakes them in."""
    j, blob = read(path)
    out = {}
    for nd in j['nodes']:
        m = j['meshes'][nd['mesh']]
        m['name'] = nd['name']
        for k in ('translation', 'rotation', 'scale', 'matrix'):
            nd.pop(k, None)
        box, tri, open_, vol = shape(j, blob, m)
        out[nd['name']] = dict(file=name, mesh=nd['name'], box=box, tri=tri, open=open_, vol=vol, mats=[j['materials'][p['material']]['name'] for p in m['primitives']])
    write(OUT / name, j, blob)
    return out


u = lambda p, k=100: [round(p[0] * k, 5), round(-p[1] * k, 5), round(p[2] * k, 5)]        # van or bench frame (m) to Unreal (cm)
uq = lambda q: [-q[0], q[1], -q[2], q[3]]                                                 # the same turn in the left-handed frame


def qmul(a, b):
    x, y, z, w = a
    X, Y, Z, W = b
    return [w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z]


def turn(q, v):
    q = np.array(q, float) / np.linalg.norm(q)
    t = 2 * np.cross(q[:3], v)
    return np.array(v) + q[3] * t + np.cross(q[:3], t)


def join(a, b):
    """Pose b carried by pose a; a pose is x, y, z and a quaternion x, y, z, w"""
    return [*(np.array(a[:3]) + turn(a[3:], b[:3])), *qmul(a[3:], b[3:])]


def van():
    d, specs, serv = (json.loads((WEB / f).read_text()) for f in ('parts.json', 'specs.json', 'service.json'))
    geo, rows = package(CACHE / 'van.raw.glb', 'van.glb'), {}
    for r in specs['rows']:
        for i in r['ids']:
            rows.setdefault(i, []).append(dict(what=r['what'], book=r['want'], model=r['got'], unit=r.get('unit', ''), ok=r.get('ok'), source=' '.join(specs['sources'][r['src']]) if r.get('src') in specs['sources'] else ''))
    H = {}
    for k, h in d['hinges'].items():
        H[k] = dict(slide=u(h['slide'])) if 'slide' in h else dict(at=u(h['p']), axis='XYZ'[h['axis']], degrees=h['deg'] if h['axis'] == 1 else -h['deg'])
    out = []
    for p in d['parts']:
        s = serv['parts'].get(p['id'], {})
        out.append(dict(id=p['id'], name=p['name'], set='van', group=p['system'], source=SRC[p['src']], about=p.get('fn', ''), note=p.get('note', ''), at=[[*u(p['origin']), 0, 0, 0, 1]], hinge=p.get('hinge'),
                        apart=u(p['ex']), order=s.get('o'), after=s.get('needs', []), fasteners=[dict(tool=f['t'], size=f.get('s', ''), kind=f.get('k', ''), dir=u(f['d'], 1) if 'd' in f else None, at=[u(q) for q in f.get('p', [])]) for f in s.get('fx', [])],
                        sizes=rows.get(p['id'], []), **geo.pop(p['id'])))
    assert not geo, list(geo)
    return out, H, d['materials']


def engine(cache):
    lab, book = json.loads((WEB / 'lab.json').read_text()), {}
    for f in DATA.glob('*.json'):
        b = json.loads(f.read_text())
        book |= {p['id']: p for p in b.get('pieces', [])}
    A, out, geo, seen = {a['id']: a for a in lab['asm']}, [], {}, set()
    for a in A:
        geo[a] = package(cache / f'lab_{a}.raw.glb', f'engine_{a}.glb')
    for p in lab['pieces']:
        a, c = A[p['asm']], p.get('check') or {}
        at = [join(join(pl, a['lean'][k]) if p.get('lean') and a.get('lean') else pl, q) for k, pl in enumerate(a['places']) for q in p['at']]
        out.append(dict(id=p['id'], name=p['name'], set='engine', group=a['name'], source=SRC[p['src']], about=p.get('fn', ''), note=p.get('note', ''), toyota=p.get('toyota', ''), torque=p.get('torque'), **({'waits': p['waits']} if p.get('waits') else {}),
                        at=[[round(x, 5) for x in (*u(q[:3]), *uq(q[3:]))] for q in at], verdict=c.get('verdict', 'not inspected'), by_eye=c.get('eye', []), to_fix=c.get('fix', ''),
                        sizes=[dict(what=s[0], book=s[1], model=s[2], unit=s[3], ok=s[5], source=s[6]) for s in c.get('sizes', [])], **geo[p['asm']][p.get('mesh') or p['id']]))
        seen.add((p['asm'], out[-1]['mesh']))
    assert seen == {(a, m) for a in geo for m in geo[a]}, 'a shape without a piece'
    return out


def in_van(V, E):
    """What stands where in each level: rows of part number, poses and folder. In the van the finished engine takes the place of the simplified parts it covers (table 'parts' in in_van.json)"""
    d = json.loads((DATA / 'in_van.json').read_text())
    C, h, table = np.array(d['bench_crank'], float), np.radians(d['lean_deg']) / 2, d.get('parts', {})
    q = [0, np.sin(h), 0, np.cos(h)]
    pose = [*u(C - turn(q, C) + d['move']), *uq(q)]
    home = {b: k for k, L in table.items() for b in L}
    row = lambda i, p, at=None, where=None, **k: dict(part=i, at=[[round(float(x), 5) for x in a] for a in at or p['at']], group=where or p['group'], **k)      # home: the part of the van an engine piece moves with
    n = len(V)
    bench = [row(n + i, p) for i, p in enumerate(E) if not p.get('waits')]                   # a workshop part that is only on while another one is off comes with the take-apart steps
    if not table:
        return dict(EngineBench=bench, Van=[row(i, p) for i, p in enumerate(V)])
    bare = set(d.get('not_fitted', []))                       # on the bench, but not on the owner's van
    assert not {p['id'] for p in E} - bare ^ set(home), 'a bench piece without a place in the van'
    twice = {p['id'] for p in V if p['id'] not in table} & set(home)
    assert not twice, f'would stand in the van twice: {twice}'
    name = {p['id']: p['name'] for p in V}
    return dict(EngineBench=bench, Van=[row(i, p) for i, p in enumerate(V) if p['id'] not in table] + [row(n + i, p, [join(pose, a) for a in p['at']], f"Engine/{name.get(home[p['id']], p['group'])}", home=home[p['id']]) for i, p in enumerate(E) if p['id'] in home])


ROOM = surface.table('world.js', 'ROOM')
SMOOTH = [*ROOM['g_blue'][:2], .06, .22, *ROOM['g_blue'][4:]]                                                                          # sprayed steel seen with real reflections: the page's strong blotches turn it cloudy
ROOM |= {'g_floor': [0, 0, 0, 0, 0], 'l_blue': SMOOTH, 'g_blue': SMOOTH, 'l_red': ROOM['g_red']}                                              # a grain of 0 is the sealed floor; the hoist is painted like the cabinets
VIEWS = {'Whole van': ((-4.95, -2.75, 1.75), (1.1, 0, .70), {}), 'Front': ((-3.5, -1.9, 1.62), (.2, -.1, .75), {}), 'Engine bay': ((-1.30, .16, 1.72), (-.22, .02, .80), dict(hood=1, lift=0, apart=0)),
         'Driver seat': ((1.42, -.40, 1.20), (-1.0, -.28, .98), dict(hood=0, lift=0, apart=0)), 'Under the van': ((-1.0, .42, 1.62), (1.7, -.02, 2.16), dict(hood=0, lift=1, apart=0)), 'Rear': ((6.1, -1.3, 1.62), (3.2, 0, .85), dict(hood=0, lift=0, apart=0))}


def turned(a, b):
    """The shortest turn that brings direction a to direction b, as [axis, degrees], in Unreal's axes"""
    a, b = (np.array(u(v), float) / np.linalg.norm(v) / 100 for v in (a, b))
    n = np.cross(a, b)
    return [*(round(float(x), 6) for x in n / np.linalg.norm(n)), round(float(np.degrees(np.arctan2(np.linalg.norm(n), a @ b))), 4)]


LIGHT = dict(       # one table for Unreal and for the ray-traced preview. nits: brightness of the lamp or window itself, in candela per square meter; face: how bright its glass looks to the eye (less, so it is not counted twice)
    lamp=dict(nits=9100, color=(1, .98, .94), face=2500),                                 # 8,000 lumens from 1.75 x 0.16 m: a common shop lamp
    window=dict(nits=4550, color=(.70, .84, 1), face=3000),                               # half a lamp's brightness, as in the page's garage: a bright overcast sky
    ev=(6.8, 9.5), bias=0.)


def follow():
    """Parts that hang on nothing that turns but follow it: the rod that holds the hood up, and the gas struts of the hatch"""
    d = json.loads((WEB / 'parts.json').read_text())
    P = {p['id']: np.array(p['origin'], float) for p in d['parts']}
    tip, up = (np.array(x, float) - P['hood_prop'] for x in d['prop'])
    h, a, b0 = d['hinges']['hatch'], np.array([3.56, 0, 1.43]), np.array([3.695, 0, .97])            # foot and head of the struts, the same as in web/js/van.js
    t = np.radians(h['deg'])
    r = b0 - h['p']
    b1 = np.array(h['p']) + [r[0] * np.cos(t) + r[2] * np.sin(t), r[1], -r[0] * np.sin(t) + r[2] * np.cos(t)]
    return dict(hood_prop=dict(by='hood', about=u(P['hood_prop']), turn=turned(tip, up)), hatch_struts=dict(by='hatch', about=u(a), turn=turned(b0 - a, b1 - a)))


def workshop():
    """The garage and the hoist, drawn by garage.py: every wall, bench and box a solid of its own, because Unreal's Lumen lights a room best when its walls are separate. Plus where the lamps
    hang, where the daylight comes in and where to stand; the page uses the same places."""
    import bpy
    import garage
    c = bpy.data.collections.new('Workshop')
    bpy.context.scene.collection.children.link(c)
    obs, group, move = [], {}, {}
    look = lambda k: garage.mat(k, garage.GM[k][0], garage.GM[k][1], 0, garage.GM[k][2]) if k in garage.GM else garage.mat(k, garage.LM[k][0], garage.LM[k][2], garage.LM[k][1])
    for i, (m, g) in enumerate(garage.room()):
        obs.append(garage.mesh_obj(f'room_{i:03d}_{m[2:]}', [(m, g)], look, c))
        group[obs[-1].name] = 'Garage'
    for k, g in garage.lift().items():
        obs.append(garage.mesh_obj('hoist_' + k, g, look, c))
        group[obs[-1].name], move[obs[-1].name] = 'Hoist', dict(side=-1 if k.endswith('_r') else 1, up='carriage' in k)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(CACHE / 'garage.raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=False, export_materials='EXPORT', export_animations=False,
                              export_extras=False, export_apply=False, export_skins=False, export_morph=False)
    geo = package(CACHE / 'garage.raw.glb', 'garage.glb')
    M = {k: dict(c=c_, m=0, r=r, **({'glow': LIGHT['lamp' if k == 'g_lamp' else 'window']['face']} if e else {})) for k, (c_, r, e) in garage.GM.items()} | {k: dict(c=c_, m=m, r=r) for k, (c_, m, r) in garage.LM.items()}
    used = {m for g in geo.values() for m in g['mats']}
    return dict(files={'garage.glb': len(geo)}, materials={k: v for k, v in M.items() if k in used}, parts=[dict(id=k, group=group[k], **({'move': move[k]} if k in move else {}), **g) for k, g in geo.items()],
                lamps=dict(at=[u((x, y, garage.H - .74)) for x in (-2.4, .3, 3.0, 5.7) for y in (-2.55, 0, 2.55)], long=175, wide=16),
                windows=[dict(at=u((x + .95, garage.Y1 - .05, 4)), wide=190, high=130, yaw=90) for x in (-4.4, -1.6, 1.2, 4.0)] + [dict(at=u((garage.X0 + .04, 0, z)), wide=450, high=52, yaw=0) for z in (1.5, 2.1)],
                lift=175, light=LIGHT, lens=62, follow=follow(), views={k: dict(at=u(a), to=u(b), set=s) for k, (a, b, s) in VIEWS.items()})


def whole(V):
    """The van from end to end, in mm: what Toyota publishes and what the parts add up to. Width without the mirrors"""
    ends = lambda a, L: max(p['box'][3 + a] + p['at'][0][a] for p in L) - min(p['box'][a] + p['at'][0][a] for p in L)
    body = [p for p in V if not p['id'].startswith('mirror')]
    return [dict(what=n, book=b, model=round(ends(a, L) * 10, 1)) for n, b, a, L in (('length', 4930, 0, V), ('width without mirrors', 1865, 1, body), ('height', 1710, 2, V))]


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    V, H, M = van()
    M['glass']['through'] = [.77, .82, .795]                                                    # US rule FMVSS 205: at least 70 % of the light must pass a windshield and the front side windows. This tint and the 8 % that two faces mirror leave 74 %; the slight green is by eye
    E = engine(Path(sys.argv[1]) if len(sys.argv) > 1 else CACHE)
    used = {m for p in V + E for m in p['mats']}
    assert used <= set(M), used - set(M)
    files = {}
    for p in V + E:
        files.setdefault(p['file'], set()).add(p['mesh'])
    twin = dict(format=2, axes='Unreal: centimetres, X to the rear, Y to the driver side, Z up; zero at the middle of the front axle, on the floor', vehicle=dict(model='2003 Toyota Sienna, 3.0 V6 (1MZ-FE)', whole=whole(V), vin=None, odometer=None),
                files={f: len(m) for f, m in files.items()}, hinges=H, materials={k: M[k] for k in sorted(used)}, levels=in_van(V, E), garage=workshop(), surface=dict(nodes=surface.nodes(), kinds=surface.kinds(), thin=surface.table('real.js', 'THIN'), room=ROOM), parts=V + E)
    (OUT / 'twin.json').write_text(json.dumps(twin, ensure_ascii=False, separators=(',', ':')).replace('{"id"', '\n{"id"').replace('{"part"', '\n{"part"'))
    for s, L in (('van', V), ('engine', E)):
        print(f"{s}: {len(L)} parts, {sum(len(p['at']) for p in L)} placed, {sum({p['file'] + p['mesh']: p['tri'] for p in L}.values()):,} triangles, {sum(p['open'] == 0 for p in L)} closed solids, inside out: {[p['id'] for p in L if p['vol'] <= 0][:8]}")
    print('  '.join(f"{w['what']} {w['model']:.0f} mm (published {w['book']})" for w in twin['vehicle']['whole']))
    for f in sorted(OUT.iterdir()):
        print(f'{f.stat().st_size / 1e6:7.2f} MB  {f.name}')
