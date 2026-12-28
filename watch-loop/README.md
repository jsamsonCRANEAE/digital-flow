# Watch business loop

A model of a small business selling rugged e-ink watches in weathered steel cases, run through the same kind of
design loop as the benchtop mill: fixed goals, one change at a time, and a change stays only if it helps without
failing a goal already met. Nothing here has been built or tested yet.

- `model.mjs`: every price, hour and guess, with its range and source; the money sums; battery and display life
- `loop.mjs`: the changes it may try. Run `node loop.mjs`
- `mill/case.mjs`: the case and its layers, and whether the planned mill can cut it. Run `node mill/case.mjs`
- `mill/physics.mjs`: cutting physics copied unchanged from the mill twin page
- `content.mjs`: scored ideas, price comparison, 14-day plan and sources
- `build.mjs`: runs both loops and writes `page/index.html`

Tests: `node --test`. Needs Node 22 and nothing else.

Inputs tagged S were read in search results or datasheets on 2026-12-28. Inputs tagged A are guesses.
To update the plan, change a number in `model.mjs` and run `node build.mjs`.
The first version, a mechanical watch, is in this folder's git history.
