"""Bridge, nut and saddle: the CAD models and tool pictures of this station. PLACEHOLDER: one plain block.
python blender/export.py station <build> koma     writes <build>/st_koma/*.glb and t_<tool>.png      then: python sim/build_web.py <build> koma
Draw in millimetres with lib.py: y is along the grain, z is up. Materials: 'steel', 'brass', 'bone', 'wood:maple' and the rest of lib.FLAT; web/wood lists the woods."""
from lib import *


def models():
    """Name in the page -> the objects that make it up. Names begin with koma_ and arrive as kit.live.koma_block."""
    return {'koma_block': [box('koma_block', (170, 40, 10), (0, 0, 5), 'wood:ebony', 1.5, uv='x')]}


def icons(out, thumb):
    """One picture for each tool in the strip: t_<tool id>.png becomes web/tools/<tool id>.webp."""
    thumb(bpy.data.objects['koma_block'], f'{out}/t_koma_try.png', 25, 40)
    thumb(bpy.data.objects['koma_block'], f'{out}/t_koma_bone.png', 25, 40)
