# -*- coding: utf-8 -*-
"""Sifon videosu: senaryo, geometri, su seviyeleri, kamera, yazılar (görüntü + ses ortak).

Birim: cm. Yan kesit: x = sağ (duvar tarafı), y = yukarı, z = kameraya doğru. Kesit düzlemi z = 0."""
import json
import math
import os

import numpy as np

FPS = 30
DUR = 35.0
T_IN0, T_IN1 = 2.6, 3.6
T_OUT0, T_OUT1 = 30.4, 31.2


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return sm((t - t0) / max(1e-6, t1 - t0))


def lin(t, t0, t1):
    return clamp((t - t0) / max(1e-6, t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'desk'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri: (y, sol x, sağ x, z yarıçapı) --------------------------------------------------
CAV = np.array([(10.5, -5, 0.5, 2.5), (14, -10, 2.5, 5), (20, -16, 5, 8), (28, -22, 9, 12), (35, -26, 13, 14.5),
                (41, -27, 14, 15)], float)
OUTER = np.array([(0, -12, 32, 11), (3, -11, 31, 10), (10, -14, 31, 10), (18, -20, 31, 12), (28, -27, 32, 16),
                  (35, -31, 36, 18), (41, -31, 38, 18.5)], float)
TANK = (18.0, 40.0, 41.0, 80.0)
TW = 1.5
TZ = 19.0
FULL, EMPTY = 70.0, 47.0
REST, HIGH, LOW = 22.5, 31.0, 11.5
TRAP_R = 3.5
_P = [(-2.5, 12.5), (3, 9), (9, 11.5), (13, 18), (16.5, 24.5), (21, 26), (24.8, 22), (26, 14), (26, 4), (26, -8)]


def _spline(P, n=8):
    P = np.array(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        for k in range(n):
            u = k / n
            out.append(0.5 * (2 * Q[i] + (Q[i + 1] - Q[i - 1]) * u + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2])
                              * u * u + (3 * Q[i] - Q[i - 1] - 3 * Q[i + 1] + Q[i + 2]) * u ** 3))
    out.append(Q[-2])
    return np.array(out)


TRAP = _spline(_P)
TRAP_S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(TRAP, axis=0).T))])
CREST_S = float(TRAP_S[int(np.argmax(TRAP[:, 1]))])


def trap_at(s):
    return float(np.interp(s, TRAP_S, TRAP[:, 0])), float(np.interp(s, TRAP_S, TRAP[:, 1]))


PLUG_X, PLUG_Y = 25.0, 42.5                       # klape (boru + conta)
PLUG_LIFT = 2.6
BTN_X = 31.0
ROCK = (28.0, 76.5)                               # düğme ile boru arasındaki küçük kol
FLOAT_X = 35.2

# --- müzik vuruş ızgarası -------------------------------------------------------------------
_kj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


def _cyc(b, nb, d=None):
    d = d or nb * BEAT
    f = lambda x: b + x * d
    return dict(nb=nb, b=b, up=f(.08), rel=f(.2), d0=f(.05), d1=f(.42), r0=f(.08), r1=f(.2), s0=f(.2), s1=f(.46),
                c0=f(.42), c1=f(.48), f0=f(.48), f1=f(.95), g0=f(.5), g1=f(.92), end=f(1.0))


STORY = dict(nb=2, b=near_beat(10.2), up=near_beat(10.2) + 0.5, rel=11.9, d0=near_beat(10.2) + 0.25, d1=17.6,
             r0=14.0, r1=near_beat(15.7), s0=near_beat(15.7), s1=near_beat(18.0), c0=near_beat(19.8) - 0.35,
             c1=near_beat(19.8), f0=near_beat(19.8), f1=near_beat(22.2), g0=18.6, g1=22.0, end=22.8)
ACC = []
_b = near_beat(23.4)
for _nb, _n in ((4, 2), (2, 2), (1, 99)):
    for _ in range(_n):
        if _b + _nb * BEAT > T_OUT0 + 0.05:
            break
        ACC.append(_cyc(_b, _nb))
        _b += _nb * BEAT
DESK_CYCLES = [_cyc(near_beat(0.6), 1, 1.95), _cyc(near_beat(32.4), 1, 2.2)]
MECH_CYCLES = [STORY] + ACC
ALL = sorted(DESK_CYCLES + MECH_CYCLES, key=lambda c: c['b'])


