"""Key poses -> Blender F-curves -> solved boots -> ../baked/moves.json

    /path/to/blender-python build.py                    # any Python with the bpy module (Blender 5.x)
    /path/to/blender-python build.py --blend x.blend    # also saves the F-curves, one action per clip, to look at in Blender
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
import clips_cat, clips_dog, clips_kid, clips_uni
from core import CH, FPS, HERE

OUT = os.path.join(HERE, "..", "baked", "moves.json")


def main():
    t0 = time.time(); doc = {"fps": FPS}
    clips_kid.link({c.name: c for c in clips_kid.CLIPS})
    for who, clips in (("kid", clips_kid.CLIPS), ("dog", clips_dog.CLIPS), ("cat", clips_cat.CLIPS), ("uni", clips_uni.CLIPS)):
        doc[who] = {"channels": CH[who], "clips": {}}
        for c in clips:
            c.sample(); doc[who]["clips"][c.name] = c.as_json()
    text = json.dumps(doc, separators=(",", ":"), allow_nan=False).replace("-0.0,", "0.0,")
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f: f.write(text)
    os.replace(tmp, OUT)                # never leaves the game a half-written file
    print("moves.json %.0f kB, %d kid clips, %d dog clips, %d cat clips, %d unicorn clips, %.1f s" % (os.path.getsize(OUT) / 1e3, len(clips_kid.CLIPS), len(clips_dog.CLIPS), len(clips_cat.CLIPS), len(clips_uni.CLIPS), time.time() - t0))
    if "--blend" in sys.argv:
        from core import holder
        bpy.context.scene.collection.objects.link(holder()); bpy.context.scene.render.fps = FPS
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[sys.argv.index("--blend") + 1]), compress=True)


main()
