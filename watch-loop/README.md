# Watch business loop

A model of a small weathered-watch business, run through the same kind of design loop as the benchtop mill:
fixed goals, one change at a time, and a change stays only if it helps without failing a goal already met.

- `model.mjs`: every price, hour and guess, with its range and source, and the sums
- `loop.mjs`: the changes it may try. Run `node loop.mjs`
- `mill/case.mjs`: can the planned mill cut a 38 mm watch case? Run `node mill/case.mjs`
- `mill/physics.mjs`: cutting physics copied unchanged from the mill twin page
- `content.mjs`: scored ideas, 14-day plan and sources
- `build.mjs`: runs both loops and writes `page/index.html`

Tests: `node --test`. Needs Node 22 and nothing else.

Inputs tagged S were read in search results on 2026-12-28, not on each shop's own page. Inputs tagged A are guesses.
To update the plan, change a number in `model.mjs` and run `node build.mjs`.
