"""Binding: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> heri     writes <build>/st_heri/*.glb and t_<tool>.png      then: python sim/build_web.py <build> heri
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with heri_ and arrive as kit.live.heri_block."""
    return {'heri_block': [box('heri_block', (300, 30, 12), (0, 0, 6), 'wood:maple', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['heri_block'], f'{out}/t_heri_try.png', 25, 40)
