# safe: nothing gets lost, and more than one song

A tester reproduced these. Fix all of them:
- a change followed at once by a reload is lost (saving waits 400 ms)
- Reset, then reload: the musician's song is gone for good, because undo lives only in memory
- a damaged stored song is silently replaced by the starter song and the damaged original overwritten
- two tabs overwrite each other without a word
- full or blocked storage: saving fails silently
- while a performance is being kept (`keep`) nothing is saved for minutes, because every change restarts the wait

Build:
- **Songs.** The song has a name (`S.name`, optional). It shows in the header beside the wordmark, small and calm, and opens a popup "Songs": the list of songs (name, when last changed), New song, Duplicate, Rename, Delete (undoable for the session or asks once), Open a file, Save to a file. New song offers an empty one: an empty song in Swell must be ready to play into in ONE action (today it takes 21 to clear the starter). Think about what "empty" should be here: a shape that is open so that whatever is added is heard.
- **Earlier versions.** Swell keeps versions by itself: at sensible moments (first change after a pause, before Reset, before a new song, before a file replaces something, at most every few minutes), thinned out as they age, with a cap. Going back to one is one tap and is itself undoable. Show when each was and how it differs in words a musician uses ("48 bars, 2 takes").
- **A song file.** One `.swell` file: a zip (there is a zip writer behind `pack`) with the song and every recording and own instrument it uses, bit-exact, at their own rate. It opens on another computer by the button or by dropping it on the page (see how audio files are dropped). Check a round trip sample for sample.
- **Quiet honesty.** If saving fails, one calm line says so and what to do (save to a file), once, not again and again.
Storage: keep `localStorage swell.v1` as the current song, so older pages still work. Other songs and versions go in their own IndexedDB database `swell.songs`. Recordings are in database `swell`, store `audio`, by id: find out what deletes them today and make sure a recording used by ANY song or version is never deleted. Nothing heavy while `inp` or `P`. Never lose a race: write the new song completely before switching.
You own: the header's left part, saving and loading (`changed`'s save, `boot`, `ok`, `upgrade`), Reset, the new popup. Fields: `S.name`, `S.id`.
