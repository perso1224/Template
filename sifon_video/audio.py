# -*- coding: utf-8 -*-
"""Sifon videosu sesi: atari (chiptune) müziği, görüntünün vuruş ızgarasında (beatmap.py) + ElevenLabs efectleri."""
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

# 0) giriş: banyo
sec(0.0, 2.6, [Am, F, C, G], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)
MU.riser(mx, 2.6, 3.55)
MU.drum_fill(mx, 2.8, 3.6, 0.7)
# 1) içine bakalım
sec(3.6, 8.4, [Am, F, C, G], bars=4, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12, drums='tense', dr_g=0.8)
# 2) düğme: gerilim
sec(8.4, 13.6, [Dm, Dm, E, E], bars=4, arp=0.25, arp_g=0.045, bass='8', bass_g=0.12, drums='tense', dr_g=0.75,
    tr=lambda b: int(b // 8))
# 3) sifon: süzülen
sec(13.6, 19.0, [Am, Em, F, E], bars=4, arp=0.5, arp_g=0.045, bass='4', bass_g=0.11, drums='hats', dr_g=0.9,
    pad=True)
ST = ctl.STORY
MU.riser(mx, ST['r0'], ST['s0'] - 0.02, 60, 88, 0.05)
mx.put(MU.crash(), ST['s0'], 0.14)
# 4) tank dolar
MU.riser(mx, ST['f0'], ST['f1'] - 0.05, 60, 90, 0.045)
MU.jingle(mx, ST['f1'], [72, 76, 79, 84], 0.06, 0.07, 0.4)
sec(19.0, 23.0, [C, G, Am, F], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.8)


# 5) hepsi bir arada: her hızlanmada ton yükselir
def stage(t):
    k = 0
    for c in ctl.ACC:
        if t >= c['b'] - 0.05:
            k = int(round(np.log2(ctl.ACC[0]['nb'] / c['nb'])))
    return k


A5 = bar_start(23.0)
sec(23.0, 30.4, [Am, F, C, G], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
    lead=LEADS, lead_g=0.08, tr=lambda b: 2 * stage(A5 + b * BM.P))
for i, c in enumerate(ctl.ACC[1:], 1):
    if c['nb'] < ctl.ACC[i - 1]['nb']:
        mx.put(MU.crash(), c['b'], 0.12)
MU.jingle(mx, 29.9, [84, 88, 91, 96], 0.07, 0.08, 0.4)
MU.riser(mx, 30.4, 31.2, 96, 60, 0.05)
# 6) banyo + döngü
sec(31.2, ctl.DUR, [Am, F, C, G], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 1.1
R += mus[:, 1] * 1.1

S = {k: load(k + '.mp3') for k in ('flush', 'gurgle', 'fill', 'click', 'zoom', 'whoosh', 'sparkle')}


def env_add(sig, fn, g):
    """döngülü ses, zarf fonksiyonuna göre"""
    lp = np.tile(sig, (int(np.ceil(N / len(sig))) + 1, 1))[:N]
    grid = np.arange(0, ctl.DUR, 0.01)
    e = np.interp(tt, grid, np.array([fn(x) for x in grid]))
    L[:] += lp[:, 0] * e * g
    R[:] += lp[:, 1] * e * g


# suyun akışı seviyelerle aynı zarfta: boşalma, sifon çekişi, dolum
def outside(x):
    return 0.6 if ctl.scene(x) == 'mech' else 1.0


body = S['flush'][int(0.8 * SR):int(3.2 * SR)]
env_add(np.concatenate([body, body[::-1]]), lambda x: outside(x) * max(ctl.flow(x), 0.7 * ctl.siphon(x)), 0.5)
env_add(S['fill'], lambda x: ctl.filling(x) * (1 - ctl.flow(x)), 0.4)
pk = peak(S['click'])
for c in ctl.ALL:
    add(S['click'], c['b'] - pk, 0.7)
    add(S['click'] * 0.5, c['c1'] - pk, 0.7)
    d = c['s1'] - c['s0']
    add(fit(S['gurgle'], max(0.35, d * 1.25)), c['s0'], 0.55 if c['nb'] >= 2 else 0.4)
add(S['zoom'], 8.4, 0.6)
add(S['whoosh'], 14.0, 0.4)
add(S['whoosh'], 19.1, 0.4)
add(S['whoosh'], ctl.T_IN0 + 0.45 - peak(S['whoosh']), 0.7)
add(S['whoosh'], ctl.T_OUT0 + 0.4 - peak(S['whoosh']), 0.7)
add(S['whoosh'], 23.0, 0.4)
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
