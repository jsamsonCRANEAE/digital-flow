# Sienna Twin in Unreal Engine 5.9

The whole van (314 parts) and the engine bench (685 different parts, 1,722 pieces) as separate solids, each in its place, each with its card: what it does, what backs its size, the published sizes with their source, and what the inspection said.

**Status: ready to import, not yet seen in Unreal.** There is no Unreal where this was made. The files were checked there, and the scripts were run against a stand-in that knows only the names in Epic's Python reference (5.8, the newest there is). The first run on a real PC decides.

## First run

You need Windows with Unreal Engine 5.9 from the Epic Games Launcher. Epic [recommends](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine) 32 GB of memory and a DirectX 12 card with 8 GB or more.

1. Right-click the zip, **Extract All**, to a folder without spaces in its path, such as `C:\SiennaTwin`.
2. Double-click `BUILD_TWIN.bat`. If Unreal is not there yet, it opens Epic's page, says what to click and waits. Then it imports the van, furnishes the garage, measures everything and opens the van.
3. It copies a report. Paste it into the chat with Claude. The last line of the measurements should read `RESULT: everything arrived, in size and in place.`

The report holds the measurements, the names of graphics card, processor and Windows version, the memory, and Unreal's own errors. Lines that contain a user folder are left out. It is also in `Saved\Twin\SEND_TO_CLAUDE.txt`.

`BUILD_TWIN.bat` can be run again at any time and adds nothing twice.

## The menu Sienna

It stands at the top of the Unreal editor. To move through the garage, hold the right mouse button and use W A S D.

- **Open and close:** hood, front doors, sliding doors, rear hatch
- **Hoist:** the van up 1.75 m, or down
- **Take apart:** the whole van, or the selected part. In the order of the shop: it says what has to come off first
- **Look:** whole van, front, engine bay, driver seat, under the van, rear
- **Age:** as new, ten years, 23 years of hard use: dust, dull paint, rust where it really starts
- **Know:** what the selected part does and what backs its size; six pictures for the report
- **Put everything back**, and the engine bench as a level of its own

## What it does

| File | Job |
|---|---|
| `Import/*.glb`, `Import/twin.json` | The shapes, and the table that says where each goes and how big it must be. Written by `blender/export_unreal.py`, not kept in git |
| `Content/Python/twin_import.py` | Imports each part on its own, keeps every triangle, sets positions to 1/1024 cm, gives materials, writes the cards, builds the levels `Van` and `EngineBench` |
| `Content/Python/twin_garage.py` | The garage of the web page with its hoist, twelve ceiling lamps, daylight and a trace of haze. Hangs the van on its hinges |
| `Content/Python/twin_moves.py`, `twin_menu.py` | The menu Sienna. Places are worked out from the table each time, so nothing creeps |
| `Content/Python/twin_look.py` | Builds the materials: red pearl under clear coat, cast and bare metal, plastic, rubber, cloth, glass, and the walls and floor of the garage. The code for grain, dust, wear and rust is the web page's own, translated by `blender/surface.py` |
| `Preview/*.jpg` | The same six views, ray-traced from this package. The yardstick for the first pictures from Unreal |
| `Content/Python/twin_measure.py` | Reads the sizes and places back out of Unreal and compares them with the table to 0.05 mm. Recognises a mirrored, turned or wrongly scaled import |

`python3 -B tests/test_unreal.py` checks the package and the scripts without Unreal; with `import` or `moves` it runs one half. `BUILD_TWIN.bat` was tried under Wine, not on Windows.

## Paint and light

- **One source.** Every surface formula stands once, for the page. `tests/surface.test.js` runs the page's version and the Unreal version side by side: 524,288 numbers per formula, no difference.
- **The materials compile.** `tests/test_look.py` writes each material out as one shader and gives it to Microsoft's own compiler, the one Unreal uses.
- **The two paint colors** were compared with the owner's photo of the van: same angle, similar evening light. Red against tan is 1.2 to 1 in both. The exact shades need the color code from the label on the van.
- **Lamps** hang as lumens per area, windows as daylight. Each has one light and one visible face, and the face does not light the room a second time.
- **Window glass** passes 74 % of the light. The US rule asks for at least [70 %](https://www.nhtsa.gov/interpretations/11-000697trooperkile205) in the windshield and the front side windows.
- **The preview** (`blender/preview_unreal.py`) runs these scripts in the stand-in, writes down every lamp, material number and camera they set, and ray-traces exactly that in Blender's Cycles. It is a prediction, not a picture from Unreal.

## Working on it with Claude

Unreal 5.9 has a built-in server for this, [Unreal MCP](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor) (experimental). It is on by default. Turn on the plugin **All Toolsets**, restart, then choose Edit > Editor Preferences > Agentic Workflows > Model Context Protocol > **Generate Client Config** and start Claude Code in this folder. It only listens on your own computer.

## Order of work

1. Every part arrives, in size and in place. *(next: first run)*
2. Paint, metal, rubber and light like the real van. *(built and ray-traced as a preview; to be judged against the first pictures)*
3. Hood, doors, lift, walking, wrench, taking apart. *(prepared as a menu in the editor)*
4. Engine bench with the cards on screen.
5. A Windows app that starts with a double-click.
6. The factory, with its own paint shop.

## Limits

- The shapes are fine meshes, not CAD solids. They are right for looking, measuring to the stated accuracy and training. They are not for making parts.
- Paint and light were judged in a ray-traced preview, not in Unreal yet. Unreal takes shortcuts a ray tracer does not, so its pictures will differ.
- The gas struts of the hatch turn with it but do not get longer.
- Most sizes inside the van are estimates. Each card says which.
- Outside, the van as modeled is 4,930 mm long, 1,865 mm wide without mirrors and 1,710 mm high, as Toyota publishes. That says nothing about the shapes between those points: they come from one photo.
