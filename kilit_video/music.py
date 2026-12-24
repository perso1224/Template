# -*- coding: utf-8 -*-
"""Atari / 8-bit oyun makinesi müziği — sahnelere göre bestelenmiş, temposu videoyla eşzamanlı."""
import math

import numpy as np

import tl

SR = 44100
rng = np.random.default_rng(5)


def mtof(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


# ---------------------------------------------------------------- çalgılar
def _env(n, att=0.002, rel=0.02, dec=None, sus=0.85):
    t = np.arange(n) / SR
    e = np.minimum(1, t / att)
    if dec:
        e = e * (sus + (1 - sus) * np.exp(-t / dec)) if sus else e * np.exp(-t / dec)
    r = int(rel * SR)
    if 0 < r < n:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def pulse(f, dur, duty=0.25, dec=None, sus=0.85, vib=0.0, bend=0.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    fr = f * (1 + vib * np.sin(2 * np.pi * 6 * t) * np.minimum(1, t / 0.15)) * (2 ** (bend * t / max(dur, 1e-3) / 12))
    ph = np.cumsum(fr) / SR
    return np.where((ph % 1.0) < duty, 1.0, -1.0) * _env(n, dec=dec, sus=sus)


def tri(f, dur, dec=None):
    n = max(1, int(dur * SR))
    ph = f * np.arange(n) / SR
    w = 2 * np.abs(2 * (ph % 1.0) - 1) - 1
    w = np.round(w * 8) / 8  # 4-bit üçgen (NES tadı)
    return w * _env(n, rel=0.01, dec=dec, sus=0.9 if dec is None else 0.0)


def shnoise(n, rate=4):
    v = rng.choice([-1.0, 1.0], size=n // rate + 2)
    return np.repeat(v, rate)[:n]


def kick():
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    f = 45 + 140 * np.exp(-t * 38)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)


def snare():
    n = int(0.14 * SR)
    t = np.arange(n) / SR
    return (shnoise(n, 3) * 0.8 + 0.4 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t / 0.05)


def hat(op=False):
    n = int((0.12 if op else 0.04) * SR)
    t = np.arange(n) / SR
    return shnoise(n, 1) * np.exp(-t / (0.05 if op else 0.012))


def crash():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    return shnoise(n, 2) * np.exp(-t / 0.3)


CH = {'maj': [0, 4, 7], 'min': [0, 3, 7], 'dim': [0, 3, 6], 'sus': [0, 5, 7], '7': [0, 4, 7, 10], 'm7': [0, 3, 7, 10]}


# ---------------------------------------------------------------- miks / saat
class Mix:
    def __init__(self, N):
        self.L = np.zeros(N)
        self.R = np.zeros(N)
        self.N = N

    def put(self, sig, t, g=1.0, pan=0.0):
        if t is None:
            return
        i = int(t * SR)
        if i >= self.N or i < 0:
            return
        n = min(len(sig), self.N - i)
        self.L[i:i + n] += sig[:n] * g * (1 - max(0, pan))
        self.R[i:i + n] += sig[:n] * g * (1 + min(0, pan))


class Clock:
    """değişken tempolu vuruş saati: vuruş -> saniye"""

    def __init__(self, t0, t1, bpm):
        self.ts = np.arange(t0, t1 + 1e-9, 0.001)
        bp = np.array([bpm(x) for x in self.ts]) if callable(bpm) else np.full(len(self.ts), float(bpm))
        self.b = np.concatenate([[0], np.cumsum(bp[:-1] / 60.0 * 0.001)])
        self.nb = self.b[-1]
        self.t1 = t1

    def T(self, beat):
        if beat < 0 or beat > self.nb:
            return None
        return float(np.interp(beat, self.b, self.ts))

    def D(self, beat, length):
        a = self.T(beat)
        b = self.T(min(self.nb, beat + length))
        if a is None or b is None:
            return 0.0
        return max(0.0, b - a)


# ---------------------------------------------------------------- kalıplar
def groove(mx, clk, chords, arp=0.25, arp_g=0.07, bass='8', bass_g=0.16, drums='full', dr_g=1.0,
           lead=None, lead_g=0.10, tr=lambda b: 0, duty=0.125, bars=4, pad=False):
    nb = clk.nb
    # arpej
    if arp:
        k = 0
        b = 0.0
        while b < nb:
            root, q = chords[int(b // bars) % len(chords)]
            tones = CH[q]
            n = root + tr(b) + 12 + tones[k % len(tones)] + 12 * ((k // len(tones)) % 2)
            d = clk.D(b, arp * 0.9)
            if d > 0.004:
                mx.put(pulse(mtof(n), d, duty, dec=0.08, sus=0.4), clk.T(b), arp_g, pan=0.25)
            b += arp
            k += 1
    if pad:
        b = 0.0
        while b < nb:
            root, q = chords[int(b // bars) % len(chords)]
            d = clk.D(b, bars)
            for j, iv in enumerate(CH[q][:3]):
                mx.put(pulse(mtof(root + tr(b) + 12 + iv), d, 0.5, dec=0.6, sus=0.5), clk.T(b), 0.025, pan=-0.2)
            b += bars
    # bas
    if bass:
        step = {'8': 0.5, '4': 1.0, '16': 0.25, '1': 4.0}[bass]
        b = 0.0
        k = 0
        while b < nb:
            root, q = chords[int(b // bars) % len(chords)]
            n = root - 12 + tr(b) + (12 if (bass == '8' and k % 2 == 1) else 0)
            d = clk.D(b, step * 0.85)
            if d > 0.004:
                mx.put(tri(mtof(n), d), clk.T(b), bass_g)
            b += step
            k += 1
    # davul
    if drums:
        b = 0.0
        k = 0
        while b < nb:
            beat_in_bar = b % 4
            t = clk.T(b)
            if drums in ('full', 'four'):
                if abs(beat_in_bar % 1) < 1e-6:
                    mx.put(kick(), t, 0.42 * dr_g)
                if drums == 'full' and abs(beat_in_bar - 1) < 1e-6 or drums == 'full' and abs(beat_in_bar - 3) < 1e-6:
                    mx.put(snare(), t, 0.22 * dr_g)
                if drums == 'four' and abs(beat_in_bar % 2 - 1) < 1e-6:
                    mx.put(snare(), t, 0.22 * dr_g)
                mx.put(hat(k % 4 == 2), t, (0.07 if k % 2 == 0 else 0.045) * dr_g, pan=-0.3)
            elif drums == 'hats':
                mx.put(hat(), t, 0.04 * dr_g, pan=-0.3)
                if abs(beat_in_bar) < 1e-6:
                    mx.put(kick(), t, 0.25 * dr_g)
            elif drums == 'tense':
                if abs(b % 1) < 1e-6:
                    mx.put(kick(), t, 0.3 * dr_g)
                if k % 2 == 1:
                    mx.put(hat(), t, 0.05 * dr_g, pan=-0.3)
            b += 0.5
            k += 1
    if lead:
        for b, n, ln in lead:
            d = clk.D(b, ln * 0.92)
            if d > 0.004:
                mx.put(pulse(mtof(n + tr(b)), d, 0.25, dec=0.25, sus=0.7, vib=0.006 if ln >= 1 else 0), clk.T(b), lead_g, pan=-0.15)


INTRO_LEAD = [(0, 72, .5), (.5, 76, .5), (1, 79, .5), (1.5, 84, 1), (2.5, 83, .5), (3, 79, .5), (3.5, 81, 1),
              (4.5, 79, .5), (5, 76, .5), (5.5, 77, .5), (6, 79, 1.5)]


def drum_fill(mx, t0, t1, g=1.0):
    n = 8
    for k in range(n):
        x = k / n
        t = t0 + (t1 - t0) * (1 - (1 - x) ** 1.6)
        mx.put(snare(), t, (0.12 + 0.18 * x) * g)
    mx.put(crash(), t1, 0.12 * g)


def riser(mx, t0, t1, n0=60, n1=84, g=0.06):
    k = 0
    t = t0
    while t < t1:
        x = (t - t0) / (t1 - t0)
        n = int(n0 + (n1 - n0) * x)
        mx.put(pulse(mtof(n), 0.035, 0.125, dec=0.03, sus=0.3), t, g)
        t += 0.045
        k += 1


def jingle(mx, t0, notes, step, g=0.11, last=1.0):
    for i, n in enumerate(notes):
        ln = step if i < len(notes) - 1 else last
        mx.put(pulse(mtof(n), ln * 0.95, 0.25, dec=0.3, sus=0.6, vib=0.008 if ln > 0.3 else 0), t0 + i * step, g)
        mx.put(pulse(mtof(n - 12), ln * 0.95, 0.5, dec=0.2, sus=0.4), t0 + i * step, g * 0.35)


def compose(N):
    mx = Mix(N)
    C, G, Am, F, Dm, E = (48, 'maj'), (43, 'maj'), (45, 'min'), (41, 'maj'), (50, 'min'), (40, 'maj')

    # 0) GİRİŞ: neşeli tema (140 bpm)
    clk = Clock(0.0, tl.T_IN0, 140)
    groove(mx, clk, [C, G], bars=2, lead=INTRO_LEAD, lead_g=0.11, arp=0.25, arp_g=0.05)
    riser(mx, tl.T_IN0, tl.T_IN1 - 0.05)
    drum_fill(mx, tl.T_IN0 + 0.2, tl.T_IN1, 0.8)

    # 1) İÇİNDE NE VAR? gizemli, sakin (108 bpm)
    clk = Clock(tl.T_IN1, 8.0, 108)
    groove(mx, clk, [Am, F], bars=4, arp=0.25, arp_g=0.06, bass='4', bass_g=0.13, drums='hats', duty=0.125,
           lead=[(4, 76, 1.5), (5.5, 74, .5), (6, 72, 1), (7, 71, 1)], lead_g=0.06)

    # 2) NEDEN DÖNMEZ? gergin (120 bpm), bloke anında vuruşlar
    clk = Clock(8.0, 12.2, 120)
    groove(mx, clk, [Am, (46, 'maj')], bars=2, arp=0.5, arp_g=0.045, bass='8', bass_g=0.14, drums='tense')
    t = 10.0
    while t < 11.6:   # titreşimlerle eşzamanlı uyumsuz akor vuruşları
        for n in (69, 70, 75):
            mx.put(pulse(mtof(n), 0.09, 0.25, dec=0.05, sus=0.2), t, 0.045)
        t += 0.2

    # 3) YANLIŞ ANAHTAR: sinsi bas + "başaramadın" melodisi
    clk = Clock(12.2, 16.2, 126)
    sneaky = [(b, n, .4) for b, n in ((0, 62), (.5, 65), (1, 69), (1.5, 68), (2, 67), (3, 65), (3.5, 64))]
    groove(mx, clk, [Dm, (45, 'maj')], bars=2, arp=0, bass='8', bass_g=0.15, drums='hats',
           lead=sneaky + [(x + 4, n, l) for x, n, l in sneaky[:3]], lead_g=0.07)
    for i, n in enumerate((71, 70, 69, 68)):   # vah vah vaaah
        ln = 0.22 if i < 3 else 0.6
        mx.put(pulse(mtof(n), ln, 0.5, dec=0.4, sus=0.7, vib=0.02 if i == 3 else 0, bend=-1.5 if i == 3 else 0),
               14.25 + i * 0.24, 0.10)
    riser(mx, 15.4, 16.1, 72, 60, 0.04)

    # 4) DOĞRU ANAHTAR: yükselen gerilim (128 bpm), 19.2'de çizgide -> pad
    clk = Clock(16.2, 19.2, 128)
    groove(mx, clk, [C, Am, F, G], bars=2, arp=0.25, arp_g=0.06, bass='8', bass_g=0.14, drums='four', dr_g=0.8)
    drum_fill(mx, 18.6, 19.2, 0.9)
    clk = Clock(19.2, 21.6, 128)
    groove(mx, clk, [F, G], bars=2, arp=0.5, arp_g=0.03, bass='4', bass_g=0.12, drums=None, pad=True)

    # 5) ÇEVİR! sürükleyici + açılış fanfarı (23.6)
    clk = Clock(21.6, 25.2, 132)
    groove(mx, clk, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.06, bass='8', bass_g=0.15, drums='full', dr_g=0.9)
    jingle(mx, 23.6, [72, 76, 79, 84, 88], 0.08, 0.12, 0.6)
    mx.put(crash(), 23.6, 0.12)

    # 6) HEPSİ BİR ARADA: tempo videoyla birlikte hızlanır, her x2'de ton +2
    def bpm(t):
        i, p, d = tl.cycle_at(t)
        return 132 * min(2.6, 1.6 / d) ** 0.85

    def tr(b, _clk=[None]):
        return 0

    clk = Clock(tl.CYC_T0, tl.T_OUT0, bpm)

    def tr(b):
        t = clk.T(b) or tl.T_OUT0
        i, p, d = tl.cycle_at(t)
        return 2 * min(4, i)
    lead = [(x + 8 * k, n, l) for k in range(12) for x, n, l in INTRO_LEAD]
    groove(mx, clk, [C, G, Am, F], bars=2, arp=0.25, arp_g=0.055, bass='8', bass_g=0.15, drums='full',
           lead=lead, lead_g=0.085, tr=tr)
    mx.put(crash(), 28.6, 0.14)
    jingle(mx, 28.62, [84, 88, 91, 96], 0.07, 0.08, 0.5)
    # 6b) geçiş: aşağı süzülen arpej
    riser(mx, tl.T_OUT0, tl.T_OUT1, 96, 60, 0.05)

    # 7) KAPI: anahtar döner (sessizlik + bas), bölüm-geçti jingle'ı, sakin groove
    mx.put(tri(mtof(36), 0.6), tl.T_OUT1, 0.12)
    jingle(mx, 31.85, [67, 72, 76, 79, 84, 88, 91], 0.075, 0.12, 0.9)
    for n in (60, 64, 67, 72):
        mx.put(pulse(mtof(n), 0.9, 0.5, dec=0.5, sus=0.4), 31.85 + 0.075 * 6, 0.03)
    clk = Clock(32.8, 33.8, 140)
    groove(mx, clk, [F, G], bars=2, arp=0.25, arp_g=0.04, bass='4', bass_g=0.1, drums='hats')
    # 8) döngü: giriş teması tekrar
    clk = Clock(33.8, tl.DUR, 140)
    groove(mx, clk, [C, G], bars=2, lead=INTRO_LEAD, lead_g=0.11, arp=0.25, arp_g=0.05)
    m = np.stack([mx.L, mx.R], 1)
    return np.round(m * 64) / 64  # hafif bit-crush (atari tadı)
