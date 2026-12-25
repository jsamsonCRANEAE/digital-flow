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

### Getting the Rockman sound

1. Put the plugin on a guitar DI track, with no amp sim before it.
2. Pick a preset with a red dot, such as **Lonely Fight** or **ROCKMAN Riff**.
3. Click **MATCH MY GUITAR** and play normally for about ten seconds. The plugin corrects your guitar's level and tone towards the guitar the presets were made with. Right-click the button to clear it.
4. Click the arrows on **VOICE** to try the other songs' voicings with the same knob settings.

**Tuning.** Fan and forum sources put mk.gee's guitar in A standard. Drop 7 gives you that from a normally tuned guitar, and the song presets use it, with two exceptions. ROCKMAN Riff uses 5, because its stabs came out closer to the record that way. Are You Looking Up uses 4, because he is reported to use a capo there. If you play a real baritone, set Drop to 0.

**Playing.** Use your fingers, near the neck, with big differences between soft and hard notes. Heavy flatwound strings help.

### Rockman controls

| Knob | What it does |
| --- | --- |
| Drop | Lowers the guitar 0 to 12 semitones. From standard tuning, 7 gives A, 5 gives B and 4 gives C |
| Sustain | Compressor amount and how long notes hang on |
| Drive | How hard the LED clipper and then the 4-track preamp are pushed |
| Tone | Dark to bright |
| Overtones | String resonance, notes ringing behind the bridge, and added harmonics |
| Bowed Pad | A bowed-string layer that follows your playing |
| Chorus | Stereo bucket-brigade chorus |
| Space | Gated multi-tap reverb |
| Mix | Blend with the dry signal |

Clean, Edge and Dist are the three clipping modes. **Voice** sets everything the knobs don't: tone match, how fast notes fall after the attack, stereo width, reverb tail and more. Each voice was fitted on one reference song, and **Standard** is the middle of them all. Treat them as flavours: a check on unseen passages found that a song's own voice was no closer to that song than the other voices were. **Volume On 10** is the fully distorted version, and **Tape Vibrato** adds tape wobble and a small drop.

**Play it with your hands.** Soft notes stay clean and hard notes distort. Your guitar's volume knob does the same job: 10 is dirtiest, and 6 to 7 is a good place to start.

### Lofi controls

Low-pass, Warmth, Room, Wow / Flutter, Vinyl Noise and Phone each have an on/off button. Tape Pitch shifts pitch without changing speed, because a live plugin can't slow the track down.

## How close is Rockman to the real thing?

**Not a match, and nobody has done a listening test.** Measured, it is closer to the records than a clean guitar or an ordinary effects chain, but software can still tell it apart from mk.gee almost every time.

The test: separate the guitar from 30-second previews of seven songs, transcribe it, play the same notes on clean guitar samples through the plugin, and measure the difference. Each song's settings were tuned on its first 15 seconds and scored on the last 15. A second, independent set of measurements was never tuned to.

| Lower is closer | Tuned measurements | Independent measurements |
| --- | --- | --- |
| Clean guitar, no effects | 1.93 | 2.17 |
| First version of Rockman | 1.55 | 1.71 |
| Ordinary chain (compressor, drive, EQ, chorus, room), tuned per song with the same care | 1.08 | 1.65 |
| Previous version of Rockman | 0.98 | 1.46 |
| **Rockman now** | **0.81** | **1.35** |
| A different mk.gee song | 1.25 | 1.29 |
| Another part of the same song | 0.71 | 0.90 |

An independent audit then gave the ordinary chain the same ten-band tone match and tried new measurements on unseen passages. Rockman stayed closer on texture, meaning how the sound moves (25% better, on all seven songs), and on the independent score (15%, six of seven). On the tuned score the two were about level, and one new measurement showed no difference. Whether this version beats the previous one is likely but not proven: seven songs is a small sample, and the last 15 seconds were looked at more than once along the way.

**What still doesn't match**

- It is too dark between 2 and 5 kHz and somewhat too narrow in stereo.
- Accents are too even. Hard and soft notes differ more on the records.
- On ROCKMAN's stabs, notes fall about 3 dB after the attack. The record falls about 5 dB.
- You Got It is the weakest song. It changes tone halfway through, so it has a dark and a bright preset.
- Full chords blur a little in the pitch shifter, more so at Drop 7. Tuning the guitar down and setting Drop to 0 avoids that.

**Other guitars.** The presets were made with one clean electric guitar. On a duller guitar 15 dB quieter, matching improved the score from 1.49 to 0.71. An acoustic improved a little (0.99 to 0.89) and a nylon-string didn't (0.95 to 0.99).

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
- [VGuitarForums: tuning and string discussion](https://www.vguitarforums.com/smf/index.php?topic=38166.0)
- [OffsetGuitars: baritone Jaguar thread](https://www.offsetguitars.com/forums/viewtopic.php?t=127478)
- [Fretboard Journal: gear check](https://www.fretboardjournal.com/video/gear-check-the-guitarists-in-dijons-touring-band/)
- [Rainger FX: Reverb-X](https://www.raingerfx.com/shop/p/reverb-x) (gated, distorted reverb)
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
