# Vibration analyzer

A browser tool for VibrationVIEW shaker tests. Add photos of the setup, open the test files, and it ranks what needs attention: tolerance, kurtosis, phase, resonances, wiring and polarity faults, and what changed across a series.

Open `index.html`. There is nothing to install or build, and it works offline. Files are read in the browser and never uploaded.

## What it opens

| File | What you get |
|---|---|
| `.vrd` random, sine-on-random | Control and channel spectra, tolerance, level and kurtosis history. Phase is indicative only: the file keeps under a second of waveform |
| `.vsd` sine sweep | Level and phase at every frequency, resonances, tolerance |
| `.vkd` shock | Pulse, velocity change, shock response spectrum |
| `.vfw` recording | Everything, with full phase and coherence |
| `.mat`, `.uff`, `.csv`, `.txt`, `.wav` | MATLAB exports (levels 4 and 5), Universal files, plain tables |

VibrationVIEW's native format is not published. The reader was worked out from Vibration Research's own MIT-licensed sample files, dated 2010. Every block's checksum is verified. A file that does not match is refused, not guessed at. Convert those with VibrationVIEW itself, in PowerShell:

```
Get-ChildItem *.vrd,*.vsd | ForEach-Object { & "C:\Program Files\Vibration Research\VibrationVIEW 2025\VibrationVIEW.exe" /mat $_.FullName /output ($_.FullName + ".mat") | Out-Null }
```

That option comes from Vibration Research's Python package. The loop has not been run against an installed copy.

## Setup photos

Drop photos in, then place each channel on them. Pins move with the measured gain and phase at the frequency under the cursor. On claude.ai, “Read photos with Claude” suggests channel positions and setup problems for you to confirm. It sends the photos and channel names only when pressed.

## Tests

```
node --test test/run.test.js     # maths and file readers, against SciPy and VibrationVIEW's own exports
node test/page.check.js          # the page itself, in Chromium (needs playwright)
python3 test/make_reference.py   # rebuilds the SciPy references (needs numpy, scipy, pyuff)
```

Sine-on-random is tested on simulated signals only.

## Files

`js/dsp.js` maths · `js/readers.js` file formats · `js/analyze.js` results and findings · `js/plot.js` charts · `js/app.js` files and state · `js/views.js`, `js/setup.js` the pages · `js/demo.js`, `js/rig-drawing.js` the simulated example · `js/samples.js` Vibration Research's sample files (MIT, licence in `test/fixtures`)
