# Sound for the films, made with ElevenLabs

Narration, tool sounds and music for the two films in `blender/film.py`, plus a short list of image-to-video shots. **The voice, the sound effects, the music and any generated video are made by AI.** Nothing has been sent to ElevenLabs yet, so no sound exists yet either.

| File | What it is |
|---|---|
| `eleven.py` | Client for the ElevenLabs API. Python standard library only |
| `teardown.json`, `assembly.json` | Cue sheets: what is heard on which frame, and the source of every fact that is spoken |
| `effects.json` | The 17 sounds both films share |
| `mix.py` | Builds the soundtrack, puts it on the film without touching the picture, writes captions |
| `video.json` | Three image-to-video shots. Prepared, not sent |
| `test_eleven.py` | Tests. No key, no network |

## Run it

```
python eleven.py check                                    # cue sheets against film.py and the project data
python eleven.py make teardown.json --dry                 # exactly what would be sent, and the credits
python eleven.py account                                  # plan and credits left
python eleven.py make teardown.json --max-credits 2000    # pays
python mix.py teardown.json path/to/teardown.mp4          # out/teardown.mp4 and out/teardown.vtt
../kling/add_clip.sh out/teardown.mp4 "Teardown" "Cycles, AI voice and sound by ElevenLabs"
```

- **The key** never goes in a file. The client uses `ELEVENLABS_API_KEY` if it is set. Otherwise it sends a dummy, for a network proxy that swaps in the real key.
- **Nothing is paid for twice.** Each result is kept in `out/` under a hash of the full request. `"take": 2` on a line or sound asks for another version.
- **`--max-credits` is required** for anything that costs. The whole plan is checked first, then each request against what was really charged.
- **If an answer gets lost**, that request is not repeated until you say `--resend`, because it may have been charged.
- `python eleven.py ledger` lists what was paid.
- Needs ffmpeg for `mix.py`. `python test_eleven.py` takes about two minutes.

## Rules it keeps

- A cue has to match its frame in `film.py`. If a shot changes length, `check` fails until the sheet is corrected.
- Every spoken fact names a project file and the words in it. If those words go, `check` fails. **Engine figures come from Toyota's manual for the same V6 in the Camry**, as the main README explains.
- Only a stock voice from the Voice Library. The client refuses cloned and famous voices, and lines that name the car maker.
- `mix.py` stops and lists what is missing. It never fills a gap with silence.
- **Generated video never invents a part.** Shots start from a Cycles frame of the finished van. Sending one also needs `--agreed`, after the owner has said yes to the price.

## What it should cost

One take of everything, from `--dry`:

| | Teardown | Assembly | Both, shared sounds bought once |
|---|---|---|---|
| Narration | 156 | 183 | 339 |
| Effects | 1,068 | 1,112 | 1,248 |
| Music | 330 | 473 | 803 |
| **Credits** | **1,554** | **1,768** | **2,390** |

Expect some sounds to need a second or third take, so allow about 6,000. Some library voices cost more than 1 credit a character. The client asks for the voice's rate before it sends a line.

**Video: 2,808 to 60,000 credits for the three shots.** That range is wide because no page we could find gives the price per model. Figures from two other people's projects suggest about 2,400 credits for a 4-second draft and 6,000 for a 4-second 1080p shot. Neither is confirmed. ElevenLabs shows the price in its app before you send, so look there first.

## Plan and key

You need **Starter or higher**. Free is for non-commercial use, does not include video, and cannot use Voice Library voices through the API.

Give the key only these permissions, and a credit limit: Text to Speech, Sound Effects, Music Generation, Voices (read), User (read). Add Image & Video only if you agree to the video shots. The network has to allow `api.elevenlabs.io`. Finished videos come from a second address that is only known once a video is ready. `collect` names it if it is blocked.

## Licence

This is a summary, not legal advice. [ElevenLabs' terms](https://elevenlabs.io/terms) decide.

| | Free | Starter and higher |
|---|---|---|
| Commercial use | No | Yes |
| Credit | Required: put `elevenlabs.io` or `11.ai` in the title | Not required for music. For the rest, see your agreement |
| Music in film, TV, radio or big-studio games | No | No, that needs an Enterprise agreement |
| Music on streaming services | No | Not on Starter |

- A web viewer and online videos are covered on a paid plan. Ask ElevenLabs before a film with this music goes to a festival, a cinema or a broadcaster. One of their marketing pages says the music is cleared for film and TV, but the music terms say otherwise.
- Make the final sounds on the paid plan. We did not find a page that says whether sounds made on Free may be used commercially after an upgrade.
- Most pages say commercial use starts with Starter. One pricing page lists it only from Creator, so check the plan page before paying.
- Say that the voice, sound and music are AI-made wherever the film is shown. `mix.py` writes it into the file and the captions, but viewers do not see either note.
- The van's badge is visible in the start frame for the video shots.

## Where the facts about ElevenLabs come from

elevenlabs.io could not be opened from the machine this was built on. No request has been tried against the real API.

**Read directly from ElevenLabs' own Python package, [`elevenlabs` 2.86.0 on PyPI](https://pypi.org/project/elevenlabs/2.86.0/):**
- All addresses, field names, allowed values and limits the client sends: speech with timings, sound effects, music, image and video, voices, account
- The model names `eleven_multilingual_v2`, `eleven_text_to_sound_v3`, `music_v2_5` and `veo-3.1-*`. Kling is not among the video models
- The shape of the answers, and the names of the key permissions

**Only from search summaries of these pages, December 2026. Check them before relying on them:**
- Speech, 1 credit a character: [API pricing](https://elevenlabs.io/pricing/api)
- Effects, 40 credits a second when the length is set: [sound effects](https://elevenlabs.io/docs/overview/capabilities/sound-effects)
- Music, about 900 credits a minute, and what each plan includes: [pricing](https://elevenlabs.io/pricing)
- Default voices end on 31 December 2026, which is why this uses a library voice: [default voices](https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices)
- `music_v1` ends on 31 January 2027 and `eleven_text_to_sound_v2` on 1 March 2027, so neither is used: [models](https://elevenlabs.io/docs/overview/models)
- The `character-cost` header the ledger reads: [API introduction](https://elevenlabs.io/docs/api-reference/introduction)
- What error messages mean: [errors](https://elevenlabs.io/docs/eleven-api/resources/errors)
- The whole Licence section. Publishing and credit: [help article](https://help.elevenlabs.io/hc/en-us/articles/13313564601361). Music limits: [music terms](https://elevenlabs.io/music-terms)

**From other people's pages, not ElevenLabs:** every video and image price. The range is from [siftguide.com](https://siftguide.com/elevenlabs-image-video-pricing-credits-plans-2026/).

**Where the pages disagree:** whether effects are charged per second or per sound, whether the API is billed in credits or dollars, and whether the newest effects model can loop. The package accepts `loop` for it and the November 2026 changelog says it works. An older blog post says it does not. If the room tone comes back with a gap, `mix.py` still joins the turns with a half-second crossfade.
