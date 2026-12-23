#!/usr/bin/env bash
# Re-bakes baked/hollow.dat (voxel models) and baked/grid.dat (the ray tracing grid) after the world changes.
# Usage: GODOT=/path/to/godot tools/bake.sh     (needs python3 with numpy and scipy)
cd "$(dirname "$0")/.." || exit 1
GODOT="${GODOT:-godot}"; T="$(mktemp -d)"; mkdir -p baked
"$GODOT" --headless --path . -- --bake --test=bake --out="$T" 2>&1 < /dev/null | grep -vE '^Godot Engine|^\s*$'
python3 tools/make_grid.py "$T" baked && "$GODOT" --headless --path . -- --test=grid --out="$T" 2>&1 < /dev/null | grep -E "pass|FAIL|ERROR"; ls -la baked
