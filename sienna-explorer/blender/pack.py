"""Pack models for the browser: cache/<name>.raw.glb is compressed with meshopt and written as base64 inside web/assets/<file>.json, because the published page may only load JSON, images and WebAssembly.

    python blender/pack.py van lift tools room      these
    python blender/pack.py lab                      the engine bench: lab_model.json for the whole engine and lab_<assembly>.json for each assembly; files of assemblies that are gone are removed

Surface directions end up in 8 bits, which is fine for most parts and too coarse for paint and glass, where lamps mirror as jagged lines. Those get a second, finer copy (_FINE, web/js/van.js
reads it), taken from the measured skin itself (skin.py) wherever a corner lies on it.

GLTF_TRANSFORM names the command of the glTF-Transform tool (default: npx --yes @gltf-transform/cli@4)."""
import base64, json, os, shlex, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE, WEB = ROOT / 'blender' / 'cache', ROOT / 'web' / 'assets'
TOOL = shlex.split(os.environ.get('GLTF_TRANSFORM', 'npx --yes @gltf-transform/cli@4'))


GLOSSY = 'paint', 'clad', 'glass', 'privacy'
OWN = dict(bumper_f='clad', bumper_r='clad', grille='paint', hood='paint')                                                # these bring exact directions of their own (body.py, true=)


def fine(raw):
    """A copy of the van's file with fine surface directions for everything glossy, as two numbers on an unfolded octahedron"""
    import numpy as np
    import skin
    b = raw.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    g, data = json.loads(b[20:20 + n]), bytearray(b[28 + n:])
    mats, seen, on = [m['name'] for m in g['materials']], 0, 0

    def read(i):
        a = g['accessors'][i]
        return np.frombuffer(data, '<f4', a['count'] * 3, g['bufferViews'][a['bufferView']]['byteOffset'] + a.get('byteOffset', 0)).reshape(-1, 3).astype(float)
    for node in g['nodes']:
        assert not {'rotation', 'scale', 'matrix', 'children'} & set(node), node
        for p in g['meshes'][node['mesh']]['primitives']:
            if mats[p['material']] not in GLOSSY:
                continue
            own = OWN.get(node.get('name')) == mats[p['material']]
            q, d = read(p['attributes']['POSITION']) + node.get('translation', (0, 0, 0)), read(p['attributes']['NORMAL'])
            q = np.column_stack([q[:, 0], -q[:, 2], q[:, 1]])                             # back to the van's own axes
            s = skin.grad(q)
            s = np.column_stack([s[:, 0], s[:, 2], -s[:, 1]])
            c, depth = (s * d).sum(1), skin.value(q)
            k = ~np.full(len(d), own) & (np.abs(c) > np.cos(np.radians(9))) & (depth > -.060) & (depth < .012)    # on the skin or on a layer that follows it, seen from outside or inside. Corners at a rim lean a little toward the cut edge
            d = np.where(k[:, None], s * np.sign(c)[:, None], d)
            seen, on = seen + len(d), on + int(k.sum())
            d /= np.abs(d).sum(1)[:, None]
            o = np.where(d[:, 2:] < 0, (1 - np.abs(d[:, 1::-1])) * np.where(d[:, :2] < 0, -1, 1), d[:, :2]).astype('<f4').tobytes()
            g['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=len(o), target=34962))
            g['accessors'].append(dict(bufferView=len(g['bufferViews']) - 1, componentType=5126, count=len(d), type='VEC2'))
            p['attributes']['_FINE'] = len(g['accessors']) - 1
            data += o
    g['buffers'][0]['byteLength'] = len(data)
    j = json.dumps(g, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    data += b'\0' * (-len(data) % 4)
    out = raw.with_name(raw.name.replace('.raw.', '.fine.'))
    out.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(data)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(data), b'BIN\0') + data)
    print(f'{seen} glossy corners, {on} of them on the measured skin')
    return out


def pack(name):
    raw, glb = CACHE / f'{name}.raw.glb', CACHE / f'{name}.glb'
    if name == 'van':
        raw = fine(raw)
    subprocess.run([*TOOL, 'meshopt', str(raw), str(glb)], check=True, stdout=subprocess.DEVNULL)
    out = WEB / ('lab_model.json' if name == 'lab' else f'{name}.json')
    out.write_text(json.dumps({'format': 'model/gltf-binary', 'base64': base64.b64encode(glb.read_bytes()).decode()}))
    return f'{out.name} {out.stat().st_size / 1e6:.2f} MB'


names = []
for n in sys.argv[1:]:
    if n == 'lab':
        names += sorted(f.name[:-8] for f in CACHE.glob('lab*.raw.glb'))
        for f in WEB.glob('lab_*.json'):
            if f.name != 'lab_model.json' and f.stem not in names:
                f.unlink()
    elif (CACHE / f'{n}.raw.glb').exists():
        names.append(n)
with ThreadPoolExecutor(3) as pool:
    print(', '.join(pool.map(pack, names)))
