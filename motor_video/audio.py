# -*- coding: utf-8 -*-
"""Tüm sesler sentezlenir (telifsiz): zaman çizelgesiyle eşzamanlı."""
import math
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

import timeline as TL
from render import cam_lobe

SR = 44100
N = int(TL.DUR * SR)
rng = np.random.default_rng(7)
L = np.zeros(N)
R = np.zeros(N)
tt = np.arange(N) / SR


def lp(x, f, o=2):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, o=2):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def bp(x, f1, f2, o=2):
    return sosfilt(butter(o, [f1, f2], 'band', fs=SR, output='sos'), x)


def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * gain * (1 - max(0, pan))
    R[i:i + n] += sig[:n] * gain * (1 + min(0, pan))


def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def square(f, sec, duty=0.5):
    t = np.arange(int(sec * SR)) / SR
    ph = np.cumsum(np.broadcast_to(f, t.shape)) / SR if np.ndim(f) else f * t
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def blip(f1, f2, sec=0.09):
    n = int(sec * SR)
    f = np.where(np.arange(n) < n // 2, f1, f2)
    return square(f, sec, 0.25) * env(n, 0.001, sec * 0.6)


def tick(f=2200, sec=0.03):
    n = int(sec * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, 0.0005, 0.006)


def clack(f=420):
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * env(n, 0.0005, 0.018)
    s += bp(noise(0.08), 1500, 5000) * env(n, 0.0003, 0.006) * 0.6
    return s


def boom(big=1.0, sec=1.4):
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = 30 + 110 * np.exp(-t * 9)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.35 * big)
    nz = lp(noise(sec), 2500) * env(n, 0.001, 0.12 * big)
    s = s * 1.2 + nz * 0.9 + hp(noise(sec), 3000) * env(n, 0.0005, 0.03) * 0.5
    return np.tanh(s * 1.6)


def pop(sec=0.12, f=90):
    n = int(sec * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t * (1 + 0.6 * np.exp(-t * 60))) * env(n, 0.0008, sec * 0.3)
    s += lp(noise(sec), 1800) * env(n, 0.0005, sec * 0.12) * 0.8
    return s


# --- θ zaman serisi (1 kHz) ---------------------------------------------------
tk = np.arange(0, TL.DUR, 0.001)
thk = np.array([TL.theta(x) for x in tk])
rk = np.gradient(thk, 0.001)

# --- dış sahne: 4 silindir 3000 devir = 100 Hz ateşleme ----------------------
def roar(sec):
    n = int(sec * SR)
    imp = np.zeros(n)
    t = 0.0
    while t < sec:
        i = int(t * SR)
        imp[i] = 0.8 + 0.4 * rng.random()
        t += 0.01 * (1 + 0.04 * (rng.random() - 0.5))
    k = np.arange(int(0.012 * SR)) / SR
    kern = np.exp(-k / 0.0025) * (np.sin(2 * np.pi * 160 * k) + 0.6 * rng.standard_normal(len(k)))
    s = fftconvolve(imp, kern)[:n]
    s = lp(s, 1100, 3) * 1.4
    s += 0.35 * np.sin(2 * np.pi * 50 * np.arange(n) / SR)
    s += lp(noise(sec), 400) * 0.15  # yol/rüzgâr
    return s


car_env = np.zeros(N)
for a, b in ((0.0, TL.T_IN0 + 0.6), (TL.T_OUT0 + 0.2, TL.DUR)):
    m = (tt >= a) & (tt < b)
    car_env[m] = 1
car_env = lp(car_env, 3)
r = roar(TL.DUR) * car_env
L += r * 0.42
R += r * 0.42

# --- geçiş whoosh ----------------------------------------------------------------
def whoosh(sec, up=True):
    n = int(sec * SR)
    x = noise(sec)
    out = np.zeros(n)
    steps = 24
    for k in range(steps):
        a, b = k * n // steps, (k + 1) * n // steps
        q = k / (steps - 1)
        f = 300 + (3500 if up else 3500) * (q if up else 1 - q)
        out[a:b] = bp(x, f * 0.7, min(f * 1.4, 18000))[a:b]
    e = np.sin(np.pi * np.arange(n) / n) ** 2
    return out * e


add(whoosh(1.0), TL.T_IN0 - 0.05, 0.5)
add(whoosh(1.0, False), TL.T_OUT0, 0.5)
add(blip(1046, 1568, 0.12), TL.T_IN1 - 0.1, 0.12)

