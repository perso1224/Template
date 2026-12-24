# -*- coding: utf-8 -*-
"""Uçak motoru (turbofan) videosu: senaryo, geometri, dönüş/akış, kamera, yazılar (görüntü + ses ortak).

Motor ekseni x: hava soldan (-x) girer, sağdan çıkar. r = eksene uzaklık. Kesit düzlemi z = 0."""
import json
import math
import os

import numpy as np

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


# --- geometri: (x, r) profilleri -------------------------------------------------------------
def tab(*p):
    a = np.array(p, float)
    return lambda x: np.interp(x, a[:, 0], a[:, 1])


NOUT = [(-6.5, 32.2), (-5.5, 33.8), (-2, 35), (5, 36), (18, 36.6), (34, 35.8), (50, 33.8), (66, 30.6)]
NIN = [(-6.5, 32.2), (-5.5, 31.2), (-2, 30.5), (4, 30.6), (12, 30.6), (24, 30), (40, 29), (54, 29), (66, 30.2)]
COWL = [(15, 17.0), (17, 18.2), (25, 20.4), (45, 21.8), (64, 21.8), (80, 20.8), (92, 18), (98, 15.2)]
RO = [(15, 16.9), (20, 15.7), (26, 14.6), (29, 13.4), (40, 12.2), (50, 11.6), (54, 17.3), (62, 17.3), (65.5, 13.2),
      (70, 13.4), (74, 15), (86, 18.2), (90, 17.4), (98, 14.7)]
HUB = [(-4.5, 0.1), (-3.8, 1.6), (-2, 3.9), (1, 6.6), (4, 8.6), (9, 9.2)]
RI = HUB + [(15, 9.6), (26, 10.4), (29, 8.2), (40, 9.4), (50, 10.2), (54, 6.8), (62, 6.8), (65.5, 9.2), (70, 9.2),
            (86, 9), (90, 9), (98, 5), (105, 0.3)]
nout, nin, cowl, ro, ri = (tab(*p) for p in (NOUT, NIN, COWL, RO, RI))
L_X0, L_X1 = 54.6, 65.0                                  # alev tüpü
lin_o = tab((L_X0, 14.6), (57, 15.6), (62, 15.4), (L_X1, 13.0))
lin_i = tab((L_X0, 9.6), (57, 8.6), (62, 8.7), (L_X1, 9.4))
NOZ_R = 12.1
TAIL_X = 90.0

LPC_R = [17.6, 21.2, 24.6]
LPC_S = [19.4, 22.9, 26.3]
HPC_R = [31 + 2.75 * k for k in range(7)]
HPC_S = [x + 1.38 for x in HPC_R]
HPT_S, HPT_R = [66.4], [68.6]
LPT_R = [74.2, 77.8, 81.4, 85.0]
LPT_S = [72.4, 76.0, 79.6, 83.2]

# --- müzik vuruş ızgarası -------------------------------------------------------------------
_kj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


IGN = near_beat(26.4)
STEPS = [(near_beat(41.8), .25), (near_beat(42.9), .5), (near_beat(43.8), .75), (near_beat(44.7), 1.0)]
FULLT = STEPS[-1][0]


def throttle(t):
    """gaz kolu 0..1"""
    if scene(t) in ('desk', 'trans_in', 'trans_out'):
        return 1.0
    if t < IGN:
        return 0.0
    v = 0.2 * ramp(t, IGN, IGN + 0.8)
    for tb, g in STEPS:
        v += (g - v) * ramp(t, tb - 0.1, tb + 0.4)
    return v


def fire(t):
    if t < T_IN1 or t >= T_OUT0:
        return 1.0
    return 0.0 if t < IGN else ramp(t, IGN, IGN + 0.35)


def _speed(t):
    """görünen dönüş hızı çarpanı"""
    if t < T_IN0 or t > T_OUT1:
        return 4.2
    v = 1.0
    if 16.2 <= t < 23.8:
        v = 0.75
    if t < 5.0:
        v = 4.2 - 3.2 * ramp(t, T_IN0, 5.0)
    if t >= STEPS[0][0]:
        v = 1.0 + 3.2 * throttle(t)
    return v


_tg = np.arange(0, DUR + 0.02, 0.01)
_ph = np.concatenate([[0], np.cumsum([_speed(x) * 0.01 for x in _tg[:-1]])])


def clock(t):
    """dönüş/akış saati (yavaş çekim saniyesi)"""
    return float(np.interp(t, _tg, _ph))


def lp_ang(t):
    return math.radians(62) * clock(t)


def hp_ang(t):
    return math.radians(118) * clock(t)


