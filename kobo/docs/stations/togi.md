# togi 研ぎ: sharpening

One neglected plane iron (57 mm) and one 24 mm chisel, one 1000/6000 waterstone, a small hammer, an anvil and the plane's own body. It stands before the first cut, stage 0, and lets the player do step 0 of `data/process.json` by hand.

Labels: **S** on a page somebody opened. **S-snip** seen only in a search result. **C** calculated. **E** our own estimate.

## What is done by hand

| Tool | The hand | Success | The honest way to fail | The mend |
|---|---|---|---|---|
| `togi_flat` | Wet the stone, draw the grid, press the diamond plate down and rub in circles. Let go: the plate lifts and shows what pencil is left | The last mark in the middle goes | Rub it dry, or skip it: the edge comes out round | Water. Flatten and hone again |
| `togi_ura` | Slide the blade under a hammer that stays where it is. Tap, or hold and slide. Then rub the back on the 6000 | Half a millimetre of bright flat from corner to corner | Hit the bright steel, or hit hard: the blade cracks | Undo, or grind it back for two hours |
| `togi_hone` | Press close behind the edge and draw to and fro. Then draw the thumb out over the edge, or hold the edge to the lamp | The thumb catches at all 15 places | Fingers too far back, too fast, dry, or stopping too early | Fingers forward, slower, water, back to the 1000 |
| `togi_burr` | One trip on the back, turn it over, one trip on the bevel, lighter each time. Then the lamp, then pine end grain | The white line goes black, and the pine comes off whole | Press over 20 N on a long burr: it tears | Undo, or raise a new burr |
| `togi_dai` | Tap the head of the iron, the end of the body, the chip breaker. Look along the sole. Pull a shaving | It lies on a printed page and you read through it | Skewed, too deep, too fine, chip breaker over the edge | Tap it back, or back to the stone |

Nothing hidden is told. The bench does not show how far the burr has come. The thumb has to find out, place by place.
The white line and the nick are drawn 30 times too wide, and the iron along the sole 20 times too tall. The paper says so.

The bench says each danger once, when it comes up: safety glasses before the first peck, never a fingertip on the sole once the iron stands out, both hands behind the edge at the pine, the body out of the line of the pull. The thumb can only move out over the edge. There is no way to run it along.
On a phone the small notes of the mentor go into the tray, because the note card would cover the edge or the shaving it speaks of.

## Numbers and their basis

All of them are in `sim/include/kobo/st_togi.h`, each with its label. The ones that matter most:

| What | Value | Basis |
|---|---|---|
| Bevel, bed | 28°, 38° | E inside 27.5 to 30 (S-snip); S-snip, Hunter says about 39 (S) |
| Where the hard steel ends | 4.26 mm from the edge | C, 2.0 / sin 28°. The 2.0 is E |
| Steel to take off | 4 µm for each µm of worn strip | C from Beach (S-snip) |
| Steel a stroke, 1000 and 6000 | 0.25 and 0.05 µm at 30 N | E |
| Edge after the 1000 and the 6000 | 0.7 and 0.2 µm | S-snip and C |
| Thinnest shaving that starts | 5 + 3w µm | E, fits two points |
| Wear | 0.067 µm a metre in Douglas fir, by the root of the hardness | C from Beach (S-snip); the root is E |
| Hammer energies | 0.05, 0.12, 0.25 J | C for the first, E for the limits that crack |
| All shop minutes | about 17 for the first iron with both stones, about 5 for the chisel | E |

## Where this differs from the specification, and why

- **The bevel remembers its last 20 µm of steel exponentially**, not by `min(1, dh/20)`. The page sends many small moves, and ten small ones must come to the same as one long one. Table rows 7 and 14 then read round 0.96° instead of 1.0° and camber 53 µm instead of 50.
- **A pass leaves at least 0.05 µm of burr for each newton** (E). Otherwise "lighter each time" would be only a saying. Above 20 N the burr never goes, which is what the guide says under "the burr is there again every time". Row 9 comes out the same.
- **There is no slider for the tilt of the hands.** Where the fingertips press decides it: within 40 mm of the edge the blade seats itself, further back the weight is on the heel (E). Haste does the rest. A bevel steeper than its own angle can therefore not be asked for. "Set the angle with a guide" mends a round or thin bevel in 40 minutes (E).
- **Pressure is fixed at 30 N on the bevel**, because in these laws it changes only the time. It is a slider where it matters, on the burr.
- Water lasts 80 strokes, not 40. One trip counts as 12 strokes, not 10. One rub on the plate is 200 mm, not 400. The 6000 side starts 36 µm hollow, not 60, because it wears a third as fast. All E, for the pace.
- The plate covers the whole stone, as a real one does. So the pencil is seen when the plate lifts, not while it rubs.
- Left and right change places when the iron goes into the body, because it goes in with its bevel down.

