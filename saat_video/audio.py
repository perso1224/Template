# -*- coding: utf-8 -*-
"""Saat videosu sesleri + atari müziği (tümü sentez, telifsiz)."""
import math
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kilit_video'))
import music as MU  # noqa: E402  (çalgılar, saat, groove)
import stl  # noqa: E402

SR = 44100
N = int(stl.DUR * SR)
rng = np.random.default_rng(3)
L = np.zeros(N)
R = np.zeros(N)
tt = np.arange(N) / SR


def flt(x, f, kind='low', o=2):
    return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0:
        return
    n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * gain * (1 - max(0, pan))
    R[i:i + n] += sig[:n] * gain * (1 + min(0, pan))


def wood(f, d=0.012):
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * env(n, 0.0003, d)
    s += np.sin(2 * np.pi * f * 2.7 * t) * env(n, 0.0002, d * 0.4) * 0.5
    s += flt(noise(0.06), 3000, 'high') * env(n, 0.0002, 0.002) * 0.5
    return s


TIK, TAK = wood(2100), wood(1500)


def bell(f, sec=1.2, g=1.0):
    n = int(sec * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (sec * 0.45 / m ** 0.7))
            for m, a in ((1, 1), (2.0, 0.5), (2.76, 0.3), (5.4, 0.12)))
    return s * np.minimum(1, t / 0.002) * g


def clunk(f=120, big=1.0):
    n = int(0.4 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t * (1 + 0.6 * np.exp(-t * 40))) * env(n, 0.0008, 0.08 * big)
    s += flt(noise(0.4), 2500) * env(n, 0.0005, 0.03 * big)
    return np.tanh(s * 1.6)


def blip(f1, f2, sec=0.09):
    n = int(sec * SR)
    f = np.where(np.arange(n) < n // 2, f1, f2)
    return MU.pulse(1, sec) * 0 + np.where(((np.cumsum(f) / SR) % 1.0) < 0.25, 1.0, -1.0) * env(n, 0.001, sec * 0.6)


def tick(f=2600):
    n = int(0.03 * SR)
    return np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 0.0005, 0.006)


def whoosh(sec):
    n = int(sec * SR)
    x = noise(sec)
    out = np.zeros(n)
    for k in range(20):
        a, b = k * n // 20, (k + 1) * n // 20
        f = 300 + 3200 * k / 19
        out[a:b] = flt(x, [f * 0.7, min(f * 1.4, 18000)], 'band')[a:b]
    return out * np.sin(np.pi * np.arange(n) / n) ** 2


# ---------------------------------------------------------- tik-tak (saat mekanizması)
tau_a = np.interp(tt, stl._TS, stl._TAU)
idx = np.nonzero(np.diff(np.floor(tau_a)) > 0)[0]
rate_a = np.interp(tt[idx], stl._TS, [stl.clock_rate(x) for x in stl._TS])
for j, r in zip(idx, rate_a):
    t = tt[j]
    sc = stl.scene(t)
    g = 0.55 / max(1.0, r / 2.0) ** 0.5
    if sc == 'room' or sc.startswith('trans'):
        g *= 0.7
    n = int(tau_a[j + 1])
    add(TIK if n % 2 else TAK, t, g, pan=0.15 if n % 2 else -0.15)
    if r <= 1.0 and sc == 'clock':
        add(wood(380, 0.03), t + 0.005, 0.25 * g)   # çarkın düşüşü "tok"

# kurma: cırcır tıkları (16 diş -> her 22.5 derece)
arb = np.array([stl.wind(x)[1] for x in stl._TS])
for j in np.nonzero(np.diff(np.floor(arb / 22.5)) > 0)[0]:
    add(wood(3000 + 300 * rng.random(), 0.006), stl._TS[j], 0.35, pan=-0.3)
sec = 3.0
add(flt(noise(sec), [800, 3000], 'band') * np.sin(np.linspace(0, np.pi, int(sec * SR))) ** 2 * 0.15, 4.2, 0.5)

