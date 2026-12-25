"""Making the braces: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> hari     writes <build>/st_hari/*.glb and t_<tool>.png      then: python sim/build_web.py <build> hari
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with hari_ and arrive as kit.live.hari_block."""
    return {'hari_block': [box('hari_block', (300, 40, 30), (0, 0, 15), 'wood:sitka', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['hari_block'], f'{out}/t_hari_try.png', 25, 40)
