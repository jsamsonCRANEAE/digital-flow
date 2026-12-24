# Mitten Hollow

A cozy snow-day game for Windows. Pack snowballs, start fights with your friends, build snowmen,
sled down Big Hill, skate the pond, sit by the fire with cocoa, and pet Biscuit the dog,
who follows you everywhere and digs for every snowball you throw. There is a cat, too. It does not follow anybody.

The whole hollow is made of small voxels and lit by rays traced through them: sun shadows, light bouncing off
coats and cabins, lamplight, sunbeams and reflections in the ice. Shade is drawn in pixel ink: light hatching on quiet
days, and bold cross-hatching, ink outlines, speed lines and impact stars while a snowball fight lasts. Nobody loses anything here. A bonk just gets you a hatful of snow and a giggle.

## Play

Run `MittenHollow.exe`. It is one file with nothing to install. Windows may show a blue "Windows protected your PC"
box because the file is not code-signed: choose **More info**, then **Run anyway**.

It wants a graphics card with Vulkan (Direct3D 12 is the fallback). The rays are traced in ordinary shaders, so an RTX card
is not needed. Without either, the game starts with a simpler picture and no rays.

| Setting | What it does |
|---|---|
| Picture | Light (no bounce light or sunbeams), High, Ultra, Extreme. The first start picks one from your kind of graphics card |
| Motion blur | Off, Soft, Full |
| Ink | Off, Soft, Bold: hatching in the shade, and the inked look of snowball fights |
| Lens and foreground | Pine boughs and big flakes near the lens, and soft focus |
| Twelve words | What makes it look real, one word at a time. See below |
| Keep it smooth | Lowers the drawing size, then the number of rays, when frames take too long. On by default |

If it still feels slow, set Picture to **Light**. If motion bothers you, turn Motion blur off and set Ink to Off.
Press F3 to see frames a second.

| | Keyboard & mouse | Xbox | PlayStation | Nintendo |
|---|---|---|---|---|
| Walk | WASD | Left stick | Left stick | Left stick |
| Run | Shift | Hold LB, or click the left stick | Hold L1, or click | Hold L, or click |
| Look | Mouse | Right stick | Right stick | Right stick |
| Throw (hold to wind up) | Left click | RT | R2 | ZR |
| Pack snowballs | Right click or R | LT | L2 | ZL |
| Duck / hop | Ctrl or C / Space | B / A | Circle / Cross | A / B |
| Talk, use, sit, pet, ring the bell | E | X | Square | Y |
| Roll a snowball / set it down | F | Y | Triangle | X |
| Build a snow wall (3 balls) | Q | RB | R1 | R |
| Snow angel / photo mode | X / H | D-pad down / right | D-pad down / right | D-pad down / right |
| List / pause | Tab / Esc | D-pad up / Menu | D-pad up / Options | D-pad up / + |
| Menus: choose / back | Mouse | A / B | Cross / Circle | A / B |
| Full screen / frame counter | F11 / F3 | In settings | In settings | In settings |

### Bluetooth controllers

Pair the controller with Windows once; after that the game finds it by itself, also while it is running.

1. Put the controller in pairing mode. **Xbox:** switch it on, then hold the small pair button on top for about three seconds, until the
   Xbox button flashes fast. **PlayStation 5 / 4:** hold Create (PS4: Share) and the PS button until the light bar flashes. Others: see their manual.
2. In Windows, open **Settings > Bluetooth & devices > Add device > Bluetooth** and pick the controller.
3. Start the game. The title screen says "Controller ready", and prompts show your controller's own button names.

If the controller falls asleep or its battery runs out, the game pauses until you switch it back on. You can change between controller and
mouse at any time. In Settings: Look speed, Controller rumble (Off, Soft, Full), and Controller buttons if the names shown are wrong.

Finish all nine things on the first list for a small surprise.

### Twelve words

"Make it look real" says almost nothing. These twelve terms say exactly what to build, and the hollow now has all of them, in voxels:
procedural noise, normal mapping, roughness, ambient occlusion, soft shadows, subsurface scattering, planar reflection, water caustics,
Fresnel rim light, volumetric fog, emissive bloom and ACES film tone. (The list comes from a reel by ali.builds.things.)

Open **Settings > Twelve words**. Each one shows its own spot in the hollow with a line across it: without on the left, with on the right.
Switch off any you don't like. The last two change the whole picture, so they come and go instead. Light, High and the simple renderer leave some out.

Good places to look: the pond from close by (stones, sleepy fish, and your friends upside down), banners and pines against a low sun,
the brass bell, and the mist before sunrise.

### The cat

Somewhere in the hollow lives a cat with four white mittens. It suns itself on porches, on the cocoa hut's counter and on the logs by the fire.

