# -*- coding: utf-8 -*-
"""Saat videosu: senaryo, mekanizma geometrisi, zamanlama (görüntü + ses ortak)"""
import math

import numpy as np

FPS = 30
DUR = 35.0
T_IN0, T_IN1 = 2.6, 3.6
T_OUT0, T_OUT1 = 30.4, 31.2
START_SEC = 10 * 3600 + 8 * 60 + 30   # 10:08:30


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return sm((t - t0) / (t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'room'
    if T_IN1 <= t < T_OUT0:
        return 'clock'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- mekanizma geometrisi (birim ~ mm) ----------------------------------------------
MOD = 0.5
BARREL = (-6.0, -44.0)
CENTER = (2.9, -19.6)
THIRD = (19.8, -13.4)
ESCAPE = (12.6, 2.0)
ANCHOR = (12.6, 19.0)
PEND_PIV = (12.6, 27.0)
PEND_L = 82.0
ESC_R = 12.0

# --- zaman: saat-saniyesi hızı ---------------------------------------------------------
ACC_T0, ACC_STEP, ACC_N = 25.4, 0.7, 6


def clock_rate(t):
    if t < 4.0:
        return 1.0
    if t < 12.0:
        return 0.0
    if t < 17.0:
        return 0.25
    if t < 21.6:
        return 1.0
    if t < ACC_T0:
        return 60.0
    if t < T_OUT0:
        k = min(ACC_N, int((t - ACC_T0) / ACC_STEP))
        return 60.0 * 2 ** k
    return 1.0


# demo / kontrolsüz boşalma: kaçış çarkı açısına ek hareket (derece/sn)
def extra_rate(t):
    if 8.3 <= t < 10.2:
        return 24.0 * ramp(t, 8.3, 8.8)
    if 10.2 <= t < 11.65:
        return 30.0 + 4200.0 * ramp(t, 10.2, 11.3)
    return 0.0


_TS = np.arange(0, DUR + 0.5, 0.001)
_TAU = np.concatenate([[0], np.cumsum([clock_rate(x) * 0.001 for x in _TS[:-1]])])
_EX = np.concatenate([[0], np.cumsum([extra_rate(x) * 0.001 for x in _TS[:-1]])])
# boşalmadan sonra dişleri hizala (12 derecenin katı)
_i = int(11.65 / 0.001)
_snap = math.ceil(_EX[_i] / 12.0) * 12.0 - _EX[_i]
_EX[_i:] += _snap * np.clip((_TS[_i:] - 11.65) / 0.08, 0, 1)


def tau(t):
    return float(np.interp(t, _TS, _TAU))


def step_fn(x):
    n = math.floor(x)
    f = x - n
    return n + sm(f / 0.12)


def escape_deg(t):
    """kaçış çarkı açısı: her saniyede 6 derece, ani adımlarla"""
    return 6.0 * step_fn(tau(t)) + float(np.interp(t, _TS, _EX))


def pend_amp(t):
    if 3.6 <= t < 12.0:
        return 7.0 * (1 - ramp(t, 3.6, 4.4)) + 7.0 * ramp(t, 11.8, 12.6) * 0
    if 12.0 <= t < 12.8:
        return 7.0 * ramp(t, 12.0, 12.6)
    return 7.0


def pend_deg(t):
    return pend_amp(t) * math.sin(math.pi * tau(t))


def anchor_lift(t):
    """çapanın kaldırılması (0 = takılı)"""
    return ramp(t, 7.9, 8.3) * (1 - ramp(t, 11.6, 11.8))


def wind(t):
    """zemberek kurulumu: 0=gevşek 1=sıkı, kurma mili açısı"""
    w = 0.25 + 0.7 * ramp(t, 4.2, 7.2)
    return w, w * 1440.0


def gear_angles(t):
    e = escape_deg(t)
    w, wa = wind(t)
    return dict(escape=-e, third=e / 7.5, center=-e / 60.0, barrel=e / 720.0, arbor=-wa + e / 720.0,
                sec=e, minute=e / 60.0, hour=e / 720.0)


def clock_seconds(t):
    return START_SEC + escape_deg(t) / 6.0


# --- kamera (mekanizma) : t, hx, hy, yaw, pitch, ölçek -----------------------------------
CAM = [
    (3.0, 2, -30, -30, 18, 6.0),
    (3.7, -4, -40, -26, 16, 5.0),
    (7.6, -4, -40, -20, 14, 5.0),
    (8.2, 6, -22, -24, 14, 3.9),
    (11.8, 6, -22, -22, 14, 3.9),
    (12.4, 12, 6, -20, 12, 7.2),
    (16.7, 12, 6, -24, 12, 7.2),
    (17.4, 10, -22, -30, 12, 3.3),
    (21.3, 10, -22, -30, 12, 3.3),
    (21.9, 6, -10, -14, 8, 4.0),
    (25.2, 6, -10, -14, 8, 4.0),
    (26.0, 8, -20, -26, 14, 3.4),
    (30.0, 8, -20, -28, 14, 3.5),
    (31.2, 4, -14, -20, 10, 9.0),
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
    d = t - 11.65
    if 0 <= d < 0.35:
        a = 2.5 * (1 - d / 0.35)
        return a * math.sin(d * 90), a * math.cos(d * 70)
    return 0.0, 0.0


# --- HUD -------------------------------------------------------------------------------
def hud(t):
    sc = scene(t)
    if sc != 'clock':
        return 'GERÇEK HIZ'
    if t < 7.8:
        return 'KURULUYOR'
    if t < 10.2:
        return 'YAVAŞ ÇEKİM'
    if t < 11.7:
        return 'KONTROLSÜZ!'
    if t < 12.0:
        return 'DURDU'
    if t < 17.0:
        return '4x YAVAŞ'
    if t < 21.6:
        return 'GERÇEK HIZ'
    if t < ACC_T0:
        return '60x HIZLI'
    x = t - ACC_T0
    k = min(ACC_N, int(x / ACC_STEP))
    if 1 <= k <= ACC_N and x - k * ACC_STEP < 0.3:
        return 'x2 HIZLI!'
    return '%dx HIZLI' % (60 * 2 ** k)


TITLE = ('SAAT NASIL\nÇALIŞIR?', 'İÇİNDE: GÜNDE 86.400 TİK')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 7.8, 1, 'ENERJİ NEREDEN?'),
    (7.8, 12.0, 2, 'DİŞLİLER'),
    (12.0, 17.0, 3, 'KAÇIŞ ÇARKI'),
    (17.0, 21.6, 4, 'SARKAÇ'),
    (21.6, 25.4, 5, 'AKREP VE\nYELKOVAN'),
    (25.4, 28.8, None, 'HEPSİ BİR ARADA'),
    (28.8, 30.4, None, 'GÜNDE 86.400\nTİK'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.2, 6.0, 'KURDUKÇA YAY SIKIŞIR'),
    (6.0, 7.8, 'YAY ENERJİ DEPOLAR'),
    (8.4, 10.2, 'BÜYÜK DİŞLİ KÜÇÜĞÜ HIZLANDIRIR'),
    (10.2, 11.0, 'FREN OLMASA...'),
    (11.0, 12.0, 'BİR ANDA BOŞALIRDI!'),
    (12.4, 14.4, 'ÇAPA ÇARKI TUTUP BIRAKIR'),
    (14.4, 17.0, 'HER TİKTE YARIM DİŞ'),
    (17.4, 19.4, 'HER SALINIM 1 SANİYE'),
    (19.4, 21.6, 'RİTMİ SARKAÇ BELİRLER'),
    (22.0, 23.6, '60 TİK = YELKOVAN 1 DAKİKA'),
    (23.6, 25.4, '12 SAAT = AKREP 1 TUR'),
    (29.0, 30.4, 'SARKAÇ HİÇ DURMAZ'),
    (34.0, 99.0, TITLE[1]),
]


def _bob(t):
    a = math.radians(pend_deg(t))
    return (PEND_PIV[0] + PEND_L * math.sin(a), PEND_PIV[1] - PEND_L * math.cos(a), -9)


def _hand(name, r):
    def f(t):
        c = ESCAPE if name == 'sec' else CENTER
        off = {'sec': (START_SEC % 60) * 6.0, 'minute': (START_SEC % 3600) * 0.1, 'hour': (START_SEC % 43200) / 120.0}[name]
        a = math.radians(90 - (gear_angles(t)[name] + off))
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), 9)
    return f


