# -*- coding: utf-8 -*-
"""Zımba videosu: senaryo, geometri, basma döngüleri (görüntü + ses ortak).

Eksenler: z = zımbanın boyu (arka -50, ön +50, kamera önde), x = genişlik, y = yukarı.
Tel (zımba teli) x-y düzleminde durur; kesit düzlemi z = ZS + 0.3 tam telin önünden geçer."""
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


def lin(t, t0, t1):
    return clamp((t - t0) / (t1 - t0))


def scene(t):
    if t < T_IN0 or t >= T_OUT1:
        return 'desk'
    if T_IN1 <= t < T_OUT0:
        return 'mech'
    return 'trans_in' if t < T_IN1 else 'trans_out'


# --- geometri -----------------------------------------------------------------------------
ZS = 40.0                 # telin çakıldığı z
ZH, YH = -46.0, 10.0      # menteşe
LEV = ZS - ZH             # kol uzunluğu (menteşe -> tel)
PAPER_B, PAPER_T = 4.0, 5.2   # kağıt alt/üst
LEG_X = 6.0
CROWN_W = 6.2
LEG_L = 3.2               # bacak boyu (taç altı)
CROWN_T = 0.4
STAPLE_Y0 = 5.4           # bekleyen telin bacak ucu (şarjör içinde)
PUSH = 3.4                # bıçağın teli itme mesafesi
MAG_LIFT = 6.0            # boşta şarjör ucunun kağıttan yüksekliği
BEND_R = 0.45             # örs oluğu bükme yarıçapı
STEP = 0.6                # tel aralığı (şerit)
PAPER_SHIFT = 16.0        # her çakıştan sonra kağıt kayar
CUT_Z = ZS + 0.3

# --- basma döngüleri ------------------------------------------------------------------------
# phonk vuruş ızgarası: tüm çakışlar (tel kağıda oturduğu an) bir kick'e denk gelir
import json as _json  # noqa: E402
import os as _os  # noqa: E402

_KJ = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'kicks.json')
if _os.path.exists(_KJ):
    _kj = _json.load(open(_KJ))
    BEATS = _kj['beats']
    BEAT = _kj['period']
else:
    BEAT = 60 / 130.0
    BEATS = [i * BEAT for i in range(80)]


def near_beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


def _cyc(impact, d):
    """vuruşa hizalı döngü: (basma başı, çakış, bırakma başı, bırakma sonu, ilerleme başı, ilerleme sonu)"""
    return (impact - 0.4 * d, impact, impact + 0.15 * d, impact + 0.4 * d, impact + 0.42 * d, impact + 0.57 * d)


_I = near_beat(13.4)
_SLOW = (8.4, _I, _I + 1.8, _I + 3.0, _I + 3.6, _I + 4.8)
ACC_NB = [4, 4, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 0.5, 0.5, 0.5, 0.5]
ACC = []
_imp = near_beat(23.0 + 0.4 * 4 * BEAT)
for _nb in ACC_NB:
    _d = _nb * BEAT
    if _imp + 0.6 * _d > T_OUT0 - 0.05:
        break
    ACC.append((_imp - 0.4 * _d, _d))
    _imp += _d
MECH_CYCLES = [_SLOW] + [_cyc(a + 0.4 * d, d) for a, d in ACC]
DESK_CYCLES = [_cyc(near_beat(1.0), 0.75), _cyc(near_beat(32.5), 0.75)]


def _press_p(c, t):
    """basma derinliği p: 0 boşta, 0.35 şarjör kağıda değer, 1 tel tamamen çakıldı"""
    a, b, r0, r1 = c[:4]
    if c is _SLOW:
        p = 0.35 * ramp(t, 8.4, 9.6) + 0.65 * lin(t, 9.6, _I)
    else:
        p = ramp(t, a, b)
    return p * (1 - ramp(t, r0, r1))


def cycles(kind):
    return MECH_CYCLES if kind == 'mech' else DESK_CYCLES


