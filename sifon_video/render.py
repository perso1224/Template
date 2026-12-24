# -*- coding: utf-8 -*-
"""'Sifon nasıl çalışır?' — kesitli 3B piksel-art video, atari müziğinin kick'lerine tepki veren efektler."""
import importlib.util
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'kilit_video'))
sys.path.insert(0, os.path.join(HERE, '..', 'bisiklet_video'))
import r3d  # noqa: E402
import fx  # noqa: E402
import ctl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 360

_ys, _xs = np.mgrid[0:H, 0:W]

_KF = os.path.join(HERE, 'kicks.json')
KICKS = np.array(json.load(open(_KF))['kicks'])
KSTR = np.array(json.load(open(_KF))['strength'])


def kick(t, tau=0.12):
    i = np.searchsorted(KICKS, t + 1e-4) - 1
    if i < 0:
        return 0.0
    return float(KSTR[i] * math.exp(-(t - KICKS[i]) / tau))


def kick_index(t):
    i = int(np.searchsorted(KICKS, t + 1e-4) - 1)
    return i, (t - KICKS[i]) if i >= 0 else 9.0


# ---- canlı palet
CER = (205, 220, 245)
CER_IN = (150, 175, 225)
CER_CAP = (255, 120, 180)
CER_HI = (255, 175, 215)
SEAT = (255, 80, 160)
WATER = np.array([60, 190, 255], np.float32)
WATER_HI = np.array([190, 245, 255], np.float32)
PLUG = (255, 90, 70)
FLOAT = (255, 200, 50)
BTN = (90, 250, 190)
METAL = (190, 200, 230)
AIR = (34, 26, 84)


def _rect(x, y, x0, x1, y0, y1):
    return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)


# ------------------------------------------------------------------ meshler
def _mesh(tris, ref):
    """normaller ref(merkez) yönünden dışa baksın"""
    T = np.array(tris, float)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ce = T.mean(1)
    N[(N * (ce - ref(ce))).sum(1) < 0] *= -1
    ok = np.linalg.norm(N, axis=1) > 1e-9
    return T[ok], N[ok]


def _ell(row, n):
    y, a, b, rz = row
    th = np.arange(n + 1) * 2 * math.pi / n
    return np.stack([(a + b) / 2 + (b - a) / 2 * np.cos(th), np.full(n + 1, y), rz * np.sin(th)], 1)


def loft(tab, n=26):
    tr = []
    R_ = [_ell(r, n) for r in tab]
    for A, B in zip(R_, R_[1:]):
        for k in range(n):
            tr += [[A[k], B[k], B[k + 1]], [A[k], B[k + 1], A[k + 1]]]
    cx = lambda c: np.stack([np.interp(c[:, 1], tab[:, 0], (tab[:, 1] + tab[:, 2]) / 2), c[:, 1], 0 * c[:, 0]], 1)
    return _mesh(tr, cx)


def disc(row, n=26):
    E = _ell(row, n)
    c = np.array([(row[1] + row[2]) / 2, row[0], 0.0])
    return _mesh([[c, E[k], E[k + 1]] for k in range(n)], lambda ce: ce - np.array([0, 1.0, 0]))


def annulus(o, i, y0, y1, n=26):
    """oturak: dış ve iç elips arasında halka"""
    top = []
    O, I = _ell((y1,) + o, n), _ell((y1,) + i, n)
    for k in range(n):
        top += [[O[k], O[k + 1], I[k + 1]], [O[k], I[k + 1], I[k]]]
    return [_mesh(top, lambda ce: ce - np.array([0, 1.0, 0])),
            loft(np.array([(y0,) + o, (y1,) + o], float), n)]


CAV_M, OUT_M = loft(ctl.CAV), loft(ctl.OUTER)
SEAT_M = annulus((-32, 15.5, 19), (-24.5, 11, 12.5), 41, 43)


def lid_mesh(x0=14.5, x1=16.5, n=26):
    """açık kapak: tanka yaslı oval levha"""
    th = np.arange(n) * 2 * math.pi / n
    P = np.stack([61 + 18.5 * np.sin(th), 17 * np.cos(th)], 1)
    c = np.array([61.0, 0.0])
    tr = []
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        for x in (x0, x1):
            tr.append([(x, c[0], c[1]), (x, a[0], a[1]), (x, b[0], b[1])])
        tr += [[(x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1])], [(x0, a[0], a[1]), (x1, b[0], b[1]),
                                                                       (x0, b[0], b[1])]]
    return _mesh(tr, lambda ce: np.tile([(x0 + x1) / 2, 61.0, 0.0], (len(ce), 1)))


