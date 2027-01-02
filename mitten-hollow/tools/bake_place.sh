#!/usr/bin/env bash
# Bakes a place: baked/<id>.dat (models) and baked/<id>_grid.dat (its light).
# Usage: GODOT=/path/to/godot tools/bake_place.sh harbour     (needs python3 with numpy and scipy)
cd "$(dirname "$0")/.." || exit 1
GODOT="${GODOT:-godot}"; T="${BAKE_TMP:-$(mktemp -d)}"; mkdir -p "$T"; export PLACE="${1:?which place?}"
"$GODOT" --headless --path . -- --test=pl_bake --out="$T" 2>&1 < /dev/null | grep -E "pass|FAIL|ERROR"; python3 tools/place_grid.py "$T" && "$GODOT" --headless --path . -- --test=pl_store --out="$T" 2>&1 < /dev/null | grep -E "pass|FAIL|ERROR"; ls -la baked | grep "$PLACE"
