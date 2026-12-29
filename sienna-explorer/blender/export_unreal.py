"""Write the transfer package for Unreal: unreal/SiennaTwin/Import/*.glb and twin.json.

    python export_unreal.py [folder with the lab_*.raw.glb files]        (default: cache)

twin.json carries, for every part, where it goes, how big it must be, and what backs its size. The editor scripts in unreal/SiennaTwin/Content/Python place the parts from it and
then measure what Unreal really holds against it. Lengths are in Unreal's units and axes: centimetres, X to the rear, Y to the driver side, Z up, zero at the middle of the front axle on the floor."""
import json, re, struct, sys
from collections import Counter
from pathlib import Path
import numpy as np
import sounds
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


def package(path, name, rename=None, drop=()):
    """Copy a GLB: one node per mesh, both named after the part, no transforms (twin.json places the parts), so it cannot matter whether an importer bakes them in.
    drop: (part, material) to leave out"""
    j, blob = read(path)
    out = {}
    for nd in j['nodes']:
        m = j['meshes'][nd['mesh']]
        m['primitives'] = [p for p in m['primitives'] if (nd['name'], j['materials'][p['material']]['name']) not in drop]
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
    d, specs, serv, num = (json.loads((WEB / f).read_text()) for f in ('parts.json', 'specs.json', 'service.json', 'numbers.json'))
    geo, rows = package(CACHE / 'van.raw.glb', 'van.glb', drop=[HOSE]), {}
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
                        apart=u(p['ex']), order=s.get('o'), after=s.get('needs', []), fasteners=[dict(tool=f['t'], size=f.get('s', ''), kind=f.get('k', ''), dir=u(f['d'], 1) if 'd' in f else None, at=[u(q) for q in f.get('p', [])], **({'tq': f['tq']} if f.get('tq') else {})) for f in s.get('fx', [])],
                        numbers=[' '.join(x for x in (n.get('now') or n['num'], f"({n['spec']})" if n.get('spec') else '') if x) for n in num['parts'].get(p['id'], []) if n.get('now') or n.get('num')], sizes=rows.get(p['id'], []), **geo.pop(p['id'])))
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
    rows = [row(n + i, p, [join(pose, a) for a in p['at']], f"Engine/{name.get(home[p['id']], p['group'])}", home=home[p['id']]) for i, p in enumerate(E) if p['id'] in home]
    share(V, V + E, rows)
    return dict(EngineBench=bench, Van=[row(i, p) for i, p in enumerate(V) if p['id'] not in table] + rows)


def middle(p, a):
    b = np.array(p['box'])
    return np.array(a[:3]) + turn(a[3:], (b[:3] + b[3:]) / 2)


def share(V, parts, rows):
    """One row holds all six coils, or the bolts of both valve covers. Each single piece belongs to the cylinder or bank it stands at, so that one coil can come off alone"""
    P = {p['id']: p for p in V}
    kin = lambda k: [q for q in P if re.fullmatch(re.escape(m[1]) + r'_(r|f|\d)', q)] if (m := re.fullmatch(r'(.+)_(r|f|\d)', k)) else [k]

    def far(k, c):
        o, b = np.array(P[k]['at'][0][:3]), np.array(P[k]['box'])
        return round(float(np.linalg.norm(np.maximum(0, np.maximum(b[:3] + o - c, c - b[3:] - o)))), 1), float(np.linalg.norm((b[:3] + b[3:]) / 2 + o - c))
    for r in rows:
        L = kin(r['home']) if len(r['at']) > 1 else [r['home']]
        if len(L) > 1:
            r['homes'] = [min(L, key=lambda k: far(k, middle(parts[r['part']], a))) for a in r['at']]
            assert len(set(Counter(r['homes']).values())) == 1, (parts[r['part']]['id'], Counter(r['homes']))      # cylinders and banks are alike


