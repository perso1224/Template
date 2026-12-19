# -*- coding: utf-8 -*-
"""Zımba videosu sesi: ElevenLabs phonk (vuruşa hizalı 35 sn, beatmap.py) + ElevenLabs efektleri."""
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zbt  # noqa: E402

SR = 44100
N = int(zbt.DUR * SR)
tt = np.arange(N) / SR
L = np.zeros(N)
R = np.zeros(N)


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'sfx', name), '-f', 'f32le', '-ac', '2',
                          '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    return a / (np.max(np.abs(a)) + 1e-9)


def peak(a):
    return int(np.argmax(np.abs(a).mean(1))) / SR


def add(sig, t0, g=1.0, pan=0.0):
    i = int(round(t0 * SR))
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    if i < 0:
        sig = sig[-i:]
        i = 0
    if i >= N:
        return
    n = min(len(sig), N - i)
    L[i:i + n] += sig[:n, 0] * g * (1 - max(0, pan))
    R[i:i + n] += sig[:n, 1] * g * (1 + min(0, pan))


def fit(sig, dur):
    n = max(2, int(dur * SR))
    x = np.linspace(0, len(sig) - 1, n)
    return np.stack([np.interp(x, np.arange(len(sig)), sig[:, c]) for c in (0, 1)], 1)


# ----------------------------------------------------------------- phonk
mus = np.load(os.path.join(HERE, 'sfx', 'phonk_35.npy')).astype(np.float64)[:N]
# geçişlerde ve ağır çekim bükülme anında müziği biraz kıs (sidechain gibi), çakışlarda nefes
env = np.ones(N)
for c in zbt.MECH_CYCLES + zbt.DESK_CYCLES:
    i = int(c[1] * SR)
    k = int(0.18 * SR)
    if 0 <= i < N - k:
        env[i:i + k] = np.minimum(env[i:i + k], 0.55 + 0.45 * np.linspace(0, 1, k))
L += mus[:, 0] * env * 0.8
R += mus[:, 1] * env * 0.8

S = {k: load(k + '.mp3') for k in ('staple', 'crunch', 'spring', 'whoosh', 'sparkle', 'clack')}

# çakışlar
for c in zbt.DESK_CYCLES:
    add(S['staple'], c[1] - peak(S['staple']), 0.7)
add(fit(S['crunch'], 4.0), zbt._I - 2.6, 0.7)          # ağır çekim: bacaklar kağıdı deler ve bükülür
add(S['clack'], zbt._I - peak(S['clack']), 0.6)
for a, d in zbt.ACC:
    imp = a + 0.4 * d
    add(S['staple'], imp - peak(S['staple']), 0.75, pan=0.1)
# yay
add(S['spring'], zbt._SLOW[4] + 0.2, 0.6)
# geçişler
add(S['whoosh'], zbt.T_IN0 + 0.45 - peak(S['whoosh']), 0.7)
add(S['whoosh'], zbt.T_OUT0 + 0.4 - peak(S['whoosh']), 0.7)
for t0, t1, txt, wp, off in zbt.LABELS:
    add(S['sparkle'], t0, 0.15, pan=0.2)

st = np.stack([L, R], 1)
st = np.tanh(st * 1.15)
st = st / np.max(np.abs(st)) * 0.9
fade = np.minimum(1, np.minimum(tt / 0.02, (zbt.DUR - tt) / 0.25))[:, None]
st = st * fade
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
rms = [float(np.sqrt(np.mean(st[int(s * SR):int((s + 1) * SR)] ** 2))) for s in range(int(zbt.DUR))]
print(' '.join('%d:%.2f' % (i, r) for i, r in enumerate(rms)))
