"""Sharpening: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> togi     writes <build>/st_togi/*.glb and t_<tool>.png      then: python sim/build_web.py <build> togi
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with togi_ and arrive as kit.live.togi_block."""
    return {'togi_block': [box('togi_block', (210, 70, 25), (0, 0, 12.5), 'whetstone', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['togi_block'], f'{out}/t_togi_try.png', 25, 40)
