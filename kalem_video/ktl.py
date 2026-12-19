# -*- coding: utf-8 -*-
"""Tükenmez kalem videosu: senaryo, geometri, kamera, yazılar (görüntü + ses ortak).

Birim: mm. Kalem dik durur, y = kalem ekseni (bilyenin ucu y=0'da kağıda değer), x = sağ, z = kameraya doğru.
Kesit düzlemi z = 0 kalemin tam ekseninden geçer."""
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
    return sm((t - t0) / (t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'desk'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri --------------------------------------------------------------------------------
RB = 0.35                  # bilye yarıçapı (0.7 mm)
RC = 0.37                  # bilye yuvası yarıçapı
LIP = 0.25                 # ucun ağzı (bilyeyi tutar)
NECK = 7.5                 # ucun tüpe giren boynu
CH_R = 0.16                # mürekkep kanalı
TIP_TOP = 9.0
TUBE_RO, TUBE_RI = 1.6, 1.15
TUBE_Y0, TUBE_Y1 = 7.5, 128.0
BODY_RO, BODY_RI = 4.0, 3.2
BODY_Y0, BODY_Y1 = 3.2, 140.0
PLUG_Y1 = 143.0
PAPER_T = 0.12             # kağıt kalınlığı (y: -PAPER_T..0)


def tip_r(y):
    """pirinç ucun dış yarıçapı"""
    if y < 4.0:
        return 0.48 + (y - LIP) * (1.3 - 0.48) / (4.0 - LIP)
    if y >= NECK:
        return 1.1
    return 1.3


def body_ro(y):
    if y < 15.0:
        return 1.45 + (y - BODY_Y0) * (BODY_RO - 1.45) / (15.0 - BODY_Y0)
    if y > BODY_Y1:
        return 3.6
    return BODY_RO


def body_ri(y):
    if y < NECK:
        return tip_r(y)
    if y < 18.0:
        return TUBE_RO
    return BODY_RI


# --- müzik vuruş ızgarası -------------------------------------------------------------------
_KJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')
_kj = json.load(open(_KJ))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


# --- yazma hızı: kağıdın bilyenin altından kayma hızı (mm/sn) --------------------------------
W0 = near_beat(13.6)          # yazmaya başla (ağır çekim)
W1 = 19.0
A0 = near_beat(23.9)          # hepsi bir arada
ACC_NB = [(4, 8), (2, 8), (1, 8), (0.5, 99)]   # (yavaşlık, kaç vuruş)
ACC = []
_t = A0
for _nb, _n in ACC_NB:
    _e = min(T_OUT0, _t + _n * BEAT)
    ACC.append((_t, _e, _nb))
    _t = _e
    if _t >= T_OUT0:
        break
REAL = 40.0                   # gerçek yazma hızı ~40 mm/sn (görsel ölçek)


def _kick_surge(t):
    """her vuruşta kalem bir 'darbe' ile ilerler"""
    i = np.searchsorted(BEATS, t + 1e-6) - 1
    if i < 0:
        return 1.0
    d = t - BEATS[i]
    return 0.55 + 1.35 * math.exp(-d / 0.12)


def speed(t):
    if W0 <= t < W1:
        return REAL / 8 * ramp(t, W0, W0 + 0.6) * (1 - ramp(t, W1 - 0.8, W1)) * _kick_surge(t)
    for a, b, nb in ACC:
        if a <= t < b:
            return REAL / nb * ramp(t, A0, A0 + 0.4) * _kick_surge(t)
    return 0.0


_TT = np.arange(0, DUR + 0.01, 0.001)
_SS = np.concatenate([[0], np.cumsum([speed(x) * 0.001 for x in _TT[:-1]])])


def S(t):
    """kağıdın toplam kayması (mm) = yazılan çizgi uzunluğu"""
    return float(np.interp(t, _TT, _SS))


def ball_angle(t):
    """bilye dönüşü (radyan, saat yönü negatif) + yazmadan önce yuvada sallanma"""
    wob = 0.5 * math.sin((t - 11.0) * 3.0) * ramp(t, 11.0, 11.6) * (1 - ramp(t, 13.0, 13.6))
    return -S(t) / RB + wob


# --- mürekkep seviyesi (hava bölümünde hızlandırılmış azalma) --------------------------------
INK_FULL = 104.0


def ink_top(t):
    if t < 20.4:
        return INK_FULL
    return INK_FULL - 70.0 * ramp(t, 20.4, 22.8)


def ink_used(t):
    return (INK_FULL - ink_top(t)) / (INK_FULL - TUBE_Y0)


# --- kamera: (t, hedef_x, ekran_yukarı_px, yaw, pitch, ölçek px/mm) ----------------------------
# hedef y = ekran_yukarı_px / ölçek (ucun ekrandaki konumu sabit kalsın diye logaritmik zum)
CAM = [
    (3.6, 0.0, 250, -22, 8, 3.7),
    (8.4, 0.0, 250, -14, 6, 3.7),
    (10.2, 0.0, 70, -6, 3, 190.0),
    (13.4, 0.0, 70, -6, 3, 190.0),
    (14.0, -0.15, 70, -8, 4, 150.0),
    (18.8, -0.15, 70, -8, 4, 150.0),
    (20.2, 0.0, 250, -20, 6, 3.9),
    (23.0, 0.0, 250, -20, 6, 3.9),
    (23.8, -0.4, 60, -10, 5, 70.0),
    (30.4, -0.4, 60, -10, 5, 70.0),
]
DESK_CAM = (-10.0, 6.0, 8.0, -24, 38, 3.0)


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
                s = math.exp(math.log(a0[5]) + (math.log(b0[5]) - math.log(a0[5])) * x)
                up = a0[2] + (b0[2] - a0[2]) * x
                return (a0[1] + (b0[1] - a0[1]) * x, up / s, 0.0, a0[3] + (b0[3] - a0[3]) * x,
                        a0[4] + (b0[4] - a0[4]) * x, s)
    return (a[1], a[2] / a[5], 0.0, a[3], a[4], a[5])


def cut_z(t):
    if scene(t) == 'desk':
        return None
    return 0.0 + 12 * (1 - ramp(t, 3.9, 4.9)) + 12 * ramp(t, T_OUT0, T_OUT1)


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    if 20.2 <= t < 23.0:
        return '100x HIZLI'
    if W0 <= t < W1:
        return '8x YAVAŞ'
    for k, (a, b, nb) in enumerate(ACC):
        if a <= t < b:
            if k and t - a < 0.3:
                return 'x2 HIZLI!'
            return {4: '4x YAVAŞ', 2: '2x YAVAŞ', 1: 'GERÇEK HIZ', 0.5: '2x HIZLI'}[nb]
    return 'GERÇEK HIZ'


def hud_right(t):
    if scene(t) == 'mech' and t >= W0 and not (19.0 <= t < 23.0):
        return 'ÇİZGİ %04.1f mm' % S(t) if S(t) < 100 else 'ÇİZGİ %4d mm' % int(S(t))
    if scene(t) != 'mech':
        return 'MÜREKKEP %100'
    return 'MÜREKKEP %%%d' % int(round(100 * (1 - 0.66 * ink_used(t))))


TITLE = ('TÜKENMEZ KALEM\nNASIL ÇALIŞIR?', 'UCUNDA MİNİK BİR BİLYE')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.4, 1, 'İÇİNE BAKALIM'),
    (8.4, 13.5, 2, 'UÇTAKİ SIR'),
    (13.5, 19.0, 3, 'YAZARKEN'),
    (19.0, 23.0, 4, 'HAVA GİRER'),
    (23.0, 28.4, None, 'HEPSİ BİR ARADA'),
    (28.4, 30.4, None, '~2 KM ÇİZGİ!'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.9, 6.6, 'ORTADAN KESTİK'),
    (6.6, 8.4, 'İÇİ MÜREKKEP DOLU TÜP'),
    (10.2, 11.8, 'ÇAPI SADECE 0.7 MM'),
    (11.8, 13.5, 'YUVASINDA SERBEST DÖNER'),
    (13.6, 15.4, 'KAĞIT BİLYEYİ DÖNDÜRÜR'),
    (15.4, 17.2, 'BİLYE MÜREKKEBİ ALIR'),
    (17.2, 19.0, 'VE KAĞIDA SÜRER'),
    (20.2, 21.6, 'MÜREKKEP AZALDIKÇA'),
    (21.6, 23.0, 'ARKADAN HAVA GİRER'),
    (28.6, 30.4, 'TEK BİR KALEMLE'),
    (34.0, 99.0, TITLE[1]),
]