- **Don't run at it.** It leaves. Stand still nearby instead: it looks at you, blinks slowly, and comes over when it feels like it.
- **Hold out a mitten** (E, or X on an Xbox controller) once it is at your feet.
- **Sit by the fire** after that, and one day it falls asleep on your lap, purring. It stays for as long as you sit.
- **Its name is up to you.** Your friends each call it something else, until you decide. You can change it on the Friends page.

Trust only ever grows. Nothing you do loses it, and no snowball ever hits the cat.

### Friends who remember

Juniper, Bram, Wren, Otis and Pip listen now. Walk up to one of them and press E (X on an Xbox controller).

- **Yesterday:** they mention things you really did the day before: a fight, a fast sled ride, a snowball down somebody's neck.
- **Five stories:** three little dots over a friend mean that friend has something to tell you. Each story comes in a few parts, usually on
  different days, and some parts ask you to do something together. Red dots: that friend is waiting for you there.
- **The Friends page** in the diary keeps what they have told you and what they asked for. Favours are also in blue under your list.

A story never runs out and nobody minds how long you take. One of them asks you to choose, and both answers are good ones.

### Tomorrow

Your cabin is the one with the red mailbox. Go to bed there whenever you like: the snow covers every footprint, and you wake to a new day.

- **Weather:** soft snow, bright and still, big fat flakes, frosty mist, or wind. Bedtime tells you what tomorrow brings.
- **A short list:** five ideas a day. Any three make a good day, and nothing happens if you do none.
- **A small surprise:** when the flag on your mailbox is up, somebody left something nearby. Some surprises only come after dark.
- **The diary:** one page a day, in the pause menu.

Night falls about twenty minutes after breakfast, and then waits for you. Nothing expires, no days are counted against you, and a surprise you
did not find comes back another day. Your snowmen stay (the twelve newest); small snow walls melt overnight.

## Build

Made with [Godot 4.6.3](https://godotengine.org) (Forward+ renderer). Every mesh, texture and sound is generated by the
code in this folder; the only outside assets are two fonts, Jersey 15 and Pixelify Sans (SIL Open Font License, `fonts/OFL-*.txt`).

```sh
godot --headless --path . --import
godot --headless --path . --export-release Windows build/MittenHollow.exe   # needs the 4.6.3 export templates
GODOT=/path/to/godot tools/test.sh                                          # logic checks, about a minute
GODOT=/path/to/godot tools/bake.sh                                          # after changing the world: re-bake voxels and ray grid (numpy scipy)
python3 blender/build.py                                                    # after changing a movement: rebuild baked/moves.json (Blender's bpy 5.3.1)
python3 tools/make_audio.py                                                 # re-synthesise the sounds (numpy scipy soundfile)
```

| Where | What |
|---|---|
| `scripts/main.gd` | Start-up, the day's list, prompts, saving, input map |
| `scripts/world.gd` | Terrain, village, trees, day and night, collisions |
| `scripts/kid.gd`, `player.gd`, `npc.gd`, `dog.gd` | Characters, camera, friends and rivals |
| `scripts/cat.gd` | The cat: where it sits, when it comes over, what it is called |
| `blender/` + `scripts/moves.gd` | Every movement, key-framed in Blender, and the player that blends them |
| `scripts/ink.gd` + `shaders/rt.gdshaderinc`, `hull.gdshader` | Pixel hatching, outlines, impact stars, speed lines |
| `scripts/days.gd` | A new day: weather, short list, surprises, diary |
| `scripts/friends.gd` | Talking, the five stories, and what they say about yesterday |
| `scripts/pad.gd` | Controllers: button names, rumble, reconnecting |
| `scripts/balls.gd`, `fight.gd`, `builds.gd`, `sled.gd` | Snowballs, match rules, snowmen and walls, sledding |
| `scripts/vox.gd` | Turns smooth shapes into voxel meshes |
| `scripts/rays.gd` + `shaders/rt.gdshaderinc` | The ray tracer: a 512 x 128 x 512 grid of 25 cm cells walked per pixel |
| `scripts/lens.gd` + `shaders/*.glsl` | Sunbeams, mist, dark gaps and motion blur |
| `scripts/words.gd` + `shaders/matter.gdshaderinc` | The twelve words: switches, viewpoints, and what each material is like |
| `scripts/mirror.gd` + `shaders/ice.gdshader` | The pond: a second camera under the ice, stones, caustics and fish |
| `scripts/near.gd`, `pace.gd` | Foreground and focus; the frame-rate keeper |
| `scripts/trails.gd` + `shaders/snow.gdshader` | Footprints pressed into the snow |
| `tools/probe.gd` | Test and screenshot harness (`-- --test=...`, `-- --shot=...`) |
