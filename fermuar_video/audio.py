# -*- coding: utf-8 -*-
"""Fermuar videosu sesi: ElevenLabs efektleri (sfx/) + her diş kilitlenmesine senkron atari müziği."""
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
import ztl  # noqa: E402

SR = 44100
N = int(ztl.DUR * SR)
tt = np.arange(N) / SR
rng = np.random.default_rng(9)
L = np.zeros(N)
R = np.zeros(N)


def flt(x, f, kind='low', o=2):
    return sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'sfx', name), '-f', 'f32le', '-ac', '2',
                          '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    return a / (np.max(np.abs(a)) + 1e-9)


def active(a, thr=0.08):
    """sesin başlangıç ve bitişini bul (sessizliği kırp)"""
    e = np.abs(a).mean(1)
    k = int(0.01 * SR)
    e = np.convolve(e, np.ones(k) / k, 'same')
    idx = np.nonzero(e > thr * e.max())[0]
    return a[idx[0]:idx[-1] + 1] if len(idx) else a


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
    """örneği hedef süreye yeniden örnekle (hız + perde birlikte)"""
    n = max(2, int(dur * SR))
    x = np.linspace(0, len(sig) - 1, n)
    return np.stack([np.interp(x, np.arange(len(sig)), sig[:, c]) for c in (0, 1)], 1)


S = {k: load(k + '.mp3') for k in ('zip_fast', 'zip_slow', 'fabric', 'clink', 'zip_rapid', 'whoosh', 'sparkle',
                                   'riser', 'clack')}
ZF = active(S['zip_fast'])

# ----------------------------------------------------------------- fermuar çekişleri (süreye uydurulmuş)
add(fit(ZF, 1.4), 0.35, 0.8)              # ceket: kapanır
add(fit(ZF[::-1].copy(), 1.4), 31.5, 0.6)  # sonda: açılır (ters)
for k, (a, d) in enumerate(ztl.ACC):
    add(fit(ZF, d), a, 0.55, pan=0.15 if k % 2 else -0.15)

# ağır çekim: yavaş diş tıkırtısı katmanı
zs = active(S['zip_slow'])
seg = fit(zs, 5.0)
add(seg * np.minimum(1, np.minimum(np.arange(len(seg)), len(seg) - np.arange(len(seg))) / (0.3 * SR))[:, None],
    8.0, 0.35)
seg = fit(zs[::-1].copy(), 4.6)
add(seg * np.minimum(1, np.minimum(np.arange(len(seg)), len(seg) - np.arange(len(seg))) / (0.3 * SR))[:, None],
    18.2, 0.35)


# her diş kilitlenmesi / ayrılması: sentez "çıt" (sağ/sol dişe göre panlı)
def click(f, sec=0.03):
    n = int(sec * SR)
    x = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 2.4 * x)) * np.exp(-x / 0.006) * \
        np.minimum(1, x / 0.0004)


def scene_kind(t):
    return 'jacket' if ztl.scene(t) in ('jacket',) else 'mech'


ts = np.arange(0, ztl.DUR, 0.0005)
lock = np.array([ztl.slider_at(x, scene_kind(x)) + ztl.SL_BOT for x in ts])
q = np.floor((lock - ztl.Y0) / (ztl.P / 2))
for j in np.nonzero(np.diff(q) != 0)[0]:
    t = ts[j + 1]
    sc = ztl.scene(t)
    if sc.startswith('trans'):
        continue
    k = int(max(q[j], q[j + 1]))
    v = abs(ztl.slider_speed(t))
    g = 0.5 / max(1.0, v / 4.0) ** 0.5
    if sc == 'jacket':
        g *= 0.4
    up = q[j + 1] > q[j]
    add(click(2600 if up else 1700), t, g, pan=0.35 if k % 2 else -0.35)

