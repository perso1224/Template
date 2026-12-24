# -*- coding: utf-8 -*-
"""Bisiklet videosu sesi: ElevenLabs ses efektleri (sfx/) + pedala senkron atari müziği (sentez)."""
import math
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'kilit_video'))
import music as MU  # noqa: E402
import btl  # noqa: E402

SR = 44100
N = int(btl.DUR * SR)
tt = np.arange(N) / SR
rng = np.random.default_rng(5)
L = np.zeros(N)
R = np.zeros(N)


def flt(x, f, kind='low', o=2):
    return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'sfx', name), '-f', 'f32le', '-ac', '2',
                          '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    return a / (np.max(np.abs(a)) + 1e-9)


def peak(a):
    e = np.abs(a).mean(1)
    return int(np.argmax(e)) / SR


def add(sig, t0, g=1.0, pan=0.0):
    """sig: (n,2) stereo ya da (n,) mono"""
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


def varispeed(sig, rate, t0, t1, g=1.0, fade=0.15, offset=0.0):
    """sig döngüde, rate(t) hızında (perde de değişir) t0..t1 arasında çalınır"""
    i0, i1 = int(t0 * SR), int(t1 * SR)
    r = np.array([rate(x) for x in np.arange(i0, i1, 64) / SR])
    r = np.repeat(r, 64)[:i1 - i0]
    pos = offset * SR + np.cumsum(r)
    n = len(sig)
    p = pos % (n - 1)
    out = np.stack([np.interp(p, np.arange(n), sig[:, c]) for c in (0, 1)], 1)
    m = len(out)
    e = np.minimum(1, np.minimum(np.arange(m) / (fade * SR), (m - np.arange(m)) / (fade * SR)))
    add(out * e[:, None], t0, g)


def loop_xfade(sig, sec):
    """örneği çapraz geçişle döngüleyerek uzat"""
    n = int(sec * SR)
    xf = int(0.4 * SR)
    out = np.zeros((n, 2))
    pos = 0
    while pos < n:
        seg = sig.copy()
        e = np.ones(len(seg))
        e[:xf] = np.linspace(0, 1, xf)
        e[-xf:] = np.linspace(1, 0, xf)
        k = min(len(seg), n - pos)
        out[pos:pos + k] += seg[:k] * e[:k, None]
        pos += len(seg) - xf
    return out


S = {k: load(k + '.mp3') for k in ('rolling', 'chain', 'freewheel', 'shift', 'clack', 'whoosh', 'bell', 'sparkle',
                                   'riser')}

# ----------------------------------------------------------------- ElevenLabs efektleri
# yol: lastik uğultusu (giriş ve çıkış)
roll = loop_xfade(S['rolling'], 3.4)
e = np.ones(len(roll))
e[-int(0.5 * SR):] = np.linspace(1, 0, int(0.5 * SR))
add(roll * e[:, None], 0.0, 0.45)
roll2 = loop_xfade(S['rolling'], btl.DUR - 30.5)
e = np.minimum(1, np.arange(len(roll2)) / (0.6 * SR))
add(roll2 * e[:, None], 30.5, 0.45)

# zincir: pedal hızıyla orantılı hız/perde (ağır çekimde kalın ve yavaş)


def chain_rate(t):
    v = btl.crank_rate(t) / btl.REAL
    if v <= 0.01:
        return 0.0
    return float(np.clip(0.55 + 0.45 * v ** 0.6, 0.5, 1.7))


varispeed(S['chain'], chain_rate, 3.3, 17.45, 0.5, 0.4)
varispeed(S['chain'], chain_rate, 22.9, btl.T_OUT0 + 0.3, 0.5, 0.3, offset=3.0)

# serbest teker cırcırı (pedal durunca)
varispeed(S['freewheel'], lambda t: 0.85, 17.3, btl.ENGAGE_T + 0.02, 0.75, 0.25)
# mandallar kilitlenir: KLAK
add(S['clack'], btl.ENGAGE_T - peak(S['clack']), 1.0)
# vites
for ts in btl.SHIFT_TIMES:
    add(S['shift'], ts - peak(S['shift']), 0.8)
