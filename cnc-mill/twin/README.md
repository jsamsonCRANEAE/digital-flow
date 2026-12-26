# Benchtop mill twin

One web page that runs this mill through a real job and predicts what you would measure.

- `src/params.js` holds every size, limit and assumption. Change the machine here.
- `src/physics.js` holds stiffness (same sums as `../engineering/sizing.py`), cutting force, chatter and drive limits.
- `src/job.js` turns the part into operations and toolpaths. `src/stock.js` cuts the bar. `src/predict.js` predicts the sizes and their spread.
- `src/sim.js`, `src/scene.js`, `src/app.js` and `src/page.html` play it, draw it and wire up the page.

`node test/run.mjs` checks the physics against the Python, a second chatter method and hand sums.
`node build.mjs` writes `twin.html`, the page to open or publish. It needs a connection for Three.js.

Every figure is a prediction from assumed inputs until a real machine has been measured.
