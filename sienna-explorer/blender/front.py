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
