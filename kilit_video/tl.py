# -*- coding: utf-8 -*-
"""Kilit videosu: senaryo, zamanlama ve kilit geometrisi (görüntü + ses ortak)"""
import math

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
        return 'door'
    if T_IN1 <= t < T_OUT0:
        return 'lock'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri ------------------------------------------------------------------
PLUG_R = 8.0
PLUG_X0, PLUG_X1 = -3.2, 40.0
PIN_X = [6.0, 13.0, 20.0, 27.0, 34.0]
PIN_R = 1.3
CH_R = 1.55
REST_TIP = -5.0          # anahtar yokken alt pim ucu
TOP_Y = 29.5             # kanal tavanı
DRIVER_L = 6.0
KEY_FULL = -3.2          # tam takılı anahtarın omuz konumu
KEY_TRAVEL = 46.0
RIGHT_H = [-1.0, 2.0, 0.0, 3.0, -2.0]
WRONG_H = [2.6, -1.8, 2.8, -1.5, 1.0]
KEY_TOP = 4.0
KEY_BOT = -6.5
KEY_PIN_L = [PLUG_R - h for h in RIGHT_H]   # alt pim boyu (doğru anahtarla tam çizgide)


def key_profile(heights):
    """anahtar dış hattı (yerel x: içeri doğru, y: yukarı) + delik halkası"""
    top = []
    for i in reversed(range(5)):
        c = PIN_X[i] - KEY_FULL
        h = heights[i]
        top += [(c + 2.4, KEY_TOP), (c + 0.5, h), (c - 0.5, h), (c - 2.4, KEY_TOP)]
    outer = [(0, KEY_BOT), (38.5, KEY_BOT), (41.5, -3.0), (41.5, 1.5), (39.5, KEY_TOP)] + top + [(0, KEY_TOP), (-2, 6.5)]
    for k in range(13):
        a = math.radians(62 + k * (236 / 12))
        outer.append((-13 + 11 * math.cos(a), 12 * math.sin(a)))
    outer += [(-2, -8.5)]
    hole = [(-17 + 3.4 * math.cos(a), 3.4 * math.sin(a)) for a in [k * 2 * math.pi / 12 for k in range(12)]]
    return [outer, hole[::-1]]


def key_top_at(heights, lx):
    """anahtarın yerel x'teki üst kenar yüksekliği (yoksa None)"""
    if lx < 0 or lx > 41.5:
        return None
    if lx > 39.5:
        return KEY_TOP - (lx - 39.5) * 1.25
    y = KEY_TOP
    for i in range(5):
        c = PIN_X[i] - KEY_FULL
        d = abs(lx - c)
        if d < 2.4:
            h = heights[i]
            y = h if d <= 0.5 else h + (KEY_TOP - h) * (d - 0.5) / 1.9
    return y


# --- kilit durumu ------------------------------------------------------------------
CYC_T0 = 25.2
CYC = []
_t = CYC_T0
for d in [1.6, 0.8, 0.4, 0.2] + [0.1] * 40:
    CYC.append((_t, d))
    _t += d


def cycle_at(t):
    for i, (c0, d) in enumerate(CYC):
        if c0 <= t < c0 + d:
            return i, (t - c0) / d, d
    return len(CYC) - 1, 0.999, 0.1


def state(t):
    """key: none/wrong/right, ins 0..1, psi (derece, - = açma yönü), blocked, aligned"""
    s = dict(key='none', ins=0.0, psi=0.0, blocked=False, aligned=0, open=False)
    if t < 12.3:
        if 10.0 <= t < 11.6:
            s['psi'] = -2.2 * abs(math.sin((t - 10.0) * math.pi * 5))
            s['blocked'] = True
        return s
    if t < 16.2:
        s['key'] = 'wrong'
        s['ins'] = ramp(t, 12.3, 13.8) - ramp(t, 15.4, 16.1)
        if 14.2 <= t < 15.2:
            s['psi'] = -2.2 * abs(math.sin((t - 14.2) * math.pi * 5))
            s['blocked'] = True
        return s
    s['key'] = 'right'
    if t < CYC_T0:
        s['ins'] = ramp(t, 16.5, 19.0)
        if t >= 19.2:
            s['aligned'] = min(5, int((t - 19.2) / 0.28) + 1)
        s['psi'] = -90 * ramp(t, 22.0, 23.6)
        s['open'] = s['psi'] < -60
        return s
    i, p, d = cycle_at(t)
    if p < 0.25:
        s['psi'] = -90 * (1 - sm(p / 0.25))
        s['ins'] = 1.0
    elif p < 0.5:
        s['ins'] = 1 - sm((p - 0.25) / 0.25)
    elif p < 0.75:
        s['ins'] = sm((p - 0.5) / 0.25)
    else:
        s['ins'] = 1.0
        s['psi'] = -90 * sm((p - 0.75) / 0.25)
    s['aligned'] = 5 if s['ins'] > 0.999 else 0
    s['open'] = s['psi'] < -60
    return s


def key_offset(ins):
    return KEY_FULL - KEY_TRAVEL * (1 - ins)


def pin_tips(st):
    """her alt pimin uç yüksekliği (göbek yerel koordinatında)"""
    out = []
    hs = RIGHT_H if st['key'] == 'right' else WRONG_H
    off = key_offset(st['ins'])
    for x in PIN_X:
        y = REST_TIP
        if st['key'] != 'none':
            k = key_top_at(hs, x - off)
            if k is not None:
                y = max(y, k)
        out.append(y)
    return out


