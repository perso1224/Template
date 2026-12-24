# -*- coding: utf-8 -*-
"""Sprey şişesi videosu: senaryo, geometri, pompa döngüleri, kamera, yazılar (görüntü + ses ortak).

Birim: mm. Yan kesit: x = sağ (meme sağa bakar), y = yukarı, z = kameraya doğru. Kesit düzlemi z = 0.
Şişenin ağzı y=0'da, emme borusu x=0 ekseninde."""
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
BOT_R, BOT_Y0, BOT_Y1 = 30.0, -150.0, -30.0     # şişe gövdesi
NECK_R = 13.0
LEVEL = -52.0                                    # sıvı seviyesi
TUBE_RO, TUBE_RI = 2.2, 1.4
TUBE_Y0, TUBE_Y1 = -146.0, 34.0
# gövde (kafa) dikdörtgenleri: (x0, x1, y0, y1)
HOUSING = [(-9.0, 9.0, 0.0, 64.0), (9.0, 24.0, 40.0, 64.0), (24.0, 40.0, 52.0, 64.0)]
COLLAR = (-15.0, 15.0, -4.0, 10.0)
NOZZLE = (40.0, 44.5, 53.5, 60.5)
# iç kanallar
BORE = (-2.4, 24.0, 44.0, 52.0)                  # piston haznesi
CAGE_LO = (-2.4, 2.4, 35.0, 44.0)                # alt bilye kafesi
SEAT_LO = 36.0
BALL_LO = 1.7
CAGE_UP = (-2.2, 2.2, 52.0, 58.6)
SEAT_UP = 53.0
BALL_UP = 1.4
TOP_CH = (0.0, 40.4, 56.0, 58.0)                 # memeye giden kanal
SWIRL = (40.4, 43.4, 55.0, 59.0)
HOLE_X, HOLE_Y, HOLE_R = 44.5, 57.0, 0.35
PX_REST, PX_PRESS = 14.0, 9.0                    # piston başının x'i
PISTON_L = 16.0
PIVOT = (31.0, 62.0)
TRIG_L = 46.0


# --- müzik vuruş ızgarası -------------------------------------------------------------------
_kj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kicks.json')))
BEATS = _kj['beats']
BEAT = _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


# --- pompa döngüleri: (sıkma başı, sıkma sonu, bırakma başı, bırakma sonu, yavaşlık) ----------
def _acc(a, nb):
    d = nb * BEAT
    return (a, a + 0.4 * d, a + 0.5 * d, a + 0.95 * d, nb)


SLOW = (near_beat(8.6), near_beat(12.9), near_beat(13.8), near_beat(18.4), 8)
NOZ = (near_beat(19.9), near_beat(21.6), near_beat(21.9), near_beat(22.7), 4)
ACC = []
_a = near_beat(23.5)
for _nb, _n in ((4, 2), (2, 2), (1, 4), (0.5, 99)):
    for _ in range(_n):
        if _a + 0.95 * _nb * BEAT > T_OUT0 - 0.05:
            break
        ACC.append(_acc(_a, _nb))
        _a += _nb * BEAT
MECH_CYCLES = [SLOW, NOZ] + ACC
DESK_CYCLES = [(near_beat(0.9), near_beat(0.9) + 0.3, near_beat(0.9) + 0.4, near_beat(0.9) + 0.8, 1),
               (near_beat(32.3), near_beat(32.3) + 0.3, near_beat(32.3) + 0.4, near_beat(32.3) + 0.8, 1)]
ALL = sorted(DESK_CYCLES + MECH_CYCLES)


def _pf(c, t):
    a, b, r0, r1, nb = c
    if c is SLOW:
        up = 0.15 * ramp(t, a, a + 0.6) + 0.85 * clamp((t - a - 0.6) / (b - a - 0.6))
    else:
        up = ramp(t, a, b)
    return up * (1 - ramp(t, r0, r1))


