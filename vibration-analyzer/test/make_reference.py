"""Writes test/reference.json: answers from SciPy/NumPy for the same inputs the JavaScript tests use.
Needs: pip install numpy scipy pyuff. Only needed when a reference case changes."""
import json, os, numpy as np
from scipy import signal, stats, special, io
here = os.path.dirname(os.path.abspath(__file__)); fx = os.path.join(here, 'fixtures')
rng = np.random.default_rng(7); fs = 4096.0; n = 40000
# correlated two-channel record stored as float32 so both sides read identical numbers
e = rng.standard_normal(n + 200); b, a = signal.butter(2, [30 / (fs / 2), 900 / (fs / 2)], 'band'); x = signal.lfilter(b, a, e)[200:]
wn, z = 2 * np.pi * 212.0, 1 / 30.0
bz, az = signal.bilinear([2 * z * wn, wn**2], [1, 2 * z * wn, wn**2], fs); y = signal.lfilter(bz, az, x) + 0.02 * rng.standard_normal(n); y = np.where(np.arange(n) % 4001 == 0, y * 4, y)
d = np.stack([x, y]).astype('<f4'); d.T.tofile(os.path.join(fx, 'two_channel.f32')); x, y = d.astype(float); r = {'fs': fs, 'welch': {}}
for w in ('hann', 'hamming', 'blackman', 'blackmanharris', 'flattop', 'boxcar'):
    f, p = signal.welch(x, fs, w, 1024, 512, detrend='constant'); r['welch'][w] = p[::8].tolist()
_, p = signal.welch(y, fs, 'hann', 2048, 1536); r['welch75'] = p[::16].tolist()
f, c = signal.csd(x, y, fs, 'hann', 1024, 512); r['csd_re'] = c.real[::8].tolist(); r['csd_im'] = c.imag[::8].tolist()
r['coh'] = signal.coherence(x, y, fs, 'hann', 1024, 512)[1][::8].tolist()
r['stats'] = [[v.mean(), v.std(), stats.skew(v), stats.kurtosis(v, fisher=False), abs(v - v.mean()).max()] for v in (x, y)]
r['chi2'] = [[k, q, stats.chi2.ppf(q, k)] for k in (2, 10, 55.5, 120, 400, 2000) for q in (.025, .5, .975)]
r['gammaP'] = [[a, v, special.gammainc(a, v)] for a in (.5, 1, 5, 60, 500) for v in (.1, 1, 5, 55, 520)]
# exact SDOF base-excitation response of a half sine, integrated with a fine ODE step, as an SRS check independent of the filter
def srs_ode(fn, Q, T=0.011, A=10.):
    dt = 1 / 2e6 if fn > 500 else 1 / 4e5; t = np.arange(0, T + 1.5 / fn, dt); u = np.where(t < T, A * np.sin(np.pi * t / T), 0); wn = 2 * np.pi * fn; z = 1 / (2 * Q)
    s = signal.StateSpace([[0, 1], [-wn**2, -2 * z * wn]], [[0], [-1]], [[-wn**2, -2 * z * wn]], [[0]]); _, o, _ = signal.lsim(s, u, t); return abs(o).max()
r['srs'] = [[fn, Q, float(srs_ode(fn, Q))] for fn, Q in ((10, 10), (45, 10), (72, 10), (150, 10), (400, 25), (900, 10))]
# MATLAB 5 files, plain and compressed
data = {'freq': f, 'control': p[:5], 'label1': 'Table Z', 'channel': np.arange(12.).reshape(4, 3), 'i16': np.array([[1, -2, 3]], dtype=np.int16)}
io.savemat(os.path.join(fx, 'v5.mat'), data); io.savemat(os.path.join(fx, 'v5z.mat'), data, do_compression=True)
import pyuff
for name, kind in (('ascii.uff', 'ascii'), ('binary.uff', 'binary')):
    q = os.path.join(fx, name); os.path.exists(q) and os.remove(q); U = pyuff.UFF(q)
    for i, v in enumerate((x[:256], y[:256])):
        U.write_sets({'type': 58, 'func_type': 1, 'rsp_node': i + 1, 'rsp_dir': 3, 'ref_node': 0, 'ref_dir': 0, 'data': v, 'x': np.arange(256) / fs, 'id1': f'Accel {i+1}', 'rsp_ent_name': 'A', 'ref_ent_name': 'B', 'abscissa_spacing': 1, 'binary': 1 if kind == 'binary' else 0, 'ordinate_axis_units_lab': 'G'}, 'add')
r['uff'] = [x[:256].tolist(), y[:256].tolist()]
json.dump(r, open(os.path.join(here, 'reference.json'), 'w'))
