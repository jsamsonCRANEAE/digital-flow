#!/usr/bin/env bash
# Put a finished clip in the viewer:  ./add_clip.sh clip.mp4 "Title" "Kling, from Cycles frames"
# Sound is kept if the clip has any, and captions if clip.vtt sits next to clip.mp4.
set -euo pipefail
[ $# -ge 2 ] || { sed -n 2p "$0"; exit 1; }
D="$(cd "$(dirname "$0")/../web/clips" && pwd)"; N="$(basename "${1%.*}")"
SOUND=(-an); [ -z "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$1")" ] || SOUND=(-c:a aac -b:a 128k)
ffmpeg -v error -y -i "$1" "${SOUND[@]}" -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart -vf "scale='min(1280,iw)':-2" "$D/$N.mp4"
S=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$D/$N.mp4" | awk '{print $1*0.75}')
ffmpeg -v error -y -ss "$S" -i "$D/$N.mp4" -frames:v 1 -vf scale=320:-2 -q:v 4 "$D/$N.jpg"
python3 - "$D/clips.json" "$N" "$2" "${3:-Kling}" "${1%.*}.vtt" <<'PY'
import json, os, re, sys
f, n, title, made, vtt = sys.argv[1:]
sec = lambda t: round(sum(float(x) * 60 ** i for i, x in enumerate(reversed(t.split(':')))), 3)
says = [[sec(a), sec(b), ' '.join(s.split())] for a, b, s in re.findall(r'([\d:.]+) --> ([\d:.]+)[^\n]*\n(.+?)(?=\n\s*\n|\Z)', open(vtt).read().strip(), re.S)] if os.path.exists(vtt) else []
c = [x for x in json.load(open(f)) if x['file'] != n + '.mp4']
c.append(dict(file=n + '.mp4', poster=n + '.jpg', title=title, made=made, **({'captions': says} if says else {})))
json.dump(c, open(f, 'w'), indent=1, ensure_ascii=False)
PY
echo "Added $N to the Stories tab"
