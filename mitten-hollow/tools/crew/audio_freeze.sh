#!/bin/bash
# audio_freeze.sh <how> [seconds] [project]: does the sound survive when its thread is held up at the worst moment? Needs gdb, and GODOT=the 4.6.3 Linux editor.
# how: near far tele end flat music fight lane fire. A game that breaks the rules in scripts/sfx.gd crashes within seconds.
H="$(cd "$(dirname "$0")" && pwd)"; m=$1; s=${2:-90}; P=${3:-$H/../..}; D=$(mktemp -d); t0=$(date +%s)
XDG_DATA_HOME=$D timeout -s KILL $((s*3+60)) gdb -q -batch -x "$H/audio_freeze.gdb" --args "${GODOT:-godot}" --headless --fixed-fps 60 --path "$P" -- --test=audio_noise --how=$m --sec=$s > $D/log 2>&1 < /dev/null; e=$?
echo "$m: exit $e after $(( $(date +%s)-t0 )) s; $(grep -a NOISE $D/log | cut -c1-140); crashes $(grep -ac 'SIGSEGV\|SIGABRT' $D/log); $(grep -a PAUSED $D/log); script errors $(grep -ac 'SCRIPT ERROR' $D/log)"; [ -n "$KEEP" ] && cp $D/log "$KEEP/freeze_$m.log"; rm -rf $D
