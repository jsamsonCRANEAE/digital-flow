"""How the assemblies come off the complete engine: order, direction, and what each move is called. Filled from data/engine/engine.json."""
from kit import V

# id: (order, how far it moves in the exploded view of the whole engine (m), what to do)
ORDER = []


def off(id, move, do, back='', src=''):
    ORDER.append(dict(asm=id, out=[float(x) for x in move], do=do, back=back, src=src))
