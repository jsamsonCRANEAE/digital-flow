"""Cycles renders of the workshop scene.

  python render.py stills [names...] [--res 1920x1080] [--spp 32] [--out DIR]   matched first and last frames, plus beauty stills
  python render.py clip explode [--res 640x360] [--spp 16] [--fps 24]           a short animation, written as numbered PNG frames
  python render.py blend FILE.blend                                             save the rigged scene to open in Blender

Each pair (a = start, b = end) shares one camera, so a video model only has to fill in the motion between them.
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import scene

# name: controls, camera position, target, lens in mm
EXPLODE = ((-5.0, -3.6, 2.35), (1.35, 0, 1.62), 22)
LIFT = ((-4.3, -2.5, 1.15), (1.3, 0, 1.45), 27)
BAY = ((-2.55, -1.15, 1.75), (-.25, .02, .92), 30)
STILLS = {
    'explode_a': ({}, *EXPLODE), 'explode_b': (dict(explode=1), *EXPLODE),
    'lift_a': ({}, *LIFT), 'lift_b': (dict(lift=1.75), *LIFT),
    'hood_a': ({}, *BAY), 'hood_b': (dict(hood=1), *BAY),
    'open': (dict(hood=1, doors=1, slides=1, hatch=1), (-4.4, 3.4, 2.0), (1.3, 0, .85), 34),
    'hero': ({}, (-4.6, -2.6, 1.35), (1.05, 0, .78), 42),
}
ease = lambda t: t * t * (3 - 2 * t)
mix = lambda a, b, t: tuple(p + (q - p) * t for p, q in zip(a, b))


def explode_clip(t):
    """Five seconds: hold, come apart while the camera drifts around, hold."""
    k = ease(min(1, max(0, (t - .12) / .68)))
    return dict(explode=k), mix((-4.9, -3.0, 1.7), (-5.0, -4.0, 2.75), ease(t)), mix((1.2, 0, .85), (1.4, 0, 1.75), k), 21


CLIPS = {'explode': (5, explode_clip)}

ap = argparse.ArgumentParser()
ap.add_argument('kind', choices=('stills', 'clip', 'blend'))
ap.add_argument('names', nargs='*')
ap.add_argument('--res', default=None)
ap.add_argument('--spp', type=int, default=None)
ap.add_argument('--fps', type=int, default=24)
ap.add_argument('--out', default=str(scene.ROOT / 'kling' / 'frames'))
a = ap.parse_args()
sc, ctrl, parts, room, lift = scene.build()
res = tuple(map(int, (a.res or ('640x360' if a.kind == 'clip' else '1920x1080')).split('x')))
scene.cycles(sc, res, a.spp or (16 if a.kind == 'clip' else 32))
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)


def shoot(path, controls, loc, tgt, lens):
    if path.exists():
        return
    t = time.time()
    scene.set_controls(ctrl, **{k: controls.get(k, 0) for k in ('explode', 'hood', 'hatch', 'doors', 'slides', 'lift')})
    old = sc.camera
    scene.camera(sc, loc, tgt, lens)
    if old:
        bpy.data.objects.remove(old)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print('done', path.name, round(time.time() - t, 1), 's', flush=True)


if a.kind == 'stills':
    for n in a.names or STILLS:
        shoot(out / f'{n}.png', *STILLS[n])
elif a.kind == 'clip':
    for n in a.names or CLIPS:
        secs, fn = CLIPS[n]
        N = secs * a.fps
        for i in range(N):
            shoot(out / f'{n}_{i:04d}.png', *fn(i / (N - 1)))
else:
    scene.camera(sc, *STILLS['hero'][1:])
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(a.names[0]).resolve()), compress=True)
