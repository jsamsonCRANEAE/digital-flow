#!/usr/bin/env bash
# From the last commit to the files people download, or to nothing at all.
#
#   tools/release.sh                  build, check on Windows (Wine), compare, start once, install and uninstall, pack
#   tools/release.sh --from <branch>  the same for another branch, which stays where it is: no need to check it out
#   tools/release.sh --only cat,sled  only these groups of checks  \
#   tools/release.sh --skip-checks    no checks                     } for trying things out: says so, and never packs
#   tools/release.sh --dirty          with uncommitted changes     /
#
# The version is config/version in project.godot, and nowhere else. The company and the copyright line are config/publisher and config/copyright next to it.
# "## New in <version>" has to be in docs/whats-new.md. The result goes to build/MittenHollow-<version>/; a version that is already there is never overwritten.
#
# Two exes are built from the same files. The check exe has the test harness in it and runs the checks. The player exe has no tools/ and is what people get.
# tools/release.py proves that they are the same apart from that.
#
# Needs: git, python3, Xvfb, Wine (64 bit), NSIS, Godot and its export templates. Tell it where they are if it does not find them:
#   GODOT      the editor                      TEMPLATES  folder with the export templates (…/godot/export_templates)
#   WINE       wine64 or wine                  WORK       scratch folder, no spaces in it (default /tmp/mitten-hollow-release); has a Wine prefix of its own
#   MAKENSIS   makensis (NSISDIR if unpacked)  OUT        where the result goes (default build/)
#   JOBS       checks side by side (4)         LIMIT      seconds a group of checks may take (300)
#   RUN        a command to put before everything heavy, for a computer you share: "nice", or one that waits for its turn
set -uo pipefail
P="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"; ME="$P/tools/release.sh"
export WORK="${WORK:-${TMPDIR:-/tmp}/mitten-hollow-release}"; export R="$WORK/run" WINEPREFIX="$WORK/wine" LIMIT="${LIMIT:-300}"
die() { echo; echo "NOT RELEASED: $*"; exit 1; }
say() { echo; echo "== $*   ($(date +%T))"; }
find_tool() { local t; for t in "$@"; do command -v "$t" 2>/dev/null && return; [ -x "$t" ] && { echo "$t"; return; }; done; return 1; }
py() { python3 -I "$P/tools/release.py" "$@"; }

# Checks that do not fit under Wine. tools/test.sh runs all of them without it. A file in tools/crew can add its own: "## not on windows: name name".
NOT_HERE="soak smooth cost"                          # they measure real time, and Wine on a busy computer says nothing about a real one
AGAIN="fight1 fight2 roam brawl2b brawl3 brawl3b brawl4 wavesrun"      # long matches played by themselves: the same rules as fight0, brawl2, brawl4b and waves, only more of them

