"""Principled materials. Values are (base colour, metallic, roughness, extras)."""
import bpy

MATS = {
    'paint': ((.215, .0100, .0060), .35, .30, dict(coat=1.0, coat_rough=.03)),
    'paint_in': ((.150, .0070, .0062), .2, .5, {}),
    'primer': ((.165, .0080, .0070), .1, .5, {}),
    'tan': ((.350, .305, .225), .55, .34, dict(coat=1.0, coat_rough=.05)),
    'black': ((.018, .018, .019), 0, .55, {}),
    'trim': ((.030, .048, .070), 0, .5, {}),
    'chrome': ((.82, .83, .84), 1, .08, {}),
    'mirror': ((.90, .90, .91), 1, .02, {}),
    'white': ((.80, .80, .78), 0, .45, {}),
    'glass': ((.05, .07, .065), 0, .01, dict(alpha=.30)),
    'undercoat': ((.040, .038, .036), 0, .82, {}),
    'privacy': ((.010, .011, .012), 0, .01, dict(alpha=.80)),
    'lens': ((.30, .32, .34), 0, .02, dict(alpha=.10)),
    'red': ((.55, .010, .012), 0, .10, dict(alpha=.88)),
    'amber': ((.95, .36, .015), 0, .10, dict(alpha=.80)),
    'reflector': ((.55, .56, .57), .85, .28, {}),
    'bulb': ((.95, .93, .85), 0, .1, {}),
    'steel': ((.42, .43, .44), 1, .38, {}),
    'dark_steel': ((.085, .088, .092), .8, .48, {}),
    'iron': ((.20, .185, .17), .85, .62, {}),
    'rust': ((.23, .12, .07), .55, .75, {}),
    'alu': ((.74, .75, .76), 1, .38, {}),
    'alu_rough': ((.48, .49, .50), .9, .62, {}),
    'machined': ((.74, .75, .76), 1, .22, {}),
    'copper': ((.72, .36, .20), 1, .35, {}),
    'brass': ((.72, .55, .25), 1, .35, {}),
    'rubber': ((.022, .022, .023), 0, .85, {}),
    'belt': ((.035, .035, .037), 0, .75, {}),
    'plastic': ((.030, .030, .032), 0, .48, {}),
    'plenum': ((.36, .37, .39), .75, .45, {}),
    'reservoir': ((.86, .85, .78), 0, .4, dict(alpha=.72)),
    'coolant': ((.75, .10, .16), 0, .2, {}),
    'ceramic': ((.88, .87, .84), 0, .25, {}),
    'friction': ((.13, .12, .11), .2, .9, {}),
    'shield': ((.62, .63, .64), .95, .42, {}),
    'loom': ((.028, .028, .030), 0, .7, {}),
    'orange': ((.85, .25, .03), 0, .5, {}),
    'yellow': ((.90, .62, .03), 0, .45, {}),
    'blue': ((.04, .15, .50), 0, .45, {}),
    'green': ((.03, .30, .12), 0, .5, {}),
    'filter': ((.78, .70, .52), 0, .9, {}),
    'cloth': ((.215, .195, .170), 0, .95, {}),
    'cloth_dark': ((.135, .122, .108), 0, .95, {}),
    'cloth_light': ((.52, .49, .44), 0, .95, {}),
    'carpet': ((.115, .105, .092), 0, 1.0, {}),
    'trim_tan': ((.330, .300, .260), 0, .62, {}),
    'trim_dark': ((.120, .110, .098), 0, .6, {}),
    'screen': ((.012, .016, .020), 0, .15, {}),
    'dial': ((.88, .88, .86), 0, .4, {}),
}


def build():
    out = {}
    for k, (c, metal, rough, x) in MATS.items():
        m = bpy.data.materials.get(k) or bpy.data.materials.new(k)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        if 'coat' in x:
            b.inputs['Coat Weight'].default_value = x['coat']
            b.inputs['Coat Roughness'].default_value = x['coat_rough']
        if 'alpha' in x:
            b.inputs['Alpha'].default_value = x['alpha']
        m.diffuse_color = (*c, 1)
        out[k] = m
    return out
