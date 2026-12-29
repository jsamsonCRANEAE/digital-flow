"""The whole case for a 3D printer, to prove the fit before any steel is cut. Same shapes as cad/watch.py, joined where the steel ones are glued.
Four things differ from the steel watch: the back has a small hole so light reaches the sensor, ordinary M2 x 6 screws pull it down, the window is an open frame that you cover with clear film, and the knob turns on a printed sleeve.
Run from anywhere with the CAD Python: python make_plastic.py   Writes plastic_*.stl here and checks each one."""
import json, pathlib, sys
import cadquery as cq
from cadquery import exporters
HERE = pathlib.Path(__file__).parent; sys.path.insert(0, str(HERE.parent.parent / 'cad'))
import watch as w
g = w.g; f = w.finished(w.flat_plates()); c = w.contents(); big = {}; at = lambda x, y, z: cq.Workplane('XY', origin=(x, y, z))
FILM = .15                                                                              # room for the clear film and its glue in front of the window frame
body = f['2_body_with_lugs'].val().fuse(f['3_body'].val(), f['4_window_frame'].val(), f['5_front'].val(), c['gasket'].val(), c['seal_inner'].val()).clean()
big['plastic_body'] = cq.Workplane(obj=body)                                            # front, frame, both bodies and the seal frames in one piece
back = f['1_back']
for x, y in w.SCREWS: back = back.cut(at(x, y, -1).circle(1.15).extrude(9))             # clearance, not thread, so the screw pulls the back down
LIGHT = json.loads((HERE.parent.parent / 'electronics' / 'out' / 'placement.json').read_text())['parts']['U7']; assert abs(LIGHT['x']) + 2.5 < g.in_w / 2 and abs(LIGHT['y']) + 1 < g.in_l / 2
back = back.cut(at(LIGHT['x'], LIGHT['y'], -1).circle(2.5).extrude(9))                  # a printed back is not clear, and the phone sets the watch by light: a 5 mm hole over the sensor, covered with clear tape
big['plastic_back'] = back
win = c['window'].cut(at(0, w.VIEW_Y, 0).rect(27.4, 27.4).extrude(40)); zt = win.val().BoundingBox().zmax
win = win.cut(at(0, 0, zt - FILM).rect(60, 60).extrude(5)).cut(at(g.knob_x, w.CHIN_Y, 0).circle(1.3).extrude(40))      # thinner for the film, and a hole so an uncut M2 x 4 knob screw does not touch it
big['plastic_window'] = win
for n in ('panel', 'porthole'): big['plastic_' + n] = c[n]
big['plastic_knob'] = c['knob']; big['plastic_sleeve'] = at(g.knob_x, w.CHIN_Y, 0).circle(g.post_od / 2).circle(1.05).extrude(1.88)
for n, s in big.items():
    v = s.val(); assert v.isValid(), n; bb = v.BoundingBox(); assert len(s.solids().vals()) == 1, (n, len(s.solids().vals()))
    q = s.rotate((0, 0, 0), (1, 0, 0), 180) if n in ('plastic_body', 'plastic_panel', 'plastic_porthole', 'plastic_window') else s; b2 = q.val().BoundingBox(); q = q.translate((-(b2.xmin + b2.xmax) / 2, -(b2.ymin + b2.ymax) / 2, -b2.zmin))
    exporters.export(q, str(HERE / f'{n}.stl'), tolerance=.02, angularTolerance=.1); print(f'{n:18s} {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm  {v.Volume() / 1000:.2f} cm3')
screw = 6 - (g.back - 1.75); print('M2 x 6 reaches', round(screw, 2), 'into the body, which has', round(g.gasket + g.body_a, 2), '| M2 x 4 passes the front by', round(4 - (g.lift + 1.47) - g.front, 2), 'into a hole', round(zt - FILM - win.val().BoundingBox().zmin, 2), 'deep')
