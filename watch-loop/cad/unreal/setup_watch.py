"""Builds the watch product shot in Unreal Engine 5. NOT YET RUN: it was written without Unreal to hand, so expect to fix a line or two.

1. Edit > Plugins: turn on Python Editor Script Plugin, Interchange (glTF) and, for best quality, Movie Render Queue.
2. Project Settings > Rendering: Lumen for global illumination and reflections, Support Hardware Ray Tracing on, Path Tracing on.
3. Put eink_watch.glb next to this file, open an empty level, then run:  py "C:/path/to/setup_watch.py"
4. In the viewport choose Lit > Path Tracing for the closest match to the Blender pictures.
"""
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__)); GLB = os.path.join(HERE, 'eink_watch.glb'); DEST = '/Game/EinkWatch'
SCALE = 10.0                                                    # the model is true size; ten times larger is easier on Lumen and depth of field

task = unreal.AssetImportTask(); task.filename = GLB; task.destination_path = DEST; task.automated = True; task.replace_existing = True; task.save = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
spawned = []
for path in unreal.EditorAssetLibrary.list_assets(DEST, recursive=True):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if isinstance(asset, unreal.StaticMesh):
        a = actors.spawn_actor_from_object(asset, unreal.Vector(0, 0, 0)); a.set_actor_scale3d(unreal.Vector(SCALE, SCALE, SCALE)); a.set_folder_path('Watch'); spawned.append(a)
unreal.log(f'{len(spawned)} watch parts placed')

def look(frm, to): return unreal.MathLibrary.find_look_at_rotation(frm, to)
def rect(name, loc, target, w, h, lumens, kelvin):
    a = actors.spawn_actor_from_class(unreal.RectLight, loc, look(loc, target)); a.set_actor_label(name); c = a.get_component_by_class(unreal.RectLightComponent)
    c.set_editor_property('intensity_units', unreal.LightUnits.LUMENS); c.set_editor_property('intensity', lumens); c.set_editor_property('source_width', w); c.set_editor_property('source_height', h); c.set_editor_property('use_temperature', True); c.set_editor_property('temperature', kelvin); c.set_mobility(unreal.ComponentMobility.MOVABLE); return a

mid = unreal.Vector(0, 0, 6)                                     # Unreal is in centimetres, z up
rect('Key softbox', unreal.Vector(-40, -80, 130), mid, 65, 65, 9000, 5200)
rect('Edge strip', unreal.Vector(-70, 110, 60), mid, 16, 120, 3200, 7000)
sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 200)); sky.get_component_by_class(unreal.SkyLightComponent).set_editor_property('intensity', .35)

floor = actors.spawn_actor_from_object(unreal.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(0, 0, 0)); floor.set_actor_scale3d(unreal.Vector(12, 12, 1)); floor.set_actor_label('Backdrop')

cam = actors.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(146, 42, 126)); cam.set_actor_rotation(look(cam.get_actor_location(), unreal.Vector(0, 0, 5)), False); cc = cam.get_cine_camera_component()
cc.set_editor_property('current_focal_length', 74.0); cc.set_editor_property('current_aperture', 8.0); f = cc.get_editor_property('focus_settings'); f.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL); f.set_editor_property('manual_focus_distance', 190.0); cc.set_editor_property('focus_settings', f)

pp = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0)); pp.set_editor_property('unbound', True); s = pp.get_editor_property('settings')
for k, v in {'auto_exposure_method': unreal.AutoExposureMethod.AEM_MANUAL, 'auto_exposure_bias': 10.5, 'path_tracing_samples_per_pixel': 1024, 'bloom_intensity': .1, 'vignette_intensity': .15}.items(): s.set_editor_property('override_' + k, True); s.set_editor_property(k, v)
pp.set_editor_property('settings', s); unreal.log('Watch scene ready. Pilot the CineCameraActor, then set the viewport to Path Tracing.')
