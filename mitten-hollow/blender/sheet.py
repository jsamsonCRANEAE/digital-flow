"""Contact sheets: one Cycles render per clip and view, a row of puppets frozen at even steps through the clip.

    blender-python sheet.py OUT_DIR [clip ...]        kid clips by name, dog and cat clips as dog/name, cat/name
    blender-python sheet.py OUT_DIR walk+throw        legs of one clip under the rest of another, as the game mixes them
    blender-python sheet.py OUT_DIR all               one row per clip, joined into sheet_all.png
    COUNT=10 VIEWS=side,front W=1700 H=240 can be set in the environment
"""
import json, math, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from PIL import Image, ImageDraw, ImageFont

bpy.ops.wm.read_factory_settings(use_empty=True)
import stage
from core import HERE

out = sys.argv[1]; want = sys.argv[2:]; os.makedirs(out, exist_ok=True)
N = int(os.environ.get("COUNT", 10)); VIEWS = os.environ.get("VIEWS", "side,front").split(","); W, H = int(os.environ.get("W", 1500)), int(os.environ.get("H", 210)); SPP = int(os.environ.get("SPP", 8))
SEATS = {"sit": ("log", .02), "lap": ("log", .02), "lap_r": ("log", .02), "sled": ("sled", .16), "sled_whee": ("sled", .16)}
M = stage.moves(); sc = stage.winter((W, H), SPP, int(os.environ.get("THREADS", 2)))
stage.light("SUN", "key", (-3, -4, 5), (0, 0, 0), 3.2, (1, .90, .78), angle=.18); stage.light("SUN", "rim", (4, 6, 2.2), (0, 0, 0), 2.2, (1, .62, .34), angle=.1)
stage.ground()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
kids = [stage.Puppet("kid", "#%d" % i) for i in range(N)]; dogs = [stage.Puppet("dog", "d%d" % i) for i in range(N)]; cats = [stage.Puppet("cat", "c%d" % i) for i in range(N)]
sleds = [stage.Puppet("sled", "s%d" % i) for i in range(N)]
logs = []
for i in range(N):
    bpy.ops.mesh.primitive_cylinder_add(radius=.16, depth=.8, rotation=(0, math.pi / 2, 0)); o = bpy.context.object; o.data.materials.append(stage.material("log", (.20, .10, .06), .9)); logs.append(o)
FONT = os.path.join(HERE, "..", "fonts", "Jersey15.ttf"); font = ImageFont.truetype(FONT, 22)


def strip(name):
    who, nm = name.split("/") if "/" in name else ("kid", name)
    c = M[who]["clips"][nm]; D = c["data"]; n = len(D); idx = [round(i * n / N) % n for i in range(N)] if c["loop"] else [round(i * (n - 1) / (N - 1)) for i in range(N)]
    if nm in ("throw",): idx = [0, 1, 2, 3, 5, 8, 11, 15, 20, 30][:N] if N == 10 else idx
    pup = {"kid": kids, "dog": dogs, "cat": cats}[who]
    for o in kids + dogs + cats + sleds:
        for x in o.o.values(): x.hide_render = True
    for o in logs: o.hide_render = True
    tiles = []
    for view in VIEWS:
        scale = {"kid": 1.16, "dog": .86, "cat": .80}[who] * (1.3 if nm in ("jump", "hop", "cheer") else 1); tall = scale * N * H / W; hgt = tall * .5 - .13
        cam.data.ortho_scale = scale * N; el = math.radians(9 if nm != "angel" else 60)
        cam.location = (0, -12 * math.cos(el), hgt * (1 if nm != "angel" else 0) + 12 * math.sin(el)); stage.aim(cam, (0, 0, hgt if nm != "angel" else 0))
        yaw = {"side": -math.pi / 2, "front": -math.radians(142), "back": -math.radians(35)}[view]
        for i, k in enumerate(idx):
            p = pup[i]; x = (i - (N - 1) / 2) * scale
            for id, x_ in p.o.items(): x_.hide_render = not p.rest[id]["show"]
            t = k / n if c["loop"] else k / (n - 1); up = 0.0; kw = {}
            if who == "kid":
                if nm.replace(" raw", "").split("+")[-1] in ("windup", "aim"): kw["ball"] = 1.15
                if nm == "pack": kw["ball"] = min(1, max(0, (t - .24) * 2.2))
                if nm in ("sip", "hold"): kw["mug"] = True
                if nm == "angel": kw["lying"] = True
                if nm == "jump": T = t * .72; up = 4.7 * T - 6.5 * T * T; up *= .45
                if nm in SEATS:
                    up = SEATS[nm][1]
                    if SEATS[nm][0] == "log": logs[i].hide_render = False; logs[i].location = (x, 0, .165); logs[i].rotation_euler = (0, math.pi / 2, yaw)
                    else:
                        for id, q in sleds[i].o.items(): q.hide_render = False
                        sleds[i].place(x, 0, 0, yaw)
                    if nm in ("lap", "lap_r"):
                        for id, q in cats[i].o.items(): q.hide_render = not cats[i].rest[id]["show"]
                        nap = M["cat"]["clips"]["nap"]; s = 1 if nm == "lap" else -1; sign = [-1.0 if s > 0 and q in ("by", "bz", "hy", "hz", "tz", "ts") else 1.0 for q in M["cat"]["channels"]]; dx, dz = .03 * s, -.27; cats[i].place(x + dx * math.cos(yaw) + dz * math.sin(yaw), .44, -dx * math.sin(yaw) + dz * math.cos(yaw), yaw + s * math.pi / 2); cats[i].pose([a * b for a, b in zip(nap["data"][int(t * len(nap["data"])) % len(nap["data"])], sign)])
            else:
                if who == "dog": kw["tongue"] = nm in ("gallop", "petted", "beg", "hop")
                if nm == "hop": T = t * .43; up = 3 * T - 7 * T * T
                if nm == "leap": up = 1.1 * t * (1 - t)
            p.place(x, up, 0, yaw); p.pose(D[k], **kw)
        path = os.path.join(out, "_%s_%s.png" % (nm, view)); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        im = Image.open(path).convert("RGB"); os.remove(path); d = ImageDraw.Draw(im)
        for i, k in enumerate(idx):
            t = k / n if c["loop"] else k / (n - 1); s = "%.2f" % (t * (c["len"] if c["mode"] == "time" else 1)); d.text((W * (i + .5) / N - 12, H - 24), s, fill=(60, 70, 110), font=font)
        d.text((8, 4), name + "  (" + c["mode"] + ")", fill=(40, 40, 80), font=font); tiles.append(im)
    im = Image.new("RGB", (W, H * len(tiles)))
    for i, t in enumerate(tiles): im.paste(t, (0, i * H))
    im.save(os.path.join(out, name.replace("/", "_") + ".png"))


