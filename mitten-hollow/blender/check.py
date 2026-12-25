"""Measures moves.json against the real meshes. Plain Python (numpy, scipy); no Blender needed.

    python3 check.py [clip ...]
"""
import gzip, json, os, sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(os.path.join(HERE, "..", "baked", "moves.json")))
RIG = json.load(gzip.open(os.path.join(HERE, "rig.json.gz")))
only = set(sys.argv[1:])
verts = {(w, n["id"]): np.array(n["q"]).reshape(-1, 3) / 1000 for w in ("kid", "dog", "cat", "uni") for n in RIG.get(w, []) if "q" in n}


def rot(x, y, z):
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])


def solid(ids, who="kid", V=.025):
    """voxel occupancy (filled) of some meshes, as a depth field in metres"""
    lo = np.array([-24, -4, -24]); g = np.zeros((48, 60, 48), bool)
    for i in ids:
        q = verts[(who, i)].reshape(-1, 4, 3)
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); ax = np.abs(n).argmax(1)
        for f, a in zip(q, ax):       # mark the shell on both sides of each face, then fill
            mn = np.round(f.min(0) / V).astype(int) - lo; mx = np.round(f.max(0) / V).astype(int) - lo
            mx[a] = mn[a] + 1; s = tuple(slice(mn[k], max(mx[k], mn[k] + 1)) for k in range(3)); g[s] = True
            mn[a] -= 1; mx[a] -= 1; s = tuple(slice(mn[k], max(mx[k], mn[k] + 1)) for k in range(3)); g[s] = True
    g = ndimage.binary_erosion(ndimage.binary_fill_holes(g))
    d = ndimage.distance_transform_edt(np.pad(g, 1))[1:-1, 1:-1, 1:-1] * V
    def depth(p):
        k = np.floor(p / V + 1e-6).astype(int) - lo; ok = ((k >= 0) & (k < g.shape)).all(1); out = np.zeros(len(p)); out[ok] = d[tuple(k[ok].T)]; return out
    return depth


COAT = solid(["body/1", "body/2"]); HEAD = solid(["head/8"])
LEG = {"kid": {"l": ("leg_l/14", (-.098, .34, 0), "ll", "lly", "llz"), "r": ("leg_r/20", (.098, .34, 0), "lr", "lry", "lrz")},
       "dog": {"fl": ("leg_fl/12", (-.09, .27, -.13), "fl", "fly", None), "fr": ("leg_fr/14", (.09, .27, -.13), "fr", "fry", None),
               "bl": ("leg_bl/16", (-.09, .27, .17), "bl", "bly", None), "br": ("leg_br/18", (.09, .27, .17), "br", "bry", None)},
       "cat": {"fl": ("leg_fl/21", (-.058, .20, -.12), "fl", "fly", None), "fr": ("leg_fr/23", (.058, .20, -.12), "fr", "fry", None),
               "bl": ("leg_bl/25", (-.062, .20, .13), "bl", "bly", None), "br": ("leg_br/27", (.062, .20, .13), "br", "bry", None)}}
LEG["uni"] = {k: ([n["id"] for n in RIG["uni"] if n["parent"] == "leg_" + k and "q" in n][0], (x, .44, z), k, k + "y", None) for k, x, z in (("fl", -.105, -.235), ("fr", .105, -.235), ("bl", -.105, .255), ("br", .105, .255))}
ANG = set("nx ny nz bx by bz hx hy hz al aly alz ar ary arz ll llz lr lrz fl fr bl br tx tz el er".split())


def feet(who, rows, C):
    """per leg: world positions of every boot vertex, (frames, verts, 3)"""
    out = {}
    for leg, (mid, piv, a, y, z) in LEG[who].items():
        v = verts[(who, mid)]; v = np.unique(v[v[:, 1] < {"cat": -.13, "uni": -.33}.get(who, -.19)], axis=0); w = []
        for r in rows:
            g = lambda c: r[C[c]] if c and c in C else 0.0
            A = rot(g("bx"), g("by"), g("bz")) @ np.diag([1 - g("sq") / 2, 1 + g("sq"), 1 - g("sq") / 2])
            w.append(np.array([g("x"), g("y"), g("z")]) + (np.array(piv) + [0, g(y), 0] + v @ rot(g(a), 0, g(z)).T) @ A.T)
        out[leg] = np.array(w)
    return out


