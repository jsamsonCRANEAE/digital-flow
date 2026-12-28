# Watch electronics

The schematic, board and parts list for the e-ink watch. **No board has been made. Nothing here has been powered or measured.**

## Rebuild

    python3 build.py              # needs KiCad 7. Remakes everything below and runs the checks
    python3 board.py route        # finds new tracks after you move a part. Needs g++, takes a few minutes
    python3 checks.py             # the checks alone

| File | What it is |
|---|---|
| `parts.py` | The one source: every part, footprint, and pin-to-net link |
| `placement.csv`, `routes.json` | Where the parts sit, and the finished tracks |
| `watch.kicad_sch`, `watch.kicad_pcb` | Made from those. Open them in KiCad, but edit `parts.py` |
| `parts.csv` | Parts list with prices and where each was seen |
| `bench.md` | Wiring for a first prototype from ready-made boards |
| `out/` | Schematic PDF and SVG, Gerbers, drill, pick-and-place, STEP, pictures, `placement.json` |

## Which way the sensors point

In the contract's directions: x to 3 o'clock, y to 12 o'clock, seen from the front.

| Sensor | X axis | Y axis | Z axis | Source |
|---|---|---|---|---|
| Knob, U2 TMAG5273 | +x (3 o clock) | +y (12 o clock) | towards the display | TI's figure, copied in SparkFun's TMAG5273 guide |
| Motion, U3 BMA400 | -x (9 o clock) | +y (12 o clock) | towards the clear back | Bosch's BMA400 data sheet, section 8.2, page 115 |

- **Knob interrupt** is open drain: turn on the processor's pull-up on PB4.
- Knob sensor: a field pointing along an axis should read positive. The sensing spot is not the middle of the chip; `placement.json` gives it.
- Motion sensor: an axis pointing at the sky reads +1 g.
- **Keep iron and ferrite away from the knob sensor.** The coil's middle is 9.6 mm from the sensing spot. The reviewer's sum puts its effect at under 0.3% of the field as the knob turns; a press changes it about 11%. C21's nickel ends and the diodes' legs are nearer, but tiny.

## Cell, motor and light

- **Cell.** Keystone 112 flat spring (1.05 mm tall) under the small negative face, Keystone 110 side spring (3.17 mm tall) on the rim for the positive. The cell drops in from the back.
- **Cell in backwards is harmless.** The positive can covers one face and the rim, so both springs touch it and no voltage appears.
- **The cell sits at x = 0.5,** so its rim squeezes the side spring by about 0.28 mm.
- **Fit a 0.5 mm soft pad inside the clear back.** It pushes the cell onto the flat spring. There is 6.08 mm under the board; without the pad the gap is 1.08 mm and the spring does not reach.
- **Fit a plastic ring round the cell.** The side spring pushes it sideways, and its can must not touch the steel.
- **Motor.** It sits lower left, far from the knob. Glue a hard 2.5 mm plastic spacer to the clear back, with 0.3 mm of firm rubber on top, so the closed back presses the motor against the case. If only the board holds it, the foam soaks up the buzz.
- **Light sensor.** Top right corner, clear of the cell.
- **Programming pads.** TP1 to TP6 (VBAT, GND, SWDIO, SWCLK, NRST, TX) can be reached with the back off and the cell in. TP7 to TP14 lie under the cell.

## Display supply

EPD_ON high starts a slow switch that fills C10 and C11 (200 µF by label, less at 3 V) at about 12 mA. The ramp is about 52 ms. TI allows up to 4 µs per pF before the output reaches 90%, which is 132 ms with C9. **Wait 140 ms** before talking to the display, until someone measures it. For a shorter wait, fit a smaller C9 and one capacitor fewer.

## Proven, on paper

All parts are on the underside. Every net is routed. Four layers, because two still had 8 nets crossing. `checks.py` prints pass or fail for each: schematic equals board, pins match ST's file and `INTERFACE.md`, spacing, heights, the cell, the ribbon, supply capacitors, sleep current by sum, and KiCad's design rules.

## Not proven

- **Pads for BT1, BT2, J1, L1 and M1** were not checked against the makers' drawings, which are blocked here. BT1 and BT2 have oversized pads for that reason.
- **Ribbon position, length and pin 1.** Taken from two open watch designs with this display family (Watchy and LightInk). Both put the ribbon on the display's centre line. **Lay a real display on a paper print of the board before ordering.**
- **Small resistor and capacitor part numbers** were written from memory. `parts.csv` marks them.
- **Everything electrical:** display start-up, sleep current, knob reading through steel, motor strength, light link.
- **On the bench,** set the display adapter's sense resistor to its 2.2 to 3 ohm position, not 0.47. See `bench.md`.
- **Prices** are single snapshots; those marked as guesses were not looked up.

## Cost of five assembled boards: an estimate

| Item | Estimate |
|---|---|
| Five bare boards, four layers, 0.8 mm, gold finish, 0.2 mm holes | $45 |
| Assembly, one side: set-up, stencil, 27 kinds of part | $80 |
| Parts at single prices, five at $24 | $120 |
| Displays and cells, five at $14 | $70 |
| Post and duty (a guess) | $40 |
| **Total** | **about $355, say $300 to $450** |

Fees are JLCPCB figures quoted by other sites on 2026-12-28, not a quote. The two cell springs and the motor are soldered by hand.

## Known compromise

C6, the reset capacitor, ended up 16 mm from the processor when the coil moved. It still filters slow noise, but not a fast spark. If a board resets itself, look there first, and bring it closer on the second board.