# --- hava: durum tabloları (yaklaşık kalkış değerleri) ------------------------------------------
P_TAB = tab((-10, 1), (3, 1), (9, 1.6), (27, 3), (50, 40), (65, 38), (70, 11), (86, 1.6), (98, 1), (110, 1))
T_HOT = tab((-10, 15), (3, 15), (9, 40), (27, 120), (50, 560), (55, 620), (59, 1650), (65, 1550), (70, 1050),
            (86, 520), (110, 450))
T_COLD = tab((-10, 15), (3, 15), (9, 40), (27, 120), (50, 560), (70, 450), (86, 250), (110, 200))


def temp(x, t):
    f = fire(t)
    return T_HOT(x) * f + T_COLD(x) * (1 - f)


# --- kamera: (t, x, y, yaw, pitch, ölçek[360 taban]) --------------------------------------------
CAM = [
    (4.0, 48.0, 0.0, 34, 12, 3.0),
    (10.0, 48.0, 0.0, 26, 9, 3.0),
    (11.0, 9.0, 2.0, 46, 10, 4.5),
    (16.0, 13.0, 2.0, 30, 9, 4.6),
    (17.2, 22.0, 5.0, 24, 12, 9.5),
    (19.4, 25.0, 5.0, 24, 12, 9.5),
    (23.4, 44.0, 4.0, 17, 10, 10.5),
    (24.5, 59.0, 10.5, 12, 8, 14.5),
    (29.6, 60.0, 10.5, 9, 7, 14.0),
    (30.8, 71.0, 4.0, 22, 11, 9.6),
    (35.6, 80.0, 3.0, 28, 11, 8.6),
    (36.8, 47.0, 0.0, 14, 7, 3.25),
    (41.4, 47.0, 0.0, 10, 6, 3.25),
    (42.4, 48.0, 0.0, 26, 9, 3.0),
    (47.0, 48.0, 0.0, 36, 12, 3.0),
]
DESK_CAM = (34.0, 14.0, -12.0, 40, -4, 2.4)


def cam(t):
    if scene(t) == 'desk':
        return DESK_CAM
    k = CAM
    a = k[0] if t <= k[0][0] else k[-1]
    if k[0][0] < t < k[-1][0]:
        for a0, b0 in zip(k, k[1:]):
            if t <= b0[0]:
                x = sm((t - a0[0]) / (b0[0] - a0[0]))
                u = math.log(b0[5]) - math.log(a0[5])
                s = math.exp(math.log(a0[5]) + u * x)
                w = x if abs(u) < 1e-6 else (1 / a0[5] - 1 / s) / (1 / a0[5] - 1 / b0[5])
                return (a0[1] + (b0[1] - a0[1]) * w, a0[2] + (b0[2] - a0[2]) * w, 0.0,
                        a0[3] + (b0[3] - a0[3]) * x, a0[4] + (b0[4] - a0[4]) * x, s)
    return (a[1], a[2], 0.0, a[3], a[4], a[5])


def case_cut(t):
    """gövdenin kesit düzlemi (z)"""
    if scene(t) == 'desk':
        return 1e9
    return 38 * (1 - ramp(t, 4.4, 5.9))


def rotor_cut(t):
    """dönen parçaların kesit düzlemi: yalnızca mil bölümünde kesilir"""
    if scene(t) == 'desk':
        return 1e9
    k = ramp(t, 36.4, 37.6) * (1 - ramp(t, 41.4, 42.2))
    return 19 * (1 - k) if k > 0 else 1e9


def cursor(t):
    """alt grafikteki imlecin motor üzerindeki yeri"""
    if t < 10.2:
        return -8 + 114 * ramp(t, 6.0, 10.0)
    if 36.0 <= t < 47:
        return -8 + 114 * (((t - 36.0) / (4 * BEAT)) % 1.0)
    return cam(t)[0]


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    for tb, g in STEPS[1:]:
        if 0 <= t - tb < 0.5:
            return 'DEVİR ARTIYOR!'
    return 'ÇOK YAVAŞ ÇEKİM' if t < STEPS[1][0] else 'HIZLANIYOR' if t < FULLT else 'TAM GAZ'


def hud_right(t):
    if scene(t) == 'mech' and t < IGN:
        return 'MARŞ'
    return 'GAZ %%%d' % round(100 * throttle(t))


