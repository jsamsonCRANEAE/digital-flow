"""Build one or more part modules and cache their meshes: python mesh_parts.py body engine ..."""
import importlib, json, pickle, sys, time
from pathlib import Path
import numpy as np
from geo import arrays, corner_normals
from registry import PARTS

CACHE = Path(__file__).parent / 'cache'
SKIN_MODULES = {'body', 'interior'}
MEASURED = Path(__file__).parent.parent / 'data' / 'measurements.json'      # pasted from "Copy my measurements" in the viewer


def fit(meshes, size):
    """Stretch a part about its center to a measured length, width and height in millimetres."""
    v = np.vstack([m[0] for m in meshes])
    a, b = v.min(0), v.max(0)
    k = np.array([size['l'], size['w'], size['h']], float) / 1000 / (b - a)
    c = (a + b) / 2
    out = []
    for v, f, n, mat in meshes:
        n = n.reshape(-1, 3) / k
        out.append((((v - c) * k + c).astype('f4'), f, (n / np.linalg.norm(n, axis=1)[:, None]).astype('f4').reshape(len(f), 3, 3), mat))
    return out


def run(mod):
    t = time.time()
    importlib.import_module(mod)
    if mod in SKIN_MODULES or any(p.get('true') for p in PARTS.values() if p['mod'] == mod):
        import skin
    measured = json.loads(MEASURED.read_text()) if MEASURED.exists() else {}
    out = []
    for p in PARTS.values():
        if p['mod'] != mod:
            continue
        meshes = list(p.pop('meshes', []))                      # engine_van.py brings its own
        true = p.pop('true', None) or {}
        for i, (m, mat) in [] if meshes else enumerate(p['geo']):
            v, f = arrays(m)
            assert len(f), f"{p['id']} has an empty piece ({mat})"
            own = true.get(i)
            near, calm = None, ()
            if isinstance(own, tuple) and callable(own[1]):         # (its field, how long an edge may be at a point)
                (v, f), own = skin.split_long(v, f, own[1]), own[0]
            elif isinstance(own, tuple):                            # (its field, how many degrees a corner may lean away from its face, fields of its broad faces)
                own, near, calm = own
            n = corner_normals(v, f)
            if own:
                n = skin.exact_normals(v, f, n, own, near=near, calm=calm)
            elif mod in SKIN_MODULES:
                n = skin.smooth_normals(v, f, n)
            meshes.append((v.astype('f4'), f.astype('i4'), n.astype('f4'), mat))
        q = {k: x for k, x in p.items() if k != 'geo'}
        q['volume'] = float(sum(m.volume() for m, _ in p['geo']))
        if p['id'] in measured:
            meshes, q['src'] = fit(meshes, measured[p['id']]), 'meas'
        q['meshes'] = meshes
        out.append(q)
    CACHE.mkdir(exist_ok=True)
    pickle.dump(out, open(CACHE / f'{mod}.pkl', 'wb'))
    print(f'{mod}: {len(out)} parts, {sum(len(m[1]) for q in out for m in q["meshes"])} triangles, {time.time() - t:.1f}s')


if __name__ == '__main__':
    run(sys.argv[1])
