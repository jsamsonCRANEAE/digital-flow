# safe: songs, earlier versions, song files

## What the musician can do now
1. Tap the song's name beside the wordmark: name it, start a new empty song, duplicate, delete (it can be brought back until the next day), open another. Each song keeps its own undo while the page is open.
2. Open **Earlier versions** and tap one to go back to it. Undo returns. Nothing is ever just gone: not after Reset, a reload, a damaged store, or two windows on one song.
3. **Save to a file** puts the song with every recording and own instrument in one `.swell` file, sample for sample. Open it here or on another computer with **Open a file**, or drop it on the page.

## For the README
Replace nothing, add after "Shape / Draw / Strum …" in the list of what it does:

- **Songs**: tap the song's name beside the wordmark. Name it, start a new one, duplicate it, delete it or open another. A new song is empty and wide open, so whatever you add is heard

And a section:

> ## Songs, earlier versions and files
>
> - **Songs save themselves** in this browser, 0.4 seconds after a change and once more when you close the page.
> - **Earlier versions** are kept by themselves: before the first change after a pause of two minutes, and every ten minutes of steady work. All of the last four hours stay, then one an hour for two days, one a day for two months and one a week after that. What was there before a reset, a new song, going back, or a file that replaces something stays for a month. Each line says what is different from the song as it is now.
> - **A song file** (`.swell`) holds the song and every recording and instrument of your own it uses, unchanged, at the rate each was made. It is a zip: `song.json`, and each recording as a 32-bit float WAV. Opening a file of a song you already have replaces it, and keeps what was there as an earlier version.
> - **Two windows on one song** follow each other. If both change it within the same moment, the later one goes on as a song of its own.
> - A deleted song can be brought back until the next day. A recording that any song or earlier version uses can't be deleted from **Your loops**.
> - If the browser can't save, it says so once, and **Not saved** stays beside the name.
>
> The open song is in `localStorage` (`swell.v1`), where older versions of the page find it. All songs and their versions are in the IndexedDB database `swell.songs`, recordings in `swell`.

Test name to add to the list: `safe`.