LABELS = [
    (4.4, 7.7, 'ZEMBEREK', (BARREL[0] + 10, BARREL[1] + 4, -2), (70, -70)),
    (5.0, 7.7, 'KURMA MİLİ', (BARREL[0], BARREL[1], 4), (-60, 70)),
    (8.5, 11.7, '96 DİŞ', (BARREL[0] - 18, BARREL[1] - 14, 0), (-20, 60)),
    (8.9, 11.7, '64 DİŞ', (CENTER[0] - 14, CENTER[1] + 6, 2), (-50, -40)),
    (9.3, 11.7, '60 DİŞ', (THIRD[0] + 13, THIRD[1] - 6, -2), (40, 50)),
    (9.7, 11.7, 'PİNYON', (ESCAPE[0], ESCAPE[1], -2), (60, -50)),
    (12.6, 16.8, 'KAÇIŞ ÇARKI', (ESCAPE[0] - 9, ESCAPE[1] - 7, 2), (-50, 70)),
    (13.2, 16.8, 'ÇAPA', (ANCHOR[0] + 6, ANCHOR[1] - 6, 2), (60, -50)),
    (17.6, 21.4, 'SARKAÇ', lambda t: (PEND_PIV[0] + 40 * math.sin(math.radians(pend_deg(t))),
                                       PEND_PIV[1] - 40 * math.cos(math.radians(pend_deg(t))), -9), (70, -30)),
    (18.2, 21.4, 'AĞIRLIK', _bob, (70, 30)),
    (22.0, 25.2, 'SANİYE', _hand('sec', 9), (60, -40)),
    (22.5, 25.2, 'YELKOVAN', _hand('minute', 20), (60, -30)),
    (23.0, 25.2, 'AKREP', _hand('hour', 12), (-60, 50)),
]

FOLLOW = (32.2, 33.6)
CHIME_T = 31.9


def hand_deg(t):
    """ibrelerin saat yönünde 12'den açısı (derece)"""
    g = gear_angles(t)
    return dict(sec=g['sec'] + (START_SEC % 60) * 6.0, minute=g['minute'] + (START_SEC % 3600) * 0.1,
                hour=g['hour'] + (START_SEC % 43200) / 120.0)


# kapanıştaki saat çalışı tam 12:00:00'a denk gelsin
START_SEC = int(round(43200 - escape_deg(CHIME_T) / 6.0))
