"""The zip for the owner's PC: python unreal/package.py [OUT.zip]        (default: blender/cache/SiennaTwin.zip)

Everything of unreal/SiennaTwin that git keeps, plus the shapes in Import/. Checked before it is called done: every file the scripts ask for is there, the batch file has Windows line ends,
the zip opens again whole, and nothing in it names a person or a folder of the computer it was made on."""
import json, re, subprocess, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TWIN, OUT = HERE / 'SiennaTwin', Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / 'blender' / 'cache' / 'SiennaTwin.zip'
kept = [HERE / f for f in subprocess.run(['git', 'ls-files', 'SiennaTwin'], cwd=HERE, capture_output=True, text=True, check=True).stdout.split('\n') if f]
shapes = sorted(f for f in (TWIN / 'Import').rglob('*') if f.is_file())
twin, paint = (json.loads((TWIN / 'Import' / f).read_text(encoding='utf-8')) for f in ('twin.json', 'paint.json'))
need = {*twin['files'], *twin['garage']['files'], *twin['shop']['files'], 'paint.glb', 'paint_body.glb', *(f'Sounds/{s}.wav' for s in twin['shop']['sounds'])}
have = {str(f.relative_to(TWIN / 'Import')) for f in shapes}
assert need <= have, f'missing in Import: {sorted(need - have)}'
assert paint and b'\r\n' in (TWIN / 'BUILD_TWIN.bat').read_bytes() and not re.search(rb'(?<!\r)\n', (TWIN / 'BUILD_TWIN.bat').read_bytes()), 'the batch file needs Windows line ends'
private = re.compile(rb'/home/|/root/|/tmp/claude|scratchpad|[\w.]+@(?!example)[\w-]+\.(?:com|net|org|edu)')
for f in kept + shapes:
    if f.suffix in ('.py', '.md', '.json', '.bat', '.ini', '.uproject') or f.name == '.gitignore':
        hit = private.search(f.read_bytes())
        assert not hit, f'{f.name} holds {hit[0][:60]}'
OUT.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in sorted(kept + shapes):
        z.write(f, Path('SiennaTwin') / f.relative_to(TWIN))
with zipfile.ZipFile(OUT) as z:
    assert z.testzip() is None
    n = len(z.namelist())
print(f'{OUT.name}: {n} files, {OUT.stat().st_size / 1e6:.1f} MB, opens whole, nothing private in it')
