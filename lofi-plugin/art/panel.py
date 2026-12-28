"""The faceplate: walnut cheeks, powder-coated steel, silk-screened labels, recessed windows."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import layout as L

U = 0.01
X = lambda x: (x - L.W / 2) * U
Y = lambda y: (L.H / 2 - y) * U


WEAR = os.environ.get("LOFI_WEAR", "")           # folder with the maps from wear.py


def wear_map(n, name):
    """A map from wear.py, laid over the panel by position. Returns its red, green and blue."""
    img = bpy.data.images.load(f"{WEAR}/{name}.png", check_existing=True)
    img.colorspace_settings.name = "Non-Color"
    t = n.new("TexImage", image=img, extension="EXTEND", interpolation="Cubic")
    mp = n.new("Mapping")
    mp.inputs["Location"].default_value = (.5, .5, 0)
    mp.inputs["Scale"].default_value = (1 / (L.W * U), 1 / (L.H * U), 1)
    n.put(mp.inputs[0], n.new("NewGeometry").outputs["Position"])
    n.put(t.inputs[0], mp.outputs[0])
    c = n.new("SeparateColor")
    n.put(c.inputs[0], t.outputs[0])
    return c.outputs


def painted(name, colour, faded, primer="#77695a"):
    """Powder coat over primer over steel, as far gone as the wear maps say."""
    m = mat(name, colour, rough=.5)
    n = Nodes(m)
    gone, scratch, grime = wear_map(n, "paint")
    rust, fade, _ = wear_map(n, "stain")
    orange = n.noise(75, 3, space="World")                         # the coat's own orange-peel texture
    paint = n.mix(fade, colour, faded)
    paint = n.mix(n.math("MULTIPLY", scratch, .85, True), paint, "#a396a0")
    steel = n.mix(n.step(n.noise(7, 5, space="World", offset=4), .30, .70), "#79726b", "#bdb5aa")                    # dull and bright patches
    steel = n.mix(n.math("MULTIPLY", n.step(n.noise(150, 3, (.05, 1, 1), space="World", turn=.35), .35, .70), .35), steel, "#e2dbd1")     # fine brushing
    bare, chip = n.step(gone, .42, .60), n.step(gone, .16, .30)
    c = n.mix(bare, n.mix(chip, paint, primer), steel)
    rusty = n.math("MULTIPLY", rust, n.lerp(chip, .55, 1.0), True)
    c = n.mix(rusty, c, n.mix(n.noise(60, 4, space="World"), "#3a1608", "#9c4a1a"))
    dirt = n.math("MULTIPLY", grime, .80, True)
    c = n.mix(dirt, c, n.mix(.80, c, "#120c08"))
    metal = n.math("MULTIPLY", bare, n.math("SUBTRACT", 1.0, rusty, True), True)
    rough = n.lerp(rusty, n.lerp(bare, n.lerp(fade, .44, .66), .27), .92)
    height = n.math("ADD", n.math("ADD", n.math("MULTIPLY", n.step(gone, .12, .60), -1.0), n.math("MULTIPLY", scratch, -.30)),
                    n.math("ADD", n.math("MULTIPLY", orange, n.lerp(chip, .22, .02)), n.math("MULTIPLY", rusty, n.noise(90, 3, space="World"))))
    n.set(Base_Color=c, Metallic=metal, Roughness=n.lerp(dirt, rough, .82), Normal=n.bump(height, 1.0, .020), Coat_Weight=n.lerp(n.math("ADD", chip, fade, True), .16, 0.0), Coat_Roughness=.35)
    return m


def lettering(name, colour, emit=0.0, wear=1.0):
    """Silk-screen ink, rubbed through in places and never quite white any more."""
    m = mat(name, colour, rough=.75, emit=(colour, emit) if emit else None)
    n = Nodes(m)
    gone, scratch, grime = wear_map(n, "paint")
    _, fade, off = wear_map(n, "stain")
    n.set(Base_Color=n.mix(n.math("MULTIPLY", grime, .55), n.mix(fade, colour, "#b9a585"), "#3a2c1e"))
    out = next(q for q in n.nt.nodes if q.type == "OUTPUT_MATERIAL")
    x, clear = n.new("MixShader"), n.new("BsdfTransparent")
    n.put(x.inputs[0], n.math("MULTIPLY", n.math("MAXIMUM", off, n.step(gone, .2, .45)), wear, True))
    n.nt.links.new(n.bsdf.outputs[0], x.inputs[1])
    n.nt.links.new(clear.outputs[0], x.inputs[2])
    n.nt.links.new(x.outputs[0], out.inputs[0])
    return m


def aged_trim(name, colour, metal="#a79e93"):
    """Painted window frames: edges polished to metal, dust in the corners."""
    m = mat(name, colour, rough=.4)
    n = Nodes(m)
    e = n.math("MULTIPLY", n.edges(.035), n.step(n.noise(9, 5), .40, .56), True)
    nick = n.step(n.noise(22, 5, offset=3), .665, .70)
    worn = n.math("MAXIMUM", e, nick)
    hair = n.step(n.noise(5, 2, (1, 26, 26), offset=8), .66, .72)
    c = n.mix(n.math("MULTIPLY", hair, .45), n.mix(n.noise(3, 4), colour, "#3c343a"), "#8d8288")
    c = n.mix(worn, c, metal)
    c = n.mix(n.math("MULTIPLY", n.corners(.14), .85, True), c, "#2a2018")
    n.set(Base_Color=c, Metallic=n.math("MULTIPLY", worn, .9), Roughness=n.lerp(worn, .52, .34), Normal=n.bump(n.math("MULTIPLY", worn, -1.0), .5, .008))
    return m


def old_screw(name, colour, rust):
    m = mat(name, colour, metal=1, rough=.35)
    n = Nodes(m)
    r = n.step(n.noise(16, 5, space="World"), .62 - .28 * rust, .74 - .28 * rust)
    n.set(Base_Color=n.mix(n.math("MULTIPLY", n.corners(.05), .8), n.mix(r, colour, "#5a2a12"), "#1a120c"), Metallic=n.math("SUBTRACT", 1.0, r), Roughness=n.lerp(r, .34, .92), Normal=n.bump(n.noise(40, 4, space="World"), .35, .01))
    return m


def frame(rect, m, inner, lip=0.10, z=0.07):
    """Bevelled window surround around a dark recess."""
    x, y, w, h = rect
    cx, cy, ww, hh = X(x + w / 2), Y(y + h / 2), w * U, h * U
    t = lip
    box(cx, cy + hh / 2 + t / 2, z / 2, ww + 2 * t, t, z, m, 0.02)
    box(cx, cy - hh / 2 - t / 2, z / 2, ww + 2 * t, t, z, m, 0.02)
    box(cx - ww / 2 - t / 2, cy, z / 2, t, hh + 0.02, z, m, 0.02)
    box(cx + ww / 2 + t / 2, cy, z / 2, t, hh + 0.02, z, m, 0.02)
    box(cx, cy, 0.004, ww, hh, 0.008, inner)


def screw(x, y, m, dark, a):
    cyl(X(x), Y(y), 0, 0.055, 0.075, m, 0.03)
    for k in (0, math.pi / 2):
        o = box(X(x), Y(y), 0.052, 0.085, 0.017, 0.014, dark)
        o.rotation_euler = (0, 0, a + k)


def wood():
    """Oiled walnut that has been knocked, dried out and handled at the edges."""
    m = mat("wood", "#5a2f1a", rough=0.32)
    n = Nodes(m)
    grain = n.noise(3.2, 9, (7, .55, 3))
    pores = n.noise(26, 4, (6, .35, 3), offset=2)
    c = n.mix(n.step(grain, .30, .70), "#1c0e08", "#6f4229")
    dry = n.math("MULTIPLY", n.edges(.12), n.step(n.noise(2.6, 5, offset=5), .30, .54), True)      # varnish gone along the edges
    patch = n.step(n.noise(1.3, 5, offset=9), .60, .72)
    dry = n.math("MAXIMUM", dry, n.math("MULTIPLY", patch, .75))
    c = n.mix(dry, c, n.mix(n.step(grain, .3, .7), "#6d5238", "#b08a5e"))
    dent = n.step(n.noise(7, 3, offset=13), .69, .75)
    hair = n.step(n.noise(4, 2, (20, 1.3, 1), offset=21, turn=.5), .68, .73)
    c = n.mix(n.math("MULTIPLY", dent, .75), c, "#140a06")
    c = n.mix(n.math("MULTIPLY", hair, .55), c, "#c09a70")
    c = n.mix(n.math("MULTIPLY", n.step(pores, .56, .70), .5), c, "#120905")
    n.set(Base_Color=c, Roughness=n.lerp(dry, .34, .80), Coat_Weight=n.lerp(dry, .45, 0.0), Coat_Roughness=.18,
          Normal=n.bump(n.math("ADD", n.math("MULTIPLY", dent, -1.4), n.math("ADD", n.math("MULTIPLY", hair, -.6), n.math("MULTIPLY", pores, .25))), .6, .02))
    return m


def build():
    panel_lights()
    camera((0, 0, 10), (0, 0, 0), ortho=L.W * U)
    coat = painted("coat", "#3a2d41", "#5a5059")
    sub = painted("sub", "#29232e", "#4a4349")
    silk = lettering("silk", "#f0e2c8", 0.10, .72)
    orange = lettering("orange", "#f4843c", 0.26, .72)
    dim = lettering("dim", "#a08d7c", 0.0, .85)
    black = mat("black", "#08070a", rough=0.35)
    trim = aged_trim("trim", "#262029")
    steel = [old_screw(f"steel{k}", c, q) for k, (c, q) in enumerate((("#cfc8c2", .35), ("#b9b2aa", .8), ("#c4bcb2", .6), ("#c99a4e", .1), ("#cfc8c2", .9), ("#bdb5ab", .45)))]     # one was replaced with brass

    box(0, 0, -0.1, L.W * U, L.H * U, 0.2, coat)
    for sx in (-1, 1):
        box(sx * (L.W * U / 2 - 0.17), 0, 0.08, 0.36, L.H * U + 0.2, 0.30, wood(), 0.09)

    # sub-plates behind the three control rows
    for y, h in ((453, 1.56), (615, 1.48), (773, 1.48)):
        box(X(590), Y(y), 0.012, 11.00, h, 0.024, sub, 0.012)
    for x in (405, 774):                                      # grooves between the groups of the middle row
        box(X(x), Y(615), 0.0245, 0.018, 1.16, 0.004, black)
    for i, (x, y) in enumerate([(50, 20), (1130, 20), (50, 848), (1130, 848), (50, 366), (1130, 366)]):
        screw(x, y, steel[i], black, 0.4 + i * 0.9)

    frame(L.HERO, trim, black, 0.12, 0.10)
    frame(L.METER, trim, black, 0.10, 0.09)
    frame(L.DISPLAY, trim, black, 0.05, 0.05)

    # brand
    text("LOFI FILTER", X(190), Y(48), 0.002, 0.30, silk, spacing=1.12)
    text("TAPE  \u00b7  VINYL  \u00b7  ROCKMAN", X(190), Y(72), 0.002, 0.082, orange, spacing=1.35)
    text("ROCKMAN", X(990), Y(46), 0.002, 0.24, orange, spacing=1.30)
    text("BARITONE DIRECT", X(990), Y(208), 0.002, 0.090, dim, spacing=1.45)

    z = 0.026
    for lab, x, y, n in (("ROCKMAN", 60, 389, 11), ("LOFI", 60, 711, 7), ("PLAY", 60, 553, 7), ("ECHO", 429, 553, 7), ("PEDALS", 798, 553, 7)):
        text(lab, X(x), Y(y), z, 0.095, orange, align="LEFT", spacing=1.6)
    for _, lab, x, y, st, _h in L.KNOBS:
        text(lab, X(x), Y(y + 53), z, 0.108, silk, spacing=1.12)
        q = L.KNOB_D * U / 2
        for k in range(11):                                   # tick marks
            a = math.radians(-135 + 27 * k)
            r0, r1 = q + 0.075, q + (0.125 if k % 5 else 0.150)
            c, s = math.sin(a), math.cos(a)
            tube([(X(x) + c * r0, Y(y) + s * r0, z), (X(x) + c * r1, Y(y) + s * r1, z)], 0.0055, silk if k % 5 == 0 else dim, res=1)
    for _, lab, x, y, _h, dx, dy in L.BUTTONS:
        if lab:
            text(lab, X(x + dx), Y(y + dy), z if y > 370 else 0.002, 0.108 if y > 370 else 0.095, silk, spacing=1.15)


if __name__ == "__main__":
    out, spp = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 160
    k = L.SCALE if len(sys.argv) < 4 else float(sys.argv[3])
    reset(int(L.W * k), int(L.H * k), spp)
    build()
    render(out)