TITLE = ('UÇAK MOTORU\nNASIL ÇALIŞIR?', 'EM + SIKIŞTIR + YAK + ÜFLE')
BANNERS = [
    (0.0, 3.0, None, TITLE[0]),
    (4.1, 10.2, 1, 'İÇİNE BAKALIM'),
    (10.2, 16.2, 2, 'FAN: EM'),
    (16.2, 23.6, 3, 'SIKIŞTIR'),
    (23.6, 30.0, 4, 'YAK'),
    (30.0, 36.0, 5, 'TÜRBİN'),
    (36.0, 41.6, 6, 'İÇ İÇE İKİ MİL'),
    (41.6, FULLT, None, 'HEPSİ BİR ARADA'),
    (FULLT, 47.0, None, 'TAM GAZ!'),
    (50.4, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 3.0, TITLE[1]),
    (4.8, 7.0, 'GÖVDEYİ ORTADAN KESTİK'),
    (7.0, 10.2, 'HAVA ÖNDEN GİRER, ARKADAN ÇIKAR'),
    (10.8, 12.6, 'DEV PALALAR HAVAYI İÇERİ ÇEKER'),
    (12.6, 14.4, 'HAVANIN ÇOĞU DIŞTAN GEÇER'),
    (14.4, 16.2, 'İTİŞİN ÇOĞU BU SOĞUK HAVADAN'),
    (17.0, 18.8, 'DÖNEN PALALAR HAVAYI İTER'),
    (18.8, 20.9, 'SABİT PALALAR YÖNÜNÜ DÜZELTİR'),
    (20.9, 23.6, 'YOL DARALIR, BASINÇ 40 KATINA ÇIKAR'),
    (24.3, 26.2, 'YAKIT SİS GİBİ PÜSKÜRÜR'),
    (26.2, 28.2, 'KARIŞIM TUTUŞUR, ALEV HEP YANAR'),
    (28.2, 30.0, 'SERİN HAVA DUVARI KORUR'),
    (30.6, 32.4, 'SICAK GAZ PALALARA ÇARPAR'),
    (32.4, 34.2, 'TÜRBİN DÖNER, MİLİ ÇEVİRİR'),
    (34.2, 36.0, 'KALAN GAZ ARKADAN FIŞKIRIR'),
    (36.7, 39.0, 'SARI MİL: KOMPRESÖRÜ DÖNDÜRÜR'),
    (39.0, 41.6, 'PEMBE MİL: ÖNDEKİ FANI DÖNDÜRÜR'),
    (42.0, FULLT, 'YAKIT ARTAR, DEVİR ARTAR'),
    (FULLT + 0.1, 47.0, 'HAVA GERİYE, UÇAK İLERİYE'),
    (50.5, 99.0, TITLE[1]),
]
LABELS = [
    (6.2, 10.0, 'FAN', (6.0, 24.0, 2.0), (-10, -72)),
    (6.7, 10.0, 'KOMPRESÖR', (38.0, 11.0, 4.0), (-30, -128)),
    (7.2, 10.0, 'YANMA ODASI', (59.0, 12.0, 0.0), (45, -98)),
    (7.7, 10.0, 'TÜRBİN', (79.0, -12.0, 5.0), (10, 100)),
    (8.2, 10.0, 'EGZOZ', (98.0, -10.0, 0.0), (15, 62)),
    (11.2, 16.0, 'FAN', (6.0, 20.0, 12.0), (-50, -110)),
    (12.8, 16.0, 'DIŞ HAVA', (22.0, 25.5, 0.0), (80, -70)),
    (13.4, 16.0, 'ÇEKİRDEK', (24.6, 9.0, 9.0), (70, 150)),
    (17.3, 20.6, 'DÖNEN PALA', lambda t: (21.2, 12.5, 6.0), (-80, -95)),
    (18.9, 20.6, 'SABİT PALA', lambda t: (22.9, 14.3, -2.0), (75, -120)),
    (21.2, 23.4, 'DAR ÇIKIŞ', (48.5, 11.0, 0.0), (0, -115)),
    (24.6, 29.6, 'YAKIT MEMESİ', (54.4, 13.4, 0.0), (-70, -100)),
    (26.9, 29.6, 'ALEV TÜPÜ', (60.5, 15.6, 0.0), (55, -75)),
    (28.3, 29.6, 'SERİN HAVA', (59.0, 7.7, 0.0), (-30, 72)),
    (31.0, 35.6, 'YÜKSEK BASINÇ TÜRBİNİ', (68.6, 11.5, 5.0), (30, -110)),
    (32.6, 35.6, 'ALÇAK BASINÇ TÜRBİNİ', (81.0, -13.0, 7.0), (0, 125)),
    (37.8, 41.2, 'DIŞ MİL', (57.0, 4.0, 0.0), (20, -118)),
    (39.1, 41.2, 'İÇ MİL', (52.0, 0.0, 0.0), (0, 112)),
]
POPS = [(IGN, 'FOŞŞ!', 1.2), (FULLT, 'VUUUU!', 1.2)]
FOLLOW = (48.3, 50.3)
