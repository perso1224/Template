# -*- coding: utf-8 -*-
"""'Asansör nasıl çalışır?' — kesitli bina, halat kopması ve güvenlik freni. Sanat 540x960 çizilir (x2), yazılar 360x640 (x3) -> 1080x1920."""
import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in ('motor_video', 'bisiklet_video', 'kilit_video'):
    sys.path.insert(0, os.path.join(HERE, '..', _p))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'ucak_motoru_video'))
import r3d  # noqa: E402
import r3n  # noqa: E402
import fx  # noqa: E402
import ctl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 540, 960
K = 1.5                                      # sanat / yazı ölçeği
OY = 470
_ys, _xs = np.mgrid[0:H, 0:W].astype(np.float32)
fx.W, fx.H, fx._xs, fx._ys = W, H, _xs, _ys
fx.VIGN = np.clip(1.0 - 0.45 * (((_xs - W / 2) / (W * .75)) ** 2 + ((_ys - H / 2) / (H * .75)) ** 2), .55, 1)[..., None]

# ---- canlı palet
SH_BACK = (52, 50, 120)
WALL_C, WALL_H = (255, 120, 90), (255, 175, 140)
SLAB = (225, 215, 240)
CABC = (255, 205, 70)
CAB_IN = (95, 215, 205)
STEEL = (190, 200, 230)
DARK = (70, 74, 130)
ROPE1, ROPE2 = (235, 240, 255), (130, 140, 185)
CWC = (255, 80, 150)
ROOMS = [(255, 170, 90), (110, 200, 255), (190, 130, 255), (120, 225, 140), (255, 130, 175)]

_kj = json.load(open(os.path.join(HERE, 'kicks.json')))
KICKS, KSTR = np.array(_kj['kicks']), np.array(_kj['strength'])


def kick(t, tau=0.12):
    i = np.searchsorted(KICKS, t + 1e-4) - 1
    return float(KSTR[i] * math.exp(-(t - KICKS[i]) / tau)) if i >= 0 else 0.0


# ------------------------------------------------------------------ parçalar
class Bag:
    """kutu/silindir toplayıcı"""

    def __init__(self):
        self.p = []

    def box(self, x0, x1, y0, y1, z0, z1, c, o, flat=False):
        T, N = r3n.box(x0, x1, y0, y1, z0, z1)
        self.p.append((T, N, c, o, flat))

    def cz(self, cx, cy, r, z0, z1, c, o, n=36, r0=0.0):
        """z ekseninde silindir"""
        for pr in ([(z0, r), (z1, r)], [(z1, r0), (z1, r)]):
            T, N = r3n.revolve(pr, n)
            self.p.append((T[..., [1, 2, 0]] + np.array([cx, cy, 0.]), N[..., [1, 2, 0]], c, o, False))

    def cy(self, cx, cz, r, y0, y1, c, o, n=20):
        for pr in ([(y0, r), (y1, r)], [(y1, 0.001), (y1, r)]):
            T, N = r3n.revolve(pr, n)
            self.p.append((T[..., [2, 0, 1]] + np.array([cx, 0., cz]), N[..., [2, 0, 1]], c, o, False))

    def into(self, sc, dy=0.0):
        d = np.array([0., dy, 0.])
        for T, N, c, o, f in self.p:
            sc.add(T + d, N, c, o, 1e9, f)


def person(b, x, z, shirt, pants, hair, o, y=0.0, up=0.0, back=False, s=1.0):
    """küçük piksel yolcu; up: kollar havada"""
    B = lambda x0, x1, y0, y1, z0, z1, c, k: b.box(x + x0 * s, x + x1 * s, y + y0 * s, y + y1 * s, z + z0 * s, z + z1 * s, c, o + k)
    skin = (255, 200, 160)
    B(-1.5, -.2, 0, 6.2, -.8, .8, pants, 0)
    B(.2, 1.5, 0, 6.2, -.8, .8, pants, 0)
    B(-1.6, 0, 0, .8, -.9, 1.5, (60, 40, 70), 1)
    B(.1, 1.7, 0, .8, -.9, 1.5, (60, 40, 70), 1)
    B(-1.9, 1.9, 6.2, 11.8, -1.1, 1.1, shirt, 2)
    for sg in (-1, 1):
        xa, xb = sorted((sg * 1.95, sg * 2.9))
        if up > .5:
            B(xa, xb, 11, 16, -.6, .6, shirt, 3)
            B(xa, xb, 16, 17, -.6, .6, skin, 4)
        else:
            B(xa, xb, 7, 11.6, -.6, .6, shirt, 3)
            B(xa, xb, 6, 7, -.6, .6, skin, 4)
    hy = 12.2
    B(-1.6, 1.6, hy, hy + 3.4, -1.5, 1.5, skin, 5)
    B(-1.8, 1.8, hy + 2.5, hy + 4.2 + 1.4 * up, -1.7, 1.7, hair, 6)
    B(-1.8, 1.8, hy + .8, hy + 3.2, -1.75, -.6 if not back else 1.75, hair, 6)
    if not back:
        for e in (-.8, .8):
            B(e - .25, e + .25, hy + 1.3, hy + (2.2 if up > .5 else 1.9), 1.5, 1.56, (30, 20, 50), 7)
        B(-.5, .5, hy + .4, hy + (1.0 if up > .5 else .6), 1.5, 1.56, (200, 60, 80), 7)


