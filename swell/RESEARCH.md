# Swell: a song as one shape

*Research and design notes, 24 December 2026. "Swell" is a working title. One web search found no music software with that name; no trademark search was done.*

## The idea

Every mainstream arrangement view shows a song as a grid of clips, one row per track. Swell shows it as **one shape**.

- Your loops are stacked as coloured bands, and every note is a string at its own height inside its band.
- Two cords, upper and lower, run the length of the song. They are the edges of the shape, and they hold every string that is out of it.
- **If a note is inside the shape, you hear it.** That is the only rule.

What follows from that rule:

| Gesture | Result |
|---|---|
| Raise the top edge | Bass, chords, lead, then bells arrive |
| Lower the bottom edge | Kick, hats, clap, then percussion arrive |
| Lift the bottom edge above the spine | Drums vanish: a breakdown |
| Slope an edge through a band | The loop fills in note by note and gets louder: a build |
| **Flip** a spot | Breaks the rule on purpose: a hole or an island |
| Hold a handle on the moving line | You perform the arrangement with one or two fingers |
| Move a band up or down | The sound changes role in the whole song at once |
| Raise a sound's loudness | Its band gets thicker, so the picture is also the mixer |
| **Squeeze** a controller's triggers | The shape thins in your hands; let go and it swells back |
| Drop in your own audio | It becomes a band, cut into sixteenths that obey the same rule |

Sections (Intro, Build, Full, Break) are read from the shape. You never have to label them.

## How the interface follows from it

| Usual studio software | Swell |
|---|---|
| Tracks are separate lanes of blocks | The whole song is one body of strings, and each name lines up with its own |
| Ruler along the top | Time runs through the middle, between melody and rhythm |
| Transport bar | The playhead is the play button |
| A separate editor panel | A band opens in place and the rest of the song stays in view |
| Coloured clips on a coloured interface | The interface is neutral, so the only colour is the music |
| Meters and flashing lights | Each hit shakes its own string, at that sound's real level, length and pitch |

The motion carries information: which sounds are in, when they hit, and how loud each one is. It follows the system's reduced-motion setting and can be switched off.

## Why the arrangement view is the thing to change