def state(t, kind='mech'):
    cs = cycles(kind)
    cur = None
    for c in cs:
        if t >= c[0]:
            cur = c
    shots = sum(1 for c in cs if t >= c[1])
    p = _press_p(cur, t) if (cur is not None and t < cur[3]) else 0.0
    adv, slot_empty, in_paper = 0.0, False, False
    if cur is not None and t >= cur[1]:
        adv = ramp(t, cur[4], cur[5])
        slot_empty = adv < 1.0
        in_paper = True
    hm = MAG_LIFT * (1 - sm(p / 0.35))
    off = PUSH * clamp((p - 0.35) / 0.65)
    px = 0.0
    if kind == 'mech':
        for c in cs:
            px -= PAPER_SHIFT * ramp(t, c[4], c[5])
    return dict(p=p, hm=hm, off=off, staple_off=None if in_paper else off, arm_lift=hm + PUSH - off, adv=adv,
                shots=shots, slot_empty=slot_empty, px=px, cur=cur)


def placed(t, kind='mech'):
    """kağıda çakılmış tellerin kağıt koordinatındaki x konumları"""
    return [PAPER_SHIFT * i for i, c in enumerate(cycles(kind)) if t >= c[1]] if kind == 'mech' else \
        [0.0 for c in cycles(kind) if t >= c[1]][-1:]


def leg_points(off, side, n=10):
    """bacak çizgisi (x, y) noktaları: taçtan uca. off = aşağı itilme"""
    top = STAPLE_Y0 + LEG_L - off
    bottom = STAPLE_Y0 - off
    x0 = side * LEG_X
    pts = []
    straight_end = max(bottom, PAPER_B)
    e = max(0.0, PAPER_B - bottom)  # örse çarpıp bükülen boy
    for k in range(n + 1):
        f = k / n
        pts.append((x0, top + (straight_end - top) * f))
    if e > 0:
        arc = min(e, BEND_R * math.pi / 2)
        m = 8
        cx = x0 - side * BEND_R
        for k in range(1, m + 1):
            th = (arc / BEND_R) * k / m
            pts.append((cx + side * BEND_R * math.cos(th), PAPER_B - BEND_R * math.sin(th)))
        rest = e - arc
        if rest > 0:
            x1, y1 = pts[-1]
            for k in range(1, 5):
                pts.append((x1 - side * rest * k / 4, y1))
    return pts


# --- kamera (hedef x, y, z, yaw, pitch, ölçek) ---------------------------------------------------
CAM = [
    (0.0, 0, 8, 8, -50, 20, 3.6),
    (2.6, 0, 8, 8, -50, 20, 3.6),
    (3.6, 0, 7, ZS, -30, 10, 14.0),
    (4.0, 0, 7, ZS, -30, 10, 14.0),
    (5.0, 0, 7, ZS, -5, 4, 17.0),
    (8.2, 0, 7, ZS, -5, 4, 17.0),
    (9.0, 0, 6.5, ZS, -4, 4, 19.0),
    (10.6, 0, 6.5, ZS, -4, 4, 19.0),
    (11.2, 4.6, 4.4, ZS, -3, 3, 40.0),
    (14.8, 4.6, 4.4, ZS, -3, 3, 40.0),
    (15.4, 0, 6.5, ZS, -4, 4, 19.0),
    (16.6, 0, 6.5, ZS, -4, 4, 19.0),
    (17.3, 0, 7, 2, -50, 30, 6.5),
    (18.6, 0, 7, 2, -50, 30, 6.5),
    (19.2, -16, 4.6, ZS, -3, 3, 26.0),
    (22.4, -16, 4.6, ZS, -3, 3, 26.0),
    (23.0, -6, 7, ZS, -8, 5, 13.0),
    (30.2, -6, 7, ZS, -8, 5, 13.0),
    (31.2, 0, 8, 8, -50, 20, 3.6),
]


def open_side(t):
    """yay görünsün diye şarjörün yakın yan duvarı gizlenir"""
    return 16.8 <= t < 19.0


def cam(t):
    k = CAM
    if t <= k[0][0]:
        return k[0][1:]
    for a, b in zip(k, k[1:]):
        if t <= b[0]:
            x = sm((t - a[0]) / (b[0] - a[0]))
            return tuple(a[i] + (b[i] - a[i]) * x for i in range(1, 7))
    return k[-1][1:]


def cut_z(t):
    """kesit: mekanizma sahnesinde düzlem önden gelir"""
    if scene(t) == 'desk':
        return None
    return CUT_Z + 60 * (1 - ramp(t, 3.9, 4.9)) + 60 * ramp(t, T_OUT0, T_OUT1)


def shake(t):
    for c in MECH_CYCLES:
        d = t - c[1]
        if 0 <= d < 0.25 and c is not _SLOW:
            a = 1.6 * (1 - d / 0.25)
            return a * math.sin(d * 90), a * math.cos(d * 70)
    return 0.0, 0.0


