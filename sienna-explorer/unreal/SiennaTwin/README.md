# Sienna Twin in Unreal Engine 5.9

The whole van (376 parts) and the engine bench (685 different parts, 1,722 pieces) as separate solids, each in its place, each with its card: what it does, what backs its size, the published sizes with their source, and what the inspection said.

The paint shop of the plant that built it is here too, as the first part of the factory.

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

- **Work:** walk in the garage and repair with your own hands, as you left it or with the van whole again. See the next section
- **Plant:** walk through the paint shop, or ride along in the driver's seat
- **Open and close:** hood, front doors, sliding doors, rear hatch
- **Hoist:** the van up 1.75 m, or down
- **Take apart:** the whole van, or the selected part. In the order of the shop: it says what has to come off first
- **Look:** whole van, front, engine bay, driver seat, under the van, rear
- **Age:** as new, ten years, 23 years of hard use: dust, dull paint, rust where it really starts
- **Know:** what the selected part does and what backs its size; six pictures for the report
- **Put everything back**, and the engine bench as a level of its own

## Hands-on repair

Choose **Sienna > Walk in the garage**. Aim at a part: the screen says what it is, what holds it and with which tool. Hold the left button, and the tool comes off the wall and undoes one bolt after the other. Let go and it stops; the bolt stays as far out as it was.

| Key | What it does |
|---|---|
| W A S D, mouse | walk and look; Shift faster, C crouch |
| Left button | hold: take off, or put back |
| Right button | look closer |
| E | open and close hood, doors and hatch; pick a part up and turn it in the hand; put it down |
| R / F | hoist up, down |
| Wheel, Q | choose a tool yourself, or let the right one come by itself |
| J / K, N | choose a job; do its next step for me |
| L | headlamp |
| V | fault codes: what a code means, what to look at, and its wire drawn through the van. The wheel goes to the next code, V closes |
| I, H | what is known about the part; help |
| 1 to 6 | go to one of the six views |
| Esc | stop. The parts stay where they lie until next time |

- **The order of the shop holds.** A part behind others does not come off, and the screen names the one in the way. The wrong tool is refused and the right one named. Going back works the same way in reverse.
- **17 jobs**, from the oil filter to the whole van, are the web page's own.
- **Brake calipers** that only have to make room hang from a wire with the hose still on, so no brake fluid is lost; the hose goes along. In a job about the caliper itself they come off for good.
- **Torques** stand on the card (I), one for each size of bolt, from Toyota's manuals for this V6 in the Camry. Where they give none, the card says so. Check them in the van's own manual before you tighten anything.
- **Toyota's part numbers** stand on the card (I) of 291 parts, from a dealer catalog.
- **Bolts:** 307 of the 1,699 fasteners are turned as modeled bolts of the engine, 1,221 have a drawn head, and 171 have none, because a hand or pliers undoes them.
- **The hoist does not come down on you.** It stops as long as you stand under the van.
- **By feel:** nine parts, among them the six spark plugs deep in their wells, cannot be seen when their turn comes. Aim close to where they are, as a mechanic feels for them.
- **Sounds** are computed by `blender/sounds.py`, not recorded.
- It runs inside the editor's Play mode, in Python, so nothing has to be compiled. A Windows app of its own (step 5 below) will need these rules once more, in Unreal's own language.

## The paint shop

Choose **Sienna > Walk through the paint shop** or **Ride along**. This is Paint 2 of the plant in Georgetown, Kentucky, in late 2002, with 570 Siennas in work in red over tan, one more every 58 seconds. It is the first part of the factory.

| Key | What it does |
|---|---|
| W A S D, mouse | walk and look on both floors; Shift faster, C crouch |
| Right button | look closer |
| J / K | next or last of the 20 stations, from the weld shop to assembly |
| T | into the driver's seat of the body beside you, through baths, ovens and booths; T again to get out |
| X / Z | the shop faster or slower: a quarter, real time, 10 or 60 times |
| P | stop the line, start it again |
| I | next page of what is known about the place or the machine you look at; after the last page the panel goes away |
| H, Esc | help; stop |

- **What is real and what is ours.** The outside of the hall is measured from a public laser scan, about 0.5 m exact. The order of the steps, many settings and the wording on the screen come from 36 sources; every line on the screen says whether it is documented, usual at the time, worked out, or our own design. No plan of this shop is published: where each machine stands, the size of the baths, the number of robots and people, and the machines' shapes are our own design.
- **How it was checked.** 24 readers compared every statement with its source. 29 of the first 58 were only partly right and 2 were wrong; all were rewritten. `data/factory/paint.json` holds the statements, `data/factory/machines.json` the cards of the machines.
- **Simplified.** All bodies are Siennas in red over tan, so all of them go through line A and then line B. The real shop had three lines for all its colors. From electrodeposition to cavity wax our line takes 7.6 hours; the published 10 hours include waiting that we do not show.
- **Style.** Bodies and machines are built of 1 cm blocks, the building is not. The garage stays fully realistic.

## What it does

