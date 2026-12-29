# Ordering the circuit boards from JLCPCB

You order **five panels and have two of them fitted with parts**. A panel is a frame with two boards in it. That makes **four working boards**, and six bare ones left over. Two fitted panels is the fewest they accept.

**No board from these files has ever been made.** Stock and prices are from 2026-12-28.

## Before you order

1. Print `print_check.pdf` at 100 per cent. Lay a real display, cell, socket, spring and motor on it. Sheet 3 matters most.
2. Have the desk watch working first.
3. On the order page, look at the stock of the two scarce parts: U1 (C22459164, 16 left on 2026-12-28) and U3 (C437655, 220 left). If U1 has run out, its twin is C22445363, STM32U073KCU6, or have them order either one through "Global Sourcing". Any other part that is short: stop, and ask.

## Files to upload, all in this folder

| Where they ask | File |
|---|---|
| Gerber file | `gerbers.zip`: the whole panel, drill holes included |
| BOM | `bom_jlc.csv` |
| CPL | `cpl_jlc.csv` |

The second board's parts have 200 added to their numbers: C1 there is C201. Their rules want every name once.

## What to click

I could not open the order page itself, so its words may differ a little.

| Setting | Choose |
|---|---|
| Material, layers | FR-4, **4** |
| Size | **87 x 72 mm**. That is the panel |
| Quantity | **5** |
| Different designs | 1 |
| Delivery format | **Panel by Customer**, 2 columns, 1 row, no V-cut. Not "Panel by JLCPCB" |
| **Thickness** | **0.8 mm** |
| Colour | Green |
| Surface finish | ENIG (gold) |
| Copper | 1 oz outside, 0.5 oz inside |
| Smallest via | 0.2 mm hole, 0.45 mm across |
| Via covering | Tented |
| Outline tolerance | Precision, 0.1 mm, if they offer it for this size. The steel is only 0.3 from the board at 6 o'clock |
| Mark on the board | Order number at a specified place. The panel has JLCJLCJLCJLC on its frame for it |
| Assembly | On. Type **Standard**. Side **bottom**. Quantity **2** |
| Edge rails, fiducials, tooling holes | Ours: "added by customer" |
| Remark | "The top side has no parts. Please support the whole panel from below when printing paste." Each board hangs by two tabs, so one corner is free |
| Confirm parts placement | **Yes, and do not confirm automatically**. Otherwise it goes ahead by itself after 72 hours |
| How to pay | "Review Before Payment" if they offer it: they check the files and fix the price first |

It has to be Standard: U3 BMA400 cannot go through their Economic line ("Standard Only" on its part page).

## After you order: check the placement

They e-mail you when the **parts placement file** is ready. That file is what gets built. The picture on the order page is not, and may show parts turned. They go by the marks printed on the board, which are right. Open the bottom side next to sheet 4 of `print_check.pdf` and look at **both boards**.

| Part | Must be |
|---|---|
| U1 STM32U083KCU6 | Pin 1 at the top left, 12 o'clock up |
| U2 TMAG5273A1QDBVR | Pin 1 at the top left, 12 o'clock up |
| U3 BMA400 | Pin 1 at the top right, 12 o'clock up |
| U4 DRV2605LDGSR | Pin 1 at the top right, 12 o'clock up |
| U5 TPS22917DBVR | Pin 1 at the bottom left, 12 o'clock up |
| U6 TPS22917DBVR | Pin 1 at the top left, 12 o'clock up |
| U7 TEMT6000X01 | Pin 1 at the left, 12 o'clock up |
| J1 display socket | Mouth towards 6 o'clock, down. The row of 24 legs on the upper side |
| D1 diode | Stripe at the top |
| D2 diode | Stripe at the right |
| D3 diode | Stripe at the bottom |
| Q1 transistor | Leg 1 at the bottom right |
| Q2 transistor | Leg 1 at the bottom right |
| Q3 transistor | Leg 1 at the bottom left |
| BT2 flat spring | Its long way from left to right |
| Everything else | Either way round is right |
| BT1, M1, BT201, M201 and the round pads | Not there. BT1 and M1 are yours to solder |

Left and right are as you see the underside. If one is wrong, answer "No, modification needed", name the part and say how it must face.

## When the panels arrive

Two tabs hold each board: **one at 12 o'clock, and one at the lower right as you see the underside**, where the motor will sit. Support the board and cut each tab with **flush cutters**, along its row of small holes. Never bend or snap them: a bent board cracks the small capacitors. No part is within 2.1 mm of a row of holes, so the cutters have room; the nearest is C2. Cut before you solder the motor on. Then trim the stubs. The holes lie 0.2 mm inside the board's edge, so what is left stays inside the outline. No tab is at the 6 o'clock edge or the ribbon notch. If a stub still sticks out, file it along the edge, not across. Wear a dust mask: the dust is glass.

## What it costs

