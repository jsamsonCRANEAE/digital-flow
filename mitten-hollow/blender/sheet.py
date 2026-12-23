"""Contact sheets: one Cycles render per clip and view, a row of puppets frozen at even steps through the clip.

    blender-python sheet.py OUT_DIR [clip ...]        kid clips by name, dog clips as dog/name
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
SEATS = {"sit": ("log", .285), "sled": ("sled", .16), "sled_whee": ("sled", .16)}
M = stage.moves(); sc = stage.winter((W, H), SPP, int(os.environ.get("THREADS", 2)))
stage.light("SUN", "key", (-3, -4, 5), (0, 0, 0), 3.2, (1, .90, .78), angle=.18); stage.light("SUN", "rim", (4, 6, 2.2), (0, 0, 0), 2.2, (1, .62, .34), angle=.1)
stage.ground()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
kids = [stage.Puppet("kid", "#%d" % i) for i in range(N)]; dogs = [stage.Puppet("dog", "d%d" % i) for i in range(N)]
sleds = [stage.Puppet("sled", "s%d" % i) for i in range(N)]
logs = []
for i in range(N):
    bpy.ops.mesh.primitive_cylinder_add(radius=.14, depth=.8, rotation=(0, math.pi / 2, 0)); o = bpy.context.object; o.data.materials.append(stage.material("log", (.20, .10, .06), .9)); logs.append(o)
FONT = os.path.join(HERE, "..", "fonts", "Jersey15.ttf"); font = ImageFont.truetype(FONT, 22)


def strip(name):
    who, nm = ("dog", name[4:]) if name.startswith("dog/") else ("kid", name)
    c = M[who]["clips"][nm]; D = c["data"]; n = len(D); idx = [round(i * n / N) % n for i in range(N)] if c["loop"] else [round(i * (n - 1) / (N - 1)) for i in range(N)]
    if nm in ("throw",): idx = [0, 1, 2, 3, 5, 8, 11, 15, 20, 30][:N] if N == 10 else idx
    pup = kids if who == "kid" else dogs
    for o in kids + dogs + sleds:
        for x in o.o.values(): x.hide_render = True
    for o in logs: o.hide_render = True
    tiles = []
    for view in VIEWS:
        scale = (1.16 if who == "kid" else .86); tall = scale * N * H / W; hgt = tall * .5 - .13
        if nm in ("jump", "hop"): scale *= 1.0
        cam.data.ortho_scale = scale * N; el = math.radians(9 if nm != "angel" else 60)
        cam.location = (0, -12 * math.cos(el), hgt * (1 if nm != "angel" else 0) + 12 * math.sin(el)); stage.aim(cam, (0, 0, hgt if nm != "angel" else 0))
        yaw = {"side": -math.pi / 2, "front": -math.radians(142), "back": -math.radians(35)}[view]
        for i, k in enumerate(idx):
            p = pup[i]; x = (i - (N - 1) / 2) * scale
            for id, x_ in p.o.items(): x_.hide_render = not p.rest[id]["show"]
            t = k / n if c["loop"] else k / (n - 1); up = 0.0; kw = {}
            if who == "kid":
                if nm in ("windup", "aim"): kw["ball"] = 1.15
                if nm == "pack": kw["ball"] = min(1, max(0, (t - .24) * 2.2))
                if nm in ("sip", "hold"): kw["mug"] = True
                if nm == "angel": kw["lying"] = True
                if nm == "jump": T = t * .72; up = 4.7 * T - 6.5 * T * T; up *= .45
                if nm in SEATS:
                    up = SEATS[nm][1]
                    if nm == "sit": logs[i].hide_render = False; logs[i].location = (x, 0, .17); logs[i].rotation_euler = (0, math.pi / 2, yaw)
                    else:
                        for id, q in sleds[i].o.items(): q.hide_render = False
                        sleds[i].place(x, 0, 0, yaw)
            else:
                kw["tongue"] = nm in ("gallop", "petted", "beg", "hop")
                if nm == "hop": T = t * .43; up = 3 * T - 7 * T * T
            p.place(x, up, 0, yaw); p.pose(D[k], **kw)
        path = os.path.join(out, "_%s_%s.png" % (nm, view)); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        im = Image.open(path).convert("RGB"); os.remove(path); d = ImageDraw.Draw(im)
        for i, k in enumerate(idx):
            t = k / n if c["loop"] else k / (n - 1); s = "%.2f" % (t * (c["len"] if c["mode"] == "time" else 1)); d.text((W * (i + .5) / N - 12, H - 24), s, fill=(60, 70, 110), font=font)
        d.text((8, 4), name + "  (" + c["mode"] + ")", fill=(40, 40, 80), font=font); tiles.append(im)
    im = Image.new("RGB", (W, H * len(tiles)))
    for i, t in enumerate(tiles): im.paste(t, (0, i * H))
    im.save(os.path.join(out, name.replace("/", "_") + ".png"))


names = want or list(M["kid"]["clips"]) + ["dog/" + k for k in M["dog"]["clips"]]
for nm in names:
    t = time.time(); strip(nm); print(nm, "%.1f s" % (time.time() - t), flush=True)
