# Swell

A music workstation prototype where the arrangement is one shape made of strings. Every string is a note: let it out of the cord and you hear it, gather it in and it is silent.

Open `index.html` in a browser. It is one file, there is no build step, and nothing loads from the web.

Melody sits above a horizon and rhythm below it. Time runs along the horizon.

- **Play**: the ceramic ring is both the play button and the playhead. Tap it, drag it, or drag along the horizon
- **Shape**: pull straight up or down to lift a cord by the bar, or draw along it freehand. While it plays, take hold of a small ring on the moving line to perform that edge
- **Draw, Step, Flip**: sculpt freely, cut two-bar blocks, or make exceptions
- **Strum**: drag across the strings beside a name to play that sound by hand. Nothing in the song changes
- **Songs**: tap the song's name beside the wordmark. Name it, start a new one, duplicate it, delete it or open another. A new song is empty and wide open, so whatever you add is heard
- **Names**: tap a name to open its loop in place, drag it to reorder (on a touch screen, hold it first). Tap to add or remove a note, drag it sideways for length, up or down for strength. Brighter notes stay longest as the shape thins
- **Shapes**: six whole arrangements to start from
- **Touch**: one finger pulls or draws, two fingers move and stretch time
- **Sections**: tap a name on the horizon to record into it, loop it, move it earlier or later, duplicate, delete or reshape it. **Smooth both joins** makes the two bars before each edge lean into what comes next
- **Chords**: the line under the section names shows the harmony, each section's round of chords, or one chord to a bar when you are close enough. Tap a chord to choose another of the seven in the key and hear it. The ones whose notes move least from the chord before come first. Choose whether it holds for only this bar, for each time the round comes back to it in this section, or in every section of that name. The bars it changes are underlined, and a chord that no sound plays yet is dim. **Pattern** lays one of five four-bar rounds on the section, and Chords in the song menu lays one on the whole song
- **Play a chord in**: with a chord open, hold three or more notes together on a MIDI keyboard, the letter keys or the strings. The nearest chord in the key is taken. A stroke over the strings or a melody changes nothing, nor does anything you play during a take
- Chords go along when a section is moved, copied or cut, and when another shape is chosen, to the sections of the same name. A longer song and back again has every chord where it was. Takes you played stay as you played them
- **Hum it, tap it**: open a sound and press **Hum it**. After the count, sing two bars in any octave, and they become the loop you see, in key and on the grid. Drums say **Tap it**: tap, clap or beatbox. If there was more than one kind of drum in it, **Share with the other drums** puts low hits on Kick, sharp ones on Clap and hiss on Hats. Press again to end early and keep what you sang. Use headphones, or the microphone hears the song too. One Undo brings back what was there
- **A section can have its own loop**: open a sound, tap a section's name on the horizon, then **Its own loop**. It starts as a copy of what played there. Sections can share a loop, up to six for each sound. Going back to the main loop keeps the other one until you close the page, so you can compare. A bracket on the strings shows where a sound plays something other than its main loop. Choose another shape and each loop goes along to the sections of the same name
- **While the song plays** the notes on screen go along with it until you touch them. **Follow the song** picks it up again
- **By keyboard**, with the notes focused: arrows move, Enter adds or removes, Shift with the arrows changes length and strength
- **Controller**: pair an Xbox, PlayStation or similar game controller over Bluetooth and press a button on it
- **Instruments**: play seven instruments made from recordings of real things, change what they do, and record what you play into a section
- **Record**: play into a chosen section, through an effect, or drop in audio files
- **Change a note after you played it**: open an instrument's take and its notes are on strings. Drag one to move it, the dot at its end for its length, tap an empty spot to add one. Half steps, strength and **Remove note** are underneath. **As played** to **On the grid** tightens the timing at any moment, and back. The new sound comes in by itself, also while the song plays
- **Mix**: one room, seen from where you listen. Drag a name sideways to place that sound left or right, down to bring it nearer (louder), up to send it further away (quieter, with more room). Double tap puts it back. Its string swings as wide as it is loud. Choose an effect for it beside the room
- **Keep what I move**, in Mix, lets the song remember a band's way through the room. Near and far, and left and right, are two lines. All movement goes along when a section is moved, copied or cut, and when another shape is chosen
- **Export**: a zip with a 24-bit WAV mix at the loudness you choose (as it is, -14 LUFS for streaming, or -9 LUFS), a MIDI file, your own loops and recordings without effects, and, if you ask for it, every band as its own file. **Check how loud it is** measures the song without saving it. While either works, the other button stops it
- Keys: Space plays, A to ; and Q to P play the instrument while its panel is open, R records into the section you are in once an input is connected, Ctrl or Cmd+Z undoes, Esc closes; with the shape focused, arrows move by bar and nudge the upper edge (Shift for the lower edge). Ctrl or Cmd with the wheel zooms

