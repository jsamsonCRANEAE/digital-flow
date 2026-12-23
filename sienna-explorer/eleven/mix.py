"""Build a film's soundtrack from its cue sheet and put it on the film. The picture is copied, not re-encoded.

  python mix.py teardown.json film.mp4                            writes out/teardown.mp4 and out/teardown.vtt
  python mix.py teardown.json film.mp4 --out somewhere/name.mp4

Every sound has to exist already (python eleven.py make teardown.json). If one is missing this stops and says which.
"""
import argparse, array, json, math, re, shutil, subprocess, sys, tempfile
from pathlib import Path
import eleven
from eleven import Stop

SR = 48000
VOICE, MUSIC, ROOM = -17., -27., -44.                                                       # loudness of each layer, LUFS
DUCK = 9.                                                                                   # how far music and room drop under speech, dB
TARGET, CEILING = -16., -1.                                                                 # the finished track: LUFS, and dBTP that no peak may reach
LEAD = .35                                                                                  # a sound that lands on its peak may start this much earlier


def ff(*a, tool='ffmpeg', data=False):
    """Run ffmpeg or ffprobe. Returns what it printed: ffmpeg's report, or with data the bytes on its output."""
    exe = shutil.which(tool)
    if not exe:
        raise Stop(f'{tool} is not installed')
    r = subprocess.run([exe, '-hide_banner'] + ['-nostdin'] * (tool == 'ffmpeg') + [str(x) for x in a], capture_output=True)
    if r.returncode:
        raise Stop(f'{tool} failed: ' + r.stderr.decode('utf-8', 'replace').strip()[-800:])
    return r.stdout if data else (r.stderr if tool == 'ffmpeg' else r.stdout).decode('utf-8', 'replace')


def probe(film):
    d = json.loads(ff('-v', 'error', '-count_packets', '-show_entries', 'stream=codec_type,nb_read_packets,avg_frame_rate', '-of', 'json', film, tool='ffprobe'))
    v = [s for s in d['streams'] if s['codec_type'] == 'video']
    if not v:
        raise Stop(f'{film} has no picture')
    a, b = map(int, v[0]['avg_frame_rate'].split('/'))
    return int(v[0]['nb_read_packets']), a / b


def pictures(film):
    """A fingerprint of the coded picture, to prove it was not touched."""
    return ff('-v', 'error', '-i', film, '-map', '0:v:0', '-c', 'copy', '-f', 'streamhash', '-hash', 'md5', '-', data=True)


def loud(f):
    """Integrated loudness (LUFS) and true peak (dBTP)."""
    t = ff('-i', f, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-').rsplit('Summary:', 1)[-1]
    num = lambda p: (lambda m: float(m[1]) if m else -99.)(re.search(p + r':\s+(-?[\d.]+)', t))
    return num('I'), num('Peak')


class Clip:
    """One sound, decoded once: where it starts, where its first loud moment is, where its peak is."""

    def __init__(s, src, tmp):
        s.src, s.wav = src, tmp / (src.stem + '.wav')
        ff('-v', 'error', '-y', '-i', src, '-map', '0:a:0', '-ar', SR, '-ac', 2, '-c:a', 'pcm_f32le', s.wav)
        a = array.array('f', ff('-v', 'error', '-i', s.wav, '-ac', 1, '-f', 'f32le', '-', data=True))
        s.long, s.top = len(a) / SR, max(map(abs, a), default=0.)
        if s.top < 1e-4:
            raise Stop(f'{src.name} is silent')
        at = lambda k: next(i for i, v in enumerate(a) if abs(v) >= s.top * k) / SR
        s.start, s.onset, s.peak = at(.01), at(.25), at(.999)

    @property
    def db(s):
        return 20 * math.log10(s.top)


def words(rec, who):
    """When a spoken line really starts and ends inside its own file, from the timings ElevenLabs sent."""
    a = rec.get('alignment')
    if not a or not a.get('characters'):
        raise Stop(f'The line "{who}" came back without timings, so it cannot be placed or captioned')
    k = [i for i, c in enumerate(a['characters']) if c.strip()]
    return a['character_start_times_seconds'][k[0]], a['character_end_times_seconds'][k[-1]]


def stamp(t):
    ms = round(t * 1000)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}'


