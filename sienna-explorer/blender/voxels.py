"""Turn the finished van into blocks for the factory scene: python voxels.py. Reads cache/van.raw.glb, writes web/assets/factory_van.json.

Every group of parts that the line fits in one go becomes its own block model: [x, y, z, color] of the filled cells, run-length packed. The page makes the faces itself."""
import base64, json, struct, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
CELL = .06
OUT, CACHE = HERE.parent / 'web' / 'assets', HERE / 'cache'
data = json.loads((OUT / 'parts.json').read_text())
PART, MATS = {p['id']: p for p in data['parts']}, data['materials']
SHELL = set('fender_r fender_l roof side_r side_l fuel_door cowl body_shell floor rails wheelhouses firewall apron_r apron_l rad_support rockers'.split())


def group(p):
    """What the line fits together: (order on the line is decided on the page)"""
    i, s, h = p['id'], p['system'], p.get('hinge')
    if s == 'Wheels':
        return 'spare' if i.startswith('spare') else 'wheel_' + i[-2:]
    if i.startswith('seat_') and i != 'seat_belts':
        return 'seats'
    if s == 'Body' and i in SHELL:
        return 'shell'
    if h and not i.startswith('mirror') and s in ('Body', 'Interior', 'Glass & lights') and (s == 'Body' or 'trim' in i or 'glass' in i or i == 'stoplight'):
        return {'door_r': 'doors_r', 'door_l': 'doors_l', 'slide_r': 'doors_r', 'slide_l': 'doors_l', 'hood': 'hood', 'hatch': 'hatch'}[h]
    if s == 'Glass & lights':
        return 'glass' if 'glass' in i or i == 'windshield' else 'lamps'
    if i.startswith('bumper') or i in ('grille', 'mirror_r', 'mirror_l') or i.startswith('roof_'):
        return 'trim'
    if s == 'Interior' or i in ('ecu',):
        return 'cabin'
    if s in ('Engine', 'Transmission') or i.startswith('coil_') or i in ('alternator', 'starter', 'water_pump', 'ac_compressor', 'water_outlet', 'injectors', 'fuel_rail', 'exhaust_manifold_f', 'exhaust_manifold_r', 'manifold_shield_f', 'manifold_shield_r', 'ps_pump', 'subframe',
                                             'steering_rack', 'throttle_cables', 'harness_engine') or i[-3:] in ('_fr', '_fl') or i in ('lca_r', 'lca_l', 'strut_f_r', 'strut_f_l', 'spring_f_r', 'spring_f_l', 'stab_bar'):
        return 'power'
    if s in ('Suspension & steering', 'Fuel & exhaust', 'Brakes') and i not in ('airbox', 'air_filter', 'intake_hose', 'breather_hose', 'resonator', 'booster', 'master_cyl', 'abs', 'ps_reservoir'):
        return 'under'
    return 'bay'


def meshes(path):
    """(node name, material, triangles in the van's frame) of every mesh in a GLB written by export_web.py"""
    b = Path(path).read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j, blob = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        t = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[a['componentType']]
        k = {'SCALAR': 1, 'VEC3': 3, 'VEC2': 2, 'VEC4': 4}[a['type']]
        return np.frombuffer(blob, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    for nd in j['nodes']:
        if 'mesh' not in nd:
            continue
        t = np.array(nd.get('translation', (0, 0, 0)))
        for q in j['meshes'][nd['mesh']]['primitives']:
            v = acc(q['attributes']['POSITION']) + t
            tri = v[acc(q['indices']).ravel().astype(int)].reshape(-1, 3, 3)
            yield nd['name'], j['materials'][q['material']]['name'], tri[..., [0, 2, 1]] * (1, -1, 1)


def fill(tri, seed=1):
    """Cells a surface passes through, with the area in each."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    n = np.maximum(1, np.ceil(area / (CELL * CELL) * 6)).astype(int)
    k = np.repeat(np.arange(len(tri)), n)
    r = np.random.default_rng(seed).random((len(k), 2))
    r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
    p = a[k] + (b - a)[k] * r[:, :1] + (c - a)[k] * r[:, 1:]
    return np.floor(p / CELL).astype(int), (area / n)[k]


def main():
    cells, names = {}, []
    for part, mat, tri in meshes(CACHE / 'van.raw.glb'):
        p = PART.get(part)
        if not p:
            continue
        g = group(p)
        if mat not in names:
            names.append(mat)
        q, w = fill(tri)
        u, inv = np.unique(q, axis=0, return_inverse=True)
        for c, s in zip(map(tuple, u), np.bincount(inv.ravel(), w)):
            d = cells.setdefault(g, {}).setdefault(c, {})
            d[mat] = d.get(mat, 0) + s

    def skin(m, g):
        """The color of a cell: the outer paint wins where it shares a cell with the layer behind it."""
        if g in ('shell', 'doors_r', 'doors_l', 'hood', 'hatch'):
            for k in ('paint', 'tan'):
                if m.get(k, 0) > .22 * CELL * CELL:
                    return k
        return max(m, key=m.get)

    out, used = {}, []
    for g, d in sorted(cells.items()):
        keep = [(c, skin(m, g)) for c, m in d.items() if sum(m.values()) > CELL * CELL * (.30 if g in ('shell', 'doors_r', 'doors_l', 'hood', 'hatch') else .22)]
        rows = []
        for (x, y, z), m in sorted(keep, key=lambda q: (q[0][2], q[0][1], q[0][0])):
            if m not in used:
                used.append(m)
            rows.append((x + 40, y + 40, z + 4, used.index(m)))
        a = np.array(rows, int)
        assert a.min() >= 0 and a.max() < 256, (g, a.min(0), a.max(0))
        out[g] = base64.b64encode(a.astype('u1').tobytes()).decode()
        print(f'{g:10s} {len(rows):6d} cells', (a[:, :3].min(0) - (40, 40, 4)).tolist(), (a[:, :3].max(0) - (40, 40, 4)).tolist())
    col = {m: [round(float(x), 4) for x in MATS[m]['c']] for m in used}
    (OUT / 'factory_van.json').write_text(json.dumps(dict(cell=CELL, off=[40, 40, 4], mats=[[m, *col[m]] for m in used], groups=out), separators=(',', ':')))
    print('total', sum(len(v) for v in cells.values()), 'materials', len(used), (OUT / 'factory_van.json').stat().st_size // 1000, 'KB')


if __name__ == '__main__':
    main()
