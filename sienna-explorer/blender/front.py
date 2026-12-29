"""Points that frame, lower arms, steering and body share, so that they cannot drift apart. Meters, x rearward from the front axle, y to the passenger's side, z up.
After Toyota's drawings of this van's own parts: frame 51100-07010, lower arm 48068-08010, steering shaft 45220-08011. None has a scale. Frame and arm give the same viewing angle, 23 to 24 degrees;
the boxes they ship in and the gearbox, which the frame has to clear, fix their size to about 5 percent."""
import numpy as np
V = lambda *a: np.array(a, float)
unit = lambda v: V(*v) / np.linalg.norm(v)

FB, RB_ = V(-.540, .495, 0), V(.275, .328, 0)                        # the frame's front and rear corner bosses
AF, AR = V(.0620, .465, .262), V(.300, .405, .250)                  # lower arm: middle of its front bushing, which lies along the van, and of the upright one behind
REY, REZ = (-.2240, .2150), .3080                                    # the two eyes that carry the rack, from the ears on the frame: 440 mm apart
T0, TOWER = V(.215, -.2680, .345), unit((.460, -.030, .885))          # the rack's pinion: where its axis meets the rack, and the way it looks
COL, COLD = V(.55320355, -.385, .67556753), V(.8376106, 0, .54626778)  # upper joint of the steering shaft on the column, and the column's direction
LOWJ = T0 + TOWER * .1120                                             # lower joint, on the pinion
SHAFT = unit(LOWJ - COL)                                              # down the shaft
# where the shaft goes through the slanted toe board, whose line runs from (.343, .565) to (.447, .505)
_k = (.565 + .5769 * .343 - (LOWJ[2] + .5769 * LOWJ[0])) / ((COL - LOWJ)[2] + .5769 * (COL - LOWJ)[0])
TOE = LOWJ + (COL - LOWJ) * _k


# ---- front end -------------------------------------------------------------------------------------------------
# The hood's front edge, measured in photos, is lower than the one the front end was first drawn under. Radiator, fans, latch and the upper support came down with it.
DOWN = .0120
HATCH_HINGE = (3.380, 0, 1.612)                                       # the hatch turns about this line, under the seam in the roof
STRUT = ((3.4255, 1.4400), (3.6937, .9850))                           # its gas struts: end on the body and end on the shut hatch, x and z
_s = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def droop(v, rigid=False, d=DOWN):
    """Points of the front end, lowered. rigid: the whole part comes down; otherwise the move fades out toward the engine and round what is bolted to the frame rails."""
    v = np.array(v, float).reshape(-1, 3)
    if rigid:
        return v - [0, 0, d]
    a = 1 - _s(v[:, 0], -.535, -.470)
    rail = _s(np.abs(v[:, 1]), .370, .430) * (1 - _s(v[:, 2], .655, .720))
    box_ = _s(-v[:, 1], .200, .245) * _s(v[:, 0], -.690, -.650) * _s(v[:, 2], .580, .640)          # fuse box and battery stay
    return v - np.column_stack([0 * a, 0 * a, d * a * (1 - rail) * (1 - box_)])


def lower(part, rigid=False, fine=.030, d=DOWN):
    """Lowers a part of the registry: its solids and the places of its bolts."""
    part['geo'] = [(m.translate([0, 0, -d]) if rigid else m.refine_to_length(fine).warp_batch(lambda v: droop(v, False, d)).simplify(.0002), k) for m, k in part['geo']]
    if part.get('seats'):
        part['seats'] = {g: [tuple(q) for q in droop(L, rigid, d)] for g, L in part['seats'].items()}
