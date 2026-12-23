"""The review reel: every clip in Cycles at game speed, with motion blur, a tracking camera and a little fake snow.

    blender-python reel.py OUT_DIR frames [first shot] [last shot]     renders PNG frames, skipping those already there
    blender-python reel.py OUT_DIR movie                               joins them into reel.mp4 (needs ffmpeg)
    blender-python reel.py OUT_DIR list
"""
import math, os, random, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont

bpy.ops.wm.read_factory_settings(use_empty=True)
import stage
stage.PLAIN = True
from core import HERE

out, what = sys.argv[1], sys.argv[2]; frames = os.path.join(out, "frames"); os.makedirs(frames, exist_ok=True)
FPS = 24; W, H = 640, 360; RW, RH = 576, 324; SPP = int(os.environ.get("SPP", 3)); THREADS = int(os.environ.get("THREADS", 3))      # rendered a little smaller, joined at 640 x 360
M = stage.moves()
SPEED = dict(walk=3.3, run=5.6, sneak=1.7, push=2.7, skate=4.45, trot=3.2, gallop=7.0)

# (label, who, [(clip, seconds, playback speed)], camera yaw in degrees away from the character's nose, distance, options)
SHOTS = [
    ("idle", "kid", [("idle", 2.6, 1)], 32, 3.3, {}), ("idle_look", "kid", [("idle_look", 3.0, 1)], 20, 3.3, {}), ("idle_cold", "kid", [("idle_cold", 3.2, 1)], 38, 3.1, {}), ("idle_kick", "kid", [("idle_kick", 2.6, 1)], 60, 3.3, {}),
    ("walk", "kid", [("walk", 2.0, 1)], 62, 3.6, {}), ("run", "kid", [("run", 2.0, 1)], 62, 3.8, {}), ("sneak", "kid", [("sneak", 2.0, 1)], 58, 3.4, {}), ("duck, crouch", "kid", [("idle", .4, 1), ("duck", .25, 1), ("crouch", 2.35, 1)], 40, 3.3, {}),
    ("skate", "kid", [("skate", 2.4, 1)], 42, 3.9, {"ice": 1}), ("push", "kid", [("push", 1.9, 1)], 66, 4.0, {}), ("jump, land", "kid", [("idle", .3, 1), ("jump", .72, 1), ("land", .35, 1), ("jump", .72, .5), ("land", .35, .5)], 48, 4.0, {}),
    ("pack", "kid", [("pack", .5, 1), ("pack", .5, 1), ("pack", .5, .5)], 44, 3.7, {"up": -.10}), ("windup, aim, throw", "kid", [("windup", .75, 1), ("aim", .8, 1), ("throw", .5, 1), ("idle", .15, 1)], 52, 3.7, {}), ("throw (slow)", "kid", [("aim", .25, 1), ("throw", .5, .25)], -58, 3.6, {}),
    ("hit", "kid", [("idle", .35, 1), ("hit", .4, 1), ("idle", .3, 1), ("hit", .4, .4)], 40, 3.4, {}), ("plop", "kid", [("idle", .3, 1), ("plop", 1.15, 1), ("idle", .2, 1), ("plop", 1.15, .8)], 46, 3.5, {}), ("point", "kid", [("point", .85, 1), ("point", .85, 1)], 62, 3.5, {}),
    ("cheer", "kid", [("cheer", 1.7, 1)], 22, 3.9, {"up": .12}), ("laugh", "kid", [("laugh", 2.2, 1)], 35, 3.2, {}), ("wave", "kid", [("wave", 1.8, 1)], 14, 3.3, {}), ("sit", "kid", [("sit", 2.4, 1)], 42, 3.4, {}), ("hold, sip", "kid", [("hold", .4, 1), ("sip", 1.9, 1), ("hold", .3, 1)], 46, 3.1, {}),
    ("sled", "kid", [("sled", 1.8, 1)], 52, 4.1, {"speed": 5.0}), ("sled_whee", "kid", [("sled_whee", 2.0, 1)], 38, 4.2, {"speed": 11.0}), ("angel", "kid", [("angel", 2.2, 1)], 0, 3.6, {"top": 1}),
    ("dog idle", "dog", [("idle", 2.4, 1)], 40, 2.4, {}), ("dog trot", "dog", [("trot", 1.75, 1), ("trot", .5, .3)], 60, 2.4, {"spp": 6}), ("dog gallop", "dog", [("gallop", 1.7, 1), ("gallop", 3.4 / 7, .3)], 62, 2.6, {"spp": 6})      # whole strides, then two more slowed down
   , ("dog hop", "dog", [("hop", .43, 1), ("idle", .3, 1), ("hop", .43, .5)], 52, 2.7, {}), ("dog bark", "dog", [("bark", .36, 1), ("bark", .36, 1), ("idle", .2, 1), ("bark", .36, .5)], 48, 2.4, {}),
    ("dog sit", "dog", [("sit", 2.2, 1)], 34, 2.4, {}), ("dog beg", "dog", [("beg", 1.9, 1)], 36, 2.6, {}), ("dog petted", "dog", [("petted", 1.8, 1)], 40, 2.3, {}), ("dog dig", "dog", [("dig", 1.6, 1)], 46, 2.4, {}), ("dog shake", "dog", [("shake", .9, 1), ("shake", .9, .55)], 42, 2.4, {}),
]
CLOSED = {"plop": (.17, .92), "sip": (.42, 1.45), "laugh": (0, .62), "hit": (.02, .2), "angel": (0, 9)}