| File | Job |
|---|---|
| `Import/*.glb`, `Import/twin.json` | The shapes, and the table that says where each goes and how big it must be. Written by `blender/export_unreal.py`, not kept in git |
| `Content/Python/twin_import.py` | Imports each part on its own, keeps every triangle, sets positions to 1/1024 cm, gives materials, writes the cards, builds the levels `Van` and `EngineBench` |
| `Content/Python/twin_garage.py` | The garage of the web page with its hoist, twelve ceiling lamps, daylight and a trace of haze. Hangs the van on its hinges |
| `Content/Python/twin_moves.py`, `twin_menu.py` | The menu Sienna. Places are worked out from the table each time, so nothing creeps |
| `Content/Python/twin_shop.py` | The rules of hands-on repair: order, tools, bolts, tables, jobs. Knows nothing of Unreal |
| `Content/Python/twin_play.py`, `twin_screen.py` | The person in the garage, the keys, and the words on the screen |
| `Content/Python/twin_look.py` | Builds the materials: red pearl under clear coat, cast and bare metal, plastic, rubber, cloth, glass, and the walls and floor of the garage. The code for grain, dust, wear and rust is the web page's own, translated by `blender/surface.py` |
| `Content/Python/twin_paint.py`, `Import/paint*` | Builds the level `PaintShop`: hall, machines, 570 bodies, robots, lifts, people, lamps, steam |
| `Content/Python/twin_line.py` | Where every body, robot, lift and carrier is at any second. Knows nothing of Unreal |
| `Content/Python/twin_visit.py` | The visitor: walking, stations, riding along, the words on the screen |
| `Preview/*.jpg` | The same six views, one moment of a repair, a fault code and four of the paint shop, ray-traced from this package. The yardstick for the first pictures from Unreal |
| `Content/Python/twin_measure.py` | Reads the sizes and places back out of Unreal and compares them with the table to 0.05 mm. Recognises a mirrored, turned or wrongly scaled import |

`python3 -B tests/test_unreal.py` checks the package and the scripts without Unreal; with `import` or `moves` it runs one half. `tests/test_play.py` plays all 17 jobs through and then walks, works and saves with keys, mouse and rays against the real shapes. `tests/reach.py` asks for every part whether an eye and a hand can get to it. `BUILD_TWIN.bat` was tried under Wine, not on Windows.

## Paint and light

- **One source.** Every surface formula stands once, for the page. `tests/surface.test.js` runs the page's version and the Unreal version side by side: 524,288 numbers per formula, no difference.
- **The materials compile.** `tests/test_look.py` writes each material out as one shader and gives it to Microsoft's own compiler, the one Unreal uses.
- **The two paint colors** were compared with the owner's photo of the van: same angle, similar evening light. Red against tan is 1.2 to 1 in both. The exact shades need the color code from the label on the van.
- **Lamps** hang as lumens per area, windows as daylight. Each has one light and one visible face, and the face does not light the room a second time.
- **Light where the work is.** Four LED strips of 2,500 lumens on the posts of the hoist and a bar of 1,100 lumens under the open hood. They belong to the garage, not to the van. Before them, the engine bay was so dark that the exposure turned the fenders pink.
- **The headlight** has a stepped mirror behind clear glass and a clear rim round the amber corner, as in the owner's photo. The steps and the ribs of the amber lens are by eye.
- **Window glass** passes 74 % of the light. The US rule asks for at least [70 %](https://www.nhtsa.gov/interpretations/11-000697trooperkile205) in the windshield and the front side windows.
- **The preview** (`blender/preview_unreal.py`) runs these scripts in the stand-in, writes down every lamp, material number and camera they set, and ray-traces exactly that in Blender's Cycles. It is a prediction, not a picture from Unreal.

## Working on it with Claude

Unreal 5.9 has a built-in server for this, [Unreal MCP](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor) (experimental). It is on by default. Turn on the plugin **All Toolsets**, restart, then choose Edit > Editor Preferences > Agentic Workflows > Model Context Protocol > **Generate Client Config** and start Claude Code in this folder. It only listens on your own computer.

## Order of work

1. Every part arrives, in size and in place. *(next: first run)*
2. Paint, metal, rubber and light like the real van. *(built and ray-traced as a preview; to be judged against the first pictures)*
3. Hood, doors, lift, walking, wrench, taking apart. *(built: menu and hands-on repair; to be tried in the first run)*
4. Engine bench with the cards on screen.
5. A Windows app that starts with a double-click.
6. The factory, starting with its paint shop. *(paint shop built and previewed; the other halls come next)*

## Limits

- The shapes are fine meshes, not CAD solids. They are right for looking, measuring to the stated accuracy and training. They are not for making parts.
- Paint and light were judged in a ray-traced preview, not in Unreal yet. Unreal takes shortcuts a ray tracer does not, so its pictures will differ.
- The gas struts of the hatch turn with it but do not get longer.
- The service log, Toyota's maintenance schedule, the job sheets and the films are on the web page only.
- Most sizes inside the van are estimates. Each card says which.
- Outside, the van as modeled is 4,930 mm long, 1,865 mm wide without mirrors and 1,710 mm high, as Toyota publishes. That says nothing about the shapes between those points: they come from one photo.
