"""Run inside the Unreal editor: Tools > Execute Python Script. Brings the exported guitar and tools into /Game/Kobo."""
import os
import unreal
root = os.path.normpath(os.path.join(unreal.Paths.project_dir(), '..', 'cad'))
tasks = []
for name in ('guitar.glb', 'tools.glb'):
    t = unreal.AssetImportTask()
    t.filename, t.destination_path = os.path.join(root, name), '/Game/Kobo/' + name.split('.')[0].title()
    t.automated, t.save, t.replace_existing = True, True, True
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks: unreal.log(f'{t.filename}: {len(t.imported_object_paths)} assets')
