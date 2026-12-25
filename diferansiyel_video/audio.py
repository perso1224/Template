# -*- coding: utf-8 -*-
"""Diferansiyel videosu sesi: atari (chiptune) müziği, görüntünün vuruş ızgarasında (beatmap.py) + ElevenLabs efectleri."""
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ctl  # noqa: E402

SR = 44100
N = int(ctl.DUR * SR)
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
LEAD = [(0, 76, .5), (.5, 79, .5), (1, 83, .5), (1.5, 84, 1), (2.5, 83, .5), (3, 79, .5), (3.5, 76, .5),
        (4, 74, .5), (4.5, 76, .5), (5, 79, .5), (5.5, 81, .5), (6, 79, 1.5), (7.5, 76, .5)]
LEADS = [(x + 8 * k, n - 3, l) for k in range(8) for x, n, l in LEAD]
Cm, Ab, Bb, Gm = (48, 'min'), (44, 'maj'), (46, 'maj'), (43, 'min')

# 1) virajdaki araba
sec(0.0, 10.0, [Am, F, C, G], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, bass='8', bass_g=0.12, drums='four', dr_g=0.9)
MU.riser(mx, 10.0, 10.95)
MU.drum_fill(mx, 10.2, 11.0, 0.7)
# 2) içine bakalım
sec(11.0, 18.2, [Dm, Am, F, G], bars=4, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12, drums='tense', dr_g=0.8)
# 3) güç girişi
sec(18.2, 25.0, [F, G, Am, C], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.8)
# 4) düz yol
sec(25.0, ctl.TURN, [C, G, Am, F], bars=4, arp=0.5, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.75)
# 5) viraj
mx.put(MU.crash(), ctl.TURN, 0.18)
sec(ctl.TURN, ctl.ICE - 0.5, [Am, F, C, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full', lead=LEADS, lead_g=0.06)
# 6) buz: minör, tiz arpej
MU.jingle(mx, ctl.ICE, [96, 91, 87, 84], 0.07, 0.06, 0.5)
sec(ctl.ICE, ctl.ALL, [Cm, Ab], bars=4, arp=0.125, arp_g=0.035, bass='4', bass_g=0.11, drums='tense', dr_g=0.85, tr=lambda b: 0)


# 7) hepsi bir arada: her yön değişiminde ton yükselir
def stage(t):
    return min(3, sum(1 for s in ctl.SWAPS if t >= s - 0.05) // 2)


A7 = bar_start(ctl.ALL)
mx.put(MU.crash(), ctl.ALL, 0.18)
sec(ctl.ALL, 47.0, [Am, F, C, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
    lead=LEADS, lead_g=0.08, tr=lambda b: 2 * stage(A7 + b * BM.P))
MU.riser(mx, 47.0, 48.0, 96, 60, 0.05)
# 8) araba + döngü
sec(48.0, ctl.DUR, [Am, F, C, G], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, bass='8', bass_g=0.12, drums='four', dr_g=0.9)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 1.1
R += mus[:, 1] * 1.1

S = {k: load(k + '.mp3') for k in ('engine', 'gears', 'ice', 'screech', 'zoom', 'whoosh', 'sparkle')}


def env_add(sig, fn, g):
    """döngülü ses, zarf fonksiyonuna göre"""
    lp = np.tile(sig, (int(np.ceil(N / len(sig))) + 1, 1))[:N]
    grid = np.arange(0, ctl.DUR, 0.01)
    e = np.interp(tt, grid, np.array([fn(x) for x in grid]))
    L[:] += lp[:, 0] * e * g
    R[:] += lp[:, 1] * e * g


def near(a, b):
    """bölüm zarfı: yumuşak giriş/çıkış"""
    return lambda x: ctl.ramp(x, a, a + 0.6) * (1 - ctl.ramp(x, b - 0.5, b))


env_add(S['engine'], lambda x: 1 - ctl.ramp(x, 10.0, 11.0) + ctl.ramp(x, 47.0, 48.2), 0.26)
env_add(S['gears'], lambda x: near(10.6, 47.6)(x) * (0.6 + 0.4 * near(18.2, 36.5)(x)), 0.34)
env_add(S['ice'], ctl.ice, 0.4)
add(S['screech'], ctl.POPS[0][0] - 0.1, 0.4)
add(S['screech'], ctl.TURN - 0.05, 0.3)
for x in (18.2, 25.0):
    add(S['zoom'], x, 0.45)
for x in (3.2, 12.2, 36.0, 39.5):
    add(S['whoosh'], x, 0.4)
for j, x in enumerate(ctl.SWAPS):
    add(S['whoosh'], x - peak(S['whoosh']) * .6, 0.3, pan=-.5 if j % 2 else .5)
add(S['whoosh'], ctl.T_IN0 + 0.6 - peak(S['whoosh']), 0.7)
add(S['whoosh'], ctl.T_OUT0 + 0.4 - peak(S['whoosh']), 0.7)
for t0, t1, txt, wp, off in ctl.LABELS:
    add(S['sparkle'], t0, 0.15, pan=0.2)

st = np.stack([L, R], 1)
st = np.tanh(st * 1.8)
st = st / np.max(np.abs(st)) * 0.9
fade = np.minimum(1, np.minimum(tt / 0.02, (ctl.DUR - tt) / 0.25))[:, None]
st = st * fade
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
rms = [float(np.sqrt(np.mean(st[int(s * SR):int((s + 1) * SR)] ** 2))) for s in range(int(ctl.DUR))]
print(' '.join('%d:%.2f' % (i, r) for i, r in enumerate(rms)))
