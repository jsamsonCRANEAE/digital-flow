# Benchtop CNC mill

A home-built, fixed-bridge, moving-table mill for aluminium and light cuts in mild steel.
Nothing here has been built or measured. Every performance figure is a prediction.

| | |
|---|---|
| 3D design, build steps, stress tests | https://claude.ai/artifact/XvXH3yEaRGBdbdyLu1tBZA |
| Digital twin that runs a full job | https://claude.ai/artifact/2w3rmnnNoKSLxGj3hBDPGY |
| Stiffness, force and drive sizing | `engineering/sizing.py` |
| Costed parts list (low, likely, high) | `engineering/bom.csv` |
| Twin source, geometry and tests | `twin/`, `twin/src/params.js`, `node twin/test/run.mjs` |

## Limits set by the owner

120 V only, parts under $4,000 without cutters, vise or computer, no access to a mill or machine shop.

## Why this layout

- A bridge fixed at both ends closes the loop between cutter and work, so ordinary steel tube is stiff enough.
- Each axis needs one flat seat. Poured epoxy and shims can make those at home. A saddle-type mill needs machined ways.
- In the sizing model the ballscrews, rail blocks and spindle bearings give way far more than the tube does.
  That is why the screws are 20 mm and the rails are set wide apart.

## Test gates

Stop at each gate until it passes. Put each measured value into `twin/src/params.js` and rerun the job before going on.

1. **One axis on the bench.** Buy one rail pair, one screw and one motor first. Push the nut block with a luggage scale and read a dial indicator.
   Target: at least 25 N/um along the screw and under 0.02 mm backlash.
2. **Bare frame.** Check the bridge is square to the table travel within 0.03 mm per 100 mm.
   Tap the frame and record the ringing with a phone to get frequency and damping.
3. **Assembled, spindle off.** Push the spindle nose at 100 N in X and Y. Target: 10 N/um or better.
   Test the stop button, the door switch and the Z brake with power cut, with nothing under the head.
4. **Air cut** of the full twin job.
5. **Wax or hard foam**, then 6061 at half the twin's depth, then the twin's default cut.
6. **Inspect the first aluminium part** and compare it with the twin's sheet.

## Cost

Parts and stand, with 10% added for freight and spares: about $3,440 if every part is bought cheaply, $5,060 likely, $8,070 at the top.
The likely figure is over the $4,000 limit. Most prices are estimates or undated listings, so get quotes before ordering.
Cutters, vise, computer, tools, hoist rental and electrician are extra.

## Known weak points

- Alignment is by hand and sets the accuracy.
- Rail block stiffness is still a guess. Order carriages with medium preload (ZA), which the rail catalogue lists for machining centres.
- The 24,000 rpm spindle has little torque, so no tapping and only small drills. Twin estimate: about 6.6 mm in aluminium.
- A 120 V drive of this size needs its own 20 A circuit. Anything mains-powered should be checked by an electrician.
- The machine weighs about 330 kg. It needs a floor-anchored steel stand rated for 500 kg, and a hoist. Never put it on a workbench.
- Guards, brake and stop circuit are meant to reduce risk. They are untested.

## Open safety findings

A review of the design found these. The build steps now cover the wiring, stand and lifting. The model itself has not been changed.

- The spindle can coast for several seconds after the door opens. A door switch that stays locked until it stops is not in the model.
- A cable slot in the back plate gives chips a path to the control cabinet.
- The guard is open on top, so broken cutters and chips can leave upwards.
- A 1.5 kW drive on 120 V may draw more than a 20 A circuit allows at full power. Size the circuit from the drive's label.
