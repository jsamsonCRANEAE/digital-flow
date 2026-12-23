"""Compact spare. Toyota's 1998-2003 carrier sits somewhere different from the 2004+ one; exact spot not confirmed."""
from registry import *
r, w = .300, .058
t = rev([(.205, -w), (.250, -w * 1.08), (.285, -w * .9), (r, -w * .6), (r, w * .6), (.285, w * .9), (.250, w * 1.08), (.205, w), (.200, w * .8), (.245, w * .85), (.280, 0), (.245, -w * .85), (.200, -w * .8)], d=(0, 0, 1), n=72)
d = rev([(.030, .006), (.120, .020), (.170, .004), (.195, -.045), (.208, -.050), (.208, -.044), (.198, -.038), (.198, .044), (.208, .050), (.208, .056), (.192, .050), (.192, -.030), (.168, .010), (.120, .026), (.030, .012)], d=(0, 0, 1), n=60) - U([cyl((.145 * math.cos(a), .145 * math.sin(a), -.1), (.145 * math.cos(a), .145 * math.sin(a), .1), .017, n=18) for a in np.linspace(0, 2 * np.pi, 9)[:-1]])
at = lambda m: place(m, (3.36, .235, .305))
P('spare', 'Compact spare wheel', 'Wheels', [(at(t), 'rubber'), (at(d), 'yellow')], ex=(.55, .35, -.06), fn='Temporary spare under the rear floor, lowered on a cable.', note='The 1998–2003 carrier had its own recall for cable corrosion. Position here is estimated.')
P('spare_carrier', 'Spare wheel carrier', 'Wheels', [(U(rbox((3.36, .235, .390), (.16, .10, .045), .010), cyl((3.36, .235, .31), (3.36, .235, .39), .004, n=8), cyl((3.36, .235, .300), (3.36, .235, .312), .045, n=28)), 'dark_steel')], ex=(.55, .35, .16), fn='Winch, cable and hook that hold the spare up.')
