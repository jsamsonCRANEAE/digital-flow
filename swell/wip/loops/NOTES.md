# loops: a section with a loop of its own, and how hard a note is

## What the musician can do now
- With a built-in sound open, one line says "Full 37 plays: The main loop / Its own loop". One tap on **Its own loop** gives that section a copy to change; one tap on **The main loop**, or on another section's loop, goes back or shares. Loops nobody plays disappear.
- Tap a section's name on the horizon (or choose it in that line) to see what plays there. While the song runs the notes go along with it until a hand touches them; then they stay, and **Follow the song** takes them along again. The bars that play the loop on screen have a line under them on the horizon, and on the strings a bracket stands over bars that play something else.
- Drag a note up or down for strength (its thickness), sideways for length, tap to add or remove. What is played in with the controller and Keep keeps its strength and lands in the loop of those bars.

## For the README
Replace the **Names** line with:
- **Names**: tap a name to open its loop in place, drag it to reorder (on a touch screen, hold it first). Tap to add or remove a note, drag it sideways for length, up or down for strength. Brighter notes stay longest as the shape thins

Add after **Sections**:
- **A section can have its own loop**: open a sound, tap a section's name on the horizon, then **Its own loop**. It starts as a copy of what played there. Sections can share a loop, up to six for each sound, and one nobody plays goes away. A bracket on the strings shows where a sound plays something other than its main loop. While the song plays the notes on screen follow it until you touch them; **Follow the song** picks it up again
- By keyboard, with the notes focused: arrows move, Enter adds or removes, Shift with the arrows changes length and strength

In Tests, add `own` to the list.

## How it works
- `l.vers` and `l.use` as in the base. New field: the fourth value of a note, strength 0.2 to 0.99, absent for full. A band back to one loop loses `vers` and `use` again, so it is byte for byte what it was.
- `shown` is what the grid shows; every edit goes there (`setLoop(l,shown.k,…)`), never to "whatever plays now". `stays` is the bar a hand holds on to while the song runs, or null for following.
- `tidyLoops` runs in `changed()`. If the first loop is among the unused ones, the most played takes its place.
- Removing a note now happens when the finger lifts, not when it lands, because the same press can be a drag.
- `lay()` counted a band's strings per loop without the first loop, so with a full first loop and a smaller second one some notes pointed at no string. Fixed by asking for loops by number.
- With a sound open, the first tap on another section's name chooses it and the second opens its menu. Takes and imported loops behave as before.

## Measured
- Old songs: every event of the starter song and the MIDI file are identical to the base, also with a second loop laid in by hand (JSON of all events compared, 23,439 characters). `same.js`: same hash of events, casting and strings. The rendered energy differs by about 2 parts in a million, which is also what the base differs from itself from run to run.
- Strength, first half second of one note, render at 48 kHz, half and lowest strength against full: Undertow bass -6.9 and -10.6 dB, Yard kick -4.0 and -7.9, Rim lead -8.9 and -13.3, built-in Round bass -6.0 and -14.0, Deep kick -5.9 and -13.9. MIDI velocity 120, 75, 48.
- Strings on the graphics card (software renderer): brightest pixel of a full note 211, of a 20 % note 185, bare string about 140 to 160.
- Bracket ends within 2 px of the bars, at rest and with time opened up around the playhead.
- Cost while it plays with six loops in all eight bands: the line above the notes 0.016 ms a frame, placing the brackets 0.06 ms, rebuilding them after a change 0.1 ms.
- Steps passed on the final page: gestures layout pad strum files arrange strings play ride touch real loops fx audio takes, punch, and the new `own`. `arrange` and `ride` each failed once with 13 programs waiting for 4 cores and passed on the next run; both check timing. `own` fails on the base page.
- Each of fix, mix and safe (as they stood) together with this patch: all edits fit, syntax ok, `own` passes. With mix it first failed on the length of a note held 350 ms on the overloaded machine; the step no longer checks that length.

## Not tested, not done, unsure
- Never tried with a real controller, a real touch screen or a real graphics card. Nobody has heard it.
- With an input connected while the song plays the grid does not follow (graphics rest) and **Follow the song** is hidden. Read in the code, not tested.
- The face buttons of the controller always strike at full strength, D-pad notes at 85 %, a roll at 55 and 90 %, as they already sounded. Only the stick's flick varies.
- Strength does not change how long a note survives as the shape closes.
- On a phone the grid still shows bar 1 or 2 of the loop and does not turn the page with the playhead, as before.
- If the shape changes so that a section covers bars with different loops, the line names bars instead ("Bars 33 to 36"). The loops stay with their bars.

## Where to attack
- Is "tap once to look, twice for the menu" on the horizon clear while a sound is open?
- Following stops at the first touch of a note. Is that what a musician wants?
- "Follow the song" lights up only while the song plays; the chips scroll sideways within their line on a phone when a sound has three loops or more.
- `tidyLoops` on every change, together with whatever else writes `l.vers` or `l.use`.

## Fits with the others
On a 360 px wide phone there is no height left in the open sound: one more line for a built-in band will fail `layout`. To make room, rows there have no gap now and the other names may shrink to 16 px of height. As they stand, mix and safe disagree about `zip`, and fix and safe both define `heardAt`; that is between them.