# geçiş fısıltıları
add(S['whoosh'], btl.T_IN0 + 0.45 - peak(S['whoosh']), 0.7)
add(S['whoosh'], btl.T_OUT0 + 0.4 - peak(S['whoosh']), 0.7)
# zil: başta ve sonda
add(S['bell'], 0.25, 0.45)
add(S['bell'], 31.3, 0.5)
# etiket parıltıları
for t0, t1, txt, wp, off in btl.LABELS:
    add(S['sparkle'], t0, 0.18, pan=0.2)
# hızlanma yükselişi
add(S['riser'], 28.8 - len(S['riser']) / SR + 0.1, 0.35)


# ----------------------------------------------------------------- küçük sentez sesler
def env(n, a=0.002, d=0.1):
    x = np.arange(n) / SR
    return np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)


def blip(f1, f2, sec=0.09):
    n = int(sec * SR)
    f = np.where(np.arange(n) < n // 2, f1, f2)
    return np.where(((np.cumsum(f) / SR) % 1.0) < 0.25, 1.0, -1.0) * env(n, 0.001, sec * 0.6)


notes = [523, 587, 659, 698, 784]
for t0, t1, num, txt in btl.BANNERS:
    if t0 < btl.DUR:
        f = notes[num - 1] if num else 523
        add(blip(f, f * 1.5), t0 + 0.01, 0.12)
for s0, s1, s_ in btl.SUBS:
    if 0.1 < s0 < btl.DUR:
        add(blip(1320, 1760, 0.06), s0, 0.05)
for k in range(1, 5):
    t = 25.6 + 0.8 * k
    f = 440 * 2 ** (k * 2 / 12)
    add(blip(f, f * 1.26, 0.1), t, 0.12)
    add(blip(f * 1.5, f * 2, 0.08), t + 0.08, 0.08)
# TIK baloncukları
for k in range(int((btl.ENGAGE_T - 17.6) / 0.3) + 1):
    t = 17.6 + k * 0.3
    if t < btl.ENGAGE_T:
        add(blip(1900 + 300 * (k % 3), 2600, 0.035), t, 0.05, pan=0.3)


# ----------------------------------------------------------------- atari müziği (pedal vuruşlarına kilitli)
class Gate:
    def __init__(self, mx, a, b):
        self.mx, self.a, self.b = mx, a, b

    def put(self, sig, t, g=1.0, pan=0.0):
        if t is None or t < self.a - 1e-4 or t >= self.b:
            return
        n = int((self.b - t) * SR)
        self.mx.put(sig[:max(1, n)], t, g, pan)


def stroke_aligned(t0, beat, deg=180.0):
    """t0'dan sonraki ilk pedal darbesine (krank 180°'nin katı) hizalı saat başlangıcı"""
    c0 = btl.crank(t0)
    target = math.ceil(c0 / deg) * deg
    j = np.searchsorted(btl.C, target)
    first = float(btl.TS[min(j, len(btl.TS) - 1)])
    return first - math.ceil((first - t0) / beat - 1e-6) * beat


mx = MU.Mix(N)
C, G, Am, F, Dm, E, Em, D = (48, 'maj'), (43, 'maj'), (45, 'min'), (41, 'maj'), (50, 'min'), (40, 'maj'), \
    (40, 'min'), (50, 'maj')
RIDE = [(0, 76, .5), (.5, 79, .5), (1, 84, .5), (1.5, 83, .5), (2, 81, 1), (3, 79, 1), (4, 77, .5), (4.5, 79, .5),
        (5, 81, .5), (5.5, 84, .5), (6, 83, 1.5), (7.5, 79, .5)]

# 0) yol: gerçek hız, pedal 90 dev/dk -> darbe 0.333 sn = 180 bpm (yarım: 90)
clk = MU.Clock(0.0, btl.T_IN0, 180)
MU.groove(Gate(mx, 0.0, btl.T_IN0), clk, [C, G], bars=4, lead=[(x * 2, n, l * 2) for x, n, l in RIDE], lead_g=0.09,
          arp=0.5, arp_g=0.045, bass='4', bass_g=0.13, drums='four', dr_g=0.8)
MU.riser(mx, btl.T_IN0, btl.T_IN1 - 0.05)
MU.drum_fill(mx, btl.T_IN0 + 0.2, btl.T_IN1, 0.7)

# 1) GÜÇ NEREDEN (4x yavaş): darbe 1.333 sn -> 90 bpm, her darbe 2 vuruş
a = stroke_aligned(4.2, 0.6667)
clk = MU.Clock(a, 7.6, 90)
MU.groove(Gate(mx, btl.T_IN1, 7.6), clk, [F, C, Dm, G], bars=2, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12,
          drums='tense', dr_g=0.7, duty=0.125)
# 2) ZİNCİR: yürüyen bas
a = stroke_aligned(7.6, 0.6667)
clk = MU.Clock(a, 12.0, 90)
MU.groove(Gate(mx, 7.6, 12.0), clk, [Am, F, C, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14,
          drums='four', dr_g=0.75)
# 3) VİTES: büyük dişli -> ton aşağı, küçük -> yukarı


def gear_tr(b, clk_):
    t = clk_.T(b) or 12.0
    n = btl.cog_teeth(t)
    return int(round(-(n - 16) / 4))


a = stroke_aligned(12.0, 0.6667)
clk = MU.Clock(a, 17.0, 90)
MU.groove(Gate(mx, 12.0, 17.0), clk, [C, Am, F, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14,
          drums='full', dr_g=0.7, tr=lambda b: gear_tr(b, clk))
# 4) SERBEST TEKER: pedal durur, müzik süzülür (davul yok, uzun notalar)
clk = MU.Clock(17.0, 22.6, 90)
MU.groove(Gate(mx, 17.0, 22.6), clk, [Am, Em, F, E], bars=2, arp=0.5, arp_g=0.035, bass='1', bass_g=0.1,
          drums=None, pad=True)
# 5) PEDALA BAS: gerilim -> KLAK'ta patlama
MU.riser(mx, 22.6, btl.ENGAGE_T - 0.02, 55, 79, 0.05)
mx.put(MU.crash(), btl.ENGAGE_T, 0.16)
mx.put(MU.kick(), btl.ENGAGE_T, 0.5)
a = stroke_aligned(btl.ENGAGE_T + 0.05, 0.6667)
clk = MU.Clock(a, 25.6, 90)
MU.groove(Gate(mx, btl.ENGAGE_T + 0.05, 25.6), clk, [C, G], bars=2, arp=0.25, arp_g=0.055, bass='8', bass_g=0.15,
          drums='full', dr_g=0.85, lead=RIDE, lead_g=0.085)
# 6) HEPSİ BİR ARADA: her x2'de tempo ve ton artar


def bpm(t):
    k = 0 if t < 26.4 else min(4, int((t - 25.6) / 0.8))
    return 120 * (1 + 0.16 * k)


clk6 = MU.Clock(25.6, btl.T_OUT0, bpm)


def trn(b):
    t = clk6.T(b) or btl.T_OUT0
    return 0 if t < 26.4 else 2 * min(4, int((t - 25.6) / 0.8))


MU.groove(mx, clk6, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
          lead=[(x + 8 * k, n, l) for k in range(4) for x, n, l in RIDE], lead_g=0.08, tr=trn)
mx.put(MU.crash(), 28.8, 0.13)
MU.jingle(mx, 28.82, [84, 88, 91, 96], 0.07, 0.08, 0.5)
MU.riser(mx, btl.T_OUT0, btl.T_OUT1, 96, 60, 0.05)
# 7) yol: sakin, sonra giriş teması (döngü)
clk = MU.Clock(btl.T_OUT1, 33.8, 90)
MU.groove(Gate(mx, btl.T_OUT1, 33.8), clk, [F, G], bars=2, arp=0.5, arp_g=0.05, bass='4', bass_g=0.11, drums='hats')
a = 33.8 - ((33.8 - 0.0) % (1 / 3))
clk = MU.Clock(a, btl.DUR, 180)
MU.groove(Gate(mx, 33.8, btl.DUR), clk, [C, G], bars=4, lead=[(x * 2, n, l * 2) for x, n, l in RIDE], lead_g=0.09,
          arp=0.5, arp_g=0.045, bass='4', bass_g=0.13, drums='four', dr_g=0.8)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 0.55
R += mus[:, 1] * 0.55

st = np.stack([L, R], 1)
st = np.tanh(st * 1.1)
st = st / np.max(np.abs(st)) * 0.89
fade = np.minimum(1, np.minimum(tt / 0.05, (btl.DUR - tt) / 0.3))[:, None]
st = st * fade
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
rms = [float(np.sqrt(np.mean(st[int(s * SR):int((s + 1) * SR)] ** 2))) for s in range(int(btl.DUR))]
print(' '.join('%d:%.2f' % (i, r) for i, r in enumerate(rms)))
