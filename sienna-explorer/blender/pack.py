"""Pack models for the browser: cache/<name>.raw.glb is compressed with meshopt and written as base64 inside web/assets/<file>.json, because the published page may only load JSON, images and WebAssembly.

    python blender/pack.py van lift tools room      these
    python blender/pack.py lab                      the engine bench: lab_model.json for the whole engine and lab_<assembly>.json for each assembly; files of assemblies that are gone are removed

GLTF_TRANSFORM names the command of the glTF-Transform tool (default: npx --yes @gltf-transform/cli@4)."""
import base64, json, os, shlex, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE, WEB = ROOT / 'blender' / 'cache', ROOT / 'web' / 'assets'
TOOL = shlex.split(os.environ.get('GLTF_TRANSFORM', 'npx --yes @gltf-transform/cli@4'))


def pack(name):
    raw, glb = CACHE / f'{name}.raw.glb', CACHE / f'{name}.glb'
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
