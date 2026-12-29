"""Puts two finished boards side by side in the frame that JLCPCB's Standard assembly line needs, and writes panel.kicad_pcb. Called by build.py.
Both boards are copied from watch.kicad_pcb, copper and all. The second one's parts and nets have PANEL['add'] added to their number or a tail on their name, so that nothing appears twice."""
import math, re
import pcbnew
import board, lib
from board import at, mm, xy, tab_box, poly_box, outline_poly
from parts import BOARD, PANEL, TABS, THICK, OX, OY

FILE = lib.HERE / 'panel.kicad_pcb'
MID = (PANEL['step'] / 2, PANEL['y_mid'])                                         # the panel's middle, in the first board's own x and y
W, H = PANEL['size']; LEFT, RIGHT, LOW, TOP = MID[0] - W / 2, MID[0] + W / 2, MID[1] - H / 2, MID[1] + H / 2
RAIL = dict(side=(W - 4 * PANEL['gap'] - 2 * 32) / 3, long=(H - 2 * PANEL['gap'] - (BOARD['top'] - BOARD['bottom'])) / 2)
MARKS = [(LEFT + 12, LOW + PANEL['mark_at']), (RIGHT - 12, LOW + PANEL['mark_at']), (LEFT + 12, TOP - PANEL['mark_at'])]      # three, so it cannot go in the wrong way round
TOOLS = [(x, y) for x in (LEFT + 5, RIGHT - 5) for y in (LOW + PANEL['mark_at'], TOP - PANEL['mark_at'])]


def second(ref): m = re.fullmatch(r'([A-Z]+)(\d+)', ref); return f"{m[1]}{int(m[2]) + PANEL['add']}"      # C1 becomes C201


def tabs():
    """Every tab: a tall box or a wide box across a gap, and the row of holes where it is cut off."""
    out = []
    for n, dx in enumerate((0, PANEL['step'])):
        for side, mid, wide, r in TABS:
            o, i, h = BOARD, PANEL['inset'], wide / 2 + r; k = int((2 * h - .1 - PANEL['bite']) / PANEL['pitch']) + 1; row = [mid + (j - (k - 1) / 2) * PANEL['pitch'] for j in range(k)]
            holes = [(u + dx, o['top'] - i) for u in row] if side == 'top' else [((o['left'] + i if side == 'left' else o['right'] - i) + dx, u) for u in row]
            out.append(dict(board=n, side=side, r=r, box=[v + (dx if q % 2 == 0 else 0) for q, v in enumerate(tab_box(side, mid, wide, r, PANEL['gap'], 0))], holes=holes))
    return out


def cutouts(b):
    """What the router removes: a 2 mm gap round each board, less its tabs, with rounded ends."""
    g = PANEL['gap']; o = BOARD; fast = pcbnew.SHAPE_POLY_SET.PM_FAST; p = pcbnew.SHAPE_POLY_SET()
    for dx in (0, PANEL['step']):
        one = outline_poly(b); one.Move(pcbnew.VECTOR2I(mm(dx), 0)); q = poly_box(o['left'] - g + 1 + dx, o['bottom'] - g + 1, o['right'] + g - 1 + dx, o['top'] + g - 1); q.Inflate(mm(1), 32); q.BooleanSubtract(one, fast); p.BooleanAdd(q, fast)
    for t in tabs(): x0, y0, x1, y1 = t['box']; p.BooleanSubtract(poly_box(x0 - .001, y0 - .001, x1 + .001, y1 + .001), fast)
    for t in tabs():                                                   # round the ends off again: a bar with rounded edges across the gap at each side of the tab
        x0, y0, x1, y1 = t['box']; r = t['r']; flat = t['side'] == 'top'; long = (y1 - y0) if flat else (x1 - x0)
        for s, e in (((x0, y0), 1), ((x1, y0), -1)) if flat else (((x0, y0), 1), ((x0, y1), -1)):
            half = long / 2; c = pcbnew.SHAPE_POLY_SET(); c.NewOutline(); mx, my = (s[0], y0 + half) if flat else (x0 + half, s[1]); n = 16
            pts = [(r * math.sin(a * math.pi / 2 / n), half - r + r * math.cos(a * math.pi / 2 / n)) for a in range(n + 1)] + [(r * math.cos(a * math.pi / 2 / n), -(half - r) - r * math.sin(a * math.pi / 2 / n)) for a in range(n + 1)]
            pts = [(-.3, half)] + pts + [(-.3, -half)]                 # (how far into the tab, along the gap)
            for u, v in pts: c.Append(at(mx + e * u, my + v) if flat else at(mx + v, my + e * u))
            p.BooleanAdd(c, fast)
    p.Simplify(fast); return p


