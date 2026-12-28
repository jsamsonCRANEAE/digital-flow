# Paused work

Eight upgrades, going in one at a time. Each is finished, attacked by a separate reviewer, run through every test, and only then put in `index.html` and taken out of this folder. **In so far: `safe` and `loops`.** Nothing below is in the page yet.

| Folder | What | State |
|---|---|---|
| `mix` | The room, loudness, each band as a file | Stopped while testing. The patch fits |
| `fix` | Change the notes of a take after playing | Stopped while testing. The patch fits, notes not written |
| `chords` `hum` `moves` `feel` | See each `SPEC.md` | Not started |

To pick up: every `patch.json` was made for `index.html` as committed in `b6e2256`, and still fits the page with `safe` and `loops` in it. From this folder:

    python3 tools/apply.py ../index.html /tmp/page.html mix

Each patch fits that page on its own. Paths in `tools/` point to a temporary folder and need changing.
