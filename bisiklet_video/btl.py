# -*- coding: utf-8 -*-
"""Bisiklet videosu: senaryo, aktarma geometrisi, açılar (görüntü + ses ortak)"""
import math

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
    return sm((t - t0) / (t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'road'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri ---------------------------------------------------------------------------
PITCH = 2.0
BB = (0.0, 0.0)
REAR = (-42.0, 0.0)
FRONT = (62.0, 0.0)
WHEEL_R = 36.0
RING_T = 48
CRANK_L = 17.0


def sprocket_r(n):
    return PITCH / (2 * math.sin(math.pi / n))


RING_R = sprocket_r(RING_T)
COGS = [(16, 4.6), (21, 3.4), (28, 2.2)]  # diş, z


def cog_teeth(t):
    """vites: 16 -> 21 -> 28 -> 21 -> 16 (sürekli değer)"""
    v = 16.0
    v += 5 * ramp(t, 12.6, 12.9) + 7 * ramp(t, 13.5, 13.8)
    v -= 7 * ramp(t, 15.3, 15.6) + 5 * ramp(t, 15.9, 16.2)
    return v


def cog_state(t):
    n = cog_teeth(t)
    z = np.interp(n, [16, 21, 28], [4.6, 3.4, 2.2])
    return sprocket_r(n), float(z), n


SHIFT_TIMES = [12.75, 13.65, 15.45, 16.05]


def explode(t):
    return ramp(t, 17.3, 18.0) * (1 - ramp(t, 24.6, 25.3))


# --- hızlar: krank (derece/sn) ---------------------------------------------------------
REAL = 540.0  # 90 devir/dk


def crank_rate(t):
    if t < 3.6:
        return REAL
    if t < 4.2:
        return REAL + (135 - REAL) * ramp(t, 3.6, 4.2)
    if t < 17.0:
        return 135.0
    if t < 17.6:
        return 135.0 * (1 - ramp(t, 17.0, 17.6))
    if t < 22.6:
        return 0.0
    if t < 23.5:
        return 135.0 * ramp(t, 22.6, 23.5)
    if t < 25.6:
        return 135.0
    if t < T_OUT0:
        k = min(4, int((t - 25.6) / 0.8) + 1) if t >= 26.4 else 0
        return 135.0 * 2 ** k
    return REAL


DT = 0.001
TS = np.arange(0, DUR + 0.5, DT)
CR = np.array([crank_rate(x) for x in TS])
RATIO = np.array([RING_R / cog_state(x)[0] for x in TS])
BR = CR * RATIO
WR = np.zeros_like(BR)
w = BR[0]
for i, x in enumerate(TS):
    if 17.0 <= x < 24.0:
        w = max(BR[i], w * math.exp(-DT / 18.0))
    else:
        w = BR[i]
    WR[i] = w
C = np.concatenate([[0], np.cumsum(CR[:-1] * DT)])
B = np.concatenate([[0], np.cumsum(BR[:-1] * DT)])
Wa = np.concatenate([[0], np.cumsum(WR[:-1] * DT)])
REL = Wa - B
ENGAGE_T = float(TS[np.argmax((TS > 22.6) & (BR >= WR - 1e-6))])


def at(arr, t):
    return float(np.interp(t, TS, arr))


def crank(t):
    return at(C, t)


def wheel(t):
    return at(Wa, t)


def body(t):
    return at(B, t)


def wheel_rate(t):
    return at(WR, t)


def kmh(t):
    return 25.0 * wheel_rate(t) / (REAL * 3)


# --- kamera: t, x, y, yaw, pitch, ölçek ----------------------------------------------------
CAM = [
    (0.0, 10, 14, -16, 6, 1.75),
    (2.5, 10, 14, -16, 6, 1.75),
    (3.6, -12, 0, -26, 12, 4.6),
    (7.4, -12, 0, -24, 12, 4.6),
    (8.0, -20, 2, -18, 10, 4.9),
    (11.8, -20, 2, -18, 10, 4.9),
    (12.4, -42, -1, -44, 16, 13.0),
    (16.8, -42, -1, -44, 16, 13.0),
    (17.6, -42, 0, -52, 18, 19.0),
    (24.6, -42, 0, -52, 18, 19.0),
    (25.4, 8, 12, -22, 9, 2.0),
    (30.0, 8, 12, -20, 8, 1.9),
    (31.2, 10, 14, -16, 6, 1.75),
]


def cam(t):
    k = CAM
    if t <= k[0][0]:
        return k[0][1:]
    for a, b in zip(k, k[1:]):
        if t <= b[0]:
            x = sm((t - a[0]) / (b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * x for i in range(1, 6))
    return k[-1][1:]


def shake(t):
    for t0, a0 in ((ENGAGE_T, 2.5),):
        d = t - t0
        if 0 <= d < 0.3:
            a = a0 * (1 - d / 0.3)
            return a * math.sin(d * 90), a * math.cos(d * 70)
    return 0.0, 0.0


# --- HUD ----------------------------------------------------------------------------------
def hud(t):
    sc = scene(t)
    if sc != 'mech':
        return 'GERÇEK HIZ'
    if t < 17.0:
        return '4x YAVAŞ'
    if t < 25.6:
        return '4x YAVAŞ'
    if t < 26.4:
        return '4x YAVAŞ'
    k = min(4, int((t - 25.6) / 0.8) + 1)
    x = t - (26.4 + 0.8 * (k - 1))
    if x < 0.3:
        return 'x2 HIZLI!'
    return {1: '2x YAVAŞ', 2: 'GERÇEK HIZ', 3: '2x HIZLI', 4: '4x HIZLI'}[k]


def hud_right(t):
    if 8.6 <= t < 12.0:
        p = (crank(t) - crank(8.6)) / 360
        w = (wheel(t) - wheel(8.6)) / 360
        return 'P%.1f T%.1f' % (min(p, 9.9), min(w, 9.9))
    if 12.0 <= t < 17.0:
        return 'ORAN %.1f' % (RING_R / cog_state(t)[0])
    if 17.0 <= t < 25.6:
        return 'TIK %03d' % min(999, int(max(0.0, at(REL, t) - at(REL, 17.0)) / 10))
    return '%3d KM/SA' % round(kmh(t) if scene(t) == 'mech' else 25 * crank_rate(t) / REAL)


TITLE = ('BİSİKLET NASIL\nÇALIŞIR?', 'İÇİNDE: 1 PEDAL = 3 TUR')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 7.6, 1, 'GÜÇ NEREDEN?'),
    (7.6, 12.0, 2, 'ZİNCİR'),
    (12.0, 17.0, 3, 'VİTES'),
    (17.0, 22.4, 4, 'SERBEST TEKER'),
    (22.4, 25.6, 5, 'PEDALA BAS!'),
    (25.6, 28.8, None, 'HEPSİ BİR ARADA'),
    (28.8, 30.4, None, '1 PEDAL =\n6,3 METRE'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.2, 6.0, 'AYAĞIN KRANKI ÇEVİRİR'),
    (6.0, 7.6, 'KRANK AYNAKOLU ÇEVİRİR'),
    (8.0, 9.8, '48 DİŞ ÖNDE, 16 DİŞ ARKADA'),
    (9.8, 12.0, '1 PEDAL = 3 TEKER TURU'),
    (12.6, 15.3, 'BÜYÜK DİŞLİ = KOLAY YOKUŞ'),
    (15.3, 17.0, 'KÜÇÜK DİŞLİ = HIZ'),
    (17.4, 19.4, 'PEDAL DURUR, TEKER DÖNER'),
    (19.4, 22.4, 'MANDALLAR DİŞLERİ ATLAR'),
    (22.8, 25.6, 'MANDALLAR KİLİTLENİR!'),
    (29.0, 30.4, '3 TUR x 2,1 M TEKER'),
    (34.0, 99.0, TITLE[1]),
]


def _pedal(t):
    a = math.radians(crank(t))
    return (BB[0] + CRANK_L * math.sin(a), BB[1] + CRANK_L * math.cos(a), 9)


def _crank_mid(t):
    a = math.radians(crank(t))
    return (BB[0] + 9 * math.sin(a), BB[1] + 9 * math.cos(a), 6.5)


def _pawl(t):
    a = math.radians(-body(t) + 90)
    return (REAR[0] + 2.6 * math.cos(a), REAR[1] + 2.6 * math.sin(a), 1.2)


LABELS = [
    (4.3, 7.4, 'PEDAL', _pedal, (60, -40)),
    (4.8, 7.4, 'KRANK', _crank_mid, (-70, -50)),
    (5.4, 7.4, 'AYNAKOL', (BB[0] + 3.0, BB[1] - RING_R * 0.97, 4.4), (-60, 66)),
    (8.2, 11.8, 'ZİNCİR', (-20, RING_R * 0.62 + 2.4, 4.2), (0, -60)),
    (8.7, 11.8, '48 DİŞ', (BB[0] + RING_R, 0, 4), (40, 60)),
    (9.2, 11.8, '16 DİŞ', (REAR[0] - 5.1, 0, 4.6), (-40, 60)),
    (12.4, 16.8, 'ARKA DİŞLİLER', (REAR[0], REAR[1] - 7, 3), (-30, 80)),
    (18.2, 22.2, 'MANDAL', _pawl, (70, -60)),
    (18.7, 22.2, 'CIRCIR DİŞLERİ', (REAR[0] - 3.3, REAR[1] + 2.0, 1.0), (-50, 80)),
]

FOLLOW = (31.6, 33.6)
