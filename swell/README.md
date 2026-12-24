# Swell

A music workstation prototype where the arrangement is one shape. If a note is inside the shape, you hear it.

Open `index.html` in a browser. It is one file with no build step; only the font loads from the web.

- **Draw, Step, Flip**: sculpt the edges freely, cut two-bar blocks, or make exceptions
- **Ride**: hold the shape while it plays to perform the arrangement
- **Sections**: tap one to loop, duplicate, delete or reshape it
- **Export**: a zip with a WAV mix and a MIDI file, one track per sound
- Keys: Space plays, Ctrl or Cmd+Z undoes; with the shape focused, arrows move by bar and nudge the top edge (Shift for the bottom edge)

`RESEARCH.md` covers the idea, prior art and measurements.

## Tests

    node test/swell.test.js                  # all
    node test/swell.test.js gestures layout  # some

Needs Playwright. The `files` test also needs Python 3 with `mido`.

## Repeating the measurements

    cd research
    python3 fetch.py      # note data only, about 1 to 2 minutes per third; run "0 3", "1 3", "2 3" side by side
    python3 fit.py 2      # two edges, one curve and scrambled songs
    python3 order.py      # which stacking order works

Needs `numpy`.