def cycle_at(t):
    for c in ALL:
        if c[0] - 1e-6 <= t < c[3] + 0.3:
            return c
    return None


def press(t):
    c = cycle_at(t)
    return _pf(c, t) if c else 0.0


def phase(t):
    """('press'|'release', 0..1) ya da None"""
    c = cycle_at(t)
    if not c:
        return None
    a, b, r0, r1, nb = c
    if a <= t < b:
        return 'press', (t - a) / (b - a)
    if r0 <= t < r1:
        return 'release', (t - r0) / (r1 - r0)
    return None


def lifts(t):
    ph = phase(t)
    up = lo = 0.0
    if ph and ph[0] == 'press':
        up = 1.0 * min(1.0, math.sin(math.pi * ph[1]) * 2.5)
    if ph and ph[0] == 'release':
        lo = 1.1 * min(1.0, math.sin(math.pi * ph[1]) * 2.5)
    return lo, up


def flows(t):
    """(çıkan, emilen) toplam akış — sıkış sayısı cinsinden"""
    out = inn = 0.0
    for c in ALL:
        if t <= c[0]:
            break
        a, b, r0, r1, nb = c
        out += min(1.0, _pf(c, min(t, b))) if t < b else 1.0
        if t >= r0:
            inn += 1.0 - _pf(c, min(t, r1)) if t < r1 else 1.0
    return out, inn


def slow(t):
    c = cycle_at(t)
    if scene(t) != 'mech':
        return 1
    if c is None:
        if 8.4 <= t < 19.0:
            return 8
        if 19.0 <= t < 23.0:
            return 4
        return 1
    return c[4]


def piston_x(t):
    return PX_REST + (PX_PRESS - PX_REST) * press(t)


def trig_angle(t):
    """tetiğin pivot etrafındaki açısı (sıkınca alt ucu şişeye doğru)"""
    rod_end = piston_x(t) + PISTON_L
    return math.asin(clamp((PIVOT[0] - rod_end) / (PIVOT[1] - 48.0), -1, 1))


def shots(t):
    return sum(1 for c in MECH_CYCLES if t >= c[0])


# --- kamera: (t, x, y, yaw, pitch, ölçek) -----------------------------------------------------
CAM = [
    (3.6, 10.0, -40.0, -22, 8, 2.3),
    (8.4, 10.0, -40.0, -16, 6, 2.3),
    (9.4, 17.0, 42.0, -14, 6, 7.0),
    (13.6, 17.0, 42.0, -14, 6, 7.0),
    (14.4, 12.0, 30.0, -12, 6, 5.6),
    (18.8, 12.0, 30.0, -12, 6, 5.6),
    (19.6, 41.8, 57.0, -8, 4, 42.0),
    (22.9, 41.8, 57.0, -8, 4, 42.0),
    (23.7, 16.0, 38.0, -16, 6, 5.8),
    (30.4, 16.0, 38.0, -16, 6, 5.8),
]
DESK_CAM = (75.0, -55.0, 0.0, -20, 14, 1.55)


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
                u = (math.log(b0[5]) - math.log(a0[5]))
                s = math.exp(math.log(a0[5]) + u * x)
                # hedefi ekran uzayında kaydır (zum sırasında hedef ekranda düz gitsin)
                w = x if abs(u) < 1e-6 else (1 / a0[5] - 1 / s) / (1 / a0[5] - 1 / b0[5])
                return (a0[1] + (b0[1] - a0[1]) * w, a0[2] + (b0[2] - a0[2]) * w, 0.0,
                        a0[3] + (b0[3] - a0[3]) * x, a0[4] + (b0[4] - a0[4]) * x, s)
    return (a[1], a[2], 0.0, a[3], a[4], a[5])


