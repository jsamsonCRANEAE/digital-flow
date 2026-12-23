#!/usr/bin/env bash
# Put a finished clip in the viewer:  ./add_clip.sh clip.mp4 "Title" "Kling, from Cycles frames"
set -euo pipefail
[ $# -ge 2 ] || { sed -n 2p "$0"; exit 1; }
D="$(cd "$(dirname "$0")/../web/clips" && pwd)"; N="$(basename "${1%.*}")"
ffmpeg -v error -y -i "$1" -an -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart -vf "scale='min(1280,iw)':-2" "$D/$N.mp4"
S=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$D/$N.mp4" | awk '{print $1*0.75}')
ffmpeg -v error -y -ss "$S" -i "$D/$N.mp4" -frames:v 1 -vf scale=320:-2 -q:v 4 "$D/$N.jpg"
python3 - "$D/clips.json" "$N" "$2" "${3:-Kling}" <<'PY'
import json, sys
f, n, title, made = sys.argv[1:]
c = [x for x in json.load(open(f)) if x['file'] != n + '.mp4']
c.append(dict(file=n + '.mp4', poster=n + '.jpg', title=title, made=made))
json.dump(c, open(f, 'w'), indent=1, ensure_ascii=False)
PY
echo "Added $N to the Stories tab"
