"""Cycles renders of the workshop scene.

  python render.py stills [names...] [--res 1920x1080] [--spp 32] [--out DIR]   matched first and last frames for a video model
  python render.py beauty [names...] [--res 1920x1080] [--spp 64] [--out DIR]   finished stills, staged with real tools and fasteners
  python render.py clip explode [--res 640x360] [--spp 16] [--fps 24]           a short animation, written as numbered PNG frames
  python render.py blend FILE.blend                                             save the rigged scene to open in Blender

Each pair (a = start, b = end) shares one camera, so a video model only has to fill in the motion between them.
"""
import argparse, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bpy
import film, materials, scene
from mathutils import Vector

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



# --- beauty stills. Each sets up a film stage, then names the frame to freeze and the camera. The film is scope, these are 16:9.
def hero(st):
    """The angle of the owner's own photo of the van, stopped down so the badge on the sliding door stays sharp."""
    film.shot_home(st)
    return 83, dict(at=(-3.42, -3.98, 1.14), to=(1.12, -.06, .74), focus=(.55, -.92, .72), lens=38, stop=13)


def bay(st):
    """From where the reference photo was taken: the camera in that photo was solved from the radiator, battery and windshield corners."""
    st.ctrl['hood'] = 1.
    st.bolts([i for i in film.PARTS if i in st.info and st.info[i]['origin'][0] < .45 and i != 'hood'])
    scene.photo(st.sc, key=340, rim=140, fill=50, work=24, work_at=(-1.7, .85, 2.0), work_to=(-.2, 0, .8), exposure=.42)
    return 0, dict(at=(-1.165, -.011, 1.488), to=(-.3318, .0258, .9391), focus=(-.33, .05, .85), lens=25.5, stop=8, roll=-2.05, shake=0)


def brake(st):
    film.shot_wheel(st)
    return 104, dict(at=(-.60, 1.40, .97), to=(-.075, .735, .815), focus=(-.10, .80, .83), lens=43, stop=5.6)


def crane(st):
    film.shot_crane(st)
    return 40, dict(at=(-2.35, 1.95, 1.30), to=(-.40, .06, 1.10), focus=(-.32, .35, 1.10), lens=35, stop=5.6)


def exploded(st):
    film.shot_home(st)
    return 0, dict(at=(-5.0, -3.75, 2.15), to=(1.35, 0, 1.50), focus=(-.2, -.6, 1.3), lens=22, stop=11)


BEAUTY = {'hero': hero, 'bay': bay, 'brake': brake, 'crane': crane, 'exploded': exploded}


def beauty(names, res, spp, out):
    for n in names or BEAUTY:
        p = out / f'still_{n}.png'
        if p.exists():
            continue
        film.SLACK.clear()
        st = film.Stage(res, spp, film=False)
        f, cam = BEAUTY[n](st)
        cam = {k: Vector(v) if isinstance(v, tuple) else v for k, v in cam.items()}
        st.camera(lambda _: cam)
        st.bake(f, f)
        film.slack_keys(f, f)
        st.shoot(f, p)


ap = argparse.ArgumentParser()
ap.add_argument('kind', choices=('stills', 'clip', 'blend', 'beauty'))
ap.add_argument('names', nargs='*')
ap.add_argument('--res', default=None)
ap.add_argument('--spp', type=int, default=None)
ap.add_argument('--fps', type=int, default=24)
ap.add_argument('--out', default=str(scene.ROOT / 'kling' / 'frames'))
a = ap.parse_args()
res = tuple(map(int, (a.res or ('640x360' if a.kind == 'clip' else '1920x1080')).split('x')))
out = Path(a.out)
out.mkdir(parents=True, exist_ok=True)
if a.kind == 'beauty':
    beauty(a.names, res, a.spp or 64, out)
    sys.exit()
sc, ctrl, parts, room, lift = scene.build()
materials.realistic()
scene.cycles(sc, res, a.spp or (16 if a.kind == 'clip' else 32))
scene.photo(sc, work=16)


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
