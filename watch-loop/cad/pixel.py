"""The pixel-art clip: the watch comes apart and answers one question, how it will run three years on one coin cell.
python render.py pixel WIDTH SAMPLES OUTDIR [first last step]        the lit picture, small, one PNG a frame
python render.py pixel WIDTH 1 OUTDIR --map [first last step]        which part each pixel belongs to and how far away it is, one NPZ a frame
Then pixel_look.py turns both into pixel art, adds the words and scales it up by whole pixels. pixel_sound.py makes the sound."""
import math, sys, json, pathlib
FPS, END = 30, 19.2
# ---- the story: when each part of it starts ----
CARD, APART, INK, CHIP, MOVE, CELL, SHUT, DONE = .1, 2.9, 5.0, 8.3, 11.0, 13.5, 15.6, 17.5
FLASH = 6.0                                                                           # the display redraws: dark, pale, dark, then the new minute
LAND = 14.65                                                                          # the cell drops onto its springs
OUT = 15.0                                                                            # this far along the stack counts as gone
#            knob  body  window display cushion board ring  cell  seal  oring back  screws straps
KEYS = ['knob', 'body', 'window', 'display', 'cushion', 'board', 'ring', 'cell', 'seal', 'oring', 'back', 'screws', 'straps']
SHUT_ = [0] * 13
STACK = [8.6, 5.9, 4.2, 2.9, 1.7, .4, -.9, -2.3, -3.6, -4.1, -5.0, -6.6, OUT]
ONLY = lambda **k: [k.get(n, (OUT if i < KEYS.index('board') else -OUT)) for i, n in enumerate(KEYS)]
# time, how far each part is lifted, camera (turn, height, distance, look-at x y z), flip 0 = face up, 1 = back up
SHOTS = [
    (0.0, SHUT_, (-26, 50, 31, 0, -.1, 1.0), 0), (APART, SHUT_, (-12, 46, 30, 0, -.1, 1.0), 0),
    (APART + 1.35, STACK, (24, 21, 53, 0, 0, 2.0), 0), (INK - .75, STACK, (29, 21, 52, 0, 0, 2.0), 0),
    (INK, ONLY(display=.6, board=-3.2, straps=OUT), (-14, 50, 21, 0, .1, .9), 0), (CHIP - .95, ONLY(display=.6, board=-3.2, straps=OUT), (0, 52, 20, 0, .1, .9), 0),
    (CHIP, ONLY(board=0, display=3.4, straps=OUT), (-14, 50, 14.5, .85, -.20, .1), 1), (MOVE - .5, ONLY(board=0, display=4.6, straps=OUT), (-2, 53, 13, .92, -.30, .1), 1),
    (MOVE, ONLY(board=0, display=4.6, straps=OUT), (12, 49, 12.5, .95, .50, .1), 1), (CELL - .6, ONLY(board=0, display=4.6, straps=OUT), (22, 52, 11.5, 1.0, .50, .1), 1),
    (CELL, ONLY(board=0, ring=-1.1, cell=-3.4, straps=OUT), (-18, 36, 25, 0, 0, 2.3), 1), (LAND - .22, ONLY(board=0, ring=0, cell=-3.0, straps=OUT), (-12, 37, 24, 0, 0, 2.1), 1), (LAND, ONLY(board=0, ring=0, cell=0, straps=OUT), (-10, 38, 23.5, 0, 0, 1.7), 1), (SHUT, ONLY(board=0, ring=0, cell=0, straps=OUT), (-6, 40, 21, 0, 0, .9), 1),
    (SHUT + 1.05, SHUT_[:-1] + [OUT], (-2, 44, 30, 0, 0, .7), 1), (DONE, SHUT_, (-20, 49, 30.5, 0, -.1, 1.0), 0), (END, SHUT_, (-26, 50, 31, 0, -.1, 1.0), 0)]