# kontrolsüz boşalma: dişli vınlaması + çatırtı + ani duruş
ex = np.interp(tt, stl._TS, [stl.extra_rate(x) for x in stl._TS])
m = (tt > 8.3) & (tt < 11.66)
fz = ex / 12.0 * 4  # diş geçiş frekansı (ölçekli)
ph = np.cumsum(np.where(m, 60 + fz, 0)) / SR
whir = (2 * (ph % 1.0) - 1) * 0.5 + np.sin(2 * np.pi * ph * 0.5) * 0.4
we = np.where(m, np.clip(ex / 1200, 0.05, 1.0), 0)
w = flt(whir * we, 3000) * 0.18
w += flt(noise(stl.DUR), [1500, 7000], "band") * we * (rng.random(N) > 0.8) * 0.2
L += w
R += w
add(clunk(100, 1.8), 11.65, 0.6)
add(bell(220, 0.6, 0.15), 11.66, 1.0)

# saat çalışı (12:00) — dört notalı kule melodisi + gong
for k, n in enumerate((68, 66, 64, 59, 59, 66, 68, 64)):
    add(bell(MU.mtof(n), 1.6), stl.CHIME_T + k * 0.22, 0.15)
add(bell(MU.mtof(40), 3.0), stl.CHIME_T + 1.9, 0.25)

# başlık / etiket / x2
notes = [523, 587, 659, 698, 784]
for t0, t1, num, txt in stl.BANNERS:
    if t0 < stl.DUR:
        f = notes[num - 1] if num else 523
        add(blip(f, f * 1.5), t0 + 0.01, 0.13)
for s0, s1, s_ in stl.SUBS:
    if 0.1 < s0 < stl.DUR:
        add(blip(1320, 1760, 0.06), s0, 0.06)
for t0, t1, txt, wp, off in stl.LABELS:
    add(tick(2600), t0, 0.22)
    add(tick(3400), t0 + 0.05, 0.13)
for k in range(1, stl.ACC_N + 1):
    t = stl.ACC_T0 + k * stl.ACC_STEP
    f = 440 * 2 ** (k * 2 / 12)
    add(blip(f, f * 1.26, 0.1), t, 0.13)
    add(blip(f * 1.5, f * 2, 0.08), t + 0.08, 0.09)
add(whoosh(1.0), stl.T_IN0 - 0.05, 0.45)
add(whoosh(0.9), stl.T_OUT0, 0.45)


# ---------------------------------------------------------- atari müziği
class Gate:
    """bölüm dışına taşan notaları kes"""

    def __init__(self, mx, a, b):
        self.mx, self.a, self.b = mx, a, b

    def put(self, sig, t, g=1.0, pan=0.0):
        if t is None or t < self.a - 1e-4 or t >= self.b:
            return
        n = int((self.b - t) * SR)
        self.mx.put(sig[:max(1, n)], t, g, pan)


def tick_aligned(t0, beat):
    """t0'dan sonraki ilk tik anına hizalı vuruş saati başlangıcı"""
    ft = [tt[j] for j in idx if tt[j] >= t0 - 1e-3]
    if not ft:
        return t0
    first = ft[0]
    return first - math.ceil((first - t0) / beat) * beat


mx = MU.Mix(N)
C, G, Am, F, Dm, E, Em = (48, 'maj'), (43, 'maj'), (45, 'min'), (41, 'maj'), (50, 'min'), (40, 'maj'), (40, 'min')
TICTOC = [(0, 79, .5), (1, 76, .5), (2, 79, .5), (3, 76, .5), (4, 77, .5), (4.5, 79, .5), (5, 81, .5), (5.5, 79, .5),
          (6, 76, 1), (7, 72, 1)]

# 0) giriş: tik-tak teması (120 bpm, vuruşlar tiklerle aynı)
a = tick_aligned(0.0, 0.5)
clk = MU.Clock(a, stl.T_IN0, 120)
MU.groove(Gate(mx, 0.0, stl.T_IN0), clk, [C, G], bars=2, lead=TICTOC, lead_g=0.1, arp=0.25, arp_g=0.045)
MU.riser(mx, stl.T_IN0, stl.T_IN1 - 0.05)
MU.drum_fill(mx, stl.T_IN0 + 0.2, stl.T_IN1, 0.8)

