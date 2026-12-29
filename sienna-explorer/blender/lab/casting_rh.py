"""The mounting bracket on the belt end (Toyota 12315-0A010, now 12315-20020): where it sits and its outline. brackets.py draws it; timing.py leaves the opening for it in both covers.

Frame F of brackets.py: x to the front of the van, y up along the engine, z toward the belts, zero on the crankshaft. The casting itself is drawn in car directions about the water pump's shaft: u to the front, v straight up.

Three things agree to about 3 mm. RM915E 14-141 (A62387, a square front view of the engine as it stands in the car) shows a double circle round the pump's shaft and a screw below the stud beside the alternator, joined to
it by a rib. The dealer's photo of the part, taken from the front, has a dish of that size and two holes at that distance. Laid on the two long studs of the block and on that screw, which is the tail of the pump body with
its tapped hole, the photo stands upright in the car within a degree."""
import math
import numpy as np
from manifold3d import OpType
from geo import CS, off, outline

LEAN_ = math.radians(15.8)                                       # how far the engine leans back in the van (data/engine/in_van.json)
SHAFT_ = np.array([.0140, .1640])                                 # water pump
E_U, E_V = np.array([math.cos(LEAN_), -math.sin(LEAN_)]), np.array([math.sin(LEAN_), math.cos(LEAN_)])
TO_F = np.eye(4)
TO_F[:3, 0], TO_F[:3, 1], TO_F[:3, 3] = (*E_U, 0), (*E_V, 0), (*SHAFT_, 0)          # from (u, v, z) to F
uv = lambda p: np.array([(np.asarray(p, float) - SHAFT_) @ E_U, (np.asarray(p, float) - SHAFT_) @ E_V])
STUD_L, STUD_R, TAIL_ = (-.0316, .1366), (.0955, .1447), (.0630, .1096)              # long studs of the block, and the tail of the pump body
H1, H2, H3 = uv(STUD_L), uv(TAIL_), uv(STUD_R)                    # nut, bolt, nut (the last one through alternator bracket No. 2)
_M = np.linalg.solve(np.array([[325, 665, 1], [1085, 675, 1], [1210, 395, 1.]]), np.array([H1, H2, H3]))          # dots of the photo, 1300 wide, to u and v
ph = lambda *q: [tuple(np.array([x, y, 1.]) @ _M) for x, y in q]

POST_U, POST_V, POST_Z = (-.0450, .0670), .0435, .5210           # the two posts that carry bracket No. 2: 112 mm apart, their level tops, and how far they stand out
WALL_V = .0314, .0382                                             # the wall between them, lower and upper face
BACK, LIP_Z, FRONT_Z = .4612, .4640, .4682                        # back of the plate, 1 mm in front of the timing belt; front of the low rim that the covers lie on; front of the plate
ears = [CS.circle(r, 48).translate([float(q) for q in p]) for p, r in ((H1, .0128), (H2, .0128))]
RAISED = off(off(CS.batch_boolean([outline([*ph((302, 755), (270, 722), (235, 620), (165, 440), (105, 310)), (-.0560, WALL_V[1]), (.0770, WALL_V[1]), (.0770, .0290), (.0690, .0250), *ph((1062, 420), (1074, 600), (1090, 752))]), *ears], OpType.Add), .0030), -.0030)
EAR_P = ph((80, 675))[0]                                          # small ear at the side with a hole
LIP = off(off(CS.batch_boolean([RAISED, outline(ph((90, 172), (36, 222), (28, 370), (72, 445), (112, 560), (178, 745), (215, 800), (300, 838), (350, 858), (388, 836), (800, 836), (900, 800), (1010, 768), (1090, 762), (1168, 700), (1255, 455), (1240, 300), (1240, 232), (1200, 192), (1085, 190))),
      CS.circle(.0128, 48).translate([float(q) for q in H3]), CS.batch_hull([CS.circle(.0066, 32).translate(list(EAR_P)), CS.circle(.0090, 32).translate(list(ph((190, 700))[0]))])], OpType.Add), -.0022), .0022)


def in_f(cs):
    """An outline in u and v, turned into F"""
    return cs.transform(np.array([[E_U[0], E_V[0], SHAFT_[0]], [E_U[1], E_V[1], SHAFT_[1]]]))
