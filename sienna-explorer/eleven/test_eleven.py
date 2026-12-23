"""Tests for eleven.py and mix.py. They need no key and no network: a stand-in server on this machine answers with test tones, and everything is
written to a temporary folder that is deleted afterwards.    python test_eleven.py"""
import array, base64, copy, http.server, json, math, os, re, struct, subprocess, sys, tempfile, threading, time, unittest, urllib.error, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = tempfile.TemporaryDirectory(prefix='eleven-test-')
T = Path(TMP.name)
KEY = 'sk_test_only_0123456789'
SEEN, FAIL = [], []                                                                         # requests the server got; answers it has been told to give instead


def tone(freq, seconds, quiet=.12, burst=True):
    """An mp3: silence, then a tone. A burst dies away quickly, like a click."""
    env = f'exp(-30*(t-{quiet}))' if burst else '1'
    with tempfile.NamedTemporaryFile(dir=T, suffix='.mp3') as f:                            # a file, not a pipe: only then can ffmpeg note the encoder's 25 ms delay in it
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f"aevalsrc='if(lt(t,{quiet}),0,.6*sin(2*PI*{freq}*(t-{quiet}))*{env})':s=44100:d={seconds}", '-b:a', '128k', f.name], check=True)
        return Path(f.name).read_bytes()


class Fake(http.server.BaseHTTPRequestHandler):
    polls = 0

    def log_message(self, *a):
        pass

    def answer(self, code, data, **head):
        data = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        for k, v in head.items():
            self.send_header(k.replace('_', '-'), str(v))
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do(self, body):
        path, _, query = self.path.partition('?')
        SEEN.append(dict(method=self.command, path=path, query=query, body=body, key=self.headers.get('xi-api-key')))
        if FAIL:
            f = FAIL.pop(0)
            return self.connection.close() if f == 'hang up' else self.answer(*f[:2], **(f[2] if len(f) > 2 else {}))
        if path == '/v1/shared-voices':
            return self.answer(200, dict(voices=[dict(voice_id='8dEUmyPMdDdK91vboYih', name='Sawyer - Calm Narrator', category='professional', rate=1.0, accent='american', age='middle_aged', gender='male')], has_more=False))
        if path == '/v1/user/subscription':
            return self.answer(200, dict(tier='starter', character_count=120, character_limit=30000))
        if path.endswith('/with-timestamps'):
            s, n = body['text'], len(body['text'])
            d = n / 16
            t = [.12 + d * i / n for i in range(n + 1)]
            return self.answer(200, dict(audio_base64=base64.b64encode(tone(300, .12 + d + .2, burst=False)).decode(), alignment=dict(characters=list(s), character_start_times_seconds=t[:-1], character_end_times_seconds=t[1:])), character_cost=n)
        if path == '/v1/sound-generation':
            f = 6000 if 'torque wrench' in body['text'] else 3000 if 'impact wrench' in body['text'] else 90 if body.get('loop') else 1000
            return self.answer(200, tone(f, body['duration_seconds'], burst=not body.get('loop')), character_cost=round(40 * body['duration_seconds']))
        if path == '/v1/music':
            return self.answer(200, tone(110, body['music_length_ms'] / 1000, quiet=0, burst=False), character_cost=330)
        if path == '/v1/flows/video' and self.command == 'POST':
            return self.answer(200, dict(id='gen_1', status='pending'))
        if path.startswith('/v1/flows/video/'):
            Fake.polls += 1
            return self.answer(200, dict(id='gen_1', status='completed', content_url=f'http://127.0.0.1:{PORT}/signed/clip', content_mime_type='video/mp4') if Fake.polls > 1 else dict(id='gen_1', status='generating'))
        if path == '/signed/clip':
            return self.answer(200, b'video bytes')
        self.answer(404, dict(detail=dict(status='not_found', message=path)))

    def do_GET(self):
        self.do(None)

    def do_POST(self):
        self.do(json.loads(self.rfile.read(int(self.headers['Content-Length']))))


