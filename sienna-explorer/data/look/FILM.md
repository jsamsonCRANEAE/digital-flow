# The film crew

Where it comes from: a post on X by Blaber (@4rblaber), December 26, 2026, sent by the owner. It says that prompts can turn Claude into a film crew that directs, builds motion graphics, moves cameras and edits picture by picture. Its text could be read, its video could not.
What could be checked: Anthropic's own guide for the model has one line of advice for visual work, "Make visuals look better", and says that it writes software and does not generate video. We found no "movie crew" prompt set from Anthropic. So the idea is the post's, and the rules below are ours.

One rule comes first: **a film shows the model as it is.** No generated pictures, no part moved or left out to look better. An estimate is called an estimate on screen.

| Job | Rule here | Where |
|---|---|---|
| Director | A film is a list of shots, written as data. Each shot says one thing. The hoist may leave the set; parts may not | `web/js/shots.js` |
| Camera | Lens in millimeters on a 36 mm wide sensor, with its true depth of field. Moves are slow, on a rail. Near places are joined by a move, far ones by a cut | `Lens`, `rail`, `stand` and `join` |
| Animator | Everything depends on time alone, so any moment can be shown again exactly. Tools, bolts and parts move as they do under your own hands on the Wrench tab | `Film.pose` |
| Motion graphics | Titles, call-outs, dimension lines and wires are pinned to points of the model. Numbers come from the data files, never typed in | `Film.graphics` |
| Editor | Repair and fault code films cut themselves: one shot per part or check, longer when there are more bolts or a warning to read | `job` and `code` |
| Sound | The shop sounds of the Wrench tab. No narration yet | `cues` |

What there is: the main film (68 s), a film for 16 of the 17 repair jobs (all but "Strip the whole van", 314 parts long), and one for each of the 58 fault codes.

To add one: write a function in `shots.js` that gives back `{ id, title, shots }`, look at stills before moving pictures, then run `node tests/viewer.test.js film`. To record one: `node kling/capture.js --film reel`, or `job:brakes`, or `code:P0301`.