def cut_z(t):
    if scene(t) == 'desk':
        return None
    return 0.0 + 40 * (1 - ramp(t, 3.9, 4.9)) + 40 * ramp(t, T_OUT0, T_OUT1)


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    s = slow(t)
    c = cycle_at(t)
    if c in ACC:
        i = ACC.index(c)
        if i and ACC[i - 1][4] > c[4] and t - c[0] < 0.3:
            return 'x2 HIZLI!'
    return {8: '8x YAVAŞ', 4: '4x YAVAŞ', 2: '2x YAVAŞ', 1: 'GERÇEK HIZ', 0.5: '2x HIZLI'}[s]


def hud_right(t):
    if scene(t) != 'mech':
        return 'SIKIŞ 00'
    return 'SIKIŞ %02d' % shots(t)


TITLE = ('SPREY ŞİŞESİ\nNASIL ÇALIŞIR?', 'İÇİNDE İKİ MİNİK BİLYE')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.4, 1, 'İÇİNE BAKALIM'),
    (8.4, 13.6, 2, 'SIKINCA'),
    (13.6, 19.0, 3, 'BIRAKINCA'),
    (19.0, 23.0, 4, 'MEMEDE'),
    (23.0, 28.6, None, 'HEPSİ BİR ARADA'),
    (28.6, 30.4, None, 'FIŞ! FIŞ!\nFIŞ!'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.9, 6.6, 'ORTADAN KESTİK'),
    (6.6, 8.4, 'BİR POMPA + BİR BORU'),
    (9.4, 11.0, 'PİSTON SIVIYI SIKIŞTIRIR'),
    (11.0, 12.3, 'ALT BİLYE KAPANIR'),
    (12.3, 13.6, 'ÜST BİLYE AÇILIR'),
    (13.8, 15.6, 'YAY PİSTONU GERİ İTER'),
    (15.6, 17.2, 'ALT BİLYE AÇILIR'),
    (17.2, 19.0, 'SIVI BORUDAN EMİLİR'),
    (19.6, 21.2, 'SIVI GİRDAPTA DÖNER'),
    (21.2, 23.0, 'ZERRELERE AYRILIR'),
    (28.8, 30.4, 'HER SIKIŞTA ~1 ML'),
    (34.0, 99.0, TITLE[1]),
]


def ball_lo_c(t):
    return (0.0, SEAT_LO + BALL_LO - 0.5 + lifts(t)[0], 0.0)


def ball_up_c(t):
    return (0.0, SEAT_UP + BALL_UP - 0.4 + lifts(t)[1], 0.0)


def _trig_tip(t):
    a = trig_angle(t)
    return (PIVOT[0] - (TRIG_L - 8) * math.sin(a), PIVOT[1] - (TRIG_L - 8) * math.cos(a), 0.0)


LABELS = [
    (5.2, 8.2, 'TETİK', _trig_tip, (60, 30)),
    (5.7, 8.2, 'MEME', (43.0, 60.0, 0.0), (40, -70)),
    (6.2, 8.2, 'BORU', (0.0, -90.0, 0.0), (-80, -30)),
    (6.7, 8.2, 'SIVI', (-18.0, -110.0, 0.0), (-40, 60)),
    (9.8, 13.4, 'PİSTON', lambda t: (piston_x(t) + 4.0, 48.0, 0.0), (30, 90)),
    (10.3, 13.4, 'YAY', lambda t: (piston_x(t) * 0.5, 48.0, 0.0), (-60, 110)),
    (11.0, 13.4, 'ALT BİLYE', ball_lo_c, (-70, 70)),
    (12.3, 13.4, 'ÜST BİLYE', ball_up_c, (-60, -80)),
    (15.6, 18.6, 'ALT BİLYE', ball_lo_c, (-80, 40)),
    (17.2, 18.6, 'SIVI', (0.0, 20.0, 0.0), (-80, 40)),
    (19.8, 22.8, 'GİRDAP', (41.9, 57.0, 0.0), (-60, -90)),
    (21.2, 22.8, 'DELİK', (HOLE_X, HOLE_Y, 0.0), (40, 90)),
]

FOLLOW = (31.6, 33.6)
