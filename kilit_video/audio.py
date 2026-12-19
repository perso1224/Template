# -*- coding: utf-8 -*-
"""Kilit videosu sesleri: hepsi sentez (telifsiz)."""
import math
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

import tl

SR = 44100
N = int(tl.DUR * SR)
rng = np.random.default_rng(11)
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
    if i >= N or i + len(sig) <= 0:
        return
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), N - i)
    L[i:i + n] += sig[:n] * gain * (1 - max(0, pan))
    R[i:i + n] += sig[:n] * gain * (1 + min(0, pan))


def square(f, sec, duty=0.5):
    n = int(sec * SR)
    ph = np.cumsum(np.broadcast_to(np.asarray(f, float), (n,))) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0)


def blip(f1, f2, sec=0.09):
    n = int(sec * SR)
    f = np.where(np.arange(n) < n // 2, f1, f2)
    return square(f, sec, 0.25) * env(n, 0.001, sec * 0.6)


def tick(f=2600, sec=0.03, d=0.006):
    n = int(sec * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, 0.0005, d)


def pin_click(f=3200):
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * env(n, 0.0003, 0.008)
    s += np.sin(2 * np.pi * f * 1.51 * t) * env(n, 0.0003, 0.004) * 0.5
    s += flt(noise(0.05), 4000, 'high') * env(n, 0.0002, 0.002) * 0.6
    return s


def clunk(f=180, big=1.0):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t * (1 + 0.5 * np.exp(-t * 40))) * env(n, 0.0008, 0.06 * big)
    s += flt(noise(0.35), 2500) * env(n, 0.0005, 0.02 * big)
    s += np.sin(2 * np.pi * 2300 * t) * env(n, 0.0003, 0.01) * 0.4
    return np.tanh(s * 1.5)


def bell(f, sec=0.7):
    n = int(sec * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (sec * 0.4 / m)) for m, a in ((1, 1), (2, 0.4), (3, 0.2), (4.2, 0.1)))
    return s * np.minimum(1, t / 0.002)


def whoosh(sec):
    n = int(sec * SR)
    x = noise(sec)
    out = np.zeros(n)
    for k in range(20):
        a, b = k * n // 20, (k + 1) * n // 20
        f = 300 + 3200 * k / 19
        out[a:b] = flt(x, [f * 0.7, min(f * 1.4, 18000)], 'band')[a:b]
    return out * np.sin(np.pi * np.arange(n) / n) ** 2


# --- zaman serileri (1 kHz) ------------------------------------------------------------
tk = np.arange(0, tl.DUR, 0.001)
ST = [tl.state(x) for x in tk]
sc = np.array([tl.scene(x) in ('lock', 'trans_out') for x in tk])
tips = np.array([tl.pin_tips(s) for s in ST])
ins = np.array([s['ins'] for s in ST])
psi = np.array([s['psi'] for s in ST])

def fg(t):
    if t < tl.CYC_T0:
        return 1.0
    i, p, d = tl.cycle_at(t)
    return min(1.0, d / 0.8) ** 0.8


# pim tıkırtıları: pim yükselmeyi bırakıp düştüğünde (dişin tepesini geçince)
for i in range(5):
    v = np.diff(tips[:, i])
    last = 0
    for j in range(1, len(v)):
        if v[j - 1] > 1e-4 and v[j] < -1e-4 and sc[j] and j - last > 15:
            add(pin_click(2600 + i * 250 + rng.random() * 200), tk[j], 0.35 * fg(tk[j]), pan=-0.4 + i * 0.2)
            last = j
        if v[j - 1] < -1e-4 and v[j] >= -1e-6 and sc[j] and j - last > 15 and ST[j]['key'] != 'none':
            add(pin_click(1900 + i * 200), tk[j], 0.22 * fg(tk[j]), pan=-0.4 + i * 0.2)
            last = j

# anahtar sürtünme sesi
speed = np.abs(np.gradient(ins, 0.001))
amp = np.clip(speed / 1.2, 0, 1.0) * sc * np.array([fg(x) for x in tk])
a = np.interp(tt, tk, amp)
scrape = flt(noise(tl.DUR), [1500, 7000], 'band') * (0.7 + 0.3 * np.sin(2 * np.pi * 37 * tt))
L += scrape * a * 0.12
R += scrape * a * 0.12

# dönme: cırcır + açılma "klak"
dpsi = np.abs(np.gradient(psi, 0.001))
steps = np.floor(psi / 10)
for j in np.nonzero(np.diff(steps) != 0)[0]:
    if sc[j] and dpsi[j] > 20:
        add(tick(1500 + rng.random() * 300, 0.03, 0.005), tk[j], 0.25 * fg(tk[j]))
op = np.array([s['open'] for s in ST])
for j in np.nonzero(np.diff(op.astype(int)) != 0)[0]:
    if sc[j]:
        add(clunk(150 if op[j + 1] else 200, 1.3 if tk[j] < tl.CYC_T0 else 0.7), tk[j], 0.75 * fg(tk[j]))
        add(flt(noise(0.25), [300, 1500], 'band') * env(int(0.25 * SR), 0.01, 0.08), tk[j], 0.25, pan=0.5)

