# Column mill: files for price quotes

**These files are for quotes only. Don't order from them yet.**

The hole patterns copy usual catalog shapes for the bought parts: rails and carriages, ballscrew supports, nut housings, motors, both spindles, the motor mount and the slotted table. Makers differ by a millimeter or more. A plate cut to the wrong pattern is scrap, since the design has no tapped holes to move or fix.

So the order is:

1. Get prices with these files.
2. Buy the table and the motion parts, and measure them with calipers.
3. Correct the design, and export these files again.
4. Have someone qualified check the design, then order.

There are 17 files for 29 pieces, about 96 kg (212 lb) of metal. Every file is in **millimeters**. If a shop's page shows the front plate as anything but 400 x 91 mm (15.75 x 3.58 in), it has read the units wrong.

No hole has a thread.

## 1. Tubes: a tube laser shop

Ask for a shop that can take 6 x 6 in tube and a 3/8 in wall. Many online shops can't. The two bed tubes are mirror images, so there is one file for each.

| File | Qty | Material | Thickness | Finish | Size | Round holes in each | Measure first |
|---|---|---|---|---|---|---|---|
| `tube_bed-tube-right_qty1_A500-steel_6x6x0.250in-tube_mm.step` | 1 | A500 steel, grade B or C | 6 x 6 in tube, 1/4 in wall | Bare, deburred inside and out. Painted at home | 6.00 x 24.29 x 6.00 in (152.4 x 617 x 152.4 mm) | 38 (8 of 5.5 mm, 2 of 6.6 mm, 4 of 9.0 mm, 8 of 11.0 mm, 2 of 13.0 mm, 8 of 16.0 mm, 6 of 22.0 mm) | Y rails, feet |
| `tube_bed-tube-left-mirrored_qty1_A500-steel_6x6x0.250in-tube_mm.step` | 1 | A500 steel, grade B or C | 6 x 6 in tube, 1/4 in wall | Bare, deburred inside and out. Painted at home | 6.00 x 24.29 x 6.00 in (152.4 x 617 x 152.4 mm) | 38 (8 of 5.5 mm, 2 of 6.6 mm, 4 of 9.0 mm, 8 of 11.0 mm, 2 of 13.0 mm, 8 of 16.0 mm, 6 of 22.0 mm) | Y rails, feet |
| `tube_column_qty1_A500-steel_6x6x0.250in-tube_mm.step` | 1 | A500 steel, grade B or C | 6 x 6 in tube, 1/4 in wall | Bare, deburred inside and out. Painted at home | 6.00 x 6.00 x 30.91 in (152.4 x 152.4 x 785 mm) | 36 (28 of 11.0 mm, 8 of 22.0 mm) | Nothing bought, but it must match the other three tubes |
| `tube_riser-box_qty1_A500-steel_6x3x0.375in-tube_mm.step` | 1 | A500 steel, grade B or C | 6 x 3 in tube, 3/8 in wall | Bare, deburred inside and out. Painted at home | 6.00 x 3.00 x 17.60 in (152.4 x 76.2 x 447 mm) | 48 (18 of 5.5 mm, 8 of 6.6 mm, 8 of 11.0 mm, 14 of 16.0 mm) | Z rails, screw bearing, Z motor |

## 2. Flat plates: an online or local laser or waterjet shop