ROOM = surface.table('world.js', 'ROOM')
SMOOTH = [*ROOM['g_blue'][:2], .06, .22, *ROOM['g_blue'][4:]]                                                                          # sprayed steel seen with real reflections: the page's strong blotches turn it cloudy
ROOM |= {'g_floor': [0, 0, 0, 0, 0], 'g_line': [0, 0, 0, 0, 0], 'l_blue': SMOOTH, 'g_blue': SMOOTH, 'l_red': ROOM['g_red']}                                              # a grain of 0 is the sealed floor; the hoist is painted like the cabinets
VIEWS = {'Whole van': ((-4.95, -2.75, 1.75), (1.1, 0, .70), {}), 'Front': ((-3.5, -1.9, 1.62), (.2, -.1, .75), {}), 'Engine bay': ((-1.30, .16, 1.72), (-.22, .02, .80), dict(hood=1, lift=0, apart=0)),
         'Driver seat': ((1.42, -.40, 1.20), (-1.0, -.28, .98), dict(hood=0, lift=0, apart=0)), 'Under the van': ((-1.0, .42, 1.62), (1.7, -.02, 2.16), dict(hood=0, lift=1, apart=0)), 'Rear': ((6.1, -1.3, 1.62), (3.2, 0, .85), dict(hood=0, lift=0, apart=0))}


def turned(a, b):
    """The shortest turn that brings direction a to direction b, as [axis, degrees], in Unreal's axes"""
    a, b = (np.array(u(v), float) / np.linalg.norm(v) / 100 for v in (a, b))
    n = np.cross(a, b)
    return [*(round(float(x), 6) for x in n / np.linalg.norm(n)), round(float(np.degrees(np.arctan2(np.linalg.norm(n), a @ b))), 4)]


LIGHT = dict(       # one table for Unreal and for the ray-traced preview. nits: brightness of the lamp or window itself, in candela per square meter; face: how bright its glass looks to the eye (less, so it is not counted twice)
    lamp=dict(nits=12500, color=(1, .965, .91), face=3000),                               # 12,000 lumens from 2.34 x 0.13 m: two long shop tubes in one housing. Those toward the walls give a third of it
    window=dict(nits=1500, color=(.58, .75, 1), face=1500),                               # a late, overcast afternoon, as in the page's garage
    ev=(7.4, 9.5), bias=0.)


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


def mat_q(R):
    """The quaternion of a turn given by its axes"""
    w = np.linalg.eigh(np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0],
                                 [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]))
    return [round(float(x), 7) for x in w[1][:, np.argmax(w[0])]]


def aimed(d, along):
    """Axes of a lamp, in the van's frame: x where it shines, z along its length"""
    x = np.array(d, float) / np.linalg.norm(d)
    z = np.array(along, float) - np.dot(along, x) * x
    z /= np.linalg.norm(z)
    return np.stack([x, np.cross(z, x), z], 1)


def strips():
    """Two kinds of light every good bay has besides its ceiling lamps: a bar hooked under the open hood and LED strips on the posts of the hoist, front and back, shining at the van and under it.
    [(name, middle, axes, length, width, lumens)], in the van's frame and meters; the bar is given with the hood closed and moves with it"""
    h = json.loads((WEB / 'parts.json').read_text())['hinges']['hood']
    a, p, bar = np.radians(h['deg']), np.array(h['p'], float), np.array([-.40, 0, .812])
    up = lambda v, s: np.array([v[0] * np.cos(a) + s * v[2] * np.sin(a), v[1], -s * v[0] * np.sin(a) + v[2] * np.cos(a)])               # with the hood, and back
    down = up(np.array([-.32, 0, .70]) - (up(bar - p, 1) + p), -1)                                                                         # open, it shines at the middle of the engine
    return [('hood_light', bar, aimed(down, (0, 1, 0)), 1.20, .034, 1100)] + [
        (f'strip_{i + 1}', np.array([1.45 + e * .158, s * 1.528, 1.25]), aimed((e * .8, -s, 0), (0, 0, 1)), 1.10, .05, 2500) for i, (s, e) in enumerate(((1, -1), (1, 1), (-1, -1), (-1, 1)))]


