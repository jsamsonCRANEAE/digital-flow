#!/bin/sh
# Plots the real board from KiCad for the renders. Needs kicad-cli and Node with Playwright. Run from cad/
cd "$(dirname "$0")" || exit 1
for l in F.Cu B.Cu F.Mask B.Mask; do kicad-cli pcb export svg --layers $l --black-and-white --page-size-mode 2 --exclude-drawing-sheet --drill-shape-opt 0 -o out/tex/pcb_$(echo $l | tr -d .).svg ../electronics/watch.kicad_pcb; done
node board_art.cjs