| Item | US dollars | How sure |
|---|---|---|
| Set-up, one side | 25.56 | Read |
| Stencil | 8.21 | Read |
| Loading 26 kinds of part at 1.53 | 39.78 | Read |
| 800 solder joints at 0.0016 | 1.28 | Read |
| X-ray of U1 and U3, 8 at 1.64 | 13.12 | Read |
| You confirm the placement | 0.45 | Read |
| Packing | 0.50 | Read |
| Two fixtures | 16.42 | Read, but their page does not say if every order needs them |
| Handling fee | 14.93 | Read. By their wording it is only for orders that the Economic line could also build, and it cannot build this one. Counted here to be safe |
| **Fees together** | **120.25** | [Their fee table](https://jlcpcb.com/help/article/pcb-assembly-price), Standard column, 2026-12-28 |
| Parts they fit, for four boards | 117.30 | Read: their stock list, 2026-12-28, with the spares they add |
| Motor and side spring, four of each | 15.56 | Seen in a search extract from DigiKey, not on the page itself |
| Five bare panels, four layers, gold | 45 | **A guess, 30 to 60.** Their price page does not open here |
| **Four boards** | **about 298** | Before post, duty, displays and cells |

**BMA400 is the dear one:** 14.68 each, 59 of the sum. DigiKey had it at about 2.20. Their "Global Sourcing" can order it from there before you place this order: compare.

**Stand-in:** U1 is STM32U083KCU6 (C22459164) because LCSC had only 2 of STM32U073KCU6. Same pins, same memory, one extra block for encryption. The program runs on both.

## You solder these yourself

| Part | Why | Buy |
|---|---|---|
| M1 Vybronics VG0832013D motor | Motor with loose wires | digikey.com 9974290, seen 2026-12-28 in a search extract. LCSC C17335304 has none |
| BT1 Keystone 110 side spring | Its place decides the contact with the cell | digikey.com 4499205, same day. LCSC C238075 had 10 |

## The panel against their rules

Lengths in mm. The panel is ours, not theirs, so nothing is left to a default. Nothing on their pages forbids it.

| What | Ours | Their rule | Where |
|---|---|---|---|
| Panel, short side | 72 | 70 or more | assembly page |
| Panel, long side | 87 | 70 or more | assembly page |
| Between boards | 2 | 1.6 to 2 | limits page, "Mouse bites Panel" |
| Rails, the one between the boards too | 5 | 5 or more | limits page, "Mouse bites Panel" |
| Tab at its narrowest | 5 | 5 or more | limits page, "Mouse bites Panel" |
| Small holes, across | 0.6 | 0.5 to 0.8 | limits page, "Mouse bites Panel" |
| Small holes, between | 0.27 | 0.2 to 0.3 | limits page, "Mouse bites Panel" |
| Tooling holes, across | 2 | 2 | limits page, "Mouse bites Panel" |
| Round marks, across | 1 | 1 | limits page, "Mouse bites Panel" |
| Round marks, from the panel edge | 3.85 | 3.85 | limits page, "Mouse bites Panel" |
| Different designs in the panel | 1 | 1 to 10 | ordering instructions, 14 |

No V-cut anywhere. Pages: [limits](https://jlcpcb.com/capabilities/pcb-capabilities), [assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), [ordering](https://jlcpcb.com/help/article/instructions-for-ordering), all read 2026-12-28.

## The board against their limits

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
| Copper areas to board edge | 0.508 | 0.2 | +0.31 | routed edge |
| Nearest track, pad or via to board edge | 0.25 | 0.2 | +0.05 | track on F.Cu, VBUZZ |
| Height of lettering | 1 | 1 | +0.00 |  |
| Line width of lettering | 0.15 | 0.15 | +0.00 |  |
| Board thickness | 0.8 | 0.4 | +0.40 |  |

The motion sensor's pads and the lettering sit on the limit, not under it. 179 vias a board. They advise 1.0 round chips with hidden joints, for easy repair; C22 is 0.50 from U3. That is advice, not a limit.

Copper areas stop 0.51 from the edge on every layer, and 1.0 or more at the tabs. These tracks, pads and vias are nearer than 0.5: track on F.Cu (VBUZZ) 0.25; via (GND) 0.28; via (VBAT) 0.28; pad of U2 (GND) 0.30; pad of U2 (VBAT) 0.30; track on B.Cu (MOTOR_N) 0.30; track on B.Cu (SCL) 0.33; track on F.Cu (SDA) 0.33; via (VBUZZ) 0.33; pad of C21 (GND) 0.34; pad of C21 (VBAT) 0.34; track on B.Cu (VBAT) 0.35; track on B.Cu (VBUZZ) 0.35; track on B.Cu (GND) 0.38; pad of BT1 (VBAT) 0.40; pad of U6 (BUZZ_SLOW) 0.40; pad of U6 (VBUZZ) 0.40; pad of U7 () 0.40; pad of R7 (GND) 0.42; pad of C29 (GND) 0.44.
