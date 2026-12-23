"""Works out the same rooms in Radiance, the reference lighting simulator from Lawrence Berkeley National Laboratory,
so the lux in src/lux can be checked against something this project did not write.
    pip install pyradiance
    LUX_ROOMS=/tmp/rooms.json npx vitest run tests/lux-maker.test.ts
    python tests/light/radiance.py /tmp/rooms.json tests/light/lux-reference.json
The lamps are the makers' files in src/lux/files.
Radiance uses a right-handed frame, so y is mirrored: the lab's y runs toward the front."""
import json, multiprocessing, os, subprocess, sys, tempfile, pyradiance
B = os.path.join(os.path.dirname(pyradiance.__file__), 'bin'); os.environ['PATH'] = B + os.pathsep + os.environ['PATH']; os.environ['RAYPATH'] = '.' + os.pathsep + os.path.join(os.path.dirname(pyradiance.__file__), 'lib')
FILES = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'lux', 'files'))
def quad(m, n, p): return f'{m} polygon {n}\n0\n0\n12 ' + ' '.join(f'{x:.6f} {-y:.6f} {z:.6f}' for x, y, z in p) + '\n'
def flat(t):
    """Radiance draws a round lamp with sides as a short cylinder, and the light it gives the sides never arrives: 5 to 11 % of the
    whole here, which a sum by hand from the candela table shows. Drawn as a disc, the same lamp gives the right light."""
    head, body = t.split('TILT=NONE'); n = body.split(); return head + 'TILT=NONE\r\n' + ' '.join(n[:9] + (['0'] if float(n[7]) < 0 else n[9:10]) + n[10:13]) + '\r\n' + '\r\n'.join(n[13:]) + '\r\n'
def work(c):
    r = c['room']; w, d, h = r['w'], r['d'], r['h']; t = tempfile.mkdtemp(); os.chdir(t); s = ''
    for name, v in [('ceil', r['ceil']), ('wall', r['wall']), ('floor', r['floor'])] + [(f'b{i}', b['rho']) for i, b in enumerate(r['blocks'])]: s += f'void plastic {name}\n0\n0\n5 {v} {v} {v} 0 0\n'
    s += quad('floor', 'f', [(0, 0, 0), (0, d, 0), (w, d, 0), (w, 0, 0)]) + quad('ceil', 'c', [(0, 0, h), (w, 0, h), (w, d, h), (0, d, h)])
    for i, (a, b) in enumerate([((0, 0), (w, 0)), ((w, 0), (w, d)), ((w, d), (0, d)), ((0, d), (0, 0))]): s += quad('wall', f'w{i}', [(*a, 0), (*b, 0), (*b, h), (*a, h)])
    for i, b in enumerate(r['blocks']): s += f"!genbox b{i} x{i} {b['x1'] - b['x0']:.6f} {b['y1'] - b['y0']:.6f} {b['z1'] - b['z0']:.6f} | xform -t {b['x0']:.6f} {-b['y1']:.6f} {b['z0']:.6f}\n"
    for i, l in enumerate(r['lamps']):
        open(f'l{i}.ies', 'w', newline='').write(flat(open(os.path.join(FILES, l['file'] + '.ies'), newline='', encoding='latin1').read())); subprocess.run(['ies2rad', '-dm', '-m', str(l['gain']), '-o', f'l{i}', f'l{i}.ies'], check=True, stderr=subprocess.DEVNULL)
        s += f"!xform -rz {-l['turn']} -t {l['x']} {-l['y']} {l['z']} l{i}.rad\n"
    open('room.rad', 'w').write(s); open('room.oct', 'wb').write(subprocess.run(['oconv', '-f', 'room.rad'], check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout)
    pts = ''.join(f"{x} {-y} {z} {n[0]} {-n[1]} {n[2]}\n" for x, y, z, n in c['points']); got = []
    # Straight light with the lamps cut fine. Bounced light is the difference of two runs with them cut coarse and nothing left to chance in the cutting, so that part cancels.
    for ab, ds, dj in ((0, '0.05', '0.6'), (0, '0.3', '0'), (14, '0.3', '0')):
        o = subprocess.run(['rtrace', '-I', '-h', '-w', '-ab', str(ab), '-ad', '16000' if c['fine'] else '4000', '-as', '0', '-aa', '0', '-lw', '5e-6', '-lr', '-14', '-ds', ds, '-dt', '0', '-dc', '1', '-dj', dj, 'room.oct'], input=pts, text=True, stdout=subprocess.PIPE, check=True).stdout
        got.append([round(179 * (0.265 * a + 0.67 * b + 0.065 * e), 3) for a, b, e in (map(float, l.split()) for l in o.strip().splitlines())])
    return c['name'], {'direct': got[0], 'all': [round(a + c - b, 3) for a, b, c in zip(*got)]}
def main(src, out):
    jobs = [{**c, 'fine': len(c['points']) < 13, 'points': c['points'][i:i + 12]} for c in json.load(open(src)) for i in range(0, len(c['points']), 12)]; got = {}
    with multiprocessing.Pool(3) as p:
        for name, r in p.map(work, jobs, 1):
            for k, v in r.items(): got.setdefault(name, {}).setdefault(k, []).extend(v)
    json.dump(got, open(out, 'w'))
if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]))
