# Rugged e-ink watch

A steel watch with an e-ink face, a coin cell, alarms, and a phone link that works by light. Nothing has been built. Everything here is a model, a simulation or a drawing until a bench test says otherwise.

| Folder or file | What it holds | Run it |
|---|---|---|
| `model.mjs`, `loop.mjs` | Business model and its design loop | `node loop.mjs` |
| `engineer.mjs` | Parts, phone link and battery loop | `node engineer.mjs` |
| `plan.mjs` | Stages, gates, cost, schedule, requirements | `node plan.mjs` |
| `firmware/core` | The watch's rules in portable C, no hardware | `cd firmware && make test sim light` |
| `firmware/port` | Drivers for the real chip | see `firmware/port/README.md` |
| `firmware/web` | The same C in a browser, and the phone page's flashing | `make web` |
| `electronics` | Schematic, board, parts list, bench wiring | see `electronics/README.md` |
| `electronics/INTERFACE.md` | Pins, positions and limits that hardware, firmware and case share | |
| `cad` | Solid model, laser-cutter files, renders, Unreal model | `python cad/watch.py` |
| `mill` | The case on your own mill, later | `node --test test/mill.test.mjs` |
| `mechanical` | Cutting files, printed parts, assembly guide, tolerances | see `mechanical/ASSEMBLY.md` |
| `bom` | One parts list for everything, made from the engineers' files | `python3 bom/make.py` |
| `book` | The build book: five stages with tick boxes | `node book/build.mjs` |
| `order` | A phone page for ordering the desk kit, from the same list as the book | `node order/build.mjs` |
| `pack` | One zip with every file a builder needs | `python3 pack/make.py` |
| `page`, `proto` | The two web pages | `node build.mjs`, `node proto/build.mjs` |

All page numbers come from the models when the page is built. `node --test test/*.test.mjs` checks the models.

## How the parts of the job meet

1. `electronics/INTERFACE.md` is the contract. Change it first, then the board, the firmware and the case.
2. `electronics/out/placement.json` is written by the board script. The case model reads it, so the CAD always holds the real parts.
3. The firmware core never touches hardware. `core/hal.h` lists the 13 things it needs. The tests, the browser and the chip each supply them.
4. Redraw counts from five simulated years feed the battery model (`data/use.jsonl`). Measured energy replaces the published figures as soon as the bench rig exists.

## Before you spend

- Order nothing for your own board until the bench gate in `plan.mjs` passes.
- Book no lab until enough people have put down a deposit. The prototype page gives the number.
- Use no work equipment, software, forms or data.

## Before you send the plates out

- Print the case in plastic and wear it for a day. Changing steel is not cheap.
- Order the lug plate without holes, two of them, and drill it through the guide. The holes are too small for the laser by the cutter's own advice.
- Use only the files in `mechanical/order`. `cad/out/plates` holds the bare shapes the model writes.

## Reviews

Four reviews by people who did not design it, all on paper: firmware, electronics, the desk kit and board order, and the case. What they found is fixed and, where it can be, kept fixed by a check. **No real board, case or watch has been built.**

## Rebuilding the pictures

Python 3.13, about 30 minutes on four cores:

    pip install bpy cadquery pillow numpy scipy
    node firmware/web/shot.mjs cad/face.pbm
    cd cad && python watch.py && python textures.py && python render.py hero 1920 56 out/renders/hero.png

## Rebuilding the clips

Two short films of the same model. Both are computer animations; no real watch exists. Run from `cad`, after the pictures above. Both need ffmpeg.

| Clip | Look | How | Time on four cores |
|---|---|---|---|
| The watch builds itself | Realistic, fully ray traced | `python render.py film 2160 4 FRAMES`, `python film_check.py FRAMES`, `python film_sound.py s.wav`, `bash film_join.sh FRAMES s.wav OUT` | about 4 hours |
| Three years on one coin cell | Pixel art, 270 dots wide | `python render.py pixel 270 10 PICS`, `python render.py pixel 270 1 MAPS --map`, `PY=python bash pixel_join.sh PICS MAPS OUT` | about 15 minutes |

The pixel clip takes its numbers from `engineer.mjs` and stops if the model no longer says about three years.

`cad/unreal/` holds a true-size model and a scene script for Unreal Engine 5. The script has not been run yet.

Inputs tagged S were read in search results or datasheets on 2026-12-28. Inputs tagged A are guesses. The first version of this business, a mechanical watch, is in this folder's git history.
