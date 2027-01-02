#!/usr/bin/env bash
# Runs the logic checks in parallel, headless and faster than real time.
# Usage: GODOT=/path/to/godot [PART=1/4] tools/test.sh [test ...]
cd "$(dirname "$0")/.." || exit 1
GODOT="${GODOT:-godot}"; LOG="$(mktemp -d)"
# a fresh copy, or a new kind of thing in the code: Godot has to write its list of classes first
{ [ -f .godot/global_script_class_cache.cfg ] && ! grep -lhoE '^class_name [A-Za-z0-9_]+' -r scripts | xargs sed -nE 's/^class_name ([A-Za-z0-9_]+).*/\1/p' | while read -r c; do grep -q "&\"$c\"" .godot/global_script_class_cache.cfg || echo "$c"; done | grep -q .; } || timeout -s KILL 300 "$GODOT" --headless --path . --import > "$LOG/import.txt" 2>&1 < /dev/null
# compile check first, so a typo fails in seconds instead of hanging every test
timeout -s KILL 40 "$GODOT" --headless --path . --quit-after 3 > "$LOG/compile.log" 2>&1 < /dev/null
if grep -qE 'SCRIPT ERROR|Parse Error|SHADER ERROR' "$LOG/compile.log"; then grep -A2 -E 'SCRIPT ERROR|SHADER ERROR' "$LOG/compile.log" | awk '!s[$0]++' | head -40; echo "did not compile"; exit 1; fi
bad=0
T=("$@"); [ ${#T[@]} -eq 0 ] && T=(soak solve,world,plants,menus input pad,padreach days,reload,dayspad ideas months tasks moves,motion,stride,ink,outfit talk,talkpad stories memory,seasons,sledview dog,dogdig,feet dogroute smooth snowman,pace cat,catpad catways catalone catview,catnames sled,cost,save words skate,finale,alone fight0 fight1 fight2 roam save,input,pace,tasks,snowman options,rehop,join views,sides owned,asleep shared brawl2 brawl2b brawl3 brawl3b brawl4 brawl4b couch,corners,load skills,drops guard,waves again wavesrun lane,unipad goods,keep shoppad uni,santa unifriend)
# the files in tools/crew name their own groups in a line "## groups: a,b c d"
[ $# -eq 0 ] && for g in $(sed -n 's/^## groups: //p' tools/crew/*.gd 2>/dev/null); do T+=("$g"); done
# PART=2/4: every fourth group, beginning with the second. Four computers, four parts
if [ -n "$PART" ]; then A=(); for i in "${!T[@]}"; do [ $((i % ${PART#*/})) -eq $((${PART%/*} - 1)) ] && A+=("${T[$i]}"); done; T=("${A[@]}"); echo "part $PART: ${#T[@]} groups"; fi
printf '%s\n' "${T[@]}" | xargs -P "${JOBS:-$(nproc)}" -I{} sh -c 'P="--fixed-fps 60"; [ "$2" = soak ] && P=""; [ "$2" = smooth ] && P="--fixed-fps 240"; L=180; case "$2" in catways|catalone|couch_dies|couch_churn*|couch_stress*) L=400;; esac; export XDG_DATA_HOME="$3/data_$2"; mkdir -p "$XDG_DATA_HOME"; timeout -s KILL $L "$1" --headless $P --path . -- --test="$2" > "$3/$2.log" 2>&1 < /dev/null; echo "exit $?" >> "$3/$2.log"' _ "$GODOT" {} "$LOG"
for t in "${T[@]}"; do
  grep -vE '^Godot Engine|^\s*$|^exit 0' "$LOG/$t.log" | awk '!s[$0]++' | head -${LINES_MAX:-70}
  { grep -q '^exit 0' "$LOG/$t.log" && ! grep -qE 'SCRIPT ERROR|Parse Error|Error calling deferred' "$LOG/$t.log"; } || { bad=$((bad+1)); echo "  >>> $t did not pass cleanly"; }
done
[ $bad -eq 0 ] && echo "ALL GREEN" || { echo "$bad group(s) with problems"; exit 1; }