def _building():
    b = Bag()
    X0, X1 = ctl.SHAFT
    b.box(X0, X1, -14, 182, -13.5, -12, SH_BACK, 10)
    for k in range(33):                       # tuğla izleri
        y = -10 + k * 6
        b.box(X0, X1, y - .2, y + .2, -12, -11.95, (40, 38, 100), 11, True)
    b.box(X0 - 4, X1 + 4, -18, -14, -13.5, 12, SLAB, 12)
    b.box(X0 - 4, X0, -14, 182, -13.5, 12, (150, 90, 130), 13)
    b.box(X1, X1 + 4, -14, 182, -13.5, 12, (150, 90, 130), 13)
    b.box(X0 - 4, X1 + 4, 182, 186, -13.5, 12, SLAB, 14)
    b.box(X0, X1, 147, 149, -12, 1.5, (120, 110, 175), 15)          # makine dairesi döşemesi
    for i in range(ctl.NF):
        y = i * ctl.FLOOR
        for s, (a, c) in enumerate(((X0 - 40, X0 - 4), (X1 + 4, X1 + 40))):
            col = np.array(ROOMS[(i + 2 * s) % 5], float)
            b.box(a, c, y, y + 27, -13.5, -12, col * .8, 20 + i * 2 + s)
            b.box(a, c, y - 3, y, -13.5, 12, SLAB, 16)
            m = (a + c) / 2
            b.box(m - 7, m + 7, y + 10, y + 21, -12, -11.7, (40, 60, 150), 17)          # pencere
            b.box(m - 6.2, m - .4, y + 10.8, y + 20.2, -11.7, -11.6, (130, 215, 255), 18, True)
            b.box(m + .4, m + 6.2, y + 10.8, y + 20.2, -11.7, -11.6, (130, 215, 255), 18, True)
            b.box(m - 1, m + 1, y + 25.4, y + 27, -4, 4, (255, 250, 200), 19, True)
            k = (i * 3 + s) % 4
            if k == 0:                         # masa + ekran
                b.box(m - 8, m + 4, y + 7, y + 8, -4, 4, (170, 100, 60), 40)
                b.box(m - 7.5, m - 6.5, y, y + 7, -3, 3, (130, 70, 50), 41)
                b.box(m + 2.5, m + 3.5, y, y + 7, -3, 3, (130, 70, 50), 41)
                b.box(m - 5, m, y + 9, y + 13, -1, 0, (50, 50, 90), 42)
                b.box(m - 4.6, m - .4, y + 9.4, y + 12.6, 0, .05, (120, 255, 210), 43, True)
            elif k == 1:                       # saksı
                b.cy(m + 7, 2, 2.4, y, y + 5, (230, 110, 70), 44)
                for q in range(5):
                    b.box(m + 5 + q * .8, m + 6.2 + q * .8, y + 5, y + 11 + (q * 7 % 5), 1 - q % 2, 2.5, (60, 200, 110), 45)
            elif k == 2:                       # koltuk
                b.box(m - 7, m + 5, y + 1, y + 5, -5, 4, (90, 110, 230), 46)
                b.box(m - 7, m + 5, y + 5, y + 10, -5, -2, (110, 130, 250), 47)
            else:                              # kitaplık
                b.box(m + 9, m + 15, y, y + 18, -11, -5, (150, 90, 60), 48)
                for q in range(3):
                    for w in range(4):
                        b.box(m + 9.6 + w * 1.3, m + 10.6 + w * 1.3, y + 2 + q * 5.5, y + 5.5 + q * 5.5, -5, -4.7,
                              ROOMS[(q + w + i) % 5], 49)
    # raylar
    for xr in ctl.RAILS:
        b.box(xr - .45, xr + .45, -14, 146, -1.2, 3, STEEL, 50)
        for k in range(17):
            b.box(xr - 1.5, xr + 1.5, k * 9.2 - 10, k * 9.2 - 9, -12, -1.2, DARK, 51)
    for xr in (ctl.CW[0] - .7, ctl.CW[1] + .5):
        b.box(xr - .25, xr + .25, -14, 146, -1, 1, (150, 160, 200), 52)
    # tampon yaylar
    for x in (-3, 12.3):
        for k in range(5):
            b.cy(x, 0, 2.2 if k % 2 else 1.7, -14 + k * 1.3, -13 + k * 1.3, (110, 240, 170), 53 + k % 2, 14)
    # makine dairesi: motor + şase
    sx, sy = ctl.SHEAVE
    b.box(sx - 6, sx + 6, 149, 153, -11, -3.2, (255, 150, 60), 55)
    b.cz(sx, sy, 5.4, -11, -3.4, (70, 150, 255), 56)
    for k in range(5):
        b.cz(sx, sy, 5.9, -10.4 + k * 1.5, -9.8 + k * 1.5, (50, 110, 230), 57)
    b.box(sx - 2, sx + 2, sy + 5, sy + 7.6, -9, -6, (50, 110, 230), 58)
    b.box(-20.5, -19, 152, 172, -11, -6, (120, 130, 180), 59)      # kumanda panosu
    b.box(-14, -7, 152, 172, -12, -9.5, (84, 96, 175), 59)
    for q in range(6):
        b.box(-13 + (q % 3) * 2, -12 + (q % 3) * 2, 164 + (q // 3) * 3, 165.4 + (q // 3) * 3, -9.5, -9.4,
              [(255, 80, 100), (90, 255, 150), (255, 220, 80)][q % 3], 60 + q % 3, True)
    gx, gy = ctl.GOV
    b.box(gx - 1.3, gx + 1.3, 149, gy - 4, 2.6, 4, (120, 130, 180), 63)
    return b


BUILD = _building()


def _cab():
    b = Bag()
    x0, x1, ch = ctl.CAB
    Z = ctl.CZ
    b.box(x0, x1, -1.2, 0, -Z, Z, (200, 90, 60), 100)
    b.box(x0, x1, 0, ch, -Z, -Z + .5, CAB_IN, 101)
    b.box(x0, x0 + .7, 0, ch, -Z, Z, CABC, 102)
    b.box(x1 - .7, x1, 0, ch, -Z, Z, CABC, 102)
    b.box(x0, x1, ch, ch + 1, -Z, Z, CABC, 103)
    b.box(x0 + 3, x1 - 3, ch - .5, ch, -4, 4, (255, 255, 215), 104, True)
    b.box(x0 + 1, x1 - 1, 8, 8.7, -Z + .5, -Z + 1.4, STEEL, 105)
    b.box(x0 + 5, x1 - 5, 11, 20, -Z + .5, -Z + .6, (170, 245, 240), 106)      # ayna
    # askı çerçevesi
    b.box(x0 - .6, x0, -3, ch + 3.5, -1.6, 1.6, (255, 120, 60), 107)
    b.box(x1, x1 + .6, -3, ch + 3.5, -1.6, 1.6, (255, 120, 60), 107)
    b.box(x0 - .6, x1 + .6, ch + 2, ch + 4, -1.8, 1.8, (255, 120, 60), 108)
    b.box(x0 - .6, x1 + .6, -3, -1.2, -1.8, 1.8, (255, 120, 60), 109)
    b.box(ctl.CX - 1.6, ctl.CX + 1.6, ch + 4, ch + 5, -2.8, 2.8, STEEL, 110)
    for xr in ctl.RAILS:                                                      # kılavuz pabuçları
        b.box(xr - 1.2, xr + 1.2, ch + 1.5, ch + 3.5, -1, 3.3, (120, 240, 170), 111)
    return b


CABM = _cab()


def ropes(sc, t):
    """5 halat; şeritler kabinle birlikte akar"""
    hh = ctl.h(t)
    top = ctl.SHEAVE[1]
    b = Bag()
    s = ctl.cam(t)[5]
    seg = 2.0 if s > 6 else 6.0

    def run(x, y0, y1, ph, zs):
        k0 = math.floor((y0 - ph) / seg)
        y = y0
        k = k0
        while y < y1 - 1e-6:
            e = min(y1, (k + 1) * seg + ph)
            for i, z in enumerate(zs):
                w = .17 if s > 6 else .3
                b.box(x - w, x + w, y, e, z - w, z + w, ROPE1 if (k + i) % 2 else ROPE2, 120 + i)
            y = e
            k += 1
    zs = (-2, -1, 0, 1, 2)
    ct = hh + ctl.CAB[2] + 5
    w1 = ctl.cw(t) + ctl.CW[2] + 1
    if not ctl.broken(t):
        run(ctl.CX, ct, top, hh, zs)
        run(ctl.WX, w1, top, -hh, zs)
    else:
        d = t - ctl.SNAP
        for i, z in enumerate(zs):                          # kopuk uçlar
            L = 2.5 + 1.8 * fx.hsh(i, 3)
            b.box(ctl.CX - .17 + .5 * math.sin(d * 9 + i), ctl.CX + .17 + .5 * math.sin(d * 9 + i), ct, ct + L, z - .17, z + .17, ROPE1, 120 + i)
        e = 90 + 32 + 60 * d * d
        if e < top:
            run(ctl.CX, e, top, e, zs)
        if e < top + 90:
            run(ctl.WX, w1, top if e < top else max(w1 + 1, top - (e - top)), w1, zs)
        else:
            run(ctl.WX, w1, w1 + 3, w1, zs)
    # regülatör halatı
    gy = ctl.h(min(t, ctl.LOCK)) if ctl.broken(t) else hh
    for x, sg in ((ctl.GOV[0] + ctl.GR, 1), (ctl.GOV[0] - ctl.GR, -1)):
        s2 = 1.2 if s > 12 else 6.0
        y = -12.0
        ph = (sg * gy) % (2 * s2)
        ylo, yhi = (ctl.cam(t)[1] - 330 / s, ctl.cam(t)[1] + 330 / s) if s > 12 else (-12, ctl.GOV[1])
        y = max(-12.0, math.floor((ylo - ph) / s2) * s2 + ph)
        k = int(round((y - ph) / s2))
        while y < min(ctl.GOV[1], yhi):
            w = .16 if s > 6 else .22
            b.box(x - w, x + w, y, min(ctl.GOV[1], y + s2), 4 - w, 4 + w, (255, 240, 120) if k % 2 else (200, 140, 40), 126)
            y += s2
            k += 1
    b.into(sc)


def shaft_items(sc, t):
    hh = ctl.h(t)
    BUILD.into(sc)
    CABM.into(sc, hh)
    b = Bag()
    fall = 1.0 if ctl.broken(t) and t < ctl.STOP else 0.0
    j = .5 * abs(math.sin(t * 13)) * fall
    y = hh + 1.2 * ctl.ramp(t, ctl.SNAP, ctl.SNAP + .5) * fall
    person(b, -7.4, 1, (255, 90, 150), (70, 80, 190), (90, 50, 40), 200, y + j, fall)
    person(b, -.6, -1, (110, 230, 120), (120, 70, 160), (250, 200, 80), 210, y + .5 * fall - j * .5 + .0, fall, s=1.1)
    if not fall:
        b.box(-4.6, -2.8, hh, hh + 3.6, 2, 4.5, (255, 150, 50), 220)
        b.box(-4.0, -3.4, hh + 3.6, hh + 5, 3, 3.4, (90, 60, 60), 221)
    # karşı ağırlık
    c0, c1, ch = ctl.CW
    w = ctl.cw(t)
    for k in range(8):
        b.box(c0, c1, w + k * ch / 8 + .15, w + (k + 1) * ch / 8 - .15, -6, 6, CWC if k % 2 else (215, 50, 125), 130 + k % 2)
    b.box(c0 - .3, c1 + .3, w + ch, w + ch + 1, -6.4, 6.4, STEEL, 132)
    # tahrik kasnağı
    sx, sy = ctl.SHEAVE
    b.cz(sx, sy, ctl.SR - .1, -2.6, 2.6, (150, 160, 210), 133, 44)
    # regülatör gövdesi
    gx, gy = ctl.GOV
    b.cz(gx, gy, 4.4, 2.6, 4.1, (110, 120, 180), 134, 36)
    b.into(sc)
    ropes(sc, t)


# ------------------------------------------------------------------ boyalı detay düzlemleri
def _grid(x):
    return np.zeros(x.shape, np.int64), np.zeros(x.shape + (3,), np.float32)


def section_caps(t):
    """kesilen duvar ve döşemeler (z = 12 düzlemi)"""
    hp = 20.0 / (ctl.cam(t)[5] * K)
    X0, X1 = ctl.SHAFT

    def fn(x, y, pz):
        cid, col = _grid(x)
        m = ((x > X0 - 4) & (x < X0) | (x > X1) & (x < X1 + 4)) & (y > -18) & (y < 186)
        m |= (x > X0 - 4) & (x < X1 + 4) & ((y > -18) & (y < -14) | (y > 182) & (y < 186))
        side = (x > X0 - 40) & (x < X0 - 4) | (x > X1 + 4) & (x < X1 + 40)
        m |= side & (((y + 3) % ctl.FLOOR) < 3) & (y > -3) & (y < 150)
        cid[m] = 300
        col[m] = WALL_C
        col[m & (((x + y) % hp) < hp * .22)] = WALL_H
        return cid, col
    return fn


def sheave_caps(t):
    a = -ctl.h(t) / ctl.SR
    if ctl.broken(t):
        a = -90 / ctl.SR - .9 * (1 - math.exp(-3 * (t - ctl.SNAP)))
    br = ctl.brake(t)
    sx, sy = ctl.SHEAVE

    def fn(x, y, pz):
        cid, col = _grid(x)
        dx, dy = x - sx, y - sy
        r = np.hypot(dx, dy)
        an = np.arctan2(dy, dx)

        def P(m, i, c):
            cid[m] = i
            col[m] = c
        if not ctl.broken(t):
            wr = (r > ctl.SR - .2) & (r < ctl.SR + .35) & (dy > 0)
            P(wr, 310, ROPE2)
            col[wr & (((an - a) * ctl.SR % 4) < 2)] = ROPE1
        P(r < ctl.SR - .1, 311, (165, 175, 220))
        q = np.abs((((an - a) / (math.pi / 3)) % 1) - .5)
        P((r < 6.5) & (r > 4.9) & (q < .34), 312, (60, 62, 125))
        P((r < 6.5) & (r > 4.9) & (q >= .34), 313, (120, 130, 190))
        col[(r > 6.9) & (r < 7.2)] = (110, 120, 180)
        P(r < 3.9, 314, (255, 170, 60))
        col[(r < 3.9) & (np.abs((((an - a) / (math.pi / 4)) % 1) - .5) < .1) & (r > 1.6)] = (225, 120, 30)
        P(r < 1.2, 315, (235, 240, 255))
        g = .75 * (1 - br)
        for sg in (-1, 1):
            ux = dx - sg * g
            rr = np.hypot(ux, dy)
            sh = (rr > 3.95) & (rr < 5.1) & (np.abs(dy) < 2.7) & (ux * sg > 0)
            P(sh, 316, np.array([90, 255, 140.]) * (1 - br) + np.array([255, 60, 80.]) * br)
            P((np.abs(ux - sg * 5.5) < .5) & (dy > -9) & (dy < 2.4), 317, (90, 95, 160))
        return cid, col
    return fn


def gov_caps(t):
    gx, gy = ctl.GOV
    a = ctl.gov_ang(t)
    o = ctl.govern(t)
    lock = ctl.broken(t) and t >= ctl.LOCK

    def fn(x, y, pz):
        cid, col = _grid(x)
        dx, dy = x - gx, y - gy
        r = np.hypot(dx, dy)
        an = np.arctan2(dy, dx)

        def P(m, i, c):
            cid[m] = i
            col[m] = c
        saw = ((an / (2 * math.pi) * 14) % 1)
        P(r < 4.4, 320, (36, 34, 92))
        ring = (r < 4.4) & (r > 3.95 - .55 * saw)
        P(ring, 321, (255, 90, 110) if lock else (170, 180, 225))
        P(r < ctl.GR + .16, 322, (200, 150, 50))
        P(r < ctl.GR - .18, 323, (90, 220, 235))
        q = np.abs((((an - a) / (math.pi / 2)) % 1) - .5)
        P((r < 1.95) & (r > .9) & (q < .3), 324, (36, 60, 120))
        # savrulan iki kol
        for s in (0, math.pi):
            p0 = np.array([1.75 * math.cos(a + s), 1.75 * math.sin(a + s)])
            tip = 1.75 + 1.85 * o
            at = a + s + 1.25
            p1 = np.array([tip * math.cos(at), tip * math.sin(at)])
            d = p1 - p0
            u = np.clip(((dx - p0[0]) * d[0] + (dy - p0[1]) * d[1]) / (d @ d), 0, 1)
            e = np.hypot(dx - p0[0] - u * d[0], dy - p0[1] - u * d[1])
            P(e < .3 + .32 * u, 325, (255, 70, 120))
            col[(e < .12 + .1 * u)] = (255, 170, 195)
            P(np.hypot(dx - p0[0], dy - p0[1]) < .2, 326, (255, 250, 230))
            # yay: kolu merkeze çeker
            m1 = p0 + d * .7
            L = np.hypot(*m1)
            n = m1 / L
            v = dx * n[0] + dy * n[1]
            w = -dx * n[1] + dy * n[0]
            z = .22 * (2 * np.abs(((v / L * 6) % 1) * 2 - 1) - 1)
            P((v > .4) & (v < L) & (np.abs(w - z) < .09), 327, (150, 255, 120))
        P(r < .5, 328, (235, 240, 255))
        return cid, col
    return fn


def wedge_caps(t):
    hh, w = ctl.h(t), ctl.wedge(t)
    hot = ctl.grip(t)
    sc = ctl.cam(t)[5] * K
    hp = 18.0 / sc

    def fn(x, y, pz):
        cid, col = _grid(x)
        yy = y - hh

        def P(m, i, c):
            cid[m] = i
            col[m] = c
        for xr in ctl.RAILS:
            d = np.abs(x - xr)
            box = (d < 2.15) & (yy > -6.6) & (yy < -.9)
            cav = 1.75 - .15 * (yy + 6.6)
            hs = box & (d > cav)
            P(box & ~hs, 330, (30, 26, 74))
            P(hs, 331, (110, 90, 235))
            col[hs & (((x + y) % hp) < hp * .22)] = (160, 145, 255)
            b = -6.4 + 2.6 * w
            inn = .47 + .39 * (1 - w) + .1 * (((yy - b) / .42 % 1) < .5) * (d < 1.2)
            wd = (yy > b) & (yy < b + 2.7) & (d < cav - .03) & (d > inn)
            P(wd, 332, np.array([255, 215, 60.]) * (1 - hot) + np.array([255, 120, 40.]) * hot)
            col[wd & (d < inn + .16)] = np.array([255, 245, 160.]) * (1 - hot) + np.array([255, 250, 230.]) * hot
            rl = (d < .45) & (y > -14) & (y < 146)
            P(rl, 333, STEEL)
            col[rl & ((y % 3.0) < .25)] = (120, 130, 185)
            col[rl & (d < .1)] = (235, 240, 255)
            if hot > 0:
                col[rl & (yy > b) & (yy < b + 5)] = (255, 170, 90)
        # regülatör halatından kamaya giden kol
        ly = -5.2 + 2.6 * w
        P((x > ctl.GOV[0] + ctl.GR - .5) & (x < ctl.RAILS[0] - 1.0) & (np.abs(yy - ly) < .28), 334, (255, 90, 150))
        return cid, col
    return fn


# ------------------------------------------------------------------ lobi sahnesi
DIG = {1: '010110010010111', 2: '111001111100111', 3: '111001011001111', 4: '101101111001001', 5: '111100111001111'}


def _lobby():
    b = Bag()
    x0, x1 = -12, 6
    b.box(-80, x0 - 1.4, 0, 60, 12, 14, (120, 90, 220), 400)
    b.box(x1 + 1.4, 80, 0, 60, 12, 14, (120, 90, 220), 400)
    b.box(x0 - 1.4, x1 + 1.4, 23.4, 60, 12, 14, (120, 90, 220), 400)
    for s in ((-80, x0 - 1.4), (x1 + 1.4, 80)):
        b.box(*s, 0, 7, 14, 14.3, (90, 60, 185), 401)
        b.box(*s, 7, 7.7, 14, 14.6, (255, 200, 80), 402)
    b.box(x0 - 1.4, x0, 0, 23.4, 12, 14.8, STEEL, 403)
    b.box(x1, x1 + 1.4, 0, 23.4, 12, 14.8, STEEL, 403)
    b.box(x0 - 1.4, x1 + 1.4, 22, 23.4, 12, 14.8, STEEL, 403)
    b.box(-80, 80, -3, 0, 14, 90, (50, 200, 190), 404)
    b.box(-80, 80, -3, 0, 9.3, 14, (90, 90, 130), 405)
    for k in range(-8, 9):
        b.box(k * 10 - .15, k * 10 + .15, 0, .02, 14, 90, (35, 165, 165), 406, True)
    for k in range(8):
        b.box(-80, 80, 0, .02, 14 + k * 10 - .15, 14 + k * 10 + .15, (35, 165, 165), 406, True)
    b.box(-7.5, 1.5, 25.4, 31.4, 14, 14.8, (24, 20, 50), 407)
    b.box(9.6, 12.6, 10, 15, 14, 14.5, STEEL, 408)
    b.cy(-21, 20, 3, 0, 6, (255, 130, 70), 410)
    for q in range(9):
        a = q * .7
        b.box(-21.6 + 1.9 * math.cos(a), -20.6 + 1.9 * math.cos(a), 6, 12 + (q * 5 % 7), 19.4 + 1.9 * math.sin(a),
              20.4 + 1.9 * math.sin(a), (60, 215, 120) if q % 2 else (40, 180, 100), 411 + q % 2)
    b.box(18, 30, 13, 22, 14, 14.5, (255, 210, 80), 413)            # tablo
    b.box(19, 29, 14, 21, 14.5, 14.6, (255, 110, 150), 414)
    b.box(21, 26, 15, 18, 14.6, 14.7, (90, 220, 255), 415)
    return b


LOBBY = _lobby()


def lobby_items(sc, t):
    LOBBY.into(sc)
    CABM.into(sc)
    b = Bag()
    o = 8.6 * ctl.door(t)
    m = -3.0
    for sg in (-1, 1):
        xa, xb = sorted((m + sg * o, m + sg * (o + 9)))
        xa, xb = max(xa, -12.0), min(xb, 6.0)
        if xb - xa > .1:
            b.box(xa, xb, 0, 22, 12.4, 13, (175, 190, 230), 420 + sg)
            c = m + sg * (o + 4.5)
            if -12 < c - 2.4 and c + 2.4 < 6:
                b.box(c - 2.4, c + 2.4, 3, 19, 13, 13.05, (205, 218, 248), 422)
    person(b, -5.5, -1, (110, 230, 120), (120, 70, 160), (250, 200, 80), 210, s=1.1)
    bob = .25 * kick(t, .15)
    person(b, 8.5, 30, (255, 90, 150), (70, 80, 190), (90, 50, 40), 200, bob, 0, True)
    b.box(3.2, 5.2, 0, 3.8, 29, 32, (255, 150, 50), 220)
    n = ctl.floor_no(t)
    for i, ch in enumerate(DIG[n]):
        if ch == '1':
            b.box(-3.4 + (i % 3) * 1.0, -2.45 + (i % 3) * 1.0, 29.6 - (i // 3) * .95, 30.5 - (i // 3) * .95, 14.8, 14.9, (255, 90, 80), 430, True)
    if t > 10:                                              # aşağı ok
        for i in range(3):
            b.box(-6.6 + i * .5, -4.1 - i * .5, 29 - i * .9, 29.8 - i * .9, 14.8, 14.9, (90, 255, 160), 431, True)
    lit = t > 10 or t < ctl.DING
    b.cz(11.1, 12.5, .95, 14.5, 14.9, (255, 220, 70) if lit else (120, 130, 170), 432, 16)
    b.into(sc)


# ------------------------------------------------------------------ arka planlar
_g = (_ys / H)[..., None]
MECH_BG = (np.array([20, 24, 92]) * (1 - _g) + np.array([90, 40, 130]) * _g).astype(np.float32)


def alarm(t):
    return ctl.ramp(t, ctl.SNAP, ctl.SNAP + .3) * (1 - ctl.ramp(t, ctl.STOP, ctl.STOP + .6)) if ctl.scene(t) == 'mech' else 0.0


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    a = alarm(t)
    if a:
        bg = bg * (1 - .5 * a) + np.array([120, 10, 40], np.float32) * (.5 + .5 * k) * a
    fx.twinkles(bg, t, n=34, y1=H, c=(255, 240, 200))
    for i in range(14):                                     # şehir silueti
        x0 = int(i * 42 - 20)
        hh = int(150 + 210 * fx.hsh(i, 5) + 10 * k)
        c = np.array([34, 26, 96]) if i % 2 else np.array([46, 32, 116])
        bg[H - hh:, max(0, x0):max(0, x0 + 44)] = c
        for q in range(12):
            wx, wy = x0 + 6 + (q % 3) * 12, H - hh + 12 + (q // 3) * 26
            if fx.hsh(i, q) > .45 and 0 <= wx < W - 6 and wy < H - 8:
                bg[wy:wy + 8, wx:wx + 5] = np.array([255, 215, 110]) * (.6 + .4 * k)
    return bg


def desk_bg(t):
    return MECH_BG.copy()


# ------------------------------------------------------------------ kare
def make_cam(t, kind):
    x, y, z, yaw, pitch, s = ctl.DESK_CAM if kind == 'desk' else ctl.cam(t if ctl.scene(t) != 'desk' else ctl.T_IN1)
    k = kick(t, .1)
    c = r3d.Camera((x, y, z), yaw, pitch, s * K * (1 + .03 * k), W, H, OY)
    j = 2.0 * k + 5 * ctl.grip(t) * (kind == 'mech')
    for tb in (ctl.SNAP, ctl.STOP, ctl.LOCK):
        if 0 <= t - tb < .4:
            j += 12 * (1 - (t - tb) / .4)
    c.ox += j * math.sin(t * 97)
    c.oy += j * math.cos(t * 83)
    return c


def glow(col, x, y, r, c, a):
    d2 = (_xs - x) ** 2 + (_ys - y) ** 2
    col += np.asarray(c, np.float32) * (np.exp(-d2 / (2 * r * r)) * a)[..., None]


def base_frame(t, kind):
    cam = make_cam(t, kind)
    sc = r3n.Scene()
    if kind == 'desk':
        lobby_items(sc, t)
        col, zb = r3n.render(sc, cam, desk_bg(t))
    else:
        shaft_items(sc, t)
        caps = [(12.02, section_caps(t)), (2.7, sheave_caps(t)), (4.15, gov_caps(t)), (3.05, wedge_caps(t))]
        col, zb = r3n.render(sc, cam, mech_bg(t), caps)
    effects3d(col, zb, cam, t, kind)
    return col, cam


def effects3d(col, zb, cam, t, kind):
    s = cam.s
    P = lambda *p: tuple(float(v) for v in cam.proj(np.array(p, float))[:2])
    if kind == 'desk':
        d = t - ctl.DING
        x, y = P(-3, 28, 15)
        if 0 <= d < .5:
            fx.shock(col, x, y, d, c=(255, 230, 120), R=150, dur=.5)
            fx.burst(col, x, y, d, 3, c=(255, 240, 160), n=12, R=110)
        glow(col, *P(-3, 11, 0), 90, (255, 240, 170), .3 * ctl.door(t))
        return
    hh = ctl.h(t)
    # kabin ışığı
    glow(col, *P(-3, hh + 14, 0), 9 * s, (255, 235, 150), .16)
    # kama kıvılcımları
    g = ctl.grip(t)
    if t < ctl.STOP + .5 and t > ctl.GRIP:
        n = 420
        q = np.arange(n)
        u = np.array([fx.hsh(i, 1) for i in q])
        v = np.array([fx.hsh(i, 2) for i in q])
        w = np.array([fx.hsh(i, 3) for i in q])
        life = .45
        age = ((t / life + u) % 1.0) * life
        born = np.array([ctl.grip(t - a) for a in age])
        yb = np.array([ctl.h(t - a) for a in age])
        for xr in ctl.RAILS:
            sg = np.where(q % 2 == 0, 1, -1)
            px = xr + sg * (.5 + (2 + 9 * v) * age)
            py = yb - 3.4 + 2 * w + (6 + 16 * w) * age - 28 * age ** 2
            for back in (0, .012, .024):
                X = px - sg * (2 + 9 * v) * back
                Y = py - (6 + 16 * w - 56 * age) * back
                C = np.where((age < .18)[:, None], (255, 250, 210), (255, 160, 50))
                r3n.points(col, zb, cam, np.stack([X, Y, 0 * X + 3.4], 1), C, (born > .03) * (1 - age / life) * (1 - back * 18),
                           3 if s > 15 else 2)
            glow(col, *P(xr, hh - 2.6, 3), 2.2 * s, (255, 140, 40), .8 * g * (.8 + .2 * math.sin(t * 60)))
    # olay parlamaları
    for tb, p, c, R in ((ctl.SNAP, (ctl.CX, 120, 2), (255, 250, 200), 260), (ctl.LOCK, (*ctl.GOV, 4), (255, 200, 120), 230),
                        (ctl.STOP, (-13, ctl.H_STOP - 2, 3), (255, 255, 255), 240), (ctl.REP, (-3, 90, 4), (120, 255, 190), 420)):
        d = t - tb
        if 0 <= d < .6:
            x, y = P(*p)
            fx.shock(col, x, y, d, c=c, R=R, dur=.6)
            fx.burst(col, x, y, d, int(tb), c=c, n=16, R=R * .8)
            fx.flash(col, d, .2, c, .6)
    for tb, y0, n in ctl.STOPS:
        d = t - tb
        if 0 <= d < .45:
            x, y = P(-3, y0 + 12, 9)
            fx.shock(col, x, y, d, c=(255, 230, 120), R=75, dur=.45)
            fx.burst(col, x, y, d, int(tb * 9), c=(255, 240, 170), n=9, R=60)
    a = alarm(t)
    if a > 0:
        v = np.clip(np.abs(_xs - W / 2) / (W / 2) - .55, 0, 1) * (.5 + .5 * math.sin(t * 13.6)) * a
        col += (np.array([255, 20, 50], np.float32) - col) * (v * .9)[..., None]


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys.astype(int) % 4, _xs.astype(int) % 4]


def art(t):
    sc = ctl.scene(t)
    if sc in ('desk', 'mech'):
        return base_frame(t, sc)
    i = sc == 'trans_in'
    x = (t - ctl.T_IN0) / (ctl.T_IN1 - ctl.T_IN0) if i else (t - ctl.T_OUT0) / (ctl.T_OUT1 - ctl.T_OUT0)
    a, ca = base_frame(t, 'desk' if i else 'mech')
    b, cb = base_frame(t, 'mech' if i else 'desk')
    m = BAYM < ctl.clamp((x - .2) / .7)
    a[m] = b[m]
    return a, (cb if i else ca)


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax) / K, float(ay) / K


def fall_lines(col, t, amt):
    """dikey hız çizgileri"""
    for k in range(26):
        x = int(fx.hsh(k, 21) * W)
        if W * .3 < x < W * .7:
            continue
        ln = int(60 + 120 * fx.hsh(k, 22))
        y = int(H + ln - ((t * (1.6 + fx.hsh(k, 23)) + fx.hsh(k, 24)) % 1.0) * (H + 2 * ln))
        a, b = max(0, y), min(H, y + ln)
        if b > a:
            col[a:b, x:x + 2] = col[a:b, x:x + 2] * (1 - .5 * amt) + 255 * .5 * amt


def effects(col, t, cam):
    if ctl.scene(t) == 'mech':
        for t0, t1, txt, wp, off in ctl.LABELS:
            if 0 <= t - t0 < .5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax * K, ay * K, t - t0, len(txt) * 7, c=(255, 240, 190), n=7, R=36)
        v = max(ctl.ramp(t, 42.0, 46.0) * .6, alarm(t) * .8 * (t < 26.6))
        if v > .02:
            fall_lines(col, t, v)
    k = kick(t, .09)
    sft = int(round(3 * k))
    if sft:
        col[:, sft:, 0] = col[:, :-sft, 0].copy()
        col[:, :-sft, 2] = col[:, sft:, 2].copy()
    col *= 1 + .1 * k


# ------------------------------------------------------------------ yazı katmanı (360x640)
TW_, TH_ = 360, 640
PX0, PX1, PY0, PY1 = 18, 342, 536, 596


def panel(im, d, t):
    """bölüm 3: denge terazisi; düşüş bölümü: hız grafiği"""
    bal = 16.8 <= t < 22.0
    a = ctl.ramp(t, 16.8, 17.3) * (1 - ctl.ramp(t, 21.6, 22.0)) if bal else ctl.ramp(t, 22.4, 22.9) * (1 - ctl.ramp(t, 36.9, 37.4))
    if a <= 0:
        return None
    dy = int((1 - a) * 130)
    y0, y1 = PY0 + dy, PY1 + dy
    d.rectangle([PX0 - 6, y0 - 26, PX1 + 6, y1 + 8], fill=(14, 12, 44), outline=(110, 150, 255), width=2)
    if bal:
        rows = (('KABİN + YOLCU', 950, (255, 205, 70), 17.2), ('KARŞI AĞIRLIK', 1050, (255, 90, 160), 18.2),
                ('MOTORA KALAN', 100, (90, 255, 160), 20.3))
        for i, (n, v, c, t0) in enumerate(rows):
            y = y0 - 18 + i * 27
            g = ctl.ramp(t, t0, t0 + .7)
            M.text(d, (PX0, y), n, M.F8, c)
            q = '%d KG' % round(v * g)
            w, _ = M.tsize(q, M.F8)
            M.text(d, (PX1 - w, y), q, M.F8, c)
            d.rectangle([PX0, y + 11, PX1, y + 20], fill=(34, 32, 84))
            d.rectangle([PX0, y + 11, PX0 + (PX1 - PX0) * v / 1100 * g, y + 20], fill=c)
        return dy
    v = ctl.speed(t)
    hot = v > ctl.LIMIT
    M.text(d, (PX0, y0 - 19), ('HIZ %.1f M/SN' % v).replace('.', ','), M.F8, (255, 90, 110) if hot else (120, 230, 255))
    s = 'KİLİTLENDİ' if ctl.broken(t) and t >= ctl.LOCK else 'SINIR AŞILDI!' if hot else 'SINIR 2,0'
    w, _ = M.tsize(s, M.F8)
    M.text(d, (PX1 - w, y0 - 19), s, M.F8, (255, 220, 90))
    Y = lambda q: y1 - q / 2.7 * (y1 - y0)
    for xx in range(PX0, PX1, 8):
        d.line([xx, Y(ctl.LIMIT), xx + 4, Y(ctl.LIMIT)], fill=(255, 220, 90))
    pts = []
    for xx in range(PX0, PX1 - 20, 3):
        q = ctl.speed(max(22.0, t - (PX1 - 20 - xx) / 304 * 7.0))
        pts.append((xx, Y(q)))
        d.line([xx, Y(q), xx, y1], fill=(255, 70, 100, 90) if q > ctl.LIMIT else (80, 200, 255, 60), width=3)
    pts.append((PX1 - 20, Y(v)))
    d.line(pts, fill=(255, 90, 110) if hot else (90, 230, 255), width=2)
    d.ellipse([PX1 - 23, Y(v) - 3, PX1 - 17, Y(v) + 3], fill=(255, 255, 255))
    return dy


def text_layer(t, cam):
    im = Image.new('RGBA', (TW_, TH_), (0, 0, 0, 0))
    sc = ctl.scene(t)
    if sc == 'mech':
        ov = Image.new('RGB', im.size, (14, 12, 44))
        dy = panel(ov, ImageDraw.Draw(ov, 'RGBA'), t)
        if dy is not None:
            bx = (PX0 - 6, PY0 - 26 + dy, PX1 + 7, min(TH_, PY1 + 9 + dy))
            if bx[1] < TH_:
                im.paste(ov.crop(bx).convert('RGBA'), bx[:2])
    d = ImageDraw.Draw(im)
    k = kick(t, .12)
    lab = ctl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    hot = lab == 'DAHA HIZLI!' or alarm(t) > .3 and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if hot else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ctl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(20, 26, 90), outline=(120, 170, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (210, 230, 255))
    n = ctl.floor_no(t)
    for j in range(5):
        on = j + 1 == n
        d.rectangle([312 + j * 8, 38, 318 + j * 8, 46 + (int(4 * k) if on else 0)], fill=(255, 90, 160) if on else (50, 54, 110))
    if sc in ('trans_in', 'trans_out'):
        return im
    bounce = 1 + .05 * k
    for t0, t1, num, txt in ctl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, 180, yc, M.pop_scale(t - t0) * bounce)
            for s0, s1, s_ in ctl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - .01:
                    M.paste_scaled(im, M.cached('ribbon', s_), 180, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if ctl.FOLLOW[0] <= t < ctl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f_ = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f_)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f_
        M.paste_scaled(im, M._cache['follow'], 180, 110 + 4 * math.sin(t * 4), M.pop_scale(t - ctl.FOLLOW[0]) * bounce)
    if sc == 'mech':
        for t0, t1, txt, wp, off in ctl.LABELS:
            if t0 <= t < t1:
                ax, ay = anchor(cam, wp, t)
                lb = M.cached('label', txt)
                bx = max(lb.width / 2 + 4, min(TW_ - lb.width / 2 - 4, ax + off[0]))
                by = max(146, min(PY0 - 40, ay + off[1]))
                kk = min(1.0, (t - t0) / .2)
                for c, w in ((M.OUT, 4), ((250, 246, 232), 2)):
                    d.line([(bx, by), (bx + (ax - bx) * kk, by + (ay - by) * kk)], fill=c, width=w)
                if kk >= 1:
                    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=M.OUT)
                M.paste_scaled(im, lb, bx, by, M.pop_scale(t - t0))
    for i, (tb, txt, ln, mech) in enumerate(ctl.POPS):
        dd = t - tb
        if 0 <= dd < ln and mech == (sc == 'mech'):
            key = ('pop', txt)
            if key not in M._cache:
                w, _ = M.tsize(txt, M.F32)
                s_ = Image.new('RGBA', (w + 14, 50), (0, 0, 0, 0))
                M.text(ImageDraw.Draw(s_), (6, 6), txt, M.F32, (255, 235, 90) if 'NG' in txt else (255, 255, 255), stroke_width=4,
                       stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(i, 3) - .5) * 60
            M.paste_scaled(im, M._cache[key], 180 + jx, 462 - dd * 20, M.pop_scale(dd) * (1 + .15 * k))
    return im


def frame(t):
    col, cam = art(t)
    effects(col, t, cam)
    img = Image.fromarray(fx.finish(col).astype(np.uint8)).resize((1080, 1920), Image.NEAREST).convert('RGBA')
    img.alpha_composite(text_layer(t, cam).resize((1080, 1920), Image.NEAREST))
    return img.convert('RGB')


def encode(out, i0, i1):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920',
                          '-r', str(ctl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / ctl.FPS).tobytes())
        if i % 60 == 0:
            print('kare', i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'part':
        encode(out, int(sys.argv[3]), int(sys.argv[4]))
    else:
        for s in sys.argv[2:]:
            frame(float(s)).save(out.replace('.png', '_%s.png' % s))
