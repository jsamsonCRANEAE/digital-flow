"""Shared pieces: the rig in numbers, the key-frame notation, Blender F-curves, the foot solver and the clip sampler.

Authoring happens on *control* channels. Most are the game's own channels. Legs can be driven three ways per clip:
  free : ll/lly/llz are keyed directly
  fk   : ll/llz are keyed, plus "lc" = height of the sole above the snow; the hip lift lly is solved from it
  over : free, but lifted out of the snow where it would sink in
  pin  : the boot is planted at (lpx, lpz) on the ground at height lc; ll, llz and lly are all solved
That keeps boots on the snow whatever the body does, and the game still only needs plain per-channel curves.
"""
import gzip, json, math, os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60
KID = "y x z bx by bz sq hx hy hz hyo al aly alz als ar ary arz ars ll lly llz lr lry lrz".split()
DOG = "y bx by bz sq hx hy hz hyo fl fly fr fry bl bly br bry tx tz el er".split()
CAT = DOG + ["tc", "ts", "bk"]
UNI = DOG + ["nx", "ny", "nz", "bk"]
CH = {"kid": KID, "dog": DOG, "cat": CAT, "uni": UNI}

# leg name -> (swing, lift, spread or None, control prefix, pivot)
LEGS = {
    "kid": {"l": ("ll", "lly", "llz", (-0.098, 0.34, 0.0)), "r": ("lr", "lry", "lrz", (0.098, 0.34, 0.0))},
    "dog": {"fl": ("fl", "fly", None, (-0.09, 0.27, -0.13)), "fr": ("fr", "fry", None, (0.09, 0.27, -0.13)),
            "bl": ("bl", "bly", None, (-0.09, 0.27, 0.17)), "br": ("br", "bry", None, (0.09, 0.27, 0.17))},
    "cat": {"fl": ("fl", "fly", None, (-0.058, 0.20, -0.12)), "fr": ("fr", "fry", None, (0.058, 0.20, -0.12)),
            "bl": ("bl", "bly", None, (-0.062, 0.20, 0.13)), "br": ("br", "bry", None, (0.062, 0.20, 0.13))},
    "uni": {"fl": ("fl", "fly", None, (-0.105, 0.44, -0.235)), "fr": ("fr", "fry", None, (0.105, 0.44, -0.235)),
            "bl": ("bl", "bly", None, (-0.105, 0.44, 0.255)), "br": ("br", "bry", None, (0.105, 0.44, 0.255))},
}
# a boot and a paw as rockers: the few points that can touch the ground
SOLE = {
    "kid": np.array([[-.07, -.35, .10], [.07, -.35, .10], [-.07, -.35, -.115], [.07, -.35, -.115], [-.06, -.325, -.15], [.06, -.325, -.15], [-.1, -.35, 0], [.1, -.35, 0], [0, -.325, .1], [0, -.17, .1], [0, -.25, -.15]]),
    "dog": np.array([[-.05, -.275, .05], [.05, -.275, .05], [-.05, -.275, -.075], [.05, -.275, -.075], [0, -.2, .05], [0, -.2, -.075]]),
    "cat": np.array([[-.04, -.20, .04], [.04, -.20, .04], [-.04, -.20, -.06], [.04, -.20, -.06], [0, -.14, .04], [0, -.14, -.06]]),
    "uni": np.array([[-.062, -.452, .070], [.062, -.452, .070], [-.062, -.452, -.075], [.062, -.452, -.075], [0, -.36, .070], [0, -.36, -.075]]),
}
SOLE_MID = {"kid": np.array([0, -.35, -.01]), "dog": np.array([0, -.275, -.012]), "cat": np.array([0, -.20, -.01]), "uni": np.array([0, -.45, -.002])}
REST = -0.008          # a boot presses this far into the snow when it carries weight
TAU = 0.003            # softness of the heel-to-toe roll


def load_rig():
    with gzip.open(os.path.join(HERE, "rig.json.gz")) as f:
        return json.load(f)


# ------------------------------------------------------------------ maths (Godot axes, R = Ry Rx Rz)
def rot(x, y, z):
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return ry @ rx @ rz


def body_xf(row):
    """row: dict of channel values -> (3x3 basis with squash, position)"""
    sq = row["sq"]
    return rot(row["bx"], row["by"], row["bz"]) @ np.diag([1 - sq / 2, 1 + sq, 1 - sq / 2]), np.array([row.get("x", 0.0), row["y"], row.get("z", 0.0)])


def _soft_low(ys):
    m = ys.min()
    return m - TAU * math.log(np.exp(-(ys - m) / TAU).sum())


def solve_lift(who, A, p, pivot, lx, lz, clear):
    base = (p[1] + (A @ (np.array(pivot)[:, None] + rot(lx, 0, lz) @ SOLE[who].T))[1])
    return (clear + REST - _soft_low(base) - 0.004) / A[1, 1]


def solve_pin(who, A, p, pivot, sx, sz, clear, lx, lz, spread):
    piv = np.array(pivot)

    def err(lx, lz):
        ly = solve_lift(who, A, p, pivot, lx, lz, clear)
        q = p + A @ (piv + np.array([0, ly, 0]) + rot(lx, 0, lz) @ SOLE_MID[who])
        return np.array([q[2] - sz, q[0] - sx]), ly
    for _ in range(14):
        e, ly = err(lx, lz)
        if abs(e).max() < 1e-6:
            break
        h = 1e-4
        J = np.stack([(err(lx + h, lz)[0] - e) / h, (err(lx, lz + h)[0] - e) / h], 1)
        if not spread:
            step = np.array([-e[0] / J[0, 0], 0])
        else:
            step = -np.linalg.solve(J + np.eye(2) * 1e-9, e)
        step = np.clip(step, -0.25, 0.25)
        lx += step[0]; lz += step[1]
    return lx, lz, err(lx, lz)[1]