LID_M = lid_mesh()


def cav_row(y):
    return (y,) + tuple(float(np.interp(y, ctl.CAV[:, 0], ctl.CAV[:, j])) for j in (1, 2, 3))


def toilet_items(sc, t, desk):
    x0, x1, y0, y1 = ctl.TANK
    Z = ctl.TZ
    sc.add(OUT_M, CER, 1, cut=True)
    sc.add(CAV_M, CER_IN, 2, cut=True, inner=True)
    for m in SEAT_M:
        sc.add(m, SEAT, 3, cut=True)
    sc.add(LID_M, SEAT, 4, cut=True)
    sc.add(disc(cav_row(ctl.bowl(t) + (6.5 if desk else 0))), WATER, 5, cut=True, flat=True)
    sc.add(r3d.box(x0, x1, y0, y1, -Z, Z), CER, 6, cut=True)
    sc.add(r3d.box(x0 - 1, x1 + 0.6, y1, y1 + 3, -Z - 1, Z + 1), CER, 7, cut=True)
    b = 2.3 * ctl.button(t)
    sc.add(r3d.cyl_y(ctl.BTN_X, 0, 4.0, y1 + 3, y1 + 3.5, 18), METAL, 8, cut=True)
    sc.add(r3d.cyl_y(ctl.BTN_X, 0, 3.2, y1 + 3, y1 + 5.9 - b, 18), BTN, 9, cut=True)
    if desk:
        return
    w = ctl.TW
    sc.add(r3d.box(x0 + w, x1 - w, y0 + w, y1, -Z + w, Z - w), (120, 130, 215), 10, cut=True, inner=True)
    lv = ctl.tank(t)
    sc.add(r3d.box(x0 + w, x1 - w, lv - 0.05, lv, -Z + w, Z - w), WATER * 0.9, 11, cut=True, flat=True)
    # klape borusu, kol, şamandıra: kesit düzleminin arkasındaki yarıları
    l = ctl.PLUG_LIFT * ctl.plug(t)
    sc.add(r3d.cyl_y(ctl.PLUG_X, 0, 1.5, ctl.PLUG_Y + l, 71.5 + l, 14), METAL, 12, cut=True)
    sc.add(r3d.cyl_y(ctl.FLOAT_X, 0, 0.9, y0, 75.5, 12), METAL, 13, cut=True)
    f = min(lv, ctl.FULL)
    sc.add(r3d.cyl_y(ctl.FLOAT_X, 0, 2.6, f - 3.2, f + 2.0, 16), FLOAT, 14, cut=True)


def trap_dist(x, y):
    """sifon borusu ekseni: (uzaklık, boru boyunca konum)"""
    P, S = ctl.TRAP, ctl.TRAP_S
    best = np.full(x.shape, 1e9, np.float32)
    ss = np.zeros(x.shape, np.float32)
    for i in range(len(P) - 1):
        d = P[i + 1] - P[i]
        L2 = float(d @ d)
        u = np.clip(((x - P[i, 0]) * d[0] + (y - P[i, 1]) * d[1]) / L2, 0, 1)
        q = np.hypot(x - P[i, 0] - u * d[0], y - P[i, 1] - u * d[1])
        m = q < best
        best[m] = q[m]
        ss[m] = (S[i] + u * math.sqrt(L2))[m]
    return best, ss


