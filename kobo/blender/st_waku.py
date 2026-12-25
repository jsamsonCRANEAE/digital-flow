"""The rim: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> waku     writes <build>/st_waku/*.glb and t_<tool>.png      then: python sim/build_web.py <build> waku
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with waku_ and arrive as kit.live.waku_block."""
    return {'waku_block': [box('waku_block', (120, 80, 40), (0, 0, 20), 'wood:mahogany', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['waku_block'], f'{out}/t_waku_try.png', 25, 40)