## What the old benches should read

Through `carry('togi.<name>', neutral)`. `results()` is null until one edge has been finished, and then the neutral values hold. A tool that has not been sharpened keeps its neutral value.

| Name | Neutral | Meaning | Who should read it, and what changes |
|---|---|---|---|
| `iron` | 1 | Share of a 0.05 mm cut that the plane iron really takes, 0.1 to 1 | `Bench::plane` reads it already: the cut is multiplied by it |
| `chisel` | 1 | The same for the chisel | The brace carving reads it already. `Neck::pare` and `Neck::carve`: multiply the cut |
| `ironW`, `chiselW` | 0 | Worn strip in µm. 0 means a borrowed, sharp tool | Better than `iron` once a bench can call `edge::bite(t, w)` from `st_togi.h`. If it is 0, do not call it. `Cut::shoot`, `Cut::planeSide`, `Bench::plane`, `Neck::trueBoard`: `cut = bite(cut, w)`. When nothing comes off, say "The iron skates. It is too dull for a shaving this fine." |
| `drag` | 1 | Effort compared with a perfect edge | Every bench that uses the plane: rumble and pitch. Above 1.4 the hiss loses its body, above 2 it is a dull scrape |
| `bond`, `chiselBond` | 1 | Strength of a glue face cut by this edge, 0.7 to 1. How much is really lost is not known. Say "weaker", never a figure | `Cut::press` (seam) and the feet of the braces: multiply the strength |
| `nick`, `nickAt` | 0, 0 | Depth in µm, and its place in mm from the middle of the iron | `Bench::plane`: a ridge `min(nick, cut)` high along each stroke |
| `width` | 1 | Share of the iron's 57 mm that cut in the last good shaving | `Bench::plane`: width of the stroke |
| `out` | 0 | How far the iron was set out, mm. 0 means not set by hand | The plane's slider could start there |
| `gap` | 0 | Chip breaker to edge, mm. 0 means not set by hand | `Bench::plane` in wood that rises toward the blade: `edge::tear(cut, w, gap, a)` |

**Wear does not come back.** A station has a core of its own, so planing on another bench does not dull this iron. "Plane a whole top with it" does that here: 242 m of spruce (C). To close the circle, an old bench would have to send its metres and its wood to `edge::wear`.

`data/process.json`, step 0, for whoever owns it: "Most first-build tear-out is a dull edge" could not be confirmed. Better: "A dull edge skates, crushes the spruce and makes tear-out worse." Its hazard line does not fit sharpening, where the fingertips press close behind the edge. Add: "Never run a finger along the edge."
`docs/BOM.md` names a stone 50.8 mm wide and a 50 mm plane, while the CAD iron is 57 mm. The stone here is 66 mm wide. The list also lacks a flattening plate, a light hammer, a steel block and oil.

## Not done, or not known

- The sole of the plane is not worked. A shaving is taken to be as thick as the iron stands out, which holds only for a well kept sole.
- Fitting the chip breaker to the back, and fitting the body to the iron, are only in the guide.
- The small plane and the two other chisels are not drawn. "Sharpen the other tools the same way" charges 30 minutes once both edges are sharp.
- Unknown, and nowhere claimed: how much strength a glue line loses to a dull blade, the energy that cracks a kanna iron, the real force on a stone, wear in rosewood and ebony.
- No sharpener has tried this bench yet.

## Tests

`sim/tests/test_togi.cpp` holds the table of the specification and more: small and large steps, saves cut off at every place, nonsense in a save, empty, half done and overdone. Row 28, nothing changes for a player without an edge of their own, is held by `results()` being null and by the other test files.
`scratchpad/team/bin/play_togi.js` plays the bench by mouse, one finger and controller.