def cycle_at(t):
    best = None
    for c in ALL:
        if c['b'] <= t < c['end']:
            best = c
    return best


def button(t):
    """düğme basılı mı (0..1)"""
    for c in ALL:
        d = c['up'] - c['b']
        if c['b'] - 0.8 * d <= t < c['rel'] + d:
            return ramp(t, c['b'] - 0.8 * d, c['b']) * (1 - ramp(t, c['rel'], c['rel'] + d))
    return 0.0


def plug(t):
    """klape açıklığı 0..1 (su bitene kadar yüzer)"""
    c = cycle_at(t)
    return ramp(t, c['b'], c['up']) * (1 - lin(t, c['c0'], c['c1']) ** 2) if c else 0.0


def tank(t):
    c = cycle_at(t)
    if not c:
        return FULL
    lo = 1 - (1 - lin(t, c['d0'], c['d1'])) ** 1.4
    return FULL - (FULL - EMPTY) * lo * (1 - lin(t, c['f0'], c['f1']))


def flow(t):
    """tanktan çanağa akış 0..1"""
    c = cycle_at(t)
    if not c:
        return 0.0
    e = 0.12 * (c['d1'] - c['d0'])
    return ramp(t, c['d0'], c['d0'] + e) * (1 - ramp(t, c['d1'] - e, c['d1'] + e))


def bowl(t):
    c = cycle_at(t)
    if not c:
        return REST
    if t < c['s0']:
        return REST + (HIGH - REST) * ramp(t, c['r0'], c['r1'])
    if t < c['g0']:
        return HIGH + (LOW - HIGH) * lin(t, c['s0'], c['s1']) ** 1.2
    return LOW + (REST - LOW) * ramp(t, c['g0'], c['g1'])


def siphon(t):
    """sifon borusu tamamen dolu ve çekiyor mu 0..1"""
    c = cycle_at(t)
    if not c:
        return 0.0
    e = 0.1 * (c['s1'] - c['s0'])
    return ramp(t, c['s0'] - 2 * e, c['s0'] + e) * (1 - ramp(t, c['s1'], c['s1'] + e))


def filling(t):
    c = cycle_at(t)
    return 1.0 if c and c['d0'] < t < c['f1'] else 0.0


def slow(t):
    return 2 if scene(t) == 'mech' and 8.4 <= t < 19.0 else 1


def count(t):
    return sum(1 for c in ACC if t >= c['b'])


# --- kamera: (t, x, y, yaw, pitch, ölçek) -----------------------------------------------------
CAM = [
    (3.6, 4.0, 38.0, 22, 9, 4.3),
    (8.4, 4.0, 38.0, 15, 7, 4.3),
    (9.3, 29.0, 64.0, 13, 5, 9.6),
    (13.4, 29.0, 61.0, 10, 5, 9.0),
    (14.3, 1.5, 24.0, 14, 9, 5.8),
    (18.9, 1.5, 22.0, 10, 7, 5.8),
    (19.6, 29.0, 62.0, 12, 5, 9.0),
    (22.8, 29.0, 62.0, 9, 5, 9.0),
    (23.6, 4.0, 38.0, 14, 8, 4.3),
    (30.4, 4.0, 38.0, 22, 8, 4.3),
]
DESK_CAM = (3.0, 43.0, 0.0, 36, 37, 4.0)


def cam(t):
    if scene(t) == 'desk':
        return DESK_CAM
    k = CAM
    if t <= k[0][0]:
        a = k[0]
    elif t >= k[-1][0]:
        a = k[-1]
    else:
        for a0, b0 in zip(k, k[1:]):
            if t <= b0[0]:
                x = sm((t - a0[0]) / (b0[0] - a0[0]))
                u = math.log(b0[5]) - math.log(a0[5])
                s = math.exp(math.log(a0[5]) + u * x)
                w = x if abs(u) < 1e-6 else (1 / a0[5] - 1 / s) / (1 / a0[5] - 1 / b0[5])
                return (a0[1] + (b0[1] - a0[1]) * w, a0[2] + (b0[2] - a0[2]) * w, 0.0,
                        a0[3] + (b0[3] - a0[3]) * x, a0[4] + (b0[4] - a0[4]) * x, s)
    return (a[1], a[2], 0.0, a[3], a[4], a[5])


