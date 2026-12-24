# Swell

A music workstation prototype where the arrangement is one shape. If a note is inside the shape, you hear it.

Open `index.html` in a browser, and keep the `art` folder beside it. There is no build step and nothing loads from the web.

Melody sits above a horizon and rhythm below it. Time runs along the horizon.

- **Play**: the dial is both the play button and the playhead. Tap it, drag it, or drag along the horizon
- **Shape**: pull the upper edge for melody, the lower edge for rhythm. While it plays, take hold of a handle on the moving line to perform that edge
- **Draw, Step, Flip**: sculpt freely, cut two-bar blocks, or make exceptions
- **Rows**: each sound has its name, level and mute beside its band. Tap a name to open its loop in place, drag it to reorder
- **Instruments**: each sound has one on the playhead. It plays every note, and you can tap it to play it yourself. Turn the motion off under the tempo button
- **Sections**: tap a name on the horizon to loop, duplicate, delete or reshape it
- **Controller**: pair an Xbox, PlayStation or similar game controller over Bluetooth and press a button on it
- **Loops**: drop in audio files, or record from an audio interface
- **Export**: a zip with a 24-bit WAV mix, a MIDI file with one track per built-in sound, and your own loops as WAV at the rate they were stored
- Keys: Space plays, Ctrl or Cmd+Z undoes, Esc closes; with the shape focused, arrows move by bar and nudge the upper edge (Shift for the lower edge). Ctrl or Cmd with the wheel zooms

## Playing it with a controller

The left hand is melody and the right hand is rhythm, as in the shape.

| Control | Does |
|---|---|
| Left trigger, right trigger | Squeeze the melody side, squeeze the rhythm side. Let go and it swells back |
| Right shoulder | Keep: write squeezes, notes and effects into the song. Press again to stop |
| Left shoulder | Undo |
| D-pad | Bells, lead, chords, bass |
| Left stick | Notes around the rim, always in key. Flick harder for louder |
| Face buttons | Kick, clap, hats, perc. Hold for a roll |
| Right stick | Effects: left dark, right thin, up space, down grit |
| View, Menu | Next shape, play or stop |
| Click left stick, click right stick | Change sound, hold the effect |

If a button does the wrong thing, use **Teach buttons**. Without a controller, play the one on screen.

## Recording at 96 kHz on Windows

Use Chrome or Edge. Browsers follow the rate Windows has set for the device, so set it first:

1. Set the interface to 96 kHz in its own control panel.
2. In Windows, open Settings, System, Sound, pick the interface's input, and set its format to 96000 Hz. Do the same for its output.
3. In Swell, open **Loops**, choose the input and press **Connect input**. The line under the meters shows the rate that really arrives.
4. Press **Measure delay** once, with an output patched into the input or a headphone held to the mic.

**Record** starts at the next bar if the song is playing, or after a one-bar count-in if it is not. **Keep what I just played** cuts the last bars from a 45-second memory.

Browsers do not use ASIO drivers, so monitor through the interface's direct monitoring, not through Swell. Recordings stay in the browser you made them in; export to keep a copy.

`RESEARCH.md` covers the idea, prior art and measurements.

## Tests

    node test/swell.test.js                  # all
    node test/swell.test.js gestures layout  # some

    node test/record.test.js 96000           # also 44100, playing and timing; Linux with PulseAudio

Needs Playwright. The `files` test also needs Python 3 with `mido`. Tests: `gestures ride layout audio files pad fx loops instruments font`.

## The instruments

`art/instruments.py` models and animates them in Blender and renders them with Cycles. `art/instruments.blend` is the finished scene: open it in Blender and press Play.

    pip install bpy==5.3.1 pillow                  # Python 3.13
    python art/instruments.py render drum          # one, or none named for all of them
    python art/instruments.py sheet                # pack the frames into instruments.webp

## The typeface

Skywater was drawn for Swell. Every crossbar and joint sits on one horizon, and the parts of a letter above and below it have separate weights: `MELO` for melody, `RHYT` for rhythm, each 0 to 100. Letters never change width, so names can move with their sound without anything shifting.

    pip install fonttools brotli
    python font/build.py                           # writes the font files and updates index.html

To use it elsewhere, install `font/Skywater.ttf`. It has six named styles: Light, Regular, Medium, Bold, Melody and Rhythm.

## Repeating the measurements

    cd research
    python3 fetch.py      # note data only, about 1 to 2 minutes per third; run "0 3", "1 3", "2 3" side by side
    python3 fit.py 2      # two edges, one curve and scrambled songs
    python3 order.py      # which stacking order works

Needs `numpy`.