# _wine <tag> <folder> <seconds> <program> <arguments...>: a Windows program with a data folder of its own. Its exit code is ours
_wine() {
	local tag=$1 dir=$2 sec=$3 exe=$4 n f code; shift 4
	for f in /proc/self/fd/*; do n=${f##*/}; [ "$n" -gt 2 ] && eval "exec $n>&-"; done 2>/dev/null      # Wine's server outlives the game; it must not hold on to a lock of whoever called us
	local D="$R/data/$tag"; rm -rf "$D"; mkdir -p "$D"; cd "$dir" || return 1
	# dinput8 off: Wine 9 falls over in it on a computer without a joystick
	timeout -s KILL "$sec" env -i HOME="$WORK/home" USER="${USER:-player}" PATH="$PATH" LANG=C.UTF-8 DISPLAY="$DISPLAY" WINEDEBUG=-all WINEPREFIX="$WINEPREFIX" WINEDLLOVERRIDES="dinput8=d;winedbg.exe=d;mscoree,mshtml=" LP_NUM_THREADS=2 MH_TAG="$D" \
		"$WINE" cmd /c "set APPDATA=Z:${D//\//\\}&& start /wait $exe $*" > "$R/log/$tag.out" 2>&1 < /dev/null; code=$?
	if [ $code = 137 ]; then for f in /proc/[0-9]*; do tr '\0' '\n' < "$f/environ" 2>/dev/null | grep -qxF "MH_TAG=$D" && grep -aq "MittenHollow" "$f/cmdline" 2>/dev/null && kill -KILL "${f##*/}" 2>/dev/null; done; fi      # only the game this call started
	return $code
}
# _group <names>: one group of checks. Leaves a file in green/ or in red/. One red is enough for no release, but the others still run, so that everything there is to mend is known at once (FAST=1: stop at the first)
_group() {
	local g=$1 l="$R/log/$1.log" n why=""; _wine "$g" "$R/check" "$LIMIT" MittenHollow.exe --headless --fixed-fps 60 --log-file "..\\log\\$g.log" -- "--test=$g"; local code=$?
	touch "$l"; n=$(grep -ac '^  pass' "$l"); [ $code = 0 ] || why="exit $code"; [ $code = 137 ] && why="not done after $LIMIT s"
	grep -aqE '^  FAIL|SCRIPT ERROR|Parse Error|Error calling deferred' "$l" && why="$(grep -aE '^  FAIL|SCRIPT ERROR|Parse Error|Error calling deferred' "$l" | head -3 | tr '\n' ';' | cut -c1-400)"
	[ -z "$why" ] && { grep -aq '^RESULT ok' "$l" && [ "$n" -gt 0 ] || why="no result"; }
	if [ -z "$why" ]; then echo "$n" > "$R/green/$g"; echo "  green  $g ($n)"; else echo "$why" > "$R/red/$g"; echo "  RED    $g: $why"; [ "${FAST:-0}" = 0 ] || return 255; fi
}
case "${1:-}" in _wine|_group) "$@"; exit $?;; esac

# ---------------------------------------------------------------- what is asked for, and is everything here?
ONLY=""; CHECKS=1; DIRTY=0; FROM=HEAD; LEFT_OUT=()
while [ $# -gt 0 ]; do case "$1" in
	--only) ONLY="${2:?--only needs names}"; LEFT_OUT+=("all checks but $2"); shift;; --skip-checks) CHECKS=0; LEFT_OUT+=("the checks");; --dirty) DIRTY=1;; --from) FROM="${2:?--from needs a branch}"; shift;;
	-h|--help) sed -n '2,/^set /p' "$0" | sed '$d;s/^# \{0,1\}//'; exit 0;; *) die "I do not know $1. tools/release.sh --help";; esac; shift; done
GODOT="$(find_tool "${GODOT:-godot}" godot4)" || die "no Godot found. Say where it is: GODOT=/path/to/godot"
WINE="$(find_tool "${WINE:-wine64}" wine /usr/lib/wine/wine64)" || die "no Wine found, so nothing can be checked. WINE=/path/to/wine64"; export WINE
MAKENSIS="$(find_tool "${MAKENSIS:-makensis}")" || die "no makensis found (NSIS). MAKENSIS=/path/to/makensis"
SERVER="$(find_tool wineserver "$(dirname "$WINE")/wineserver64" "$(dirname "$WINE")/wineserver")" || die "no wineserver next to $WINE"
for t in git python3 Xvfb timeout xargs; do command -v $t > /dev/null || die "$t is missing"; done
TEMPLATES="${TEMPLATES:-${XDG_DATA_HOME:-$HOME/.local/share}/godot/export_templates}"; [ -d "$TEMPLATES" ] || die "no export templates in $TEMPLATES. TEMPLATES=/path/to/export_templates"
case "$WORK" in *[[:space:]]*) die "WORK must not have spaces in it: $WORK";; esac
RUN="${RUN:-}"; JOBS="${JOBS:-4}"; OUT="${OUT:-$P/build}"

COMMIT="$(git -C "$P" rev-parse --verify --quiet "$FROM^{commit}")" || die "git does not know $FROM here"; WHEN="$(git -C "$P" log -1 --format=%ct "$COMMIT")"
if [ "$FROM" = HEAD ] && [ -n "$(git -C "$P" status --porcelain -- .)" ]; then
	[ "$DIRTY" = 1 ] || die "there are uncommitted changes. Commit them, or try things out with --dirty"
	LEFT_OUT+=("a clean commit: there are uncommitted changes in it"); else DIRTY=0; fi