# --- başlık / etiket pop sesleri ---------------------------------------------------
notes = [523, 587, 659, 698, 784, 880, 988]
for i, (t0, t1, num, txt) in enumerate(TL.BANNERS):
    if t0 < TL.DUR:
        f = notes[(num or 1) - 1] if num else 523
        add(blip(f, f * 1.5), t0 + 0.01, 0.13)
for s0, s1, st in TL.SUBS:
    if s0 > 0.1 and s0 < TL.DUR:
        add(blip(1320, 1760, 0.06), s0, 0.06)
for t0, t1, txt, wp, off in TL.LABELS:
    add(tick(2600), t0, 0.25)
    add(tick(3400), t0 + 0.05, 0.15)

# --- 1: akü + marş ---------------------------------------------------------------
z = bp(noise(0.35), 2000, 9000) * env(int(0.35 * SR), 0.001, 0.12)
z *= (rng.random(len(z)) > 0.6)
add(z, 4.4, 0.5, pan=-0.3)
# marş motoru vınlaması + diş tıkırtıları
m = (tt >= 4.45) & (tt < 7.5)
idx = np.clip((tt * 1000).astype(int), 0, len(rk) - 1)
rr = rk[idx]
fwhine = 60 + np.clip(rr, 0, 200) * 1.6
ph = np.cumsum(fwhine) / SR
whine = (2 * (ph % 1.0) - 1) * 0.5 + 0.5 * np.sin(2 * np.pi * ph * 2)
we = np.where(m, 1.0, 0.0)
we = lp(we, 8)
w = lp(whine, 1800) * we * 0.22
L += w * 1.2
R += w * 0.8
# volan dişleri: her diş geçişinde tık (40 diş)
teeth = np.floor(thk / 9.0)
for i in np.nonzero(np.diff(teeth) != 0)[0]:
    t = tk[i]
    if 4.5 < t < 7.45:
        add(tick(1800 + 400 * rng.random(), 0.02), t, 0.18, pan=-0.4)

# --- supap tıkırtıları --------------------------------------------------------
for ex in (False, True):
    lifts = np.array([cam_lobe(x % 720, ex)[1] for x in thk])
    o = lifts > 0.4
    for i in np.nonzero(np.diff(o.astype(int)) != 0)[0]:
        t = tk[i]
        if 4.0 < t < TL.ACC_T0 + 1.6:
            add(clack(380 if ex else 460), t, 0.5, pan=0.5 if ex else -0.5)

# --- emme / egzoz akış sesi -------------------------------------------------------
def flow(ex):
    lifts = np.array([cam_lobe(x % 720, ex)[1] for x in thk])
    a = lifts / 5.0 * np.clip(np.abs(rk) / TL.SLOW256, 0, 1.5)
    a[(tk < 7.6) | (tk > TL.ACC_T0 + 1.2)] = 0
    return np.interp(tt, tk, a)


fi = flow(False)
fe = flow(True)
nzi = bp(noise(TL.DUR), 500, 2500)
nze = bp(noise(TL.DUR), 900, 6000)
L += nzi * fi * 0.42
R += nzi * fi * 0.16
L += nze * fe * 0.15
R += nze * fe * 0.48
# enjektör tıss
for t0 in (9.0,):
    s = hp(noise(0.5), 4000) * env(int(0.5 * SR), 0.02, 0.2)
    add(s, t0, 0.1, pan=-0.4)

# --- sıkıştırma: yükselen ton + basınç --------------------------------------------
sec = 3.0
n = int(sec * SR)
t = np.arange(n) / SR
q = np.clip(t / sec, 0, 1)
qs = q * q * (3 - 2 * q)
f = 150 + 500 * qs
s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (qs ** 1.5) * 0.5
s += bp(noise(sec), 2000, 7000) * qs ** 2 * 0.25
add(s * np.minimum(1, (sec - t) / 0.05), 11.8, 0.6)
add(clack(900), 14.8, 0.4)

# --- ateşleme ---------------------------------------------------------------------
sec = 0.8
n = int(sec * SR)
t = np.arange(n) / SR
buzz = square(120 + 80 * t / sec, sec, 0.3) * 0.3 + bp(noise(sec), 3000, 10000) * (rng.random(n) > 0.85) * 1.2
add(buzz * (t / sec) ** 2, 15.6, 0.45)
add(hp(noise(0.05), 3000) * env(int(0.05 * SR), 0.0003, 0.01), 16.38, 0.8)
add(boom(1.3, 2.0), 16.4, 0.95)
# alev çıtırtısı
sec = 2.0
n = int(sec * SR)
cr = bp(noise(sec), 1000, 6000) * (rng.random(n) > 0.97) * 2
add(cr * np.exp(-np.arange(n) / SR / 0.7), 16.45, 0.4)
# krank dönüşü "vınnn"
sec = 2.0
n = int(sec * SR)
t = np.arange(n) / SR
add(np.sin(2 * np.pi * np.cumsum(220 - 80 * t) / SR) * np.exp(-t * 1.2) * 0.2, 16.5, 1.0)

