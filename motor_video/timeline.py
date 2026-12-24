# -*- coding: utf-8 -*-
"""Senaryo / zaman çizelgesi: hem görüntü hem ses bu dosyayı kullanır."""
import math

FPS = 30
DUR = 35.0
REAL_RATE = 3000 * 6.0        # 3000 devir/dk = 18000 derece/sn
SLOW256 = REAL_RATE / 256.0   # 70.3 derece/sn

# --- krank açısı (0 = üst ölü nokta, emme başlangıcı) -----------------------
ACC_T0, ACC_T = 23.4, 0.6     # hızlanma başlangıcı, her 0.6 sn'de 2 katı
ACC_DOUBLINGS = 8
ACC_T1 = ACC_T0 + ACC_T * ACC_DOUBLINGS


def _smooth(x):
    return x * x * (3 - 2 * x)


def _power(x):
    return 1 - (1 - x) ** 2.4


SEGS = [  # t0, t1, açı0, açı1, eğri
    (4.6, 7.4, -180.0, 0.0, _smooth),
    (8.0, 11.0, 0.0, 180.0, _smooth),
    (11.8, 14.8, 180.0, 360.0, _smooth),
    (16.4, 18.4, 360.0, 540.0, _power),
    (20.2, 23.0, 540.0, 720.0, _smooth),
]


def theta(t):
    if t >= ACC_T0:
        x = t - ACC_T0
        k = SLOW256 * ACC_T / math.log(2)
        if x <= ACC_DOUBLINGS * ACC_T:
            return 720.0 + k * (2 ** (x / ACC_T) - 1)
        th1 = 720.0 + k * (2 ** ACC_DOUBLINGS - 1)
        return th1 + REAL_RATE * (x - ACC_DOUBLINGS * ACC_T)
    th = -180.0
    for t0, t1, a0, a1, f in SEGS:
        if t < t0:
            return th
        if t <= t1:
            return a0 + (a1 - a0) * f((t - t0) / (t1 - t0))
        th = a1
    return th


def rate(t, dt=1e-3):
    return (theta(t + dt) - theta(t - dt)) / (2 * dt)


# --- sahne -------------------------------------------------------------------
# 'car' : dış sahne, 'engine': kesit motor
T_IN0, T_IN1 = 2.5, 3.4      # arabadan motora geçiş
T_OUT0, T_OUT1 = 29.6, 30.5  # motordan arabaya geçiş


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'car'
    if T_IN1 <= t < T_OUT0:
        return 'engine'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- kamera (motor sahnesi) --------------------------------------------------
CAM_KEYS = [  # t, cx, cy, zoom
    (3.0, 70, 205, 2.6),
    (3.6, 56, 212, 1.7),
    (6.2, 56, 212, 1.7),
    (7.4, 80, 150, 1.4),
    (7.9, 66, 112, 1.9),
    (11.1, 70, 116, 1.9),
    (11.6, 90, 122, 2.1),
    (14.9, 90, 122, 2.1),
    (15.4, 90, 104, 2.9),
    (16.3, 90, 106, 2.9),
    (16.7, 90, 132, 1.7),
    (18.3, 90, 140, 1.7),
    (18.8, 90, 178, 2.1),
    (19.7, 90, 178, 2.1),
    (20.1, 112, 114, 1.9),
    (23.1, 112, 114, 1.9),
    (24.4, 92, 158, 1.22),
    (28.4, 92, 160, 1.12),
    (29.4, 92, 156, 1.12),
    (30.5, 92, 156, 0.55),
]


