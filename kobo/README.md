# Kōbō 工房

A first-person luthier's workshop: build a steel-string acoustic guitar from raw wood, with the real sizes, order, times and physics.

**Where it stands.** Twelve benches are playable in a browser. Five carry the build: cutting the top and sides, the soundboard and side bending, closing the box, the neck and frets, and the bridge, shellac, strings and setup. Seven more let you do by hand what the shop did for you before: sharpening, the rosette, the braces, the rim with its blocks and linings, the binding, the neck blank, and the bridge with bone and tuners. Any of the seven can be left to the shop. What you make at one bench changes what happens at the next. You can work with a mouse, a finger or a game controller. It also runs as a **Windows program** made for a Bluetooth controller: the setup is in `app/release/`. No physical controller has been tried yet, only simulated and virtual ones. The Unreal project is written but has never been compiled or run.

| Folder | What is in it |
|---|---|
| `web/` | The playable bench. Serve the folder (`python3 -m http.server`) and open it. |
| `web/pad.js` | Game controller support, through the browser's Gamepad API. Each bench says how its tools are held in `grip(tool)`. |
| `app/` | Kobo Workshop for Windows: the same bench in its own window, with guitars kept as files. See `app/README.md`. |
| `sim/` | The C++ core: splitting, sawing and joining, plate vibration, tapping, carving, humidity and splitting, hot bending, the closed box, the neck and frets, the finish and setup, mentor, replay, timeline. No engine needed. |
| `blender/` | CAD of the guitar, about 40 tools and the workshop, built by script. |
| `cad/` | Exports: `guitar.glb`, `tools.glb`, and `soundboard_x.step` for any CAD program. |
| `cad/3d-builds/` | The guitar as an editable solid model for Claude's 3D Builds: 132 parts, build steps, stress tests, and the whole thing as STEP. See `docs/3D_BUILDS.md`. |
| `fea/` | 3D finite element checks: natural notes, string load, and the bridge by itself with its grain (`bridge.py`). |
| `unreal/` | Project skeleton that wraps the same core. Syntax-checked against stand-in headers only. |
| `plan/` | Full-size soundboard and brace drawing, and the side template, SVG and DXF. |
| `shopping/` | Workbook: parts, tools and Seattle cost. |
| `data/` | Woods, strengths, process, prices, FEA results. |
| `docs/` | `PROCESS.md` how to build it, `CUTTING.md` the illustrated guide to splitting and sawing, `SETUP.md` the illustrated guide to finishing and setup, `VERIFICATION.md` what is checked, `BOM.md` cost, the three AI audits. |

## Run the checks

    g++ -std=c++17 -O2 -Isim/include sim/tests/test_sim.cpp -o /tmp/t && /tmp/t
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_bend.cpp -o /tmp/b && /tmp/b
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_body.cpp -o /tmp/c && /tmp/c
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_neck.cpp -o /tmp/n && /tmp/n
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_cut.cpp -o /tmp/k && /tmp/k
    python -m pytest tests            # needs numpy, scipy and Blender's bpy
    python fea/compare.py             # fast solver against 3D FEA

## Rebuild

    python data/process_src.py                    # procedure, plans
    python data/cutting_src.py                    # illustrated cutting guide
    python data/bom_out.py                        # shopping workbook (needs openpyxl)
    python blender/cutting.py frames/ all         # 12 animations, 16 frames each, in Cycles (about 2 hours on 4 cores)
    python blender/flipbook.py frames/ web/steps  # pack them for the page and docs/cutting
    python blender/export.py web build/           # live tool models
    python sim/build_web.py build/                # WebAssembly core and data for web/
    python blender/export.py full cad             # GLB files for Unreal

## Unreal

Needs a computer with Unreal 5 and a graphics card. Open `unreal/Kobo.uproject`, let it build, then run `Content/Python/import_kobo.py` from Tools > Execute Python Script. `UKoboBench` gives Blueprints the board, the braces, the tap sound, the mentor and the bending iron. Expect to fix small build errors on the first try, because no one has compiled it yet.

## Read this before cutting wood

Numbers come from published tables (most checked at the source), our own calculation, or our estimates, and each file says which. Nothing has been measured on a real guitar. See `docs/VERIFICATION.md`.