# takılma (bloke) titreşimi
for t0, t1 in ((10.0, 11.6), (14.2, 15.2)):
    add(square(70, 0.25, 0.5) * env(int(0.25 * SR), 0.005, 0.12) * 0.6, t0, 0.35)
    k = 0
    t = t0
    while t < t1:
        add(clunk(320 + 40 * (k % 2), 0.35), t, 0.4)
        t += 0.2
        k += 1

# hizalanma zilleri (do-mi-sol-do-mi)
for k, f in enumerate((523, 659, 784, 1046, 1318)):
    add(bell(f), 19.2 + 0.28 * k, 0.28)
add(bell(1568, 1.2), 19.2 + 0.28 * 5 + 0.05, 0.25)
add(bell(1046, 1.2), 23.65, 0.3)
add(bell(1568, 1.2), 23.75, 0.22)

# başlık / alt yazı / etiket
notes = [523, 587, 659, 698, 784]
for t0, t1, num, txt in tl.BANNERS:
    if t0 < tl.DUR:
        f = notes[num - 1] if num else 523
        add(blip(f, f * 1.5), t0 + 0.01, 0.13)
for s0, s1, st in tl.SUBS:
    if 0.1 < s0 < tl.DUR:
        add(blip(1320, 1760, 0.06), s0, 0.06)
for t0, t1, txt, wp, off in tl.LABELS:
    add(tick(2600), t0, 0.25)
    add(tick(3400), t0 + 0.05, 0.15)
for i in range(1, 5):
    t = tl.CYC[i][0]
    f = 440 * 2 ** (i * 3 / 12)
    add(blip(f, f * 1.26, 0.1), t, 0.13)
    add(blip(f * 1.5, f * 2, 0.08), t + 0.08, 0.09)
for f in (523, 659, 784, 1046):
    add(square(f, 0.6, 0.25) * env(int(0.6 * SR), 0.003, 0.3), 28.62, 0.05)

# geçişler
add(whoosh(1.0), tl.T_IN0 - 0.05, 0.45)
add(whoosh(0.9), tl.T_OUT0, 0.45)

# kapı sahnesi: anahtar girişi, kapı gıcırtısı, kapanma
for k in range(6):
    add(pin_click(2400 + k * 200), 0.5 + k * 0.18, 0.45)
add(flt(noise(1.2), [1500, 6000], 'band') * np.sin(np.linspace(0, np.pi, int(1.2 * SR))), 0.35, 0.06)
add(clunk(160, 1.0), 31.68, 0.6)


def creak(sec):
    n = int(sec * SR)
    t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 1.3 * t) + 30 * rng.standard_normal(n).cumsum() / np.sqrt(SR) * 0.02
    saw = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    pulses = (np.sin(2 * np.pi * 23 * t) > 0.6).astype(float)
    s = flt(saw * (0.4 + pulses), [600, 3000], 'band')
    return s * np.sin(np.pi * t / sec) ** 0.5


add(creak(1.0), 31.85, 0.35, pan=-0.3)
add(creak(0.7), 33.5, 0.25, pan=-0.3)
add(clunk(90, 2.0), 34.2, 0.7)
add(flt(noise(0.65), [1500, 6000], 'band') * np.sin(np.linspace(0, np.pi, int(0.65 * SR))), 34.3, 0.06)
for k in range(5):
    add(pin_click(2600 - k * 150), 34.35 + k * 0.11, 0.22)

for k, f in enumerate((784, 988, 1175, 1568)):
    add(bell(f, 1.4), 32.0 + k * 0.09, 0.16)

# çiptün bas ritmi (kilit sahnesi)
beat = 0.25
seq = [55, 82.4, 65.4, 82.4, 49, 73.4, 58.3, 73.4]
t = 0.0
k = 0
while t < tl.T_OUT0 + 0.3:
    f = seq[(k // 2) % len(seq)] * (2 if t > tl.CYC_T0 + 2.4 else 1) * (1 if k % 2 == 0 else 2)
    n = int(beat * SR)
    x = np.arange(n) / SR
    tri = 2 * np.abs(2 * ((f * x) % 1.0) - 1) - 1
    add(tri * env(n, 0.003, beat * 0.45), t, 0.15)
    if k % 4 == 2:
        add(flt(noise(0.05), 6000, 'high') * env(int(0.05 * SR), 0.0005, 0.012), t, 0.05)
    t += beat
    k += 1

# oda ambiyansı
amb = flt(noise(tl.DUR), 300) * 0.03
L += amb
R += amb

st = np.stack([L, R], 1)
st = np.tanh(st * 1.2)
st = st / np.max(np.abs(st)) * 0.89
fade = np.minimum(1, np.minimum(tt / 0.05, (tl.DUR - tt) / 0.3))[:, None]
wavfile.write(sys.argv[1], SR, (st * fade * 32767).astype(np.int16))
print('ok')