def cam(t):
    k = CAM_KEYS
    if t <= k[0][0]:
        return k[0][1:]
    for a, b in zip(k, k[1:]):
        if t <= b[0]:
            x = _smooth((t - a[0]) / (b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * x for i in (1, 2, 3))
    return k[-1][1:]


def shake(t):
    """ateşleme patlamasında sarsıntı"""
    d = t - 16.4
    if 0 <= d < 0.45:
        a = 3.0 * (1 - d / 0.45)
        return a * math.sin(d * 90), a * math.cos(d * 70)
    return 0.0, 0.0


# --- HUD ---------------------------------------------------------------------
def hud(t):
    """(hız etiketi, gösterilen devir, gösterge 0..1)"""
    r = abs(rate(t))
    rpm = r / 6.0
    if t < T_IN1 or t >= T_OUT0:
        return 'GERÇEK HIZ', 3000, 1.0
    if t < 4.6:
        return 'MOTOR KAPALI', 0, 0.0
    if t < 7.6:
        return 'ÇALIŞTIRILIYOR', rpm, gauge_val(r)
    if 15.2 <= t < 16.4:
        return '1024x YAVAŞ', rpm, gauge_val(REAL_RATE / 1024)
    if t < ACC_T0:
        return '256x YAVAŞ', rpm, gauge_val(SLOW256)
    x = t - ACC_T0
    k = int(x / ACC_T)
    if k >= ACC_DOUBLINGS:
        lab = 'GERÇEK HIZ'
        if x - ACC_DOUBLINGS * ACC_T < 0.35:
            lab = 'x2 HIZLI!'
        return lab, rpm, 1.0
    if k >= 1 and x - k * ACC_T < 0.35:
        return 'x2 HIZLI!', rpm, gauge_val(r)
    return '%dx YAVAŞ' % (256 >> k), rpm, gauge_val(r)


def gauge_val(r):
    if r <= 1e-6:
        return 0.0
    v = 1 + math.log2(r / REAL_RATE) / 10.0
    return max(0.0, min(1.0, v))


# --- başlıklar ---------------------------------------------------------------
TITLE = ('ARABA MOTORU\nNASIL ÇALIŞIR?', 'İÇİNDE: SANİYEDE 100 PATLAMA')

BANNERS = [  # t0, t1, numara, başlık
    (0.0, 2.5, None, TITLE[0]),
    (3.5, 7.6, 1, 'NE ÇALIŞTIRIR?'),
    (7.6, 11.4, 2, 'EMME'),
    (11.4, 15.2, 3, 'SIKIŞTIRMA'),
    (15.2, 19.8, 4, 'ATEŞLEME!'),
    (19.8, 23.4, 5, 'EGZOZ'),
    (23.4, 28.4, None, 'HEPSİ BİR ARADA'),
    (28.4, 29.6, None, 'MOTOR: SANİYEDE\n100 PATLAMA'),
    (33.6, 99.0, None, TITLE[0]),
]

SUBS = [  # t0, t1, alt yazı
    (0.0, 2.5, TITLE[1]),
    (5.0, 7.6, 'AKÜ, MARŞ MOTORUNU ÇEVİRİR'),
    (8.3, 11.4, 'PİSTON İNER, KARIŞIM DOLAR'),
    (12.3, 15.2, 'SIKIŞAN KARIŞIM = DAHA ÇOK GÜÇ'),
    (15.5, 16.4, 'BUJİ KIVILCIM ÇAKAR'),
    (16.5, 18.6, 'PATLAMA PİSTONU İTER'),
    (18.6, 19.8, 'YUKARI-AŞAĞI = DÖNME'),
    (20.4, 23.4, 'YANMIŞ GAZ DIŞARI ATILIR'),
    (28.6, 29.6, '4 SİLİNDİR x 3000 DEVİR'),
    (33.8, 99.0, TITLE[1]),
]

# etiketler: t0, t1, metin, dünya noktası, kutu ofseti (metin katmanı px)
LABELS = [
    (3.9, 7.4, 'AKÜ', (22, 232), (10, -40)),
    (4.6, 7.4, 'MARŞ MOTORU', (40, 206), (30, -60)),
    (5.4, 7.4, 'VOLAN', (112, 208), (10, 50)),
    (8.2, 11.2, 'HAVA', (20, 96), (10, -46)),
    (8.7, 11.2, 'YAKIT', (47, 84), (20, -52)),
    (9.3, 11.2, 'EMME SUPABI', (76, 112), (70, 70)),
    (12.0, 15.0, 'PİSTON', (90, 140), (70, 60)),
    (15.5, 16.4, 'BUJİ', (90, 104), (60, -60)),
    (18.7, 19.7, 'KRANK MİLİ', (90, 186), (80, -70)),
    (20.5, 23.1, 'EGZOZ SUPABI', (104, 112), (-60, 70)),
    (21.2, 23.1, 'EGZOZ', (150, 101), (0, -56)),
]

FOLLOW = (30.7, 33.5)
FLASH_T = 16.4
