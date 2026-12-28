# feel: nothing in the way of playing

## What the musician can do now
- Play at once: letter keys play while a list has the focus, a controller never changes the panel mid-play, all its buttons are remembered, and "Keep what I just played" keeps it in the bars where it was played, also after stopping or moving on.
- Come straight in on the first beat, or be counted in as before ("Count me in"). Recording waits for fewer sounds.
- Tap the shape to hear the string under the finger. One that is gathered in is silent, and the page says why.

## Engine cost, frankly
| 96 kHz, bars 37 to 39 | before | now |
|---|---|---|
| Offline render, nothing moved | 56.5% | 37.3% |
| Offline render, every band moved | 77.1% | 49.8% |
| Playing live, the audio thread alone (3 pairs) | 70 / 61 / 62% | 64 / 58 / 56% |

The third is saved in exports and renders only. PLAYING LIVE IS ONLY 3 TO 6 POINTS LIGHTER. The big saving is the rooms (air.js), and live they are switched off on purpose.

### Why: recordings came out one buffer late
rec1 had `record section` at 12.2 to 13.2 ms off the beat (before: 1.5 to 2.6). It did not happen every time: 1 of the 5 runs of that build that finished (a sixth lost its pretend input).
`slip2.js` holds the engine's clock against the computer's on fresh pages. In one run of three that completed, the engine fell 5 ms behind 0.3 s after a room was built. Building one copies and clears megabytes on the audio thread, which with an input connected is the thread that records.
Not proven: the late take in rec1 came before any room was built in that step, so for that one run this is the likely cause, not a caught one. What differed on the audio thread by then was the extra module loaded when the engine starts. Both are gone live: the module is never loaded there, both halls are made before the first note as they always were.
After: `record section` alone, 6 of 6 at 1.5 to 2.6 ms (one beat in some runs 3.8 to 3.9, as on the base), second round 2.8 to 3.8 (one beat up to 5.2, as on the base), delay grew 2.9 to 3.1 ms. `record timing` alone: 0.23 to 0.50 ms from a stop, 1.84 to 3.7 along with the song, 6 of 8 runs. The other two failed. I did not keep their output, but the base fails the same way 2 times in 4 ("The input was unplugged", the pretend sound card goes away). 96000, 44100 and playing: no breaks.

## Sound before and after (compare.js, both pages in one tab, same recordings, same dice; sound.txt)
Every instrument, all dials up, every built-in sound, moved bands, space, other bars: -61 dB or lower. Two renders of the OLD page already differ by about -68.
Above the limit: Grit on the whole mix, -48.9 dB (old against old: -54.4). Grit rounds the mix to nine steps, so a difference of -61 before it can flip a step after it. What goes into it is within the limit.

What changed in the sound: rooms leave out what lies above 24 kHz (the recordings have nothing there; exports only); a struck note of the song stops when less than a ten millionth of its energy is left; a slow lift is a written line instead of an oscillator. I also tried writing down the slow PITCH tide: it saved nothing and was off by up to -40 dB, so it is not in.

## Text for the README
- Instruments: "**Count me in** chooses between two bars of the song first and starting on the first beat of the section. **Keep what I just played** keeps your last phrase in the bars where you played it. While a section goes round it keeps the whole round. If the song stood still, it begins at the playhead."
- Controller: "With Instruments open, the drum and melody buttons play the instruments of those bands, and are recorded and kept like everything else."
- Shape: "Tap the strings to hear them."
- "How the mix is made", replace the last line: "An export at 96 kHz takes about 37% of real time in the fullest part of the starter song, and about 50% with every band moved. Playing live costs more, because recording must never wait."

## Existing test to change
`after` clicks the Instruments tab after the controller connects, because the panel used to flip. Now that click closes it. Take out `await p.click('.tabs [data-v=play]');` between `gpOn=true);await w(200);` and `const n=`. old.test.js is the whole file with only that changed. All 27 steps pass with it; unchanged, `after` fails and the other 26 do not touch that line.

## Latency
Only the 3 ms the page added in `pluck` are gone (key.js: asked for 3.0 ms ahead, now 0). Making a note takes 0.4 ms. The 10 ms buffer was not touched and no smaller one is offered: it cannot be judged without a real interface.

## Not done
Layering over a loop. The smallest stable buffer. Lighter rooms live. The Ring fault is only partly as reported: the first name was already beside the ring; what lay under it was the middle of its button.

## Not tested
A real controller, MIDI keyboard, interface, Windows, Firefox, Safari. Nobody has listened. Instruments made from your own recordings, and the moods, were not compared before and after. Newcomers were random taps by a script, so "understands within a minute" is not shown. Straight in on a first visit was not timed.

## Attack here
1. `lately()` in feature.js: phrases, rounds, tempo changed while playing, takes already there.
2. With Instruments open and a band on a built-in sound, its button plays the nearest real instrument, not that sound. Only instruments can be kept.
3. `riseOf` in voice.js relies on how Chrome runs an unheard oscillator. Elsewhere the slow lift may start at another point.
4. `fetchCasts`: what is fetched first, and a shelf that fails half way.
5. A tap on the shape is silent while an input is connected, and with "Sound as I shape" off.

## Files
make.py runs edits.py (faults) and cost_edits.py (engine) over feature.js, air.js, voice.js. Proof: faults.js, keep.js, ring.js, newcomer.js, wait2.js, cost.js, micro.js, conv2.js, live.js, compare.js, airtest.js, slip2.js, key.js.