def smooth(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)
def pose(t):
    i = max(j for j, s in enumerate(SHOTS) if s[0] <= t + 1e-9); a = SHOTS[i]; b = SHOTS[min(i + 1, len(SHOTS) - 1)]; d = max(1e-6, b[0] - a[0]); u = (t - a[0]) / d; off = []
    calm = a[1] == b[1] and a[3] == b[3]                                              # nothing comes apart: only the camera drifts, at an even pace
    for k, (p, q) in enumerate(zip(a[1], b[1])):
        late = .22 * (k / 12 if q < p or (q == 0 and p > 0) else 1 - k / 12) if len(SHOTS) and d > .8 and p != q else 0                  # parts leave and arrive one after another
        w = (u - late) / (1 - .22) if late or d > .8 else u; off.append(p + (q - p) * (smooth(w) if a[0] != LAND - .22 else min(1, max(0, w)) ** 2))
    v = u if calm else smooth(u); return off, [p + (q - p) * v for p, q in zip(a[2], b[2])], a[3] + (b[3] - a[3]) * smooth(u)

TAGS = {'display': ('display_picture', (.85, -1.22, 0)), 'chip': ('pcb_U1', None), 'crystal': ('pcb_Y1', None), 'motion': ('pcb_U3', None), 'cell': ('coin_cell', None)}