def layered(low, top, fix=True, secs=None):
    """the game's mix while moving: legs from one clip, everything else from another. With fix, the legs are corrected for the
    difference in body lean and height, which keeps the boots on the snow."""
    a, b = M["kid"]["clips"][low], M["kid"]["clips"][top]; C = {c: i for i, c in enumerate(M["kid"]["channels"])}; rows = []
    speed = {"walk": 3.3, "run": 5.6, "sneak": 1.7, "push": 2.7}[low]; T = b["len"] if b["mode"] == "time" else {"pack": .5, "windup": .75, "jump": .72}[top]
    if b["loop"]: T = max(T, a["metres"] / speed)
    for i in range(40):
        t = T * i / 40; r = list(b["data"][min(int(t / T * b["n"]), b["n"] - 1)]); w = a["data"][int(t * speed / a["metres"] * a["n"]) % a["n"]]
        for c in ("ll", "lly", "llz", "lr", "lry", "lrz"): r[C[c]] = w[C[c]]
        if fix:
            for l in ("ll", "lr"): r[C[l]] += w[C["bx"]] - r[C["bx"]]; r[C[l + "y"]] += (w[C["y"]] - r[C["y"]]) / (1 + r[C["sq"]])
        rows.append(r)
    M["kid"]["clips"]["%s+%s%s" % (low, top, "" if fix else " raw")] = {"mode": "time", "loop": False, "len": T, "n": 40, "data": rows}


for nm in want:
    if "+" in nm: layered(*nm.replace(" raw", "").split("+"), fix="raw" not in nm)
if want == ["all"]:
    want = []; SIDE = {"walk", "run", "sneak", "push", "jump", "pack", "throw", "windup", "duck", "land", "dog/trot", "dog/gallop", "dog/hop", "dog/dig", "dog/bark", "cat/walk", "cat/trot", "cat/run", "cat/stretch", "cat/leap", "cat/stalk"}; ALL = True
else: ALL = False
names = want or list(M["kid"]["clips"]) + ["dog/" + k for k in M["dog"]["clips"]] + ["cat/" + k for k in M["cat"]["clips"]]
for nm in names:
    if ALL: VIEWS = ["side" if nm in SIDE else "front"]
    t = time.time(); strip(nm); print(nm, "%.1f s" % (time.time() - t), flush=True)
if ALL:
    rows = [Image.open(os.path.join(out, nm.replace("/", "_") + ".png")) for nm in names]; im = Image.new("RGB", (W, H * len(rows)))
    for i, r in enumerate(rows): im.paste(r, (0, i * H))
    im.save(os.path.join(out, "sheet_all.png"), optimize=True); print("sheet_all.png", im.size)
