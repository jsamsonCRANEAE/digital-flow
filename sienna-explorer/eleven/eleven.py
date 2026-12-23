"""A small client for the ElevenLabs API: narration, sound effects, music, and image or video. Python standard library only.

  python eleven.py check                                          are the cue sheets right? (offline, free)
  python eleven.py make teardown.json --dry                       print exactly what would be sent, and the credits
  python eleven.py make teardown.json --max-credits 3000          make every sound the film still lacks
  python eleven.py make teardown.json --only effects --dry
  python eleven.py say "Five nuts hold the wheel on." --dry       one-off: say, sfx, music, image
  python eleven.py video video.json --shot shop_light --dry       image to video. Costs far more, so sending also needs --agreed
  python eleven.py collect --wait 600                             fetch finished images and videos
  python eleven.py account | voices | ledger

Nothing is paid for twice: every request is kept in out/ under a hash of all that was sent. To hear another version of a sound, give it "take": 2.
Set no key in a file. ELEVENLABS_API_KEY is used if it is set; otherwise a dummy is sent, for a network proxy that puts the real key in.
"""
import argparse, ast, base64, hashlib, http.client, json, math, os, re, socket, struct, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = Path(os.environ.get('ELEVEN_OUT') or HERE / 'out')
BASE = os.environ.get('ELEVEN_TEST_SERVER') or 'https://api.elevenlabs.io'                  # the tests run their own server on this machine
if BASE != 'https://api.elevenlabs.io' and not re.fullmatch(r'http://127\.0\.0\.1:\d+', BASE):
    sys.exit('ELEVEN_TEST_SERVER may only point at http://127.0.0.1')

# Published prices, read in December 2026 through search summaries of ElevenLabs' pages (see README). The API's own figure replaces the estimate when it sends one.
PRICE = {
    'speech': (1, 'character', 'https://elevenlabs.io/pricing/api and https://help.elevenlabs.io/hc/en-us/articles/35869113958801'),
    'effect': (40, 'second', 'https://elevenlabs.io/docs/overview/capabilities/sound-effects'),
    'effect_auto': (200, 'sound', 'https://elevenlabs.io/pricing'),
    'music': (15, 'second', 'https://elevenlabs.io/pricing (900 credits a minute)'),
    'video': ((234, 5000), 'second', 'no price per model is published; this range is a third party reading elevenlabs.io/pricing: https://siftguide.com/elevenlabs-image-video-pricing-credits-plans-2026/'),
    'image': ((250, 2650), 'image', 'no price per model is published; range from the same third party'),
}
HALF = ('eleven_flash_v2_5', 'eleven_flash_v2', 'eleven_turbo_v2_5', 'eleven_turbo_v2')     # half a credit per character


class Stop(Exception):
    """Something the person has to know about. Printed plainly, exit code 1."""


# ------------------------------------------------------------------------------------------------------------ the wire
def key():
    return (os.environ.get('ELEVENLABS_API_KEY') or 'added-by-the-proxy').strip()


def scrub(s):
    return s.replace(key(), '[key]') if len(key()) > 7 else s


class NoRedirect(urllib.request.HTTPRedirectHandler):                                       # a redirect would carry the key to another host
    def redirect_request(self, *a):
        return None


WEB = urllib.request.build_opener(NoRedirect)


def said(body):
    """ElevenLabs' own words for an error: (code, message). The body is {"detail": {...}}, a list for a bad field, or plain text from something in between."""
    try:
        d = json.loads(body)['detail']
    except (ValueError, KeyError, TypeError):
        return None, scrub(body.decode('utf-8', 'replace')[:300].strip())
    if isinstance(d, list):
        return 'bad_field', '; '.join('.'.join(map(str, e.get('loc', []))) + ': ' + str(e.get('msg')) for e in d if isinstance(e, dict))
    return (str(d.get('code') or d.get('status') or ''), scrub(str(d.get('message') or d))) if isinstance(d, dict) else ('', scrub(str(d)))