- In Ableton Live, a track plays either a Session clip or an Arrangement clip, never both, and you return with a Back to Arrangement button ([Live manual](https://www.ableton.com/en/live-manual/12/live-concepts/)). Improvising and arranging happen in two places.
- Getting stuck in a short loop is a common enough complaint that production sites run guides on escaping it ([EDMProd](https://www.edmprod.com/how-to-avoid-the-8-bar-loop-trap/), [MusicRadar](https://www.musicradar.com/how-to/4-bar-loop-to-complete-track)).
- Ableton's own advice includes *Arranging as a Subtractive Process*: fill the timeline, then carve ([Ableton classroom](https://www.ableton.com/en/classroom/support/first-steps-ableton-live/lesson-arrangement-view)). Swell makes carving the interface.

## What already exists, and what is new here

| Prior work | What it does | Difference |
|---|---|---|
| [Hyperscore](https://opera.media.mit.edu/projects/hyperscore.html) (MIT, 2001) | Draw motives; a central line shapes harmonic tension | The line shapes harmony. As far as the abstracts say, it does not decide which layers sound |
| Vertical layering in [game audio](https://en.wikipedia.org/wiki/Adaptive_music) (FMOD, Wwise) | A game value fades layers in and out | Live and one-dimensional, not a composing surface |
| SCAPE and [OpenBand](https://github.com/iltempe/openband/releases/tag/v0.6.21) | Build a song from **one** energy curve | Closest relatives. One curve; see the measurement below |
| [Blockhead](https://www.musicradar.com/news/experimental-daw-blockhead) | Empty canvas, blocks before tempo | Rethinks tracks, still places blocks |

**An energy curve that arranges a song is not new.** The combination I found no example of is: two independent edges around a central spine, notes revealed one at a time by musical importance, and exceptions as a main tool. That is a finding from about a dozen searches, not a patent search.

## The test: can two lines hold a real song?

Two lines can only describe an arrangement if the layers playing at any moment sit next to each other in the stack. Mathematicians call this the [consecutive-ones property](https://mathworld.wolfram.com/ConsecutiveOnesProperty.html). I measured how close real songs come.

**Data.** 338 multitrack songs (4 to 14 layers, median 10) from the test and validation parts of [Slakh2100](https://zenodo.org/record/4599666), which is drawn from the Lakh MIDI collection. Each song became a grid of layers by two-bar blocks, marked playing or silent. 24 of 273 source files were truncated in the public bucket and were left out, as were 9 duplicates and 22 songs outside the size limits.

**Measure.** Start with every loop playing all the way through. What share of the song's silences do the lines carve out correctly, after subtracting mistakes?

| Model | Silences explained |
|---|---|
| **Two edges** | **94%** |
| Two edges on scrambled songs (each layer shifted in time at random) | 87% |
| One curve | 82% |

What this supports, and what it does not:

1. **Two edges beat one curve.** They leave about a third of the errors (6% against 18%).
2. **Part of that is flexibility, not musical truth.** Scrambled songs also fit fairly well. Real songs beat their scrambled twin 89% of the time.
3. **It does not save edits.** Rebuilding a real song exactly took a median of 24 edits (12 edge moves and 12 exceptions) against 22 clips. The case for Swell has to rest on speed of *exploring*, which only user tests can show.
4. **Exceptions are essential.** Only 17% of songs fit two edges perfectly. That is why Flip is one of three main tools and not a hidden option.

### The finding that changed the design

I first planned to stack sounds from heavy to airy: drums at the bottom, pads on top.

| Stacking order | Silences explained |
|---|---|
| Best order found by search | 94% |
| **Most-played in the middle, guests at both ends** | **86%** |
| Most-played at one end | 81% |
| Heavy to airy (my first plan) | 54% |
| Random | 52% |

Heavy to airy was barely better than chance. In the best stacks, bass and drums sat nearest the middle; choir and brass sat nearest the ends. So Swell has a **spine**: bass and kick in the centre, melody growing upward, rhythm growing downward.

**Limits.** These are mostly pop and rock MIDI transcriptions, not electronic productions. They show which instruments play, not automation, effects or volume. The best order is found with hindsight.

## Why notes vanish in a musical order

Each note is ranked by its place in the bar: downbeats first, then beats, then off-beats. Strong notes sit nearest the spine, so a thinning edge removes ornaments first and leaves the skeleton. Palmer and Krumhansl (1990) report that how often notes fall on each position in compositions, and how well listeners feel they fit, both follow this hierarchy ([abstract](https://scilit.com/publications/d528df96c8371aec9f6daba31b81e889)).

## The controller as an instrument

Buttons that play notes are not new. [MIDIpad](https://bedroomproducersblog.com/2026/08/06/midipad-free/), [JoySynth](https://erpolley.itch.io/joysynth) and a line of academic instruments ([Ariza 2012](https://nime.org/proc/nime2012_ariza/)) already do that.

What the search did not turn up is a controller that plays the **arrangement**. A trigger is a spring: it takes effort to hold and relief to release. Swell ties that to the shape, so tension in the fingers is tension in the song, and letting go is the drop. It is the same single rule, reached by hand.

- Squeezing alone never changes the song. **Keep** writes it in, and one Undo removes the take.
- Effects are drawn on the shape as its skin: dark shades it, thin bleaches it, space ripples outside the edge, grit makes the edge jagged.
- The controller rumbles with the kick, and harder when a full squeeze is let go.

## How it looks and moves

One idea decides the look: **the song is strung**. Every note of every loop is a string. Outside the shape the strings lie gathered in two cords; where a cord is pulled away from the horizon they peel out of it and lie level, and those are the notes you hear. So the picture is not a drawing of the rule "inside the shape it sounds". It is the rule.

One rule decides the motion: **cords obey your hand, strings obey the sound**. A hit shakes its own string and never the outline, because the outline is the song. The picture waits for the speakers: it is held back by the delay the browser reports, so a hit is seen when it is heard.

A whole song on one screen leaves about 15 pixels for a bar, too few to read notes. So while it plays, time opens around the playhead and the rest closes in to make room, with both ends still in sight. It holds still while your hand is on a cord.

**Prior art.** Two web searches found no arrangement view made of strings and no opening of time around the playhead in studio software. That is not proof that none exists. The nearest found were [Hyperscore](https://wikipedia.com/wiki/Hyperscore), which draws music as coloured strokes, [The Shape of Song](https://meatballwiki.org/wiki/TheShapeOfSong), which joins repeated passages with arcs, and [Ardour's zoom focus](https://manual.ardour.org/ardours-interface/the-zoom-controls/), which zooms the whole view about the playhead.

**Review.** Two AI reviewers judged a first version, one on art direction and one by using it in a browser. The second found faults that pictures hide: a pull made a hair instead of a lift, time jumped under the hand on release, and pinching redrew the song. Those are fixed and tested. No person has reviewed it yet.

### Choosing the typeface

The typeface drawn for the previous look read as uneven. It was replaced by audition:

1. 35 open-licence variable typefaces, all under the SIL Open Font License, were set in the real interface at the same x-height. The old typeface was added as a hidden control.
2. All 36 were shuffled behind code letters. Three AI reviewers ranked them separately: a type director, an interface specialist and a music producer.
3. The names were opened only after all three had reported.

| Reviewer | First | Then |
|---|---|---|
| Type director | Reddit Sans, 8.5 | Hanken Grotesk 7.8, Commissioner 7.5, Afacad Flux 7.3 |
| Interface | Reddit Sans, 8.5 | Atkinson Hyperlegible Next 8.2, Hanken Grotesk 7.8, Funnel Sans 7.5 |
| Music producer | Reddit Sans, 8.5 | Familjen Grotesk 8, Bricolage Grotesque 7.5, Afacad Flux 7 |

Two named the same reason unprompted: the l curls off the baseline "like a string leaving the cord", and Swell's words are full of it (Swell, Bells, Full, Build). The third chose it because l and 1 cannot be confused. All three faulted the old typeface without knowing which it was.

The scores are opinions from reviewers of one kind, who may share tastes. The strongest case against the choice is that it is another company's house typeface and will feel familiar to people who use that product. Swell answers with its name mark: the last l runs on as a string that low sounds swing and high sounds ripple.

## Your own audio

Each loop is cut into sixteenths. Slices are ranked by their place in the bar and by how hard they are hit, so a thinning edge strips a recording the way it strips a pattern. Slices that touch play as one continuous stream, so an uncut loop is not chopped.

**What 96 kHz means in a browser.** Browsers record through the operating system's shared audio path, not ASIO. The rate that arrives is the one set for the device. If that is 44.1 kHz, a 96 kHz page receives resampled 44.1 kHz audio and nothing says so, so Swell shows the true rate and checks each take for a hard ceiling.

Measured here with a simulated interface on Linux:

| Check | Result |
|---|---|
| 30 kHz tone, device set to 96 kHz | Kept, 3.5 dB below a 1 kHz tone that was played 3.5 dB louder |
| 30 kHz tone, device set to 44.1 kHz | Gone, and Swell warned |
| Breaks at 96 kHz while the song plays, every sample checked | None in 24 takes with the earlier drawing, nor in 3 with the strings drawn by the slow software renderer. In 11 of the 24 the browser ran dry once, and Swell closed the gap |
| Breaks with the device at 44.1 kHz | The same gap is closed, leaving a ripple at the join, usually about 40 dB or more below the signal. In 1 of 11 takes it was over the test's limit and could be heard as a faint click. At 96 kHz this does not happen, so set the device rate first |
| Takes recorded from a stop, after Measure delay | Within about 0.6 ms of the beat |
| Takes recorded along with the song | About 2 ms, of which about 1.5 ms is the test kick's own attack |

**When the browser runs dry.** Here it padded the input with one buffer of pure silence, usually once per connection, and everything after arrived that much late. Nothing was lost, so Swell removes a silence of exactly one buffer's length and shifts what follows back into time.

**Not tested:** Windows, a real interface, and a physical controller. The controller test uses a simulated one.

### Recording into a section

A take has a place, so it breaks the rule that the shape decides what is heard: a phrase someone sang must not lose its quiet notes. Its strings are let out in the bars it was recorded into and tied off everywhere else, which is how the page already shows an exception.

Measured with a simulated 96 kHz stereo interface, kick drum fed back into the input:

| | Off the beat |
|---|---|
| First take into a section | 1.6 to 2.6 ms |
| Recorded again as the section came round | 4.6 to 5.5 ms |

The two simulated devices have separate clocks that drift, which is most of the second figure. No real interface has been tried. Playback puts a stored take within 0.1 ms of the grid, with or without effects.

Two faults turned up on the way. A browser's compressor starts out half closed and takes a tenth of a second to open, so **every export used to begin with a first hit about 8 dB too quiet**, and Play with one about 1.7 dB down. Exports now settle in silence first, and the page keeps one compressor running. The first try at that, a whole second mix kept ready, overloaded the sound thread and put gaps into recordings; the recording tests caught it.

## The instruments

The first version used oscillators, and it sounded like it. The instruments now start from 45 recordings of physical things, and the processing is chosen to keep what makes a recorded sound feel alive: the uneven start, the partials that are not quite in line, the slow movement no two of which match.

Five operations do nearly all the work:

1. **Strings set going by something else.** A bank of resonances tuned to the note is driven by the sea, an anvil or a gong. The driver supplies the life and the strings supply the pitch, as wind and strings do in an aeolian harp.
2. **A mouth put on metal.** The changing spectrum of a didgeridoo player is laid over a bowed cymbal.
3. **Bent partials.** A gong's own partials are moved towards the note instead of being replaced.
4. **Grains and freezing.** Short overlapping pieces, or the average spectrum with its phases shuffled, let a sound of a few seconds hold for as long as you like.
5. **Rooms that are things.** Space is made from the ring of a gong, a zither, a door or the sea.

All of it is done ahead of time, in the background, so that playing costs little. What was measured on the test machine, a four-core server without a sound card:

| Question | Result |
|---|---|
| Are the instruments in tune? | Test notes are within 10 cents. Far Weather, which is mostly gong, was 20 cents off at the very bottom, so its range now starts higher |
| Is the level even across the range? | Within 5 dB for five instruments, 7 dB for Tide Harp. Far Weather is uneven on purpose |
| How long until the starter song is ready? | 4.4 to 4.8 seconds on a first visit and 0.8 on later ones. It was about 10 every time |
| What does it cost to run at 96 kHz? | 0.56 to 0.78 seconds of work for each second of music, against 0.37 to 0.41 with the synthesised sounds |
| Does it harm a recording? | Two takes at 96 kHz with the whole song playing and the 3D strings drawn in software had no break |

Loading was made faster in four ways. The work itself was cut from 12.6 to 5.2 seconds on one processor by reading memory in order, working out only the stretches of a recording that are used, and never doing a step twice; the casts differ from the old ones by -100 dB or less. More processors help while nothing plays or records. Casts are made in the order the song needs them, and a neighbouring note stands in for up to a few seconds. And finished casts are kept in the browser in 16 bits, which changes an export by -69 dB, where two exports of the same song already differ by -75 dB.

| Wait on the test machine | Before | First visit | Later visits |
|---|---|---|---|
| Play at the start of the song | 1.2 s | 0.8 to 0.9 s | 0.5 s |
| Play at the fullest part, straight away | 9.5 s | 4.2 s | 0.6 s |
| Every string of Far Weather | 5.8 s | 1.5 s | not measured |

### Clean, and answering the hand

Comparing Swell with what is known of Ableton's instruments pointed at four gaps. All four were measured before anything was changed.

| Measured | Before | After |
|---|---|---|
| False tones from distortion, on a 5.3 kHz note at 48 kHz | -26 dB | -88 dB |
| The same at 96 kHz | -54 dB | -92 dB |
| Worst error below 16 kHz when a bright sound is moved two semitones (cabasa, sleigh bells, wire) | -13 to -20 dB | -38 to -48 dB |
| How far two strikes in a row differ in tone, on Anvil Wire | 0.1 dB | 3 to 5 dB |
| How far soft and hard differ in tone, on Far Weather | 0 dB | 8 dB |

- Distortion is worked out at four times the rate, and everything beside it waits 192 samples so that nothing smears. While you monitor live this is off, because there the wait matters more.
- Bright sounds are kept with two or four samples for every one. That takes about 60 MB more memory for the starter song. Devices with little memory stop at two.
- A second recording is mixed into the first for every other strike. Swapping it in whole made neighbouring notes 7 to 10 dB apart, like two instruments.
- Where a string is struck decides which overtones are weak. Doing that for every note cost a quarter more processing, so each instrument has four spots that its strikes share.
- An export of the full song at 96 kHz now takes 0.65 seconds of work for each second of music, against 0.55 before.

Two mistakes were caught by measuring. The first rooms were up to five seconds long and made the song cost about three times as much to run. And feeding a room back into itself to lengthen it grew without limit in two rooms out of four, which would have ended in a howl. The rooms are now short, and their tail repeats through a loop that cannot grow.

**Not tested:** nobody has listened to these instruments yet. The figures say they are in tune, even, clean and quick enough. They cannot say they are beautiful or moving. That needs ears.

## A chorus with its own bassline

This was the biggest musical gap: each built-in sound had one loop for the whole song. Now any section can have its own.

- **It is a line of plain words, not a new view.** With a sound open it reads "Full 37 plays: The main loop / Its own loop".
- **Sections are read from the shape, so loops belong to bars.** They move, repeat and vanish with their bars. When a whole new shape is chosen, each loop goes to the sections of the same name instead, because a chorus bassline belongs to the chorus.
- **A note's place in the shape is its rank in its own loop.** The first version ranked it against the band's fullest loop, so adding a hit to the chorus removed hits from half-open sections elsewhere. A reviewer found it by comparing every note of every other section before and after. Now a change in one section changes 0 notes in any other, in all eight bands.
- **Comparing must be free.** Going back to the main loop used to throw the section's own away.

Checked on 14 random songs with up to six loops in every band: all 25,956 notes agree between what is heard, what is drawn and what the MIDI file holds, and 105 moves, copies and deletions keep every bar's loop.

## A sound that changes through the song

In most music software, automation is a graph under the track, drawn point by point. Here the song is the graph already, so a movement lies on the song itself: a fine line across the band it belongs to, which opens over that half of the song when the dial is touched. It is made by turning the dial while the song plays, and changed with the same hand that pulls the cords.

| Measured | |
|---|---|
| A song without movement | Every instruction to the audio engine is the same as before |
| Playing against exporting | The lines for held notes and the targets for spaces and places are identical |
| A held note under a moving dial | Within 0.6 dB of the same note with the dial standing there |
| An export at 96 kHz, eight bars of the starter song | 48% of real time, 49% with ten movements, 69% if all eight bands wander through the room as well |

The sound held up in the review. The hand did not: fifteen faults, most of them about when a hand is on a dial and when it is not. Turning a dial up could move the sound down, because the change was measured against a line that was itself climbing. Two fingers on two dials used up the whole Undo list in nine seconds. Both are fixed, and each fault has a test. The way out of an open line was the Escape key, which a phone does not have. Now the name of the line is the way out.

## Nothing between the hand and the sound

A good moment cannot be asked for twice, so the page has to have it already. What was hard was not remembering the notes but knowing where they belong. The first version worked it out from the bar the song was in, and a reviewer lost whole phrases with it: one last note after Stop, the same bar played twice, a look at another part of the song. Now the song writes down which step it sounded at which moment, and every note is put back by that. Speed changes, jumps and loops come out right without being treated one by one.

| | Before | Now |
|---|---|---|
| The page is busy with the first touch after a start | 70 to 210 ms | 0.3 to 6 ms |
| The same, with the song stopped | 210 to 470 ms | 0.4 ms |
| An export at 96 kHz, fullest part | 57% of real time | 37% |
| Playing live, same part, the audio thread | 61 to 70% | 56 to 64% |

The first touch was slow because the room an instrument stands in was only built when it was needed. It is now there before the hand is. The cheaper way to make rooms saves most of the work of an export. Live it is not used: with it, one take came out 12 ms late. Whether the rooms did that is open. The sound server that stands in for an interface in the tests later turned out to be unsteady itself, and with that repaired, takes land about 1 ms off the beat. Until it is settled, recording comes first.

All of it was played by scripts. What is still unmeasured is the delay of a real interface and a real controller.

## Singing a loop

A tune arrives in the head and is gone by the time it has been clicked into a grid. So a loop can be sung. The pitch is measured a hundred times a second (YIN), and then three things are done that matter more than the measuring:

- **One shift for the whole tune.** Nobody sings at exactly 440, but people are off by about the same all along.
- **Leaving a note costs something.** The likeliest line of notes is looked for, and a change of note has to be worth it. So a vibrato or a slide does not make notes of its own.
- **One lateness for the whole take.** Half a step late and half a step early look alike, but people are late.

**Every voice below is made up by a program. Nobody has sung into it yet.**

| Voice | Right step and note |
|---|---|
| Ordinary singing, vibrato, a breathy voice in a noisy room, a child, humming with the mouth closed, whistling | 94 to 100% |
| Swing, eighth notes at 140, 60 cents flat | 95 to 99% |
| The song leaking into the microphone 12 dB below the voice | 97% |
| Very loose timing, or 80 ms late at a fast tempo | 87 to 88% |
| Sixteenths at 140, scoops up to every note, repeated notes run together | 76 to 89% |
| Sliding everywhere | 71% |
| Falling away at the end of every note | 98%, but with an extra note for every other one |
| Taps, claps and a beatbox, on the right step and the right drum of three | 97% |

A reviewer found nine faults. The one that mattered most had nothing to do with notes: pressing the button several times before answering the browser's question left a microphone on, with nothing in the page to turn it off. The page now asks once at a time. The others included joined-up singing at slow tempos that wrote nothing at all, and a beat whose off-beat hats moved by a step when it was dealt out.

A computer that is too busy drops pieces of the input. In a sung note such a hole looked like two notes. Holes are now recognised, because the sound is cut off sharply on both sides, and filled: with six holes in each take, extra notes went from 46 to 10 in 163.

## Harmony where time runs

Bells, chords and bass already followed the song's harmony by themselves, but it was one of five fixed patterns for the whole song. So it was enough to show the chords and let them be changed. They stand on the horizon, because a chord is something that happens at a time.

- **The order of the choices is a rule, not a taste.** It is the fewest half steps that turn the notes of the chord before into the next one. The page says so: "After F. The nearest come first."
- **A choice holds for the round, not only for the bar**, because that is how songs repeat. If one of those bars was given a chord of its own, the choice starts with only this bar.
- **Names are spelled by the key.** F minor has a D flat, not a C sharp. That goes for the strings and the notes of a loop as well.

Checked in 12 keys and 3 scales: every note of bells, chords and bass belongs to the chord that is named, the MIDI file holds the same notes, and in a render the named chord fits best in 35 of 35 bars.

A reviewer found twelve faults. The worst was silent: chords played on a keyboard during a recording were taken as a choice when the recording ended, and changed the song. Playing along with the choice open also filled the whole history of undo. Both are gone.

## A wrong note is not a lost take

A performance used to become a recording at once, so one wrong note meant playing it all again. Now it stays notes, and its sound is made from them. That only works if making it again gives the same sound.

| Measured | Result |
|---|---|
| An untouched take made again from its notes | Off by 0.0000001 of a full 1 |
| One note changed, against making the whole take new | The same |
| Sound of one changed note there after | 0.5 to 1.4 seconds |
| Stopping to hearing a take: 1, 8 and 60 notes | 1.0, 1.2 and 3.1 seconds. It was 1.8, 2.0 and 8.0 |
| How far the song falls behind when a note is changed while it plays | 0 ms, at any tempo |

It works because everything between a note and the take only adds up. So the old note can be subtracted and the new one added.

A reviewer found thirteen faults, most of them where this meets the rest: an export could leave the take out, a take on an instrument you had removed could fall silent for good, making one note strong made all the others quieter, and an old take could be replaced by a poorer copy. All are fixed.

## A mix without faders

Every studio program mixes with a row of faders and a row of knobs above it. Here it is one picture: a room, seen from where you listen, with every sound on a string of its own. Left and right is where it is heard. Near is loud and dry, far is quiet with more room. That is how distance works outside, so there is nothing to learn.

| Measured | Result |
|---|---|
| Loudness meter against `ffmpeg`, on every song long enough to measure, at 44.1, 48 and 96 kHz | Within 0.1 LU |
| Highest peak between the samples in the exported file | -1.0 dB, at every setting |
| *For streaming* on the fullest part of the starter song | -14.0 LUFS |
| Bands as files, added up, against the mix | -65 dB apart |
| Hats hard left | 45 dB louder on the left, 0.6 LU louder overall |
| Bass hard left | Its lows stay within 0.6 dB of the middle |
| Songs saved earlier, against the page before | -75 dB or lower |

A reviewer found nine faults. The ones worth remembering:

- **An export left out your own recordings** if you opened another song while it ran, and still said it was saved. It now holds on to what it needs from the start.
- **The song stumbled while band files were made**: 8 freezes, and 0.86 seconds behind the clock. The long sums are now done in small pieces: no freeze over 0.12 seconds, and not behind at all.
- **An echo on the clap changed the hats.** The echo starts the clap 10 ms early, and that time seeded the dice that all drums share.
- **Two quick taps on a sound to hear it twice reset its loudness.**

What it does not do: a recording whose two sides are exact opposites goes silent when placed hard to one side, and effects on built-in bands are not matched in loudness (Radio on a kick makes it 15 dB quieter).

## Keeping work safe

A feature that promises safety has to be attacked, not only tested. Its own tests passed. Then a separate reviewer, whose only job was to lose work, found ten ways to do it. The three that mattered most:

| Found | Cause | Now |
|---|---|---|
| From about the 25th visit to a song, an older copy could silently replace a newer one | Only the last 24 visits were remembered, so the newer copy no longer counted as newer | 30 visits in a row keep the last change. If neither copy is clearly later, the one on screen stays and the other becomes an earlier version |
| A file or take still landing while another song opened went into neither song, or the wrong one | Opening a song did not wait for it | It waits. The last tempo set survives a disk that takes 1.5 seconds for every write |
| "Yours is in Earlier versions" was said even when nothing had been kept | Failures were swallowed | It is said only when it is true. Otherwise nothing is changed |

Every song that any test makes is now also checked for whether it would open again.

One older fault in the sound came to light through a test that failed only now and then. A struck note is made of two recordings, and it was taken apart when the shorter one ended, which cut the longer one off while it still rang. It also made two exports of one song differ, by up to 0.5% of full scale. A note is now taken apart when all of it has ended. Two exports of a struck note are identical, and of a held one normally within about -80 dB.

One fault hid behind it for days: now and then a render went completely silent while its last note was still ringing. When a note's sources have ended, nothing on the page points to the room it rings in any more, so the browser's own memory clean-up could clear the room away in the middle of a render. An instrument take could lose its last ring that way. Forcing the clean-up all the while made it happen every time: the ring fell from -38 dB to silence. The page now holds on to every render until it is done, and with the clean-up still forced, nothing changes. The first explanation, that sounds were being replaced, had been wrong, and it was a test that kept failing once in a while that said so.

## What the prototype does not do yet

- Load plugins or use ASIO drivers. A MIDI keyboard should play the instruments in Chrome and Edge, but no real one has been tried
- Hear your input through the effects without delay. A browser cannot do that, so Swell can play you the effect alone over your interface's direct monitoring
- Prove it is easier. Nobody has been tested on it

## The next experiment

Give five people who own a half-finished loop ten minutes in Swell and ten in their usual DAW, swapping the order. Measure whether they reach a full-length song, how many different arrangements they try, and which one they would keep. If Swell does not win on the second measure, the central claim is wrong.

## How far to trust the sources

Most of the linked pages could not be opened from the build environment, so claims about them rest on search summaries. Check the originals before quoting them. The measurements were run here and can be repeated with the scripts in `research/`.
