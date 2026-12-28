# feel: nothing in the way of playing

Faults found by a tester with a (simulated) controller, keyboard and touch. Reproduce, then fix all:
- With the "Into" list focused in the Instruments panel, letter keys change the list instead of playing. Playing keys must play whenever that panel is open and no text is being typed.
- A controller that connects or reconnects flips the panel to Controller, even in the middle of a take.
- With the Instruments panel open, the drum and melody buttons of the controller play sounds that are not remembered by "Keep what I just played" and not recorded into a section.
- Pressing Record into a section takes about 10 seconds before bar one at 112 BPM (instruments being fetched, then a two bar lead-in). Keep the lead-in, but let the musician choose to come straight in, and never wait for sounds that section does not need.
- Newcomers: at 1280 and 390 px wide, write down what the first two minutes offer. A person who taps things at random must hear something good within ten seconds and must understand within a minute that the cords decide what is heard. Improve the first-run hint and nothing else on screen, unless a control is plainly mislabelled.
- On 390 px the Play ring covers the first section's name, so it cannot be tapped.
Then make playing faster and lighter:
- Time from key press to sound: measure what the page itself adds (scheduling margin of 3 ms in `pluck`, `latencyHint`, anything on the main thread first) and cut what can be cut. Offer the smallest stable buffer for playing, without risking recordings.
- The song at 96 kHz costs about half of one core (measure with offline renders of bars 37 to 39 against 37 to 38). Find where it goes with one band at a time and bring it down by at least a third without changing the sound by more than -60 dB: for example voices that ring on inaudibly, nodes that never stop, stereo work on mono sounds, drift oscillators for every instrument.
- Playing over a loop: let the musician loop a section and keep adding layers with an instrument, each pass kept on its own and any of them taken away again, without stopping. Find the simplest form of it with what exists (`loop`, takes stack up, Keep).
You own: `control`, `heardKey`, `letterDown`, `roll`, the hint line, voice lifetimes in `voice`, `sing`, `strike`. Coordinate with nothing else: other things are out of bounds.

Added since:
- "Keep what I just played" asks to keep the section named in the Into list, even when the person just played somewhere else, and then refuses with "Play the song through Intro first". It should keep what was just played, where it was played.
- Mix came in: with every band moved in the room the fullest part of the starter song at 96 kHz takes about 65% of real time on this machine, against 45% with none moved. Distance costs most, because it switches on the shared reverb (`graph`, `cv`). Bring both down. Measure with several long renders in turns (see /tmp/claude-0/s/337729974684/scratchpad/team/round3/cost.js), alone on the machine (`LONE=1`), because single short runs vary by a third.
- Takes on instruments keep their notes now (`perf.n`, `ntMake`), and a take that is made again must stay the same sound: the `fix` test checks this to 2e-4. If you change `sing`, `strike` or `berth`, live, song, take and export must change together.
- The order of importance: first the faults, then the cost, then latency, then layering over a loop. Stop when the first two are solid rather than leave four half done.
