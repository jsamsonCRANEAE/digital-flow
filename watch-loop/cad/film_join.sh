#!/bin/bash
# Joins the frames and the sound: bash film_join.sh FRAMES_DIR SOUND.wav OUT_DIR   Needs ffmpeg. Frames 6 to 278 are drawn; the still start and end are held.
# Run film_check.py FRAMES_DIR first: it finds missing, odd and blacked-out frames. Delete a bad one and run render.py film again to redraw it.
set -e; F=$1; W=$2; O=$3; mkdir -p "$O"; L=$(mktemp -d)
for i in $(seq 0 312); do k=$i; [ $k -lt 6 ] && k=6; [ $k -gt 278 ] && k=278; ln -s "$(realpath "$F")/$(printf %04d $k).png" "$L/$(printf %04d $i).png"; done
C="-c:a aac -b:a 256k -shortest -movflags +faststart -color_primaries bt709 -color_trc bt709 -colorspace bt709"; V="scale=in_range=full:out_range=tv:out_color_matrix=bt709"
ffmpeg -y -hide_banner -loglevel error -framerate 24 -i "$L/%04d.png" -i "$W" -vf "$V,format=yuv420p" -c:v libx264 -preset slow -crf 15 $C "$O/watch-builds-itself-4k.mp4" &
ffmpeg -y -hide_banner -loglevel error -framerate 24 -i "$L/%04d.png" -i "$W" -vf "scale=1080:1920:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset slow -crf 16 $C "$O/watch-builds-itself-instagram.mp4" &
wait; for f in "$O"/watch-builds-itself-{4k,instagram}.mp4; do echo "$f $(ffprobe -v error -select_streams v -show_entries stream=width,height,nb_frames,duration -of csv=p=0 "$f") $(du -h "$f" | cut -f1)"; done