SERVER = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Fake)
PORT = SERVER.server_address[1]
threading.Thread(target=SERVER.serve_forever, daemon=True).start()
ENV = {k: v for k, v in os.environ.items() if k != 'ELEVENLABS_API_KEY'} | dict(ELEVEN_TEST_SERVER=f'http://127.0.0.1:{PORT}', PYTHONDONTWRITEBYTECODE='1', NO_PROXY='127.0.0.1', no_proxy='127.0.0.1')
os.environ.update(ELEVEN_TEST_SERVER=ENV['ELEVEN_TEST_SERVER'], ELEVEN_OUT=str(T / 'mix'))
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import eleven, mix


def cli(*a, out='a', key=None, ok=True, script='eleven.py'):
    r = subprocess.run([sys.executable, str(HERE / script), *map(str, a)], capture_output=True, text=True, env=ENV | dict(ELEVEN_OUT=str(T / out)) | (dict(ELEVENLABS_API_KEY=key) if key else {}))
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    assert 'Traceback' not in r.stderr, r.stderr
    return r.stdout + r.stderr


def posts():
    return [s for s in SEEN if s['method'] == 'POST']


def onsets(film, freq, floor=.25, width=600):
    """Times at which a test tone of this pitch starts in a film's sound."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(film), '-map', '0:a:0', '-af', f'bandpass=f={freq}:width_type=h:w={width},bandpass=f={freq}:width_type=h:w={width}', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True, check=True)
    a = array.array('f', r.stdout)
    top, out, last = max(map(abs, a)), [], -1e9
    for i, v in enumerate(a):
        if abs(v) > floor * top:
            if i - last > 48000 * .10:
                out.append(i / 48000)
            last = i
    return out


def blank(name, frames, sound=False):
    f = T / name
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc=s=320x136:r=24:d={frames / 24}', *(['-f', 'lavfi', '-i', 'sine', '-shortest'] if sound else []), '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-frames:v', str(frames), str(f)], check=True)
    return f


class Client(unittest.TestCase):
    def setUp(self):
        SEEN.clear()
        FAIL.clear()

    def test_arguments(self):
        for bad in (['sfx', 'x', '--seconds', '0.4', '--dry'], ['sfx', 'x', '--seconds', '31', '--dry'], ['sfx', 'x', '--seconds', '1', '--influence', '2', '--dry'], ['music', 'x', '--seconds', '2', '--dry'], ['music', 'x', '--seconds', '601', '--dry'], ['nonsense'], ['make', 'teardown.json', '--only', 'smells']):
            cli(*bad, ok=False)
        self.assertEqual(SEEN, [])

    def test_dry_sends_nothing(self):
        o = cli('make', 'teardown.json', '--dry', out='dry')
        self.assertEqual(SEEN, [])
        self.assertFalse((T / 'dry').exists())
        for x in ('/v1/text-to-speech/8dEUmyPMdDdK91vboYih/with-timestamps', '/v1/sound-generation', '/v1/music', '"model_id": "music_v2_5"', '"eleven_text_to_sound_v3"', 'price: https://elevenlabs.io', 'nothing was sent'):
            self.assertIn(x, o)

    def test_limit(self):
        self.assertIn('--max-credits', cli('sfx', 'a click', '--seconds', 1, out='lim', ok=False))
        self.assertIn('over the limit', cli('sfx', 'a click', '--seconds', 1, '--max-credits', 39, out='lim', ok=False))
        self.assertEqual(posts(), [])
        cli('sfx', 'a click', '--seconds', 1, '--max-credits', 40, out='lim')
        self.assertEqual(len(posts()), 1)

    def test_limit_follows_real_cost(self):
        FAIL.append((200, tone(1000, 1), dict(character_cost=900)))                         # the first sound costs far more than planned
        o = cli('make', 'teardown.json', '--only', 'effects', '--max-credits', 1300, out='real', ok=False)
        self.assertIn('Stopped before', o)
        self.assertLessEqual(900 + sum(40 * p['body']['duration_seconds'] for p in posts()[1:]), 1300)

    def test_never_paid_twice(self):
        a = ('sfx', 'a click', '--seconds', 1, '--max-credits', 100)
        cli(*a, out='once')
        self.assertIn('0 to make', cli(*a, out='once'))
        self.assertEqual(len(posts()), 1)
        cli(*a, '--resend', out='once')                                                     # resend is for lost answers, not for finished files
        self.assertEqual(len(posts()), 1)
        cli(*a, '--take', 2, out='once')
        self.assertEqual(len(posts()), 2)
        self.assertEqual(posts()[0]['body'], posts()[1]['body'])
        self.assertIn('2 paid requests, 80 credits', cli('ledger', out='once'))

    def test_lost_answer(self):
        a = ('sfx', 'a bang', '--seconds', 1, '--max-credits', 100)
        for f in ('hang up', (500, dict(detail=dict(status='internal', message='oops')))):
            SEEN.clear()
            d = 'lost' + str(f)[:4].strip('( ')
            FAIL.append(f)
            self.assertIn('may have been charged', cli(*a, out=d, ok=False))
            self.assertIn('Sent before', cli(*a, out=d, ok=False))
            self.assertEqual(len(posts()), 1)
            cli(*a, '--resend', out=d)
            self.assertEqual(len(posts()), 2)

    def test_refusals(self):
        a = ('sfx', 'a thud', '--seconds', 1, '--max-credits', 100)
        for answer, words in (((401, dict(detail=dict(status='invalid_api_key', message='Invalid API key ' + KEY))), 'refused the key'), ((401, dict(detail=dict(status='missing_permissions', message='needs sound_generation'))), 'needs sound_generation'),
                              ((401, dict(detail=dict(status='quota_exceeded', message='You have 3 credits'))), 'Not enough credits'), ((403, b'request blocked: no rule allows host'), 'network proxy'),
                              ((422, dict(detail=[dict(loc=['body', 'text'], msg='too long')])), 'body.text: too long')):
            FAIL.append(answer)
            o = cli(*a, out='no', key=KEY, ok=False)
            self.assertIn(words, o)
            self.assertNotIn(KEY, o)
        SEEN.clear()                                                                        # a refusal costs nothing, so the next try goes straight through
        cli(*a, out='no', key=KEY)
        self.assertEqual(posts()[0]['key'], KEY)
        self.assertFalse([f for f in (T / 'no').iterdir() if KEY.encode() in f.read_bytes()])

    def test_busy_then_fine(self):
        FAIL.append((429, dict(detail=dict(status='too_many_concurrent_requests', message='busy')), dict(Retry_After=0)))
        cli('sfx', 'a tap', '--seconds', 1, '--max-credits', 100, out='busy')
        self.assertEqual(len(posts()), 2)

    def test_proxy_refuses(self):
        """The error Python raises when a proxy will not open the tunnel, made up here so that nothing leaves this machine."""
        real, eleven.WEB = eleven.WEB, type('W', (), dict(open=staticmethod(lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError(OSError('Tunnel connection failed: 403 Forbidden'))))))
        r = eleven.effect('a proxy test', 1)
        try:
            with self.assertRaisesRegex(eleven.Stop, 'proxy refused 127.0.0.1.*Nothing was sent'):
                eleven.send(r)
        finally:
            eleven.WEB = real
        self.assertFalse(r.sent.exists())                                                   # not marked as sent, so it can simply be tried again

    def test_redirect_not_followed(self):
        FAIL.append((302, b'', dict(Location=f'http://127.0.0.1:{PORT}/v1/user/subscription')))
        cli('account', out='re', key=KEY, ok=False)
        self.assertEqual(len(SEEN), 1)

    def test_dummy_key(self):
        self.assertIn('Plan starter', cli('account'))
        self.assertEqual(SEEN[0]['key'], 'added-by-the-proxy')

    def test_only_stock_voices(self):
        for v, words in ((dict(category='famous'), 'famous voice'), (dict(category='cloned'), 'cloned voice'), (dict(name='Someone Else'), 'not Sawyer'), (dict(voice_id='x'), 'has no voice')):
            FAIL.append((200, dict(voices=[dict(voice_id='8dEUmyPMdDdK91vboYih', name='Sawyer', category='professional') | v])))
            self.assertIn(words, cli('make', 'teardown.json', '--only', 'speech', '--max-credits', 9999, out='voice', ok=False))
        self.assertEqual(posts(), [])

    def test_other_servers_refused(self):
        r = subprocess.run([sys.executable, str(HERE / 'eleven.py'), 'check'], capture_output=True, text=True, env=ENV | dict(ELEVEN_TEST_SERVER='https://example.com'))
        self.assertNotEqual(r.returncode, 0)

    def test_video(self):
        png = lambda w, h: b'\x89PNG\r\n\x1a\n' + b''.join(struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d)) for k, d in ((b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)), (b'IDAT', zlib.compress(b'\0' * (w + 1) * h)), (b'IEND', b'')))
        (T / 'wide.png').write_bytes(png(320, 180))
        (T / 'scope.png').write_bytes(png(320, 136))
        d = json.loads((HERE / 'video.json').read_text())
        for s in d['shots']:
            s.update({k: str(T / 'wide.png') for k in ('start', 'end') if k in s or k == 'start'})
        (T / 'v.json').write_text(json.dumps(d))
        o = cli('video', T / 'v.json', '--dry', out='vid')
        self.assertIn('sha256', o)
        self.assertIn('"generate_audio": false', o)
        self.assertIn('between', o)
        self.assertIn('--agreed', cli('video', T / 'v.json', '--max-credits', 999999, out='vid', ok=False))
        self.assertIn('over the limit', cli('video', T / 'v.json', '--agreed', '--max-credits', 5000, out='vid', ok=False))
        self.assertEqual(SEEN, [])
        cli('video', T / 'v.json', '--shot', 'weather', '--agreed', '--max-credits', 20000, out='vid')
        self.assertIn('use collect', cli('video', T / 'v.json', '--shot', 'weather', '--agreed', '--max-credits', 20000, out='vid'))
        self.assertEqual(len(posts()), 1)
        self.assertEqual(posts()[0]['body']['start_frame'], posts()[0]['body']['end_frame'])
        self.assertIn('still being made', cli('collect', out='vid'))
        self.assertIn('.mp4', cli('collect', out='vid'))
        self.assertIsNone(SEEN[-1]['key'])                                                  # the download goes to another host, so no key
        for k, v, words in (('start', str(T / 'scope.png'), 'Render it in that shape'), ('start', 'kling/frames/none.png', 'not there yet'), ('seconds', 5, 'does not take')):
            b = copy.deepcopy(d)
            b['shots'][0][k] = v
            (T / 'b.json').write_text(json.dumps(b))
            self.assertIn(words, cli('video', T / 'b.json', '--shot', 'shop_light', '--dry', out='vid', ok=False))


class Cues(unittest.TestCase):
    def test_sheets(self):
        self.assertIn('Fine.', cli('check'))

    def test_catches_mistakes(self):
        good = eleven.load('teardown.json')
        self.assertEqual(eleven.check(good), [])

        def broken(fn, words):
            c = copy.deepcopy(good)
            fn(c)
            self.assertTrue(any(words in b for b in eleven.check(c)), (words, eleven.check(c)))
        broken(lambda c: c['effects'][0].update(t=9), 'should be at')
        broken(lambda c: c['effects'][0].update(frame=144), 'outside its shot')
        broken(lambda c: c['effects'][0].update(use='horn'), 'no such sound')
        broken(lambda c: c['effects'][-1].update(long=9), 'past the end')
        broken(lambda c: c['speech'][0].update(room=9), 'may run into')
        broken(lambda c: c['speech'][0].update(say='A very long line about five nuts that hold the wheel on the hub'), 'needs about')
        broken(lambda c: c['speech'][0].pop('source'), 'no source')
        broken(lambda c: c['speech'][0]['source'].update(find=['six nuts']), 'no longer says')
        broken(lambda c: c['speech'][0].update(say='Toyota nuts'), 'car maker')
        broken(lambda c: c.update(frames=500), 'film.py says')


class Mixer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for f in ('teardown', 'assembly'):
            cli('make', f + '.json', '--max-credits', 5000, out='mix')
        cls.film = {f: blank(f + '.mp4', n) for f, n in (('teardown', 504), ('assembly', 730))}

    def test_shared_sounds_bought_once(self):
        self.assertIn('0 to make', cli('make', 'teardown.json', '--dry', out='mix'))
        L = [json.loads(x) for x in (T / 'mix' / 'ledger.jsonl').read_text().splitlines()]
        self.assertEqual(len(L), len({x['id'] for x in L}))

    def finished(self, name, freq, use):
        film, out = self.film[name], T / f'{name}_sound.mp4'
        o = cli(f'{name}.json', film, '--out', out, out='mix', script='mix.py')
        self.assertIn('Picture unchanged', o)
        cue = eleven.load(name + '.json')
        i, peak = mix.loud(out)
        self.assertLess(peak, -1)
        self.assertAlmostEqual(i, -16, delta=1)
        self.assertEqual(mix.probe(out)[0], cue['frames'])
        s = json.loads(mix.ff('-v', 'error', '-show_entries', 'stream=codec_name,codec_type,duration', '-of', 'json', out, tool='ffprobe'))['streams']
        self.assertEqual({x['codec_type']: x['codec_name'] for x in s}, dict(video='h264', audio='aac'))
        self.assertAlmostEqual(float(s[0]['duration']), float(s[1]['duration']), delta=.05)
        want, got = [c['t'] for c in cue['effects'] if c['use'] == use], onsets(out, freq)
        self.assertEqual(len(want), len(got), (want, got))
        for a, b in zip(want, got):
            self.assertAlmostEqual(a, b, delta=.012)                                        # a frame is .042 s
        want, got = [c['t'] for c in cue['speech']], onsets(out, 300, width=60)
        self.assertEqual(len(want), len(got), (want, got))
        for a, b in zip(want, got):
            self.assertAlmostEqual(a, b, delta=.02)
        v = out.with_suffix('.vtt').read_text()
        self.assertTrue(v.startswith('WEBVTT\n'))
        ts = [sum(float(x) * k for x, k in zip(t.split(':'), (3600, 60, 1))) for t in re.findall(r'\d\d:\d\d:\d\d\.\d{3}', v)]
        self.assertEqual(ts, sorted(ts))
        self.assertEqual(len(ts), 2 * len(cue['speech']))
        self.assertLessEqual(ts[-1], cue['frames'] / 24)
        for c in cue['speech']:
            self.assertIn(c['caption'], v)
            self.assertIn(mix.stamp(c['t']), v)

    def test_teardown(self):
        self.finished('teardown', 3000, 'impact')

    def test_assembly(self):
        self.finished('assembly', 6000, 'click')

    def test_missing_sound(self):
        cue = eleven.load('teardown.json')
        f = eleven.wanted(cue)['effects']['impact'].file()
        f.rename(f.with_suffix('.away'))
        try:
            o = cli('teardown.json', self.film['teardown'], '--out', T / 'no.mp4', out='mix', ok=False, script='mix.py')
        finally:
            f.with_suffix('.away').rename(f)
        self.assertIn('effects "impact", needed at 0.29', o)
        self.assertFalse((T / 'no.mp4').exists())

    def test_wrong_film(self):
        self.assertIn('500 frames', cli('teardown.json', blank('short.mp4', 500), '--out', T / 'no.mp4', out='mix', ok=False, script='mix.py'))
        self.assertIn('overwrite', cli('teardown.json', self.film['teardown'], '--out', self.film['teardown'], out='mix', ok=False, script='mix.py'))

    def test_line_too_long(self):
        cue = eleven.load('teardown.json')
        cue['speech'][0]['room'] = 1.9
        r = eleven.wanted(cue)['speech'][cue['speech'][0]['id']]
        n = json.loads(r.note.read_text())
        slow = copy.deepcopy(n)
        slow['alignment']['character_end_times_seconds'][-1] = 3.
        r.note.write_text(json.dumps(slow))
        try:
            with self.assertRaisesRegex(eleven.Stop, 'takes 2.88 s'):
                mix.build(cue, self.film['teardown'], T / 'no.mp4')
        finally:
            r.note.write_text(json.dumps(n))

    def test_ducking(self):
        """With only music playing, it is quieter while a line is spoken."""
        cue = eleven.load('teardown.json')
        mix.build(cue, self.film['teardown'], T / 'duck.mp4', say=lambda *_: 0)
        def level(a, b):
            t = mix.ff('-i', T / 'duck.mp4', '-af', f'atrim={a}:{b},bandpass=f=110:width_type=h:w=30,bandpass=f=110:width_type=h:w=30,volumedetect', '-f', 'null', '-')
            return float(re.search(r'mean_volume: (-?[\d.]+)', t)[1])
        c = cue['speech'][1]
        self.assertAlmostEqual(level(8.2, 9.4) - level(c['t'] + .4, c['t'] + 2), mix.DUCK, delta=2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
