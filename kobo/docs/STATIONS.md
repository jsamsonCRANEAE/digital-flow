# The stations: how to add a bench

Seven jobs are done at benches of their own: `togi` sharpening, `rosette`, `hari` braces, `waku` rim, `heri` binding, `kasagi` neck blank, `koma` bridge and bone. Each one can be built, tested and merged alone.

## Your files, and only yours

| File | What goes in it |
|---|---|
| `sim/include/kobo/st_<id>.h` | The physics. C++17, metres and newtons, no drawing. Every constant says S, C or E and why |
| `sim/web/st_<id>.cpp` | The page's way in: `<id>_new`, `_pack`, `_unpack`, `_state`, `_advice`, `_grade` and one function for each act |
| `sim/tests/test_<id>.cpp` | The checks, from the test table in the specification |
| `blender/st_<id>.py` | CAD models and one picture for each tool in the strip |
| `data/stations/<id>.json` | The illustrated guide, in the format of `data/setup.json`. Step ids are the tool ids |
| `web/st_<id>.js` | The bench: drawing and hands only. **It never works out a number of its own** |
| `docs/stations/<id>.md` | Notes for whoever fits the stations together |
| `web/st_<id>.data.js`, `web/tools/<id>_*.webp` | Generated. Commit them |

Need a change in a shared file? Write it in your notes under "What the old benches should read". Do not make it.

## Build and test

    P=/tmp/claude-0/s/702097332128/scratchpad/v50/bin/python; B=/tmp/claude-0/s/702097332128/scratchpad/team/build-<id>
    $P blender/export.py station $B <id>            # models and pictures; only when the CAD changed
    $P sim/build_web.py $B <id>                     # guide check, core, models into web/st_<id>.data.js
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_<id>.cpp -o /tmp/<id> && /tmp/<id>
    (cd web && setsid nohup python3 -m http.server <port> >/dev/null 2>&1 &)      # then open index.html?st=<id>

`ON` in `web/st_<id>.js` is false while the station is hidden; `?st=<id>` shows it all the same. Set it to true only when the bench is finished. In `scratchpad/team/bin`: `browser <seconds> <command>` (use it for every browser job), `shot.js`, `padlib.js` (a simulated controller), `padparts.js` and `stubs.js` as examples.

## The bench object

`<id>Bench(kit, own)` returns the object that the stub shows, with every member the stub has. `own` is your core: `own.x`, `own.json(n)`, `own.floats(n)`, `own.doubles(n)`, `own.poke(array)`, and `own.keeper`, which gives undo, save and load from the core's own `io`.

- **`tools`**: `[id, kanji, name]`. Ids begin with `<id>_`. The name is one short word.
- **`place`**: where it stands in the build, already right in the stub. Every tool stands in exactly one place. `ops` are the steps of `data/process.json` that the player can now do by hand.
- **`hold`**: one line for each tool on how a controller holds it.
- **`results()`**: what your finished work tells the other benches, or null while nothing is made. **Null, or a neutral value, must change nothing at all**: a guitar saved last year and a player who skips you see today's workshop.
- **Undo**: `log.snap()` once, before each gesture changes anything. `log.back` takes the whole gesture back.
- **Save**: put every field once in the core's `io`, new ones at the end, with 0 meaning "as before". Call `kit.keep()` after each gesture. `load` must cope with a save that stopped half way through any step.
- `down` returns true when it takes the hand. `move` runs on every pointer move, `frame(dt)` before every picture. `at()` is the hand in the work's own axes. `cursor()` gives the ring round the hand: `c` how full, `t` its text, `w` white.
- `view(tool)` gives `{at: [x, y, z], size: [w, h]}` in metres. The shell moves the eye there and leaves room for the paper, on a phone too. Do not move the camera yourself.

## Space, wood and light

`W` is the workshop: x right, y away from you, z up, metres. `TOP` is the height of the bench. The work lies near `(0, .3, TOP)`. Keep a clear 0.6 by 0.45 m and hide what is not yours (`kit.board.visible = false` in `frame`).

- Models arrive as `kit.live.<name>`, hidden, with z up. Clone them if you need two.
- `await kit.wood('mahogany')` gives a wood picture, 256 mm across the grain (u) and 512 mm along it (v). **Get the grain right**: end grain, side grain and direction are the first things a luthier looks at. Woods: adirondack blackwood brazilian cedar cedrela ebony engelmann ezo hinoki keyaki kiri koa mahogany maple norway oak rosewood sapele sitka walnut.
- Use `MeshStandardMaterial`. The picture system finds it and adds fibres, relief, gloss and shadow by itself. Set `castShadow` and `receiveShadow`.
- When wood is cut, change its real shape. Do not swap pictures. Move vertices of one mesh rather than making new meshes on each stroke, and `dispose()` what you drop.
- Shavings and chips: `kit.toss(kit.chipG, position, speed, 90)`.

## Paper and voice

- **Slip**, the reading: the thing's name, one big number with its unit, one plain sentence, then a few `li(k, v)` lines. `judge` shows the rank.
- **Tray**: one sentence, then buttons. At most one red button (`btn(name, f, 'go')`): the next step. It is also what the controller's Y presses. Always "How it is done" and "Undo". `range(id, label, min, max, step, value, format, f)` makes a slider.
- **Mentor**: `kit.say([what I see, why and what to do], canUndo)`. Two short sentences, only when worth hearing. Speak before the damage where a real maker could feel it coming.
- Sounds: `kit.play(kit.scrape, .2)` a stroke, `kit.rasp(true, pitch, loudness)` a saw or a file while it moves and `kit.rasp(false)`, `kit.crack()` a break. `play` and `rasp` shake the controller too.
- Plain English a beginner can follow. Short sentences. Explain a trade word the first time. Millimetres. No exclamation marks, no em dashes, no praise that is not earned. Say "our estimate" where it is one.

## The controller

`grip(tool)` says how the hand holds the tool, in the work's axes: `glide` moves freely (`lock: 'x'` or `'y'` keeps to one line, `back: true` returns by itself), `rub` swings by `amp` about the place it was pressed, `orbit` circles `c` with `amp`, `twist` turns and adds to `M.twist`, `pull` squeezes the trigger. `home` is where the hand waits, `k` changes when the home changes, `start(x, y)` puts a hand that is just off the work back on it, `keep(x, y)` holds it to a line, `speed` slows it, `warn` 0 to 1 makes the shaking grow. **Every act must work with the mouse, one finger and the controller.** Anything that needs a second hand is a button or a slider.

## What went wrong before

- A gesture that ends outside the work must still end: `up` always comes, sometimes without a `down` of yours.
- `S.last` and other short names on `S` were used twice by mistake. Yours is `S.<id>`, nothing else.
- A phone is 390 px wide. Look at it.
- Reduced motion: `kit.still` is true. Skip the flourish, never the information.
- A result that rounds to "0.0" or shows "NaN" is worse than none. Try your bench empty, half done and finished.
- Pictures are drawn once to twenty times a second on a slow computer. Work by distance or by time, never by frame.