def length(parts): return sum(s / k for _, s, k in parts)


starts, n = [], 0
for sh in SHOTS: starts.append(n); n += round(length(sh[2]) * FPS)
TOTAL = n
if what == "list":
    for s, f in zip(SHOTS, starts): print(f, s[0])
    print(TOTAL, "frames", TOTAL / FPS, "s"); sys.exit()
if what == "movie":
    font = ImageFont.truetype(os.path.join(HERE, "..", "fonts", "Jersey15.ttf"), 26); ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "slow", "-movflags", "+faststart", os.path.join(out, "reel.mp4")], stdin=subprocess.PIPE)
    k = 0
    for i in range(TOTAL):
        while k + 1 < len(starts) and starts[k + 1] <= i: k += 1
        im = Image.open(os.path.join(frames, "%04d.png" % i)).convert("RGB").resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im)
        parts = SHOTS[k][2]; slow = len(parts) == 2 and parts[0][0] == parts[1][0] and parts[1][2] < .5 and (i - starts[k]) / FPS >= parts[0][1]
        d.text((17, H - 39), SHOTS[k][0] + (" (slow)" if slow else ""), fill=(255, 255, 255), font=font, stroke_width=3, stroke_fill=(52, 44, 74)); ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait(); print("reel.mp4", TOTAL / FPS, "s", os.path.getsize(os.path.join(out, "reel.mp4")) // 1000, "kB"); sys.exit()

# ------------------------------------------------------------------ the set
sc = stage.winter((RW, RH), SPP, THREADS, 2); sc.cycles.denoising_quality = "FAST"; sc.cycles.denoising_prefilter = "FAST"; sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.image_settings.compression = 5; sc.render.motion_blur_shutter = .30; sc.cycles.use_animated_seed = True
key = stage.light("SUN", "key", (-3, -4, 4.2), (0, 0, 0), 3.4, (1, .88, .74), angle=.12)
col = sc.collection; rng = random.Random(4)
snow = stage.ground(220); ice = stage.ground(220, ice=True, z=.004); ice.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .16
cube = bpy.data.meshes.new("cube"); cube.from_pydata([(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])


def boxes(name, parts, mat):
    v, f = [], []
    for (x, y, z), (a, b, c) in parts:
        o = len(v); v += [(x + i * a / 2, y + j * b / 2, z + k * c / 2) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; f += [tuple(o + q for q in t) for t in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat); return me


def obj(name, me, loc=(0, 0, 0), sc_=1.0):
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.scale = (sc_,) * 3; return o


def pine(seed):
    q = random.Random(seed); g, s = [], []
    for k in range(7):
        w = 1.25 - k * .165; z = .55 + k * .34
        for a in range(3): g.append(((q.uniform(-.06, .06), q.uniform(-.06, .06), z + a * .11), (w * (1 - a * .22),) * 2 + (.11,)))
        for a in range(5): s.append(((q.uniform(-.4, .4) * w, q.uniform(-.4, .4) * w, z + .10), (q.uniform(.14, .32), q.uniform(.14, .32), .07)))
    s.append(((0, 0, 3.0), (.2, .2, .2))); g.append(((0, 0, .28), (.18, .18, .56)))
    return boxes("pine", g, stage.material("needle", (.045, .115, .085), .9)), boxes("pinesnow", s, stage.material("snowcap", (.86, .90, .97), .8))


pines = [pine(i) for i in range(3)]; clump = boxes("clump", [((0, 0, .03), (.30, .22, .10)), ((.09, .05, .07), (.16, .14, .10)), ((-.10, -.02, .03), (.14, .16, .08))], stage.material("snowcap"))
scenery = {}


def scatter(me, at, k, rz):
    """everything that never moves ends up in one mesh per material, so a frame has little to synchronise"""
    v, f = scenery.setdefault(me.materials[0].name, ([], [])); o = len(v); c, s_ = math.cos(rz) * k, math.sin(rz) * k
    v += [(at[0] + p.co.x * c - p.co.y * s_, at[1] + p.co.x * s_ + p.co.y * c, at[2] + p.co.z * k) for p in me.vertices]; f += [tuple(o + i for i in p.vertices) for p in me.polygons]


RUN = 34.0            # shots that travel run along +Y in Blender (the game's -Z)
for i in range(120):
    side = -1 if i % 2 else 1; x = side * (rng.uniform(5.4, 13) if side > 0 else rng.uniform(3.6, 12)); y = rng.uniform(-14, RUN + 16); g, s = pines[i % 3]; k = rng.uniform(.8, 1.35); rz = rng.uniform(0, 6)
    for me in (g, s): scatter(me, (x, y, 0), k, rz)
for i in range(170):
    x = rng.choice([-1, 1]) * rng.uniform(.75, 4.5); scatter(clump, (x, rng.uniform(-10, RUN + 10), rng.uniform(-.05, 0)), rng.uniform(.4, 1.5), rng.uniform(0, 6))
for mat, (v, f) in scenery.items():
    me = bpy.data.meshes.new(mat); me.from_pydata(v, [], f); me.materials.append(bpy.data.materials[mat]); obj(mat, me)
kid, dog, sled = stage.Puppet("kid"), stage.Puppet("dog"), stage.Puppet("sled")
log = boxes("log", [((0, 0, .165), (.94, .33, .20)), ((0, 0, .165), (.95, .20, .33)), ((0, 0, .165), (.96, .28, .28))], stage.material("log", (.20, .10, .06), .9)); log = obj("log", log)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); big = bpy.context.object; big.data.materials.append(stage.material("snow")); big.modifiers.new("v", "REMESH"); big.modifiers["v"].mode = "BLOCKS"; big.modifiers["v"].octree_depth = 4; big.modifiers["v"].scale = .95
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.085); shot = bpy.context.object; shot.data.materials.append(stage.material("snowcap")); shot.modifiers.new("v", "REMESH"); shot.modifiers["v"].mode = "BLOCKS"; shot.modifiers["v"].octree_depth = 3
bits = [obj("bit", boxes("bit", [((0, 0, 0), (1, 1, 1))], stage.material("snowcap"))) for _ in range(34)]
rim = stage.light("AREA", "rim", (0, 0, 0), (0, 0, 0), 170, (1, .58, .28), size=1.4)
cam = obj("cam", bpy.data.cameras.new("cam")); sc.camera = cam; cam.data.lens = 41; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 1.6


def row_at(who, clip, t):
    """channel row at t (clip time, seconds; phase clips by distance), interpolated like the game does"""
    c = M[who]["clips"][clip]; D = c["data"]; n = len(D)
    u = t * SPEED[clip] / c["metres"] if c["mode"] == "phase" else (t / {"pack": .5, "windup": .75, "jump": .72, "hop": .43}[clip] if c["mode"] == "value" else t / c["len"])
    if c["loop"]: f = (u % 1.0) * n; i = int(f) % n; j = (i + 1) % n; f -= int(f)
    else: f = min(max(u, 0), 1) * (n - 1); i = min(int(f), n - 2); j = i + 1; f -= i
    return np.array(D[i]) * (1 - f) + np.array(D[j]) * f, u


def state(sh, t):
    """who does what at shot time t: a short cross-fade joins neighbouring clips"""
    label, who, parts, *_ = sh; t0 = 0.0
    for i, (clip, sec, k) in enumerate(parts):
        d = sec / k
        if t < t0 + d or i == len(parts) - 1:
            lt = (t - t0) * k; row, u = row_at(who, clip, lt); joined = i and (parts[i - 1][0], clip) in {("windup", "aim"), ("aim", "throw"), ("jump", "land"), ("duck", "crouch"), ("pack", "pack"), ("throw", "idle"), ("hold", "sip"), ("sip", "hold"), ("plop", "land"), ("trot", "trot"), ("gallop", "gallop")}
            if i and not joined and t - t0 < .09:
                p = parts[i - 1]; prev, _ = row_at(who, p[0], p[1]); f = (t - t0) / .09; f = f * f * (3 - 2 * f); row = prev * (1 - f) + row * f
            return clip, lt, u, row, i
        t0 += d


def events(sh):
    """moments that throw up snow: (time, playback speed, kind)"""
    ev, t0 = [], 0.0
    for clip, sec, k in sh[2]:
        for name, at, kind in (("land", 0, "ring"), ("hit", 0, "burst"), ("plop", .195, "ring"), ("pack", .13, "scoop"), ("throw", .28, "small")):
            if clip == name and at < sec: ev.append((t0 + at / k, k, kind))
        t0 += sec / k
    return ev


def dress(sh, k):
    label, who, parts, yaw, dist, op = sh; names = {p[0] for p in parts}; main = names - {"idle"} or {"idle"}
    for p in (kid, dog, sled):
        for id, o in p.o.items(): o.hide_render = not p.rest[id]["show"] or p is not (kid if who == "kid" else dog)
    onsled = bool(main & {"sled", "sled_whee"})
    if onsled:
        for o in sled.o.values(): o.hide_render = False
    log.hide_render = not ("sit" in main and who == "kid"); big.hide_render = "push" not in main; shot.hide_render = "throw" not in main; ice.hide_render = not op.get("ice"); snow.hide_render = bool(op.get("ice"))
    v = op.get("speed", SPEED.get(parts[0][0], 0.0)); y0 = 0.0 if v else 8.0 + (k * 3.7) % 12
    if v > 9: y0 = -4
    return main, onsled, v, y0


def pose(sh, k, info, t, f):
    """set and key everything at frame f for shot time t"""
    main, onsled, v, y0 = info; label, who, parts, yaw, dist, op = sh; clip, lt, u, row, _ = state(sh, t); pup = kid if who == "kid" else dog; C = {c: i for i, c in enumerate(pup.C)}
    if clip in ("trot", "gallop"): t = lt + (parts[0][1] if _ else 0)      # slowed: the ground and the thrown snow slow down too
    fwd = y0 + v * t; up = 0.0; kw = {}
    if clip == "jump": q = min(lt, .72); up = 4.68 * q - 6.5 * q * q
    if clip == "hop": q = min(lt, .43); up = 3.0 * q - 6.98 * q * q
    if onsled: up = .16
    if clip == "sit": up = .02
    if who == "kid":
        past, _ = (state(sh, max(0, t - .07))[3], 0); e = .045
        dy = (state(sh, max(0, t - .05))[3][C["y"]] - state(sh, max(0, t - .1))[3][C["y"]]) / .05; tw = (row[C["by"]] - past[C["by"]]) * 1.6; sway = (row[C["bz"]] - past[C["bz"]]) * 2.0
        kw["tail"] = (min(1.35, max(-.1, v * .20 - dy * .35 + (.35 if clip == "jump" and u > .5 else 0) + .05 * math.sin(t * 7))), math.sin(t * 5 + v) * .045 * (1 + v * .5) - tw - sway)
        a, b = CLOSED.get(clip, (9, 9)); shut = 1.0 if a <= lt % M["kid"]["clips"][clip]["len"] <= b else max(0.0, 1 - abs((t + k * .7) % 2.7 - 1.5) / .07); kw["shut"] = shut
        if clip in ("windup", "aim"): kw["ball"] = 1 + .25 * (min(u, 1) if clip == "windup" else 1)
        if clip == "pack": kw["ball"] = min(1.0, max(0, (u - .3) * 2.2)) if u < 1 else 1.0
        if main & {"hold", "sip"}: kw["mug"] = True
        kw["lying"] = clip == "angel"
        kid.show("cap", bool(main & {"hit", "plop"}) and any(n in ("hit", "plop") for n, _, _ in parts[:state(sh, t)[4] + 1]))
    else: kw["tongue"] = bool(main & {"gallop", "petted", "beg", "hop"}) or label == "dog trot"
    pup.place(0, up, -fwd, 0); pup.pose(row, **kw)
    if onsled: sled.place(0, row[C["sq"]] * -.05, -fwd, 0)
    moving = [pup.root, cam] + [o for o in pup.o.values()] + ([sled.root] if onsled else [])
    if "sit" in main and who == "kid": log.location = (0, y0, 0)
    if "push" in main:
        r = .40; big.scale = (r,) * 3; big.location = (0, fwd + .34 + r, r * .92); big.rotation_mode = "XYZ"; big.rotation_euler = (-v * t / r, .4, .3); moving.append(big)
    if "throw" in main:
        t0 = 0.0
        for c_, s_, k_ in parts:
            if c_ == "throw": break
            t0 += s_ / k_
        q = (t - t0) * k_; shot.scale = (1.2 if q > .004 else .001,) * 3; q = max(q, 0); shot.location = (.10 - .1 * min(q * 6, 1), y0 + .15 + 15 * q, 1.12 + 1.6 * q - 5 * q * q); moving.append(shot)
    for i, b in enumerate(bits):
        q = random.Random(i * 7 + k * 101); b.scale = (.0001,) * 3; b.location = (0, fwd - 1, -.3)
        if clip in ("dig",):
            life = .55; age = (t + i * life / len(bits)) % life; s = q.uniform(.02, .06); vx, vy, vz = q.uniform(-.9, .9), -q.uniform(1.2, 3.4), q.uniform(1.4, 3.0); b.location = (vx * age + q.uniform(-.1, .1), y0 + .22 + vy * age, .05 + vz * age - 4.5 * age * age); b.scale = (s * min(1, 4 * (1 - age / life)),) * 3
        elif clip in ("run", "gallop", "sled", "sled_whee", "push", "trot"):
            life = .5; n0 = math.floor(t / life + i / len(bits)); age = (t / life + i / len(bits) - n0) * life; born = t - age; q = random.Random(i * 7 + n0 * 131); s = q.uniform(.015, .05) * (1.5 if onsled else 1); sx = q.choice((-1, 1)) * (.27 if onsled else .11)
            b.location = (sx * (1 + 3 * age), y0 + v * born + v * age * .35 + (-.2 if not onsled else .5 * q.uniform(-1, 1)), .03 + q.uniform(.6, 1.7) * age - 4.0 * age * age); b.scale = (s * min(1, 3 * (1 - age / life)) * (1 if born > 0 else 0) + .0001,) * 3
        else:
            for t1, kk, kind in events(sh):
                age = (t - t1) * kk
                if 0 <= age < .7:
                    s = q.uniform(.02, .055); a = q.uniform(0, 6.28)
                    if kind == "burst": o = (0, y0 + .24, .66); vel = (q.uniform(-1.6, 1.6), q.uniform(.2, 2.0), q.uniform(-.4, 2.4))
                    elif kind == "scoop": o = (0, y0 + .42, .04); vel = (q.uniform(-.8, .8), q.uniform(-.2, 1.0), q.uniform(.5, 1.7))
                    else: o = (.16 * math.cos(a), y0 + .16 * math.sin(a) - (.12 if "plop" in main else 0), .03); m = q.uniform(.7, 1.9) * (.6 if kind == "small" else 1); vel = (m * math.cos(a), m * math.sin(a), q.uniform(.5, 1.6))
                    b.location = (o[0] + vel[0] * age, o[1] + vel[1] * age, max(0.0, o[2] + vel[2] * age - 4.6 * age * age)); b.scale = (s * min(1, 3.0 * (1 - age / .7)),) * 3
        b.rotation_euler = (i + t * 5, i * 2, t * 4); moving.append(b)
    a = math.radians(yaw + 3.0 * math.sin(t * .6 + k)); hgt = (.62 if who == "kid" else .36) + (.10 if onsled or label == "sit" else 0) + .06 + op.get("up", 0) + (.12 if "jump" in main else .06 if "hop" in main else 0); near = Vector((0, fwd, hgt + (up * .6 if clip in ("jump", "hop") else 0)))
    if op.get("top"): cam.location = (.35, y0 + 1.38, 3.15); stage.aim(cam, (0, y0 - .10, 0))
    else: cam.location = near + Vector((math.sin(a) * dist, math.cos(a) * dist, .42 + .04 * dist)); stage.aim(cam, near + Vector((0, 0, .02)))
    cam.data.dof.focus_distance = (cam.location - near).length if not op.get("top") else 3.2
    back = Vector((-math.sin(a - .75) * 2.3, -math.cos(a - .75) * 2.3, 1.5)) if not op.get("top") else Vector((-2, 1.5, 1.0)); rim.location = near + back; stage.aim(rim, near + Vector((0, 0, .15)))
    key.location = near + Vector((math.sin(a + .85) * 5, math.cos(a + .85) * 5, 4.4)); stage.aim(key, near)
    for o in moving + [rim]:
        o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        o.keyframe_insert("rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler", frame=f)
    return moving + [rim]


from mathutils import Vector

lo = int(sys.argv[3]) if len(sys.argv) > 3 else 0; hi = int(sys.argv[4]) if len(sys.argv) > 4 else len(SHOTS) - 1
stills = os.environ.get("STILLS")      # ".2,.6" = only the frames at 20% and 60% of each shot, for a quick look
if os.environ.get("NOBLUR"): sc.render.use_motion_blur = False
if os.environ.get("DN") == "0": sc.cycles.use_denoising = False
if os.environ.get("DN") == "F": sc.cycles.denoising_quality = "FAST"; sc.cycles.denoising_prefilter = "FAST"
if os.environ.get("DN") == "N": sc.cycles.denoising_quality = "FAST"; sc.cycles.denoising_input_passes = "RGB"; sc.cycles.denoising_prefilter = "NONE"
if os.environ.get("DB"): sc.cycles.diffuse_bounces = int(os.environ["DB"])
if os.environ.get("NODOF"): cam.data.dof.use_dof = False
if os.environ.get("NOPERSIST"): sc.render.use_persistent_data = False
tp = tr = 0.0; PART, PARTS = [int(q) for q in os.environ.get("PART", "0/1").split("/")]      # several processes can share the work: PART=0/3, 1/3, 2/3
for k in range(lo, hi + 1):
    sh = SHOTS[k]; info = dress(sh, k); sc.cycles.samples = max(SPP, sh[5].get("spp", 0)); n = round(length(sh[2]) * FPS); t0 = time.time(); done = 0
    for i in range(n):
        path = os.path.join(frames, "%04d.png" % (starts[k] + i))
        if stills and i not in [round(n * float(q)) for q in stills.split(',')]: continue
        if (starts[k] + i) % PARTS != PART or (os.path.exists(path) and not stills): continue
        obs = []; a_ = time.time()
        for f, dt in ((1, -1), (2, 0), (3, 1)): obs = pose(sh, k, info, max(0.0, (i + dt) / FPS), f)
        pose(sh, k, info, i / FPS, 2)       # leaves visibility as it is on this frame
        for o in obs:
            for fc in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        sc.frame_set(2); sc.render.filepath = path; tp += time.time() - a_; a_ = time.time(); bpy.ops.render.render(write_still=True); tr += time.time() - a_; done += 1
    print("shot %d %s: %d frames, %.2f s each (pose %.1f render %.1f)" % (k, sh[0], done, (time.time() - t0) / max(done, 1), tp, tr), flush=True)
