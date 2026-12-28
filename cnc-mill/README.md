# Benchtop CNC mill

A home-built, fixed-bridge, moving-table mill for aluminium and light cuts in mild steel.
Nothing here has been built or measured. Every performance figure is a prediction.

| | |
|---|---|
| 3D design, build steps, stress tests | https://claude.ai/artifact/XvXH3yEaRGBdbdyLu1tBZA |
| Digital twin that runs a full job | https://claude.ai/artifact/2w3rmnnNoKSLxGj3hBDPGY |
| Stiffness, force and drive sizing | `engineering/sizing.py` |
| Costed parts list (low, likely, high) | `engineering/bom.csv` |
| Design loop and its result | `loop/`, `loop/RESULT.md` |
| Twin source, geometry and tests | `twin/`, `twin/src/params.js`, `node twin/test/run.mjs` |

## Limits set by the owner

120 V only, parts under $4,000 without cutters, vise or computer, no access to a mill or machine shop.

## Why this layout

- A bridge fixed at both ends closes the loop between cutter and work, so ordinary steel tube is stiff enough.
- Each axis needs one flat seat. Poured epoxy and shims can make those at home. A saddle-type mill needs machined ways.
- In the sizing model the ballscrews, rail blocks and spindle bearings give way far more than the tube does.
  That is why the screws are 20 mm and the rails are set wide apart.

## Test gates

Stop at each gate until it passes. Put each measured value into `loop/measured.json` and rerun the loop before going on.

1. **One axis on the bench.** Buy one rail pair, one screw and one motor first. Push the nut block with a luggage scale and read a dial indicator.
   Target: at least 25 N/um along the screw and under 0.02 mm backlash.
2. **Bare frame.** Check the bridge is square to the table travel within 0.03 mm per 100 mm.
   Tap the frame and record the ringing with a phone to get frequency and damping.
3. **Assembled, spindle off.** Push the spindle nose at 100 N in X and Y. Target: 10 N/um or better.
   Test the stop button, the door switch and the Z brake with power cut, with nothing under the head.
4. **Air cut** of the full twin job.
5. **Wax or hard foam**, then 6061 at half the twin's depth, then the twin's default cut.
6. **Inspect the first aluminium part** and compare it with the twin's sheet.

## The design loop

`node cnc-mill/loop/run.mjs` checks the whole design against fixed goals, changes one thing, keeps it only if it helps, and repeats.
It stops when every goal passes, when nothing helps any more, or at a round limit. It takes about a minute.

| File | What it holds |
|---|---|
| `loop/goals.json` | Goals, stop rules, and what the loop may never trade away |
| `loop/moves.mjs` | Every change it may try, and the catch of each |
| `loop/measured.json` | Your real measurements. Each one replaces a guess |
| `loop/RESULT.md` | The latest result |
| `loop/test.mjs` | Checks that the loop plays fair |

After each test gate, put the number in `measured.json` and run the loop again. Then `node cnc-mill/twin/build.mjs` updates the twin page.

Latest result: 5 of 6 goals pass. Cost misses. The 3D model has the safety changes, but not the loop's cost and process changes.

## Cost

Parts and stand, with 10% added for freight and spares:

| | Bought cheaply | Likely | Top |
|---|---|---|---|
| As drawn, with the locked door, roof and sealed cables | $4,098 | $6,063 | $9,724 |
| After the loop | $3,824 | $5,606 | $9,060 |

The three safety changes add about $860 of that. The locking door switch is the biggest part, at $431 for the one listed in dollars.
With accuracy ignored, the loop's cheapest combination is still about $5,190.
Most prices are estimates or undated listings. Cutters, bore gauge, vise, computer, tools, hoist rental and electrician are extra.

## Known weak points

- Alignment is by hand and sets the accuracy.
- Rail block stiffness is still a guess. Order carriages with medium preload (ZA), which the rail catalogue lists for machining centres.
- The 24,000 rpm spindle has little torque, so no tapping and only small drills. Twin estimate: about 6.6 mm in aluminium.
- A 120 V drive of this size needs its own 20 A circuit. Anything mains-powered should be checked by an electrician.
- The machine weighs about 340 kg. It needs a floor-anchored steel stand rated for 500 kg, and a hoist. Never put it on a workbench.
- Guards, brake and stop circuit are meant to reduce risk. They are untested.

## Safety: what was added and what remains

Added to the 3D model after a review. Each is meant to work this way, and none has been built or tested.

- The door stays locked by a spring, also with the power off, until a timer allows time for the cutter to stop with no brake. Set the timer from a measured coast.
- A clear roof covers the guard, with a brushed slot for the head.
- The back plate is closed. Cables reach the cabinet through a duct and sealed glands.

Still open:

- Fine chips, and possibly a broken cutter, can get through the brushed slot. Wear eye protection.
- The top of the head moves above the roof, where a hand could reach it.
- A 1.5 kW drive on 120 V may draw more than a 20 A circuit allows at full power. Limit its power in the settings, and size the circuit from its label.
- Lock, tongue and gland sizes are typical ones. Check them against the parts bought before drilling.
- An electrician should do or check the wiring, and a qualified person should check the design.