def run(G):
    import bpy, numpy as np
    from mathutils import Vector, Euler
    from bpy_extras.object_utils import world_to_camera_view as see
    sc, col, watch, S, TH, M, Y, N = (G[k] for k in ('sc', 'col', 'watch', 'S', 'TH', 'M', 'Y', 'N')); DEST = pathlib.Path(G['DEST']); DEST.mkdir(parents=True, exist_ok=True)
    args = sys.argv[5:]; MAP = '--map' in args; args = [a for a in args if a != '--map']; last = round(END * FPS) - 1; first, stop, step = (int(q) for q in (args + ['0', str(last), '1'][len(args):]))
    G['strap'](watch, 1, 0); G['strap'](watch, -1, 0)
    PARTS = dict(knob=['knob', 'knob_dot', 'knob_magnet', 'knob_spring', 'knob_sleeve', 'knob_post'], body=['bonded_body', 'panel', 'porthole'], window=['window', 'mask'], display=['display', 'display_picture'], cushion=['cushion'], board=['board', 'flex'] + list(G['PCB']),
                 ring=['cell_ring', 'motor_mount'], cell=['coin_cell'], seal=['seal_inner', 'gasket'], oring=['oring'], back=['1_back', 'cell_pad'], screws=['screws'], straps=['strap_12', 'strap_6', 'spring_bars'])
    home = {n: Y(n).location.copy() for v in PARTS.values() for n in v}; ids = {}
    for i, n in enumerate(home): Y(n).pass_index = i + 1; ids[n] = i + 1
    for o in col.all_objects:
        if o.type == 'MESH' and o.name not in home: o.hide_render = True
    # ---- the picture on the glass ----
    s = N('E-ink, minute by minute'); uv = s.add('TexCoord').outputs['UV']; inks = [s.tex(f, uv, interp='Linear') for f in ('blank_color.png', 'face_color.png', 'face2_color.png')]; m1 = s.add('Mix', {'data_type': 'RGBA'}); m2 = s.add('Mix', {'data_type': 'RGBA'}); m3 = s.add('Mix', {'data_type': 'RGBA'})
    for m, a, b in ((m1, inks[1], inks[2]), (m2, m1.outputs[2], inks[0])): s.t.links.new(a, m.inputs[6]); s.t.links.new(b, m.inputs[7])
    s.t.links.new(m2.outputs[2], m3.inputs[6]); m3.inputs[7].default_value = (.022, .022, .022, 1); Y('display_picture').data.materials[0] = s.end(s.add('BsdfPrincipled', None, Base_Color=m3.outputs[2], Roughness=.7, Specular_IOR_Level=.2))
    def ink(t): z = t - FLASH; m1.inputs[0].default_value = float(z >= .3); m2.inputs[0].default_value = float(.16 <= z < .30); m3.inputs[0].default_value = float(0 <= z < .16 or .30 <= z < .46)
    # ---- light: one big soft key, a cool rim, a little fill. The background is drawn later ----
    G['world']((.20, .22, .25), .55); sc.render.film_transparent = True
    key = G['area']('Key', (-9, -7, 15), (0, 0, 0), 8, 2300, (1, .96, .90)); rim = G['area']('Rim', (12, 10, 7), (0, 0, 0), 5, 1500, (.62, .80, 1)); fill = G['area']('Fill', (10, -14, 5), (0, 0, 0), 9, 420, (1, .93, .85))
    G['camera']((0, -20, 20), (0, 0, 0), 85); cam = sc.camera; sc.render.fps = FPS; sc.render.use_persistent_data = True; cy = sc.cycles; cy.max_bounces = 5; cy.glossy_bounces = 3; cy.transmission_bounces = 5; cy.transparent_max_bounces = 6; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0
    cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.1
    if MAP:                                                                           # one material for everything: part number in red, distance in green. Clear parts are left out, so what is behind them keeps its outline
        q = N('Map'); info = q.add('ObjectInfo').outputs['Object Index']; far = q.add('CameraData').outputs['View Z Depth']; rgb = q.add('CombineColor', None, _0=info, _1=far, _2=q.add('SeparateXYZ', None, Vector=q.add('NewGeometry').outputs['Normal']).outputs[2]).outputs[0]
        sc.view_layers[0].material_override = q.end(q.add('Emission', None, Color=rgb, Strength=1.0)); cy.samples = 1; cy.use_denoising = False; cy.use_adaptive_sampling = False; cy.filter_width = .01; cy.max_bounces = 0; sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '32'
        for n in ('window', '1_back'): Y(n).visible_camera = False
    else: sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    mid = lambda o: sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices); spot = {k: (Y(n), mid(Y(n)) + Vector(o or (0, 0, 0))) for k, (n, o) in TAGS.items()}; W, H = sc.render.resolution_x, sc.render.resolution_y; watch.rotation_mode = 'XYZ'
    for f in range(first, stop + 1, step):
        out = DEST / f'{f:04d}.{"exr" if MAP else "png"}'
        if (DEST / f'{f:04d}.npz' if MAP else out).exists(): continue
        t = f / FPS; off, (az, el, dist, x, y, z), flip = pose(t); ink(t)
        for k, d in zip(KEYS, off):
            for n in PARTS[k]:
                o = Y(n)
                if k == 'straps': o.location = home[n] + Vector((0, d * (1 if n != 'strap_6' else -1), 0)); o.hide_render = d > OUT - .2 or (n == 'spring_bars' and d > .02)
                else: o.location = home[n] + Vector((0, 0, d)); o.hide_render = abs(d) > OUT - .2
        watch.rotation_euler = Euler((0, math.pi * flip, 0)); watch.location = (0, 0, TH / 2) if False else Vector((0, 0, TH / 2)) - Euler((0, math.pi * flip, 0)).to_matrix() @ Vector((0, 0, TH / 2))
        a, e = math.radians(az), math.radians(el); aim = Vector((x, y, z)); cam.location = aim + dist * Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))); cam.rotation_euler = (aim - cam.location).to_track_quat('-Z', 'Y').to_euler()
        for l, p in ((key, (-9, -7, 15)), (rim, (12, 10, 7)), (fill, (10, -14, 5))):                          # the lights turn with the camera, so the shading never goes flat
            r = Euler((0, 0, a)).to_matrix() @ Vector(p); l.location = r + aim; l.rotation_euler = (-r).to_track_quat('-Z', 'Y').to_euler()
        if MAP:
            bpy.context.view_layer.update(); at = {}
            for k, (o, c) in spot.items(): v = see(sc, cam, o.matrix_world @ c); at[k] = (round(v.x * W, 2), round((1 - v.y) * H, 2), not o.hide_render)
            (DEST / f'{f:04d}.json').write_text(json.dumps(at)); (DEST / 'ids.json').write_text(json.dumps(ids))
        sc.render.filepath = str(out); bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
        if MAP:                                                                       # keep it as plain numbers, so the next step needs no Blender
            im = bpy.data.images.load(str(out)); a = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(H, W, 4)[::-1]; np.savez_compressed(DEST / f'{f:04d}.npz', part=np.where(a[..., 3] > .5, np.rint(a[..., 0]), 0).astype(np.uint8), far=np.where(a[..., 3] > .5, a[..., 1], 1e3).astype(np.float32), up=a[..., 2].astype(np.float16)); out.unlink()
