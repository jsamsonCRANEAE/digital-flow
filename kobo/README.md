# Kōbō 工房

A first-person luthier's workshop: build a steel-string acoustic guitar from raw wood, with the real sizes, order, times and physics.

**Where it stands.** Three benches are playable in a browser: the soundboard and side bending, closing the box, and the neck and frets. Joining plates, fitting, finishing, stringing and setup exist as a written procedure, CAD and data, not yet as play. The Unreal project is written but has never been compiled or run.

| Folder | What is in it |
|---|---|
| `web/` | The playable bench. Serve the folder (`python3 -m http.server`) and open it. |
| `sim/` | The C++ core: plate vibration, tapping, carving, humidity and splitting, hot bending, the closed box, the neck and frets, mentor, replay, timeline. No engine needed. |
| `blender/` | CAD of the guitar, about 40 tools and the workshop, built by script. |
| `cad/` | Exports: `guitar.glb`, `tools.glb`, and `soundboard_x.step` for any CAD program. |
| `fea/` | 3D finite element checks: natural notes and string load. |
| `unreal/` | Project skeleton that wraps the same core. Syntax-checked against stand-in headers only. |
| `plan/` | Full-size soundboard and brace drawing, SVG and DXF. |
| `shopping/` | Workbook: parts, tools and Seattle cost. |
| `data/` | Woods, strengths, process, prices, FEA results. |
| `docs/` | `PROCESS.md` how to build it, `VERIFICATION.md` what is checked, `BOM.md` cost, the three AI audits. |

## Run the checks

    g++ -std=c++17 -O2 -Isim/include sim/tests/test_sim.cpp -o /tmp/t && /tmp/t
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_bend.cpp -o /tmp/b && /tmp/b
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_body.cpp -o /tmp/c && /tmp/c
    g++ -std=c++17 -O2 -Isim/include sim/tests/test_neck.cpp -o /tmp/n && /tmp/n
    python -m pytest tests            # needs numpy, scipy and Blender's bpy
    python fea/compare.py             # fast solver against 3D FEA

## Rebuild

    python data/process_src.py                    # procedure, plans
    python data/bom_out.py                        # shopping workbook (needs openpyxl)
    python blender/export.py web build/           # live tool models
    python sim/build_web.py build/                # WebAssembly core and data for web/
    python blender/export.py full cad             # GLB files for Unreal

## Unreal

Needs a computer with Unreal 5 and a graphics card. Open `unreal/Kobo.uproject`, let it build, then run `Content/Python/import_kobo.py` from Tools > Execute Python Script. `UKoboBench` gives Blueprints the board, the braces, the tap sound, the mentor and the bending iron. Expect to fix small build errors on the first try, because no one has compiled it yet.

## Read this before cutting wood

Numbers come from published tables (most checked at the source), our own calculation, or our estimates, and each file says which. Nothing has been measured on a real guitar. See `docs/VERIFICATION.md`.