TWIN = {"kid": [("ll", "lr"), ("lly", "lry"), ("llz", "lrz"), ("al", "ar"), ("alz", "arz")], "dog": [("fl", "fr"), ("fly", "fry"), ("bl", "br"), ("bly", "bry")]}
TWIN["cat"] = TWIN["uni"] = TWIN["dog"]
FRAMES = {"idle": "all", "hold": "all", "crouch": "all", "laugh": "", "walk": "gait", "sneak": "gait", "push": "gait", "run": "gait", "skate": "", "amble": "gait", "trot": "gait", "gallop": "gait", "back": ""}
bad = 0
for who in ("kid", "dog", "cat", "uni"):
    ch = M[who]["channels"]; C = {c: i for i, c in enumerate(ch)}
    for name, c in M[who]["clips"].items():
        if only and name not in only: continue
        D = np.array(c["data"]); n = len(D); msg = []
        assert D.shape == (c["n"], len(ch)) and np.isfinite(D).all(), name
        dt = (c["len"] if c["mode"] == "time" else {"walk": 1.3 / 3.3, "run": 2.1 / 5.6, "sneak": .9 / 1.7, "push": 1.1 / 2.7, "skate": 1.0, "side_l": .80 / 2.4, "side_r": .80 / 2.4, "back": .86 / 2.4, "pack": .5, "windup": .75, "jump": .72, "trot": .8 / 3.2, "gallop": 1.7 / 7, "hop": .43, "leap": .5, "ride": 1.25 / 3.6, "ride_low": 2.7 / 9}[name]) / (n if c["loop"] else n - 1)
        # seams
        ext = np.vstack([D[-3:], D, D[:3]]) if c["loop"] else D
        acc = ext[2:] - 2 * ext[1:-1] + ext[:-2]
        if c["loop"]:
            seam = np.abs(acc[1:4]).max(0); body = np.abs(acc[4:-4]).max(0)
            if c["mode"] == "phase":      # a step at 0 is judged against the other side's step at 0.5
                for a, b in TWIN[who]: body[C[a]] = body[C[b]] = max(body[C[a]], body[C[b]])
            k = (seam - body * 1.15 - .004).argmax()
            if seam[k] > body[k] * 1.15 + .004 and not name.startswith("side_"): msg.append("SEAM %s %.3f vs %.3f" % (ch[k], seam[k], body[k])); bad += 1
        pop = np.abs(acc).max(0); k = np.argsort(-pop)[:2]; j = [int(np.abs(acc[:, q]).argmax()) for q in k]
        # boots
        F = feet(who, D, C); low = {l: w[:, :, 1].min(1) for l, w in F.items()}; sink = min(v.min() for v in low.values())
        if name in ("sled", "sled_whee", "ride", "ride_low", "angel", "jump", "hop", "leap") or (who, name) in (("kid", "sit"), ("kid", "lap"), ("kid", "lap_r")): txt = ""      # nothing stands on the snow here
        else:
            txt = "low %+.3f" % sink
            if sink < -.0205: msg.append("SINK %.3f" % sink); bad += 1
            top = np.max([v for v in low.values()], 0) if FRAMES.get(name) == "all" else np.min([v for v in low.values()], 0)
            if FRAMES.get(name) == "all" or name in ("walk", "sneak", "push"):
                txt += " float %+.3f" % top.max()
                if top.max() > .02: msg.append("FLOAT %.3f" % top.max()); bad += 1
        if FRAMES.get(name) == "gait":
            m = c["metres"] / n; txt += " |"
            for l, w in F.items():
                on = low[l] < .003; start = [i for i in range(n) if on[i] and not on[i - 1]]; slip = []
                for i in range(n):
                    q = (i + 1) % n
                    if on[i] and on[q]:
                        near = w[i, :, 1] < low[l][i] + .004; slip.append((w[q, near, 2] - w[i, near, 2]).mean() - m)
                txt += " %s lands %s stays %d%% slides %.0f mm;" % (l, ",".join("%.2f" % (i / n) for i in start), 100 * on.mean(), 1000 * abs(np.sum(slip)))
            if who == "kid": txt += " airborne %d%%" % (100 * np.mean([all(low[l][i] >= .003 for l in low) for i in range(n)]))
        big = max(np.abs(D[:, C[l]]).max() for l in (('ll', 'lr') if who == 'kid' else ('fl', 'fr', 'bl', 'br')))
        if big > (1.65 if name != 'groom' else 2.4): msg.append('LEG ANGLE %.2f' % big); bad += 1
        # mittens against coat and face
        if who == "kid":
            dc = dh = 0; at = [0, 0]; rng = (9, -9)
            for i, r in enumerate(D):
                g = lambda q: r[C[q]]
                for mid, px, a, ay, az, st in (("arm_l/12", -.185, "al", "aly", "alz", "als"), ("arm_r/16", .185, "ar", "ary", "arz", "ars")):
                    v = verts[("kid", mid)]; v = np.unique(v[v[:, 1] < -.27], axis=0) * [1, 1 + g(st), 1]
                    p = v @ rot(g(a), g(ay), g(az)).T + [px, .69, 0]
                    d = COAT(p).max()
                    if d > dc: dc, at[0] = d, i / (n - 1)
                    d = HEAD((p - [0, .99 + g("hyo"), 0]) @ rot(g("hx"), g("hy"), g("hz"))).max()
                    if d > dh: dh, at[1] = d, i / (n - 1)
            txt += " | mitten in coat %.3f @%.2f, in head %.3f @%.2f" % (dc, at[0], dh, at[1])
            L = np.abs(D[:, [C["lly"], C["lry"]]]).max(); txt += " | lift<=%.3f" % L
        print("%s %-10s %-5s n=%-3d pop %s %s %s" % ("!!" if msg else "ok", name, c["mode"], n, " ".join("%s %.2f@%.2f" % (ch[q], pop[q], (jj + 1 - (3 if c["loop"] else 0)) / n) for q, jj in zip(k, j)), txt, " ".join(msg)))
