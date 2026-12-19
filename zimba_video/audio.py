# -*- coding: utf-8 -*-
"""Zımba videosu sesi: atari (chiptune) müziği, görüntünün vuruş ızgarasında (beatmap.py) + ElevenLabs efektleri."""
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


# ----------------------------------------------------------------- atari müziği (130 bpm, kick'ler görüntüyle aynı ızgarada)
sys.path.insert(0, os.path.join(HERE, '..', 'kilit_video'))
import music as MU  # noqa: E402
import beatmap as BM  # noqa: E402


class Gate:
    def __init__(self, mx, a, b):
        self.mx, self.a, self.b = mx, a, b

    def put(self, sig, t, g=1.0, pan=0.0):
        if t is None or t < self.a - 1e-4 or t >= self.b:
            return
        n = int((self.b - t) * SR)
        self.mx.put(sig[:max(1, n)], t, g, pan)


def bar_start(t):
    """t'den önceki/eşit ölçü başı (4 vuruş) — snare ve akorlar ölçüye otursun"""
    k = np.floor((t - BM.PH) / (4 * BM.P) + 1e-6)
    return BM.PH + k * 4 * BM.P


def sec(t0, t1, chords, **kw):
    a = bar_start(t0)
    clk = MU.Clock(a, t1 + 4 * BM.P, BM.BPM)
    MU.groove(Gate(mx, max(t0, BM.PH - 1e-3), t1), clk, chords, **kw)
    return clk


mx = MU.Mix(N)
C, G, Am, F, Dm, E, Em = (48, 'maj'), (43, 'maj'), (45, 'min'), (41, 'maj'), (50, 'min'), (40, 'maj'), (40, 'min')
LEAD = [(0, 76, .5), (.5, 79, .5), (1, 84, .5), (1.5, 83, .5), (2, 79, 1), (3, 76, .5), (3.5, 74, .5),
        (4, 76, .5), (4.5, 79, .5), (5, 81, .5), (5.5, 83, .5), (6, 84, 1.5), (7.5, 83, .5)]
LEADS = [(x + 8 * k, n, l) for k in range(8) for x, n, l in LEAD]
S0 = BM.SECTIONS

# 0) giriş: masa, ilk çakış
sec(0.0, 2.6, [C, G, Am, F], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)
MU.riser(mx, 2.6, 3.55)
MU.drum_fill(mx, 2.8, 3.6, 0.7)
# 1) içine bakalım: merak
sec(3.6, 8.4, [Am, F, C, G], bars=4, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12, drums='tense', dr_g=0.8)
# 2) basınca (ağır çekim): gerilim, vuruş vuruş yükselen ton
sec(8.4, zbt._I, [Dm, Dm, E, E], bars=4, arp=0.25, arp_g=0.045, bass='8', bass_g=0.12, drums='tense', dr_g=0.75,
    tr=lambda b: int(b // 8))
MU.riser(mx, zbt._I - 1.6, zbt._I - 0.02, 60, 90, 0.05)
mx.put(MU.crash(), zbt._I, 0.16)
mx.put(MU.kick(), zbt._I, 0.6)
MU.jingle(mx, zbt._I, [72, 76, 79, 84], 0.06, 0.07, 0.4)
# 3) örs büker / bırakınca: ağır çekim, minör ve yumuşak
sec(zbt._I, 19.0, [Am, Em, F, E], bars=4, arp=0.5, arp_g=0.045, bass='4', bass_g=0.11, drums='hats', dr_g=0.9,
    pad=True)
# 4) sonuç
sec(19.0, 22.9, [C, Am, F, G], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.9)
mx.put(MU.crash(), BM.PH + round((22.9 - BM.PH) / BM.P) * BM.P, 0.12)


# 5) hepsi bir arada: her hızlanmada ton yükselir


def stage(t):
    k = 0
    for a, d in zbt.ACC:
        if t >= a - 0.05:
            k = int(round(np.log2(zbt.ACC[0][1] / d)))
    return k


A5 = bar_start(22.9)
clk5 = sec(22.9, 30.4, [C, G, Am, F], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
           lead=LEADS, lead_g=0.08, tr=lambda b: 2 * stage(A5 + b * BM.P))
for a, d in zbt.ACC[1:]:
    if d != zbt.ACC[zbt.ACC.index((a, d)) - 1][1]:
        mx.put(MU.crash(), a, 0.12)
MU.jingle(mx, 29.9, [84, 88, 91, 96], 0.07, 0.08, 0.4)
MU.riser(mx, 30.4, 31.2, 96, 60, 0.05)
# 6) masa + döngü (giriş teması)
sec(31.2, zbt.DUR, [C, G, Am, F], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 1.1
R += mus[:, 1] * 1.1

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
st = np.tanh(st * 1.8)
st = st / np.max(np.abs(st)) * 0.9
fade = np.minimum(1, np.minimum(tt / 0.02, (zbt.DUR - tt) / 0.25))[:, None]
st = st * fade
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
rms = [float(np.sqrt(np.mean(st[int(s * SR):int((s + 1) * SR)] ** 2))) for s in range(int(zbt.DUR))]
print(' '.join('%d:%.2f' % (i, r) for i, r in enumerate(rms)))
