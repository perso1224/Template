# -*- coding: utf-8 -*-
"""Diferansiyel videosu: senaryo, dönüş açıları, kamera, yazılar (görüntü + ses ortak).
`python3 ctl.py` -> timeline.json (grab.mjs okur)"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
N = 1551
DUR = N / 30.0
T_IN0, T_IN1 = 10.0, 11.0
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


_kj = json.load(open(os.path.join(HERE, 'kicks.json')))
BEATS, BEAT = _kj['beats'], _kj['period']


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


TURN = near_beat(31.9)                # viraj başlar
ICE = near_beat(39.9)                 # bir teker buza girer
ALL = near_beat(43.6)
SWAPS = [ALL + 2 * BEAT * i for i in range(8) if ALL + 2 * BEAT * i < 46.9]


def wc(t):
    """kafes açısal hızı (rad/sn)"""
    return 1.25 + .35 * ramp(t, ALL, ALL + .6) - .35 * ramp(t, 47.2, 48)


def dd(t):
    """hız farkı: iç = 1-d, dış = 1+d"""
    if t < ICE:
        return .5 * ramp(t, TURN, TURN + 1.6) * (1 - ramp(t, 38.6, 39.4))
    if t < ALL:
        return ramp(t, ICE, ICE + .9) * (1 - ramp(t, ALL - .4, ALL))
    d = 0.0
    for i, s in enumerate(SWAPS):
        d += ((.55 if i % 2 == 0 else -.55) - d) * ramp(t, s, s + .3)
    return d * (1 - ramp(t, 46.6, 47))


def ice(t):
    return ramp(t, ICE - .5, ICE) * (1 - ramp(t, ALL - .4, ALL))


_SUB = 8
_ph = [(0.0, 0.0)]
for _i in range(N * _SUB):
    _t = _i / (FPS * _SUB)
    _w = wc(_t) / (FPS * _SUB)
    _ph.append((_ph[-1][0] + _w, _ph[-1][1] + _w * dd(_t)))


def phases(t):
    c, d = _ph[min(len(_ph) - 1, int(round(t * FPS * _SUB)))]
    return c, c - d, c + d


OMEGA = .36


def car_w(t):
    return OMEGA * (t if t < 30 else t - DUR)


def kick(t, tau=.12):
    b = [x for x in BEATS if x <= t + 1e-4]
    return math.exp(-(t - b[-1]) / tau) * _kj['strength'][len(b) - 1] if b else 0.0


# --- kamera: (t, hedef x, y, z, yön°, yükseklik°, uzaklık); yön 0 = önden, 90 = arabanın solundan
CAM_D = [
    (10.0, 0, 0, 0, 200, 24, 8.0),
    (11.2, 0, 0, 0, 196, 22, 10.0),
    (12.2, 0, -.2, .3, 178, 22, 18.0),
    (14.6, 0, -.3, .8, 38, 26, 20.0),
    (17.6, 0, -.3, .8, 28, 23, 20.0),
    (18.6, -.1, .0, .95, 46, 30, 7.6),
    (24.4, -.1, .0, .95, 64, 24, 7.6),
    (25.5, .05, 0, 0, 44, 22, 7.0),
    (31.2, .05, 0, 0, 26, 30, 7.0),
    (32.4, .05, 0, 0, 40, 26, 6.0),
    (35.8, .05, 0, 0, 58, 22, 6.0),
    (36.9, 0, -.5, .5, 34, 20, 19.5),
    (39.4, 0, -.5, .5, 26, 18, 19.5),
    (43.3, 0, -.5, .5, -28, 18, 19.5),
    (44.2, 0, -.3, .5, 20, 26, 19.0),
    (46.4, 0, -.3, .5, 48, 26, 17.0),
    (48.0, 0, 0, 0, 60, 24, 9.0),
]
CAM_C = [
    (0.0, .4, .6, -.6, 205, 24, 13.5),
    (3.0, .4, .6, -.6, 205, 24, 13.5),
    (4.4, .8, .0, -3.4, 196, 44, 23.0),
    (9.2, .8, .0, -3.4, 208, 40, 23.0),
    (10.6, 0, .95, -2.0, 200, 24, 6.0),
    (11.0, 0, .95, -2.0, 200, 24, 5.0),
    (40.0, 0, .95, -2.0, 205, 24, 5.0),
    (47.0, 0, .95, -2.0, 205, 24, 5.0),
    (48.6, .4, .6, -.6, 205, 24, 13.5),
    (52.0, .4, .6, -.6, 205, 24, 13.5),
]


def cam(t, kind):
    k = CAM_D if kind == 'dif' else CAM_C
    e = k[0] if t <= k[0][0] else k[-1]
    for a, b in zip(k, k[1:]):
        if a[0] <= t < b[0]:
            x = sm((t - a[0]) / (b[0] - a[0]))
            e = [t] + [p + (q - p) * x for p, q in zip(a[1:6], b[1:6])] + [math.exp(math.log(a[6]) + (math.log(b[6]) - math.log(a[6])) * x)]
    d = e[6] * (1 - .025 * kick(t))
    az, el = math.radians(e[4]), math.radians(e[5])
    tg = [e[1], e[2], e[3]]
    return [tg[0] + d * math.cos(el) * math.sin(az), tg[1] + d * math.sin(el), tg[2] + d * math.cos(el) * math.cos(az)], tg


# --- yazılar --------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    return 'YAVAŞ ÇEKİM'


def hud_right(t):
    if scene(t) != 'mech':
        return 'VİRAJ'
    if ICE <= t < ALL:
        return 'BUZ'
    return 'VİRAJ' if abs(dd(t)) > .08 else 'DÜZ YOL'


TITLE = ('DİFERANSİYEL\nNASIL ÇALIŞIR?', 'VİRAJIN GİZLİ KAHRAMANI')
BANNERS = [
    (0.0, 3.2, None, TITLE[0]),
    (3.3, 10.0, 1, 'VİRAJ SORUNU'),
    (11.1, 18.2, 2, 'İÇİNE BAKALIM'),
    (18.2, 25.0, 3, 'GÜÇ GİRİŞİ'),
    (25.0, TURN, 4, 'DÜZ YOLDA'),
    (TURN, ICE - .5, 5, 'VİRAJDA'),
    (ICE - .5, ALL, 6, 'BİR TEKER BUZDA'),
    (ALL, 47.0, None, 'HEPSİ BİR ARADA'),
    (50.3, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 3.2, TITLE[1]),
    (3.9, 6.0, 'DIŞ TEKER DAHA UZUN YOL GİDER'),
    (6.0, 8.0, 'YANİ DAHA HIZLI DÖNMELİ'),
    (8.0, 10.0, 'TEK MİL OLSA TEKER KAYARDI'),
    (12.0, 15.0, 'ARKA AKSIN TAM ORTASINDA'),
    (15.0, 18.2, 'MOTOR ŞAFTI BURAYA GELİR'),
    (18.8, 20.8, 'ŞAFT KÜÇÜK DİŞLİYİ ÇEVİRİR'),
    (20.8, 22.8, 'O DA AYNA DİŞLİYİ ÇEVİRİR'),
    (22.8, 25.0, 'HIZ DÜŞER, TORK ARTAR'),
    (25.5, 27.6, 'KAFES AYNAYLA BİRLİKTE DÖNER'),
    (27.6, 29.8, 'ARA DİŞLİLER YERİNDE SABİT'),
    (29.8, TURN, 'İKİ TEKER AYNI HIZDA'),
    (TURN + .4, 34.0, 'ARA DİŞLİLER DÖNMEYE BAŞLAR'),
    (34.0, 36.4, 'BİRİNİ YAVAŞLAT, ÖBÜRÜ HIZLANIR'),
    (36.4, ICE - .5, 'İÇ TEKER YAVAŞ, DIŞ TEKER HIZLI'),
    (ICE, 41.8, 'BUZDAKİ TEKER BOŞA DÖNER'),
    (41.8, ALL, 'YERDEKİ TEKER KIPIRDAMAZ'),
    (ALL + .4, 47.0, 'BİR SOLA, BİR SAĞA...'),
    (50.4, 99.0, TITLE[1]),
]


def spider(t):
    c = phases(t)[0]
    s = 1 if math.cos(c - 1.15) >= 0 else -1    # kameraya bakan
    return (.15, s * .72 * math.cos(c), s * .72 * math.sin(c))


def cage(t):
    c = phases(t)[0]
    s = 1 if math.cos(c - 1.15) >= 0 else -1
    return (.75, s * 1.15 * math.cos(c), s * 1.15 * math.sin(c))


LABELS = [
    (4.2, 9.6, 'İÇ TEKER', (1.9, .95, -2.0), (-50, -70)),
    (4.7, 9.6, 'DIŞ TEKER', (-1.9, .95, -2.0), (45, -80)),
    (13.6, 17.9, 'ŞAFT', (0, 0, 4.2), (10, 80)),
    (14.1, 17.9, 'AYNA DİŞLİ', (-.5, 1.6, 0), (40, -85)),
    (14.6, 17.9, 'AKS', (2.3, .1, 0), (50, -80)),
    (15.1, 17.9, 'TEKER', (-3.5, 1.3, .4), (-20, -70)),
    (19.2, 24.2, 'KÜÇÜK DİŞLİ', (.0, -.3, 1.75), (-40, 120)),
    (20.9, 24.2, 'AYNA DİŞLİ', (-.45, 1.35, .9), (-50, -60)),
    (25.8, 31.4, 'KAFES', cage, (75, -70)),
    (27.7, 31.4, 'ARA DİŞLİ', spider, (-95, -50)),
    (28.6, 31.4, 'AKS DİŞLİSİ', (.62, -.2, .6), (65, 75)),
    (32.8, 35.9, 'ARA DİŞLİ', spider, (-95, -50)),
    (37.0, 39.2, 'İÇ TEKER', (3.5, 1.3, .3), (-10, -70)),
    (37.3, 39.2, 'DIŞ TEKER', (-3.5, 1.3, .3), (10, -80)),
    (40.6, 43.3, 'BUZ', (-3.5, -1.5, 2.4), (40, 50)),
    (41.9, 43.3, 'DURUYOR', (3.5, 1.3, .3), (-5, -70)),
]
POPS = [(near_beat(1.0), 'VIJJJ!', 1.1, 0), (TURN, 'VİRAJ!', .8, 1), (ICE, 'KAYDI!', .8, 1)] + \
       [(s, 'SOL!' if i % 2 == 0 else 'SAĞ!', .55, 1) for i, s in enumerate(SWAPS)]
FOLLOW = (48.3, 50.2)

if __name__ == '__main__':
    TL = []
    for i in range(N):
        t, q = i / FPS, {}
        if scene(t) != 'mech':
            p, g = cam(t, 'araba')
            q['araba'] = {'st': {'w': car_w(t), 'hop': .05 * kick(t)}, 'cam': p, 'tg': g}
        if scene(t) != 'desk':
            p, g = cam(t, 'dif')
            c, l, r = phases(t)
            q['dif'] = {'st': {'c': c, 'l': l, 'r': r, 'ice': ice(t)}, 'cam': p, 'tg': g}
        TL.append(q)
    json.dump(TL, open(os.path.join(HERE, 'timeline.json'), 'w'))
