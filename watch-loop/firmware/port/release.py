# Says what the files in release/ were built from. Usage: release.py <source hash> <ST headers> <Arm headers>
import subprocess, sys
def run(*a): return subprocess.run(a, capture_output=True, text=True).stdout.strip()
changed = run('git', 'status', '--porcelain', '--', 'core', 'port', 'Makefile')
print(f"""Source hash  {sys.argv[1]}
             The first 12 digits of the sha256 of core/*.c, core/*.h, port/*.c, port/*.h and port/flash.ld, in that order.
             The watch prints it on the serial line when it starts. `make release-check` builds again and compares.
Commit       {run('git', 'rev-parse', 'HEAD')}{', plus changes that were not committed yet. Trust the source hash' if changed else ''}
Compiler     {run('arm-none-eabi-gcc', '--version').splitlines()[0]}
ST headers   cmsis-device-u0 {run('git', '-C', sys.argv[2], 'rev-parse', '--short', 'HEAD')}
Arm headers  CMSIS_6 {run('git', '-C', sys.argv[3], 'rev-parse', '--short', 'HEAD')}""")
