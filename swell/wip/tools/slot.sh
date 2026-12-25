#!/bin/bash
# Runs a command when a browser slot is free (3 on this 4-core machine). Usage: slot.sh node something.js
# LONE=1 slot.sh ...  takes all three, for timing or recording checks that need the machine to themselves
D=/tmp/claude-0/s/337729974684/scratchpad/team/locks
if [ -n "$LONE" ]; then exec 7>$D/a 8>$D/b 9>$D/c; flock 7; flock 8; flock 9; timeout 170 "$@"; exit $?; fi
while :; do for l in a b c; do exec 9>$D/$l; if flock -n 9; then timeout 170 "$@"; exit $?; fi; done; sleep 0.7; done