VERSION="$(if [ "$DIRTY" = 1 ]; then cat "$P/project.godot"; else git -C "$P" show "$COMMIT:./project.godot"; fi | py setting /dev/stdin version)" || die "config/version in project.godot is not a version number"
NAME="MittenHollow-$VERSION"; [ ! -e "$OUT/$NAME" ] || die "$OUT/$NAME is already there. Raise config/version in project.godot, or move the folder away yourself"
say "Mitten Hollow $VERSION, commit ${COMMIT:0:10}, $("$GODOT" --version 2>/dev/null | head -1)"
for x in "${LEFT_OUT[@]}"; do echo "  SKIPPED ON PURPOSE: $x. Nothing will be packed"; done
mkdir -p "$WORK/home"; exec 9> "$WORK/lock"; flock -n 9 || die "another release is running in $WORK"
rm -rf "$R"; mkdir -p "$R"/{log,green,red,data,screen,check,player,pack,godot/godot}; ln -s "$(cd "$TEMPLATES" && pwd)" "$R/godot/godot/export_templates"

# ---------------------------------------------------------------- build, from what is committed and nothing else
say "Building"
T="$R/tree"; mkdir "$T"
if [ "$DIRTY" = 1 ]; then (cd "$P" && git ls-files -coz --exclude-standard | while IFS= read -r -d '' f; do [ -e "$f" ] && printf '%s\0' "$f"; done | tar -c --null -T - | tar -x -C "$T"); else git -C "$P" archive "$COMMIT" . | tar -x -C "$T"; fi || die "could not copy the project"
py readme "$T" "$VERSION" "$("$GODOT" --version 2>/dev/null | cut -d. -f1-3 | sed 's/\.stable$//')" "$R/pack/README.txt" "$R/new.md" || die "write \"## New in $VERSION\" in docs/whats-new.md first"
py stamp "$T" || die "could not fill in the publisher"
godot() { XDG_DATA_HOME="$R/godot" $RUN timeout -s KILL 300 "$GODOT" --headless --path "$T" "$@" < /dev/null; }
godot --import > "$R/log/import.txt" 2>&1; grep -E 'SCRIPT ERROR|Parse Error|SHADER ERROR' -A2 "$R/log/import.txt" && die "it does not compile"
godot --script res://tools/notices.gd -- "$R/pack/LICENSES.txt" > "$R/log/notices.txt" 2>&1; py notices "$R/pack/LICENSES.txt" || die "LICENSES.txt is missing or not whole"
godot --export-release "Windows" "$R/check/MittenHollow.exe" > "$R/log/export_check.txt" 2>&1 && [ -s "$R/check/MittenHollow.exe" ] || die "the check exe was not built: $(grep -m2 ERROR "$R/log/export_check.txt")"
godot --export-release "Windows player" "$R/player/MittenHollow.exe" > "$R/log/export_player.txt" 2>&1 && [ -s "$R/player/MittenHollow.exe" ] || die "the player exe was not built: $(grep -m2 ERROR "$R/log/export_player.txt")"
py exe "$R/player/MittenHollow.exe" "$T/project.godot" || die "the exe has the wrong version in it"
py compare "$R/check/MittenHollow.exe" "$R/player/MittenHollow.exe" | tee "$R/log/compare.txt"; [ "${PIPESTATUS[0]}" = 0 ] || die "the player exe is not the check exe without its tools"
SUM="$(sha256sum < "$R/player/MittenHollow.exe")"

# ---------------------------------------------------------------- a Windows of our own
# without its screen everything in there closes by itself; -k is for what does not (and falls over itself in Wine 9, which is why it is kept out of sight)
X=""; stop() { [ -n "$X" ] && kill "$X"; WINEPREFIX="$WINEPREFIX" timeout 20 "$SERVER" -w || bash -c 'WINEPREFIX="$1" "$2" -k; true' _ "$WINEPREFIX" "$SERVER"; } 2>/dev/null; trap stop EXIT; trap 'exit 130' INT TERM
Xvfb -displayfd 7 -screen 0 960x540x24 -fbdir "$R/screen" -nolisten tcp 7> "$R/display" > "$R/log/xvfb.txt" 2>&1 9>&- & X=$!; disown $X
for i in $(seq 40); do [ -s "$R/display" ] && break; sleep 0.25; done; export DISPLAY=":$(cat "$R/display")"; [ "$DISPLAY" != ":" ] || die "Xvfb did not start"
if [ ! -f "$WINEPREFIX/system.reg" ]; then
	echo "  making a Windows folder in $WINEPREFIX"; $RUN "$ME" _wine first "$R" 180 wineboot -i; timeout 60 env WINEPREFIX="$WINEPREFIX" "$SERVER" -w      # it writes everything down when it stops
	[ -f "$WINEPREFIX/system.reg" ] || die "Wine could not be set up: $(tail -2 "$R/log/first.out")"
