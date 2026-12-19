# -*- coding: utf-8 -*-
"""Fermuar videosu: senaryo, diş geometrisi, sürgü konumu (görüntü + ses ortak)"""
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
        return 'jacket'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri -----------------------------------------------------------------------------
P = 2.0                  # diş aralığı (bir taraf)
Y0, Y1 = -60.0, 60.0     # fermuar boyu
NT = int((Y1 - Y0) / P)
TAPE_W = 7.0
BASE_X = 2.4             # diş tabanı merkezden uzaklık
SL_BOT, SL_TOP = -3.0, 4.0   # sürgü gövdesi (s'ye göre)
OPEN_IN = 1.9            # kanal ağzında ayrılma
SPREAD = 0.42            # sürgüden sonra açılma eğimi
MAX_OPEN = 15.0

# dişin profili (sol diş; sağ diş aynası). Kırlangıç kuyruğu: taban - boyun - kafa
TOOTH = [(-BASE_X, -0.48), (-1.0, -0.48), (-1.0, -0.35), (0.2, -0.35), (0.2, -0.48), (1.0, -0.48),
         (1.0, 0.48), (0.2, 0.48), (0.2, 0.35), (-1.0, 0.35), (-1.0, 0.48), (-BASE_X, 0.48)]


def left_y(k):
    return Y0 + k * P


def right_y(k):
    return Y0 + k * P + P / 2


# --- sürgü hareketi -----------------------------------------------------------------------
ACC = [(26.4, 1.6), (28.0, 0.8), (28.8, 0.4), (29.2, 0.4), (29.6, 0.2), (29.8, 0.2), (30.0, 0.2), (30.2, 0.2)]


def slider(t):
    """mekanizma sahnesinde sürgü merkezinin y konumu"""
    if t < 8.0:
        return 10.0
    if t < 13.0:
        return 10.0 + 10.0 * (t - 8.0) / 5.0
    if t < 18.0:
        return 20.0 + 6.0 * (t - 13.0) / 5.0
    if t < 23.0:
        return 26.0 - 12.0 * ramp(t, 18.2, 22.8)
    if t < 26.4:
        return 14.0 + 30.0 * ramp(t, 23.0, 23.6)
    for k, (a, d) in enumerate(ACC):
        if a <= t < a + d:
            x = (t - a) / d
            lo, hi = -30.0, 44.0
            return hi + (lo - hi) * sm(x) if k % 2 == 0 else lo + (hi - lo) * sm(x)
    return 44.0


def jacket_slider(t):
    """ceket sahnesi: başta aşağıdan yukarı kapanır, sonda tekrar açılır (döngü)"""
    if t < 15.0:
        return -58.0 + 110.0 * ramp(t, 0.35, 1.75)
    return 52.0 - 110.0 * ramp(t, 31.5, 32.9)


def slider_at(t, kind):
    return jacket_slider(t) if kind == 'jacket' else slider(t)


def slider_speed(t, h=1 / 120):
    k = 'jacket' if scene(t) == 'jacket' else 'mech'
    return (slider_at(t + h, k) - slider_at(t - h, k)) / (2 * h)


def sep(d):
    """sürgü merkezine göre y farkı d olan dişin yana açılması"""
    if d < SL_BOT:
        return 0.0
    if d < SL_TOP:
        x = (d - SL_BOT) / (SL_TOP - SL_BOT)
        return OPEN_IN * x ** 1.6
    return min(MAX_OPEN, OPEN_IN + SPREAD * (d - SL_TOP) + 0.004 * (d - SL_TOP) ** 2)


def sep_slope(d, h=0.25):
    return (sep(d + h) - sep(d - h)) / (2 * h)


def pull(t):
    """kuvvet testi: bantlar yana çekilir"""
    return ramp(t, 23.9, 24.4) * (1 - ramp(t, 25.9, 26.3))


def closed_count(t):
    s = slider_at(t, 'jacket' if scene(t) in ('jacket', 'trans_in', 'trans_out') else 'mech')
    return int(max(0, min(NT, (s + SL_BOT - Y0) / P)))


def top_plate_lift(t):
    """üst kapak kaldırılır (içi görünsün)"""
    return ramp(t, 12.9, 13.6) * (1 - ramp(t, 22.9, 23.5))


# --- kamera: t, x, y_offset(sürgüye göre ya da mutlak), yaw, pitch, ölçek, takip ------------
CAM = [
    (0.0, 0, 0, -18, 14, 2.6, 0),
    (2.6, 0, 0, -18, 14, 2.6, 0),
    (3.6, 0, 0, -24, 30, 13.0, 1),
    (8.0, 0, 0, -24, 30, 13.0, 1),
    (8.6, 0, 0, -20, 34, 13.5, 1),
    (12.8, 0, 0, -20, 34, 13.5, 1),
    (13.6, 0, 1.0, -10, 50, 22.0, 1),
    (22.8, 0, 1.0, -10, 50, 22.0, 1),
    (23.6, 0, -4, -6, 26, 12.0, 2),
    (26.3, 0, -4, -6, 26, 12.0, 2),
    (26.9, 0, 6, -22, 24, 4.4, 3),
    (30.2, 0, 6, -22, 24, 4.4, 3),
    (31.2, 0, 0, -18, 14, 2.6, 0),
]