def make():
    src = pcbnew.LoadBoard(str(board.PCB)); b = pcbnew.BOARD(); b.SetCopperLayerCount(board.LAYERS); b.GetDesignSettings().SetBoardThickness(mm(THICK)); b.SetFileName(str(FILE)); board.project('panel'); nets = {}
    names = sorted({str(n) for n in src.GetNetsByName() if str(n)})
    for tail in ('', '_2'):
        for n in names: nets[n + tail] = pcbnew.NETINFO_ITEM(b, n + tail, len(nets) + 1); b.Add(nets[n + tail])
    for tail, dx in (('', 0), ('_2', PANEL['step'])):
        by = pcbnew.VECTOR2I(mm(dx), 0)
        def put(i):
            c = i.Duplicate(); c = c.Cast() if hasattr(c, 'Cast') else c; b.Add(c); c.Move(by); return c
        for f in src.GetFootprints():
            c = put(f)
            for q, old in zip(c.Pads(), f.Pads()): q.SetNet(nets[old.GetNetname() + tail] if old.GetNetname() else b.FindNet(0))
            if tail: c.SetReference(second(f.GetReference()))
        for t in list(src.GetTracks()) + list(src.Zones()):
            c = put(t)
            if t.GetNetname(): c.SetNet(nets[t.GetNetname() + tail])
        for d in src.GetDrawings():
            if d.GetLayer() != pcbnew.Edge_Cuts: put(d)
    def line(p, q): s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(p); s.SetEnd(q); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(.05)); b.Add(s)
    frame = poly_box(LEFT + 1, LOW + 1, RIGHT - 1, TOP - 1); frame.Inflate(mm(1), 32); cut = cutouts(src)
    for o in [frame.Outline(0)] + [cut.Outline(i) for i in range(cut.OutlineCount())]:
        pts = [o.CPoint(i) for i in range(o.PointCount())]
        for p, q in zip(pts, pts[1:] + pts[:1]): line(p, q)
    def holes(name, pts, d, kind):
        f = pcbnew.FOOTPRINT(b); f.SetReference(name); f.SetPosition(at(*pts[0])); f.Reference().SetVisible(False); f.Value().SetVisible(False); f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
        for p in pts:
            q = pcbnew.PAD(f); q.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            if kind == 'hole': q.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); q.SetSize(pcbnew.VECTOR2I(mm(d), mm(d))); q.SetDrillSize(pcbnew.VECTOR2I(mm(d), mm(d))); q.SetLayerSet(q.UnplatedHoleMask())
            else: q.SetAttribute(pcbnew.PAD_ATTRIB_SMD); q.SetSize(pcbnew.VECTOR2I(mm(d), mm(d))); q.SetLocalSolderMaskMargin(mm(.5)); s = pcbnew.LSET(); s.AddLayer(kind[0]); s.AddLayer(kind[1]); q.SetLayerSet(s)
            q.SetPosition(at(*p)); q.SetPos0(q.GetPosition() - f.GetPosition()); f.Add(q)
        b.Add(f)
    for n, t in enumerate(tabs(), 1): holes(f'BITE{n}', t['holes'], PANEL['bite'], 'hole')
    holes('TOOL', TOOLS, PANEL['tool'], 'hole'); holes('MARKB', MARKS, PANEL['mark'], (pcbnew.B_Cu, pcbnew.B_Mask)); holes('MARKF', MARKS, PANEL['mark'], (pcbnew.F_Cu, pcbnew.F_Mask))
    y = TOP - 9.5; board.letter(b, 'PANEL OF 2, WATCH B   0.8 mm', MID[0], y, 1.6); board.letter(b, 'JLCJLCJLCJLC', MID[0], LOW + 9.5, 1.2); board.letter(b, 'C1 TO U7', 0, TOP - 12.7, 1.2); board.letter(b, 'C201 TO U207', PANEL['step'], TOP - 12.7, 1.2)
    b.GetAreaCount(); pcbnew.SaveBoard(str(FILE), b, True); board.stack(FILE); b = pcbnew.LoadBoard(str(FILE)); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(str(FILE), b, True); return b


if __name__ == '__main__': make(); print(f'{FILE.name}: {W:g} x {H:g}, long rails {RAIL["long"]:.2f}, side rails {RAIL["side"]:.2f}, {sum(len(t["holes"]) for t in tabs())} small holes')
