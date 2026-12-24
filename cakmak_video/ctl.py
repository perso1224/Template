# -*- coding: utf-8 -*-
"""Çakmak videosu: senaryo, geometri, çakma döngüleri, kamera, yazılar (görüntü + ses ortak).

Birim: mm. Yan kesit: x = sağ, y = yukarı, z = kameraya doğru. Kesit düzlemi z = 0.
Gövde y=0..70; üstte çark (x=4), taş borusu, gaz memesi (x=-6), kol ve rüzgarlık."""
import json
import math
import os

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
    return sm((t - t0) / (t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'desk'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri --------------------------------------------------------------------------------
BODY = (-12.0, 12.0, 0.0, 66.0)
WALL = 1.4
TANK_TOP = 62.0
LEVEL = 50.0
ZB = 6.5                                         # gövde yarı kalınlığı
JET_X = -6.0
JET_R, JET_RI = 1.3, 0.45
JET_Y0, JET_Y1 = 56.0, 74.0
JET_LIFT = 1.2
WHEEL = (4.0, 79.5)
WHEEL_R = 4.6
FLINT_X, FLINT_R = 4.0, 1.25
FLINT_TOP = WHEEL[1] - WHEEL_R                   # taş çarka değer
FLINT_LEN = 7.0
FTUBE = (2.2, 5.8, 40.0, 74.5)                   # taş borusu
PIVOT = (0.5, 69.0)
GUARD = (-12.4, 1.0, 66.0, 84.0)                 # ön metal başlık (memeyi sarar)
HOOD_Z = 6.9


# --- müzik vuruş ızgarası -------------------------------------------------------------------
_kj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


# --- çakma döngüleri: dict(a: çevirme başı, b: tutuşma, r0: bırakma, r1: sönme, nb: yavaşlık,
#     roll/gas/fire: bu döngüde olanlar, v0/v1: vana açılma aralığı)
def _cyc(b, nb, roll=True, gas=True, fire=True):
    d = nb * BEAT
    return dict(a=b - 0.25 * d, b=b, r0=b + 0.45 * d, r1=b + 0.6 * d, nb=nb, roll=roll, gas=gas, fire=fire,
                v0=b - 0.15 * d, v1=b)


SPARK = dict(a=near_beat(9.0), b=near_beat(12.6), r0=99, r1=99, nb=8, roll=True, gas=False, fire=False,
             v0=99, v1=99)
SPARK['r0'] = SPARK['r1'] = SPARK['b'] + 0.3
GAS = dict(a=99, b=near_beat(16.0), r0=near_beat(18.2), r1=near_beat(18.9), nb=8, roll=False, gas=True,
           fire=False, v0=near_beat(14.1), v1=near_beat(15.6))
GAS['a'] = GAS['v0']
FIRE = _cyc(near_beat(20.6), 4)
FIRE['r0'], FIRE['r1'] = near_beat(22.0), near_beat(22.6)
ACC = []
_b = near_beat(24.3)
for _nb, _n in ((4, 2), (2, 2), (1, 4), (0.5, 99)):
    for _ in range(_n):
        if _b + 0.65 * _nb * BEAT > T_OUT0 - 0.05:
            break
        ACC.append(_cyc(_b, _nb))
        _b += _nb * BEAT
MECH_CYCLES = [SPARK, GAS, FIRE] + ACC
DESK_CYCLES = [_cyc(near_beat(1.0), 2.5), _cyc(near_beat(32.4), 2.5)]
for _c in DESK_CYCLES:
    _c['nb'] = 1
ALL = sorted(DESK_CYCLES + MECH_CYCLES, key=lambda c: c['a'])


def cycle_at(t):
    best = None
    for c in ALL:
        if c['a'] - 1e-6 <= t < c['r1'] + 0.6:
            best = c
    return best


def wheel_angle(t):
    """çarkın toplam dönüşü (rad, saat yönü negatif: üst kenar başparmakla geriye gider)"""
    ang = 0.0
    for c in ALL:
        if c['roll'] and t > c['a']:
            amt = 2.4 if c is SPARK else 1.4
            ang -= amt * (clamp((t - c['a']) / (c['b'] - c['a'])) if c is SPARK else ramp(t, c['a'], c['b']))
    return ang


def rolling(t):
    """çark dönüyor mu (kıvılcım üretimi için 0..1)"""
    c = cycle_at(t)
    if not c or not c['roll']:
        return 0.0
    if c['a'] <= t < c['b']:
        x = (t - c['a']) / (c['b'] - c['a'])
        return 1.0 if c is SPARK else math.sin(math.pi * x) ** 0.5
    return 0.0


def valve(t):
    c = cycle_at(t)
    if not c or not c['gas']:
        return 0.0
    return ramp(t, c['v0'], c['v1']) * (1 - ramp(t, c['r0'], c['r1']))


def flame(t):
    c = cycle_at(t)
    if not c or not c['fire'] or t < c['b']:
        return 0.0
    d = c['nb'] * BEAT if c['nb'] < 8 else 1.0
    grow = ramp(t, c['b'], c['b'] + 0.12 * max(0.3, d))
    return grow * (1 - ramp(t, c['r0'], c['r1']))


def slow(t):
    if scene(t) != 'mech' or t < 8.4:
        return 1
    if 8.4 <= t < 19.0:
        return 8
    if 19.0 <= t < 23.4:
        return 4
    c = cycle_at(t)
    if c in ACC:
        return c['nb']
    return 4 if t < 25 else 1


def lever_angle(t):
    """kol açısı: sağ ucu (başparmak) aşağı, sol ucu yukarı -> memeyi kaldırır"""
    return math.radians(7.0) * valve(t)


def jet_lift(t):
    return JET_LIFT * valve(t)


def shots(t):
    return sum(1 for c in MECH_CYCLES if c['fire'] and t >= c['b'])


# --- kamera: (t, x, y, yaw, pitch, ölçek) -----------------------------------------------------
CAM = [
    (3.6, 0.0, 46.0, -24, 8, 5.4),
    (8.4, 0.0, 46.0, -18, 6, 5.4),
    (9.3, 3.5, 76.0, -10, 4, 24.0),
    (13.6, 3.5, 76.0, -10, 4, 24.0),
    (14.3, -2.5, 63.0, -14, 5, 13.0),
    (18.9, -2.5, 63.0, -14, 5, 13.0),
    (19.6, -1.0, 80.0, -16, 5, 8.0),
    (23.0, -1.0, 80.0, -16, 5, 8.0),
    (23.8, 0.0, 70.0, -20, 6, 6.2),
    (30.4, 0.0, 70.0, -20, 6, 6.2),
]
DESK_CAM = (20.0, 45.0, 0.0, -24, 14, 3.3)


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
    return 0.0 + 20 * (1 - ramp(t, 3.9, 4.9)) + 20 * ramp(t, T_OUT0, T_OUT1)


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    c = cycle_at(t)
    if c in ACC:
        i = ACC.index(c)
        if i and ACC[i - 1]['nb'] > c['nb'] and t - c['a'] < 0.3:
            return 'x2 HIZLI!'
    return {8: '8x YAVAŞ', 4: '4x YAVAŞ', 2: '2x YAVAŞ', 1: 'GERÇEK HIZ', 0.5: '2x HIZLI'}[slow(t)]


def hud_right(t):
    if scene(t) != 'mech':
        return 'ÇAKIŞ 00'
    return 'ÇAKIŞ %02d' % shots(t)


TITLE = ('ÇAKMAK NASIL\nÇALIŞIR?', 'TAŞ + ÇARK + GAZ')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.4, 1, 'İÇİNE BAKALIM'),
    (8.4, 13.6, 2, 'KIVILCIM'),
    (13.6, 19.0, 3, 'GAZ AÇILIR'),
    (19.0, 23.0, 4, 'ATEŞ!'),
    (23.0, 28.6, None, 'HEPSİ BİR ARADA'),
    (28.6, 30.4, None, 'ÇAK! ÇAK!\nÇAK!'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.9, 6.6, 'ORTADAN KESTİK'),
    (6.6, 8.4, 'İÇİ SIVI BÜTAN DOLU'),
    (9.3, 10.8, 'YAY TAŞI ÇARKA BASTIRIR'),
    (10.8, 12.2, 'ÇARK DÖNÜP TAŞI KAZIR'),
    (12.2, 13.6, 'KOPAN TOZ ALEV ALIR'),
    (14.1, 15.6, 'KOLA BASINCA VANA AÇILIR'),
    (15.6, 17.3, 'SIVI BÜTAN GAZA DÖNÜŞÜR'),
    (17.3, 19.0, 'GAZ DIŞARI FIŞKIRIR'),
    (19.6, 21.6, 'KIVILCIM + GAZ = ALEV'),
    (21.6, 23.0, 'BIRAKINCA ALEV SÖNER'),
    (28.8, 30.4, 'HER ÇAKIŞTA YÜZLERCE KIVILCIM'),
    (34.0, 99.0, TITLE[1]),
]