def workshop():
    """The garage and the hoist, drawn by garage.py: every wall, bench and box a solid of its own, because Unreal's Lumen lights a room best when its walls are separate. Plus where the lamps
    hang, where the daylight comes in and where to stand; the page uses the same places."""
    import bpy
    import garage
    from geo import box, place, rbox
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
    bars = strips()
    bench = dict(id='bench_light', at=[*u((.9, garage.Y1 - .15, 2.812)), *uq(mat_q(aimed((0, .25, -1), (1, 0, 0))))], long=396., wide=3.5, lumens=1800)                    # its housing is drawn by garage.py
    for k, at, R, long, wide, _ in bars:
        body = place(rbox((-.016, 0, 0), (.032, wide + .012, long + .04), .006), at, R) - place(box((.002, 0, 0), (.012, wide, long)), at, R)
        obs.append(garage.mesh_obj(k, [('l_dark', body), ('g_lamp', place(box((-.005, 0, 0), (.003, wide, long)), at, R))], look, c))
        group[k] = 'Garage'
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(CACHE / 'garage.raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_normals=True, export_texcoords=False, export_materials='EXPORT', export_animations=False,
                              export_extras=False, export_apply=False, export_skins=False, export_morph=False)
    geo = package(CACHE / 'garage.raw.glb', 'garage.glb')
    M = {k: dict(c=c_, m=0, r=r, **({'glow': LIGHT['lamp' if k in ('g_lamp', 'g_dim') else 'window']['face']} if e else {})) for k, (c_, r, e) in garage.GM.items()} | {k: dict(c=c_, m=m, r=r) for k, (c_, m, r) in garage.LM.items()}
    used = {m for g in geo.values() for m in g['mats']}
    return dict(files={'garage.glb': len(geo)}, materials={k: v for k, v in M.items() if k in used}, parts=[dict(id=k, group=group[k], **({'move': move[k]} if k in move else {}), **g) for k, g in geo.items()],
                lamps=dict(at=[u((x, y, garage.H - .74)) for x in garage.LAMP_X for y in garage.LAMP_Y], level=[1. if x in garage.LAMP_X[1:3] else round(garage.GM['g_dim'][2] / garage.GM['g_lamp'][2], 3) for x in garage.LAMP_X for y in garage.LAMP_Y],
                           long=garage.LAMP[0] * 100, wide=garage.LAMP[1] * 100),
                windows=[dict(at=u((x + .95, garage.Y1 - .05, 4)), wide=190, high=130, yaw=90) for x in garage.WIN_X] + [dict(at=u((garage.X0 + .04, 0, z)), wide=450, high=52, yaw=0) for z in (1.5, 2.1)],
                strips=[dict(id=k, at=[*u(at + R[:, 0] * .004), *uq(mat_q(R))], long=long * 100, wide=wide * 100, lumens=lm, **({'on': 'hood'} if k == 'hood_light' else {})) for k, at, R, long, wide, lm in bars] + [bench],
                lift=175, light=LIGHT, lens=62, follow=follow(), views={k: dict(at=u(a), to=u(b), set=s) for k, (a, b, s) in VIEWS.items()})


def script(file):
    return (ROOT / 'web' / 'js' / file).read_text()


def numbers(text):
    """A list as JavaScript writes it, .5 and all"""
    return json.loads(re.sub(r'(?<![\d.])\.(?=\d)', '0.', text))


def flat(x0, x1, y0, y1):
    """A rectangle on the floor, from the page's meters to Unreal's axes"""
    return [round(v * 100, 3) for v in (x0, x1, -y1, -y0)]


def fluids():
    """What has to be drained: which cart, what it says"""
    t = re.search(r'const FLUID = \{(.*?)\n\};', script('shop.js'), re.S)[1]
    return {k: [json.loads('"' + x + '"') for x in re.findall(r"'([^']*)'", v)] for k, v in re.findall(r"(\w+): \[(.*?)\]", t)}


def walk():
    """Where a person can stand and how fast they go, as on the page (web/js/move.js)"""
    s = script('move.js')
    x0, x1, y0, y1 = numbers(re.search(r'const ROOM = (\[.*?\]);', s)[1])
    return dict(eye=162, wide=28, solid=[flat(*r) for r in numbers(re.search(r'const SOLID = (\[\[.*?\]\]);', s)[1])], room=flat(x0, x1, y0, y1), posts=[[145, 166], [145, -166]], post=16, van=flat(-.98, 3.98, -.93, .93),
                under=flat(-1.2, 4.2, -1.05, 1.05), belly=15, slow=175, fast=320, duck=85, start=[-330, 175], face=[20, 0, 90])


BOLT = re.compile(r'bolt|nut|screw|stud|clamp|clip|plug|union|jet', re.I)