| File | Qty | Material | Thickness | Finish | Size | Round holes in each | Measure first |
|---|---|---|---|---|---|---|---|
| `flat_front-plate_qty1_A36-steel_0.500in_mm.dxf` | 1 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 15.75 x 3.58 in (400 x 91 mm) | 16 (8 of 6.6 mm, 8 of 9.0 mm) | Screw bearing, Y motor |
| `flat_saddle_qty1_A36-steel_0.500in_mm.dxf` | 1 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 10.63 x 10.00 in (270 x 254 mm) | 40 (36 of 6.5 mm, 4 of 9.0 mm), plus 1 square window | All X and Y carriages, screw bearing, nut housing |
| `flat_spacer-block_qty4_A36-steel_0.500in_mm.dxf` | 4 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 2.05 x 1.57 in (52 x 40 mm) | 4 (4 of 6.5 mm) | Nut housing |
| `flat_table-pad_qty4_A36-steel_0.500in_mm.dxf` | 4 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 7.64 x 1.73 in (194 x 44 mm) | 8 (8 of 6.5 mm) | Slotted table, X carriages and rails |
| `flat_x-nut-plate_qty1_A36-steel_0.500in_mm.dxf` | 1 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 2.68 x 3.70 in (68 x 94 mm) | 8 (4 of 6.5 mm, 4 of 9.0 mm) | Nut housing |
| `flat_table-end-plate_qty2_A36-steel_0.500in_mm.dxf` | 2 | A36 steel | 1/2 in | Bare, both faces and all holes deburred | 3.11 x 4.49 in (79 x 114 mm) | 12 (12 of 6.6 mm) | Slotted table, screw bearing, X motor |
| `flat_lifting-plate_qty2_A36-steel_0.500in_mm.dxf` | 2 | A36 steel | 1/2 in | Bare, both faces and all holes deburred. Painted at home | 10.71 x 9.53 in (272 x 242 mm) | 9 (4 of 11.0 mm, 5 of 14.0 mm) | Head parts, since their weight moves the balance point |
| `flat_nut-keeper_qty2_A36-steel_0.3125in_mm.dxf` | 2 | A36 steel | 5/16 in | Bare, both faces and all holes deburred | 3.11 x 4.49 in (79 x 114 mm) | 4 (4 of 6.6 mm), plus 4 slots | Slotted table |
| `flat_head-plate_qty1_6061-T6-aluminum_0.500in_mm.dxf` | 1 | 6061-T6 aluminum | 1/2 in | Bare, both faces and all holes deburred | 12.83 x 8.86 in (326 x 225 mm) | 34 (22 of 6.5 mm, 12 of 6.6 mm) | Both spindles, motor mount, Z carriages, nut housing |
| `flat_head-spacer_qty2_6061-T6-aluminum_0.500in_mm.dxf` | 2 | 6061-T6 aluminum | 1/2 in | Bare, both faces and all holes deburred | 1.73 x 8.19 in (44 x 208 mm) | 8 (8 of 6.5 mm), plus 1 square hole, 8.3 mm, that traps an M5 square nut | Z carriages |
| `flat_x-nut-shim_qty1_6061-T6-aluminum_0.097in_mm.dxf` | 1 | 6061-T6 aluminum | 0.097 in (2.46 mm) | Bare, both faces and all holes deburred | 1.57 x 2.05 in (40 x 52 mm) | 4 (4 of 5.5 mm) | Nut housing |

No round hole in the 1/2 in plates is under 6.5 mm. A common guide is that a laser-cut hole should be at least half as wide as the plate is thick, which is 6.35 mm here, so most laser shops should be able to cut them all without drilling. The 6.5 mm holes take M5 screws. They're loose on purpose, and the build uses washers or spacers there, so a shop shouldn't shrink them.

The lifting plates carry the whole mill on a hoist. Ask for the steel's certificate with them.

## 3. Bent parts: a shop that laser cuts and bends sheet metal

| File | Qty | Material | Thickness | Finish | Size | Round holes in each | Measure first |
|---|---|---|---|---|---|---|---|
| `bent_motor-bracket_qty3_A36-steel_0.1875in_mm.step` | 3 | A36 steel | 3/16 in | Bare, deburred. Painted at home | 4.49 x 2.52 x 1.65 in (114 x 64 x 42 mm) | 9 (4 of 5.5 mm, 4 of 6.6 mm, 1 of 38.6 mm) | Motors, screw bearings |
| `bent_belt-cover_qty1_5052-H32-aluminum_0.063in_mm.step` | 1 | 5052-H32 aluminum | 0.063 in | Bare, deburred. Painted at home | 8.93 x 3.30 x 1.30 in (226.8 x 83.7 x 33 mm) | 2 (2 of 5.5 mm) | Big spindle, motor mount, pulleys |

The shop may use its own usual bend radius if it tells you which. The holes must stay where they are after bending.

## Message to send

> Hello, could you quote these parts for a one-off machine I'm building?
>
> - The files are in millimeters. Quantity, material and thickness are in each file name and in the table below.
> - This is for a price only. Hole places may change slightly before I order, once I've measured the bought parts.
> - All holes are plain, with no threads. Please hold hole positions to 0.3 mm.
> - Please deburr both faces and every hole, inside the tubes too. No paint or coating.
> - Please cut the holes at the size drawn. If any is too small for you to cut, tell me which, and what drilling it would add.
> - Please leave the 1/2 in saddle and front plate as flat as you can, and tell me what flatness to expect.
> - Please give the price for each part, the shipping, the lead time, and any discount if I order it all together.
>
> Thank you.

Paste in only the table rows that go to that shop.

## What was checked

Each file was opened with a second, separate program. For every flat part, the outline's size and area, the number and size of its holes, and their places matched the 3D part. For every tube and bent part, the file held one sound solid with the 3D part's volume. The left bed tube is a true mirror of the right one, and parts with a quantity over 1 really are alike. No shop has seen these files, so none has confirmed that it can make them.
