# Paused work

Eight upgrades, paused on 25 December 2026. None of this is in `index.html` yet, and none has been reviewed or combined by the lead.

| Folder | What | State |
|---|---|---|
| `loops` | A section with its own loop, and how hard a note is | Finished by its builder, with its own test |
| `safe` | Several songs, earlier versions, song files | Stopped while checking. The patch fits |
| `mix` | The room, loudness, each band as a file | Stopped while testing. The patch fits |
| `fix` | Change the notes of a take after playing | Stopped while testing. The patch fits, notes not written |
| `chords` `hum` `moves` `feel` | See each `SPEC.md` | Not started |

To pick up: every `patch.json` was made for `index.html` as committed in `b6e2256`. From this folder:

    python3 tools/apply.py ../index.html /tmp/page.html loops

Each patch fits that page on its own. Then finish `safe`, `mix` and `fix`, combine all four, run every test, build the second four on top, and have the result reviewed. Paths in `tools/` point to a temporary folder and need changing.