def cut_z(t):
    if scene(t) == 'desk':
        return None
    return 21 * (1 - ramp(t, 3.9, 4.9)) + 21 * ramp(t, T_OUT0, T_OUT1)


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'HIZLI ÇEKİM'
    if t < 8.4:
        return 'DURAĞAN'
    if t < 19.0:
        return '2x YAVAŞ'
    if t < 23.0:
        return '15x HIZLI'
    c = cycle_at(t) or ACC[0]
    i = ACC.index(c) if c in ACC else 0
    if i and ACC[i - 1]['nb'] > c['nb'] and t - c['b'] < 0.3:
        return 'x2 HIZLI!'
    return {4: '20x HIZLI', 2: '40x HIZLI', 1: '80x HIZLI'}[ACC[i]['nb']]


def hud_right(t):
    return 'TANK %%%d' % round(100 * (tank(t) - EMPTY) / (FULL - EMPTY))


TITLE = ('SİFON NASIL\nÇALIŞIR?', 'POMPA YOK, ELEKTRİK YOK')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.4, 1, 'İÇİNE BAKALIM'),
    (8.4, 13.6, 2, 'DÜĞMEYE BAS'),
    (13.6, 19.0, 3, 'SİFON ETKİSİ'),
    (19.0, 23.0, 4, 'TANK DOLAR'),
    (23.0, 28.4, None, 'HEPSİ BİR ARADA'),
    (28.4, 30.4, None, 'ŞIRR! ŞIRR!\nŞIRR!'),
    (33.9, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.9, 6.6, 'ORTADAN KESTİK'),
    (6.6, 8.4, 'BORUDAKİ SU KOKUYU TUTAR'),
    (9.0, 10.2, 'DÜĞME KOLU İTER'),
    (10.2, 11.8, 'KOL KLAPEYİ KALDIRIR'),
    (11.8, 13.6, 'TANKTAKİ SU BOŞALIR'),
    (14.1, 15.7, 'ÇANAKTA SU YÜKSELİR'),
    (15.7, 17.3, 'BORU DOLUNCA SUYU ÇEKER'),
    (17.3, 19.0, 'HAVA GİRİNCE ÇEKİŞ BİTER'),
    (19.5, 21.0, 'KLAPE KAPANIR, SU DOLAR'),
    (21.0, 23.0, 'ŞAMANDIRA SUYU KESER'),
    (28.6, 30.4, 'BÜTÜN İŞİ YERÇEKİMİ YAPAR'),
    (34.0, 99.0, TITLE[1]),
]


def _float(t):
    return (FLOAT_X, tank(t) - 1.0, 0.0)


def _plug(t):
    return (PLUG_X - 2.4, PLUG_Y + 1.0 + PLUG_LIFT * plug(t), 0.0)


LABELS = [
    (5.2, 8.2, 'TANK', (21.5, 62.0, 0.0), (-80, 0)),
    (5.7, 8.2, 'DÜĞME', (BTN_X, 84.0, 0.0), (-70, -20)),
    (6.2, 8.2, 'ÇANAK', (-12.0, 30.0, 0.0), (-30, -80)),
    (6.7, 8.2, 'SİFON BORUSU', (13.0, 17.0, 0.0), (-50, 105)),
    (9.5, 10.6, 'KOL', (ROCK[0], ROCK[1], 0.0), (-80, 40)),
    (10.0, 13.3, 'KLAPE', _plug, (-60, -60)),
    (11.0, 13.3, 'ŞAMANDIRA', _float, (0, 90)),
    (14.4, 18.8, 'TANKTAN GELEN SU', (18.0, 35.5, 0.0), (-20, -75)),
    (15.9, 18.8, 'SİFON BORUSU', (14.5, 21.0, 0.0), (-90, 130)),
    (16.6, 18.8, 'GİDER', (26.0, 5.0, 0.0), (20, 90)),
    (19.9, 22.8, 'KLAPE', _plug, (-60, -60)),
    (20.4, 22.8, 'ŞAMANDIRA', _float, (0, 90)),
    (20.9, 22.8, 'SU GİRİŞİ', (32.6, 73.5, 0.0), (-90, -30)),
]
POPS = [(c['b'], 'ŞIRR!', c) for c in ALL if c is not STORY] + [(STORY['s0'], 'GLUK!', STORY)]
FOLLOW = (31.6, 33.7)