## The instruments

Nothing here is a preset. Each instrument starts as recordings of physical things (`sound/SOURCES.md` lists all 45) that are taken apart and put back together in the page.

| Instrument | Recorded | Then |
|---|---|---|
| Anvil Wire | A thumb piano, a plucked psaltery, an anvil | The anvil's blow sets off strings tuned to your note, under the real wire |
| Rim | Wet wine glasses, a bowed cymbal, a tapped glass | The rubbed glass is held by overlapping short grains of it, or frozen into a still cloud |
| Iron Voice | A bowed cymbal, a didgeridoo player | The moving mouth of the player shapes the metal, so it speaks |
| Tide Harp | An ocean drum, a đàn tranh | The sea drives a set of tuned strings, as wind drives an aeolian harp |
| Far Weather | A gong, a flexatone, a gong being scraped, the ocean drum | The atmosphere. The gong's own partials are bent towards your note, with metal and spray blown about above it |
| Undertow | A didgeridoo, a brake drum, a bass drum | A bass that breathes or growls |
| Yard | Bass drum, anvil, brake drums, cabasa, sleigh bells, slit drums | A drum kit. Each part has two versions that take turns |

- **Across is pitch, up and down moves between the instrument's two ends**, such as Finger and Frost. Strings are always in the song's key, and the notes of the chord that is sounding stand out
- **Far Weather has five weathers**: Dusk, Fog, Storm, Thaw and Abyss. Each sets every dial at once. Rim, Tide Harp and Iron Voice have moods that do the same
- **Dials**: strike, brightness, drift (how unsteady it is), halo (an octave above), scatter (bells, wires and glasses thrown about, some backwards) and space. The space itself is made from the ring of a gong, a zither, a slammed door or the sea
- **Keep what I turn** makes the song remember a dial while you turn it, for as long as your hand is on it. The movement is a fine line across the band that plays the instrument. Touch the dial to open the line, then draw on it, pull it, or use the arrow keys. Tap its name, or press Escape, to put it away. **Clear** takes it out again. With Keep off, a dial changes the whole song, or, where the song already moves it, all of that stretch. There is one value a beat, so a faster wobble is not kept
- **Hold** keeps notes sounding with your hands off. Touch a held string to let it go
- **They answer your hand.** Playing harder changes the tone as well as the volume. Struck notes come in pairs made with different recordings, which take turns, and every strike lands on a different spot, so no two in a row are the same
- **Bend a string**: rest on it, then pull it sideways. Pull further to cross to the next one
- **A MIDI keyboard**, by cable or Bluetooth, plays every note, in key or not. The mod wheel moves between the two ends, the pitch wheel bends, pressing harder makes a held note swell, and the pedal holds. Keyboards that bend each finger on its own (MPE) are recognised by what they send. Bends and pressure are heard in the recorded take, but the exported MIDI file has only the notes. With the panel open, a game controller plays it too
- **Record into a section** counts you in and records what you play as a take. The take is played again off the speakers to make the audio, so a stutter on your computer never ends up in it, and the notes go into the MIDI export. **Keep what I just played** does it afterwards: your last phrase, each note in the bar where you played it, also if the last one came after you pressed Stop, or if you have moved elsewhere since. A rest of two bars begins a new phrase. While a section goes round, it keeps the last round. If the song stood still, it begins at the playhead
- **Count me in** chooses between two bars of the song first and starting at once, on the first beat of the section
- **Record a sound** makes an instrument from anything you can put in front of a microphone. If it has a note, it is put in tune. If it has none, it sets tuned strings going. **Use a file** does the same with audio you have
- **In the song** hands an instrument to one of the song's bands. A song saved earlier keeps its sounds until you choose **Give every band a real instrument**

