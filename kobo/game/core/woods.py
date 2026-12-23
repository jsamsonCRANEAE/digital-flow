"""Wood properties for the solvers, read from data/. Anything missing is borrowed openly, never silently."""
import json, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data')
_w = {w['id']: w for w in json.load(open(f'{D}/woods.json'))}
_r = {r['id']: r for r in json.load(open(f'{D}/elastic_ratios.json'))['species']}
SOFT = {'sitka_spruce', 'engelmann_spruce', 'red_spruce', 'norway_spruce', 'western_red_cedar', 'ezo_spruce', 'hinoki'}
IDS = list(_w)


def get(i):
    return _w[i]


def elastic(i):
    """Orthotropic constants in Pa. borrowed names the species whose ratios were used when this one has none published."""
    w = _w[i]
    src = i if i in _r else ('sitka_spruce' if i in SOFT else 'honduran_mahogany')
    r = _r[src]
    filled = []

    def v(k):
        x = {**r, **r['poisson']}.get(k)
        if x is None:                   # one gap in a published row: use the mean of the species that have it
            filled.append(k)
            q = [y for z in _r.values() if (y := {**z, **z['poisson']}.get(k)) is not None]
            x = sum(q) / len(q)
        return float(x)
    E = w['E_L_GPa'] * 1e9 * 1.10       # Wood Handbook: bending values include shear, add 10% for the true E_L
    return dict(rho=w['density_kg_m3'], E_L=E, E_R=E * v('E_R_over_E_L'), E_T=E * v('E_T_over_E_L'), G_LR=E * v('G_LR_over_E_L'), G_LT=E * v('G_LT_over_E_L'), G_RT=E * v('G_RT_over_E_L'),
                nu_LR=v('nu_LR'), nu_LT=v('nu_LT'), nu_RT=v('nu_RT'), borrowed=None if src == i else src, filled=filled)
