# moves: a sound that changes through the song

## What the musician can do now
- Press **Keep what I turn** under the dials (it starts the song), turn a dial, and the song remembers it for as long as the hand is on it. Let go, and what was there before carries on. The same in Mix with **Keep what I move**: lead a name across the room and its place and loudness are remembered.
- See it: a quiet line across the band that plays the instrument, always on the song. Touch the dial (or tap the line) and the line opens out over that side of the song. Draw along it, pull it up and down, or use Step, as with the cords. **Draw Brightness** starts a line without playing.
- Clear it: **Clear Brightness** for the song, **Clear Brightness** or **Clear movement** in a section's own menu, **Clear movement** for a band in Mix. Each gesture is one Undo.

## How it works, in short
- `S.moves['bone.open']`, `['lead.vol']`, `['lead.pan']`: four values a bar, null = the dial's own value, straight lines between them. Four a bar is one value a beat: a wobble faster than that is not kept.
- Keep off: a dial changes the whole song, or, if the playhead stands where the song moves it, that stretch up or down as a whole. The line shows it.
- A movement belongs to the instrument, as its dials do, and counts only while a band plays it.
- `dialAt(G,k,t)` is `dialOf` at a moment. `emit` tells the graph where the song is (`mvStep`). A note that has movement under it gets its lines written for its whole length when it starts (`mvTie`), the same live and in an export. Live it stays tied: a hand rewrites the rest of the line (`H.steer`). Space and places are ramps, a sixteenth at a time.
- `dialOf` still means the dial's own value. Takes use only that and what was stored with them.

## Text for the README
- Instruments: "**Keep what I turn** makes the song remember a dial while you turn it. Its line lies on the band that plays it. Touch the dial to open the line out, then draw on it or pull it. A dial the song moves has a full knob and goes along by itself. With Keep off, a dial changes the whole song, or, where the song moves it, all of that stretch."
- Mix: "**Keep what I move** does the same for a band's place. Near and far, and left and right, are two lines."
- Sections: "Movement goes along when a section is moved, copied or cut, and when another shape is chosen."
- Controller, Keep: "also what you turn on the dials or move in the room"

## Measured
- No movement: every instruction to the audio engine is the same as on the base, to the last digit, for 5 renders of 11,015, 697, 5,931, 6,490 and 3,663 instructions (t1.js). Audio itself can't be compared bit for bit: two renders by the base differ too.
- Live against export: the 9 lines written for held notes over six bars, and 1,032 to 2,411 targets for spaces and places, are identical (test.js, t5.js).
- A held note under a moving dial is within 0.1 to 0.6 dB of the same note with the dial standing there (t2.js).
- Steps: a hand turning a dial 50 times a second under a held note adds nothing above 14 kHz for Undertow and Iron Voice (-107 to -111 dB under the note). Rim: -101 to -104 against -105 before, and -99 to -101 after the hand is gone, so that is the glass itself. A careless version, for comparison: -84 (t3.js). Live, movements that appear and vanish under a note: at worst about 78 dB under it, for places (click.js). Slow filter lines are worked out once per 128 samples; against once per sample no difference was found above what two renders differ by (-76 to -84 dB).
- A take played while the song moves Brightness keeps at each note the value the line had at that strike, and is the same after the movement is cleared (t9.js). A take rendered from its notes is the same with and without movement on its instrument, below -60 dB (test.js).
- Bands alone add up to the mix within -67 dB with everything moving (t7.js).
- Export at 96 kHz, bars 37 to 44, alone, in turns, % of real time, six of each: nothing moves 46.9 to 52.2 (middle 47.7), ten movements 47.5 to 54.4 (49.3), ten hurrying ones 56.6 to 62.6 (60.7), ten and all eight bands' places 65.7 to 75.1 (68.8). Most of the last is what moved bands cost already.
- Playing live, audio thread, eight of each in turns: 76% of a core with nothing moving, 83% with ten movements. VERY noisy: the machine itself went from 60% to 96% for the same song. On the slow runs the sound ran at 85 to 93% of the clock in both.
- One turn of a dial with 32 notes sounding: 0.7 ms on the page, worst 3.8. Drawing the lines: 0.5 ms.
- One gesture, one step, exactly back and forth: every kind of gesture, stopped, playing and keeping (undo.js). Clumsy musician: 7 runs of 90 to 120 s, no error (fuzz.js). It found one real fault (a note changed before it had begun), fixed.

## Tests
All 31 steps of base_tests.js pass, first try. After them one line changed (`mvSeat`, a band that starts to move sets off from where it stands). Rerun on the final page: gestures, mix, own, play, perform, touch, and `moves`.

## Two things changed on the way
- The mod wheel turned a dial without a step for Undo. Now a run of it is one step. Quick arrow presses on a dial are one step too.
- A pointer that left a dial with the button down played the strings beside it, and one pressed elsewhere raised an error there. Both gone.

## Not done, not tested
- Notes held by hand take the dial as it stands when they are struck and do not go along (only the two ends do, as before), because the take made from them could not.
- A take played while Space moves gets the space its first note had.
- The space "from" (Gong, Door), moods, effects of a band, and Smooth both joins do not take part. Nothing goes into the MIDI file.
- The mod wheel can't tell when a hand lets go: it counts as let go 0.6 s after it last moved. The same for arrow keys.
- The strike and the yard take the dial at the moment they sound. Drift and Halo that stood at nothing when a note began come in with the next note if a hand opens them.
- Clearing a band's place in Mix clears both lines.
- No real sound card, MIDI keyboard, controller, Windows, Firefox or Safari. Nobody has listened. A recording with an input connected while dials move was only covered by the existing steps, without movement.

## Attack here
1. `mvTurn`, `mvWrite`: loops, seeking, the song ending or changing under a hand, two hands at once (controller Keep and a dial).
2. `H.steer` on other browsers: it needs `cancelAndHoldAtTime` or falls back.
3. `mvBand`: a moving band that never moved in depth gets its room from how far it is from its own loudness. Check bands with odd loudness, and effects.
4. `mvGo`: what goes along when shapes change, and what is said about it.
5. While a line is open, that side of the song belongs to it: cords can't be pulled there, only the rings.

## Files
make.py runs edits.py over feature.js; mk.sh also makes run.js from test.js. Proof scripts as named above; screenshots in shots.
