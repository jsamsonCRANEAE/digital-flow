"""The rosette: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> rosette     writes <build>/st_rosette/*.glb and t_<tool>.png      then: python sim/build_web.py <build> rosette
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with rosette_ and arrive as kit.live.rosette_block."""
    return {'rosette_block': [box('rosette_block', (180, 180, 5), (0, 0, 2.5), 'wood:sitka', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['rosette_block'], f'{out}/t_rosette_try.png', 25, 40)
