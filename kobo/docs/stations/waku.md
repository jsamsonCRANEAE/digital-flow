# waku 枠: the rim

Two bent sides become one frame: blocks, edges planed to the line, cloth across the grain, linings under clothes-pegs, pockets for the brace ends. The first four tools stand before the dish, stage 7, steps 0 to 2 of `data/process.json`. The pockets stand after the dish and before the clamps, step 4, because a pocket cut before the dish has the wrong depth.

Labels: **S** on a page somebody opened. **S-snip** seen only in a search result. **C** calculated. **E** our own estimate.

## What is done by hand

| Tool | The hand | Success | The honest way to fail | The mend |
|---|---|---|---|---|
| `waku_block` 受 | Pull the nut of the spreader round until the light at the waist is gone. Rub each block on the paper in the mould. Saw, chop and pare the neck slot to a gauge. Set the blocks on the line, brush on glue, nip every clamp, tap the neck block square, tighten | The pencil goes from the whole face, the gauge drops in with a knock, beads run down both edges | Screw on after contact: a bruise, then a crack. Long rubs: the block rocks. One clamp alone: the block walks. A flat face: the joint will not hold | Undo, or another side. Short rubs. Let go and wipe. Saw it out |
| `waku_trim` 削 | Press on the edge and plane along it. The plane turns with the hand, the mould turns over for the back edge | The same sliver of wood above the white line all the way round | Uphill with a thick shaving: it crackles, then a splinter tears below the line. Too deep: the whole edge has to follow | Glue the splinter down. Bring the rest down |
| `waku_tape` 布 | Press on the pot and hold until the cloth is dark, carry it to its mark, let go. Then the thumb, from the middle outward | The last blister pops out at the end and the weave stands dark and even | Too short in the glue, thumb inward, or more than 90 seconds: air or jelly | Off with the warm rag |
| `waku_pinch` 挟 | Pull the saw in the mitre box until the sound goes soft, eight times. Set the height with a bank card, brush on glue, go along the edge and a peg bites every 24 to 25 mm | Each peg clicks, and the light behind the strip goes out | Let go early: the strip snaps at the waist. Saw on: it falls apart. No peg at an end or at the waist: a gap | Butt the break and peg both sides. Damp the waist. Thin glue in the gap. A strip on top |
| `waku_pocket` 欠 | Saw down both pencil lines, push the chisel from the inside toward the side, lay the plate on | The plate falls home with one knock and no light shows | Below the saw cuts: the next block breaks. A heavy push: through the side. Too deep: the end hangs | Glue the block back. A shaving on the floor |

After eight slots, one lining, one side of cloth or two pockets the player can let the rest follow "the same way". It copies their own mean, scatter and faults, and the clock runs.

The bench says each danger once, when it comes up: fingers out of the clamps, the hand behind the saw, the sharp edge, the hot pot, strips held with a block and dust, never a hand behind the chisel.

Drawn larger than life, and the paper says so: the light at the waist, and the light under the square. The light in a joint and under the plate is drawn wider than it is too. Read the number, not the width.

On a phone the warnings stand in the tray before the first touch, because the card would cover the work. Plain good news stands only on the slip there.

## Numbers and their basis

All of them are in `sim/include/kobo/st_waku.h`, each with its label. The ones that matter most:

| What | Value | Basis |
|---|---|---|
| Curve of the side behind the blocks | 0.395 and 0.488 mm | C from the outline |
| Glue | full strength to 0.15 mm of film, none at 0.5; open 5 minutes, dead at 12 | S and C, as in `Body.h` |
| Pressure for a thin line | 0.86 MPa, so 5.2 and 7.0 kN on blocks as high as the sawn side | S, that mahogany counts as medium is E |
| One bar clamp by hand | 3 kN | S |
| Depth between the finished lines | 80.5, 96.4, 99.5 mm | C |
| Splinter uphill | 4 (bite − 0.1) × slope / 4° mm | E |
| Marks for the cloth | 110, 225, 325, 440, 555, 635 mm, so a crack runs 97 mm at most | C |
| Skin of the lining | 0.4 mm; it breaks at a strain of 1.25 % dry and 2.75 % damp | S and C, the bending length is E |
| Clothes-peg | 20 N | E. We found no measurement |
| Lining above the side | 0.5 to 1.0 mm | C from the slope of the domes |
| Pocket | as deep as the brace end is high, 0.8 mm short of the side | S-snip for the 0.8, the rest C |
| Brace ends | 2.2 to 2.8 mm high by seed, meant to be 2.5 | E |

## Where this differs from the specification, and why

