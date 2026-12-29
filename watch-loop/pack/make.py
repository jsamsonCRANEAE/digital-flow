"""Collects every file a builder needs into one zip, in the order they are used: python3 pack/make.py [folder to write to]"""
import hashlib, pathlib, sys, zipfile
R = pathlib.Path(__file__).parent.parent; out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else R / 'pack' / 'out'); out.mkdir(parents=True, exist_ok=True)
START = """# Start here

This is everything needed to build one e-ink watch. **Nobody has built it yet.** It is checked by calculation, by tests on a computer and by reviewers who did not design it, but not by a real board or a real case. That is why it goes in stages, and each stage ends in a test.

Open `build-book.html` in a browser first. It has the steps in order, with tick boxes, and says when to stop.

| Folder | Use it when | What is in it |
|---|---|---|
| 1-on-your-desk | Now | The program for the ready-made test board, how to load it, and a copy of the page your phone uses to set the watch |
| 2-print-in-plastic | The desk watch works | The whole case for a 3D printer, and the paper check for the circuit board |
| 3-circuit-board | The plastic case fits and the paper check passes | Files to order the board, the circuit drawing, the first-power sheet, the program. At the end of this stage you have a working watch |
| 4-steel-case | You have worn the plastic watch for 30 days and still want it | Cutting files, 17 drawings, printed helpers, the full guide |

`parts-list.xlsx` is every part and price in one place.

**Four rules.**

1. Order nothing for a stage until the one before it has passed.
2. Never plug the display in or out with the power on, or before you have emptied its supply. `bringup.md` shows how.
3. **Never connect a supply to a board with a coin cell in it.** A lithium coin cell must never be charged: it can burst.
4. Never put the electronics in a steel case that has not passed its water test empty.
"""
FILES = {'build-book.html': 'book/index.html', 'parts-list.xlsx': 'bom/watch_bom.xlsx', 'img': ['book/img/hero.jpg'],
  '1-on-your-desk': ['firmware/release/watch_bench.bin', 'firmware/release/watch_bench.hex', 'firmware/release/README.md', 'proto/set.html'],
  '2-print-in-plastic': ['mechanical/print/plastic_*.stl', 'mechanical/print/cell_ring.stl', 'mechanical/print/motor_spacers.stl', 'cad/drawings/13_cell_ring_spacer_and_pads.pdf', 'electronics/order/print_check.pdf', 'cad/drawings/17_putting_the_board_in.pdf'],
  '3-circuit-board': ['electronics/order/*', 'electronics/bringup.md', 'electronics/out/schematic_pages.pdf', 'electronics/out/board.step', 'firmware/release/watch_board.bin', 'firmware/release/watch_board.hex'],
  '4-steel-case': ['mechanical/ASSEMBLY.md', 'mechanical/parts.csv', 'mechanical/tools.csv', 'cad/drawings/00_all_sheets.pdf'],
  '4-steel-case/cut': ['mechanical/order/*.dxf', 'mechanical/order/order.csv'],
  '4-steel-case/print-helpers': ['mechanical/print/[!p]*.stl']}
z = out / 'watch-build-pack.zip'; n = 0
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    def put(name, data): f.writestr(zipfile.ZipInfo('watch-build-pack/' + name, (2026, 12, 28, 12, 0, 0)), data, zipfile.ZIP_DEFLATED)      # a fixed date, so the same files always make the same zip
    put('START-HERE.md', START)
    for to, src in FILES.items():
        for pat in [src] if isinstance(src, str) else src:
            got = sorted(p for p in R.glob(pat) if p.is_file()); assert got, 'nothing found for ' + pat
            for p in got: put(to if isinstance(src, str) else f'{to}/{p.name}', p.read_bytes()); n += 1
print(z, n + 1, 'files,', round(z.stat().st_size / 1e6, 2), 'MB', hashlib.sha256(z.read_bytes()).hexdigest()[:12])
