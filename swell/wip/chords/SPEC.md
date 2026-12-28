# chords: the song's own harmony

Today the song has one of five fixed four-bar patterns (`PR`), the same in every section. A tester could not write a verse and a chorus with different chords. The base has the ground: `S.chords` (optional, one scale step 0 to 6 for each bar) and `rootAt(S,bar)`, which every band, the MIDI file and the strings on the Instruments panel already follow. `perBar(S)` moves it with sections.

Build:
- **See them.** The chord of each bar can be read on the horizon, where time runs, as names ("Am", "F", "C/E" if inversions are done), shown when there is room and quiet when there is not. The one that sounds is clear while the song plays.
- **Change them where they are.** Touch a chord to choose another: the seven chords of the key first, in the order of how well they follow the one before (say how you ranked them, and keep it a plain rule, not a claim about taste), each heard on touch with the song's own chord sound. A change can hold for this bar, for this section, or for every section with the same name. Undo.
- **Play them in.** With a MIDI keyboard or the strings, play a chord while a bar is chosen, and the nearest chord in the key is taken.
- The five patterns stay as quick starts and can be laid on one section or on the whole song.
- Beyond the seven, if it stays simple: a borrowed chord (major or minor turned round), a seventh, a chord change in the middle of a bar. Skip these rather than do them badly. A new field may be needed then: keep old values valid.
- Changing the length of the song (`$('bars').onchange`) must keep chord patterns musical, not pick every other bar.
- A take played on an instrument (`perf`) must not be harmed.
You own: the horizon's chord row, the Chords control in the song popup, `rootAt`, `pitch` where needed. Fields: `S.chords`, and one more if needed.

Added since: takes on instruments follow the song's key (`ntFollow`), and must not be changed by a chord change. Loops can differ between sections, and a shape change moves loops with their sections (`follow`): chords that differ between sections should do the same. `sound` in the songs code accepts only whole numbers 0 to 6 or nothing in `S.chords` (search `chords:v=>`): extend it with whatever you add. The name of a section comes from the shape (`sections`, `Q`). The horizon already carries section names, and with a band open a line under the bars that play the loop on screen (`brackets`): share the space. On a phone the horizon has little room.
