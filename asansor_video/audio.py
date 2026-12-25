# -*- coding: utf-8 -*-
"""Asansör videosu sesi: atari (chiptune) müziği, görüntünün vuruş ızgarasında (beatmap.py) + ElevenLabs efectleri."""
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

# 0) lobi
sec(0.0, 3.0, [C, G, Am, F], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)
MU.riser(mx, 3.0, 3.95)
MU.drum_fill(mx, 3.2, 4.0, 0.7)
# 1) içine bakalım
sec(4.0, 10.0, [Am, F, C, G], bars=4, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12, drums='tense', dr_g=0.8)
# 2) motor
sec(10.0, 16.0, [F, G, Am, C], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.75)
# 3) karşı ağırlık
sec(16.0, 22.0, [C, G, Am, F], bars=4, arp=0.25, arp_g=0.05, bass='8', bass_g=0.13, drums='four', dr_g=0.8)
# 4) halatlar: gerilim, kopmadan hemen önce sessizlik
sec(22.0, ctl.SNAP - 0.5, [E, E], bars=4, arp=0.25, arp_g=0.045, bass='4', bass_g=0.11, drums='tense', dr_g=0.8)
# 5) düşüş: ton basamak basamak iner
A5 = bar_start(ctl.SNAP)
mx.put(MU.crash(), ctl.SNAP, 0.2)
sec(ctl.SNAP, ctl.GRIP, [Cm, Cm], bars=4, arp=0.25, arp_g=0.055, bass='8', bass_g=0.15, drums='four', dr_g=0.9,
    tr=lambda b: -(int(b) // 2))
# 6) fren
mx.put(MU.crash(), ctl.GRIP, 0.16)
sec(ctl.GRIP, ctl.STOP, [Ab, Bb], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full')
# 7) güvende
MU.jingle(mx, ctl.STOP + .1, [72, 76, 79, 84], 0.08, 0.07, 0.5)
sec(ctl.STOP + .5, ctl.REP, [C, G, F, G], bars=4, arp=0.5, arp_g=0.045, bass='4', bass_g=0.11, drums='hats', dr_g=0.9, pad=True)


# 8) hepsi bir arada: seferler sıklaştıkça ton yükselir
def stage(t):
    n = [q[2] for q in ctl.STOPS if q[0] <= t + 0.05]
    return 0 if not n else {4: 0, 3: 1, 2: 2, 1: 3}[n[-1]]


A8 = bar_start(ctl.REP)
mx.put(MU.crash(), ctl.REP, 0.16)
sec(ctl.REP, 47.0, [Am, F, C, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
    lead=LEADS, lead_g=0.08, tr=lambda b: 2 * stage(A8 + b * BM.P))
MU.riser(mx, 47.0, 48.0, 96, 60, 0.05)
# 9) lobi + döngü
sec(48.0, ctl.DUR, [C, G, Am, F], bars=2, lead=LEADS, lead_g=0.09, arp=0.25, arp_g=0.045, drums='four', dr_g=0.9)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 1.1
R += mus[:, 1] * 1.1

S = {k: load(k + '.mp3') for k in ('motor', 'ding', 'door', 'snap', 'clank', 'brake', 'zoom', 'whoosh', 'sparkle')}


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


mech = near(3.4, 47.6)


def run_env(x):
    if ctl.scene(x) != 'mech' or ctl.broken(x):
        return 0.0
    return min(1.0, ctl.speed(x) / 1.2) * mech(x)


env_add(S['motor'], lambda x: run_env(x) * (0.55 + 0.45 * near(10.0, 16.2)(x)), 0.4)
add(S['ding'], ctl.DING - peak(S['ding'][:SR]) * .5, 0.6)
add(S['door'], ctl.DING + 0.15, 0.5)
add(S['snap'], ctl.SNAP - peak(S['snap']), 1.0)
add(S['whoosh'], ctl.SNAP + 0.5, 0.45)
add(S['clank'], ctl.LOCK - peak(S['clank']), 0.95)
# fren: kayıt tam durma anında biter
b = fit(S['brake'], ctl.STOP - ctl.GRIP + 0.25)
add(b, ctl.GRIP - 0.03, 0.75)
add(S['clank'], ctl.STOP - peak(S['clank']), 0.7)
for tb, _, n in ctl.STOPS:
    add(S['ding'], tb - peak(S['ding'][:SR]) * .5, 0.3 if n > 1 else 0.24)
for x in (10.0, 26.3, 29.1):
    add(S['zoom'], x, 0.45)
for x in (16.0, 21.8, 33.0):
    add(S['whoosh'], x, 0.4)
add(S['whoosh'], ctl.T_IN0 + 0.45 - peak(S['whoosh']), 0.7)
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
