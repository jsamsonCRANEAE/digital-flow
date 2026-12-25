#!/usr/bin/env python3
"""The parts of tools/release.sh that look into files. Only the standard library."""
import hashlib, json, os, re, struct, sys, time, zipfile, zlib


def setting(project, key):
    text = open(project, encoding="utf-8").read()
    m = re.search(r'^config/%s=(".*")$' % re.escape(key), text, re.M)
    return json.loads(m.group(1)) if m else ""


def version(project):
    v = setting(project, "version")
    if not re.fullmatch(r"\d+(\.\d+){1,3}", v):
        sys.exit("config/version is %r" % v)
    return v


def four(v):
    return ".".join((v.split(".") + ["0", "0", "0"])[:4])


def rd(path):
    """An exe with its pack inside: the engine's bytes without the header entry that holds the pack's size, and the packed files."""
    d = open(path, "rb").read()
    if d[-4:] != b"GDPC":
        sys.exit("%s has no pack in it" % path)
    base = len(d) - 12 - struct.unpack("<Q", d[-12:-4])[0]
    engine = bytearray(d[:base])
    at = engine.find(b"pck\0\0\0\0\0", 0, 4096)
    if at > 0:
        engine[at:at + 40] = bytes(40)
    first, listing = struct.unpack_from("<QQ", d, base + 24)
    q = base + listing
    n, = struct.unpack_from("<I", d, q)
    q += 4
    files = {}
    for _ in range(n):
        size, = struct.unpack_from("<I", d, q)
        name = d[q + 4:q + 4 + size].rstrip(b"\0").decode()
        q += 4 + size
        off, length = struct.unpack_from("<2Q", d, q)
        body = d[base + first + off:base + first + off + length]
        if hashlib.md5(body).digest() != d[q + 16:q + 32]:
            sys.exit("%s in %s is damaged" % (name, path))
        q += 36
        files[name] = hashlib.sha256(body).hexdigest()
    return bytes(engine), files


def compare(check, player):
    (e1, a), (e2, b) = rd(check), rd(player)
    wrong = []
    if e1 != e2:
        wrong.append("the engine part is different")
    wrong += ["only in the player exe: " + n for n in sorted(set(b) - set(a))]
    wrong += ["missing in the player exe: " + n for n in sorted(set(a) - set(b)) if not n.startswith("tools/")]
    wrong += ["different: " + n for n in sorted(set(a) & set(b)) if a[n] != b[n]]
    wrong += ["does not belong in the player exe: " + n for n in sorted(b) if n.startswith(("tools/", "blender/", "build/", "docs/"))]
    for w in wrong:
        print("  " + w)
    if wrong:
        sys.exit(1)
    print("  player exe = check exe: the engine and %d files are the same, %d files of tools/ left out" % (len(b), len(a) - len(b)))


def exe(path, project):
    d = open(path, "rb").read()
    i = d.find("VS_VERSION_INFO".encode("utf-16le"))
    block = d[i:i + 4000]

    def field(key):
        k = (key + "\0").encode("utf-16le")
        at = block.find(k)
        if at < 0:
            return ""
        rest = block[at + len(k):].decode("utf-16le", "replace").lstrip("\0")
        return rest.split("\0")[0]
    want = {"FileVersion": four(version(project)), "ProductVersion": four(version(project)), "ProductName": "Mitten Hollow"}
    for key, conf in (("CompanyName", "publisher"), ("LegalCopyright", "copyright")):
        if setting(project, conf):
            want[key] = setting(project, conf)
    for key, value in want.items():
        if field(key) != value:
            sys.exit("%s is %r, not %r" % (key, field(key), value))
    print("  exe says " + ", ".join("%s %s" % kv for kv in want.items()) + ("" if "CompanyName" in want else "; no publisher yet (config/publisher)"))


def stamp(tree):
    """Company and copyright from project.godot into the copy that is built."""
    path = os.path.join(tree, "export_presets.cfg")
    text = open(path, encoding="utf-8").read()
    for key, conf in (("company_name", "publisher"), ("copyright", "copyright")):
        value = setting(os.path.join(tree, "project.godot"), conf)
        if re.search(r'["$\n]', value):
            sys.exit("no quotes or dollar signs in config/%s, please" % conf)
        text, n = re.subn(r'^application/%s=.*$' % key, lambda m: 'application/%s="%s"' % (key, value), text, flags=re.M)
        if n != 2:
            sys.exit("export_presets.cfg should have application/%s twice" % key)
    if re.search(r'^application/(file|product)_version="[^"]', text, re.M):
        sys.exit("a version number in export_presets.cfg: leave it empty, it comes from project.godot")
    open(path, "w", encoding="utf-8").write(text)