fi

# ---------------------------------------------------------------- the checks, on the check exe
if [ $CHECKS = 1 ]; then
	ALL=$(sed -n 's/^T=("$@").*&& T=(\(.*\))$/\1/p' "$T/tools/test.sh"); [ "$(wc -w <<< "$ALL")" -gt 20 ] || die "could not read the list of checks in tools/test.sh"
	ALL="$(sed -n 's/^## groups: *//p' "$T"/tools/crew/*.gd 2>/dev/null | tr '\n' ' ') $ALL"; OFF=" $NOT_HERE $AGAIN $(sed -n 's/^## not on windows: *//p' "$T"/tools/crew/*.gd 2>/dev/null | tr '\n' ' ') "; GROUPS_=()
	[ -n "$ONLY" ] && ALL="$ONLY"
	for g in $ALL; do keep=""; for n in ${g//,/ }; do case "$OFF" in *" $n "*) [ -n "$ONLY" ] || continue;; esac; keep="$keep,$n"; done; [ -n "$keep" ] && GROUPS_+=("${keep#,}"); done
	say "Checking on Windows: ${#GROUPS_[@]} groups, $JOBS at a time"; echo "  not under Wine:$OFF"
	printf '%s\n' "${GROUPS_[@]}" | xargs -P "$JOBS" -I{} $RUN "$ME" _group {} 2>/dev/null
	ok=$(ls "$R/green" | wc -l); red=$(ls "$R/red" | wc -l); [ "$red" = 0 ] && [ "$ok" = "${#GROUPS_[@]}" ] || die "$red group(s) red, $ok of ${#GROUPS_[@]} green. Their logs are in $R/log"
	COUNT=$(cat "$R"/green/* | awk '{s+=$1} END {print s}'); echo "  all $ok groups green, $COUNT checks"
fi

# ---------------------------------------------------------------- the player exe: starts, shows its title, and knows no switches
say "Starting the player exe"
$RUN "$ME" _wine player "$R/player" 240 MittenHollow.exe --rendering-method gl_compatibility --audio-driver Dummy --log-file "..\\log\\player.log" --quit-after 200 -- --test=save --shot=title & G=$!; best=0
while kill -0 $G 2>/dev/null; do sleep 1.5; n=$(py look "$R/screen/Xvfb_screen0" "$R/title.png" "$best" 2>/dev/null || echo 0); [ "${n:-0}" -gt "$best" ] && best=$n; done; wait $G; code=$?
[ $code = 0 ] || die "the player exe ended with $code"; [ "$best" -gt 2000 ] || die "the player exe showed no title page ($best colours, see $R/title.png)"
grep -aE 'SCRIPT ERROR|Parse Error' -A2 "$R/log/player.log" && die "the player exe has errors"
grep -aqE '^\[|^  pass|^RESULT|^shot |^loaded in' "$R/log/player.log" && die "the player exe still listens to --test or --shot"
echo "  title page seen ($best colours), --test and --shot ignored, closed without errors"

# ---------------------------------------------------------------- the installer, tried out before anybody gets it
say "Installer"
cp "$R/player/MittenHollow.exe" "$R/pack/"; touch -d "@$WHEN" "$R"/pack/*; mkdir "$R/new"
SETUP="$NAME-Setup.exe"; PUB="$(py setting "$T/project.godot" publisher)"; COPY="$(py setting "$T/project.godot" copyright)"
SOURCE_DATE_EPOCH="$WHEN" $RUN "$MAKENSIS" -V2 "-DVERSION=$VERSION" "-DFOUR=$(py setting "$T/project.godot" four)" "-DFROM=$R/pack" "-DTO=$R/new/$SETUP" "-DICON=$T/icon.ico" "-DPUBLISHER=$PUB" "-DCOPYRIGHT=$COPY" "$T/tools/installer.nsi" > "$R/log/makensis.txt" 2>&1 || die "the installer was not built: $(tail -3 "$R/log/makensis.txt")"
HOMES="$(ls -d "$WINEPREFIX"/drive_c/users/*/AppData | grep -v Public | head -1)"; IN="$HOMES/Local/Programs/Mitten Hollow"; SAVE="$HOMES/Roaming/Godot/app_userdata/Mitten Hollow"; LINK="$HOMES/Roaming/Microsoft/Windows/Start Menu/Programs/Mitten Hollow.lnk"; KEY='HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Mitten Hollow'
rm -rf "$IN" "$SAVE" "$LINK"; mkdir -p "$SAVE" "$IN"; printf '[day]\n\ndone={"dog": 1}\n' > "$SAVE/hollow.cfg"; kept="$(sha256sum < "$SAVE/hollow.cfg")"; echo "not ours" > "$IN/my own notes.txt"
for i in 1 2; do $RUN "$ME" _wine setup$i "$R/new" 240 "$SETUP" /S || die "installing (time $i) ended with an error"; done      # twice: an update goes over the old version
cmp -s "$IN/MittenHollow.exe" "$R/player/MittenHollow.exe" && [ -s "$IN/LICENSES.txt" ] && [ -s "$IN/README.txt" ] && [ -f "$LINK" ] || die "the installed game is not whole: $(ls "$IN")"
listed() { env -i HOME="$WORK/home" USER="${USER:-player}" PATH="$PATH" DISPLAY="$DISPLAY" WINEDEBUG=-all WINEPREFIX="$WINEPREFIX" timeout 60 "$WINE" reg query "$KEY" /v DisplayVersion 2>/dev/null < /dev/null | tr -d '\r' | awk '/DisplayVersion/ {print $3}'; }
[ "$(listed)" = "$VERSION" ] || die "Windows does not list the game under its installed apps"
$RUN "$ME" _wine unsetup "$IN" 120 Uninstall.exe /S || die "uninstalling ended with an error"
for i in $(seq 40); do [ -e "$IN/Uninstall.exe" ] || break; sleep 0.5; done
[ "$(ls "$IN")" = "my own notes.txt" ] || die "uninstalling left or took the wrong files: $(ls "$IN")"; [ ! -e "$LINK" ] && [ -z "$(listed)" ] || die "uninstalling left the Start menu entry or the entry under installed apps"
[ "$(sha256sum < "$SAVE/hollow.cfg")" = "$kept" ] || die "UNINSTALLING TOUCHED THE SAVE"
echo "  installed, installed over itself, uninstalled: the save and somebody else's file in the folder are still there"

# ---------------------------------------------------------------- the gate
if [ ${#LEFT_OUT[@]} -gt 0 ]; then echo; for x in "${LEFT_OUT[@]}"; do echo "SKIPPED ON PURPOSE: $x"; done; echo "NOT PACKED. The exe to look at: $R/player/MittenHollow.exe"; exit 3; fi
[ "$CHECKS" = 1 ] && [ "$(sha256sum < "$R/pack/MittenHollow.exe")" = "$SUM" ] && [ "$(git -C "$P" rev-parse "$FROM^{commit}")" = "$COMMIT" ] || die "something changed while this was running"
say "Packing"
py pack "$R/pack" "$R/new/$NAME-Windows.zip" "$WHEN" || die "the zip is not whole"
py notes "$R/new.md" "$R/new" "$NAME" "$COMMIT" "$COUNT" || die "no release notes"
mkdir -p "$OUT" && cp -r "$R/new" "$OUT/.$NAME" && mv "$OUT/.$NAME" "$OUT/$NAME" || die "could not write to $OUT"
(cd "$OUT/$NAME" && sha256sum -c SHA256SUMS.txt) || die "the checksums do not fit"; ls -l "$OUT/$NAME" | tail -n +2
echo; echo "RELEASED $NAME: ${#GROUPS_[@]} groups, $COUNT checks green, in $OUT/$NAME"
