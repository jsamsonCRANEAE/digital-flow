"""Pack the game's exported rig (rig.json, one entry per node with raw vertices) into the small rig.json.gz used here.

    python3 make_rig.py /path/to/rig.json

Keeps the player ("You"), the dog, the cat, the unicorn and the sled. Every mesh is made of axis-aligned voxel quads, so it is stored as
quad corners in millimetres plus an index into one palette.
"""
import gzip, json, os, sys

src = json.load(open(sys.argv[1]))
palette, pal_ix = [], {}


def pack(nodes):
    out = []
    for n in nodes:
        m = {"id": n["id"], "parent": n["parent"], "pos": [round(v, 5) for v in n["pos"]], "rot": [round(v, 5) for v in n["rot_yxz"]], "show": n["visible"]}
        vs = n.get("verts") or []
        if vs and not isinstance(vs[0], list):
            vs = [vs[i:i + 3] for i in range(0, len(vs), 3)]
        if vs:
            assert len(vs) % 4 == 0 and len(n["tris"]) == len(vs) // 4 * 6
            m["q"] = [round(c * 1000) for v in vs for c in v]
            col = []
            for i in range(0, len(vs), 4):
                key = (n["colors_srgb"][i], round((n.get("glow") or [0] * len(vs))[i], 2))
                if key not in pal_ix:
                    pal_ix[key] = len(palette); palette.append(key)
                col.append(pal_ix[key])
            m["c"] = col
        out.append(m)
    return out


kid = next(k for k in src["kids"] if k["name"] == "You")
rig = {"kid": pack(kid["nodes"]), "dog": pack(src["dog"]), "cat": pack(src["cat"]), "uni": pack(src["uni"]), "sled": pack(src["sled"]), "palette": palette}
rig["sled"][0]["pos"] = [0, 0, 0]
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rig.json.gz")
with gzip.GzipFile(path, "wb", 9, mtime=0) as f:
    f.write(json.dumps(rig, separators=(",", ":")).encode())
print(path, os.path.getsize(path), "bytes,", len(palette), "colours")
