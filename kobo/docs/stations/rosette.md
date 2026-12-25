# The rosette: notes from the builder

For whoever puts the stations together. Not shown to the player.

## What can be done by hand here

| Tool | By hand |
|---|---|
| `rosette_circle` 円 Circle | Drive the pin, wipe on shellac, set the outer and the inner circle, turn the blade round, score both walls quarter by quarter. Once a groove is 0.5 mm deep everywhere it can be followed by itself. A marked wall can be cut wider for one more strip |
| `rosette_clear` 渫 Clear | Push a 6 mm chisel along the channel, choose the shaving, find out which way round the fibres comb, read the depth gauge by holding still. A floor that is too deep can be filled with spruce and cut again |
| `rosette_ring` 環 Ring | Choose the wood, cut the two circles in a 3 mm leaf (every rule turns round), tape it face down, plane its back until the ring drops out, lift it, bend four strips in one after the other, shave the edge, try it, shave again. A broken ring can be turned so that the fretboard hides the break, or cut again |
| `rosette_inlay` 嵌 Inlay | Rehearse, brush, strips, ring, paper, press the block and hold it, set four bowed bars, wait for the night. A ring that jams can be pulled out wet, or hit |
| `rosette_flush` 均 Flush | Plane, scraper, hard block or soft pad, round the ring or across it. Wait for the third day. Close your eyes and feel for the step |

Every tool can also be worked with the red button alone, so a player who only presses Y on a controller gets a sound rosette. At the chisel that button makes a short stroke each way at the top, the way that digs first and the way that combs last, and then goes on like that. After a jam it does not lead back into the same jam: it goes to the ring first, until the ring has the play that the player's own pace needs.

**With each kind of hand.** Mouse and one finger draw on the work itself. With a controller the arm, the chisel and the brush follow the stick at a fixed radius (`keep` in `grip`; without it the tilted view turns the circle into an ellipse, and the chisel leaves the channel). The two walls of the channel are chosen with a button there.

## Numbers

The specification's table, all 29 cases, is in `sim/tests/test_rosette.cpp`. S: on a page we opened. S-snip: seen only in a search extract. C: calculated. E: our estimate.

| Figure | Basis |
|---|---|
| Channel 55.0 to 65.0 mm radius, 1.5 mm deep, scored to 1.8 | E as a design; depth S-snip, four makers near 1.5, range 0.7 to 1.9 |
| One pass 0.40 mm in spruce at a steady hand, less in harder wood and as the groove deepens | E. At three quarters pressure it is `Cut::PASS` |
| Which way the grain pulls the blade: `-dir * sin(2 phi)` | C. Agrees with three makers, S-snip |
| Drift 0.30 mm at a steady hand where the cut runs along the grain, 0 once the groove is 0.5 mm deep | E for the size |
| Chips over 0.5 mm a pass, halved by shellac | E. Sealing the face: S, Luthiers Forum p=671095 |
| Pin wears its hole 0.010 mm a lap in spruce, a tenth of that in the board | E |
| The chisel dives by length times fibre slope, at most over 20 mm, not at all with a shaving of 0.1 mm | C for the geometry, E for the limits |
| Walls tear 4 mm for each millimetre of floor below the score, where the wall crosses the grain | E |
| Purfling strip 0.508 x 2.38 mm | S-snip, parts list |
| Ring breaks at sigma w t^2 / (6 x 60 mm), 0.42 N for walnut | C from the Wood Handbook's 4.8 MPa. Koa, maple and rosewood: E, scaled by density |
| Strain of one strip 0.46 %, of two together 0.92 %. Breaks between 0.75 and 0.92 % | C, and bending_physics.json (S-snip there). The top of the range is cut from 1.0 to 0.92, so two together always break |
| Swelling 0.20 mm, time constant 60 s | C on E; one builder waits a minute "for maximum expansion", S p=437227 |
| 11.3 kN for each mm of interference; a person gives 400 N; 1500 N cracks the floor | C on E, E, E |
| 15 s a piece if rehearsed, 25 s if not, 20 s for the brush | E |
| Open time: full strength to 300 s, none at 600 s | S for 4 to 6 minutes, Titebond; E for the slope |
| Bowed bar 600 x 22 x 7 mm: 207 N. Four give the 800 N that count as full | C from Euler's formula with 12 GPa for ash; 800 N is E |
| Glue line that shows: half of the play over 0.10 mm, plus marks and torn wall | E |
| Damp: the ring stands 0.08 mm x exp(-hours / 16) too high | C for the 0.08, E for the 16 h |
| Give of scraper, hard block and soft pad 0.025, 0.008 and 0.120 mm; 0.010 and 0.003 mm a stroke | E, no measurement found |

### Where the core differs from the specification, and why

- **The chisel takes its shaving from the highest wood under its edge.** The specification adds the bite to each 2 mm cell. A straight 6 mm edge cannot do that: it cannot cut a low spot before it has cut the high ones beside it. With one cell the two laws are the same.
- **"Go round like that" takes off one even layer.** The hand skims where the floor is already that low. Without this the place of the first trial stroke would always end as a pit.
- **The ring sinks as hours pass, also after it was levelled.** The specification gives only the final step. Kept as a running height, a ring that was flush on day one lies 0.017 mm low on day three, and a plane set fine can bring the face down to it.
- **The gauge reads in steps of 0.05 mm** instead of being wrong by up to 0.05 mm. A reading that contradicts the rank would only look like a fault in the game.
- **The clock of the glue-up** counts the seconds of each act, as specified, and also real seconds between acts, but at most 40 at a time. Nobody loses a ring to a telephone.
- **Nicks in the ring's edge** count toward the glue line. Shaving the ring to fit takes nicks off with it, half of the shaving on each edge.
- **A wall can be cut wider** once, by exactly one strip. The specification names this rescue; here it can be done.
- **What stands highest after the glue-up** is the strips, or the ring if it was left thicker than the strips are tall (2.38 mm). The specification has one figure for both.
- **Play under 0.15 mm** counts as "shave once more" for the red button. The specification calls 0.10 to 0.15 neither right nor wrong. It is enough only for a rehearsed hand that never pauses (C: 0.124 mm lasts 95 s, 0.147 mm lasts 145 s).
- **Undo inside the glue-up** works, and the bench says once that a real shop has none.
- **Fibre slope** comes from the cutting bench only if the player split their own bolt. Otherwise it is 0.010, and which way it runs is different from guitar to guitar, so it has to be found out.

