# Ordering five boards from JLCPCB

Made by `build.py` on the numbers in `stock.csv` (2026-12-28). **No board from these files has ever been made.** Do the paper check first, every time.

## Before you order

1. Print `print_check.pdf` at 100 per cent. Lay a real display, cell, socket, spring and motor on it. Sheet 3 is the one that matters most.
2. Run `python3 stock.py` and then `python3 build.py`. That refreshes stock and prices, and swaps in the stand-in for anything that has run out.

## Upload

| Where they ask | File |
|---|---|
| Gerber file | `gerbers.zip`, drill file inside |
| BOM | `bom_jlc.csv` |
| CPL, or pick and place | `cpl_jlc.csv` |

## What to click

| Setting | Choose |
|---|---|
| Material, layers | FR-4, **4** |
| Size | Filled in for you: 32 x 37.65 mm |
| Different designs, delivery | 1, single board. For Standard assembly let them add the panel and rails |
| Quantity | 5 |
| **Thickness** | **0.8 mm**. The case is drawn for it. See "Two ways" below |
| Colour | Green |
| Surface finish | ENIG with Standard assembly. Lead-free HASL with Economic: it is all they offer there |
| Copper | 1 oz outside, 0.5 oz inside |
| Smallest via | 0.2 mm hole, 0.45 mm via |
| Via covering | Tented |
| Mark on board | Remove, or "specify a place" |
| Assembly | On. **Side: bottom** |
| Confirm parts placement | **Yes** ($0.45). They wait for your answer before soldering |

## Two ways to have it assembled

Their [assembly page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) lists which boards the cheap line takes. I read it as: four layers only at 1.0 mm or more, green, HASL. The layer column did not load here, so the order page has the last word.

| | Standard, 0.8 mm | Economic, 1.0 mm |
|---|---|---|
| Fits the case as drawn | Yes | Only if the case gives up 0.2 mm: the cell's gap to the board goes from 0.73 to 0.53. The flat spring is 1.04 free, so it still works |
| Smallest piece | 70 x 70 with rails, so a panel of four boards. They can make it | One board |
| Fewest you can have fitted | 2 panels | 2 boards |
| Assembly fees for five | $109 | $65 |

Both use the same files. **I would take the Economic way** for the first boards, and have only two of the five fitted: the first one always teaches something. The case must be told first. A 1.0 board also puts the knob sensor 0.2 further from its magnet, about a tenth less field.

## Limits and margins

Their limits, read on 2026-12-28 from [their page](https://jlcpcb.com/capabilities/pcb-capabilities). Lengths in mm.

| What | This board | Their limit | Margin | Note |
|---|---|---|---|---|
| Track width | 0.15 | 0.09 | +0.06 | multilayer, 1 oz |
| Gap between tracks | 0.127 | 0.09 | +0.04 | multilayer, 1 oz |
| Via hole | 0.2 | 0.15 | +0.05 | they prefer 0.2 or more, and so do we |
| Via size | 0.45 | 0.25 | +0.20 | 0.2 holes in a via under 0.45 cost extra; ours are 0.45 |
| Ring of copper round a via hole | 0.125 | 0.05 | +0.07 | their via row: 0.1 more than the hole across, 0.15 preferred |
| Via hole to track | 0.252 | 0.2 | +0.05 |  |
| Via hole to copper on inner layers | 0.275 | 0.2 | +0.08 |  |
| Hole to hole | 0.383 | 0.2 | +0.18 |  |
| Pads of different nets | 0.177 | 0.15 | +0.03 |  |
| Smallest pad side | 0.25 | 0.25 | +0.00 | the motion sensor |
| Solder mask bar between pads | 0.177 | 0.1 | +0.08 | green |
| Copper to board edge | 0.25 | 0.2 | +0.05 | routed edge |
| Line width of lettering | 0.15 | 0.15 | +0.00 |  |
| Board thickness | 0.8 | 0.4 | +0.40 |  |

The motion sensor's pads and the lettering sit on the limit, not under it. Everything else has room. 179 vias.

## Price for five

| Item | US dollars | From |
|---|---|---|
| Assembly fees, Standard (Economic) | 108.92 (65.00) | [Their fee table](https://jlcpcb.com/help/article/pcb-assembly-price), read 2026-12-28: set-up, stencil, 26 kinds of part of which 12 "extended", 1000 joints, X-ray of U1 and U3, placement check. Standard also has fixtures and packing |
| Parts they fit | 141.33 | LCSC prices in `stock.csv` |
| Parts you solder: motor, side spring | 19.45 | DigiKey |
| Bare boards | about 8, and about 18 more for ENIG | **Not read by me.** Their quote page is blocked here; figures quoted by another site |
| **Together** | **about 296** (about 234 the Economic way) | before post, duty, displays and cells |

**BMA400 is the dear one:** $14.68 each here, $73 of the sum above. DigiKey listed it at about $2.20. Their "Global Sourcing" can order it from DigiKey or Mouser for you before you place the assembly order: compare.

**Stand-ins in this order**, because LCSC had too few:
- U1: STM32U083KCU6 (C22459164, 16 in stock) instead of STM32U073KCU6. Same pins, same memory, one extra block for encryption.

## Not fitted by the factory

| Part | Why | Buy |
|---|---|---|
| M1 Vybronics VG0832013D motor | Motor with loose wires | digikey.com 9974290, seen 2026-12-28 in a search extract. LCSC C17335304 has none |
| BT1 Keystone 110 side spring | Its place decides the contact with the cell | digikey.com 4499205, same day. LCSC C238075 had 10 |

TP1 to TP14 are bare pads. If the site lists them, choose "do not place".

## Check in their preview

Open the bottom side and hold sheet 4 of `print_check.pdf` next to it. **The turn of each part in `cpl_jlc.csv` is my best guess.** Their own drawings of the parts could not be opened from here. A wrong turn is easy to see and to correct there, and ruins the board if missed.

| Part | Must be |
|---|---|
| U1 STM32U073KCU6 | Pin 1 at the top left, board upright, 12 o'clock up |
| U2 TMAG5273A1QDBVR | Pin 1 at the top left, board upright, 12 o'clock up |
| U3 BMA400 | Pin 1 at the top right, board upright, 12 o'clock up |
| U4 DRV2605LDGSR | Pin 1 at the top right, board upright, 12 o'clock up |
| U5 TPS22917DBVR | Pin 1 at the bottom left, board upright, 12 o'clock up |
| U6 TPS22917DBVR | Pin 1 at the top left, board upright, 12 o'clock up |
| U7 TEMT6000X01 | Pin 1 at the left, board upright, 12 o'clock up |
| J1 socket | Mouth towards 6 o'clock, down. The row of 24 legs on the upper side |
| D1 diode | Stripe at the top |
| D2 diode | Stripe at the right |
| D3 diode | Stripe at the bottom |
| Q1 transistor | Leg 1 at the bottom right |
| Q2 transistor | Leg 1 at the bottom right |
| Q3 transistor | Leg 1 at the bottom left |
| BT2 flat spring | Its long way from left to right |
| Everything else | Either way round is right |

"Left" and "right" are as you see the underside.
