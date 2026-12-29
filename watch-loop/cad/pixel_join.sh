#!/bin/bash
# Joins the pixel-art clip: bash pixel_join.sh PICTURES MAPS OUT_DIR   Needs ffmpeg. PICTURES and MAPS come from render.py pixel (see pixel.py). Set PY to the Python that has numpy and pillow.
# One drawn pixel becomes 8 x 8 on the 4K master and 4 x 4 on the phone version, so nothing is ever blurred.
set -e; A=$1; M=$2; O=$3; PY=${PY:-python3}; D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$O"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
$PY "$D/pixel_look.py" "$A" "$M" "$T/f" 1; $PY "$D/pixel_sound.py" "$T/s.wav"
join() { ffmpeg -y -hide_banner -loglevel error -framerate 30 -i "$T/f/%04d.png" -i "$T/s.wav" -vf "scale=$1:flags=neighbor:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset $3 -crf $2 -tune animation -c:a aac -b:a 256k -shortest -movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709 "$O/watch-pixel-$4.mp4"; }
join 2160:3840 16 medium 4k & a=$!; join 1080:1920 14 slow instagram & b=$!; wait $a; wait $b
for f in "$O"/watch-pixel-{4k,instagram}.mp4; do echo "$f $(ffprobe -v error -select_streams v -show_entries stream=width,height,nb_frames,duration -of csv=p=0 "$f") $(du -h "$f" | cut -f1)"; done