## What the old benches should read

`results()` is null until the player's own ring lies in the top, glued, with no step over 0.10 mm. Lengths in metres. Rows have 72 entries of 5 degrees, clockwise from the neck side as you look at the show face.

| Name | Neutral | Who should read it, and what changes |
|---|---|---|
| `rosette.own` | false | `bench.js` reads it already: the soundboard stops drawing the shop's ring |
| `rosette.s` | 72 x 0 | `top`: start each cell near the ring at 4.5 mm less `s` |
| `rosette.left` | none | `top`, planing the inside: wood under the ring = cell thickness less `left`. Caution under 1.2 mm (E), planed through under 0.5 mm. Not checked if absent |
| `rosette.beta` | 72 x 1 | `top`, stiffness only: in cells 55 to 65 mm from the centre use `T * cbrt(beta + (1 - beta) * (1 - left / T)^3)`, in the core as `Rosette::effective`. Ageing: multiply the stress across the grain by `Rosette::stress(T, left, beta)` with the worst sector |
| `rosette.weakest` | 1 | the least of `beta`, if one number is enough |
| `rosette.wall`, `rosette.slop` | 0 | `cut`, hole: spruce between hole and ring = 55 mm less the hole's radius, less `slop` / 2, less the worst of `wall`. Caution under 3 mm |
| `rosette.ri`, `rosette.ro` | 0.055, 0.065 | the same, if a wall was cut wider |
| `rosette.step` | 72 x 0 | `neck`, fretboard end: a step over 0.05 mm within 27 degrees of the neck side holds the end up by as much |
| `rosette.rest` | none | `last`, sanding and shellac: under 0.2 mm the strips break up |
| `rosette.line`, `rosette.widest` | 0 | `last`, shellac: over 0.10 mm the line shows dark |
| `rosette.wood` | 'walnut' | `last`, shellac: 'rosewood' gives colour to the spruce when alcohol touches it, so the first wipe follows the ring round. Mass: walnut +1.0 g, rosewood +2.3 g at 1.4 mm (C), too little to hear |
| `rosette.broken`, `rosette.cracked`, `rosette.strips`, `rosette.width`, `rosette.pale`, `rosette.off` | 0, false, 4, 0.0078, 0, 0 | for the picture and the record |

**No sound reward.** The specification ran the plate model with the ring fully bonded and fully loose: the first notes moved by one to three percent, the box peaks by 0.2 Hz. A rosette changes how a guitar looks and where it may crack, not its voice.

**The picture elsewhere.** `elsewhere()` hangs the player's ring on `kit.face`, so it travels with the soundboard to every bench that borrows it, and on the plate of the hole cutter at the cutting bench. The film of the shellac bench is drawn by the soundboard's own shader and does not lie over the ring. Someone could give the ring the same film.

### Corrections for shared files, from the specification

- `data/process.json`, stage 3: wait 24 h, then plane; 72 h, then the last hair. Add a small plane, a hard block, a depth gauge, a walnut leaf and strips to the tools.
- `data/bom.json`: the herringbone rosette, 146 mm across, does not fit this channel. Buy a walnut leaf 160 x 160 x 3 mm and two purfling strips.
- `blender/guitar.py`: the inlay is 0.6 mm deep there. After levelling it is about 1.4.

## Not done, not known

- While a rosette is half made, the slip still says "The shop did this for you", because the shell asks only whether `results()` is there. A third sentence for work that is under way would be kinder. The same holds for every station.
- The guide has no flipbook pictures yet (`books` is empty for all five steps).
- Two source addresses came as http and are now written as https, because the checker asks for it. Nobody has opened them that way: WoodyBlues, and Luthiers Forum 46821.
- The glue-up runs on seconds of the shop's clock, about 95 for a rehearsed player. Nobody has timed a person doing it by hand.
- No working luthier has seen this. The three claims that rest on search extracts, and that a person should check first: the 1.5 mm depth, cutting in quarters, and scoring a little below the floor.
- How hard makers press a rosette, how fast a strip swells in wet glue, how far a scraper gives: no measurements found.
- Whether walnut bleeds under shellac. Shell is not offered, because its hardness is not known on the same scale.
- A low lamp that shows the ditch beside the ring is not drawn. The loupe on the slip and the closed eyes do that job.
- Kanji used: 輪 円 渫 環 嵌 均 口. The Windows program should check that its fonts have 渫 and 嵌.

## How it was tried

`sim/tests/test_rosette.cpp`: the 29 cases of the specification and more, among them a save cut off at every seventeenth number. `scratchpad/team/bin/play_rosette.js` plays each tool to a good result and to one failure, with undo, save and reload: by mouse at 1280 x 800, by one finger at 390 x 844, and by a simulated controller. No real phone and no real controller has been used.