def notices(path):
    text = open(path, encoding="utf-8").read()
    for need in ("Godot Engine contributors", "Permission is hereby granted", "The FreeType Project", "Independent JPEG Group", "Apache License", "Mozilla Public License", "Mbed TLS"):
        if need not in text:
            sys.exit("LICENSES.txt does not say %r" % need)
    if text.count("SIL OPEN FONT LICENSE Version 1.1") < 2:
        sys.exit("LICENSES.txt lacks a font licence")
    print("  LICENSES.txt: %d kB" % (len(text.encode()) // 1000))


def readme(tree, v, godot, out, new):
    text = open(os.path.join(tree, "README.md"), encoding="utf-8").read()
    news = open(os.path.join(tree, "docs/whats-new.md"), encoding="utf-8").read()
    m = re.search(r"^## New in %s\n(.*?)(?=^## |\Z)" % re.escape(v), news, re.M | re.S)
    if not m or not m.group(1).strip():
        sys.exit(1)
    head, play = text[:text.index("## Build")].rstrip().split("## Play", 1)
    open(out, "w", encoding="utf-8").write(head + news[news.index("## New in"):].rstrip() + "\n\n## Play" + play
        + "\n\nMade with Godot %s (godotengine.org) and the fonts Jersey 15 and Pixelify Sans. Everybody whose work is in here is in LICENSES.txt.\n" % godot)
    open(new, "w", encoding="utf-8").write(m.group(1).strip() + "\n")


def look(xwd, png, best):
    """How many colours are on the screen of Xvfb? Keeps the most colourful picture."""
    d = open(xwd, "rb").read()
    h = struct.unpack(">25I", d[:100])
    head, w, hh, order, bpp, line, colours = h[0], h[4], h[5], h[7], h[11], h[12], h[19]
    if bpp != 32:
        sys.exit("unexpected screen")
    p = d[head + colours * 12:head + colours * 12 + line * hh]
    r, b = (2, 0) if order == 0 else (1, 3)
    g = 1 if order == 0 else 2
    rgb = bytearray(w * hh * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = p[r::4], p[g::4], p[b::4]
    n = len(set(zip(rgb[0::3], rgb[1::3], rgb[2::3])))
    if n > int(best):
        rows = b"".join(b"\0" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(hh))
        chunk = lambda t, c: struct.pack(">I", len(c)) + t + c + struct.pack(">I", zlib.crc32(t + c))
        open(png, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, hh, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    print(n)


def pack(folder, out, when):
    """The same files and the same commit give the same zip, byte for byte."""
    t = time.gmtime(int(when))[:6]
    names = sorted(os.listdir(folder))
    if names != ["LICENSES.txt", "MittenHollow.exe", "README.txt"]:
        sys.exit("unexpected files: %s" % names)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in names:
            info = zipfile.ZipInfo("Mitten Hollow/" + n, t)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, open(os.path.join(folder, n), "rb").read(), compresslevel=9)
    with zipfile.ZipFile(out) as z:
        for n in names:
            if z.read("Mitten Hollow/" + n) != open(os.path.join(folder, n), "rb").read():
                sys.exit(n + " did not survive")
    print("  %s: %.1f MB" % (os.path.basename(out), os.path.getsize(out) / 1e6))


def notes(new, folder, name, commit, count):
    files = sorted(f for f in os.listdir(folder) if f.startswith(name))
    sums = ["%s  %s" % (hashlib.sha256(open(os.path.join(folder, f), "rb").read()).hexdigest(), f) for f in files]
    if len(files) != 2:
        sys.exit("expected a zip and an installer, found %s" % files)
    open(os.path.join(folder, "SHA256SUMS.txt"), "w").write("\n".join(sums) + "\n")
    v = name.split("-", 1)[1]
    open(os.path.join(folder, "release-notes.md"), "w", encoding="utf-8").write("""# Mitten Hollow %s

%s
## Which file?

- **%s** installs the game for you, without asking for an administrator, and puts it in the Start menu. Uninstalling never touches your saves.
- **%s** is the same game to unpack anywhere you like. Unpack it first; do not start it from inside the zip.

Windows may show a blue "Windows protected your PC" box, because the files are not signed. Choose **More info**, then **Run anyway**.
Your game from an earlier version carries on where it was.

## For the careful

%s checks ran on this version. Built from commit %s.

```
%s
```
""" % (v, open(new, encoding="utf-8").read(), name + "-Setup.exe", name + "-Windows.zip", count, commit, "\n".join(sums)))
    print("  SHA256SUMS.txt and release-notes.md")


def setting_cmd(project, key):
    print(four(version(project)) if key == "four" else version(project) if key == "version" else setting(project, key))


if __name__ == "__main__":
    {"setting": setting_cmd, "stamp": stamp, "exe": exe, "compare": compare, "notices": notices, "readme": readme, "look": look, "pack": pack, "notes": notes}[sys.argv[1]](*sys.argv[2:])
