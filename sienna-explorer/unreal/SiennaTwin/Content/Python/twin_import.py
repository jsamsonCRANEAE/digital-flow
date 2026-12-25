"""Bring the van and the engine bench into Unreal. In the editor: Tools > Execute Python Script, choose this file. Safe to run again.

It imports Import/*.glb, gives every part its material, keeps every triangle, writes each part's card (what backs its size) into the asset, and builds two levels:
/Game/Twin/Maps/Van and /Game/Twin/Maps/EngineBench. Then run twin_measure.py."""
import json
import os
import unreal

ROOT = '/Game/Twin'
HOME = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LIB, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()


def load():
    with open(os.path.join(HOME, 'Import', 'twin.json'), encoding='utf-8') as f:
        return json.load(f)


def folder(file):
    return f"{ROOT}/Meshes/{file.split('.')[0]}"


def put(thing, **values):
    for k, v in values.items():
        thing.set_editor_property(k, v)
    return thing


def meshes(file):
    """The static meshes in the folder of one import file, by part name"""
    out = {}
    for path in LIB.list_assets(folder(file), recursive=True, include_folder=False) if LIB.does_directory_exist(folder(file)) else []:
        a = LIB.load_asset(path)
        if isinstance(a, unreal.StaticMesh):
            out[a.get_name().lower()] = a
    return out


def find(have, mesh, file):
    m, f = mesh.lower(), file.split('.')[0].lower()
    return have.get(m) or have.get('sm_' + m) or have.get(f + '_' + m) or have.get(m + '_' + f)


def bring(file, pipelines):
    """Import one GLB as separate meshes"""
    p = put(unreal.ImportAssetParameters(), is_automated=True, replace_existing=True)
    if pipelines:
        put(p, override_pipelines=pipelines)
    m = unreal.InterchangeManager.get_interchange_manager_scripted()
    m.import_asset(folder(file), unreal.InterchangeManager.create_source_data(os.path.join(HOME, 'Import', file)), p)


def separate():
    """Copies of Epic's own import settings for glTF, told not to melt parts together"""
    out = []
    for path in LIB.list_assets('/Interchange/Pipelines', recursive=True, include_folder=False):
        a = LIB.load_asset(path)
        if isinstance(a, unreal.InterchangeGenericAssetsPipeline) and 'gltf' in a.get_name().lower() and 'scene' not in a.get_name().lower():
            to = f'{ROOT}/Import/{a.get_name()}'
            c = LIB.load_asset(to) or LIB.duplicate_asset(a.get_path_name(), to)
            put(c.get_editor_property('mesh_pipeline'), combine_static_meshes_behavior=unreal.InterchangeCombineStaticMeshesBehavior.DO_NOT_COMBINE)
            LIB.save_loaded_asset(c)
            out.append(unreal.SoftObjectPath(c.get_path_name()))
    return out[:1]


