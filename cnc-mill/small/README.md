# Beat the Taig

Can a mill we build ourselves be better and cheaper than a Taig 5023CNC at $3,295?
`rules.json` holds the score to beat and was written before the first run. `parts.mjs` holds prices and options.
`node cnc-mill/small/tryall.mjs` builds every combination, scores each one and writes `result.json`. It takes about two minutes.

| Round | Designs | What changed | Best result |
|---|---|---|---|
| 1 | 2,048 | Our bridge mill shrunk to Taig size | Beats every capability, likely $3,223, 26% chance of being cheaper |
| 2 | 5,760 | Single 6 in column like the Taig, basic motors, router option | Likely $2,909 with a router, 65% |
| 3 | 8,064 | Aluminium price corrected upward, small 12,000 rpm spindle, 4 in column | Likely $2,902, 63% |
| 4 | 1,728 | The mill as first drawn in 3D, guesses replaced by listings, a bought slotted table | Passed every rule, likely $2,740, 82% |
| 5 | 576 | The finished design: thicker head support, real sizes and piece counts | Slipped back. The bearing bore missed its 90% rule, or the price odds missed 80% |
| 6 | 864 | A 3/8 in cutter in place of 8 mm, which bends less | Passed every rule. Likely $2,680, 86% |
| 7 | 288 | Costs from the safety review: vented steel cabinet with fan, guard door switch, hoist rental | Beats every capability, likely $2,795, but only about 75% sure of being cheaper |
| 8 | 4 | Safety fixes drawn into the 3D mill: outside stop button, vented cabinet, padlockable switch, lifting plates | Likely $3,029 with hoist gear (41% sure), or about $2,845 built in place on the bench (68% sure), counting the lumber, strap and padlock that needs |

Round 8 is where it stands. It beats the Taig on every capability and at the likely price, but misses the rule that we be 80% sure of being cheaper.
About 80% of the parts cost rests on at least one listing. The shop-made metal is the biggest unknown, and `quote-files/` settles it.
`node cnc-mill/small/target.mjs` works out what the quotes must total for the design to pass.
`bore.mjs` shows what decides the bearing bore. `floor.mjs` shows how low the price could go.

`frame=drawn` is the mill built in place, and `frame=drawnHoist` adds the lifting plates and hoist gear. Earlier rounds used the price estimates of the time, so rerunning them now gives other figures.

What the comparison leaves out: the Taig arrives assembled and tested, with support. Ours has to be built and aligned by hand.
Taig publishes no stiffness figure. The one used here, about 5 N/um (4 to 6), is an estimate from photos and listed sizes.
