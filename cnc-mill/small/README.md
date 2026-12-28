# Beat the Taig

Can a mill we build ourselves be better and cheaper than a Taig 5023CNC at $3,295?
`rules.json` holds the score to beat and was written before the first run. `parts.mjs` holds prices and options.
`node cnc-mill/small/tryall.mjs` builds every combination, scores each one and writes `result.json`. It takes about two minutes.

| Round | Designs | What changed | Best result |
|---|---|---|---|
| 1 | 2,048 | Our bridge mill shrunk to Taig size | Beats every capability, likely $3,223, 26% chance of being cheaper |
| 2 | 5,760 | Single 6 in column like the Taig, basic motors, router option | Likely $2,909 with a router, 65% |
| 3 | 8,064 | Aluminium price corrected upward, small 12,000 rpm spindle, 4 in column | Likely $2,902, 63% |

The best design meets every capability rule and is cheaper at the likely price. It still misses the rule that we be 80% sure of being cheaper.
The spread comes from prices no shop publishes: laser-cut tube, tapped plates, aluminium parts, the control box and cables. Quotes on real part files would settle it.

What the comparison leaves out: the Taig arrives assembled and tested, with support. Ours has to be built and aligned by hand.
Taig publishes no stiffness figure. The one used here, about 5 N/um (4 to 6), is an estimate from photos and listed sizes.
