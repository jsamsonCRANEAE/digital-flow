# Sienna Twin in Unreal Engine 5.9

The whole van (314 parts) and the engine bench (685 different parts, 1,722 pieces) as separate solids, each in its place, each with its card: what it does, what backs its size, the published sizes with their source, and what the inspection said.

**Status: ready to import, not yet seen in Unreal.** There is no Unreal where this was made. The files were checked there, and the scripts were run against a stand-in that knows only the names in Epic's Python reference (5.8, the newest there is). The first run on a real PC decides.

## First run

You need Windows with Unreal Engine 5.9 from the Epic Games Launcher. Epic [recommends](https://dev.epicgames.com/documentation/en-us/unreal-engine/hardware-and-software-specifications-for-unreal-engine) 32 GB of memory and a DirectX 12 card with 8 GB or more.

1. Unpack the zip to a folder without spaces in its path, such as `C:\SiennaTwin`.
2. Double-click `BUILD_TWIN.bat`. It imports, measures, shows the result and opens the van.
3. The last line should read `RESULT: everything arrived, in size and in place.` If not, `Saved\Twin\measure.txt` names what is off.

Inside the editor the same is Tools > Execute Python Script > `Content/Python/twin_all.py`. It can be run again at any time and adds nothing twice.

## What it does

| File | Job |
|---|---|
| `Import/*.glb`, `Import/twin.json` | The shapes, and the table that says where each goes and how big it must be. Written by `blender/export_unreal.py`, not kept in git |
| `Content/Python/twin_import.py` | Imports each part on its own, keeps every triangle, sets positions to 1/1024 cm, gives materials, writes the cards, builds the levels `Van` and `EngineBench` |
| `Content/Python/twin_measure.py` | Reads the sizes and places back out of Unreal and compares them with the table to 0.05 mm. Recognises a mirrored, turned or wrongly scaled import |

`python3 -B tests/test_unreal.py` checks the package and the scripts without Unreal.

## Working on it with Claude

Unreal 5.9 has a built-in server for this, [Unreal MCP](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-mcp-in-unreal-editor) (experimental). It is on by default. Turn on the plugin **All Toolsets**, restart, then choose Edit > Editor Preferences > Agentic Workflows > Model Context Protocol > **Generate Client Config** and start Claude Code in this folder. It only listens on your own computer.

## Order of work

1. Every part arrives, in size and in place. *(next: first run)*
2. Paint, metal, rubber and light like the real van.
3. Hood, doors, lift, walking, wrench, taking apart.
4. Engine bench with the cards on screen.
5. A Windows app that starts with a double-click.
6. The factory, with its own paint shop.

## Limits

- The shapes are fine meshes, not CAD solids. They are right for looking, measuring to the stated accuracy and training. They are not for making parts.
- Most sizes inside the van are estimates. Each card says which.
- Outside, the van as modeled is 4,930 mm long, 1,865 mm wide without mirrors and 1,710 mm high, as Toyota publishes. That says nothing about the shapes between those points: they come from one photo.
