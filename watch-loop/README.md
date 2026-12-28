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

- The four 1.6 mm tapping holes in the 4.75 mm plate are probably too small to laser. Ask the cutter, or drill them.
- The clear back needs the same four holes tapped M2, so an undone screw stays with it. The screws need a thin neck.
- The front plate needs one M1.6 hole tapped for the knob.
- `1_back` is clear polycarbonate. The other four are stainless.
- How far the picture sits from the display's edge is an estimate until checked against the maker's drawing.

## Rebuilding the pictures

Python 3.13, about 30 minutes on four cores:

    pip install bpy cadquery pillow numpy scipy
    node firmware/web/shot.mjs cad/face.pbm
    cd cad && python watch.py && python textures.py && python render.py hero 1920 56 out/renders/hero.png

`cad/unreal/` holds a true-size model and a scene script for Unreal Engine 5. The script has not been run yet.

Inputs tagged S were read in search results or datasheets on 2026-12-28. Inputs tagged A are guesses. The first version of this business, a mechanical watch, is in this folder's git history.