def explain(status, body):
    code, msg = said(body)
    tail = f' It said: {msg}' if msg else ''
    if status in (401, 403, 407) and code is None:
        return f'Something between here and ElevenLabs refused the request ({status}), most likely the network proxy.{tail}'
    if status == 401 and 'quota' in code or status == 402:
        return f'Not enough credits on the account or on this key ({status}).{tail}'
    if status in (401, 403):
        return f'ElevenLabs refused the key ({status} {code}). It is missing, wrong, not allowed to do this, or the plan does not include it.{tail}'
    if status == 422 or code == 'bad_field':
        return f'ElevenLabs did not accept a field ({status}).{tail}'
    return f'ElevenLabs answered {status} {code}.{tail}'


class Lost(Stop):
    """The request may have arrived, but no answer came back."""


def call(method, path, query=None, body=None, timeout=300):
    """One API call. Returns (headers, bytes). Anything but success ends in Stop, or Lost if it cannot be known whether the request was charged."""
    url = BASE + path + ('?' + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None}) if query else '')
    head = {'xi-api-key': key(), 'Accept': '*/*', 'User-Agent': 'eleven.py'}
    if body is not None:
        head['Content-Type'] = 'application/json'
    for n in range(4):
        try:
            with WEB.open(urllib.request.Request(url, None if body is None else json.dumps(body).encode(), head, method=method), timeout=timeout) as r:
                return r.headers, r.read()
        except urllib.error.HTTPError as e:
            text = e.read()
            if e.code == 429 and n < 3:                                                     # too busy: refused before any work, so asking again is free
                wait = e.headers.get('Retry-After', '')
                time.sleep(min(60, int(wait) if wait.isdigit() else 5 * 2 ** n))
                continue
            raise (Lost if e.code >= 500 else Stop)(explain(e.code, text)) from None
        except urllib.error.URLError as e:
            why = str(e.reason)
            if 'Tunnel connection failed' in why:
                raise Stop(f'The network proxy refused {urllib.parse.urlsplit(url).hostname} ({why}). The host has to be allowed in the network settings. Nothing was sent.') from None
            if isinstance(e.reason, (socket.gaierror, ConnectionRefusedError)):
                raise Stop(f'Could not reach {urllib.parse.urlsplit(url).hostname} ({why}). Nothing was sent.') from None
            raise Lost(f'The connection broke ({why}).') from None
        except (OSError, http.client.HTTPException) as e:
            raise Lost(f'The connection broke ({type(e).__name__}).') from None


def get(path, query=None):
    return json.loads(call('GET', path, query, timeout=60)[1])