def caps_fn(t):
    sc_ = ctl.cam(t)[5]
    sl = ctl.slow(t)
    lv, bl = ctl.tank(t), ctl.bowl(t)
    fl, si, pl = ctl.flow(t), ctl.siphon(t), ctl.plug(t)
    b = 2.3 * ctl.button(t)
    l = ctl.PLUG_LIFT * pl
    tf = t / sl
    x0, x1, y0, y1 = ctl.TANK
    w = ctl.TW

    def f(x, y):
        cid = np.zeros(x.shape, np.int32)
        col = np.zeros(x.shape + (3,), np.float32)
        hp = 14.0 / sc_
        hatch = ((x + y) % hp) < hp * 0.18

        def paint(m, i, c, hc=None):
            cid[m] = i
            col[m] = c
            if hc is not None:
                col[m & hatch] = hc

        def water(m, i, coord, speed):
            """akış yönünde kayan çizgili su"""
            cid[m] = i
            col[m] = WATER
            if speed:
                q = np.sin(coord * 1.1 - tf * speed + np.sin((x + y) * 0.7) * 0.7)
                col[m & (q > 0.45)] = (120, 220, 255)
                col[m & (q > 0.86)] = WATER_HI
            else:
                col[m & (np.sin(x * 0.5 + y * 0.25 + t * 1.5) > 0.96)] = (130, 220, 255)

        # seramik çanak
        L = np.interp(y, ctl.OUTER[:, 0], ctl.OUTER[:, 1])
        R = np.interp(y, ctl.OUTER[:, 0], ctl.OUTER[:, 2])
        body = (y >= 0) & (y <= 41) & (x >= L) & (x <= R)
        paint(body, 101, CER_CAP, CER_HI)
        # sifon borusu
        d, s = trap_dist(x, y)
        pipe = (d < ctl.TRAP_R) & (y > -7)
        stub = (d < ctl.TRAP_R + 1) & (y <= 0) & (y > -7)
        paint(stub, 102, METAL)
        paint(pipe, 103, AIR)
        up = s < ctl.CREST_S
        if si > 0.02:
            front = ctl.CREST_S + (ctl.TRAP_S[-1] - ctl.CREST_S) * min(1, si * 1.3)
            draining = bl < ctl.LOW + 2.5 and ctl.cycle_at(t) and t > ctl.cycle_at(t)['s1'] - 0.02
            m = pipe & (s < front)
            if draining:
                m &= np.sin(s * 0.9 - tf * 20) > (1 - si) * 2 - 1
            water(m, 104, s, 26)
        else:
            water(pipe & up & (y < min(bl, ctl.REST + 0.4)), 104, s, 0)
            if bl > ctl.REST + 0.5:                      # eşikten taşan ince su
                water(pipe & ~up & (d > ctl.TRAP_R - 1.1) & (x < 25), 104, s, 20)
                water(pipe & up & (y < bl) & (y < 26), 104, s, 14)
        # çanak boşluğu
        cl = np.interp(y, ctl.CAV[:, 0], ctl.CAV[:, 1])
        cr = np.interp(y, ctl.CAV[:, 0], ctl.CAV[:, 2])
        cav = (y >= ctl.CAV[0, 0]) & (y <= 41.2) & (x >= cl) & (x <= cr)
        cid[cav] = 0
        cw = cav & (y < bl + 0.35 * (fl + si) * np.sin(x * 0.7 + tf * 14))
        water(cw, 105, x * 0.4 - y, 16 if si > 0.1 else (8 if fl > 0.1 else 0))
        # tank çıkışı + çanağa giden kanal + kenar kanalı
        ch = _rect(x, y, 21.6, 28.4, 33, y0 + w + 0.1) | _rect(x, y, 12.2, 28.4, 33, 38)
        rim = np.hypot(x + 28.4, y - 37.4) < 1.5
        paint(ch & ~cav, 106, AIR)
        paint(rim, 107, AIR)
        if fl > 0.02:
            coord = np.where(x > 21.6, -(y - 38) + 0, 22 - x + 5)
            water(ch & ~cav & (y < 33 + (y0 + w - 33) * min(1, fl * 4)), 106, coord, 24)
            water(rim, 107, x, 10)
            th = 2.4 * fl
            wash = cav & (y > bl) & (y < 37.5) & (((cr - x) < th) | ((x - cl) < th * 0.55))
            water(wash, 108, -y, 26)
        # tank
        inn = _rect(x, y, x0 + w, x1 - w, y0 + w, y1)
        paint(_rect(x, y, x0, x1, y0, y1) & ~inn & ~(ch & (y > 40)), 109, CER_CAP, CER_HI)
        paint(_rect(x, y, x0 - 1, x1 + 0.6, y1, y1 + 3), 110, CER_CAP, CER_HI)
        water(inn & (y < lv + 0.25 * fl * np.sin(x * 1.1 + tf * 12)), 111, -y, 10 if fl > 0.1 else 0)
        # doldurma musluğu + şamandıra
        fx_ = ctl.FLOAT_X
        paint(_rect(x, y, fx_ - 0.9, fx_ + 0.9, y0 - 3, 75.5), 112, METAL)
        fill = ctl.filling(t)
        water(_rect(x, y, fx_ - 0.45, fx_ + 0.45, y0 - 3, 74.5), 113, y, 18 if fill else 0)
        paint(_rect(x, y, fx_ - 3.2, fx_ + 1.4, 73, 75.8) & ~_rect(x, y, fx_ - 3.0, fx_ - 1.4, 0, 73.6), 114,
              (120, 130, 190), (170, 180, 230))
        if fill:
            water(_rect(x, y, fx_ - 2.9 - 0.15 * math.sin(t * 40), fx_ - 1.6, lv, 73.4) & ~(
                _rect(x, y, fx_ - 2.6, fx_ + 2.6, lv - 3.2, lv + 2)), 115, -y, 30)
        fb = _rect(x, y, fx_ - 2.6, fx_ + 2.6, lv - 3.2, lv + 2.0) & ~_rect(x, y, fx_ - 1.0, fx_ + 1.0, 0, 99)
        paint(fb, 116, FLOAT, (255, 235, 140))
        # klape: boru + conta
        px = np.abs(x - ctl.PLUG_X)
        py = y - ctl.PLUG_Y - l
        paint((px < 1.5) & (py > 0) & (y < 71.5 + l), 117, METAL)
        paint((px < 0.9) & (py > 0.4) & (y < 71.5 + l), 118, AIR)
        paint((px < 4.4 - 0.5 * py) & (py >= -0.6) & (py < 1.6), 119, PLUG, (255, 160, 120))
        # kol: düğme sağ ucu iter, sol uç boruyu kaldırır
        a = -0.77 * ctl.button(t) + 0.41
        le = ctl.ROCK[1] - 3.0 * math.tan(a)
        paint((px < 0.35) & (y > 71.0 + l) & (y < le), 126, (255, 240, 120))
        rx, ry = x - ctl.ROCK[0], y - ctl.ROCK[1]
        lx = math.cos(a) * rx + math.sin(a) * ry
        ly = -math.sin(a) * rx + math.cos(a) * ry
        paint(_rect(x, y, ctl.BTN_X - 0.6, ctl.BTN_X + 0.6, 78.4 - b, y1 + 4), 120, BTN)
        paint((np.abs(lx) < 4.2) & (np.abs(ly) < 0.6), 121, (90, 240, 220), (190, 255, 245))
        paint(np.hypot(rx, ry) < 0.55, 122, (250, 250, 255))
        paint(_rect(x, y, ctl.BTN_X - 3.2, ctl.BTN_X + 3.2, y1 + 3, y1 + 5.9 - b), 123, BTN, (200, 255, 230))
        # oturak + kapak kesiti
        paint(_rect(x, y, -32, -24.5, 41, 43) | _rect(x, y, 11, 15.5, 41, 43), 124, (215, 40, 120), (255, 130, 190))
        paint(_rect(x, y, 14.5, 16.5, 42.5, 79.5), 125, (215, 40, 120), (255, 130, 190))
        return cid, col
    return f


