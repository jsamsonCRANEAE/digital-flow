# hum: sing it or tap it, and a band plays it

Nobody should have to click a melody into a grid. The input already runs into a 45 second memory (`inp.ring`), `study` finds the pitch of a sound, and there is a delay measurement (`delay()`).

Build:
- In a band's loop editor, next to New idea: one button. For melody bands it says Hum it, for rhythm bands Tap it. It connects the input if needed (see `openIn`), counts in if the song is stopped or starts at the next loop if it runs, listens for the loop's two bars, and writes the notes into that loop. Undo. Singing along to the song playing in headphones must work, so notes come only from the input.
- **Hum:** track pitch over time (for example YIN or autocorrelation on a 16 kHz copy), split into notes by pitch and by loudness, snap to the key (or, for Bass and Lead, whatever rows the band's grid has: look at `degs`, `TONES`, `rowsOf`), any octave, so a low voice can sing bells. Quantise time to the grid with sense: a note a little early belongs to the next step. Show the notes appearing on the strings while the person sings.
- **Tap:** onsets from claps, a desk or beatbox. Kick, clap and hats have one or two rows. If a person beatboxes, tell low, middle and high hits apart and offer to fill kick, clap and hats at once. If that cannot be done reliably, do one band at a time.
- Line up with the song: use the measured delay when there is one.
- Test with made-up voices you generate: glides, vibrato, breath noise, octave errors, room noise, late and early notes, 80 to 700 Hz. Report the share of notes right. Do not claim it works on real singing: say it was tested on generated voices only.
- Never harm a recording: this uses the input's memory, it does not open a second stream. Work on the notes only after listening, or in tiny steps.
You own: one button in the editor's last row and its code. No new fields.
