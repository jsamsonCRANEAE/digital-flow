"""Cut the raw recordings Swell's instruments are made from and write them into index.html as one Opus file.

    python tape.py <folder holding vcsl, sonic-pi and glass checkouts>

Nothing here changes how a recording sounds: a piece is chosen, its rumble is filtered off, and it is brought to one level.
Everything creative happens in the page (see CAST in index.html). All sources are CC0. Needs numpy, scipy, soundfile and ffmpeg.
"""
import base64, json, pathlib, re, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt

R = pathlib.Path(sys.argv[1]); SR = 48000
I, M, A, C = 'Idiophones', 'Membranophones', 'Aerophones', 'Chordophones'
S = f'vcsl/{I}/Struck Idiophones'; D = f'vcsl/{M}/Struck Membranophones'; K = f'vcsl/{I}/Plucked Idiophones/Kalimba, Kenya/Mbira6_Normal_MainSpirit_'
P = f'vcsl/{C}/Zithers/Psaltery, Bowed and Plucked/Pluck/BowedPsaltery_'; T = f'vcsl/{C}/Zithers/Dan Tranh'; G = f'vcsl/{I}/Friction Idiophones/Wine Glasses/Sustains/Fast/'
# name: file, start, seconds, rough pitch in Hz (0: none), rumble filter in Hz
CUTS = {
 'rub1': (G+'glass1_D#4_Fast_1_main.wav', 2, 6.2, 634, 250), 'rub2': (G+'glass2_F#4_Fast_1_Main.wav', 11, 6.2, 736, 300), 'rub3': (G+'glass4_D5_Fast_1_Main.wav', 1, 5, 1182, 450),
 'bow1': (S+'/Suspended Cymbal 1/susCymb1_bow_20.wav', 1.9, 3.4, 1263, 200), 'bow2': (S+'/Suspended Cymbal 1/susCymb1_bow_17.wav', .9, 4.2, 737, 200),
 'didge': (f'vcsl/{A}/Lip Aerophones/Didgeridoo/Didgeridoo1_Sus8_Main.wav', .3, 13.3, 71.3, 40), 'bark': (f'vcsl/{A}/Lip Aerophones/Didgeridoo/Didgeridoo1_Bark1_Main_rr3.wav', 0, .5, 0, 40),
 'sea': (f'vcsl/{M}/Other Membranophones/Ocean Drum/OceanDrum_Sus_3_Mid.wav', 1, 12.5, 0, 120),
 'trem1': (T+'/Tremolo/C#2_Trem_1.wav', .3, 3.4, 138, 60), 'trem2': (T+'/Tremolo/G#2_Trem_1.wav', .3, 3.7, 207, 80), 'trem3': (T+'/Tremolo/D#3_Trem_1.wav', .3, 4.5, 312, 120), 'trem4': (T+'/Tremolo/B3_Trem_1.wav', .3, 3.6, 493, 200),
 'thumb1': (K+'B2_k8_vl3_rr2.wav', 0, 3, 245.9, 90), 'thumb2': (K+'D#3_k9_vl3_rr2.wav', 0, 3, 312.7, 120), 'thumb3': (K+'G#3_k11_vl3_rr2.wav', 0, 3, 425.9, 160), 'thumb4': (K+'F#4_k14_vl3_rr2.wav', 0, 2.2, 755.7, 250),
 'wire1': (P+'A#3_Main_Pluck_rr1.wav', 0, 3.2, 465.8, 200), 'wire2': (P+'E4_Main_Pluck_rr2.wav', 0, 3, 658.3, 300), 'wire3': (P+'C5_Main_Pluck_rr1.wav', 0, 2.8, 1046.2, 400), 'wire4': (P+'F#5_Main_Pluck_rr3.wav', 0, 2, 1478.2, 600),
 'anvil1': (S+'/Anvil/Anvil_Hit1_v2_rr1_Mid.wav', 0, 1, 0, 200), 'anvil2': (S+'/Anvil/Anvil_Hit3_v3_rr1_Mid.wav', 0, .9, 0, 200),
 'brake1': (S+'/Brake Drum/BrakeDrum1_Susp_v1_rr1_Mid.wav', 0, 1.8, 637, 150), 'brake2': (S+'/Brake Drum/BrakeDrum1_Hammer_v2_rr1_Mid.wav', 0, .8, 0, 200), 'brake3': (S+'/Brake Drum/BrakeDrum2_Hammer3_v3_rr1_Mid.wav', 0, .7, 0, 200),
 'gong': (S+'/Gong 1/gong_mf.wav', 0, 9, 142.7, 60), 'scrape': (S+'/Gong 1/gong_scrape_mf.wav', 0, 5.5, 0, 100),
 'bell1': (S+'/Hand Bells, Nepalese/HB_1.wav', 0, 2.2, 1099.2, 500), 'bell2': (S+'/Hand Bells, Nepalese/HB_3.wav', 0, 1.8, 1924, 700),
 'tree1': (S+'/Bell Tree/Individual/BellTree_Hit_C5_rr1_Mid.wav', 0, 1.8, 2320.5, 900), 'tree2': (S+'/Bell Tree/Individual/BellTree_Hit_A#5_rr1_Mid.wav', 0, 1.6, 4065, 1200),
 'flex': (S+'/Flexatone/flexatone_long.wav', .3, 4.6, 0, 700), 'harp': (T+'/FX/FX_03.wav', 0, 7, 0, 90), 'door': ('sonic-pi/etc/samples/perc_door.flac', 0, 2.3, 0, 40),
 'hide1': (D+'/Bass Drum 1/BDrumNew_hit_v7_rr1_Sum.wav', 0, .9, 0, 28), 'hide2': (D+'/Bass Drum 1/BDrumNew_hit_v5_rr1_Sum.wav', 0, .9, 0, 28),
 'skin1': (D+'/Frame Drum/HDrumS_HitMuted_v3_rr1_Sum.wav', 0, .5, 0, 60), 'skin2': (D+'/Frame Drum/HDrumL_Hit_v3_rr2_Sum.wav', 0, .9, 0, 45),
 'bead1': (S+'/Cabasa/Cabasa1_Hit_rr1_Mid.wav', 0, .35, 0, 900), 'bead2': (S+'/Cabasa/Cabasa1_Rub_v2_rr2_Mid.wav', 0, .4, 0, 900), 'sleigh': (S+'/Sleigh Bells/Sleighbells_Hit_rr1_Mid.wav', 0, .9, 0, 900),
 'log1': (S+'/Slit Drum/LogDrumLo_MedM_v3_rr1_Sum.wav', 0, .9, 0, 60), 'log2': (S+'/Slit Drum/LogDrumHi_MedM_v3_rr1_Sum.wav', 0, .8, 0, 80),
 'tap1': ('glass/samples/B4_01.flac', 0, 1.4, 494, 200), 'tap2': ('glass/samples/A5_01.flac', 0, 1.2, 880, 300)}
