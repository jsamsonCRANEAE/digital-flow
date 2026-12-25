# mix: the room, loudness and bands as files

## What the musician can do now
- Open **Mix** and drag a band's name to where it should be heard: sideways is left and right, nearer is louder, further away is quieter with more room. Strings swing and points grow with how loud each band really is. Arrow keys do the same, Home or a double tap puts a band back.
- Give any built-in band one of the effects the takes have, from its point in the room.
- Export at the right loudness: the box says how loud the song is and sets it as it is, for streaming (-14) or loud (-9), never over -1 dB between the samples either. One tick adds every band as its own file.

## Text for the README
In the list:
- **Mix**: one room, seen from where you listen. Drag a band's name sideways to place it left or right, down to bring it nearer (louder), up to send it further away (quieter, with more room). Double tap puts it back. Its string swings as wide as it is loud. Choose an effect for the band beside the room
- **Export**: a zip with a 24-bit WAV mix at the loudness you choose (as it is, -14 LUFS for streaming, or -9 LUFS), a MIDI file, your own loops and recordings, and, if you ask for it, every band as its own file. **Check how loud it is** measures the song without saving it

New section, "How the mix is made":
- Loudness in a band's editor and its distance in the room are the same number. Below 120 Hz everything stays in the middle, wherever a band is placed.
- A band that was never moved is made exactly as before. The first change to its place or effect gives it a place of its own.
- *As it is* only sets the level, so the highest peak is at -1 dB. *For streaming* and *Loud* turn the song up or down to -14 or -9 LUFS (ITU-R BS.1770-4), and peaks that would pass -1 dB are held back by a limiter that sees them 5 ms ahead, by 7 dB at the most. If that is not enough, the box says where it stopped.
- The band files start and end with the mix. They include the band's place, room, effect and the glue of the whole mix, so they add up to the mix as it was before its highest peaks were rounded off. Bars that use Grit add up only roughly, because Grit is made from the whole mix.

## How it is built
- `l.pan` (-1 to 1), `l.far` (0 to 1), `l.eff` on a built-in band, `S.loud` (-14 or -9). All optional. `l.vol` stays the one truth for loudness. `l.far` is written only when a band is moved in depth (or by the Loudness slider after that), so a slider in an old song still changes nothing but loudness. `prefs.stems` remembers the tick.
- `seatOf(G,l)` gives a band its way into the mix: its loudness (`in`), its effect (`rack`), and once moved a pan, a side gain, a low gain and one send. `voice`, `audio`, `sound` and `hit` go through it when `G.tap` is on. Live graphs always have it on, so moving is heard at once on notes that already sound. A render has it on only if something in the song was moved, otherwise the old path runs untouched.
- The low end: all moved bands share two pairs of filters (`floorOf`): above 120 Hz the panned signal, below it a mono one, 4th order Linkwitz-Riley.
- Per band files: the mix is rendered without its last stage, that stage's gain is read off with a tiny constant in the second channel of the compressor (`glueOf`), and is applied to each band.
- For whoever moves a place over time (the "moves" feature): change `l.pan`, `l.vol`, `l.far` on the layer and call `seatAll()`.
- Also fixed on the way: `stop` called `G.off` without its graph, so the slow tides of a stopped song were never stopped; below 1000 px "Record a sound / Use a file" showed in every panel.