# 1) kurma: müzik kutusu arpejleri
clk = MU.Clock(stl.T_IN1, 7.8, 100)
MU.groove(mx, clk, [F, C, Dm, G], bars=2, arp=0.25, arp_g=0.06, bass='4', bass_g=0.1, drums=None, duty=0.125)

# 2) dişliler: yürüyen bas
clk = MU.Clock(7.8, 10.2, 120)
MU.groove(mx, clk, [Am, F], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14, drums='hats')
# 2b) boşalma: tempo ve ton fırlar, sonra ani susma
clk = MU.Clock(10.2, 11.65, lambda t: 120 + 520 * stl.ramp(t, 10.2, 11.4))
MU.groove(Gate(mx, 10.2, 11.65), clk, [Am, F], bars=2, arp=0.125, arp_g=0.06, bass='8', bass_g=0.14,
          drums="full", dr_g=0.45, tr=lambda b: int(b / 2))

# 3) kaçış çarkı (4x yavaş): tikler 4 sn'de bir, yarım tempoda gizemli
a = tick_aligned(12.0, 0.5)
clk = MU.Clock(a, 17.0, 120)
MU.groove(Gate(mx, 12.0, 17.0), clk, [Am, Em, F, E], bars=2, arp=0.5, arp_g=0.05, bass='4', bass_g=0.12,
          drums='tense', dr_g=0.7)

# 4) sarkaç (gerçek hız): her tik bir vuruş
a = tick_aligned(17.0, 0.5)
clk = MU.Clock(a, 21.6, 120)
MU.groove(Gate(mx, 17.0, 21.6), clk, [C, Am, F, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14,
          drums='four', dr_g=0.85, lead=[(x + 8, n, l) for x, n, l in TICTOC], lead_g=0.08)

# 5) akrep-yelkovan (60x): enerjik
clk = MU.Clock(21.6, stl.ACC_T0, 132)
MU.groove(mx, clk, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.055, bass='8', bass_g=0.15, drums='full', dr_g=0.9)

# 6) hepsi bir arada: tempo + ton her x2'de artar


def bpm(t):
    k = min(stl.ACC_N, int((t - stl.ACC_T0) / stl.ACC_STEP))
    return 132 * min(2.4, 1.16 ** k * (1 + 0.12 * k))


clk = MU.Clock(stl.ACC_T0, stl.T_OUT0, bpm)


def trn(b):
    t = clk.T(b) or stl.T_OUT0
    return 2 * min(4, int((t - stl.ACC_T0) / stl.ACC_STEP))


lead = [(x + 8 * k, n, l) for k in range(10) for x, n, l in TICTOC]
MU.groove(mx, clk, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
          lead=lead, lead_g=0.08, tr=trn)
mx.put(MU.crash(), 28.8, 0.13)
MU.jingle(mx, 28.82, [84, 88, 91, 96], 0.07, 0.08, 0.5)
MU.riser(mx, stl.T_OUT0, stl.T_OUT1, 96, 60, 0.05)

# 7) oda: sakin, saat çalışına yer bırak; sonra giriş teması (döngü)
clk = MU.Clock(stl.T_OUT1, stl.CHIME_T, 120)
MU.groove(Gate(mx, stl.T_OUT1, stl.CHIME_T), clk, [F, G], bars=2, arp=0.5, arp_g=0.03, bass='4', bass_g=0.08,
          drums=None)
a = tick_aligned(33.8, 0.5)
clk = MU.Clock(a, stl.DUR, 120)
MU.groove(Gate(mx, 33.8, stl.DUR), clk, [C, G], bars=2, lead=TICTOC, lead_g=0.1, arp=0.25, arp_g=0.045)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 0.6
R += mus[:, 1] * 0.6

amb = flt(noise(stl.DUR), 300) * 0.03
L += amb
R += amb
st = np.stack([L, R], 1)
st = np.tanh(st * 1.2)
st = st / np.max(np.abs(st)) * 0.89
fade = np.minimum(1, np.minimum(tt / 0.05, (stl.DUR - tt) / 0.3))[:, None]
wavfile.write(sys.argv[1], SR, (st * fade * 32767).astype(np.int16))
print('ok')