def mech_scene(t):
    sc = r3d.Scene()
    toilet_items(sc, t, False)
    return sc


def desk_scene(t):
    """banyo köşesi"""
    sc = r3d.Scene()
    sc.add(r3d.box(-140, 43, -4, 0, -45, 120), (90, 70, 190), 60)
    for k in range(-9, 4):
        sc.add(r3d.box(k * 15 - 0.4, k * 15 + 0.4, 0, 0.02, -45, 120), (70, 52, 160), 61, flat=True)
    for k in range(-2, 9):
        sc.add(r3d.box(-140, 43, 0, 0.02, k * 15 - 0.4, k * 15 + 0.4), (70, 52, 160), 61, flat=True)
    sc.add(r3d.box(-140, 43, 0, 190, -47, -45), (40, 190, 200), 62)
    sc.add(r3d.box(43, 45, 0, 190, -45, 120), (50, 205, 210), 63)
    for k in range(1, 13):
        sc.add(r3d.box(-140, 43, k * 15 - 0.4, k * 15 + 0.4, -45, -44.98), (28, 160, 175), 64, flat=True)
        sc.add(r3d.box(42.98, 43, k * 15 - 0.4, k * 15 + 0.4, -45, 120), (28, 160, 175), 64, flat=True)
    for k in range(-9, 3):
        sc.add(r3d.box(k * 15 - 0.4, k * 15 + 0.4, 0, 190, -45, -44.98), (28, 160, 175), 64, flat=True)
    # halı, tuvalet kâğıdı, çöp kovası
    sc.add(loft(np.array([(0, -70, -20, 26), (1.2, -70, -20, 26)], float)), (255, 200, 50), 65)
    sc.add(disc((1.2, -70, -20, 26)), (255, 210, 70), 65)
    sc.add(disc((1.3, -64, -26, 20)), (255, 140, 60), 66)
    sc.add(r3d.cyl_x(62, -38, 6.5, -32, -18, 18), (250, 245, 235), 67)
    sc.add(r3d.cyl_x(62, -38, 2, -17.9, -17.8, 12), (170, 120, 80), 68)
    sc.add(r3d.box(-31, -19, 46, 62, -32, -31.6), (250, 245, 235), 67)
    sc.add(r3d.cyl_y(-52, -34, 8, 0, 22, 16), (255, 110, 90), 69)
    sc.add(r3d.cyl_y(-52, -34, 8.6, 22, 24, 16), (255, 160, 120), 70)
    toilet_items(sc, t, True)
    return sc


