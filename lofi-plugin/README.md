# Lofi Filter (Windows plugin)

A lofi effect with a second, separate effect called **Rockman**: direct-recorded baritone guitar in the style of mk.gee. It comes as VST3, CLAP and VST2, 64-bit Windows.

**Download:** [`dist/LofiFilter-Windows-VST3.zip`](dist/LofiFilter-Windows-VST3.zip)

![The plugin window](docs/screenshot.png)

## Install

1. Close your DAW and unzip the download.
2. Copy the folder `LofiFilter.vst3` to `C:\Program Files\Common Files\VST3\`.
3. Open the DAW, rescan plugins, and add **Lofi Filter** as an effect.

VST3 is right for almost every DAW. `build-windows.sh` also makes CLAP and VST2 versions in a second zip, which isn't stored here because of its size. Pro Tools only loads AAX plugins, so it can't use this one.

The files are not code-signed. If Windows blocks them, open the zip's Properties and tick **Unblock** before extracting.

## Using it

| Action | Result |
| --- | --- |
| Drag a knob, or use the wheel | Change the value. Hold **Shift** for fine steps |
| Double-click, right-click or Ctrl-click a knob | Reset it |
| Click the preset name | Open the preset list. Red dots mark presets that use Rockman |
| Drag the bottom-right corner | Resize the window |
| Click the picture | Pluck it |

**Put it on a guitar DI track** (no amp sim before it) for the Rockman sound. Any guitar works: **Drop** lowers it into baritone range. If you play a real baritone, set Drop to 0. Peaks around -12 dBFS going in are about right.

### Rockman controls

| Knob | What it does |
| --- | --- |
| Drop | Lowers the guitar 0 to 12 semitones. 5 takes standard tuning to B, 4 matches a guitar tuned down two whole steps |
| Sustain | Compressor amount and how long notes hang on |
| Drive | How hard the LED clipper and then the 4-track preamp are pushed |
| Tone | Dark to bright |
| Overtones | String resonance, notes ringing behind the bridge, and added harmonics |
| Bowed Pad | A bowed-string layer that follows your playing |
| Chorus | Stereo bucket-brigade chorus |
| Space | Gated multi-tap reverb |
| Mix | Blend with the dry signal |

Clean, Edge and Dist are the three voicings. The presets named after songs (ROCKMAN Riff, Dream Police, Lonely Fight, You Got It, Little Bit More, How Many Miles, Are You Looking Up) were set by measuring against those songs. **Volume On 10** is the fully distorted version, and **Tape Vibrato** adds tape wobble and a small drop.

**Play it with your hands.** Soft notes stay clean and hard notes distort. Your guitar's volume knob does the same job: 10 is dirtiest, and 6 to 7 is a good place to start.

### Lofi controls

Low-pass, Warmth, Room, Wow / Flutter, Vinyl Noise and Phone each have an on/off button. Tape Pitch shifts pitch without changing speed, because a live plugin can't slow the track down.

## How close is Rockman to the real thing?

**Not a match, and nobody has done a listening test.** Measured, it is closer to the records than a clean guitar or an ordinary effects chain, but software can still tell it apart from mk.gee almost every time.

The test: separate the guitar from 30-second previews of seven songs, transcribe it, play the same notes on clean guitar samples through the plugin, and measure the difference. Settings were tuned on the first 15 seconds of each song and scored on the last 15. A second, independent set of measurements was never tuned to.

| Lower is closer | Tuned measurements | Independent measurements |
| --- | --- | --- |
| Clean guitar, no effects | 1.93 | 2.17 |
| First version of Rockman | 1.55 | 1.71 |
| Ordinary chain (compressor, drive, EQ, chorus, room), tuned per song with the same care | 1.08 | 1.65 |
| **Rockman now** | **0.98** | **1.46** |
| A different mk.gee song | 1.25 | 1.29 |
| Another part of the same song | 0.71 | 0.90 |

The lead over the ordinary chain is small, seven songs is a small sample, and the last 15 seconds were looked at more than once along the way.

**What still doesn't match**

- On ROCKMAN's stabs, notes fall about 2 dB after the attack. The record falls about 5 dB.
- Hard and soft notes come out more even than on the record.
- Full chords blur a little in the pitch shifter. Tuning the guitar down and setting Drop to 0 avoids that.
- You Got It changes tone halfway through, so it has a dark and a bright preset.

In the code, `[S]` marks a figure taken from a source below, `[M]` one fitted to the recordings, and `[E]` an estimate. No audio from the songs is stored here.

- **Sourced:** baritone-strung offset guitar with flatwounds, direct into a Tascam 424 preamp; the preamp clips in its op-amps and has shelving EQ at 100 Hz and 10 kHz; X100 clean, edge and distortion voicing directions; chorus delay of 17-23 ms; MN3011 reverb tap positions; bowed-pad guitar synth layer.
- **Fitted:** final EQ, string and pickup curves, and how fast the highs fade after a pluck.
- **Estimated:** drive amounts, how loud the behind-bridge overtones are, reverb gate timing, and the pad's timbre.

Your hands, strings and guitar matter as much as the chain.

<details><summary>Sources</summary>

- [Gearnews: the mk.gee guitar tone](https://www.gearnews.com/the-mk-gee-guitar-tone-perfect-match/)
- [MusicRadar: Mk.pre and the Portastudio preamp](https://www.musicradar.com/music-tech/before-this-plugin-the-only-way-to-get-this-tone-was-by-chasing-down-old-hardware-or-buying-boutique-pedals-audio-hertzs-mk-pre-recreates-the-tascam-portastudio-preamp-that-colours-mk-gees-sought-after-guitar-tone)
- [Internet Tattoo: mk.gee guitar sound and tone](https://www.internettattoo.com/blog/mk-gee-guitar-sound-and-tone)
- [VGuitarForums: mk.gee rig thread](https://www.vguitarforums.com/smf/index.php?topic=37850.0)
- [Aion FX: 424 tape preamp](https://aionfx.com/project/424-tape-preamp/) and its [build document](https://aionfx.com/app/files/docs/424_preamp_documentation.pdf)
- [PedalPCB forum: Rockman X100 schematic](https://forum.pedalpcb.com/threads/rockman-x100-rev-10-schematic-release.18863/)
- [FreeStompBoxes: Rockman X100](https://www.freestompboxes.org/viewtopic.php?t=30954)
- [DIYStompboxes: X100 threads](https://www.diystompboxes.com/smfforum/index.php?topic=126919.0)

The pages above were read as search extracts. These were read or watched in full:

- [Ben Provencial: mk.gee's guitar tone the easy way](https://www.instagram.com/reel/DLsbkaqJ7so/) (touch response, volume knob, distorted reverb tails, tuning)
- [Northern Valley Audio: how to get the mk.gee guitar tone](https://www.northernvalleyaudio.com/blog/modern-indie-guitar-tone-settings) (small pitch drop, tape wobble, short gated reverb)
- [Noise Chest: Are You Looking Up](https://noisechest.com/articles/mk-gee-are-you-looking-up) (fairly clean and bright, slightly crunchy, chorus)
</details>

## Building

On Debian or Ubuntu:

```bash
sudo apt install cmake git zip g++-mingw-w64-x86-64-posix
./build-windows.sh
```

| Path | Contents |
| --- | --- |
| `src/dsp/` | The sound. Header-only C++, no dependencies |
| `src/LofiPlugin.cpp`, `src/LofiUI.cpp` | Plugin and interface, built on [DPF](https://github.com/DISTRHO/DPF) |
| `art/` | Blender Cycles scenes for the whole interface. `layout.py` holds every position |
| `assets/lofi.pak` | The rendered frames |
| `tests/` | `render.cpp` processes a WAV offline, `checks.cpp` stress-tests the engine |
| `patches/` | A DPF fix for parameter changes sent while the transport is stopped |

To re-render the artwork, install Blender's Python module (`pip install bpy`), run `controls.py`, `panel.py` and `heroes.py`, then `pack.py`.

"Rockman" is someone else's trademark. That's fine for your own use, but rename the effect before selling this. The project isn't affiliated with mk.gee, Tascam or the trademark's owner.