def build(cue, film, out, say=print):
    if bad := eleven.check(cue):
        raise Stop('The cue sheet has problems:\n  - ' + '\n  - '.join(bad))
    end = cue['frames'] / cue['fps']
    n, fps = probe(film)
    if n != cue['frames'] or abs(fps - cue['fps']) > .001:
        raise Stop(f'{film} has {n} frames at {fps:g} a second. The cue sheet is for {cue["frames"]} at {cue["fps"]}, so nothing would land where it should')
    if Path(out).resolve() == Path(film).resolve():
        raise Stop('The output would overwrite the film')

    # --- everything the sheet asks for has to be there
    want, files, missing = eleven.wanted(cue), {}, []
    for group, reqs in want.items():
        for k, r in reqs.items():
            files[group, k] = r.file()
            if not files[group, k]:
                uses = [c['t'] for c in cue['effects'] if c['use'] == k] if group == 'effects' else [c['t'] for c in cue['speech'] if c['id'] == k] if group == 'speech' else [0.]
                missing.append(f'{group} "{k}"' + (f', needed at {", ".join(f"{t:.2f}" for t in uses[:6])}{" and more" if len(uses) > 6 else ""} s' if uses else ', under the whole film'))
    if missing:
        raise Stop(f'{len(missing)} sounds are missing:\n  - ' + '\n  - '.join(missing) + f'\nMake them with: python eleven.py make {cue["film"]}.json --max-credits N')

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clip = {k: Clip(f, tmp) for k, f in files.items()}
        ins, graph, lanes = [], [], {'speech': [], 'effects': []}

        def lay(kind, wav, cut, stop, hit, t, gain, pitch=1., reverse=False, pan=0., fade=.06):
            """Take cut..stop out of a sound, set its level, and lay it down so that its moment `hit` falls on film time t."""
            at, long = t - (hit - cut) / pitch, (stop - cut) / pitch
            late = max(0., -at)                                                             # it would start before the film does: drop that part
            at, long = at + late, min(long - late, end - at - late)
            fade, i = min(fade, long * .3), len(ins)
            ins.append(wav)
            f = [f'[{i}:a]atrim=start={cut:.6f}:end={stop:.6f}', 'asetpts=PTS-STARTPTS'] + ['areverse'] * reverse
            f += [f'asetrate={round(SR * pitch)}', f'aresample={SR}'] * (pitch != 1) + [f'atrim=start={late:.6f}', 'asetpts=PTS-STARTPTS'] * (late > 0)
            f += [f'volume={gain:.2f}dB', 'afade=t=in:d=0.002', f'afade=t=out:st={long - fade:.4f}:d={fade:.4f}']
            f += [f'pan=stereo|c0={min(1., 1 - pan):.3f}*c0|c1={min(1., 1 + pan):.3f}*c1'] * (pan != 0)
            # adelay stamps its silence with broken times and atrim would then drop it, so count the samples again from zero
            graph.append(','.join(f + [f'adelay=delays={round(at * SR)}S:all=1', 'asetpts=N/SR/TB']) + f'[l{i}]')
            lanes[kind].append(f'[l{i}]')

        # --- speech: on time, one line after another, each at the same loudness
        talk, last = [], None
        for c in sorted(cue['speech'], key=lambda c: c['t']):
            k = clip['speech', c['id']]
            a, b = words(want['speech'][c['id']].made(), c['id'])
            t0, t1 = c['t'], c['t'] + b - a
            if b - a > c['room']:
                raise Stop(f'"{c["id"]}" takes {b - a:.2f} s and has {c["room"]} s. Shorten the text, or raise "speed" a little')
            if last and t0 < last[1] + .15:
                raise Stop(f'"{c["id"]}" would start while "{last[0]}" is still speaking')
            last = (c['id'], t1)
            lay('speech', k.wav, max(0., a - .04), min(k.long, b + .12), a, t0, VOICE - loud(k.wav)[0], fade=.05)
            talk.append((t0, t1, c['caption']))
        # --- effects: the moment that matters falls on the frame
        for c in cue['effects']:
            e, k = cue['palette']['effects'][c['use']], clip['effects', c['use']]
            p, how = c.get('pitch', 1.), c.get('sync') or e.get('sync', 'onset')
            hit = {'start': k.start, 'onset': k.onset, 'peak': k.peak}[how]
            cut = max(0., hit - {'start': 0., 'onset': .003, 'peak': LEAD * p}[how])
            stop = min(k.long, hit + c['long'] * p) if 'long' in c else k.long
            lay('effects', k.wav, cut, stop, hit, c['t'], c.get('level', -12) - k.db, p, c.get('reverse', False), c.get('pan', 0.))
        for kind, tags in lanes.items():
            graph.append(''.join(tags) + f'amix=inputs={len(tags)}:normalize=0:duration=longest,apad=whole_dur={end},atrim=0:{end}[{kind}]')
        # --- music and room tone, pulled down under every line and let back up
        ramp = '+'.join(f'min(clip((t-{a - .25:.3f})/.22,0,1),clip(({b + .45:.3f}-t)/.45,0,1))' for a, b, _ in talk)
        duck = f"asetnsamples=n=128:p=0,volume=eval=frame:volume='1-{1 - 10 ** (-DUCK / 20):.4f}*min(1,{ramp or 0})'"
        m, i = clip['music', 'music'], len(ins)
        if m.long < end - .5:
            raise Stop(f'The music is {m.long:.1f} s long and the film {end:.1f} s')
        ins.append(m.wav)
        graph.append(f'[{i}:a]volume={MUSIC - loud(m.wav)[0]:.2f}dB,apad=whole_dur={end},atrim=0:{end},afade=t=in:d=0.3,afade=t=out:st={end - 1.2:.3f}:d=1.2,{duck}[music]')
        r, over = clip['effects', cue['room']['use']], .5
        turns = max(1, math.ceil((end - over) / (r.long - over)))
        prev = ''
        for j in range(turns):                                                              # laid end over end, half a second of each turn melting into the next
            i = len(ins)
            ins.append(r.wav)
            graph.append(f'[{prev}][{i}:a]acrossfade=d={over}:c1=qsin:c2=qsin[r{j}]' if prev else f'[{i}:a]anull[r{j}]')
            prev = f'r{j}'
        graph.append(f'[{prev}]volume={ROOM - loud(r.wav)[0]:.2f}dB,atrim=0:{end},afade=t=in:d=0.25,afade=t=out:st={end - .6:.3f}:d=0.6,{duck}[room]')
        graph.append(f'[speech][effects][music][room]amix=inputs=4:normalize=0:duration=longest,atrim=0:{end}[mix]')
        (tmp / 'graph.txt').write_text(';\n'.join(graph))
        ff('-v', 'error', '-y', *[x for w in ins for x in ('-i', w)], '-filter_complex_threads', 2, '-filter_complex_script', tmp / 'graph.txt', '-map', '[mix]', '-c:a', 'pcm_f32le', '-ar', SR, tmp / 'mix.wav')

        # --- even loudness, no peak at the ceiling: limit at four times the sample rate, encode, measure what came out, tighten if needed
        gain, limit = TARGET - loud(tmp / 'mix.wav')[0], CEILING - 1.
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        part = Path(out).with_name('part_' + Path(out).name)
        for _ in range(6):
            ff('-v', 'error', '-y', '-i', film, '-i', tmp / 'mix.wav', '-filter_complex', f'[1:a]volume={gain:.2f}dB,aresample={SR * 4},alimiter=limit={10 ** (limit / 20):.4f}:level=disabled:attack=2:release=60,aresample={SR},apad=whole_dur={end},atrim=0:{end}[a]',
               '-map', '0:v:0', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', SR, '-map_metadata', '-1', '-metadata', 'comment=Voice, sound effects and music made with AI (ElevenLabs)', '-movflags', '+faststart', part)
            got = loud(part)
            if got[1] < CEILING - .1 and abs(got[0] - TARGET) < 1:
                break
            limit -= max(0., got[1] - CEILING + .3)
            gain += TARGET - got[0]
        else:
            part.unlink()
            raise Stop(f'Could not reach {TARGET} LUFS under {CEILING} dBTP: got {got[0]} LUFS, {got[1]} dBTP')
        if pictures(part) != pictures(film):
            part.unlink()
            raise Stop('The picture changed on the way. Nothing was written')
        part.replace(out)
    vtt = ['WEBVTT', '', 'NOTE Voice, sound effects and music are made with AI', '']
    for j, (a, b, text) in enumerate(talk):
        b = min(max(b, a + 1.2), end, talk[j + 1][0] - .05 if j + 1 < len(talk) else end)   # long enough to read
        vtt += [f'{stamp(a)} --> {stamp(b)}', text, '']
    Path(out).with_suffix('.vtt').write_text('\n'.join(vtt), encoding='utf-8')
    say(f'{out}: {end:.2f} s, {got[0]:.1f} LUFS, peak {got[1]:.1f} dBTP, {len(talk)} lines, {len(cue["effects"])} effects. Picture unchanged.\n{Path(out).with_suffix(".vtt")}')
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sheet')
    ap.add_argument('film')
    ap.add_argument('--out')
    a = ap.parse_args()
    try:
        cue = eleven.load(a.sheet)
        if not Path(a.film).exists():
            raise Stop(f'{a.film} is not there yet')
        build(cue, a.film, a.out or eleven.OUT / f'{cue["film"]}.mp4')
    except Stop as e:
        sys.exit(f'Stopped. {e}')


if __name__ == '__main__':
    main()
