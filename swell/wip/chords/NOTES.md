# chords: the song's own harmony

## What the musician can do now
- Read the harmony under the section names on the horizon. Zoomed out, each section shows the round of chords it repeats (Am F C G). Zoomed in, or where time opens up around the playhead, each bar shows its own. The chord that sounds is the bright one.
- Touch a chord to change it. The view closes in on that section first if bars are too narrow for a finger. The seven chords of the key are offered and heard at once with the song's own chord sound. A choice holds for that bar, for each time the round comes back to it in the section, or in every section of that name. The bars it will change are underlined on the horizon.
- Play a chord on a MIDI keyboard, with the letter keys or with several fingers on the strings while a bar is chosen. The nearest chord of the key is taken. The five patterns can be laid on one section, on every section of its name, or (Song menu) on the whole song.

## Text for the README
Under the list of what you can do:

- **Chords**: the line under the section names shows the harmony: each section's round of chords, or one chord to a bar when you are close enough. Tap a chord to choose another of the seven in the key and hear it. The ones whose notes move least from the chord before come first. Choose whether it holds for only this bar, for each time the round comes back to it in this section, or in every section of that name. The bars it changes are underlined. **Pattern** lays one of five four-bar rounds on the section, and Chords in the song menu lays one on the whole song
- **Play a chord in**: with a chord open, hold three or more notes together on a MIDI keyboard, the letter keys or the strings. The nearest chord in the key is taken
- Chords go along when a section is moved, copied or cut, when another shape is chosen (to the sections of the same name), and in whole four-bar rounds when the song gets longer or shorter. Takes you played stay as you played them

Keyboard line: with the chords focused, left and right go from chord to chord and Enter opens one.

## How the choices are ordered
By one number: the fewest half steps, added up, that turn the three notes of the chord before into the three notes of the candidate (each note takes the shorter way round the octave, best of the six pairings). Even scores fall back to the order of the scale. It measures distance, not taste, and says "After F. The nearest come first." The same chord again is distance 0, so it comes first. Bar 1 has nothing before it and uses the order of the scale.

## How a played chord is matched
Three or more different notes held together. Each candidate scores 2 for every played note it contains, loses 0.3 for each half step a foreign note is away from it, and gains 1 if the lowest note played is its root. So A C E G is Am with A lowest and C with C lowest. Two notes, or a melody, change nothing.

## In the code
- One block, `/* ---- the chords: read and changed on the horizon ---- */`. Every new name starts with `har`.
- No new field. `S.chords` holds only bars that differ from `S.prog`, and is deleted when none does, so an untouched song is saved exactly as before.
- `HZ` is a variable now: 84 with the second line, 44 with a sound open on a phone or in a low window (`harH`). The play ring stays on the first line (`hy+22`).
- The one hook in the frame is `harRow(red,slid);harListen()`, before `brackets`.
- `mend` keeps the good chords of a damaged list, and `sound` fills up a short one. Before, one bad value cost the whole list.

## Files
`feature.js`, `feature.css`, `feature.html`, `edits.py` (small edits of the shared page), `make.py` builds `patch.json` and `page.html`. `mkrun.sh` makes `run.js` from `test.js`. `w/` holds scripts and pictures used on the way.

## Measured
- `chords` step (`test.js`) passes on the final page and fails at its first check on the base. It compares every sounding note of the song before and after one change: the same number of notes, the same steps, lengths and strengths; only chords, bass and bells in the chosen bars change pitch.
- Render, chords and bass alone, synthesised sounds, 22 kHz: two bars before the changed section differ by 5e-5 (two renders of one song differ by about 2e-5 too), two bars inside it by 0.95.
- Starter song, base against this page: every event and the MIDI file are identical. The mix itself cannot be compared to the sample, because its noise and room are random on every render, also in the base.
- From touching a choice to sound, Tide Harp, view already closed in: 10 to 156 ms in seven tries, on one run of a shared machine.
- Placing the names costs 13 to 18 microseconds a frame. When nothing moves only a short comparison runs.
- Song length 64 to 32, 96, 128 bars: only whole rounds that were in the song come out.

## Not done, on purpose
Sevenths, borrowed chords, inversions, a change in the middle of a bar.

## Not tested
- Real MIDI hardware, a real touch screen, a screen reader. MIDI was sent straight to `heardKey`, touch was an emulated phone, strings were played with letter keys.
- Nobody has heard a chord change.
- Changing a chord while a recording runs. The code asks for no new sounds then, but no recording was made with a chord open.

## What a reviewer should attack
- The first choice changes every round in the section, not only the touched bar. Underlined and named in the choice, but it may surprise.
- "Only this bar" after a wider choice puts the other bars back as they were when that bar was opened. Undo and stepping to another bar start afresh.
- While the song plays, a touched chord is not heard until its bar comes. Zoomed out while it plays, a tap does not close in: it takes the bar under the finger, and the arrows in the choice move on.
- The horizon is 40 px taller everywhere, except with a sound open on a phone or in a window with less than 560 px of stage. With the Instruments panel open the bands are thin.
- Chord names use the page's one spelling of each note, so E major shows A♭m and E♭° where a musician writes G♯m and D♯°. Spelling by key would have to change the strings and loop editor too, or one screen would name a note two ways.
- 128 bars on a phone: the closest zoom gives 29 px a bar, under the 40 px target, and long names are left out there.
- One finger or a mouse cannot hold three strings: that needs Hold, letter keys or more fingers.
- After closing in on a section the view stays there. The minus button goes back.
- The shared `strings` step failed 2 of 5 times on this page and 0 of 2 on the base. Line 184 reads 30 pixels at bar 26, 400 ms after the graphics card is lost, while time is still closing around the playhead, and wants a brightness over 100. In a trace the sampled spot crosses a gap between two notes on both pages: the base falls to 81 at 305 to 375 ms, this page to 114 at 326 to 540 ms. The drawing recovers to 234 on both. So it looks like a race in the test that the new height of the bands makes more likely. That is not proved: no failing run was traced. Waiting for `swell.lens.a` under .01 before reading should settle it.