def _flint_top(t):
    return (FLINT_X, FLINT_TOP - 1.5, 0.0)


LABELS = [
    (5.2, 8.2, 'ÇARK', (WHEEL[0] + WHEEL_R * 0.7, WHEEL[1] + 2.0, 0.0), (60, -40)),
    (5.7, 8.2, 'TAŞ', (FLINT_X, FLINT_TOP - 3.0, 0.0), (70, 20)),
    (6.2, 8.2, 'KOL', (9.0, 69.5, 0.0), (60, 60)),
    (6.7, 8.2, 'BÜTAN', (-5.0, 30.0, 0.0), (-50, 40)),
    (7.2, 8.2, 'RÜZGARLIK', (-12.0, 80.0, 0.0), (-20, -60)),
    (9.6, 13.4, 'ÇARK', (WHEEL[0] + 3.0, WHEEL[1] + 2.5, 0.0), (60, -70)),
    (10.0, 13.4, 'TAŞ', _flint_top, (80, 40)),
    (10.4, 13.4, 'YAY', (FLINT_X, 64.0, 0.0), (-80, 30)),
    (14.3, 18.8, 'KOL', (8.5, 69.0, 0.0), (40, 80)),
    (14.8, 18.8, 'VANA', lambda t: (JET_X, 66.0 + jet_lift(t), 0.0), (-70, 40)),
    (15.6, 18.8, 'BÜTAN', (-4.0, 52.0, 0.0), (-40, 80)),
    (17.3, 18.8, 'GAZ', lambda t: (JET_X, 78.0, 0.0), (-50, -60)),
    (20.0, 22.8, 'ALEV', lambda t: (JET_X, 74.0 + 12.0 * max(0.3, flame(t)), 0.0), (70, -40)),
]

FOLLOW = (31.6, 33.6)