The notes a song needs are cast when it opens, in the order they are heard. Pressing Play before they are ready waits only for what the next four bars need. Finished casts are kept in your browser (the last 220 or so; the starter song and a few notes of every other instrument come to about 144 MB), so the next visit fetches them instead of making them again. Clearing the site's data removes them, along with any songs and recordings kept there.

## Playing it with a controller

The left hand is melody and the right hand is rhythm, as in the shape.

| Control | Does |
|---|---|
| Left trigger, right trigger | Squeeze the melody side, squeeze the rhythm side. Let go and it swells back |
| Right shoulder | Keep: write squeezes, notes, effects and dials into the song. Press again to stop |
| Left shoulder | Undo |
| D-pad | Bells, lead, chords, bass |
| Left stick | Notes around the rim, always in key. Flick harder for louder |
| Face buttons | Kick, clap, hats, perc. Hold for a roll |
| Right stick | Effects: left dark, right thin, up space, down grit |
| View, Menu | Next shape, play or stop |
| Click left stick, click right stick | Change sound, hold the effect |

If a button does the wrong thing, use **Teach buttons**. Without a controller, play the one on screen.

## Recording into a section

1. Tap a section's name on the horizon and press **Record here**. The first time, this connects your input and waits while you set your level.
2. The view closes in on the section and the song leads you in for two bars. What you play is drawn along the horizon.
3. The section comes round again with your take in it. Change the effect while it plays, press **Record again** for another take, or **Done**.

- **Takes stack up.** Recording the same section again keeps the earlier take one tap away. A new section goes onto the same track unless you choose another.
- **Effects never touch the recording.** Clean, Warm, Room, Echo, Wide, Radio, Grit and Dream are starting points; **Fine-tune** opens the six dials behind them. Each comes out about as loud as it went in, so louder does not pass for better.
- **Edges are soft.** A take comes in up to a beat early, so a pickup is not cut off, and fades over the beat after it. Turn that off with **Soft edges**.
- **Stop keeps what you have**, in whole bars. **Keep what I just played** does the same for the last time the song went through a section, even if you never pressed Record.
- The shape does not thin a take. Flip or tap beats to silence them.
- **Hear yourself** has three settings. *Off* leaves it to your interface's direct monitoring. *Effect only* lays the echo or hall over that, where a small delay does no harm. *Everything* sends all of you through the page, late by the time it shows. It starts off each time, and switches itself off if it starts to howl.

## Recording at 96 kHz on Windows

Use Chrome or Edge. Browsers follow the rate Windows has set for the device, so set it first:

1. Set the interface to 96 kHz in its own control panel.
2. In Windows, open Settings, System, Sound, pick the interface's input, and set its format to 96000 Hz. Do the same for its output.
3. In Swell, open **Record**, choose the input and press **Connect input**. The line under the meters shows the rate that really arrives.
4. Press **Measure delay** once, with an output patched into the input or a headphone held to the mic.

To record a loop that runs through the whole song, set **Into** to *The whole song*. It starts at the next bar if the song is playing, or after a one-bar count-in if it is not. The last 45 seconds are always in memory, and longer sections make room for themselves.

Browsers do not use ASIO drivers, so monitor through the interface's direct monitoring, not through Swell. Recordings stay in the browser you made them in; export to keep a copy.

`RESEARCH.md` covers the idea, prior art and measurements.

## Songs, earlier versions and files