# --- HUD ------------------------------------------------------------------------------------
def hud(t):
    if scene(t) != 'mech':
        return 'GERÇEK HIZ'
    if not ACC or t < ACC[0][0]:
        return '8x YAVAŞ'
    names = {4: '4x YAVAŞ', 2: '2x YAVAŞ', 1: 'GERÇEK HIZ', 0.5: '2x HIZLI'}
    cur = None
    for k, (a, d) in enumerate(ACC):
        if t >= a:
            cur = k
    a, d = ACC[cur]
    nb = round(d / BEAT * 2) / 2
    if cur and d < ACC[cur - 1][1] - 1e-6 and t - a < 0.3:
        return 'x2 HIZLI!'
    return names.get(nb, '2x HIZLI')


def hud_right(t):
    kind = 'mech' if scene(t) == 'mech' else 'desk'
    st = state(t, kind)
    left = 33 - st['shots'] if kind == 'mech' else 33
    return 'TEL %02d' % max(0, left)


TITLE = ('ZIMBA NASIL\nÇALIŞIR?', 'İÇİNDE: KÜÇÜK BİR ÖRS')
BANNERS = [
    (0.0, 2.6, None, TITLE[0]),
    (3.7, 8.2, 1, 'İÇİNE BAKALIM'),
    (8.2, 11.0, 2, 'BASINCA'),
    (11.0, 15.0, 3, 'ÖRS BÜKER'),
    (15.0, 19.0, 4, 'BIRAKINCA'),
    (19.0, 23.0, 5, 'SONUÇ'),
    (23.0, 28.6, None, 'HEPSİ BİR ARADA'),
    (28.6, 30.4, None, 'ÇAT! ÇAT!\nÇAT!'),
    (33.8, 99.0, None, TITLE[0]),
]
SUBS = [
    (0.0, 2.6, TITLE[1]),
    (4.9, 6.6, 'ORTADAN KESTİK'),
    (6.6, 8.2, 'TELLER BİR ŞERİT HALİNDE'),
    (8.4, 9.6, 'ÖNCE ŞARJÖR İNER'),
    (9.6, 11.0, 'BIÇAK TELİ KESİP İTER'),
    (11.2, 13.0, 'BACAKLAR ÖRSE ÇARPAR'),
    (13.0, 15.0, 'OLUK ONLARI İÇE KIVIRIR'),
    (15.2, 17.0, 'KOL GERİ KALKAR'),
    (17.0, 19.0, 'YAY YENİ TELİ İTER'),
    (19.4, 23.0, 'BACAKLAR İÇE KİLİTLİ'),
    (28.8, 30.4, 'SANİYEDE 5 TEL'),
    (34.0, 99.0, TITLE[1]),
]


def _cur_staple(t):
    st = state(t)
    off = st['staple_off'] if st['staple_off'] is not None else PUSH
    return (0.0, STAPLE_Y0 + LEG_L + st['hm'] - off, ZS)


def _blade(t):
    st = state(t)
    return (-3.0, STAPLE_Y0 + LEG_L + CROWN_T + st['arm_lift'] + 0.8, ZS)


def _anvil(t):
    return (5.4, 3.5, ZS)


def _leg(t):
    st = state(t)
    off = st['staple_off'] if st['staple_off'] is not None else PUSH
    p = leg_points(off, 1)
    return (p[-1][0], p[-1][1], ZS)


def _spring(t):
    return (0.0, 10.1, -20.0)


LABELS = [
    (5.2, 8.0, 'TEL', _cur_staple, (70, -70)),
    (5.7, 8.0, 'BIÇAK', _blade, (-80, -60)),
    (6.2, 8.0, 'ÖRS', _anvil, (70, 80)),
    (6.7, 8.0, 'KAĞIT', (-14.0, 4.6, ZS), (-30, 90)),
    (11.6, 14.6, 'BACAK', _leg, (60, -90)),
    (12.2, 14.6, 'OLUK', _anvil, (40, 80)),
    (17.4, 18.8, 'YAY', _spring, (40, -90)),
    (17.8, 18.8, 'İTİCİ', lambda t: (0.0, 10.6, ZS - 0.35 - 20.0 - 1.0 + (STEP * state(t)['adv'] if state(t)['slot_empty'] else 0)), (-50, -110)),
]

FOLLOW = (31.6, 33.6)
