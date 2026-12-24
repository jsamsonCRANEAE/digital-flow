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
| Drop | Lowers the guitar 0 to 12 semitones. 5 takes standard tuning to B |
| Sustain | Compressor amount and how long notes hang on |
| Drive | How hard the LED clipper and then the 4-track preamp are pushed |
| Tone | Dark to bright |
| Overtones | String resonance, notes ringing behind the bridge, and added harmonics |
| Bowed Pad | A bowed-string layer that follows your playing |
| Chorus | Stereo bucket-brigade chorus |
| Space | Gated multi-tap reverb |
| Mix | Blend with the dry signal |

Clean, Edge and Dist are the three voicings. The presets **ROCKMAN Riff**, **Dream Police**, **Lonely Fight** and **You Got It** were set by measuring against those songs.

### Lofi controls

Low-pass, Warmth, Room, Wow / Flutter, Vinyl Noise and Phone each have an on/off button. Tape Pitch shifts pitch without changing speed, because a live plugin can't slow the track down.

## How close is Rockman to the real thing?

Close in tone, not identical, and **nobody has done a listening test**. It was tuned by measurement:

1. The guitar was separated from 30-second previews of four mk.gee songs.
2. Its notes were transcribed, played with clean guitar samples, and run through the plugin.
3. The voicing was fitted until the result measured like the record.

One part of each song was used for tuning and another part was kept back as a test. The figures are the average (RMS) difference in tone curve, 80 Hz to 5 kHz, for the shipped presets. The last column shows how much two parts of the same record differ from each other, so matching it is about as good as this test can show.

| Preset | Tuned part | Part kept back | Record against itself |
| --- | --- | --- | --- |
| ROCKMAN Riff | 2.1 dB | 3.2 dB | 2.9 dB |
| Dream Police | 3.1 dB | 4.3 dB | 2.9 dB |
| Lonely Fight | 3.6 dB | 4.7 dB | 6.4 dB |
| You Got It | 4.1 dB | 8.5 dB | 10.9 dB |

How each octave dies away after a chord differs by 3.7 dB (ROCKMAN Riff preset, against chords from ROCKMAN and Lonely Fight).

**What doesn't match:** on the ROCKMAN single, notes jump out of the background about 20 dB more than on the record. Part of that is probably the test, because the transcription leaves silent gaps where the record keeps ringing. Separating a guitar from a finished mix by machine also leaves errors in the target itself.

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

These were read as search extracts, not full pages.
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
