# Beat the Taig

Can a mill we build ourselves be better and cheaper than a Taig 5023CNC at $3,295?
`rules.json` holds the score to beat and was written before the first run. `parts.mjs` holds prices and options.
`node cnc-mill/small/tryall.mjs` builds every combination, scores each one and writes `result.json`. It takes about two minutes.

| Round | Designs | What changed | Best result |
|---|---|---|---|
| 1 | 2,048 | Our bridge mill shrunk to Taig size | Beats every capability, likely $3,223, 26% chance of being cheaper |
| 2 | 5,760 | Single 6 in column like the Taig, basic motors, router option | Likely $2,909 with a router, 65% |
| 3 | 8,064 | Aluminium price corrected upward, small 12,000 rpm spindle, 4 in column | Likely $2,902, 63% |
| 4 | 1,728 | The mill as drawn in 3D, guesses replaced by listings, a bought slotted table | **Passes every rule.** Likely $2,740, 82% |

Round 4 is the first to pass everything, but by a thin margin. `node cnc-mill/small/stress.mjs` tries to break it:
the 82% holds across random draws, drops to 67% if every price is 5% higher and to 50% if every price is 10% higher.
About 71% of the parts cost rests on at least one listing. Quotes for the laser-cut steel would settle most of the rest.

Run round 4 with `node cnc-mill/small/tryall.mjs frame=drawn`. The prices of rounds 1 to 3 were the estimates of the time, so rerunning them now gives other figures.

What the comparison leaves out: the Taig arrives assembled and tested, with support. Ours has to be built and aligned by hand.
Taig publishes no stiffness figure. The one used here, about 5 N/um (4 to 6), is an estimate from photos and listed sizes.
