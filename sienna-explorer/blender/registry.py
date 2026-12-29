"""Every physical part is registered once here; Blender, Cycles and the browser all read the same record."""
import sys
from geo import *

PARTS = {}


def P(pid, name, system, geo, src='est', ex=(0, 0, 0), fn='', note='', pivot=None, hinge=None, en=None, share=None, tag=None, seats=None, true=None):
    """geo: list of (solid, material). src: pub (published) | pho (traced from the photo) | der (derived) | est (estimated) | meas (set from data/measurements.json). ex: exploded offset (m) for the whole-van story.
    en: offset for the engine-only story. hinge: which moving assembly carries the part (hood, hatch, doors).
    seats: where the removable bolts sit, {group number in the part's service.py line: [(x, y, z), ...]}, each point on the face the bolt head presses on.
    Without it service.py looks for flat spots by itself.
    true: {number of the piece in geo: its distance field}, for pieces whose surface directions are to be taken from the formula they were drawn with."""
    assert pid not in PARTS, pid
    if not isinstance(geo, list):
        geo = [geo]
    f_ = sys._getframe(1)
    while f_.f_globals['__name__'] == 'registry':
        f_ = f_.f_back
    PARTS[pid] = dict(id=pid, mod=f_.f_globals['__name__'], name=name, system=system, geo=geo, src=src, ex=[float(c) for c in ex], fn=fn, note=note,
                      pivot=pivot, hinge=hinge, en=None if en is None else [float(c) for c in en], share=share, tag=tag, seats={int(k): [tuple(map(float, q)) for q in v] for k, v in (seats or {}).items()}, true=true)


def LR(pid, name, system, geo, ex=(0, 0, 0), hinge=None, pivot=None, en=None, seats=None, **k):
    """Register a right-hand part and its mirrored left-hand twin."""
    ex = np.array(ex, float)
    on = lambda s: hinge if hinge in (None, 'hatch', 'hood') else hinge + s              # there is a right and a left door, but one hatch
    P(pid + '_r', name + ', right', system, geo, ex=ex, hinge=on('_r'), pivot=pivot, en=en, seats=seats, **k)
    fl = [1, -1, 1]
    P(pid + '_l', name + ', left', system, [(mirror(m), t) for m, t in geo], ex=ex * fl, hinge=on('_l'),
      pivot=pivot and [pivot[0], -pivot[1], pivot[2]], en=en and list(np.array(en) * fl), seats=seats and {g: [(x, -y, z) for x, y, z in v] for g, v in seats.items()}, **k)
