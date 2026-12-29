"""Compact spare. Toyota's 1998-2003 carrier sits somewhere different from the 2004+ one; exact spot not confirmed."""
from registry import *
r, w = .300, .058
# underside: the face that shows while it hangs. Rim ring and two fine ribs, no lettering because its size is not known
t = rev([(.2045, -.0590), (.2115, -.0606), (.2120, -.0598), (.2255, -.0611), (.2262, -.0618), (.2269, -.0612), (.2493, -.0620), (.250, -w * 1.08), (.2507, -.0619), (.285, -w * .9), (r, -w * .6), (r, w * .6), (.285, w * .9), (.250, w * 1.08), (.205, w), (.200, w * .8), (.245, w * .85), (.280, 0), (.245, -w * .85), (.200, -w * .8)], d=(0, 0, 1), n=72)
d = rev([(.030, .006), (.120, .020), (.170, .004), (.195, -.045), (.208, -.050), (.208, -.044), (.198, -.038), (.198, .044), (.208, .050), (.208, .056), (.192, .050), (.192, -.030), (.168, .010), (.120, .026), (.030, .012)], d=(0, 0, 1), n=60) - U([cyl((.145 * math.cos(a), .145 * math.sin(a), -.1), (.145 * math.cos(a), .145 * math.sin(a), .1), .017, n=18) for a in np.linspace(0, 2 * np.pi, 9)[:-1]])
at = lambda m: place(m, (3.36, .235, .305))
P('spare', 'Compact spare wheel', 'Wheels', [(at(t), 'rubber'), (at(d), 'yellow')], ex=(.55, .35, -.06), fn='Temporary spare under the rear floor, lowered on a cable.', note='The 1998–2003 carrier had its own recall for cable corrosion. Position here is estimated.')
# winch: pressed base plate on the floor, cable drum between two cheeks, socket for the crank; the cable ends in a dished lift plate
wx, wy = 3.350, .235
UPZ = .0129                                                 # brings the base plate up against the rear cross member (underside at z .410)
up = lambda g: g.translate((0, 0, UPZ))
dish = rev([(.0050, .3110), (.0140, .3110), (.0190, .3035), (.0400, .3035), (.0450, .3000), (.0450, .3022), (.0408, .3058), (.0200, .3058), (.0150, .3132), (.0050, .3132)], (3.36, wy, 0), (0, 0, 1), 20)
winch = U(box((3.360, wy, .3958), (.150, .104, .0026)), [M.batch_hull([box((3.352, wy + s * .0270, .3951), (.090, .0026, .003)), cyl((wx, wy + s * .0257, .3726), (wx, wy + s * .0283, .3726), .0215, n=14)]) for s in (-1, 1)],
          cyl((wx, wy - .034, .3726), (wx, wy + .034, .3726), .0060, n=6), M.batch_hull([cyl((3.374, wy + .0110, .3776), (3.384, wy + .0110, .3776), .0135, n=14), box((3.362, wy + .0110, .3836), (.010, .024, .022))])) - U([cyl((3.300, wy + s * .036, .38), (3.300, wy + s * .036, .41), .0039, n=10) for s in (-1, 1)])
wound = U([cyl((wx, wy + y, .3726), (wx, wy + y + .0062, .3726), .0168, n=14) for y in (-.0225, -.0095, .0035, .0165)], cyl((wx, wy - .0260, .3726), (wx, wy + .0260, .3726), .0150, n=12))
P('spare_carrier', 'Spare wheel carrier', 'Wheels', [(U(up(winch), dish), 'dark_steel'), (U(up(wound), cyl((3.364, wy, .3746 + UPZ), (3.360, wy, .3060), .0022, n=6), cyl((3.36, wy, .3080), (3.36, wy, .3260), .0062, n=10), up(cyl((3.384, wy + .0110, .3776), (3.432, wy + .0110, .3776), .0085, n=12) - cyl((3.40, wy + .0110, .3776), (3.44, wy + .0110, .3776), .0060, n=6))), 'steel')], ex=(.55, .35, .16), fn='Winch, cable and hook that hold the spare up.',
  seats={0: [(3.300, wy + s * .036, .3945 + UPZ) for s in (-1, 1)]})
for k in ('spare', 'spare_carrier'):                          # with the fuel tank and the muffler (chassis.py)
    p_ = PARTS[k]
    p_['geo'], p_['ex'] = [(mirror(m), t) for m, t in p_['geo']], [p_['ex'][0], -p_['ex'][1], p_['ex'][2]]
    p_['seats'] = {g: [(x, -y, z) for x, y, z in L] for g, L in p_['seats'].items()}