def _ink_label(t):
    return (0.0, min(ink_top(t), 60.0), 0.0)


def _ball_film(t):
    a = math.radians(20)
    return (RB * math.cos(a) * 1.02, RB + RB * math.sin(a), 0.0)


def _trail(t):
    return (-0.55, 0.02, 0.0)


LABELS = [
    (5.2, 8.2, 'GÖVDE', (BODY_RO, 95.0, 0.0), (60, -40)),
    (5.7, 8.2, 'TÜP', (TUBE_RO, 118.0, 0.0), (-70, -50)),
    (6.2, 8.2, 'MÜREKKEP', _ink_label, (70, 40)),
    (6.7, 8.2, 'UÇ', (1.0, 4.0, 0.0), (-60, 30)),
    (10.6, 13.3, 'BİLYE', (0.0, RB, 0.0), (90, 90)),
    (11.2, 13.3, 'YUVA', (-0.62, 1.2, 0.0), (-40, -110)),
    (11.8, 13.3, 'MÜREKKEP', (0.0, 1.5, 0.0), (80, -120)),
    (14.6, 18.6, 'MÜREKKEP', _ball_film, (70, -90)),
    (15.8, 18.6, 'ÇİZGİ', _trail, (40, 60)),
    (20.6, 22.8, 'HAVA', (0.0, 132.0, 0.0), (70, 30)),
    (21.2, 22.8, 'MÜREKKEP', _ink_label, (-80, 30)),
]

FOLLOW = (31.6, 33.6)


# --- masa sahnesi: el yazısı izi (trokoid ilmekler), kağıt düzleminde (x, z) -----------------
def script_point(u):
    """u mm yol -> kağıt üstünde (x, z)"""
    a = u / 2.2
    return (-34.0 + 1.25 * a - 3.2 * math.sin(a) * 0.9, 6.0 - 4.2 * math.cos(a) + 1.2 * math.sin(a * 0.37))


def desk_u(t):
    """masada yazılan yol uzunluğu (u)"""
    if t < T_IN0:
        return 4.0 + 52.0 * t
    return 4.0 + 36.0 * max(0.0, t - T_OUT1)