if __name__ == '__main__':
    def pitch(x, near, h):
        """The pitch that best explains the first h overtones together. A wobbling tone counts at the middle of its wobble."""
        n = 2**19; p = np.abs(np.fft.rfft(x[:n]*np.hanning(len(x[:n])), n))**2; c = np.concatenate([[0], np.cumsum(p)]); f = near*2**(np.arange(-50, 51)/1200)
        band = lambda f, w: c[np.clip((f*2**(w/1200)*n/SR).astype(int), 0, len(p))] - c[np.clip((f*2**(-w/1200)*n/SR).astype(int), 0, len(p))]
        t = sum(band(f*k, 12)/band(np.array([near*k]), 60)[0] for k in range(1, h+1) if band(np.array([near*k]), 60)[0] > p.sum()*1e-4); return round(float((f*t**4).sum()/(t**4).sum()), 2)
    w = sys.argv[2] if len(sys.argv) > 2 else '/tmp/swell-tape.wav'; out, idx, at = [], {}, 0
    for k, (f, a, d, hz, hp) in CUTS.items():
        x, sr = sf.read(R/f, always_2d=True); ch = x.shape[1]; x = x.mean(1)
        if sr != SR: x = resample_poly(x, SR, sr)
        x = sosfiltfilt(butter(3, hp, 'high', fs=SR, output='sos'), x)
        if a == 0:  # a struck sound begins at its first hit
            e = np.abs(x); a = max(0, int(np.argmax(e > e.max()*.06)) - 60)/SR
        x = x[int(a*SR):int((a+d)*SR)].copy(); n = min(len(x)//4, int(.03*SR)); x[-n:] *= np.cos(np.linspace(0, np.pi/2, n))**2
        if a > .2: x[:240] *= np.linspace(0, 1, 240)
        x *= .8/np.abs(x).max(); idx[k] = [at, len(x), pitch(x, hz, 8 if k[:4] in ('trem', 'didg', 'bow1') else 1) if hz else 0]; out += [x, np.zeros(960)]; at += len(x)+960
    y = np.concatenate(out); sf.write(w, y, SR, subtype='FLOAT'); o = str(pathlib.Path(w).with_suffix('.webm'))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libopus', '-b:a', '96k', '-vbr', 'on', '-application', 'audio', o], check=True)
    b = pathlib.Path(o).read_bytes(); print(f'{len(y)/SR:.0f} s, {len(b)/1e6:.2f} MB'); print(json.dumps(idx))
    page = pathlib.Path(__file__).parent.parent/'index.html'; s = page.read_text()
    if '<script type="text/plain" id="tape"' in s:
        s = re.sub(r'<script type="text/plain" id="tape"[^>]*>[^<]*</script>', lambda _: f'<script type="text/plain" id="tape" data-cuts="{json.dumps(idx, separators=(",", ":")).replace(chr(34), "&quot;")}">{base64.b64encode(b).decode()}</script>', s); page.write_text(s)
