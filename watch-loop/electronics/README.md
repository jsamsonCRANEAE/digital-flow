# Watch electronics

The schematic, board, parts list and order files for the e-ink watch. **No board has been made. Nothing here has been powered or measured.**

To order: read `order/FABRICATION.md`, and print `order/print_check.pdf` first. To test what arrives: `bringup.md`.

## Rebuild

    python3 stock.py              # looks up price and stock of every part at JLCPCB
    python3 build.py              # needs KiCad 7. Remakes everything below and runs the checks
    python3 board.py route        # finds new tracks after you move a part. Needs g++, takes some minutes
    python3 ribbon.py             # does the display's ribbon reach?

| File | What it is |
|---|---|
| `parts.py` | The one source: every part, footprint, pin-to-net link and case size |
| `placement.csv`, `routes.json` | Where the parts sit, and the finished tracks |
| `watch.kicad_sch`, `watch.kicad_pcb` | Made from those. Open them in KiCad, but edit `parts.py` |
| `panel.py`, `panel.kicad_pcb` | Two boards in one frame, as the factory gets them |
| `order/` | Upload these: Gerbers, parts list, positions, all for the panel. Also the page to read and the sheets to print. `single_board/` has the same for one board without a frame |
| `parts.csv`, `stock.csv` | Parts with LCSC numbers, prices, stock and stand-ins |
| `out/` | `schematic_pages.pdf` (one block a page), pictures, `board.step` with every part as a plain block, `placement.json`, `checks.txt` |
| `bench.md` | Wiring for a first prototype from ready-made boards |

## Which way the sensors point

In the contract's directions: x to 3 o'clock, y to 12 o'clock, seen from the front.

| Sensor | X axis | Y axis | Z axis | Source |
|---|---|---|---|---|
| Knob, U2 TMAG5273 | +x (3 o clock) | +y (12 o clock) | towards the display | TI's figure, copied in SparkFun's TMAG5273 guide |
| Motion, U3 BMA400 | -x (9 o clock) | +y (12 o clock) | towards the clear back | Bosch's BMA400 data sheet, section 8.2, page 115 |

A field pointing along a knob axis reads positive. A motion axis pointing at the sky reads +1 g. The knob interrupt needs the processor's own pull-up on PB4. Keep iron and ferrite 9 mm away from the knob sensor; `placement.json` gives its true sensing spot.

## Ribbon, cell and motor

- **Ribbon.** The socket sits as close to the cell as its lever allows. The ribbon is then about 1.5 mm longer than it must be, so it hangs in a loop, 2 mm below the board. That is meant. Do not pull it tight. `ribbon.py` has the sum.
- **Cell.** The flat spring BT2 takes the small face, minus. The side spring BT1 takes the rim, plus. It stands at an angle, 38 degrees below 3 o'clock, because its tail does not fit on the board anywhere nearer to 3. It pushes the cell away from the display socket. Leave a gap in the plastic ring there.
- **Cell in backwards is harmless.** Both springs then touch the plus can.
- **Motor.** Stick its can side to the board, so that the lump where the wires leave faces the back and clears U1. The wires go to the two pads beside it.
- **Programming pads.** TP1 to TP6 can be reached with the cell in. TP7 to TP14 lie under it.

## Display supply

EPD_ON high starts a slow switch that fills C10 and C11 (200 uF by label, less at 3 V) at about 12 mA. TI gives 3.8 us per pF at 3.6 V until the output is up: 125 ms with C9. **Wait 140 ms** before talking to the display. Nothing empties the capacitors afterwards: U5's discharge pin is open on purpose, to save the charge for the next picture. So empty TP12 through 1 kohm before touching the ribbon.

## Settled from the makers' own sheets

| What | Source |
|---|---|
| Display: outline, ribbon, pins, contact side, 2.2 to 3.7 V supply, booster parts | Good Display GDEY0154D67, pages 7, 8, 22, 33 |
| J1: pads, body, 1.30 mm insertion, 0.30 +-0.03 ribbon | Hirose FH34 catalogue, pages 6, 8, 9; drawing EDC-159714-50-08, sheets 1, 2 |
| BT1, BT2: pads, heights, distance to the cell | Keystone drawing 110 rev F; catalogue page 8 |
| L1: body, electrodes, 380 mA | Murata O05E, page 74 |
| U3, U7: pads. U2, U4: pins | Bosch BMA400 page 117; Vishay 81579 page 4; TI SLYS045C table 4-1; TI DRV2605L pin table |
| M1: 8.0 across, 3.25 high, wire outlet | Vybronics VG0832013D, page 11 |
| Supply switch, crystal drive, supply capacitors | TI SLVSDW8B section 7.6; ST DS14548 table 51 and figure 13 |

## Not proven

- **Everything electrical:** display start-up, sleep current, knob reading through steel, motor strength, light link.
- **The turn of each part in the factory's file** is the usual one for its package. They place parts by the marks printed on the board and send a placement file to approve.
- **The panel** keeps every rule on JLCPCB's pages, but nobody there has looked at it yet.
- **Ribbon thickness:** the display maker allows 0.25 to 0.35, the socket maker 0.27 to 0.33. A thick one is hard to push in; try yours in a loose socket.
- **L1** saturates at 380 mA; the display maker draws a 500 mA coil. No 3 mm coil in stock does better than 430.
- **L1's pads** are KiCad's for a Taiyo Yuden coil with the same body and electrodes; Murata's sheet gives no pattern.
- **The three diodes** are a smaller type, 40 V and 1 A, than the MBR0530 the display maker draws. There was no room for the larger one.
- **The cell's smallest size** (24.2 x 4.6) is the standard's, from memory. Energizer's sheet, seen only in a search extract, says 24.3 x 4.6.