# ------------------------------------------------------------------ keys -> Blender F-curves
HANDLE = {"c": ("AUTO_CLAMPED", "AUTO_CLAMPED"), "a": ("AUTO", "AUTO"), "v": ("VECTOR", "VECTOR"),
          "in": ("VECTOR", "AUTO_CLAMPED"),    # arrives at full speed, leaves softly (a contact, an impact)
          "out": ("AUTO_CLAMPED", "VECTOR")}   # eases in, leaves at full speed (a snap)


def parse(seq):
    """[t, v, t, v, 'flag', ...] -> [(t, v, flag)]"""
    out, i = [], 0
    while i < len(seq):
        t, v = seq[i], seq[i + 1]; i += 2; f = None
        if i < len(seq) and isinstance(seq[i], str):
            f = seq[i]; i += 1
        out.append((float(t), float(v), f))
    return sorted(out, key=lambda k: k[0])


_holder = None


def holder():
    global _holder
    try:
        _holder.name
    except Exception:
        _holder = bpy.data.objects.new("control", None)
    return _holder


def make_action(name, keys, length, loop, default="c"):
    """One Blender action per clip, one F-curve per control channel; loops get a Cycles modifier."""
    ob = holder()
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)      # a clip that is keyed again, to join its neighbour, replaces its first version
    act = bpy.data.actions.new(name); act.use_fake_user = True
    ob.animation_data_create(); ob.animation_data.action = act
    curves = {}
    for ch, seq in keys.items():
        ks = parse(seq)
        if loop:
            ks = [k for k in ks if ks[0][0] <= k[0] < ks[0][0] + length - 1e-6]
            ks.append((ks[0][0] + length, ks[0][1], ks[0][2]))
        ob[ch] = 0.0
        fc = act.fcurve_ensure_for_datablock(ob, '["%s"]' % ch)
        fc.keyframe_points.add(len(ks))
        for kp, (t, v, f) in zip(fc.keyframe_points, ks):
            kp.co = (t * FPS, v); kp.interpolation = "BEZIER"
            kp.handle_left_type, kp.handle_right_type = HANDLE[f or default]
        if loop:
            fc.modifiers.new("CYCLES")
        fc.update(); fc.update()
        curves[ch] = fc
    return curves


class Clip:
    def __init__(self, who, name, mode, length, keys, loop=False, n=None, metres=None, legs="pin", base=None, default="c", show=None, note=""):
        self.who, self.name, self.mode, self.length, self.loop, self.metres, self.show, self.note = who, name, mode, length, loop, metres, show or {}, note
        self.keys = dict(keys); self.base = base or {}
        self.n = n or (round(length * FPS) if loop else round(length * FPS) + 1)
        self.legs = legs if isinstance(legs, dict) else {k: legs for k in LEGS[who]}
        self.default = default

    def times(self):
        return [self.length * i / self.n for i in range(self.n)] if self.loop else [self.length * i / (self.n - 1) for i in range(self.n)]

    def sample(self):
        curves = make_action(self.who + "_" + self.name, self.keys, self.length, self.loop, self.default)
        rows, last = [], {}
        for t in self.times():
            get = lambda ch, d=0.0: curves[ch].evaluate(t * FPS) if ch in curves else self.base.get(ch, d)
            row = {c: get(c) for c in CH[self.who]}
            A, p = body_xf(row)
            for leg, (cx, cy, cz, piv) in LEGS[self.who].items():
                mode = self.legs[leg]
                if leg + "w" in curves and mode != "pin":     # "w" = leg angle against the world, so leaning never disturbs the step
                    row[cx] = get(leg + "w") - row["bx"]
                if mode == "free":
                    continue
                if mode == "over":       # free, but never under the snow (while the body is upright enough for a lift to help)
                    if A[1, 1] > .35: row[cy] = max(row[cy], solve_lift(self.who, A, p, piv, row[cx], row[cz] if cz else 0.0, 0.0))
                    continue
                if mode == "fk":
                    row[cy] = solve_lift(self.who, A, p, piv, row[cx], row[cz] if cz else 0.0, get(leg + "c"))
                else:
                    lx, lz = last.get(leg, (-row["bx"], 0.0))
                    lx, lz, ly = solve_pin(self.who, A, p, piv, get(leg + "px", piv[0]), get(leg + "pz", piv[2] if self.who != "kid" else 0.0), get(leg + "c"), lx, lz, cz is not None)
                    row[cx] = lx; row[cy] = ly; last[leg] = (lx, lz)
                    if cz: row[cz] = lz
            rows.append([round(float(row[c]), 4) + 0.0 for c in CH[self.who]])
        self.rows = rows
        return rows

    def as_json(self):
        d = {"mode": self.mode, "loop": self.loop, "len": self.length}
        if self.metres: d["metres"] = self.metres
        d["n"] = len(self.rows); d["data"] = self.rows
        return d


def shift(seq, dt, length=1.0, gain=1.0, add=0.0):
    """The same keys later in a loop, scaled and offset: how the right side is made from the left, or a follower from its leader."""
    out = []
    for t, v, f in parse(seq):
        out += [round((t + dt) % length, 5), v * gain + add] + ([f] if f else [])
    ks = parse(out)
    return [x for k in ks for x in (k if k[2] else k[:2])]