# ------------------------------------------------------------------------------------------------------------ requests
class Req:
    """One paid request, the file it becomes, and what it should cost. take > 1 asks for another version of the same thing."""

    def __init__(s, kind, label, path, body, query=None, ext='mp3', price=None, count=1, take=1, factor=1.):
        s.kind, s.label, s.path, s.body, s.query, s.ext, s.take = kind, label, path, body, query or {}, ext, take
        c, unit, src = PRICE[price or kind]
        lo, hi = c if isinstance(c, tuple) else (c, c)
        s.count, s.unit, s.src, s.low, s.est = count, unit, src, math.ceil(lo * count * factor - 1e-9), math.ceil(hi * count * factor - 1e-9)
        s.hash = hashlib.sha256(json.dumps([path, s.query, body] + ([take] if take > 1 else []), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
        s.stem = OUT / f'{kind}-{s.hash}'

    @property
    def note(s):
        return s.stem.with_suffix('.json')

    @property
    def sent(s):
        return s.stem.with_suffix('.sent')

    def made(s):
        """What is on disk for this exact request: its record, or None. A record counts as finished only if its file is there."""
        if not s.note.exists():
            return None
        n = json.loads(s.note.read_text())
        return n if n['state'] != 'done' or (OUT / n['file']).exists() else None

    def file(s):
        n = s.made()
        return OUT / n['file'] if n and n['state'] == 'done' else None

    def show(s):
        """The request without the bulk of any picture in it."""
        def slim(x):
            if isinstance(x, dict):
                if 'content_base64' in x:
                    b = base64.b64decode(x['content_base64'])
                    return {**x, 'content_base64': f'<{len(b)} bytes, sha256 {hashlib.sha256(b).hexdigest()[:16]}>'}
                return {k: slim(v) for k, v in x.items()}
            return [slim(v) for v in x] if isinstance(x, list) else x
        return dict(method='POST', url=BASE + s.path, query=s.query, body=slim(s.body))

    def cost(s):
        many = f'{s.count:g} {s.unit}' + ('' if s.count == 1 else 's')
        return f'{many}, about {s.est} credits' if s.low == s.est else f'{many}, somewhere between {s.low} and {s.est} credits'


def speech(text, voice, model='eleven_multilingual_v2', settings=None, seed=None, fmt='mp3_44100_128', label='', take=1, rate=1.):
    if not re.fullmatch(r'[A-Za-z0-9]{8,64}', voice):
        raise Stop(f'"{voice}" is not a voice id')
    body = {'text': text, 'model_id': model}
    if settings:
        body['voice_settings'] = settings
    if seed is not None:
        body['seed'] = seed
    return Req('speech', label or text[:40], f'/v1/text-to-speech/{voice}/with-timestamps', body, {'output_format': fmt}, count=len(text), take=take, factor=(.5 if model in HALF else 1) * rate)


def effect(text, seconds=None, loop=False, influence=None, model='eleven_text_to_sound_v3', fmt='mp3_44100_128', label='', take=1):
    if seconds is not None and not .5 <= seconds <= 30:
        raise Stop(f'{label or text[:40]}: a sound effect is 0.5 to 30 seconds long, not {seconds}')
    if influence is not None and not 0 <= influence <= 1:
        raise Stop(f'{label or text[:40]}: prompt influence goes from 0 to 1')
    body = {'text': text, 'model_id': model}
    if seconds is not None:
        body['duration_seconds'] = seconds
    if influence is not None:
        body['prompt_influence'] = influence
    if loop:
        body['loop'] = True
    return Req('effect', label or text[:40], '/v1/sound-generation', body, {'output_format': fmt}, price='effect' if seconds else 'effect_auto', count=seconds or 1, take=take)


def music(text, seconds, model='music_v2_5', fmt='mp3_44100_128', label='', take=1):
    ms = round(seconds * 1000)
    if not 3000 <= ms <= 600000:
        raise Stop(f'{label or "music"}: a piece of music is 3 to 600 seconds long, not {seconds}')
    return Req('music', label or text[:40], '/v1/music', {'prompt': text, 'music_length_ms': ms, 'model_id': model, 'force_instrumental': True}, {'output_format': fmt}, count=seconds, take=take)


def size(b):
    """Width and height of a PNG or JPEG."""
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', b[16:24])
    i = 2
    while b[:2] == b'\xff\xd8' and i < len(b) - 9:
        if b[i + 1] in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', b[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    raise Stop('a start frame has to be a PNG or a JPEG')


def picture(path):
    p = Path(path) if Path(path).is_absolute() else ROOT / path
    if not p.exists():
        raise Stop(f'{path} is not there yet. Render it first: this project never sends a picture that did not come from its own model')
    b = p.read_bytes()
    if len(b) > 25_000_000:
        raise Stop(f'{path} is over the 25 MB limit')
    return {'type': 'inline_base64', 'content_base64': base64.b64encode(b).decode(), 'mime_type': 'image/png' if b[:4] == b'\x89PNG' else 'image/jpeg'}, size(b)


# Fields and allowed values of the video models in ElevenLabs' own package. Kling is on their website but not in the API.
VEO = dict(seconds=(4, 6, 8), aspect=('16:9', '9:16'), resolution=('720p', '1080p', '4K'))
VIDEO = {'veo-3.1-fast-generate-001': VEO, 'veo-3.1-generate-001': VEO}


def video(shot, common, draft=False):
    v = {**common, **shot}
    model, res = (v['draft_model'], v['draft_resolution']) if draft else (v['model'], v['resolution'])
    ok = VIDEO.get(model) or {}
    for k, x in (('seconds', v['seconds']), ('aspect', v['aspect']), ('resolution', res)):
        if x not in ok.get(k, ()):
            raise Stop(f'{shot["id"]}: {model} does not take {k} = {x}. ' + (f'It takes {ok[k]}' if ok else f'Models this client knows: {list(VIDEO)}'))
    body = {'model_id': model, 'prompt': v['prompt'], 'negative_prompt': v['avoid'], 'duration_secs': v['seconds'], 'aspect_ratio': v['aspect'], 'resolution': res, 'generate_audio': False}
    for a, b in (('start_frame', 'start'), ('end_frame', 'end')):
        if v.get(b):
            body[a], (w, h) = picture(v[b])
            x, y = map(int, v['aspect'].split(':'))
            if abs(w / h - x / y) > .02:
                raise Stop(f'{v[b]} is {w} x {h}, but the shot is {v["aspect"]}. Render it in that shape; do not let the model fill in the rest')
    return Req('video', shot['id'], '/v1/flows/video', body, ext='mp4', count=v['seconds'], take=v.get('take', 1))


def image(text, model, refs=(), aspect=None, resolution=None, take=1):
    body = {'model_id': model, 'prompt': text}
    if refs:
        body['images'] = [picture(r)[0] for r in refs]
    if aspect:
        body['aspect_ratio'] = aspect
    if resolution:
        body['resolution'] = resolution
    return Req('image', text[:40], '/v1/flows/image', body, ext='png', take=take)


# ------------------------------------------------------------------------------------------------------------ sending, once
def write(p, data):
    q = p.with_name(p.name + '.part')
    q.write_bytes(data)
    q.replace(p)


def log(r, charged, how):
    with open(OUT / 'ledger.jsonl', 'a') as f:
        f.write(json.dumps(dict(time=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), kind=r.kind, label=r.label, id=r.hash, estimated=r.est, charged=charged, charged_from=how), ensure_ascii=False) + '\n')


def send(r, resend=False):
    """Send one request, keep the answer, return the credits it took. A marker goes down first, so a request whose answer got lost is never repeated by itself."""
    OUT.mkdir(parents=True, exist_ok=True)
    if resend and not r.file():
        r.sent.unlink(missing_ok=True)
        r.note.unlink(missing_ok=True)
    try:
        os.close(os.open(r.sent, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        raise Stop(f'"{r.label}" is being sent by another run right now, or its answer got lost') from None
    try:
        head, data = call('POST', r.path, r.query, r.body)
    except Lost as e:
        raise Stop(f'{e} "{r.label}" may have been charged, so it will not be sent again unless you say --resend.') from None
    except BaseException as e:
        if isinstance(e, Stop):                                                             # refused, so nothing was made
            r.sent.unlink()
        raise
    raw = r.stem.with_suffix('.raw')                                                        # keep what was paid for, even if the lines below cannot read it
    write(raw, data)
    c = head.get('character-cost') or ''
    charged = float(c) if re.fullmatch(r'\d+(\.\d+)?', c) else None
    note = dict(kind=r.kind, label=r.label, take=r.take, request=r.show(), estimated=r.est, charged=charged, made=time.strftime('%Y-%m-%d'))
    if r.kind == 'speech':
        d = json.loads(data)
        data = base64.b64decode(d['audio_base64'])
        note['alignment'] = d.get('alignment') or d.get('normalized_alignment')
    if r.kind in ('video', 'image'):
        note.update(state='pending', generation=json.loads(data)['id'], ext=r.ext)
    else:
        f = r.stem.with_suffix('.' + r.ext)
        write(f, data)
        note.update(state='done', file=f.name)
    write(r.note, json.dumps(note, indent=1, ensure_ascii=False).encode())
    r.sent.unlink()
    raw.unlink()
    log(r, charged, 'the character-cost header' if charged is not None else 'not reported, estimate only')
    return r.est if charged is None else charged


def run(reqs, a):
    """Show the plan. With --dry stop there. Otherwise check it against --max-credits, then send what is missing, one by one."""
    seen, new = set(), []
    for r in reqs:
        n = r.made()
        if r.hash in seen:
            continue
        seen.add(r.hash)
        failed = n and n['state'] == 'failed'
        if n and not failed:
            print(f'  have   {r.kind:7}{r.label}' + ('' if n['state'] == 'done' else f'  ({n["state"]}, use collect)'))
        else:
            new.append(r)
            print(f'  {"failed" if failed else "new":6} {r.kind:7}{r.label}: {r.cost()}')
        if a.dry:
            print('\n'.join('         ' + x for x in json.dumps(r.show(), indent=1, ensure_ascii=False).splitlines()))
    total, low = sum(r.est for r in new), sum(r.low for r in new)
    print(f'{len(new)} to make, {len(seen) - len(new)} already here. About ' + (f'{total}' if low == total else f'{low} to {total}') + ' credits.')
    for s in sorted({r.src for r in new}):
        print('  price: ' + s)
    if a.dry:
        print('Dry run: nothing was sent.')
        return
    if not new:
        return
    if not a.resend and (odd := [r.label for r in new if r.made() or r.sent.exists()]):
        raise Stop(f'Sent before, but failed or never answered, so perhaps already paid for: {", ".join(odd)}. Look at the history on elevenlabs.io, then change it, or use --resend to pay again.')
    if a.max_credits is None:
        raise Stop('Say how much this may cost: --max-credits N')
    if total > a.max_credits:
        raise Stop(f'This could take {total} credits, over the limit of {a.max_credits}. Nothing was sent.')
    spent = 0
    for r in new:
        if spent + r.est > a.max_credits:
            raise Stop(f'Stopped before "{r.label}": {spent:g} credits spent, and {r.est} more could pass the limit of {a.max_credits}.')
        c = send(r, a.resend)
        spent += c
        print(f'  made   {r.kind:7}{r.label}: {c:g} credits', flush=True)
    print(f'Done, {spent:g} credits.')


def collect(wait):
    """Ask after images and videos that were sent, and fetch the finished ones. The download link is another host's, so it never sees the key."""
    end, left = time.time() + wait, None
    while True:
        left = [(p, n) for p in sorted(OUT.glob('*.json')) for n in [json.loads(p.read_text())] if n.get('state') == 'pending']
        for p, n in left:
            d = get(f'/v1/flows/{n["kind"]}/{urllib.parse.quote(n["generation"], safe="")}')
            if d['status'] == 'failed':
                n.update(state='failed', why=f'{d.get("failure_reason")}: {d.get("error_message")}')
                print(f'{n["label"]} failed. {n["why"]}')
            elif d['status'] == 'completed':
                host = urllib.parse.urlsplit(d['content_url'])
                if host.scheme != 'https' and BASE.startswith('https'):
                    raise Stop('The download link is not https')
                try:
                    with WEB.open(urllib.request.Request(d['content_url'], headers={'User-Agent': 'eleven.py'}), timeout=300) as r:
                        data = r.read()
                except OSError as e:
                    raise Stop(f'{n["label"]} is finished, but {host.hostname} could not be reached for the download ({getattr(e, "reason", e)}). It is not lost: allow that host, then run collect again.') from None
                f = p.with_suffix({'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/png': '.png', 'video/mp4': '.mp4'}.get(d.get('content_mime_type'), '.' + n['ext']))
                write(f, data)
                n.update(state='done', file=f.name)
                print(f'{n["label"]}: {f}')
            else:
                continue
            write(p, json.dumps(n, indent=1, ensure_ascii=False).encode())
        left = [n for _, n in left if n['state'] == 'pending']
        if not left or time.time() > end:
            break
        time.sleep(10)
    print(f'{len(left)} still being made' if left else 'Nothing is waiting')


# ------------------------------------------------------------------------------------------------------------ the voice
def stock(v):
    """Only a voice anyone can pick from the Voice Library: never someone's own clone, never a famous person's. Free to ask. Returns its price factor."""
    found = [x for x in get('/v1/shared-voices', {'search': v['name'], 'page_size': 100})['voices'] if x['voice_id'] == v['id']]
    if not found:
        raise Stop(f'The Voice Library has no voice {v["name"]} with id {v["id"]}. Look for another with: python eleven.py voices')
    x = found[0]
    if not x['name'].lower().startswith(v['name'].lower()):
        raise Stop(f'Voice {v["id"]} is called "{x["name"]}", not {v["name"]}. Not used.')
    if x['category'] in ('famous', 'cloned'):
        raise Stop(f'{x["name"]} is a {x["category"]} voice. This project uses neutral stock voices only.')
    return float(x.get('rate') or 1)


# ------------------------------------------------------------------------------------------------------------ cue sheets
def timeline():
    """Shot lengths, the order of the shots and the frame rate, read out of film.py itself without running it."""
    out = {}
    for n in ast.parse((ROOT / 'blender' / 'film.py').read_text()).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and getattr(n.targets[0], 'id', '') in ('FPS', 'SHOTS', 'CLIPS'):
            k, v = n.targets[0].id, n.value
            out[k] = {a.value: b.elts[1].value for a, b in zip(v.keys, v.values)} if k == 'SHOTS' else ast.literal_eval(v)
    return out['FPS'], out['SHOTS'], out['CLIPS']


def load(path):
    p = Path(path) if Path(path).exists() else HERE / path
    cue = json.loads(p.read_text())
    cue['palette'] = json.loads((HERE / 'effects.json').read_text())
    return cue


SPEAK = 15.                                                                                 # characters a second, for planning only. The mixer uses the real length


def check(cue):
    """Every problem in a cue sheet, as a list of sentences. Empty means it is fine."""
    fps, shots, clips = timeline()
    bad, at, n = [], {}, 0
    for k in clips[cue['film']]:
        at[k] = n
        n += shots[k]
    if (cue['fps'], cue['frames']) != (fps, n):
        bad.append(f'the sheet says {cue["frames"]} frames at {cue["fps"]}, film.py says {n} at {fps}')
    end = n / fps
    for c in cue['speech'] + cue['effects']:
        who = f'{c.get("id") or c.get("use")} at {c["shot"]}:{c["frame"]}'
        if c['shot'] not in at or not 0 <= c['frame'] < shots[c['shot']]:
            bad.append(f'{who} is outside its shot')
            continue
        t = (at[c['shot']] + c['frame']) / fps
        if abs(t - c['t']) > .001:
            bad.append(f'{who} should be at {t:.3f} s, not {c["t"]}')
        if 'use' in c:
            if c['use'] not in cue['palette']['effects']:
                bad.append(f'{who}: there is no such sound in effects.json')
            elif c['t'] + c.get('long', 0) > end + .001:
                bad.append(f'{who} runs past the end of the film')
            if not c.get('why'):
                bad.append(f'{who} does not say what is seen on that frame')
    S = sorted(cue['speech'], key=lambda c: c['t'])
    for c, nxt in zip(S, S[1:] + [None]):
        est = len(c['say']) / SPEAK
        if est > c['room']:
            bad.append(f'"{c["id"]}" needs about {est:.1f} s and has {c["room"]} s')
        if c['t'] + c['room'] > (nxt['t'] - .2 if nxt else end):
            bad.append(f'"{c["id"]}" may run into ' + (f'"{nxt["id"]}"' if nxt else 'the end of the film'))
        if re.search('toyota|lexus', c['say'] + c['caption'], re.I):
            bad.append(f'"{c["id"]}" names the car maker')
        s = c.get('source') or {}
        f = ROOT / s.get('file', '-')
        if not s.get('from') or not s.get('find'):
            bad.append(f'"{c["id"]}" has no source')
        elif not f.exists() or any(x not in f.read_text() for x in s['find']):
            bad.append(f'"{c["id"]}": {s["file"]} no longer says {s["find"]}')
    if cue['music']['seconds'] < end:
        bad.append('the music is shorter than the film')
    return bad


def wanted(cue, rate=1.):
    """Every request a film needs: {'speech': {line id: Req}, 'effects': {sound: Req}, 'music': {'music': Req}}."""
    P, v, m = cue['palette'], cue['voice'], cue['music']
    names = dict.fromkeys([c['use'] for c in cue['effects']] + [cue['room']['use']])
    snd = lambda k, e: effect(e['prompt'] + ('' if e.get('loop') else ' ' + P['style']), e['seconds'], e.get('loop', False), e.get('influence', P['influence']), P['model'], P['format'], k, e.get('take', 1))
    return dict(
        speech={c['id']: speech(c['say'], v['id'], v['model'], v['settings'], v['seed'], v['format'], c['id'], c.get('take', 1), rate) for c in cue['speech']},
        effects={k: snd(k, P['effects'][k]) for k in names},
        music={'music': music(m['prompt'], m['seconds'], m['model'], m['format'], cue['film'] + ' music', m.get('take', 1))})


# ------------------------------------------------------------------------------------------------------------ commands
def cmd_check(a):
    n = 0
    for f in a.sheets or ['teardown.json', 'assembly.json']:
        cue = load(f)
        bad = check(cue)
        n += len(bad)
        talk = sum(len(c['say']) for c in cue['speech']) / SPEAK
        print(f'{f}: {len(cue["speech"])} lines (about {talk:.0f} s of speech in {cue["frames"] / cue["fps"]:.1f} s), {len(cue["effects"])} effects from {len({c["use"] for c in cue["effects"]})} sounds. ' + ('Fine.' if not bad else 'Problems:'))
        print(''.join(f'  - {b}\n' for b in bad), end='')
    if n:
        raise Stop(f'{n} problems')


def cmd_make(a):
    cue = load(a.sheet)
    if bad := check(cue):
        raise Stop('The cue sheet has problems:\n  - ' + '\n  - '.join(bad))
    pick = a.only or ['speech', 'effects', 'music']
    todo = [r for k in pick for r in wanted(cue)[k].values()]
    if not a.dry and any(r.kind == 'speech' and not r.made() for r in todo):
        rate = stock(cue['voice'])                                                          # some library voices cost more than 1 credit a character
        todo = [r for k in pick for r in wanted(cue, rate)[k].values()]
    run(todo, a)


def cmd_video(a):
    d = json.loads((Path(a.file) if Path(a.file).exists() else HERE / a.file).read_text())
    shots = [s for s in d['shots'] if not a.shot or s['id'] in a.shot]
    if not shots:
        raise Stop('No such shot. There are: ' + ', '.join(s['id'] for s in d['shots']))
    if not a.dry and not a.agreed:
        raise Stop('Video costs far more than sound. Send it only after the owner has agreed to the price, and then add --agreed.')
    run([video(s, d['common'], a.draft) for s in shots], a)


def cmd_image(a):
    if not a.dry and not a.agreed:
        raise Stop('Send this only after the owner has agreed to the price, and then add --agreed.')
    run([image(a.text, a.model, a.image, a.aspect, a.resolution, a.take)], a)


def cmd_say(a):
    v = json.loads((HERE / 'teardown.json').read_text())['voice']
    rate = 1. if a.dry else stock(v)
    run([speech(a.text, v['id'], v['model'], v['settings'], v['seed'], v['format'], take=a.take, rate=rate)], a)


def cmd_account(a):
    s = get('/v1/user/subscription')
    print(f'Plan {s["tier"]}: {s["character_count"]} of {s["character_limit"]} credits used')


def cmd_voices(a):
    for v in get('/v1/shared-voices', {'search': a.search, 'language': 'en', 'use_cases': 'narrative_story', 'page_size': 30})['voices']:
        if v['category'] not in ('famous', 'cloned'):
            print(f'{v["voice_id"]}  {v["name"][:44]:46}{v["accent"]}, {v["age"]}, {v["gender"]}, x{v.get("rate") or 1:g}')


def cmd_ledger(a):
    f = OUT / 'ledger.jsonl'
    L = [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    for x in L:
        print(f'{x["time"]}  {x["kind"]:7}{x["label"][:40]:42}' + (f'{x["charged"]:g} credits' if x['charged'] is not None else f'about {x["estimated"]} credits (not reported)'))
    print(f'{len(L)} paid requests, {sum(x["estimated"] if x["charged"] is None else x["charged"] for x in L):g} credits')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    paid = argparse.ArgumentParser(add_help=False)
    paid.add_argument('--dry', action='store_true', help='print exactly what would be sent and the estimated credits, send nothing')
    paid.add_argument('--max-credits', type=int, help='stop before going over this many credits')
    paid.add_argument('--resend', action='store_true', help='pay again for something that was sent but failed or never answered')
    one = argparse.ArgumentParser(add_help=False)
    one.add_argument('text')
    one.add_argument('--take', type=int, default=1, help='another version of the same request')
    p = sub.add_parser('check', help='check the cue sheets against film.py and the project data')
    p.add_argument('sheets', nargs='*')
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser('make', parents=[paid], help='make every sound a film needs')
    p.add_argument('sheet')
    p.add_argument('--only', nargs='+', choices=('speech', 'effects', 'music'))
    p.set_defaults(fn=cmd_make)
    p = sub.add_parser('say', parents=[one, paid], help='one line of narration')
    p.set_defaults(fn=cmd_say)
    p = sub.add_parser('sfx', parents=[one, paid], help='one sound effect')
    p.add_argument('--seconds', type=float)
    p.add_argument('--loop', action='store_true')
    p.add_argument('--influence', type=float)
    p.set_defaults(fn=lambda a: run([effect(a.text, a.seconds, a.loop, a.influence, take=a.take)], a))
    p = sub.add_parser('music', parents=[one, paid], help='one piece of instrumental music')
    p.add_argument('--seconds', type=float, required=True)
    p.set_defaults(fn=lambda a: run([music(a.text, a.seconds, take=a.take)], a))
    p = sub.add_parser('image', parents=[one, paid], help='one picture')
    p.add_argument('--model', default='gemini-3.1-flash-image')
    p.add_argument('--image', action='append', default=[], help='a reference picture, from the project')
    p.add_argument('--aspect')
    p.add_argument('--resolution')
    p.add_argument('--agreed', action='store_true')
    p.set_defaults(fn=cmd_image)
    p = sub.add_parser('video', parents=[paid], help='image-to-video shots from a list')
    p.add_argument('file')
    p.add_argument('--shot', action='append')
    p.add_argument('--draft', action='store_true', help='the cheaper model at 720p')
    p.add_argument('--agreed', action='store_true', help='the owner has agreed to the price')
    p.set_defaults(fn=cmd_video)
    p = sub.add_parser('collect', help='fetch finished images and videos')
    p.add_argument('--wait', type=int, default=0, help='seconds to keep asking')
    p.set_defaults(fn=lambda a: collect(a.wait))
    sub.add_parser('account', help='plan and credits left').set_defaults(fn=cmd_account)
    p = sub.add_parser('voices', help='narrator voices in the Voice Library')
    p.add_argument('--search', default='calm')
    p.set_defaults(fn=cmd_voices)
    sub.add_parser('ledger', help='what was paid').set_defaults(fn=cmd_ledger)
    a = ap.parse_args()
    try:
        a.fn(a)
    except Stop as e:
        sys.exit(f'Stopped. {e}')


if __name__ == '__main__':
    main()