def label(p, row, i):
    """What the actor is called in the level"""
    return p['id'] if len(row['at']) == 1 else f"{p['id']}.{i + 1}"


FEEL = [*(f'plug_{i}' for i in range(1, 7)), 'bypass_hose', 'fuses', 'piston_5']                      # no eye reaches these when their turn comes: found by tests/reach.py, which also checks this list


def shop(V, parts, rows, M):
    """The mechanic simulator: tools on the wall, jobs, what holds each part and how it comes off, and which modelled bolt belongs to which place where a tool goes. The page's own table, in Unreal's axes."""
    s = json.loads((WEB / 'service.json').read_text())
    geo = package(CACHE / 'tools.raw.glb', 'tools.glb')

    def rest(t):                                                                                   # degrees about X, then Y, then Z
        q = [0, 0, 0, 1]
        for k, a in enumerate(t['rot']):
            h = np.radians(a) / 2
            q = qmul([*(np.sin(h) * (np.arange(3) == k)), np.cos(h)], q)
        return [round(float(x), 6) for x in (*u(t['home']), *uq(q))]
    way = lambda v: [round(float(x), 5) for x in np.array(u(v, 1), float)]
    P = {}
    for k, v in s['parts'].items():
        d = np.array(v['d'], float)
        P[k] = dict(d=way(d / np.linalg.norm(d)), **({'r': round(v['r'] * 100, 3)} if v.get('r') else {}), **({'first': u(v['first'])} if v.get('first') else {}), **({'hang': u(v['hang'])} if v.get('hang') else {}),
                    **{q: v[q] for q in ('rides', 'self', 'own', 'open', 'bench', 'prep', 'tq', 'note', 'warn') if v.get(q)})
    have = {}
    for r in rows:
        for i, a in enumerate(r['at']):
            p = parts[r['part']]
            if 'home' in r and BOLT.search(p['name']):
                have.setdefault(r.get('homes', [r['home']] * len(r['at']))[i], []).append((label(p, r, i), p['name'], np.array(a[:3]), middle(p, a)))
    real, used = {}, set()
    for p in V:                                                                                    # a bolt that is modelled turns itself; only the others get a drawn head
        n = 0
        for g in p['fasteners']:
            d = np.array(g['dir'] or [0, 0, 1], float)
            d /= np.linalg.norm(d)
            for c in g['at']:
                w, best = np.array(p['at'][0][:3]) + c, None
                for l, name, o, m in have.get(p['id'], []):
                    e = min(np.linalg.norm((x - w) - (x - w) @ d * d) + max(0, abs((x - w) @ d) - 8) for x in (o, m)) + (.5 if 'stud' in name.lower() else 0) + (.2 if 'washer' in name.lower() else 0)
                    if l not in used and e < 1.2 and (best is None or e < best[0]):
                        best = e, l
                if best:
                    used.add(best[1])
                    real.setdefault(p['id'], {})[str(n)] = best[1]
                n += 1
    t = s['tables']
    X, Y = t['size'][0] / 2, t['size'][1] / 2
    zone = lambda x0, x1, y0, y1, z, table: [round(x, 3) for x in (x0 * 100, x1 * 100, -y1 * 100, -y0 * 100, z * 100)] + [table]
    zones = [zone(x - X, x + X, y - Y, y + Y, t['size'][2], True) for x, y in t['at']] + [zone(*map(float, z), 0, False) for z in re.findall(r'\{ x0: ([-.\d]+), x1: ([-.\d]+), y0: ([-.\d]+), y1: ([-.\d]+), h: 0 \}', script('shop.js'))]
    e = s['engine']
    used = {m for g in geo.values() for m in g['mats']}
    return dict(files={'tools.glb': len(geo)}, materials={k: v for k, v in M.items() if k in used}, shapes=[dict(id=k, **g) for k, g in geo.items()], tools={k: dict(name=v['name'], use=v['use'], kind=v['kind'], mesh='tool_' + k, home=rest(v)) for k, v in s['tools'].items()},
                jobs=s['jobs'], engine=dict(needs=e['needs'], free=e['free'], parts=e['parts'], first=u(e['first']), down=e['down'] * 100), fluids=fluids(), zones=zones, real=real, sounds=sounds.write(OUT / 'Sounds'), parts=P,
                walk=walk(), feel=FEEL, codes=codes())


