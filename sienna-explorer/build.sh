#!/usr/bin/env bash
# Rebuild the web model from the Blender source. Needs Python with requirements.txt installed, and Node for npx.
#   ./build.sh          geometry only (about a minute, including the removal order; the first time, or when the engine bench changed, up to half an hour more)
#   ./build.sh views    also works out again where to stand for each part (about ten minutes, needed after moving parts)
#   ./build.sh lab      also rebuilds the engine bench from every assembly that passed inspection
#   ./build.sh factory  also refills the van with blocks and re-bakes the factory hall in Cycles (longer than the workshop)
#   ./build.sh room     also re-bakes the workshop light in Cycles (about ten minutes on four cores)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
$PY blender/skin.py
$PY blender/engine_van.py
pids=()
for m in body interior gearbox engine_van chassis bay spare; do $PY blender/mesh_parts.py $m & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
$PY blender/meets.py
$PY blender/export_web.py
$PY blender/wires.py
[ "${1:-}" = views ] && { $PY blender/service.py || true; $PY blender/views.py; }      # views.py needs the table of the present parts; the first run of service.py may miss views of new ones, the second must not
$PY blender/service.py
$PY blender/specs.py
[ "${1:-}" = room ] && $PY blender/bake.py 96
[ "${1:-}" = factory ] && $PY blender/voxels.py && $PY blender/hall.py 40
[ "${1:-}" = lab ] && $PY blender/lab/export.py --inspected
$PY blender/pack.py van lift tools room $([ "${1:-}" = lab ] && echo lab) $([ "${1:-}" = factory ] && echo hall)
$PY - <<'PY'
import os
a = 'web/assets/'
n = ['van.json', 'parts.json', 'lift.json', 'room.json', 'room.jpg', 'env.png', 'tools.json', 'service.json']
open('web/js/sizes.js', 'w').write('// Written by build.sh, for the loading bar\nexport default ' + repr([[f, os.path.getsize(a + f)] for f in n]) + ';\n')
PY
ls -l web/assets
