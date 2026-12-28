"""The whole case for a 3D printer, to prove the fit before any steel is cut. Same shapes as cad/watch.py, joined where the steel ones are glued.
Run from anywhere with the CAD Python: python make_plastic.py   Writes plastic_*.stl here and checks each one."""
import pathlib, sys
import cadquery as cq
from cadquery import exporters
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE.parent.parent / 'cad'))
import watch as w
g = w.g; f = w.finished(w.flat_plates()); c = w.contents(); big = {}
body = f['2_body_with_lugs'].val().fuse(f['3_body'].val(), f['4_window_frame'].val(), f['5_front'].val(), c['gasket'].val(), c['seal_inner'].val()).clean()
big['plastic_body'] = cq.Workplane(obj=body)                                            # front, frame, both bodies and the seal frames in one piece. Print it face down
big['plastic_back'] = f['1_back']; big['plastic_window'] = c['window'].cut(cq.Workplane('XY', origin=(0, w.VIEW_Y, 0)).rect(27.4, 27.4).extrude(40))      # a frame in place of the glass, so the picture shows
for n in ('panel', 'porthole'): big['plastic_' + n] = c[n]
big['plastic_knob'] = c['knob']
for n, s in big.items():
    v = s.val(); assert v.isValid(), n; bb = v.BoundingBox(); assert len(s.solids().vals()) == 1, (n, len(s.solids().vals()))
    q = s.rotate((0, 0, 0), (1, 0, 0), 180) if n in ('plastic_body', 'plastic_panel', 'plastic_porthole', 'plastic_window') else s; b2 = q.val().BoundingBox(); q = q.translate((-(b2.xmin + b2.xmax) / 2, -(b2.ymin + b2.ymax) / 2, -b2.zmin))
    exporters.export(q, str(HERE / f'{n}.stl'), tolerance=.02, angularTolerance=.1); print(f'{n:18s} {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm  {v.Volume() / 1000:.1f} cm3')