K = M["kid"]["clips"]; ch = M["kid"]["channels"]
print("\nposes that must meet (largest gap, channel):")
for a, i, b, j in [("idle_cold", 0, "idle", 0), ("idle_cold", -1, "idle", 0), ("idle_look", 0, "idle", 0), ("idle_look", -1, "idle", 0), ("idle_kick", 0, "idle", 0), ("idle_kick", -1, "idle", 0), ("duck", 0, "idle", 0), ("duck", -1, "crouch", 0),
                   ("windup", -1, "aim", 0), ("windup", -1, "throw", 0), ("throw", -1, "idle", 0), ("jump", -1, "land", 0), ("land", -1, "idle", 0), ("hit", -1, "idle", 0), ("plop", -1, "idle", 0), ("plop_b", -1, "idle", 0), ("plop_l", -1, "idle", 0), ("plop_r", -1, "idle", 0), ("hit_b", -1, "idle", 0), ("hit_l", -1, "idle", 0), ("hit_r", -1, "idle", 0), ("sip", 0, "hold", 0), ("sip", -1, "hold", 0), ("pack", 0, "pack", -1), ("point", 0, "idle", 0), ("point", -1, "idle", 0), ("reach", 0, "idle", 0), ("reach", -1, "idle", 0), ("reach_up", 0, "idle", 0), ("reach_up", -1, "idle", 0)]:
    d = np.abs(np.array(K[a]["data"][i]) - np.array(K[b]["data"][j])); k = d.argmax()
    print("  %-9s[%2d] -> %-6s[%2d]  %.3f %s" % (a, i, b, j, d[k], ch[k]))
print("problems:", bad, " file: %.0f kB" % (os.path.getsize(os.path.join(HERE, "..", "baked", "moves.json")) / 1e3))
