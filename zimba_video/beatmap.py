# -*- coding: utf-8 -*-
"""Phonk müziğini 35 sn'ye vuruşa hizalı uzatır, kick zamanlarını ve vuruş ızgarasını kicks.json'a yazar."""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.signal import butter, find_peaks, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
DUR = 35.0


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def onset(x):
    m = x.mean(1)
    lo = sosfilt(butter(4, [35, 110], 'band', fs=SR, output='sos'), m)
    hop = 128
    n = len(lo) // hop
    e = np.sqrt(np.mean(lo[:n * hop].reshape(n, hop) ** 2, 1))
    on = np.maximum(0, np.diff(e, prepend=0))
    return on / on.max(), np.arange(n) * hop / SR


def grid_fit(on, tt, lim):
    m = tt < lim
    best = None
    for p in np.linspace(0.40, 0.50, 2000):
        z = np.sum(on[m] * np.exp(2j * np.pi * tt[m] / p))
        if best is None or abs(z) > best[0]:
            best = (abs(z), p, (np.angle(z) / (2 * np.pi) * p) % p)
    return best[1], best[2]


x = load(os.path.join(HERE, 'sfx', sys.argv[1] if len(sys.argv) > 1 else 'phonk_chip.mp3'))
on, tt = onset(x)
P, PH = grid_fit(on, tt, 29.5)
print('periyot %.4f bpm %.2f faz %.3f' % (P, 60 / P, PH))
bar = 4 * P
# müziğin bittiği yerden önceki son ölçü başı
e = np.sqrt(np.mean(x.reshape(-1, 441, 2)[:, :, :].mean(2) ** 2, 1))
end_i = np.nonzero(e > 0.3 * np.median(e[:2000]))[0][-1] * 441 / SR
cut = PH + np.floor((min(end_i, 29.6) - PH) / bar) * bar
src = PH + bar * 0      # döngü kaynağı: ilk ölçü başı
need = DUR - cut
out = np.zeros((int(DUR * SR), 2))
a = int(cut * SR)
out[:a] = x[:a]
seg = x[int(src * SR):int(src * SR) + int(need * SR) + 1]
xf = int(0.02 * SR)
r = np.linspace(0, 1, xf)[:, None]
out[a - xf:a] = out[a - xf:a] * (1 - r) + x[int(src * SR) - xf:int(src * SR)] * r if src * SR > xf else out[a - xf:a]
out[a:a + len(seg)] = seg[:len(out) - a]
print('kesme %.3f, döngü %.3f..' % (cut, src))
out /= np.max(np.abs(out)) + 1e-9
np.save(os.path.join(HERE, 'sfx', 'phonk_35.npy'), out.astype(np.float32))
beats = [float(PH + i * P) for i in range(int(DUR / P) + 2)]
beats = [b for b in beats if b < cut - 1e-3] + [float(cut + i * P) for i in range(int(need / P) + 2)]
beats = [b for b in beats if b < DUR]
on2, tt2 = onset(out)
hop_t = tt2[1]
st = []
for b in beats:
    i = int(b / hop_t)
    st.append(float(on2[max(0, i - 4):i + 5].max()))
st = np.array(st)
st = np.clip(st / np.percentile(st, 80), 0.35, 1.0)
k2, s2 = np.array(beats), st
json.dump({'kicks': [float(v) for v in k2], 'strength': [float(v) for v in s2], 'period': P, 'phase': PH,
           'beats': beats, 'cut': float(cut)}, open(os.path.join(HERE, 'kicks.json'), 'w'))
print('kick', len(k2))