def codes():
    """What a fault code means, what to look at, and the way of its wire, thinned to what a line on the screen needs"""
    c = json.loads((WEB / 'codes.json').read_text())

    def thin(L, tol=.004):
        a, b = np.array(L[0]), np.array(L[-1])
        d = b - a
        far = [np.linalg.norm(p - a - d * np.clip((p - a) @ d / max(d @ d, 1e-12), 0, 1)) for p in np.array(L)]
        i = int(np.argmax(far))
        return [L[0], L[-1]] if far[i] < tol else thin(L[:i + 1]) [:-1] + thin(L[i:])
    return dict(list=[{k: x[k] for k in ('code', 'title', 'says', 'check', 'wire', 'src')} for x in c['codes']], wires={k: [u(p) for p in thin(L)] for k, L in c['wires'].items()}, plugs=c['plugs'], guess=c['guess'],
                sources={k: v['name'] for k, v in c['sources'].items()})


HOSE, BENDS = ('brake_lines', 'rubber'), 20


def hoses(twin):
    """The two front brake hoses, bent in 20 steps: while a caliper goes to its wire, its hose goes with it. Unreal shows the step that fits. The caliper's way comes from the rules of the shop itself; the end at the
    body stays, as on the page (van.js, hoses)."""
    sys.path.insert(0, str(ROOT / 'unreal/SiennaTwin/Content/Python'))
    import twin_shop as S
    j, blob = read(CACHE / 'van.raw.glb')
    nd = next(n for n in j['nodes'] if n['name'] == HOSE[0])
    pr = next(p for p in j['meshes'][nd['mesh']]['primitives'] if j['materials'][p['material']]['name'] == HOSE[1])
    org = np.array(nd['translation'])
    v, n, f = arr(j, blob, pr['attributes']['POSITION']).astype(float) + org, arr(j, blob, pr['attributes']['NORMAL']).astype(float), arr(j, blob, pr['indices']).reshape(-1, 3).astype(int)
    now = dict.fromkeys(('hood', 'hatch', 'doors', 'slides', 'lift', 'apart'), 0.)
    new = {}
    for side, s in (('r', -1), ('l', 1)):                                                          # glTF: up is Y, the passenger side looks to -Z
        k, a, b = f'caliper_f{side}', np.array([.022, .535, .561 * s]), np.array([-.108, .392, .690 * s])           # from the bracket on the body to the caliper
        shop = S.Shop(twin, now, dict(now), None)
        shop.pull_out(k, quiet=True, **shop.wire(k))
        rest = shop.org[k]
        mine = f[(v[f][:, :, 2] * s > 0).all(1)]
        ids, tri = np.unique(mine, return_inverse=True)
        p, m, d = v[ids], n[ids], b - a
        t = np.clip((p - a) @ d / (d @ d), 0, 1)
        w, dw = t * t * (3 - 2 * t), (6 * t * (1 - t) / (d @ d))[:, None] * d
        for i in range(BENDS + 1):
            shop.off[k]['t'] = i / BENDS
            D = np.array(S.sub(S.run(shop.motion(k), rest), rest))[[0, 2, 1]] / 100 if i else np.zeros(3)
            q = m - dw * ((m @ D) / np.maximum(1 + dw @ D, .2))[:, None]
            new[f'hose_{side}_{i}'] = p + w[:, None] * D - org, q / np.linalg.norm(q, axis=1)[:, None], tri.reshape(-1, 3)
    return new


