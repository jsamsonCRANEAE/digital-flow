# Design loop result

Written by `node cnc-mill/loop/run.mjs`. It stopped because no change helps any more, after 9 rounds. This is the best of 8 runs, each from a different first move.
No real measurements yet, so every figure is a prediction.

| Goal | Target | As drawn | After the loop | |
|---|---|---|---|---|
| Parts, stand, freight and spares | at most $4,000 | $6,063 | $5,606 | **misses** |
| Stiffness at the cutter, weakest direction | at least 10 N/µm | 13.3 N/µm | 12.4 N/µm | passes |
| Spindle drive draw at its power limit | at most 16 A | 25.6 A | 15.9 A | passes |
| Lowest chance of any size passing | at least 90% | 2.6% | 91.1% | passes |
| Machines that would chatter in roughing | at most 5% | 4% | 4% | passes |
| Time for the test part | at most 120 min | 86 min | 109 min | passes |

The cost is still $1,606 over. No other change on the list saves enough without failing another goal, so the rest needs a decision, not more searching.

Biggest costs left: locking door switch with tongue $430; rail pairs with 4 blocks $420; 1.5 kw 120 v water-cooled spindle kit with drive and pump $400; polycarbonate $325; laser-cut steel plates $280.

Cost range after the loop: $3,824 to $9,060. Weakest direction 9.5 to 13.8 N/µm on 9 machines in 10.

## Changes it kept

- **Limit the spindle drive to 930 W in its settings.** Catch: none for the test part, whose heaviest cut needs far less.
- **Gauge the bearing bore and re-cut it.** Catch: needs a bore gauge, which is not in the parts cost.
- **Repeat each finishing pass.** Catch: a few more minutes a part.
- **Feed 0.03 mm a tooth in place of 0.04.** Catch: slower, and thin chips wear the cutter sooner.
- **Use 1/4 in wall tube in place of 3/8 in.** Catch: too thin to tap, so every bolt needs a nut plate, and the crash tests must be rerun.
- **Use a grblHAL board in place of the LinuxCNC card.** Catch: weaker backlash correction and no built-in cutter radius correction.
- **Bolt up your own steel stand.** Catch: must still be rated for 500 kg, so its design needs checking.
- **Frame the guard in drilled steel angle.** Catch: about 60 more holes to drill, and painting.

## Changes it turned down

- Fit a 0.8 kW spindle: would fail lowest chance of any size passing.
- Buy rails and ballscrews direct from import sellers: would fail lowest chance of any size passing.
- Shorten Y travel to 200 mm: gain too small, or none.
- Narrow X travel to 350 mm: gain too small, or none.
- Rough with a 0.8 mm stepover: would fail machines that would chatter in roughing.
- Rough with a 0.4 mm stepover: would fail time for the test part.
- Rough 4 mm deep: gain too small, or none.

## Never traded

- Solid 1/4 in polycarbonate guard with a clear roof
- Door switch that stays locked until the cutter has had time to stop, with its timer
- Closed back plate and sealed cable route
- Safety relay with delayed output, two contactors, stop button and setup key
- Power-off brake on the Z motor
- Steel stand rated for 500 kg, anchored to the floor
- Travel of at least 350 x 200 mm

## Waiting for the owner, and not in the cost

- Whether a cheaper way to keep the door shut until the cutter stops is acceptable, checked by a qualified person