def master(name, glass=False, coat=False, glow=False):
    path = f'{ROOT}/Materials/{name}'
    m = LIB.load_asset(path) if LIB.does_asset_exist(path) else None
    if m:
        return m
    m = TOOLS.create_asset(name, f'{ROOT}/Materials', unreal.Material, unreal.MaterialFactoryNew())
    if glass:
        put(m, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True)
    if coat:
        put(m, shading_model=unreal.MaterialShadingModel.MSM_CLEAR_COAT)
    c = put(MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0), parameter_name='Color', default_value=unreal.LinearColor(.5, .5, .5, 1))
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    want = [('Metallic', 0.0, unreal.MaterialProperty.MP_METALLIC), ('Roughness', .5, unreal.MaterialProperty.MP_ROUGHNESS)] + ([('Opacity', .3, unreal.MaterialProperty.MP_OPACITY)] if glass else [])
    for i, (n, v, to) in enumerate(want):
        MEL.connect_material_property(put(MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 200 + 120 * i), parameter_name=n, default_value=v), '', to)
    if glow:
        g = put(MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 520), parameter_name='Glow', default_value=unreal.LinearColor(0, 0, 0, 1))
        MEL.connect_material_property(g, '', unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    LIB.save_loaded_asset(m)
    return m


def materials(defs):
    plain, glass, coat, glow = master('M_Twin'), master('M_TwinGlass', glass=True), master('M_TwinPaint', coat=True), master('M_TwinGlow', glow=True)
    out = {}
    for k, d in defs.items():
        path = f'{ROOT}/Materials/MI_{k}'
        i = LIB.load_asset(path) if LIB.does_asset_exist(path) else TOOLS.create_asset(f'MI_{k}', f'{ROOT}/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(i, glass if 'alpha' in d else coat if 'coat' in d else glow if 'glow' in d else plain)
        MEL.set_material_instance_vector_parameter_value(i, 'Color', unreal.LinearColor(*d['c'], 1))
        MEL.set_material_instance_scalar_parameter_value(i, 'Metallic', d['m'])
        MEL.set_material_instance_scalar_parameter_value(i, 'Roughness', d['r'])
        if 'glow' in d:
            MEL.set_material_instance_vector_parameter_value(i, 'Glow', unreal.LinearColor(*(x * d['glow'] for x in d['c']), 1))
        if 'alpha' in d:
            MEL.set_material_instance_scalar_parameter_value(i, 'Opacity', d['alpha'])
        MEL.update_material_instance(i)
        LIB.save_loaded_asset(i)
        out[k] = i
    return out


def exact(sm, clear):
    """Nanite for solid parts, but without its two shortcuts: no triangle is dropped and positions are kept to 1/1024 cm. Clear parts cannot use Nanite."""
    s = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    n = put(s.get_nanite_settings(sm), enabled=not clear, position_precision=10, keep_percent_triangles=1.0, trim_relative_error=0.0, generate_fallback=unreal.NaniteGenerateFallback.ENABLED,
            fallback_target=unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=1.0)
    s.set_nanite_settings(sm, n, True)


def card(sm, p):
    """What backs this part, written into the asset itself"""
    c = {'Twin.Id': p['id'], 'Twin.Name': p['name'], 'Twin.Group': p['group'], 'Twin.Source': p['source'], 'Twin.About': p['about'], 'Twin.Note': p['note'], 'Twin.Volume_cm3': p['vol'],
         'Twin.Inspection': p.get('verdict', ''), 'Twin.Sizes': json.dumps(p['sizes'], ensure_ascii=False)}
    for k, v in c.items():
        LIB.set_metadata_tag(sm, k, str(v))


def dress(parts, have, mats, clear):
    for p in parts:
        sm = have[p['mesh']]
        names = [str(q.get_editor_property('material_slot_name')).lower() for q in sm.get_editor_property('static_materials')]
        for i, n in enumerate(names):
            k = next((m for m in p['mats'] if m.lower() == n), p['mats'][i] if len(names) == len(p['mats']) else None)
            if k:
                sm.set_material(i, mats[k])
        exact(sm, any(m in clear for m in p['mats']))
        card(sm, p)
        LIB.save_loaded_asset(sm)


def light(floor):
    E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    sun = E.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 600), unreal.Rotator(roll=0, pitch=-48, yaw=-130))
    sun.set_actor_label('Sun')
    sun.get_component_by_class(unreal.DirectionalLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)
    E.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0)).set_actor_label('Sky')
    sky = E.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 400))
    sky.set_actor_label('Sky light')
    c = sky.get_component_by_class(unreal.SkyLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)                                     # a sky light that captures the sky as it goes has to be movable
    put(c, real_time_capture=True)
    if floor:
        f = E.spawn_actor_from_object(LIB.load_asset('/Engine/BasicShapes/Plane'), unreal.Vector(150, 0, 0))
        f.set_actor_scale3d(unreal.Vector(30, 30, 1))
        f.set_actor_label('Floor')


def level(name, parts, have, floor):
    L = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    path = f'{ROOT}/Maps/{name}'
    if LIB.does_asset_exist(path):
        L.load_level(path)
        E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        E.destroy_actors([a for a in E.get_all_level_actors() if 'Twin' in [str(t) for t in a.tags] or a.get_actor_label() in ('Sun', 'Sky', 'Sky light', 'Floor')])
    else:
        L.new_level(path)
    E = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    light(floor)
    for p, row in parts:
        for i, t in enumerate(row['at']):
            a = E.spawn_actor_from_object(have[(p['file'], p['mesh'])], unreal.Vector(*t[:3]), unreal.Quat(*t[3:]).rotator())
            a.set_actor_label(p['id'] if len(row['at']) == 1 else f"{p['id']}.{i + 1}")
            a.set_folder_path(row['group'])
            put(a, tags=['Twin', p['id']])
            a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    L.save_current_level()


def main():
    twin = load()
    parts, clear = twin['parts'], {k for k, d in twin['materials'].items() if 'alpha' in d}
    have, lost = {}, []
    with unreal.ScopedSlowTask(len(twin['files']) * 2 + 2, 'Building the twin') as job:
        job.make_dialog(True)
        job.enter_progress_frame(1, 'Materials')
        mats = materials(twin['materials'])
        for file in twin['files']:
            job.enter_progress_frame(1, f'Importing {file}')
            need = sorted({p['mesh'] for p in parts if p['file'] == file})
            got = meshes(file)
            if any(not find(got, m, file) for m in need):
                for way in (separate(), None):                                       # with our settings; if Epic has moved them, with the engine's own
                    bring(file, way)
                    got = meshes(file)
                    if all(find(got, m, file) for m in need):
                        break
            for m in need:
                a = find(got, m, file)
                if a:
                    have[(file, m)] = a
                else:
                    lost.append(f'{file}: {m}')
            job.enter_progress_frame(1, f'Finishing {file}')
            seen = {}
            for p in parts:
                if p['file'] == file and (file, p['mesh']) in have:
                    seen.setdefault(p['mesh'], p)
            dress(seen.values(), {m: have[(file, m)] for m in seen}, mats, clear)
        job.enter_progress_frame(1, 'Levels')
        for name, rows in twin['levels'].items():
            level(name, [(parts[r['part']], r) for r in rows if (parts[r['part']]['file'], parts[r['part']]['mesh']) in have], have, name == 'Van')
    unreal.log(f"Twin: {len(have)} of {sum(twin['files'].values())} shapes imported.")
    if lost:
        unreal.log_error('Twin: these shapes did not arrive: ' + ', '.join(lost[:60]))
    unreal.log('Twin: now run twin_measure.py')


if __name__ == '__main__':
    main()
