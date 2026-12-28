# hum: sing it or tap it, and a band plays it

## What the musician can do now
- Open a sound and press **Hum it**. It counts in with the key note, listens for two bars and writes what was sung into the loop on screen, in any octave. Drums say **Tap it**, for hands, a desk or a mouth.
- Notes appear on the strings while they sing. One Undo brings back the old loop. Pressing again stops it.
- A beatbox with more than one kind of drum in it can be dealt out: **Share with the other drums** puts low hits on Kick, sharp ones on Clap and hiss on Hats.

## For the README
- **Hum it, tap it**: open a sound and press **Hum it**. After the count, sing two bars, in any octave: the notes land in the loop you see, in key and on the grid. On a drum it says **Tap it**: tap, clap or beatbox. Use headphones, or the microphone hears the song too. If you beatboxed several drums, **Share with the other drums** deals them out. One Undo brings back what was there

## How it works
- Everything comes from the memory the input runs into. If Swell opened the input for this, it closes it again.
- Pitch by YIN on a 16 kHz copy, a hundred times a second. Then one shift for the whole melody (nobody sings at exactly 440), then the likeliest line of notes in the key, in which leaving a note costs something: that keeps vibrato and slides from making notes of their own. The same note struck again shows as a dip in loudness.
- Everybody comes in late, by about the same: one lateness for the whole take is taken out before anything is put on the grid.
- For Bells, Chords and Bass a row is a step above the chord of the bar it was sung over.
- `G.hush` keeps the band that is being written quiet meanwhile.

## Measured, on made-up voices and hits only. Nobody has sung into it
- 1,967 sung notes in 12 kinds of voice (vibrato of 75 cents, slides, breath, a noisy room, 40 cents flat, 80 ms late, 90 to 150 a minute, swing): 96% on the right step and string. Ordinary singing 100%. Weakest: very smooth singing without consonants (87%, repeated notes run together), very loose timing (87%), 80 ms late at a fast tempo (88%).
- A tune that lands a whole octave away counts as right.
- 1,768 taps: 98% on the right step, 97.5% also on the right drum of three.
- In the browser, through a simulated microphone: every note right in three takes.

## Not done, not tested
- Real voices, real rooms, real microphones. A real "k" or "ts" will be less tidy than mine.
- The song leaking from loudspeakers into the microphone. The page asks for headphones.
- Two notes at once: only one is written.

## Where to attack
- Pressing it while the song plays near the end, in a looped section, at 40 and 200 a minute, with swing.
- Another tab, song or sound opened while it listens. A take recorded right after.
- `mark()` clears the offer to share the drums; Undo hides it.
