"""Things to 3D print: three watch parts and five helpers. Sizes come from cad/watch.py.
Run after cad/watch.py:  python mechanical/print/make_prints.py [folder that holds watch.py]"""
import math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; CAD = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent.parent / 'cad'
sys.path.insert(0, str(CAD))
import watch as W, cadquery as cq
from cadquery import exporters
g, z = W.g, W.z
box = lambda w, l, t, r=0: (lambda b: b.edges('|Z').fillet(r) if r else b)(cq.Workplane('XY').rect(w, l).extrude(t)); zero = lambda o: o.translate((-(b := o.val().BoundingBox()).center.x, -b.center.y, -b.zmin))
parts = W.contents(); out = {}
out['knob'] = zero(parts['knob']); out['cell_ring'] = zero(parts['cell_ring'])
rack = None                                                                       # motor spacers, 2.2 to 3.4 high in steps of 0.2, on a strip that snaps off. Dots count the steps
for i in range(7):
    d = cq.Workplane('XY', origin=(i * 9, 0, 0)).circle(3.4).extrude(2.2 + .2 * i).union(cq.Workplane('XY', origin=(i * 9, -4.4, 0)).rect(1, 2.4).extrude(.4)); rack = d if rack is None else rack.union(d)
out['motor_spacers'] = rack.union(cq.Workplane('XY', origin=(27, -6.4, 0)).rect(60, 2).extrude(.8))
tall = g.body_a + g.body_b + g.frame + .5; plug = box(g.in_w - .2, g.in_l - .2, tall, g.ring_in_r + .1).cut(cq.Workplane('XY').rect(20, 24).extrude(tall + 1))      # lines up the three pocket plates on the front plate while the glue sets, then the inner seal frame: it stands 0.5 proud of the back. Wrap it in release tape
for x in (-1, 1):                                                                 # a 2 mm set screw stands 0.5 out of the knob hole on the inside: room for it, at all four corners, so the plug fits any way round
    for y in (-1, 1):
        for at in (-1, tall - 1.5): plug = plug.cut(cq.Workplane('XY', origin=(x * g.knob_x, y * (g.in_l / 2 + abs(W.CHIN_Y) - 2) / 2, at)).rect(4.4, g.in_l / 2 - abs(W.CHIN_Y) + 2 + .01).extrude(2.5))
out['align_plug'] = plug
v = g.view - .2; plug = box(v, v, .6, g.view_r - .1).translate((0, W.VIEW_Y, 0));                       # fills the front opening and leaves holes for the panel and the ring
px, py = g.pan_r + .1, W.VIEW_Y + g.pan_t + .1; far = 60; plug = plug.cut(cq.Workplane('XY', origin=((px - far) / 2, (py - far) / 2, -1)).rect(px + far, py + far).extrude(5).edges('|Z').fillet(g.pan_c)); plug = plug.cut(cq.Workplane('XY', origin=(g.port_x, W.VIEW_Y + g.port_y, -1)).circle(g.port_od / 2 + .07).extrude(5)); out['insert_jig'] = zero(plug)
R = g.soft; leg = R * (2 - 2 ** .5); out['edge_gauge'] = box(24, 16, 2.4).cut(cq.Workplane('XY', origin=(12, 8, -1)).rect(8, 8).extrude(9)).union(cq.Workplane('XY', origin=(8 + R / 2, 4 + R / 2, 0)).rect(R, R).extrude(2.4).cut(cq.Workplane('XY', origin=(8 + R, 4 + R, -1)).circle(R).extrude(9)))      # the hollow corner sits on the finished edge with no light showing
out['ramp_45'] = cq.Workplane('XZ').polyline([(0, 0), (44, 0), (44, 6), (40, 6), (4, 42), (0, 42)]).close().extrude(56).union(cq.Workplane('XZ').polyline([(40, 6), (44, 6), (44, 12), (42.5, 12)]).close().extrude(56))                   # the case lies on the slope, so a file held level cuts at 45 degrees
s = g.lift + 1.46; out['sleeve_holder'] = box(14, 14, s, 2).cut(cq.Workplane('XY', origin=(0, 0, -1)).circle(g.post_od / 2 + .06).extrude(9))
if __name__ == '__main__':
    for n, o in out.items():
        b = o.val().BoundingBox(); assert o.val().isValid() and len(o.solids().vals()) == 1, n; exporters.export(o, str(HERE / f'{n}.stl'), tolerance=.01, angularTolerance=.1); print(f'{n:14s} {b.xlen:5.1f} x {b.ylen:5.1f} x {b.zlen:4.1f} mm')
