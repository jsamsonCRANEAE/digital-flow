"""The faceplate: walnut cheeks, powder-coated steel, silk-screened labels, recessed windows."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import layout as L

U = 0.01
X = lambda x: (x - L.W / 2) * U
Y = lambda y: (L.H / 2 - y) * U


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
    m = mat("wood", "#5a2f1a", rough=0.32, Coat_Weight=0.5, Coat_Roughness=0.12)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7, 0.55, 3)
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 3.2
    n.inputs["Detail"].default_value = 9
    n.inputs["Distortion"].default_value = 1.1
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.32, 0.70
    r.color_ramp.elements[0].color = (*hexc("#2a120a"), 1)
    r.color_ramp.elements[1].color = (*hexc("#8a4e2a"), 1)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    return m


def build():
    panel_lights()
    camera((0, 0, 10), (0, 0, 0), ortho=L.W * U)
    coat = mat("coat", "#3a2c42", rough=0.52, bump=(95, 0.22), Coat_Weight=0.12, Coat_Roughness=0.35)
    sub = mat("sub", "#2a2430", rough=0.46, metal=0.0, bump=(70, 0.12))
    silk = mat("silk", "#f3e6d0", rough=0.7, emit=("#f3e6d0", 0.10))
    orange = mat("orange", "#ff8c42", rough=0.6, emit=("#ff8c42", 0.35))
    dim = mat("dim", "#a08d7c", rough=0.7)
    black = mat("black", "#08070a", rough=0.35)
    trim = mat("trim", "#262029", rough=0.3, Coat_Weight=0.4)
    steel = mat("steel", "#cfc8c2", metal=1, rough=0.25)

    box(0, 0, -0.1, L.W * U, L.H * U, 0.2, coat)
    for sx in (-1, 1):
        box(sx * (L.W * U / 2 - 0.17), 0, 0.08, 0.36, L.H * U + 0.2, 0.30, wood(), 0.09)

    # sub-plates behind the three control rows
    for y, h in ((453, 1.56), (615, 1.48), (773, 1.48)):
        box(X(590), Y(y), 0.012, 11.00, h, 0.024, sub, 0.012)
    for x in (428, 822):                                      # grooves between the groups of the middle row
        box(X(x), Y(615), 0.0245, 0.018, 1.16, 0.004, black)
    for i, (x, y) in enumerate([(50, 20), (1130, 20), (50, 848), (1130, 848), (50, 366), (1130, 366)]):
        screw(x, y, steel, black, 0.4 + i * 0.9)

    frame(L.HERO, trim, black, 0.12, 0.10)
    frame(L.METER, trim, black, 0.10, 0.09)
    frame(L.DISPLAY, trim, black, 0.05, 0.05)

    # brand
    text("LOFI FILTER", X(190), Y(48), 0.002, 0.30, silk, spacing=1.12)
    text("TAPE  \u00b7  VINYL  \u00b7  ROCKMAN", X(190), Y(72), 0.002, 0.082, orange, spacing=1.35)
    text("ROCKMAN", X(990), Y(46), 0.002, 0.24, orange, spacing=1.30)
    text("BARITONE DIRECT", X(990), Y(208), 0.002, 0.090, dim, spacing=1.45)

    z = 0.026
    for lab, x, y, n in (("ROCKMAN", 60, 389, 11), ("LOFI", 60, 711, 7), ("PLAY", 60, 553, 7), ("ECHO", 444, 553, 7), ("TOOLS", 852, 565, 7)):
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