- **Songs save themselves** in this browser, 0.4 seconds after a change and once more when you close the page.
- **Earlier versions** are kept by themselves: before the first change after a pause of two minutes, and every ten minutes of steady work. All of the last four hours stay, then one an hour for two days, one a day for two months and one a week after that. What was there before a reset, a new song, going back, or a file that replaces something stays for a month. Each line says what is different from the song as it is now.
- **A song file** (`.swell`) holds the song and every recording and instrument of your own it uses, unchanged, at the rate each was made. It is a zip: `song.json`, and each recording as a 32-bit float WAV. Opening a file of a song you already have replaces it, and keeps what was there as an earlier version.
- **Two windows on one song** follow each other. If both change it at the same moment, the later one goes on as a song of its own.
- A deleted song can be brought back until the next day. A recording that any song or earlier version uses can't be deleted from **Your loops**.
- Moving to another song waits for a take or a file that is still landing, so it goes into the song it belongs to. Closing the page during a take asks first.
- If the browser can't save, it says so once, and **Not saved** stays beside the name. If it can't keep an earlier version, a reset, going back, or a file that would replace the song is refused, not risked.
- Damage costs only the part it is in. A song that fails to open three times in a row is set aside in **Songs**, and the starter song opens instead.

The open song is in `localStorage` (`swell.v1`), where older versions of the page find it. All songs and their versions are in the IndexedDB database `swell.songs`, recordings in `swell`. A browser can still clear all of it, for example when site data is deleted, so save a song you care about to a file.

## The notes of a take

- A take on an instrument keeps every note with how hard it was struck, its bends and pressure, and where the dials stood. When one changes, only that note is made again: the old one is taken off the sound and the new one put on.
- Put a note back where it was and you have the take you played, not a copy of it.
- When the song changes key, takes go along the way the loops do. One with more than a quarter of its notes outside the key stays, and Swell says so.
- A take recorded before notes were kept stays as you played it when the key changes. If you change one of its notes, its sound is made again from its notes alone, without its bends. Its first sound is kept, and comes back when the notes do.
- Two instruments played in the same bars are both kept, each on its own track.
- By keyboard, with the notes focused: left and right choose a note, up and down change its pitch, with Shift by half steps. Shift with left and right moves it in time, Ctrl with left and right changes its length. Enter adds a note, Delete removes it.

## How the mix is made

- Loudness in a band's editor and its distance in the room are the same number. Below 120 Hz everything stays in the middle, wherever a band is placed.
- A band that was never moved is made exactly as before. The first change to its place or effect gives it a place of its own. **Put back** returns it to the loudness it had before it was first moved nearer or further.
- *As it is* only sets the level, so the highest peak is at -1 dB. *For streaming* and *Loud* turn the song up or down to -14 or -9 LUFS (ITU-R BS.1770-4), and peaks that would pass -1 dB are held back by a limiter that sees them 5 ms ahead, by 7 dB at the most. If that is not enough, the box says where it stopped.
- The band files start and end with the mix. They include the band's place, room, effect and the glue of the whole mix, so they add up to the mix as it was before its highest peaks were rounded off. Bars that use Grit add up only roughly, because Grit is made from the whole mix.
- With **Each band as its own file** on, the slow drift of the instruments runs a little differently, so that mix is not the same file as one without it. It is equally loud.
- Moving bands costs processing. In the fullest part of the starter song at 96 kHz an export took 50% of real time with every band moved, against 37% with none, on the test machine. Playing live takes more, about 60% with none moved, because the cheaper way to make the rooms is only used in exports. If a slower computer stutters, play at 48 kHz: the export can still be 96.

## No sound?

Under **BPM**, press **Check the sound**. Swell plays two notes and asks if you hear them. If not, it sends them another way, and then shows where to look. You can also choose the output there, except inside a page that forbids it, such as Claude's: open `index.html` as a file, or choose it in Windows.

