"""The light in Swell, path traced once and used live.

    pip install bpy==5.3.1 pillow       # Python 3.13
    python studio.py                    # writes light.webp and puts it into ../index.html

A sphere shows how a material looks from every direction at once. This renders one sphere of blasted
metal and one of cut metal in the light studio and in the dark one, 2 by 2. The page's shader looks up
the direction each point of the song faces, so shapes that change under your hand still carry real light.
Values are halved and gamma encoded, so highlights up to twice white survive.
"""
import base64
import os
import re
import bpy
from PIL import Image

HERE, PX, SPP = os.path.dirname(os.path.abspath(__file__)), 192, int(os.environ.get('SPP', 256))


def studio(dark, rough):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s, D = bpy.context.scene, bpy.data
    s.render.engine, s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 'CYCLES', SPP, True, 3
    s.render.resolution_x = s.render.resolution_y = PX
    s.view_settings.view_transform, s.view_settings.exposure = 'Standard', -1
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=1)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    m = D.materials.new('metal')
    m.use_nodes = True
    p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs
    p['Base Color'].default_value, p['Metallic'].default_value, p['Roughness'].default_value = (1, 1, 1, 1), 1, rough
    o.data.materials.append(m)

    def panel(at, w, h, power, colour):
        l = D.lights.new('panel', 'AREA')
        l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', w, h, power, colour
        q = D.objects.new('panel', l)
        s.collection.objects.link(q)
        q.location = at
        c = q.constraints.new('TRACK_TO')
        c.target, c.track_axis, c.up_axis = o, 'TRACK_NEGATIVE_Z', 'UP_Y'
    k = .62 if dark else 1
    panel((-1.5, 2.6, 8), 10, 5, 330 * k, (1, .985, .96))          # overhead: what flat faces see
    panel((2.5, -3, 9), 9, 8, 150 * k, (.94, .97, 1))              # and its dimmer half, so faces shade across the song
    panel((-6.5, 6.5, 3.0), 5.5, 4.5, 620 * k, (1, .95, .88))         # key, half past ten: upper left cuts
    panel((6.6, -6.6, 2.4), 9, 1.6, 170 * (1.25 if dark else 1), (.86, .93, 1))   # rim: lower right cuts
    w = D.worlds.new('room')
    s.world = w
    w.use_nodes = True
    b = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value, b.inputs[1].default_value = (.95, .97, 1, 1), .05 if dark else .16
    cam = D.objects.new('camera', D.cameras.new('camera'))
    s.collection.objects.link(cam)
    s.camera, cam.location, cam.data.type, cam.data.ortho_scale = cam, (0, 0, 20), 'ORTHO', 2
    s.render.filepath = f'{HERE}/frames/light-{int(dark)}{int(rough < .3)}.png'
    bpy.ops.render.render(write_still=True)
    return Image.open(s.render.filepath).convert('RGB')


if __name__ == '__main__':
    im = Image.new('RGB', (PX * 2, PX * 2))
    for dark in (0, 1):
        for i, rough in enumerate((.4, .2)):
            im.paste(studio(dark, rough), (i * PX, dark * PX))
    im.save(HERE + '/light.webp', quality=96, method=6)
    data = base64.b64encode(open(HERE + '/light.webp', 'rb').read()).decode()
    page = open(HERE + '/../index.html', encoding='utf-8').read()
    page, n = re.subn(r"LIGHT='data:image/webp;base64,[^']*'", f"LIGHT='data:image/webp;base64,{data}'", page)
    print('light.webp', len(data) // 1024, 'KB inline' if n else 'KB; index.html has no place for it yet')
    if n:
        open(HERE + '/../index.html', 'w', encoding='utf-8').write(page)
