# Lofi Filter (Windows plugin)

A lofi effect with a second, separate effect called **Rockman**: direct-recorded baritone guitar in the style of mk.gee. It comes as VST3, CLAP and VST2, 64-bit Windows.

**Download the 1.11 beta:** [`dist/LofiFilter-Windows-VST3.zip`](dist/LofiFilter-Windows-VST3.zip). [`BETA.txt`](BETA.txt) says what to test and report. It passes Steinberg's validator and runs in Wine, but hasn't been tried in a real Windows DAW yet.

![The plugin window](docs/screenshot.png)

## Install

1. Close your DAW and unzip the download.
2. Copy the folder `LofiFilter.vst3` to `C:\Program Files\Common Files\VST3\`.
3. Open the DAW, rescan plugins, and add **Lofi Filter** as an effect.

**Ableton Live** (10.1 or newer): Settings > Plug-Ins, turn on **Use VST3 Plug-In System Folders**, then **Rescan**. The plugin is in the browser under Plug-Ins > VST3.

VST3 is right for almost every DAW. `build-windows.sh` also makes CLAP and VST2 versions in a second zip, which isn't stored here because of its size. Pro Tools only loads AAX plugins, so it can't use this one.

The files are not code-signed. If Windows blocks them, open the zip's Properties and tick **Unblock** before extracting.

## Using it

| Action | Result |
| --- | --- |
| Drag a knob, or use the wheel | Change the value. Hold **Shift** for fine steps |
| Double-click, right-click or Ctrl-click a knob | Reset it |
| Click the preset name | Open the preset list. Red dots mark presets that use Rockman |
| Drag the bottom-right corner | Resize the window |
| Click the picture | Pluck it |

### Getting the Rockman sound

1. Put the plugin on a guitar DI track, with no amp sim before it.
2. Load **Rockman Standard**. It's one setting fitted to seven of his songs at once.
3. Click **MATCH MY GUITAR** and play normally for about ten seconds. The plugin corrects your guitar's level and tone towards the guitar the presets were made with. Compare with and without it: it helps most on quiet, dull or bright guitars. Right-click the button to clear it.
4. Click the arrows on **VOICE** to try the other songs' voicings with the same knob settings.

**Tuning.** Fan and forum sources put mk.gee's guitar in A standard. Drop 7 gives you that from a normally tuned guitar, and the song presets use it, with two exceptions. ROCKMAN Riff uses 5, because its stabs came out closer to the record that way. Are You Looking Up uses 4, because he is reported to use a capo there. If you play a real baritone, set Drop to 0.

**Delay.** With Drop on, Rockman is 8.7 ms late in total (the 1.1 beta was about 12.7). The plugin reports this to the DAW, so recorded tracks stay in time. For live playing, use a small buffer. The reported delay only changes when Drop goes to or from 0 or Rockman is first used, so switching Rockman on and off during a song moves nothing.

**Playing.** Use your fingers, near the neck, with big differences between soft and hard notes. Heavy flatwound strings help. Play higher than you'd expect: with Drop at 7, most of his notes fall between F3 and A4 as you finger them, roughly frets 3 to 10 on the D, G and B strings. Only about a fifth of the time goes to the low strings. (From notes a computer transcribed, so a rough guide.)

### Rockman controls

| Knob | What it does |
| --- | --- |
| Drop | Lowers the guitar 0 to 12 semitones. From standard tuning, 7 gives A, 5 gives B and 4 gives C |
| Sustain | Compressor amount and how long notes hang on |
| Drive | How hard the LED clipper and then the 4-track preamp are pushed |
| Tone | Dark to bright |
| Overtones | String resonance, notes ringing behind the bridge, and added harmonics |
| Bowed Pad | A bowed-string layer that follows your playing |
| Chorus | Stereo bucket-brigade chorus |
| Drift (button) | Every overtone's pitch wanders a little by itself, as it does on his records. It replaces 1.5's Vibrato, which swayed the whole guitar at once |
| Space | Gated multi-tap reverb |
| Mix | Blend with the dry signal |

### Play and Echo controls

| Knob | What it does |
| --- | --- |
| Touch | How much soft and hard picking differ. Middle leaves the sound as fitted, left evens it out, right exaggerates it |
| Double | Width of the second take. Left is mono, middle is what the voice measured, right is wide |
| Whammy | Bends the whole guitar from -12 to +5 semitones. It springs back when you let go. Map it to a pedal or automate it |
| Echo | A dark, slightly unsteady echo that runs into the preamp, so repeats get dirty |
| Time | Note lengths when the button beside it is lit (follows the song's tempo), milliseconds when it isn't |
| Repeats | How long the echo goes on |

### Pedals

Four effects from his reported rig that earlier versions didn't have. They start off, so older projects and presets sound the same.

| Knob | What it does |
| --- | --- |
| Burst | A short reverb driven into distortion. It roars behind a hit and shuts the moment the string stops. Turn Space down to hear it clearly |
| Ghost | Plays your last notes backwards through a grainy, slow converter, mostly in the gaps. The pieces follow the echo's Time knob |
| Glue | One compressor over guitar and reverb together, so the room swells up between hits. The volume stays the same |
| Swell (button) | Takes the pick off each note and fades it in over a quarter of a second, like a volume pedal. Works best when notes are left to ring |

### Grains

The **GRAINS** button above the Glue knob turns the picture into a granular screen. It cuts the last few seconds of your playing into short pieces and plays them over each other.

![The grain screen, frozen](docs/grains.png)

| Control | What it does |
| --- | --- |
| Cloud | Drag in it. Left to right: how long each grain is, 20 to 600 ms. Up: how many there are, 1 to 50 a second |
| Amount | How loud the cloud is. 0 is off |
| Pitch | -12 to +12 semitones |
| Scatter | At 0 all grains come from one spot, in the middle. Turned up, they come from the last second and a half, spread across left and right |
| Reverse | The share of grains that play backwards |
| Freeze | Stops recording and holds the cloud on what was just played, for as long as you like, while you play over it |

Double-click or right-click resets a control, and the wheel works too (Shift for grain length). All seven can be automated or mapped to a pedal or key in your DAW, which is the best way to use Freeze. Presets to start from: **Grain Cloud**, **Octave Dust** and **Reverse Fog**. Freeze isn't saved with presets.

Grains are off by default and haven't been measured against his records. They do fit his reported rig: the Chase Bliss Mood seen on his board is sold as a [granular micro-looper](https://www.andertons.co.uk/chase-bliss-mood-granular-micro-looper-delay-mood). This one is its own design, not a copy of it.

### Presets that use the pedals

**Full Rig** and the song presets (Ghost, with Drift and a faint Bowed Pad), **Blown Room** (mostly Burst), **Backwards** (mostly Ghost) and **Slow Gear** (Swell, with Ghost and Glue).

Where the ideas come from: [Gearnews](https://www.gearnews.com/the-mk-gee-guitar-tone-perfect-match/) lists a distorted reverb (Rainger Reverb-X) and a micro-looper (Chase Bliss Mood) on photos of his board. Andrew Aged, who plays guitar in his band, [told Guitar World](https://www.guitarworld.com/artists/guitarists/andrew-aged-mkgee-interview) that his own board on that tour had a Mood, a 424-style box used "as a super bright EQ/limiter" and a "Slow Gear-type pedal". They're built from descriptions of what such boxes do, not from their circuits.
Measured against his records, Ghost brings the sound closer. Burst makes no difference in small amounts, and Glue takes it slightly further away. See "How close" below. Burst, Glue and Swell are there as effects, not as part of the match.

Play, Echo and Pedals work while Rockman is on.

### Analog

![The Analog screen](docs/analog.png)

**ANALOG** opens three machines that add overtones the way real gear does. They can be stacked, and the bars show what they add, measured from your settings.

- **Tube** adds mostly even harmonics. Its bias moves as you play, so the mix changes along a note.
- **Tape** adds odd harmonics, sooner in the treble. It holds on to what came just before, like magnetic tape.
- **Iron** is a transformer. It thickens low notes and hardly touches high ones.
- **Life** lets the parts wander and makes left and right slightly different.

Only the added overtones are mixed in, over an untouched signal, so there's no delay and nothing changes at 0. The knobs keep the volume.

### 4-Track

![The 4-Track screen](docs/four-track.png)

**4-TRACK** is a cassette recorder from 1990, built from the service manual of the Tascam 424: the channel strip played too loud, and the tape behind it.

- **Guitar jack** loads the pickup as the original's input does, with about 50 kΩ and 1,500 pF. For a typical single coil, that moves the pickup's peak from about 3.5 to 1.4 kHz and takes 14 dB off at 5 kHz. Use it when a guitar goes straight in, with Rockman off.
- **Trim** is the first op-amp's gain, 0 to 40 dB. Four op-amps on a 10 V supply do all the clipping.
- **Low** and **High** are the original EQ circuit, at 100 Hz and 10 kHz.
- **Fader** drives the third op-amp, and **Master** the fourth.
- **Tape** sets how hard the tape is hit, and 0 leaves it out. **Speed** is 9.5, 4.8 or 2.4 cm/s. **Noise Red.** is dbx II, which breathes when the tape can't keep up.

| | The manual says | This measures |
|---|---|---|
| EQ at 100 Hz and 10 kHz | ±10 dB | +11.7 / -12.4 and +10.0 / -9.8 dB |
| Loudest input at minimum trim | 1.8 V | 1.8 V, 0.9% distortion |
| Tape distortion at 0 dB | 2% at most | 1.6% |
| Tape response, high speed, no dbx | 40 Hz to 16 kHz, ±3 dB | +1.6 / -1.8 dB |

#### Against the real thing

Two players have shared captures of their own Tascam 424s, which reproduce those machines to within 0.7% or better. The same guitar goes through a capture and through this plugin, one is subtracted from the other, and what's left is counted. A 98% match means 2% of the signal's energy is left over.

| Preset | Real machine | Match |
|---|---|---|
| 424 Clean | Trim low | 99.9% |
| 424 Driven | Trim up, starting to clip | 99.7% |
| 424 Cranked | Every knob near full | 98.3% |

These are for the whole plugin with its factory presets, on recordings of three real players that weren't used for tuning. Guitar Jack was off for this, since the captures were made from a line signal; the presets have it on, for a guitar plugged straight in. From 63 Hz to 4 kHz, the octave bands are within 0.5 dB (1 dB on Cranked), and the odd harmonics within about 1 dB. The even ones are quieter than the real machine's.

Then the same parts, unchanged, against the other player's 424, with only the knobs and that recording's own low and high cut fitted: 98.2% on its dirty setting and 97.0% on its dirtier one. The misses are mostly on very low notes.

What it took to get there:

- The EQ is solved node by node. When its op-amp hits the supply it lets go of its network, so a hard-driven boost stops boosting.
- The master stage clips too.
- The volume is matched from where the knobs stand, never from the playing. Matching it to the playing undid the machine's squash, and brought Cranked down to 80%.

The captures cover the channel strip, not the tape. Those figures come from the manual, and the slow speed is an estimate. The input jack is calculated from the schematic and a typical pickup.

Does it get closer to mk.gee? Full Rig recorded onto it (the preset Full Rig 4-Track) scores 47.5 against 48.2 without, closer on 8 of 12 songs and further on 1. That's a small step. Putting the real strip inside the Rockman chain, in place of the simpler one, made it worse.

### Ear candy

![The Ear Candy screen](docs/candy.png)

**CANDY** opens nine small textures that sit on top of the playing. Drag in a box to add one, and double-click to clear it.

| | |
|---|---|
| Halo | An octave-up glow that blooms behind each note and climbs as it fades |
| Glitter | Every pick throws a handful of tiny bells, tuned to the notes you just played |
| Whisper | Breath that follows what you play |
| Tape Stop | Stop the strings and the last moment winds down like a machine switched off |
| Stutter | Now and then a note trips over itself and repeats, faster and faster. The slider is how often |
| Droplets | Water dripping in tune |
| Climb | Echoes that go up an octave at a time, from side to side |
| Glass | Each chord leaves a wide, still pane of itself behind |
| Talk | The guitar says a vowel on every note |

Glitter, Stutter and Climb follow the song's tempo. The textures get quieter when you play softly and make room when you play hard. They come after Analog and 4-Track, so those don't distort them, and before the lofi section.

Glitter and Droplets listen for your notes. On songs they weren't tuned on, they caught 77% of the picks, and 7% of the notes they heard were wrong. All nine together use about 4% of one processor core.

### Random and Vary

**RANDOM** makes a new sound, and **VARY** makes a relative of the one you have. The arrows on RANDOM go back and forward through everything rolled while the window is open, so a good one is never lost. Save keeps it, with its name already filled in.

It's more than a throw of the dice:

- **It cooks.** Each sound gets a body, a room, some movement and a texture, each from a range that works, with a limit on how much can go on at once. Drop, Tape Pitch and your guitar match are left alone and grain pitches are octaves or fifths, so you stay in the key of the song.
- **It listens.** Every candidate plays a short phrase that you don't hear. Broken, dull, harsh or boomy ones are thrown away, and the rest are set to the loudness of the factory presets.
- **It explores.** It picks sounds unlike anything you've rolled before, factory presets included. What you've heard is remembered between sessions in `%APPDATA%\Lofi Filter\explored.txt`. Delete that file to start over.

Of 200 blind draws of every setting, 28% failed those checks, and no roll leaves without passing them. Played on four guitars, three of them recordings of real players, nine out of ten of 60 rolls stayed within 4 dB of the typical one, and the loudest was 4.5 dB above it. A telephone is never rolled on a dropped guitar: it cuts off the very notes that were dropped.

### Tools

The four buttons under the preset name:

- **A / B** switches between two versions of your sound. **Copy** makes them the same.
- **Save** (or "Save this sound" at the top of Your Presets in the preset list) suggests a name. Type your own, then press Enter or click Done. Your presets are in the second column of the preset list. Right-click one twice to delete it. They're text files in `%APPDATA%\Lofi Filter\Presets`, so you can back them up or share them.
- **Tuner** shows the note and how far off it is. It hears the guitar before Drop.

Clean, Edge and Dist are the three clipping modes. **Voice** sets stereo width and tone balance: **Standard**, or one leaning towards a song. Everything else that was fitted is shared by all voices. The presets named after songs pick the matching voice. **Volume On 10** is the fully distorted version, and **Tape Vibrato** adds tape wobble and a small drop.

**Play it with your hands.** Soft notes stay clean and hard notes distort. Your guitar's volume knob does the same job: 10 is dirtiest, and 6 to 7 is a good place to start.

### Lofi controls

Low-pass, Warmth, Room, Wow / Flutter, Vinyl Noise and Phone each have an on/off button. Tape Pitch shifts pitch without changing speed, because a live plugin can't slow the track down.

## How close is Rockman to the real thing?

**Closer than before, not a match, and nobody has done a listening test.** Software can still tell it apart from mk.gee.

The test: separate the guitar from 30-second previews of five mk.gee songs that were never used for tuning, transcribe it, play the same notes on clean guitar samples through the plugin, and measure the distance to the record. One setting, Rockman Standard, plays all five. Lower is closer.

| | Main score | Independent score | Texture |
| --- | --- | --- | --- |
| Ordinary chain (compressor, drive, EQ, chorus, room), tuned | 1.53 | 2.46 | 1.39 |
| Rockman 1.0 | 1.47 | 2.05 | 1.27 |
| Rockman 1.1 beta | 1.38 | 1.91 | 1.05 |
| **Rockman 1.2 beta** | **1.38** | **1.89** | **1.04** |
| Another of his songs | 1.21 | 1.40 | 0.85 |
| The other half of the same song | 0.77 | 0.89 | 0.64 |

The settings were tuned on the main score, using seven other songs. The other two scores were never tuned to. The improvement holds on all five songs for both of those, and on three of five for the main score. Five songs is a small sample, this was the second candidate tried on them, and the notes contain transcription mistakes, so even a perfect effect wouldn't score 0.

The presets named after songs are only slightly better than the old ones on passages they weren't tuned on (0.80 against 0.82), so treat them as flavours.

**A stricter test, and what it couldn't improve**

The separated guitar on the records still contains some cymbals and voice, and part of what looked like "his guitar is brighter and busier" was that leak. So a second test only counts the moments and pitches where the other instruments are at least 15 dB quieter than the guitar usually is there. It also measures its own floor: the plugin's output stands in for the record and is transcribed and replayed through the same plugin, which is what a perfect effect would score.

| | Rockman 1.2 | A perfect effect |
| --- | --- | --- |
| Seven practice songs | 1.40 | 0.75 |
| Five unseen songs | 1.57 | 1.29 |

Every retune tried against it got closer on the songs it was tuned on and no closer on the others: 24 settings at once (1.57), only the reverb's mids (1.60), and each song's preset tuned on half of its song and tested on the other half (1.41 before, 1.40 to 1.47 after). Added preamp noise moved the practice songs further away. None of it shipped.

One difference shows on all twelve songs: between 700 and 1100 Hz the plugin fills the gaps between partials more than his records do. The reverb and Drop both add to it. Playing low with Drop at 0 roughly halves it, but the overall score on the unseen songs stays the same.

**What 1.7 measured: how much is the guitar?**

The same notes went through the same Full Rig on seven sampled electric guitars, scored like the 1.5 table below (0 is identical).

| | Distance |
| --- | --- |
| Full Rig on the test guitar, against his records | 48 |
| Full Rig against itself: another guitar, notes transcribed | 54 on average (33 to 98) |
| Full Rig on the other six guitars, against his records | 55 to 78 |

- Two guitars through the identical plugin are, on average, further apart than this plugin is from his records. So this test can't find faults in the effect any more. What it still hears is guitar, strings, hands and transcription mistakes.
- That doesn't show the effect is perfect. Two of the more alike guitars come as close as 33.
- **Match My Guitar** closes the guitar part. It learned six guitars from one song and was judged on four others: 53.9 without it, 47.7 with it. A stronger correction was no better.

**What changed in 1.6: Drift**

1.5 found that his guitar moves in pitch, and guessed at a vibrato pedal. 1.6 measured it, by following single overtones through moments where little else plays:

| Pitch movement in cents | Total | 1-2 Hz | 2-3.5 | 3.5-5 | 5-7 | 7-10 | Do overtones move together? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **His records** | 7.3 | 3.6 | 4.2 | 4.6 | 3.8 | 3.2 | No (0.06) |
| Rockman Standard | 4.3 | 2.2 | 2.1 | 2.4 | 2.6 | 2.1 | No (0.17) |
| Vibrato, 1.5 | 10.6 | 3.1 | 4.5 | 8.9 | 9.1 | 4.4 | Often (0.57) |
| **Drift, 1.6** | 7.1 | 3.1 | 4.0 | 4.0 | 3.9 | 3.5 | |

- Drift was set from this table alone. The network below then put it level with the vibrato, a hair closer (48.2 against 48.5 on one performance; Standard is 52.9).
- The song presets now use the same recipe. Each is closer to its own song, seven out of seven (54.0 to 49.0 on average). Full Rig is still closer on five of the seven.
- **Correction:** 1.5 gave 45.5 as the best score a perfect effect could reach. That was too high, because its target had been through the separation step. Without that it's about 28, so there is more left to close than 1.5 said.
- Most of the clean moments come from three songs, so the table is a good hint and not the last word.
- Four recordings of real players gain much less than the test guitar does. What they play matters most: in that test, where every player plays something else, Match My Guitar made no difference. Where the notes are the same, it does (see 1.7).

**What changed in 1.5: a better judge, and a new Full Rig**

The tests further up compare a handful of measurements. From 1.5 on the main judge is [OpenL3](https://github.com/marl/openl3), an open neural network trained on a large amount of music. Our guitar takes the place of his in the real mix, playing notes transcribed from the record, and the network says how far the record has moved. Only the guitar's own range counts, because most of what sits above 3.3 kHz in the separated guitar is leaked cymbals.

| 100 = a raw guitar, average of two performances | All twelve songs | Closer / further than Standard |
| --- | --- | --- |
| Full Rig, 1.4 | 55.9 | 1 / 10 |
| Rockman Standard | 52.4 | |
| **Full Rig, 1.5** | **48.1** | **12 / 0** |
| A perfect effect (our own sound, transcribed and replayed) | about 28 | |

- **The 1.3 and 1.4 versions of this page said Full Rig was closer than Standard. By this judge it was further away.** The older test agrees that the new one is better than both (1.42, against 1.45 and 1.49; closer than Standard on 10 of 12).
- What made the difference: Vibrato, more Chorus, a faint Bowed Pad, Ghost, and a little less Space. Each was also tried against a target that doesn't have it, where it made things worse or changed nothing, so none of it is just blurring over mistakes.
- What made none: 45 other settings (well under 1 point on songs left out of the tuning), extra layers under the guitar, hiss, echo, slower-dying overtones.
- A guitar that is really tuned low (Drop at 0) now gets its low mids back, up to 2 dB around 380 Hz. That took it from 54.1 to 52.7 in the same test, so a dropped guitar still measures closer than a low one. The test guitar's lowest notes are stretched samples, so treat this one with care.

The network isn't a person, and the test guitar is sampled. Nobody has done a proper listening test yet.

**What changed in 1.4**

Drop is rebuilt inside, with the same delay. It was adding sound between the overtones and softening the pick. Every preset that uses Drop sounds a little clearer for it.

| | Before | 1.4 | The same notes on a truly low guitar |
| --- | --- | --- | --- |
| Clarity between overtones, 700 to 1100 Hz | 32.3 dB | 36.8 dB | 40.7 dB |
| Sharpness of the pick | 12.3 | 15.4 | 15.5 |
| Stray sound, one low E ringing | -35 dB | -50 dB | -59 dB |
| Stray sound, low E and G ringing together | -1 dB | -36 dB | -58 dB |

- It looks back up to 165 ms to tell strings apart, but only as far as the last pick, so it never mixes a new note with the one before.
- It follows each overtone's energy further out, and measures each one again once its neighbours are out of the way.
- What fits no overtone passes whole when a string is struck and is turned down while strings ring.
- Two notes a whole step apart on the lowest string (E and F sharp) still blur. Three frets apart is fine.

It was designed on plain test notes, not on his records, and still came closer to them on 10 of 12 songs with Full Rig (1.47 to 1.45 on average, measured as in the Pedals table).

Tried in the same round and left out, because they didn't help songs they weren't tuned on: another tune of 26 settings, slower-dying overtones, and a Burst that distorts in separate bands. CPU load is about one percentage point higher.

**What changed in 1.2**

- The delay is shorter and reported to the DAW.
- Two notes a whole step apart no longer sound rough through Drop, from about the A at the 2nd fret of the G string upwards (stray energy fell from -6 to -24 dB). An earlier version of this page said "low notes"; on the lowest strings that was wrong.
- New: Touch, Double, Whammy, Echo, A/B, tuner and saved presets.
- It used about 40% more CPU than 1.1, mostly for the cleaner Drop. Version 1.2.3 cut that by about 43% without changing the sound: the Windows runtime's sines, powers and cube roots were ten to twenty times slower than they needed to be, and the pitch drop's transform now works on four values at a time.

The score is unchanged within its margin of error. These changes are about playing it, not about the match.

**What changed in 1.1**

- Each note gets its snap back: a lift at the attack, then a quicker fall. This helped the most.
- Drop moves every string partial by itself instead of splicing the waveform, so chords and attacks stay clearer.
- High notes lose the strong second partial that his records don't have.
- The reverb no longer repeats at one fixed interval, and nothing rings at open-string pitches any more.
- A gate turns hum and hiss down between notes.
- Tried and left out, because they made it worse or made no difference: a hidden parallel layer, op-amp clipping without the LEDs, a tone stage that adapts to each song, and a reverb that closes when a string is stopped.

**What still doesn't match**

- Hard and soft notes come out more even than on the records. The chain keeps about 70% of your picking range. Turning Touch up gives it back, but scored worse on the test, so it isn't the default.
- On ROCKMAN's stabs, notes fall about 2 to 4 dB after the attack. The record falls 3 to 6 dB.
- His songs differ from each other in tone and width, and one setting can't follow that.

**Other guitars.** The presets were made with one clean electric guitar. On a duller guitar 15 dB quieter, matching improved the score from 1.42 to 0.77. An acoustic improved a little (0.93 to 0.85) and a nylon-string didn't (0.90 to 0.93).

In the code, `[S]` marks a figure taken from a source below, `[M]` one fitted to the recordings, and `[E]` an estimate. No audio from the songs is stored here.

- **Sourced:** baritone-strung offset guitar with flatwounds, direct into a Tascam 424 preamp; the preamp clips in its op-amps and has shelving EQ at 100 Hz and 10 kHz; X100 clean, edge and distortion voicing directions; chorus delay of 17-23 ms; MN3011 reverb tap positions; bowed-pad guitar synth layer.
- **Fitted:** final EQ, string and pickup curves, how fast the highs fade after a pluck, attack lift and fall, and the second-partial cut.
- **Estimated:** drive amounts, how loud the behind-bridge overtones are, reverb gate timing, and the pad's timbre.

Your hands, strings and guitar matter as much as the chain.

<details><summary>Sources</summary>

- [Gearnews: the mk.gee guitar tone](https://www.gearnews.com/the-mk-gee-guitar-tone-perfect-match/)
- [MusicRadar: Mk.pre and the Portastudio preamp](https://www.musicradar.com/music-tech/before-this-plugin-the-only-way-to-get-this-tone-was-by-chasing-down-old-hardware-or-buying-boutique-pedals-audio-hertzs-mk-pre-recreates-the-tascam-portastudio-preamp-that-colours-mk-gees-sought-after-guitar-tone)
- [Internet Tattoo: mk.gee guitar sound and tone](https://www.internettattoo.com/blog/mk-gee-guitar-sound-and-tone)
- [VGuitarForums: mk.gee rig thread](https://www.vguitarforums.com/smf/index.php?topic=37850.0)
- [VGuitarForums: tuning and string discussion](https://www.vguitarforums.com/smf/index.php?topic=38166.0)
- [OffsetGuitars: baritone Jaguar thread](https://www.offsetguitars.com/forums/viewtopic.php?t=127478)
- [Fretboard Journal: gear check](https://www.fretboardjournal.com/video/gear-check-the-guitarists-in-dijons-touring-band/)
- [Rainger FX: Reverb-X](https://www.raingerfx.com/shop/p/reverb-x) (gated, distorted reverb)
- [Aion FX: 424 tape preamp](https://aionfx.com/project/424-tape-preamp/) and its [build document](https://aionfx.com/app/files/docs/424_preamp_documentation.pdf)
- [Tascam 424 service manual](https://tetrakansupermonobloc.home.blog/2019/08/13/tascam-424-service-manual-and-schematics/) (schematics, specifications and alignment, read in full)
- TONE3000 captures of real 424s by [jakegideon](https://www.tone3000.com/tones/tascam-portastudio-424-preamp-distortion-2472) and [seieiyoshimura](https://www.tone3000.com/tones/tascam-424-65266), used for measuring only and not included here
- [PedalPCB forum: Rockman X100 schematic](https://forum.pedalpcb.com/threads/rockman-x100-rev-10-schematic-release.18863/)
- [FreeStompBoxes: Rockman X100](https://www.freestompboxes.org/viewtopic.php?t=30954)
- [DIYStompboxes: X100 threads](https://www.diystompboxes.com/smfforum/index.php?topic=126919.0)

The pages above were read as search extracts. These were read or watched in full:

- [Ben Provencial: mk.gee's guitar tone the easy way](https://www.instagram.com/reel/DLsbkaqJ7so/) (touch response, volume knob, distorted reverb tails, tuning)
- [Northern Valley Audio: how to get the mk.gee guitar tone](https://www.northernvalleyaudio.com/blog/modern-indie-guitar-tone-settings) (small pitch drop, tape wobble, short gated reverb)
- [Noise Chest: Are You Looking Up](https://noisechest.com/articles/mk-gee-are-you-looking-up) (fairly clean and bright, slightly crunchy, chorus)
</details>

## Building

On Debian or Ubuntu:

```bash
sudo apt install cmake git zip g++-mingw-w64-x86-64-posix
./build-windows.sh
```

| Path | Contents |
| --- | --- |
| `src/dsp/` | The sound. Header-only C++, no dependencies |
| `src/LofiPlugin.cpp`, `src/LofiUI.cpp` | Plugin and interface, built on [DPF](https://github.com/DISTRHO/DPF) |
| `art/` | Blender Cycles scenes for the whole interface. `layout.py` holds every position |
| `assets/lofi.pak` | The rendered frames |
| `tests/` | `dice.cpp` rolls the Random button by the hundred, `render.cpp` processes a WAV offline, `checks.cpp` stress-tests the engine, `judge.py` compares a change with an earlier version on every preset: sound and CPU |
| `patches/` | A DPF fix for parameter changes sent while the transport is stopped |

To re-render the artwork, install Blender's Python module (`pip install bpy`) plus `numpy`, `scipy`, `pillow` and `fonttools`, then in `art/`:

1. `python wear.py MAPS` paints decades of use as maps: where paint is gone, scratches, grime, rust and faded lettering. The damage follows `layout.py`, so moving a knob moves its wear.
2. Set `LOFI_WEAR=MAPS`, and `LOFI_FONT_BOLD` and `LOFI_FONT` to two font files.
3. Run `panel.py FRAMES/panel.png`, `controls.py FRAMES all` and `heroes.py`, and copy `MAPS/glass.png` to `FRAMES`. `LOFI_SHARD=0/4` to `3/4` splits the frames over four processes, and `LOFI_FINE=2` speeds up the aged cassette and strings, which look the same at 24 samples as at 72.
4. `pack.py FRAMES ../assets/lofi.pak FONT FONT_BOLD`

"Rockman" is someone else's trademark. That's fine for your own use, but rename the effect before selling this. The project isn't affiliated with mk.gee, Tascam or the trademark's owner.
