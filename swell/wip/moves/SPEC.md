# moves: a sound that changes through the song

In every serious workstation any control can move over time. Here only the two cords and the effects stick (`S.fx`) do. The dials of an instrument (`dialOf`: mix, hit, open, drift, halo, toss, space) are one value for the whole song.

Build:
- **Move it while it plays, and it is remembered.** With Keep on (the control exists on the controller; find the best place for it for everyone), turning any dial of an instrument, or the place of a band in the Mix room if that is in the base, while the song runs writes the movement into the song from there on, for as long as the hand is on it. Let go, and what was there before carries on. Moving it again replaces that stretch.
- **See it and reshape it.** The movement must be visible on the song itself, on the one shape, not in lanes underneath: for example as the light or thickness of that band's strings, or a thin line across the band when that dial is chosen. Drawing on it with the hand changes it. Decide what is clearest, keep it quiet when nothing is chosen.
- One tap clears a movement, for a section or for the song. Undo covers a whole gesture as one step.
- Store: `S.moves={'bone.open':[…]}` with 4 values a bar (null = the dial's own value). `perBar(S)` already moves, copies and stretches it with sections.
- Playback and export must follow it exactly the same: `berth` and `sing` read the dials through `dialOf(k,G.song||S)`, so give them the moment. A long held note should move along with the dial while it sounds. No zipper noise: check for steps in the rendered audio.
- What the casting needs (`wants`) depends on a few dials (hit, halo, room): make sure a movement that opens one later has its casts.
You own: `dialOf`, `setDial`, the dials' interface, `berth`/`sing` where they read dials, `S.moves`.