- **The playhead moves**: sound is being made and goes somewhere else. On Windows, click the speaker in the taskbar and look at the chosen output. An audio interface often takes over, and Bluetooth headphones can go quiet while a microphone is in use
- **It stands still**: the output did not start. Another program may be holding it. Swell tries again by itself at the output's own rate. Under **BPM**, **Audio engine** sets it by hand
- **iPhone**: the ring switch can silence web pages. Swell asks to be treated as music, which has not been tried on an iPhone yet

## Tests

    node test/swell.test.js                  # all
    node test/swell.test.js gestures layout  # some

    node test/record.test.js 96000           # also 44100, playing, timing and section; Linux with PulseAudio
    node test/webkit.test.js                 # is it heard in Safari's engine; Linux, see the top of the file for what it needs

Needs Playwright. The `files` test also needs Python 3 with `mido`. Tests: `gestures ride layout audio files pad fx loops strum strings font takes arrange punch real without again touch play perform after mine safe own mix fix edges chords harmony hum feel keep heard moves turns`. `safe` covers saving, songs, versions and song files, `own` the loops of a section and how hard a note is, `mix` the room, loudness and the band files, `fix` and `edges` the notes of a take, `chords` and `harmony` the chords, `hum` singing and tapping, `feel` keys, controller and coming straight in, `keep` what **Keep what I just played** gives back, `heard` whether sound goes out under the browser's own rules, `moves` dials and places that change through the song, `turns` the hand that turns them. The eight before them cover the instruments: tuning, a browser that can't make them, a second visit, how they answer the hand, playing, recording a performance, keeping one afterwards, and instruments of your own.

`record.test.js` checks every sample of a take for breaks. `STRINGS=1` in front of it draws with the software renderer, the heaviest case.

## How it is drawn

- **The strings** are drawn live on the graphics card, one for each note of each loop: 80 in the starter song. Inside the shape a string lies level at its own height. Outside it, it is laid into the cord. A shape change moves the strings, never a filled area.
- **The light** comes from Blender Cycles. `art/silk.py` renders a bundle of fibres under studio light at 33 angles, measures the sheen, and writes that curve into the page. The glazed play ring is a Cycles render too.
- **Motion** follows the sound. A struck string shakes at a rate set by its pitch and for as long as its sound rings. While the song plays, time opens up around the playhead so you can read the notes, and closes again when you stop.
- **Recording comes first.** While an input is connected and the song plays, the strings hold one still picture.

The strings need WebGL 2 on a real graphics card. Without one the page draws the same song more simply. Add `#strings` to the address to force the full picture, slowly.

    pip install bpy==5.3.1 pillow                  # Python 3.13
    python art/silk.py sheen                       # measure the sheen, write it into index.html
    python art/silk.py ring                        # render the play ring, write it into index.html

## The typeface

All text is set in Reddit Sans, an open typeface chosen in a blind comparison of 35 ([how](RESEARCH.md#choosing-the-typeface)). `font/build.py` narrows its weight range, makes every digit the same width so counters never shift, and adds matching sharp and flat signs, which it lacked. The result is called Swell Text, because a changed font should not trade on the original's name. Its licence is in `font/OFL.txt`; keep that file with the font.

    pip install fonttools brotli
    python font/build.py                           # needs npm to fetch the original; updates index.html

## Changing the recordings

    python3 sound/tape.py <folder holding vcsl, sonic-pi and glass checkouts>

Cuts the pieces again and writes them into `index.html`. Needs `numpy`, `scipy`, `soundfile` and `ffmpeg`.

## Repeating the measurements

    cd research
    python3 fetch.py      # note data only, about 1 to 2 minutes per third; run "0 3", "1 3", "2 3" side by side
    python3 fit.py 2      # two edges, one curve and scrambled songs
    python3 order.py      # which stacking order works

Needs `numpy`.

The listening behind **Hum it** runs without a browser, on voices and hits made up by a program: `node research/hum/voices.js`, `node research/hum/taps.js` and `node research/hum/holes.js`. `research/hum/core.js` is a copy of that part of the page.
