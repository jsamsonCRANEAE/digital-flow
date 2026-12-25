"""The neck blank: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> kasagi     writes <build>/st_kasagi/*.glb and t_<tool>.png      then: python sim/build_web.py <build> kasagi
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with kasagi_ and arrive as kit.live.kasagi_block."""
    return {'kasagi_block': [box('kasagi_block', (320, 75, 25), (0, 0, 12.5), 'wood:mahogany', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['kasagi_block'], f'{out}/t_kasagi_try.png', 25, 40)