# --- egzoz "pşşt" ------------------------------------------------------------------
add(bp(noise(2.6), 700, 5000) * np.sin(np.linspace(0, np.pi, int(2.6 * SR))) ** 1.5 * 0.3, 20.3, 0.5, pan=0.4)

# --- hızlanma: ateşleme patlamaları + x2 blipleri -----------------------------------
fired = np.floor((thk - 360) / 720)
for i in np.nonzero(np.diff(fired) > 0)[0]:
    t = tk[i]
    if t > TL.ACC_T0 + 0.1 and t < TL.T_OUT0 + 0.6:
        rr_ = rk[i] / 6.0  # rpm (videoda)
        ln = float(np.clip(0.5 / (1 + rr_ / 60), 0.025, 0.5))
        g = 0.6 if t < TL.ACC_T1 else 0.45 * max(0, 1 - (t - TL.T_OUT0) / 0.7)
        add(pop(ln, 80 + min(rr_, 3000) * 0.02), t, g)
for k in range(1, TL.ACC_DOUBLINGS + 1):
    t = TL.ACC_T0 + k * TL.ACC_T
    f = 440 * 2 ** (k * 2 / 12)
    add(blip(f, f * 1.26, 0.1), t, 0.12)
    add(blip(f * 1.5, f * 2, 0.08), t + 0.08, 0.08)
# hızlanırken yükselen motor uğultusu (tek silindir 25 Hz -> karışım)
m = (tt >= TL.ACC_T0) & (tt < TL.T_OUT0 + 0.5)
fr = np.interp(tt, tk, np.abs(rk)) / 720.0  # ateşleme frekansı
ph = np.cumsum(fr) / SR
hum = np.sin(2 * np.pi * ph * 2) * 0.5 + np.sin(2 * np.pi * ph * 4) * 0.3
he = lp(m.astype(float), 4) * np.clip((tt - TL.ACC_T0) / 4.0, 0, 1)
L += hum * he * 0.18
R += hum * he * 0.18
# final akoru
for f in (523, 659, 784, 1046):
    add(square(f, 0.5, 0.25) * env(int(0.5 * SR), 0.003, 0.25), 28.42, 0.05)

# --- krank tıkırtıları (yavaş bölümlerde her 30 derecede) --------------------------
steps = np.floor(thk / 30.0)
for i in np.nonzero(np.diff(steps) != 0)[0]:
    t = tk[i]
    if 7.6 < t < TL.ACC_T0 + 0.8:
        add(tick(1300 + 300 * ((steps[i] % 2)), 0.03), t, 0.12)

# --- çiptün bas ritmi (motor sahnesi) -----------------------------------------------
bpm = 120.0
beat = 60 / bpm / 2
seq = [55, 55, 82.4, 55, 65.4, 55, 82.4, 73.4, 49, 49, 73.4, 49, 58.3, 49, 73.4, 65.4]
t = TL.T_IN1
k = 0
while t < TL.T_OUT0 + 0.3:
    f = seq[k % len(seq)] * (2 if t > TL.ACC_T0 else 1)
    n = int(beat * SR)
    x = np.arange(n) / SR
    tri = 2 * np.abs(2 * ((f * x) % 1.0) - 1) - 1
    add(tri * env(n, 0.003, beat * 0.5), t, 0.16)
    if k % 4 == 2:
        add(hp(noise(0.05), 6000) * env(int(0.05 * SR), 0.0005, 0.012), t, 0.05)
    t += beat
    k += 1

# --- hafif ortam tonu -------------------------------------------------------------------
amb = lp(noise(TL.DUR), 300) * 0.03
L += amb
R += amb

# --- ana çıkış ----------------------------------------------------------------------------
st = np.stack([L, R], 1)
st = np.tanh(st * 1.1) * 0.9
pk = np.max(np.abs(st))
st = st / pk * 0.89
fade = np.minimum(1, np.minimum(tt / 0.05, (TL.DUR - tt) / 0.3))[:, None]
wavfile.write(sys.argv[1], SR, (st * fade * 32767).astype(np.int16))
print('ok', pk)