def _cam_raw(t):
    k = CAM
    if t <= k[0][0]:
        return k[0][1:]
    for a, b in zip(k, k[1:]):
        if t <= b[0]:
            x = sm((t - a[0]) / (b[0] - a[0]))
            out = [a[i] + (b[i] - a[i]) * x for i in range(1, 6)]
            return tuple(out) + ((a[6], b[6], x),)
    return k[-1][1:]


def _target_y(mode, t, oy):
    if mode == 0:
        return 0.0
    if mode == 1:
        return slider(t) + oy - 1.0
    if mode == 2:
        return -4.0 + oy * 0
    return 6.0


def cam(t):
    r = _cam_raw(t)
    x, oy, yaw, pitch, s = r[:5]
    if len(r) > 5 and isinstance(r[5], tuple):
        ma, mb, f = r[5]
        y = _target_y(ma, t, oy) * (1 - f) + _target_y(mb, t, oy) * f
    else:
        y = _target_y(r[5], t, oy)
    return x, y, yaw, pitch, s


def shake(t):
    for t0, a0 in ((24.1, 1.6), (25.1, 1.6)):
        d = t - t0
        if 0 <= d < 0.3:
            a = a0 * (1 - d / 0.3)
            return a * math.sin(d * 90), a * math.cos(d * 70)
    return 0.0, 0.0


# --- HUD ------------------------------------------------------------------------------------
def hud(t):
    sc = scene(t)
    if sc != 'mech':
        return 'GERÇEK HIZ'
    if t < 26.4:
        return '8x YAVAŞ'
    for k, (a, d) in enumerate(ACC):
        if a <= t < a + d:
            if t - a < 0.3 and k in (1, 2, 4):
                return 'x2 HIZLI!'
            return {0: '4x YAVAŞ', 1: '2x YAVAŞ', 2: 'GERÇEK HIZ', 3: 'GERÇEK HIZ'}.get(k, '2x HIZLI')
    return '2x HIZLI'


def hud_right(t):
    return 'DİŞ %03d/%03d' % (closed_count(t), NT)


TITLE = ('FERMUAR NASIL\nÇALIŞIR?', 'İÇİNDE: 120 KÜÇÜK KANCA')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.0, 1, 'DİŞLER'),
    (8.0, 12.8, 2, 'SÜRGÜ'),
    (12.8, 18.0, 3, 'KİLİTLENME'),
    (18.0, 23.0, 4, 'AÇMA'),
    (23.0, 26.4, 5, 'ÇEK BAKALIM!'),
    (26.4, 29.0, None, 'HEPSİ BİR ARADA'),
    (29.0, 30.4, None, 'SANİYEDE\n60 DİŞ'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.2, 6.0, 'SOL VE SAĞ DİŞLER SIRAYLA'),
    (6.0, 8.0, 'HER DİŞİN KAFASI VAR'),
    (8.4, 10.6, 'SÜRGÜNÜN İÇİ Y ŞEKLİNDE'),
    (10.6, 12.8, 'İKİ SIRAYI BİRBİRİNE İTER'),
    (13.6, 15.8, 'KAFA, BOŞLUĞA OTURUR'),
    (15.8, 18.0, 'ARTIK KANCA GİBİ KİLİTLİ'),
    (18.4, 20.6, 'AŞAĞI ÇEKİNCE...'),
    (20.6, 23.0, 'KAMA DİŞLERİ AYIRIR'),
    (23.6, 26.4, 'YANDAN ÇEKİNCE AÇILMAZ!'),
    (29.2, 30.4, 'HEPSİ TEK HAREKETLE'),
    (34.0, 99.0, TITLE[1]),
]


def _left_tooth_near(t, dy=-5.0):
    s = slider(t)
    k = int(round((s + dy - Y0) / P))
    return (left_y(k) * 0 - BASE_X + 0.3 - sep(left_y(k) - s), left_y(k), 0.8)


def _right_tooth_near(t, dy=-5.0):
    s = slider(t)
    k = int(round((s + dy - Y0 - P / 2) / P))
    return (BASE_X - 0.3 + sep(right_y(k) - s), right_y(k), 0.8)


def _head(t):
    s = slider(t)
    k = int(round((s - 7.0 - Y0) / P))
    return (0.6, left_y(k), 0.8)


def _slider_body(t):
    return (3.4, slider(t) - 1.0, 1.6 + 8 * top_plate_lift(t))


def _wedge(t):
    return (0.0, slider(t) + 3.0, 1.0)


def _tape(t):
    return (-BASE_X - 4.0, slider(t) - 8.0, 0.2)


LABELS = [
    (4.4, 7.8, 'SOL DİŞ', lambda t: _left_tooth_near(t, 9.0), (-60, 60)),
    (4.9, 7.8, 'SAĞ DİŞ', lambda t: _right_tooth_near(t, 9.0), (60, 60)),
    (5.6, 7.8, 'BANT', _tape, (-40, -80)),
    (6.4, 7.8, 'KAFA', _head, (60, -70)),
    (8.6, 12.6, 'SÜRGÜ', _slider_body, (80, -60)),
    (9.4, 12.6, 'ÇEKME KULAĞI', lambda t: (0.0, slider(t) - 5.0, 3.2), (-60, 70)),
    (14.0, 17.8, 'KAMA', _wedge, (70, -70)),
    (14.6, 17.8, 'Y KANAL', lambda t: (-1.6, slider(t) + 0.5, 0.9), (-70, 60)),
]

FOLLOW = (31.6, 33.6)