# ------------------------------------------------------------------ arka planlar
_g = (_ys / H)[..., None]
MECH_BG = (np.array([10, 14, 60]) * (1 - _g) + np.array([70, 16, 100]) * _g).astype(np.float32)


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    gs = 24
    off = (t * 10) % gs
    m = ((_xs.astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    c = np.array([40, 230, 255]) * (0.3 + 0.7 * k) + np.array([120, 80, 255]) * (1 - k) * 0.5
    bg[m] = bg[m] * 0.6 + c * 0.4
    fx.twinkles(bg, t, n=26, c=(210, 240, 255))
    i, d = kick_index(t)
    if d < 0.4:
        r = 60 + d * 500
        ring = np.abs(np.hypot(_xs - W / 2, _ys - 330) - r) < 3
        bg[ring] = bg[ring] * 0.5 + np.array([60, 220, 255]) * 0.5 * (1 - d / 0.4)
    return bg



def desk_bg(t):
    return MECH_BG.copy()


# ------------------------------------------------------------------ kare
def make_cam(t, kind):
    x, y, z, yaw, pitch, s = ctl.cam(t) if kind == 'mech' else ctl.DESK_CAM
    k = kick(t, 0.1)
    s = s * (1 + 0.05 * k)
    cam = r3d.Camera((x, y, z), yaw, pitch, s, W, H, OY)
    cam.ox += 2.5 * k * math.sin(t * 97)
    cam.oy += 2.5 * k * math.cos(t * 83)
    return cam


def base_frame(t, kind):
    cam = make_cam(t, kind)
    if kind == 'mech':
        col, _, _ = r3d.render(mech_scene(t), cam, mech_bg(t), cut_z=ctl.cut_z(t), caps=caps_fn(t))
    else:
        col, _, _ = r3d.render(desk_scene(t), cam, desk_bg(t))
    return col, cam


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]



BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def fx_layer(col, t, cam, kind):
    """kabarcık, damla, girdap, basma halkası"""
    s, sl = cam.s, ctl.slow(t) if kind == 'mech' else 1
    tf = t / sl

    def P(x, y, z=0.1):
        a, b, _ = cam.proj(np.array([x, y, z]))
        return float(a), float(b)

    def dot(x, y, r, c, a=1.0):
        x, y, r = int(x), int(y), max(1, int(r))
        if 0 <= x < W - r and 0 <= y < H - r:
            col[y:y + r, x:x + r] = col[y:y + r, x:x + r] * (1 - a) + np.array(c) * a

    fl, si, bl, lv = ctl.flow(t), ctl.siphon(t), ctl.bowl(t), ctl.tank(t)
    if kind == 'mech':
        cut = ctl.cut_z(t)
        if cut > 1:
            return
        # sifonla giden kabarcıklar
        if si > 0.1:
            for k in range(34):
                q = ((tf * 1.5 + fx.hsh(k, 1)) % 1.0) * ctl.TRAP_S[-1]
                if q > ctl.CREST_S + (ctl.TRAP_S[-1] - ctl.CREST_S) * min(1, si * 1.3):
                    continue
                x, y = ctl.trap_at(q)
                o = (fx.hsh(k, 2) - 0.5) * 5
                ax, ay = P(x + o * 0.7, y + o * 0.7)
                fx.ring(col, ax, ay, 0.35 * s * (0.6 + fx.hsh(k, 3)), (235, 252, 255), 0.85 * si, 0.9)
        # çanağa düşen suyun sıçraması
        if fl > 0.1:
            for k in range(26):
                ph = (tf * 3 + fx.hsh(k, 4)) % 1.0
                side = k % 3 != 0
                xb = np.interp(bl, ctl.CAV[:, 0], ctl.CAV[:, 2 if side else 1])
                vx = (fx.hsh(k, 5) * 9 + 1) * (-1 if side else 1)
                ax, ay = P(xb + vx * ph, bl + 14 * fl * (0.4 + fx.hsh(k, 6)) * ph * (1 - ph) * 2)
                dot(ax, ay, 2 if s > 5 else 1, (225, 250, 255), 0.9)
            for k in range(20):                          # tankta çıkışa çekilen kabarcıklar
                ph = (tf * 1.6 + fx.hsh(k, 7)) % 1.0
                xx = 21 + 9 * fx.hsh(k, 8)
                yy = lv - (lv - 44) * ph
                ax, ay = P(xx + (25 + (3.4 if k % 2 else -3.4) - xx) * ph, yy)
                fx.ring(col, ax, ay, 0.22 * s, (225, 250, 255), 0.7 * fl, 0.8)
        if ctl.filling(t):
            for k in range(14):
                ph = (tf * 3 + fx.hsh(k, 9)) % 1.0
                ax, ay = P(ctl.FLOAT_X - 3.2 + (fx.hsh(k, 10) - 0.7) * 6 * ph, lv + 6 * ph * (1 - ph) * 2)
                dot(ax, ay, 2 if s > 7 else 1, (225, 250, 255), 0.9)
    elif fl + si > 0.1:
        # yukarıdan görünen girdap
        y, a, b, rz = cav_row(bl + 6.5)
        for k in range(70):
            ph = (t * 1.3 + fx.hsh(k, 1)) % 1.0
            r = 1 - ph * 0.9
            th = fx.hsh(k, 2) * 6.28 + ph * 9
            ax, ay = P((a + b) / 2 + (b - a) / 2 * r * math.cos(th), y + 0.2, rz * r * math.sin(th))
            yy, xx = int(ay), int(ax)
            if 0 <= yy < H and 0 <= xx < W and np.abs(col[yy, xx] - WATER).sum() < 60:
                dot(ax, ay, 2, (225, 250, 255), 0.9)
        for k in range(60):                              # kenardan inen su
            ph = (t * 2.2 + fx.hsh(k, 3)) % 1.0
            th = fx.hsh(k, 4) * 6.28
            yy = 40 - (40 - y) * ph
            _, a, b, rz = cav_row(yy)
            X, Z = (a + b) / 2 + (b - a) / 2 * math.cos(th), rz * math.sin(th)
            if Z < 3 or X > 0:
                if Z < 0.3 * X + 4:
                    ax, ay = P(X, yy, Z)
                    dot(ax, ay, 2, (120, 215, 255), 0.9 * fl)
    for c in ctl.ALL:
        d = t - c['b']
        if 0 <= d < 0.45 and (kind == 'mech') == (c in ctl.MECH_CYCLES):
            ax, ay = P(ctl.BTN_X, 85.0)
            fx.shock(col, ax, ay, d, c=(120, 255, 210), R=60)
            fx.burst(col, ax, ay, d, int(c['b'] * 10), c=(200, 255, 230), n=9, R=46)
    c = ctl.STORY
    if kind == 'mech':
        ax, ay = P(21, 26)
        fx.shock(col, ax, ay, t - c['s0'], c=(255, 240, 120), R=80)
        ax, ay = P(ctl.FLOAT_X, ctl.FULL)
        fx.burst(col, ax, ay, t - c['f1'], 5, c=(255, 230, 120), n=10, R=50)


def art(t):
    sc = ctl.scene(t)
    if sc in ('desk', 'mech'):
        col, cam = base_frame(t, sc)
        fx_layer(col, t, cam, sc)
        return col, cam
    x = (t - ctl.T_IN0) / (ctl.T_IN1 - ctl.T_IN0) if sc == 'trans_in' else (t - ctl.T_OUT0) / (ctl.T_OUT1 - ctl.T_OUT0)
    ka, kb = ('desk', 'mech') if sc == 'trans_in' else ('mech', 'desk')
    a, ca = base_frame(t, ka)
    fx_layer(a, t, ca, ka)
    b, cb = base_frame(t, kb)
    fx_layer(b, t, cb, kb)
    m = BAYM < ctl.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, (cb if sc == 'trans_in' else ca)


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def effects(col, t, cam):
    sc = ctl.scene(t)
    if sc == 'mech':
        for t0, t1, txt, wp, off in ctl.LABELS:
            if 0 <= t - t0 < 0.5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(255, 230, 180), n=7, R=26)
        if t >= 27.0:
            fx.speed_lines(col, t, min(1.0, (t - 27.0) / 1.0) * 0.7, n=24, c=(120, 230, 255))
    k = kick(t, 0.09)
    if k > 0.05:
        sft = int(round(3 * k))
        if sft:
            col[:, sft:, 0] = col[:, :-sft, 0]
            col[:, :-sft, 2] = col[:, sft:, 2]
        col *= (1 + 0.12 * k)


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = kick(t, 0.12)
    lab = ctl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ctl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(16, 40, 90), outline=(90, 220, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (200, 245, 255))
    for j in range(6):
        h = int(3 + 14 * k * (0.5 + 0.5 * fx.hsh(j, int(t * 15))))
        d.rectangle([272 + j * 7, 48 - h, 276 + j * 7, 48], fill=(255, 90, 160) if j % 2 else (90, 230, 255))
    sc = ctl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    bounce = 1.0 + 0.06 * k
    for t0, t1, num, txt in ctl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0) * bounce)
            for s0, s1, s_ in ctl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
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
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - ctl.FOLLOW[0])
                       * bounce)
    if sc == 'mech':
        for t0, t1, txt, wp, off in ctl.LABELS:
            if t0 <= t < t1:
                ax, ay = anchor(cam, wp, t)
                lb = M.cached('label', txt)
                bx = max(lb.width / 2 + 4, min(W - lb.width / 2 - 4, ax + off[0]))
                by = max(150, min(H - 20, ay + off[1]))
                kk = min(1.0, (t - t0) / 0.2)
                d.line([(bx, by), (bx + (ax - bx) * kk, by + (ay - by) * kk)], fill=M.OUT, width=4)
                d.line([(bx, by), (bx + (ax - bx) * kk, by + (ay - by) * kk)], fill=(250, 246, 232), width=2)
                if kk >= 1:
                    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=M.OUT)
                M.paste_scaled(im, lb, bx, by, M.pop_scale(t - t0))
    # ses baloncukları
    for i, (tb, txt, c) in enumerate(ctl.POPS):
        dd = t - tb
        if 0 <= dd < 0.45 * max(1, c['nb'] / 2) and (sc == 'mech') == (c in ctl.MECH_CYCLES):
            key = ('pop', txt, i % 3)
            if key not in M._cache:
                s_ = Image.new('RGBA', (190, 50), (0, 0, 0, 0))
                M.text(ImageDraw.Draw(s_), (6, 6), txt, M.F32, [(90, 240, 255), (255, 110, 190), (255, 240, 90)][i % 3],
                       stroke_width=4, stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(i, 3) - 0.5) * 70
            M.paste_scaled(im, M._cache[key], W * 0.4 + jx, 575 - dd * 40, M.pop_scale(dd) * (1 + 0.15 * k))
    return im


def frame(t):
    col, cam = art(t)
    effects(col, t, cam)
    col = fx.finish(col)
    img = Image.fromarray(col.astype(np.uint8)).convert('RGBA')
    img.alpha_composite(text_layer(t, cam))
    return img.convert('RGB').resize((720, 1280), Image.NEAREST)


def encode(out, i0, i1):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280',
                          '-r', str(ctl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / ctl.FPS).tobytes())
        if i % 30 == 0:
            print('kare', i, flush=True)
    p.stdin.close()
    p.wait()


def main():
    out = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == 'part':
        encode(out, int(sys.argv[3]), int(sys.argv[4]))
        return
    if len(sys.argv) > 2:
        for s in sys.argv[2:]:
            frame(float(s)).save(out.replace('.png', '_%s.png' % s))
        return
    encode(out, 0, int(ctl.DUR * ctl.FPS))


if __name__ == '__main__':
    main()