# kapak kalkar / takılır
add(S['clink'], 12.95, 0.6)
add(S['clink'], 22.95, 0.6)
# çekme testi: kumaş gerilir + KİLİTLİ vuruşu
for t0 in (24.1, 25.1):
    f = active(S['fabric'])[:int(0.9 * SR)]
    add(f, t0 - 0.15, 0.6)
    add(S['clack'], t0 - peak(S['clack']), 0.55)
# geçişler
add(S['whoosh'], ztl.T_IN0 + 0.45 - peak(S['whoosh']), 0.7)
add(S['whoosh'], ztl.T_OUT0 + 0.4 - peak(S['whoosh']), 0.7)
for t0, t1, txt, wp, off in ztl.LABELS:
    add(S['sparkle'], t0, 0.18, pan=0.2)
add(S['riser'], 28.8 - len(S['riser']) / SR + 0.1, 0.3)
add(S['sparkle'], 1.75, 0.35)


# ----------------------------------------------------------------- küçük sentezler
def env(n, a=0.002, d=0.1):
    x = np.arange(n) / SR
    return np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)


def blip(f1, f2, sec=0.09):
    n = int(sec * SR)
    f = np.where(np.arange(n) < n // 2, f1, f2)
    return np.where(((np.cumsum(f) / SR) % 1.0) < 0.25, 1.0, -1.0) * env(n, 0.001, sec * 0.6)


notes = [523, 587, 659, 698, 784]
for t0, t1, num, txt in ztl.BANNERS:
    if t0 < ztl.DUR:
        f = notes[num - 1] if num else 523
        add(blip(f, f * 1.5), t0 + 0.01, 0.12)
for s0, s1, s_ in ztl.SUBS:
    if 0.1 < s0 < ztl.DUR:
        add(blip(1320, 1760, 0.06), s0, 0.05)
for k in (1, 2, 4):
    t = ztl.ACC[k][0]
    f = 440 * 2 ** (k * 2 / 12)
    add(blip(f, f * 1.26, 0.1), t, 0.12)
    add(blip(f * 1.5, f * 2, 0.08), t + 0.08, 0.08)


# ----------------------------------------------------------------- atari müziği (diş kilitlenmelerine kilitli)
class Gate:
    def __init__(self, mx, a, b):
        self.mx, self.a, self.b = mx, a, b

    def put(self, sig, t, g=1.0, pan=0.0):
        if t is None or t < self.a - 1e-4 or t >= self.b:
            return
        n = int((self.b - t) * SR)
        self.mx.put(sig[:max(1, n)], t, g, pan)


mx = MU.Mix(N)
C, G, Am, F, Dm, E, Em = (48, 'maj'), (43, 'maj'), (45, 'min'), (41, 'maj'), (50, 'min'), (40, 'maj'), (40, 'min')
ZIP = [(0, 79, .5), (.5, 83, .5), (1, 86, .5), (1.5, 84, .5), (2, 83, 1), (3, 79, 1), (4, 81, .5), (4.5, 83, .5),
       (5, 84, .5), (5.5, 86, .5), (6, 88, 1.5), (7.5, 86, .5)]

# 0) giriş: neşeli (140 bpm)
clk = MU.Clock(0.0, ztl.T_IN0, 140)
MU.groove(Gate(mx, 0.0, ztl.T_IN0), clk, [C, G], bars=2, lead=ZIP, lead_g=0.09, arp=0.25, arp_g=0.045,
          drums='four', dr_g=0.8)
MU.riser(mx, ztl.T_IN0, ztl.T_IN1 - 0.05)
MU.drum_fill(mx, ztl.T_IN0 + 0.2, ztl.T_IN1, 0.7)
# 1) DİŞLER: merak (120 bpm)
clk = MU.Clock(ztl.T_IN1, 8.0, 120)
MU.groove(Gate(mx, ztl.T_IN1, 8.0), clk, [Am, F, C, G], bars=2, arp=0.25, arp_g=0.05, bass='4', bass_g=0.12,
          drums='tense', dr_g=0.7)
# 2) SÜRGÜ: her 0.5 sn'de bir diş kilitlenir -> 120 bpm, vuruşlar dişlerle aynı an
clk = MU.Clock(8.0, 12.9, 120)
MU.groove(Gate(mx, 8.0, 12.9), clk, [C, Am, F, G], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14,
          drums='four', dr_g=0.8)
# 3) KİLİTLENME: diş 0.833 sn'de bir -> 144 bpm (2 vuruş = 1 diş)
mx.put(MU.crash(), 13.0, 0.1)
clk = MU.Clock(13.0, 18.0, 144)
MU.groove(Gate(mx, 13.0, 18.0), clk, [F, G, Em, Am], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.14,
          drums='full', dr_g=0.8, lead=[(x * 1, n, l) for x, n, l in ZIP], lead_g=0.07)
# 4) AÇMA: ters yön, minör ve yavaş
clk = MU.Clock(18.0, 23.0, 100)
MU.groove(Gate(mx, 18.0, 23.0), clk, [Am, Em, F, E], bars=2, arp=0.5, arp_g=0.045, bass='4', bass_g=0.12,
          drums='hats', dr_g=0.9, pad=True)
# 5) ÇEK BAKALIM: gerilim + vuruşlar
clk = MU.Clock(23.0, 26.4, 100)
MU.groove(Gate(mx, 23.0, 26.4), clk, [Dm, E], bars=2, arp=0.25, arp_g=0.04, bass='8', bass_g=0.12, drums='tense',
          dr_g=0.8)
for t0 in (24.1, 25.1):
    mx.put(MU.crash(), t0, 0.12)
    mx.put(MU.kick(), t0, 0.5)
# 6) HEPSİ BİR ARADA: her x2'de tempo ve ton artar


def stage(t):
    for k, (a, d) in enumerate(ztl.ACC):
        if a <= t < a + d:
            return min(k, 4)
    return 4 if t >= ztl.ACC[-1][0] else 0


clk6 = MU.Clock(26.4, ztl.T_OUT0, lambda t: 120 * (1 + 0.15 * stage(t)))
MU.groove(mx, clk6, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.05, bass='8', bass_g=0.15, drums='full',
          lead=[(x + 8 * k, n, l) for k in range(4) for x, n, l in ZIP], lead_g=0.08,
          tr=lambda b: 2 * stage(clk6.T(b) or ztl.T_OUT0))
mx.put(MU.crash(), 28.8, 0.13)
MU.jingle(mx, 29.0, [84, 88, 91, 96], 0.07, 0.08, 0.5)
MU.riser(mx, ztl.T_OUT0, ztl.T_OUT1, 96, 60, 0.05)
# 7) ceket: sakin, sonra giriş teması (döngü)
clk = MU.Clock(ztl.T_OUT1, 33.8, 100)
MU.groove(Gate(mx, ztl.T_OUT1, 33.8), clk, [F, G], bars=2, arp=0.5, arp_g=0.05, bass='4', bass_g=0.11,
          drums='hats')
clk = MU.Clock(33.8, ztl.DUR, 140)
MU.groove(Gate(mx, 33.8, ztl.DUR), clk, [C, G], bars=2, lead=ZIP, lead_g=0.09, arp=0.25, arp_g=0.045,
          drums='four', dr_g=0.8)

mus = np.round(np.stack([mx.L, mx.R], 1) * 64) / 64
L += mus[:, 0] * 0.55
R += mus[:, 1] * 0.55

st = np.stack([L, R], 1)
st = np.tanh(st * 1.1)
st = st / np.max(np.abs(st)) * 0.89
fade = np.minimum(1, np.minimum(tt / 0.05, (ztl.DUR - tt) / 0.3))[:, None]
st = st * fade
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
rms = [float(np.sqrt(np.mean(st[int(s * SR):int((s + 1) * SR)] ** 2))) for s in range(int(ztl.DUR))]
print(' '.join('%d:%.2f' % (i, r) for i, r in enumerate(rms)))
