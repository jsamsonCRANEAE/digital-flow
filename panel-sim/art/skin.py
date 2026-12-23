"""What the live 3D panel needs to sit in the same room as the rendered scenes. Writes to <OUT>/skin:

  room.png            a full panorama of the sand garden, reflected by glaze and copper in the live view
  sand.png  sand_n    straight raking that tiles, as colour and as surface direction
  ring.png  ring_n    the same raking with rings around one point; exactly 4 x 4 tiles, so its edges meet the straight sand
"""
import sys
import bpy
import numpy as np
import kit as K

PITCH, LINES = 0.22, 10
TILE = PITCH * LINES


def periodic(n, lo, hi, seed):
    """Smooth random field on an n x n grid that wraps at its edges, about -1 to 1."""
    r = np.random.default_rng(seed); f = np.fft.fft2(r.standard_normal((n, n))); q = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    a = np.fft.ifft2(f * np.exp(-(q / hi) ** 2) * (1 - np.exp(-(q / lo) ** 2))).real; return a / a.std() / 2.5


def bed(tiles, rings, n=352, thin=1):
    # `thin` keeps every nth point, so that a large bed stays light but still carries the same grain at its edges.
    one = lambda *a: np.tile(periodic(n, *a)[::thin, ::thin], (tiles, tiles)); grain, drift = one(40, 150, 1), one(1, 6, 2); n //= thin; N = n * tiles
    c = (np.arange(N + 1)) / n * TILE - tiles * TILE / 2; X, Y = np.meshgrid(c, c); w = lambda a: np.pad(a, (0, 1), mode='wrap')
    grain, drift = w(grain), w(drift); h = np.sin(2 * np.pi * (Y + 0.012 * drift) / PITCH)
    if rings:
        d = np.hypot(X, Y); k = 1 / (1 + np.exp((d - tiles * TILE * 0.40) / 0.05)); h = h * (1 - k) + k * np.sin(2 * np.pi * (d + 0.012 * drift) / PITCH)
    h = 0.030 * h + 0.0022 * grain; i = np.arange((N + 1) ** 2).reshape(N + 1, N + 1)
    return K.mesh('bed', np.stack([X, Y, h], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), attrs={'grain': grain.ravel()})


def flat(tiles, px):
    """Look straight down with no perspective, so that the picture is a map."""
    c = bpy.data.cameras.new('Top'); c.type, c.ortho_scale = 'ORTHO', tiles * TILE; o = bpy.data.objects.new('Top', c); bpy.context.collection.objects.link(o)
    o.location = (0, 0, 5); s = bpy.context.scene; s.camera = o; s.render.resolution_x = s.render.resolution_y = px


def material(kind):
    m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.clear(); out = N('ShaderNodeOutputMaterial')
    if kind == 'normal':
        g, v, e = N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath'), N('ShaderNodeEmission'); v.operation = 'MULTIPLY_ADD'; v.inputs[1].default_value = v.inputs[2].default_value = (0.5, 0.5, 0.5)
        L(g.outputs['Normal'], v.inputs[0]); L(v.outputs[0], e.inputs[0]); L(e.outputs[0], out.inputs[0])
    else:
        a, r, b = N('ShaderNodeAttribute'), N('ShaderNodeMapRange'), N('ShaderNodeBsdfDiffuse'); mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; a.attribute_name = 'grain'
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = -1, 1; L(a.outputs['Fac'], r.inputs[0]); L(r.outputs[0], mix.inputs['Factor'])
        mix.inputs[6].default_value, mix.inputs[7].default_value = (*(x * 0.82 for x in K.SAND), 1), (*(x * 1.16 for x in K.SAND), 1); L(mix.outputs[2], b.inputs[0]); L(b.outputs[0], out.inputs[0])
    return m


def maps(name, tiles, rings, px):
    for kind in ('colour', 'normal'):
        s = K.reset(samples=20 if kind == 'colour' else 4); s.view_settings.view_transform = 'Standard' if kind == 'colour' else 'Raw'; s.view_settings.look = 'None'
        s.cycles.use_denoising = False; K.sky(1.0, (1, 1, 1), (1, 1, 1)); flat(tiles, px); bed(tiles, rings, thin=2 if tiles > 1 else 1).data.materials.append(material(kind))
        K.still(f'{K.OUT}/skin/{name}{"_n" if kind == "normal" else ""}.png')


def room():
    s = K.reset(1024, 512, 40); K.sky(); K.sun(); g = K.Ground(x=(-9, 9), y=(-9, 9), step=0.045); h = np.sin(g.Y * 2 * np.pi / PITCH); seen = np.zeros_like(h)
    for x, y, r, t in [(-2.6, 2.4, 0.7, 1.3), (1.9, 3.0, 0.5, 0.9), (3.2, -1.2, 0.8, 1.5), (-1.4, -3.1, 0.55, 1.0), (-4.4, -0.8, 0.6, 1.1)]:
        d = np.hypot(g.X - x, g.Y - y); k = 1 / (1 + np.exp((d - r - 1.2) / 0.05)); h = np.where(k > seen, h * (1 - k) + k * np.sin((d - r) * 2 * np.pi / PITCH), h); seen = np.maximum(seen, k)
        K.knob(f'k{x}', r, t).location = (x, y, -0.02)
    g.set(0.03 * h); c = K.camera((0, 0, 1.5), (0, 5, 1.5)).data; c.type = 'PANO'; (c if hasattr(c, 'panorama_type') else c.cycles).panorama_type = 'EQUIRECTANGULAR'
    K.still(f'{K.OUT}/skin/room.png')


todo = sys.argv[1:] or ['room', 'sand', 'ring']
if 'room' in todo: room()
if 'sand' in todo: maps('sand', 1, False, 512)
if 'ring' in todo: maps('ring', 4, True, 1024)