# --- kamera (kilit sahnesi): t, hedef x, hedef y, yaw, pitch, ölçek ----------------
CAM = [
    (3.0, 14, 9, -40, 24, 8.75),
    (3.7, 14, 9, -38, 22, 7.75),
    (7.8, 16, 9, -14, 14, 7.50),
    (8.3, 22, 10, -16, 12, 9.00),
    (11.9, 22, 10, -16, 12, 9.00),
    (12.4, 10, 6, -22, 16, 6.25),
    (16.0, 10, 6, -22, 16, 6.25),
    (16.5, 10, 6, -18, 14, 6.25),
    (18.9, 18, 8, -16, 12, 8.25),
    (21.3, 18, 8, -16, 12, 8.25),
    (21.9, 26, 4, -46, 26, 6.75),
    (24.9, 26, 4, -46, 26, 6.75),
    (25.6, 14, 6, -28, 18, 5.50),
    (30.0, 14, 6, -26, 18, 5.75),
    (31.2, 4, 2, -30, 18, 11.25),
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


# --- kapı sahnesi --------------------------------------------------------------------
def door_state(t):
    """kapıdaki anahtar (0=dışarıda, 1=takılı), kapı açısı (derece)"""
    if t < T_IN1:
        return dict(ins=ramp(t, 0.3, 1.6), ang=0.0, turn=0.0)
    ins = 1.0 - ramp(t, 34.3, 34.95)
    turn = ramp(t, 31.3, 31.7) * (1 - ramp(t, 33.7, 33.9))
    ang = 75 * (ramp(t, 31.8, 32.8) - ramp(t, 33.5, 34.2))
    return dict(ins=ins, ang=ang, turn=turn)


# --- HUD -------------------------------------------------------------------------------
def hud(t):
    sc = scene(t)
    st = state(t)
    if sc != 'lock':
        ds = door_state(t)
        return 'GERÇEK HIZ', (5 if ds['ins'] > 0.99 else 0), ds['ang'] > 5 or ds['turn'] > 0.5
    lab = 'GERÇEK HIZ'
    if t < 8.0:
        lab = 'DURDURULDU'
    elif 12.3 <= t < 13.8:
        lab = '2x YAVAŞ'
    elif 16.5 <= t < 19.0:
        lab = '4x YAVAŞ'
    elif 22.0 <= t < 23.6:
        lab = '2x YAVAŞ'
    elif t >= CYC_T0:
        i, p, d = cycle_at(t)
        f = int(round(1.6 / d))
        lab = 'GERÇEK HIZ' if f == 1 else '%dx HIZLI' % f
        c0 = CYC[i][0]
        if 1 <= i <= 4 and t - c0 < 0.3:
            lab = 'x2 HIZLI!'
    al = st['aligned']
    return lab, al, st['open']


TITLE = ('KİLİT NASIL\nÇALIŞIR?', 'İÇİNDE: 100.000 İHTİMAL')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.0, 1, 'İÇİNDE NE VAR?'),
    (8.0, 12.2, 2, 'NEDEN DÖNMEZ?'),
    (12.2, 16.2, 3, 'YANLIŞ ANAHTAR'),
    (16.2, 21.6, 4, 'DOĞRU ANAHTAR'),
    (21.6, 25.2, 5, 'ÇEVİR!'),
    (25.2, 28.6, None, 'HEPSİ BİR ARADA'),
    (28.6, 30.4, None, '100.000 FARKLI\nANAHTAR'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.2, 8.0, '5 PİM + 5 YAY'),
    (8.5, 10.0, 'ÜST PİMLER ÇİZGİYİ KESİYOR'),
    (10.0, 12.2, 'GÖBEK KİLİTLENİR!'),
    (12.6, 14.2, 'PİMLER YANLIŞ YÜKSEKLİKTE'),
    (14.2, 16.2, 'DÖNMEZ!'),
    (16.7, 19.2, 'HER DİŞ BİR PİMİ KALDIRIR'),
    (19.2, 21.6, 'HEPSİ TAM ÇİZGİDE!'),
    (22.0, 25.2, 'GÖBEK DÖNER, DİL ÇEKİLİR'),
    (28.8, 30.4, '5 PİM x 10 FARKLI BOY'),
    (34.0, 99.0, TITLE[1]),
]


def _cam_tip(t):
    a = math.radians(state(t)['psi'])
    return (41.5, 12 * math.cos(a), 12 * math.sin(a))


def _bolt(t):
    return (46, 0, 14 + bolt_off(state(t)['psi']))


def bolt_off(psi):
    return 12 * math.sin(math.radians(psi))


LABELS = [  # t0, t1, metin, dünya noktası (ya da fonksiyon), kutu ofseti
    (4.3, 7.9, 'GÖBEK', (34, -7.6, 0), (40, 60)),
    (4.9, 7.9, 'ALT PİM', (20, -1, 1.3), (-70, 70)),
    (5.4, 7.9, 'ÜST PİM', (27, 11, 1.3), (60, -40)),
    (5.9, 7.9, 'YAY', (34, 24, 1.3), (50, -40)),
    (6.4, 7.9, 'GÖVDE', (3, 26, 0), (-10, -46)),
    (8.7, 11.9, 'KESME ÇİZGİSİ', (38, 8, 0), (-20, -80)),
    (22.2, 24.9, 'KAM', _cam_tip, (-60, -50)),
    (22.6, 24.9, 'KİLİT DİLİ', _bolt, (40, 50)),
]

FOLLOW = (32.0, 33.6)