- **One stroke for four.** The sole always rests on the uncut wood ahead, so repeating the law four times at one place takes nothing more. While over 1.2 mm stand above the line, a pass takes up to four bites at once, and the clock is told.
- **Both sides turn by turn.** Within 75 mm of the neck and the tail the sole rests on the other side. The chart shows the hump that is left.
- **A nick** is the depth of a splinter below the finished line, and never less than nothing. On an edge that is already too low it counts from the edge.
- "Even" also asks for less than 0.8 mm left, not only for waves under 0.5. A rough edge with 5 mm on it is even too.
- The top edge has no spare wood at the waist (s 321). There the line is met exactly, and the target of 0.2 to 0.5 holds for the rest.
- **The four strips lie side by side and are cut together**, as the guide says. So 107 slots are booked at 12 seconds, about 21 minutes, not 428.
- Pegs within 15 mm of a block stand against the block.
- A peg put on in the first minute is pulled down by 0.2. Set with the card at 0.75 that still leaves 0.55, which is good. It matters for whoever sets the strip lower.
- A pocket that stops more than 0.9 mm short of the side counts as uncut, because the brace end reaches to 0.9. The floor is kept in steps of 0.5 mm.
- The slot in the neck block has laws of its own (E): 24.4 deep to a line, pared by 0.1 or 0.28 at a push, a gauge of 19 mm that enters from 19.0 and rattles over 19.4.
- Cutting the cloth to length, masking tape, the bevel of the linings, marking the pockets and measuring the brace ends are done for the player. The guide says so.
- Once the side touches the mould the same hand turns the nut only a third as far (E), so that the stop can be felt. It still bruises 0.5 mm and cracks 1.5 mm past contact.
- Thin glue mends a gap up to 4 mm. A strip that has sprung further off has to come off.
- The first gap at the waist comes from the seed, 0.8 to 1.6 mm. `Strip::gap()` of the player's own bent side is not read yet.

## What the old benches should read

`results()` is null until something is finished: a block glued and dry, an edge planed, cloth dry, all four linings, or all pockets of one plate. A part that is not finished gives its neutral value. Read them as `carry('waku.<name>', neutral)`.

| Name | Neutral | Meaning | Who should read it, and what changes |
|---|---|---|---|
| `edge` | null | `[top, back]`, 240 stations each in mm: what stands above the finished line before the dish, side or lining, whichever is higher | `Body::side[f].e[i] = edge[f][i] / 1000` in place of the seeded waves, before the first turn of the dish. Do **not** subtract the lowest value: `fit().drop` then gives the true depth by itself. Null: the seeded edge, as today |
| `lining` | null | the same for the lining's own top alone | When a plate is glued: `w = rim::wide(f, i, lining[f][i], e)` with `e` the sanded edge in mm |
| `hold` | null | how well the lining holds at each station, 0 to 1. At the blocks, their bond | `Plate::rimAt[i] *= rim::factor(w, hold[f][i], ledge)`. `ledge` is heri's ledge. This is heri's own factor, widened: **use one of the two, not both** |
| `propTop`, `propBack` | null | for each brace end `[station, prop, air, torn]` in mm. 6 for the top, 8 for the back | `Body::press`: raise the rim by `prop / 1000` at that station and its two neighbours, in place of `STUB`. The two finger braces that `Body::land` also counts have no pocket here; count them as 0. Do not charge the 38 minutes of `cutPockets` again |
| `pocket` | [false, false] | every prop of that plate is 0.1 or less | `Body::side[f].pocket`. False with `propTop` null: the button `cutPockets`, as today |
| `square` | 0 | mm that the foot of the neck face stands out over 80 | `Neck::gap0 -= 3.59 * square / 1000`, that is 287.4 / 80 (C). Minus: a foot that stands out tips the neck forward, so its line falls at the saddle, just as wood pared off the foot of the heel lifts it |
| `mw` | 19.1 | width of the slot in the neck block, mm | kasagi's tenon |
| `stand` | 0 | mm the side still stands off the mould at the waist | heri's `over[f][i] += stand cos²(π (s − 314) / 240)` within 120 mm of the waist (E shape) |
| `off` | [0, 0] | neck block and tail block off the centre line, mm | a line on the card |
| `bond` | [1, 1] | strength of the two joints | Under 0.6 the mentor should send the player back. We have no law for how such a joint fails over the years, and do not pretend to |
| `run` | null | mm a crack could run before it meets cloth or a block | a line on the card. Null: a dash |

`rim::wide` and `rim::factor` are in `st_waku.h`. It includes `Body.h`, so move them into `Body.h` when they are used there. Depth and pitch: 1 mm less depth raises the air note by about 0.54 % (C). Claim no change of tone from lining, cloth or blocks.

`data/process.json` and the shopping list: step 7.1 names a cam clamp, which is too weak for the glue maker's pressure. Use screw bar clamps. Step 7.3 names the side supports after the linings; they go under them. One strip takes 28 pegs, and the list has 24 clamps. The CAD of the finished guitar draws the grain of the linings upright (`uv='z'` in `blender/guitar.py`); it runs along the strip. Its linings start 38 from the centre, the neck block ends at 34. The back braces there stop 9 mm inside the outline and do not reach the lining.

## Not done, or not known

- The bolt holes and the groove for the truss rod are drawn or told, not worked. The square is a drawing on the paper, not a tool on the bench.
- The edge is taken to be planed square. A leaning edge is only in the guide.
- Plywood for the tail block, wooden side supports and slots facing the side are only in the guide.
- Unknown, and nowhere claimed: the grip of a clothes-peg, how far a splinter runs, how proud builders really leave a lining, how much stiffness a lining adds, whether cloth or wood stops a crack better.
- No luthier has tried this bench yet. The kanji should be read by a Japanese speaker.

## Tests

`sim/tests/test_waku.cpp` holds the table of the specification and more: a careful rim from first to last, saves cut off at 400 places, nonsense in a save, empty, half done and overdone. `scratchpad/team/bin/play_waku.js` plays the bench by mouse, one finger and controller.
