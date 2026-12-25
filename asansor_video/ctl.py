# -*- coding: utf-8 -*-
"""Asansör videosu: senaryo, geometri, kabin hareketi, düşüş/fren, kamera, yazılar (görüntü + ses ortak).

Birim: desimetre. x = sağ, y = yukarı, z = kameraya doğru. Kat arası 30; kabin tabanı y = h(t)."""
import json
import math
import os

FPS = 30
DUR = 1551 / 30.0
T_IN0, T_IN1 = 3.0, 4.0
T_OUT0, T_OUT1 = 47.0, 48.0


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return sm((t - t0) / max(1e-6, t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'desk'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri --------------------------------------------------------------------------------
FLOOR = 30.0
NF = 5
SHAFT = (-21.8, 15.6)
CAB = (-12.0, 6.2, 23.0)              # x0, x1, yükseklik
CZ = 9.0
RAILS = (-13.0, 7.2)
SHEAVE = (4.6, 163.0)
SR = 7.6
CX, WX = SHEAVE[0] - SR, SHEAVE[0] + SR   # halatların kabin ve ağırlık tarafı
CW = (10.6, 14.0, 22.0)
GOV = (-17.6, 166.0)                  # hız regülatörü
GR = 2.5

_kj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


DING = near_beat(1.0)
SNAP = near_beat(24.9)                # halatlar kopar
LOCK = near_beat(28.6)                # regülatör kilitlenir
GRIP = near_beat(30.0)                # kamalar raya değer
STOP = near_beat(32.3)
REP = near_beat(37.6)                 # onarım, normal çalışma
MOVES = [(4.9, 9.4, 0, 60), (10.7, 14.3, 60, 120), (16.9, 21.4, 120, 30), (22.1, 24.0, 30, 90)]
STOPS = []
_t, _h = REP, 41.0
for _n, _to in ((4, 120), (3, 0), (3, 90), (2, 30), (2, 120), (2, 60), (1, 90), (1, 30), (1, 60), (1, 0)):
    MOVES.append((_t + .1 * BEAT, _t + .9 * _n * BEAT, _h, _to))
    _t += _n * BEAT
    STOPS.append((_t - .1 * _n * BEAT, _to, _n))
    _h = _to


def _fallv(t):
    if t < SNAP or t >= STOP:
        return 0.0
    v = 9.0 * ramp(t, SNAP, SNAP + 1.6)
    if t > GRIP:
        v *= 1 - clamp((t - GRIP) / (STOP - GRIP)) ** 1.3
    return v


_FALL = [0.0]
for _i in range(int((STOP - SNAP) * 200) + 2):
    _FALL.append(_FALL[-1] + _fallv(SNAP + _i / 200.0) / 200.0)


def fallen(t):
    """kopmadan beri düşülen yol"""
    if t <= SNAP:
        return 0.0
    q = (min(t, STOP) - SNAP) * 200
    i = min(len(_FALL) - 2, int(q))
    return _FALL[i] + (_FALL[i + 1] - _FALL[i]) * min(1.0, q - i)


H_STOP = 90 - _FALL[-1]
MOVES[4] = (MOVES[4][0], MOVES[4][1], H_STOP, 120)


def h(t):
    if scene(t) == 'desk':
        return 0.0
    if SNAP <= t < REP:
        return 90 - fallen(t)
    y = 0.0
    for a, b, h0, h1 in MOVES:
        if t >= a:
            y = h0 + (h1 - h0) * ramp(t, a, b)
    return y


def broken(t):
    return SNAP <= t < REP


def cw(t):
    """karşı ağırlığın alt kenarı"""
    if broken(t):
        d = t - SNAP
        return max(-7.0, 32 - 10 * d * d - 2 * d)
    return 122 - h(t)


def moving(t):
    return abs(h(t + .02) - h(t - .02)) > 0.01 and not broken(t)


def brake(t):
    """motor freni kapalılığı 0..1"""
    if broken(t):
        return ramp(t, SNAP, SNAP + .3)
    v = 1.0
    for a, b, _, _ in MOVES:
        if a - .3 < t < b + .3:
            v = min(v, 1 - ramp(t, a - .25, a) * (1 - ramp(t, b, b + .25)))
    return v


def speed(t):
    """gösterge hızı (m/sn)"""
    if broken(t):
        if t < GRIP:
            return 1.0 + 1.5 * ramp(t, SNAP, LOCK)
        return 2.5 * _fallv(t) / 9.0
    for a, b, _, _ in MOVES:
        if a <= t < b:
            x = (t - a) / (b - a)
            return 1.6 * min(1.0, 6 * x * (1 - x) * .9)
    return 0.0


LIMIT = 2.0


def govern(t):
    """regülatör ağırlıklarının açıklığı 0..1"""
    if not broken(t):
        return .12 * min(1.0, speed(t) / 1.6)
    return .12 + .88 * ramp(t, SNAP + .4, LOCK)


def gov_ang(t):
    y = h(min(t, LOCK)) if broken(t) else h(t)
    return -y / GR


def wedge(t):
    """kamaların kalkışı: 1 = rayı sıkıyor"""
    if not broken(t):
        return 0.0
    return ramp(t, LOCK + .25, GRIP)


def grip(t):
    """sürtünme (kıvılcım) şiddeti"""
    return clamp(_fallv(t) / 6.0) if GRIP <= t < STOP else 0.0


def door(t):
    if t < 10:
        return ramp(t, DING + .15, DING + 1.0)
    return 0.0


def floor_no(t):
    if scene(t) == 'desk' and t > 10:
        return max(1, 5 - int((t - 48.0) / .75))
    return int(clamp(round(h(t) / FLOOR), 0, 4)) + 1


# --- kamera: (t, x, y, yaw, pitch, ölçek, kabini izle) -------------------------------------------
CAM = [
    (4.0, -3.0, 96.0, 24, 7, 2.5, 0),
    (9.8, -3.0, 96.0, 16, 6, 2.5, 0),
    (10.8, 3.6, 163.0, 26, 10, 10.0, 0),
    (15.8, 3.6, 163.0, 14, 8, 10.0, 0),
    (16.9, -2.0, 82.0, 18, 6, 3.6, 0),
    (21.6, -2.0, 74.0, 12, 6, 3.6, 0),
    (22.5, -3.0, 24.0, 20, 12, 7.6, 1),
    (26.0, -3.0, 20.0, 14, 10, 7.0, 1),
    (26.9, -17.0, 166.0, -3, 5, 27.0, 0),
    (28.9, -17.0, 166.0, -6, 4, 27.0, 0),
    (29.7, -13.0, -3.0, 9, 4, 27.0, 1),
    (32.8, -13.0, -3.0, 5, 3, 24.0, 1),
    (33.8, -3.0, 11.0, 16, 7, 7.6, 1),
    (37.2, -3.0, 11.0, 10, 6, 7.0, 1),
    (38.2, -3.0, 96.0, 12, 6, 2.5, 0),
    (47.0, -3.0, 96.0, 26, 7, 2.5, 0),
]
DESK_CAM = (-3.0, 17.0, 12.0, 20, 9, 7.4)


def cam(t):
    if scene(t) == 'desk':
        return DESK_CAM
    k = CAM
    Y = lambda e: e[2] + (h(t) if e[6] else 0)
    a = k[0] if t <= k[0][0] else k[-1]
    if k[0][0] < t < k[-1][0]:
        for a0, b0 in zip(k, k[1:]):
            if t <= b0[0]:
                x = sm((t - a0[0]) / (b0[0] - a0[0]))
                u = math.log(b0[5]) - math.log(a0[5])
                s = math.exp(math.log(a0[5]) + u * x)
                w = x if abs(u) < .4 else (1 / a0[5] - 1 / s) / (1 / a0[5] - 1 / b0[5])
                return (a0[1] + (b0[1] - a0[1]) * w, Y(a0) + (Y(b0) - Y(a0)) * w, 0.0,
                        a0[3] + (b0[3] - a0[3]) * x, a0[4] + (b0[4] - a0[4]) * x, s)
    return (a[1], Y(a), 0.0, a[3], a[4], a[5])


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    if SNAP - .4 <= t < STOP + .3:
        return 'ÇOK YAVAŞ ÇEKİM'
    for (_, _, n0), (tb, _, n1) in zip(STOPS, STOPS[1:]):
        s = tb - .9 * n1 * BEAT
        if n1 < n0 and 0 <= t - s < .45:
            return 'DAHA HIZLI!'
    return 'HIZLI ÇEKİM' if t >= REP else 'GERÇEK HIZ'


def hud_right(t):
    return 'KAT %d' % floor_no(t)


TITLE = ('ASANSÖR\nNASIL ÇALIŞIR?', 'YA HALAT KOPARSA?')
BANNERS = [
    (0.0, 3.0, None, TITLE[0]),
    (4.1, 10.0, 1, 'İÇİNE BAKALIM'),
    (10.0, 16.0, 2, 'MOTOR VE KASNAK'),
    (16.0, 22.0, 3, 'KARŞI AĞIRLIK'),
    (22.0, SNAP, 4, 'ÇELİK HALATLAR'),
    (SNAP, 26.5, None, 'HALATLAR KOPTU!'),
    (26.5, 29.3, 5, 'HIZ BEKÇİSİ'),
    (29.3, 33.2, 6, 'ACİL FREN'),
    (33.2, REP, None, 'GÜVENDELER!'),
    (REP, 47.0, None, 'HEPSİ BİR ARADA'),
    (50.3, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 3.0, TITLE[1]),
    (4.8, 7.2, 'BİNAYI ORTADAN KESTİK'),
    (7.2, 10.0, 'KABİN RAYLARDA KAYAR'),
    (10.7, 12.6, 'MOTOR KASNAĞI ÇEVİRİR'),
    (12.6, 14.3, 'SÜRTÜNME HALATI SÜRÜKLER'),
    (14.3, 16.0, 'DURUNCA FREN KASNAĞI TUTAR'),
    (16.7, 18.6, 'KABİN İNERKEN AĞIRLIK ÇIKAR'),
    (18.6, 20.3, 'İKİSİ BİRBİRİNİ DENGELER'),
    (20.3, 22.0, 'MOTOR YALNIZCA FARKI TAŞIR'),
    (22.5, 24.0, 'BİRDEN FAZLA HALAT VAR'),
    (24.0, SNAP, 'YA HEPSİ BİRDEN KOPARSA?'),
    (SNAP + .3, 26.5, 'KABİN HIZLANIYOR...'),
    (26.8, 28.0, 'HIZ ARTINCA KOLLAR SAVRULUR'),
    (28.0, 29.3, 'KOL DİŞE TAKILIR, KİLİTLENİR'),
    (29.6, 31.0, 'KİLİTLENEN HALAT KAMAYI ÇEKER'),
    (31.0, 33.2, 'KAMALAR RAYI SIKAR'),
    (33.6, 35.6, 'KABİN RAYA KİLİTLENDİ'),
    (35.6, REP, 'BU FREN ELEKTRİKSİZ ÇALIŞIR'),
    (38.0, 42.0, 'MOTOR ÇEKER, AĞIRLIK DENGELER'),
    (42.0, 47.0, 'BEKÇİ HER AN HIZI ÖLÇER'),
    (50.4, 99.0, TITLE[1]),
]


def arm_tip(t):
    """savrulan kolun ucu (kilitlenince üstte kalan kol)"""
    s = 0.0 if math.sin(gov_ang(LOCK) + 1.25) > 0 else math.pi
    r, a = 1.6 + 1.85 * govern(t), gov_ang(t) + s + 1.25
    return (GOV[0] + r * math.cos(a), GOV[1] + r * math.sin(a), 4.3)


def _wx(t):
    return (CW[0] + .5, cw(t) + 12, 6.0)


LABELS = [
    (5.4, 9.8, 'KASNAK', (1.0, 166.0, 3.0), (-95, 25)),
    (5.9, 9.8, 'HALATLAR', lambda t: (CX, h(t) + 45, 2.0), (-80, -30)),
    (6.4, 9.8, 'KABİN', lambda t: (-10.0, h(t) + 10, 9.0), (-90, 30)),
    (6.9, 9.8, 'KARŞI AĞIRLIK', _wx, (75, 40)),
    (7.4, 9.8, 'RAY', (RAILS[0], 14.0, 2.0), (-70, 40)),
    (11.1, 15.8, 'MOTOR', (4.6, 170.5, -6.0), (75, -65)),
    (11.8, 15.8, 'KASNAK', (-1.4, 167.0, 2.8), (-85, -60)),
    (12.8, 15.8, 'HALAT', (WX, 155.0, 2.0), (30, 95)),
    (14.4, 15.8, 'FREN', (0.7, 163.0, 2.8), (-90, 105)),
    (17.2, 21.8, 'KABİN', lambda t: (-10.0, h(t) + 14, 9.0), (-80, 10)),
    (17.6, 21.8, 'AĞIRLIK', _wx, (80, 10)),
    (23.0, SNAP, 'ÇELİK HALAT', lambda t: (CX, h(t) + 33, 2.0), (90, -40)),
    (27.0, 29.2, 'SAVRULAN KOL', arm_tip, (60, -90)),
    (28.1, 29.2, 'DİŞLİ', (GOV[0] + 3.5, GOV[1] - 2.2, 4.3), (50, 95)),
    (29.9, 33.0, 'KAMA', lambda t: (RAILS[0] + 1.0, h(t) - 3.2, 3.1), (95, 70)),
    (30.4, 33.0, 'RAY', lambda t: (RAILS[0], h(t) + 1.6, 3.1), (-90, -50)),
]
POPS = [(DING, 'DİNG!', .9, 0), (SNAP, 'ÇAT!', 1.1, 1), (LOCK, 'KLANK!', .7, 1), (GRIP + .1, 'CIZZZZ!', 1.6, 1),
        (STOP, 'DURDU!', .9, 1), (near_beat(34.6), 'OH BE!', 1.4, 1)] + [(a, 'DİNG!', .4, 1) for a, _, _ in STOPS]
FOLLOW = (48.3, 50.2)