def grow(name, new, material):
    """More shapes for a GLB of the package"""
    j, blob = read(OUT / name)
    if material not in [m['name'] for m in j['materials']]:
        j['materials'].append(dict(name=material))
    mat, blob, out = [m['name'] for m in j['materials']].index(material), bytearray(blob), {}

    def put(a, kind, target):
        blob.extend(b'\0' * (-len(blob) % 4))
        j['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target))
        blob.extend(a.tobytes())
        j['accessors'].append(dict(bufferView=len(j['bufferViews']) - 1, componentType=5126 if a.dtype == np.float32 else 5125, count=len(a) if a.ndim > 1 else a.size, type=kind, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if a.ndim > 1 else {})))
        return len(j['accessors']) - 1
    for k, (v, n, f) in new.items():
        j['meshes'].append(dict(name=k, primitives=[dict(attributes=dict(POSITION=put(v.astype('f4'), 'VEC3', 34962), NORMAL=put(n.astype('f4'), 'VEC3', 34962)), indices=put(f.astype('u4').ravel(), 'SCALAR', 34963), material=mat)]))
        j['nodes'].append(dict(name=k, mesh=len(j['meshes']) - 1))
        j['scenes'][j.get('scene', 0)]['nodes'].append(len(j['nodes']) - 1)
    blob.extend(b'\0' * (-len(blob) % 4))
    j['buffers'][0]['byteLength'] = len(blob)
    for k in new:
        m = next(m for m in j['meshes'] if m['name'] == k)
        box, tri, open_, vol = shape(j, bytes(blob), m)
        out[k] = dict(file=name, mesh=k, box=box, tri=tri, open=open_, vol=vol, mats=[material])
    write(OUT / name, j, bytes(blob))
    return out


def whole(V):
    """The van from end to end, in mm: what Toyota publishes and what the parts add up to. Width without the mirrors"""
    ends = lambda a, L: max(p['box'][3 + a] + p['at'][0][a] for p in L) - min(p['box'][a] + p['at'][0][a] for p in L)
    body = [p for p in V if not p['id'].startswith('mirror')]
    return [dict(what=n, book=b, model=round(ends(a, L) * 10, 1)) for n, b, a, L in (('length', 4930, 0, V), ('width without mirrors', 1865, 1, body), ('height', 1710, 2, V))]


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    V, H, M = van()
    M['amber']['through'] = [.95, .47, .035]                                                    # clear plastic dyed amber in front of the lamp's mirror. By eye, from the owner's photo
    M['glass']['through'] = [.77, .82, .795]                                                    # US rule FMVSS 205: at least 70 % of the light must pass a windshield and the front side windows. This tint and the 8 % that two faces mirror leave 74 %; the slight green is by eye
    E = engine(Path(sys.argv[1]) if len(sys.argv) > 1 else CACHE)
    used = {m for p in V + E for m in p['mats']}
    assert used <= set(M), used - set(M)
    files = {}
    for p in V + E:
        files.setdefault(p['file'], set()).add(p['mesh'])
    levels = in_van(V, E)
    twin = dict(format=3, axes='Unreal: centimetres, X to the rear, Y to the driver side, Z up; zero at the middle of the front axle, on the floor', vehicle=dict(model='2003 Toyota Sienna, 3.0 V6 (1MZ-FE)', whole=whole(V), vin=None, odometer=None),
                files={f: len(m) for f, m in files.items()}, hinges=H, materials={k: M[k] for k in sorted(used)}, levels=levels, garage=workshop(), shop=shop(V, V + E, levels['Van'], M), surface=dict(nodes=surface.nodes(), kinds=surface.kinds(), thin=surface.table('real.js', 'THIN'), room=ROOM), parts=V + E)
    bent = grow('tools.glb', hoses(twin), HOSE[1])
    s = twin['shop']
    s['shapes'] += [dict(id=k, **g) for k, g in bent.items()]
    s['files']['tools.glb'] += len(bent)
    s['materials'][HOSE[1]], s['bends'] = M[HOSE[1]], BENDS
    (OUT / 'twin.json').write_text(json.dumps(twin, ensure_ascii=False, separators=(',', ':')).replace('{"id"', '\n{"id"').replace('{"part"', '\n{"part"'))
    for s, L in (('van', V), ('engine', E)):
        print(f"{s}: {len(L)} parts, {sum(len(p['at']) for p in L)} placed, {sum({p['file'] + p['mesh']: p['tri'] for p in L}.values()):,} triangles, {sum(p['open'] == 0 for p in L)} closed solids, inside out: {[p['id'] for p in L if p['vol'] <= 0][:8]}")
    print('  '.join(f"{w['what']} {w['model']:.0f} mm (published {w['book']})" for w in twin['vehicle']['whole']))
    for f in sorted(f for f in OUT.iterdir() if f.is_file()):
        print(f'{f.stat().st_size / 1e6:7.2f} MB  {f.name}')
