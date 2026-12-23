#!/usr/bin/env bash
# Rebuild the web model from the Blender source. Needs Python with requirements.txt installed, and Node for npx.
#   ./build.sh          geometry only (about a minute, including the removal order)
#   ./build.sh views    also works out again where to stand for each part (about ten minutes, needed after moving parts)
#   ./build.sh lab      also rebuilds the engine bench from every assembly that passed inspection
#   ./build.sh room     also re-bakes the workshop light in Cycles (about ten minutes on four cores)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
$PY blender/skin.py
pids=()
for m in body interior engine chassis bay spare; do $PY blender/mesh_parts.py $m & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
$PY blender/export_web.py
[ "${1:-}" = views ] && $PY blender/views.py
$PY blender/service.py
$PY blender/specs.py
[ "${1:-}" = room ] && $PY blender/bake.py 96
[ "${1:-}" = lab ] && $PY blender/lab/export.py --inspected
GT=${GLTF_TRANSFORM:-npx --yes @gltf-transform/cli@4}
for n in van lift tools room lab; do [ -f blender/cache/$n.raw.glb ] && $GT meshopt blender/cache/$n.raw.glb blender/cache/$n.glb; done
$PY - <<'PY'
import base64, json, os
a = 'web/assets/'
# The published page may only load JSON, images and WebAssembly, so each GLB travels as base64 inside a JSON file.
for m in ('van', 'lift', 'tools', 'room', 'lab'):
    if os.path.exists(g := f'blender/cache/{m}.glb'):
        json.dump({'format': 'model/gltf-binary', 'base64': base64.b64encode(open(g, 'rb').read()).decode()}, open(f'{a}{"lab_model" if m == "lab" else m}.json', 'w'))
n = ['van.json', 'parts.json', 'lift.json', 'room.json', 'room.jpg', 'env.png', 'tools.json', 'service.json']
open('web/js/sizes.js', 'w').write('// Written by build.sh, for the loading bar\nexport default ' + repr([[f, os.path.getsize(a + f)] for f in n]) + ';\n')
PY
ls -l web/assets
