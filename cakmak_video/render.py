# -*- coding: utf-8 -*-
"""'Çakmak nasıl çalışır?' — kesitli 3B piksel-art video, atari müziğinin kick'lerine tepki veren efektler."""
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

# ---- canlı palet
BODY = (255, 60, 150)
BODY_CAP = (215, 30, 120)
HEAD = (70, 50, 140)
HEAD_CAP = (55, 36, 115)
GUARD_C = (210, 220, 245)
WHEEL_C = (190, 200, 230)
RIM = (120, 130, 170)
FLINT = (90, 90, 110)
SPRING = (90, 240, 255)
JET = (255, 210, 80)
LEVER = (60, 220, 200)
LEVER_CAP = (40, 180, 165)
LIQ = (120, 200, 255)
GAS_C = (60, 40, 110)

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


def _rect(x, y, r):
    x0, x1, y0, y1 = r
    return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)


# ------------------------------------------------------------------ sahne
def ell_y(rx, rz, y0, y1, n=28):
    """y ekseni boyunca oval (eliptik) silindir"""
    T, N = [], []
    ang = [2 * math.pi * k / n for k in range(n + 1)]
    for a0, a1 in zip(ang, ang[1:]):
        p0 = (rx * math.cos(a0), rz * math.sin(a0))
        p1 = (rx * math.cos(a1), rz * math.sin(a1))
        am = (a0 + a1) / 2
        nx, nz = math.cos(am) / rx, math.sin(am) / rz
        nn = math.hypot(nx, nz)
        for tri in r3d._quad((p0[0], y0, p0[1]), (p1[0], y0, p1[1]), (p1[0], y1, p1[1]), (p0[0], y1, p0[1])):
            T.append(tri)
            N.append((nx / nn, 0, nz / nn))
        T.append([(0, y1, 0), (p0[0], y1, p0[1]), (p1[0], y1, p1[1])])
        N.append((0, 1, 0))
        T.append([(0, y0, 0), (p0[0], y0, p0[1]), (p1[0], y0, p1[1])])
        N.append((0, -1, 0))
    return np.array(T, float), np.array(N, float)


def lever_items(sc, t):
    a = ctl.lever_angle(t)
    Mr = r3d.rot_z(-a)
    T = (ctl.PIVOT[0], ctl.PIVOT[1], 0.0)
    sc.add(r3d.box(-9.5, 11.5, -1.0, 1.0, -4, 4), LEVER, 30, M=Mr, T=T, cut=True)
    sc.add(r3d.box(7.5, 11.5, 1.0, 2.6, -4, 4), LEVER, 30, M=Mr, T=T, cut=True)


def hood_items(sc, desk):
    """gerçek çakmaklardaki gibi: memeyi saran U biçimli metal başlık + çark yan kulakları"""
    g0, g1, gy0, gy1 = ctl.GUARD
    rx, rz = -g0, ctl.HOOD_Z
    n = 12
    th = [math.pi / 2 + math.pi * k / n for k in range(n + 1)]
    pts = [(rx * math.cos(a), rz * math.sin(a)) for a in th]
    back = (90, 96, 140)
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        Mr = r3d.rot_y(math.atan2(-dz, dx))
        c = GUARD_C if (desk or p0[1] + p1[1] > 0) else back
        sc.add(r3d.box(0, L + 0.05, gy0, gy1, -0.4, 0.4), c, 3, M=Mr, T=(p0[0], 0, p0[1]), cut=True)
        if desk and 3 <= i <= 8:
            # ön yüzdeki hava delikleri
            for j in range(3):
                sc.add(r3d.box(0.25 * L, 0.75 * L, 70 + j * 4.2, 72.4 + j * 4.2, 0.42, 0.47), (60, 60, 95), 4,
                       M=Mr, T=(p0[0], 0, p0[1]), flat=True)
    # çark kulakları (aksı tutar), U'nun arka uçlarından devam
    for zs in (-1, 1):
        c = GUARD_C if (desk or zs > 0) else back
        sc.add(r3d.box(-0.2, 9.4, gy0 + 2, gy1 - 3.5, zs * rz - 0.4, zs * rz + 0.4), c, 3, cut=True)
        sc.add(r3d.cyl_z(ctl.WHEEL[0], ctl.WHEEL[1], 1.1, zs * rz - 0.9, zs * rz + 0.9, 12), (150, 155, 190), 3,
               cut=True)


def lighter_items(sc, t, desk=False):
    x0, x1, y0, y1 = ctl.BODY
    rx = (x1 - x0) / 2
    sc.add(ell_y(rx, ctl.ZB, y0, ctl.TANK_TOP), BODY, 1, cut=True)
    if not desk:
        sc.add(ell_y(rx, ctl.ZB, y0, ctl.TANK_TOP), BODY, 1, cut=True, inner=True)
    else:
        # gövdedeki parlak etiket şeridi
        sc.add(ell_y(rx + 0.05, ctl.ZB + 0.05, 22, 40), (255, 235, 245), 8, cut=True)
        sc.add(ell_y(rx + 0.1, ctl.ZB + 0.1, 28, 34), (255, 170, 60), 9, cut=True)
    sc.add(ell_y(rx, ctl.ZB, ctl.TANK_TOP, 70.0), HEAD, 2, cut=True)
    hood_items(sc, desk)
    # çark + başparmak tekerleri
    wx, wy = ctl.WHEEL
    sc.add(r3d.cyl_z(wx, wy, ctl.WHEEL_R, -2.5, 2.5, 20), WHEEL_C, 5, cut=True)
    for za, zb in ((-5.8, -2.5), (2.5, 5.8)):
        sc.add(r3d.cyl_z(wx, wy, ctl.WHEEL_R + 0.5, za, zb, 20), RIM, 6, cut=True)
    # meme (gaz çıkışı)
    l = ctl.jet_lift(t)
    sc.add(r3d.cyl_y(ctl.JET_X, 0.0, ctl.JET_R, ctl.JET_Y0 + l, ctl.JET_Y1 + l, 14), JET, 7, cut=True)
    sc.add(r3d.cyl_y(ctl.JET_X, 0.0, 2.3, 70.5 + l, 71.6 + l, 14), JET, 7, cut=True)
    lever_items(sc, t)


def mech_scene(t):
    sc = r3d.Scene()
    lighter_items(sc, t)
    return sc


def caps_fn(t):
    sc_ = ctl.cam(t)[5]
    l = ctl.jet_lift(t)
    a = ctl.lever_angle(t)
    wa = ctl.wheel_angle(t)
    v = ctl.valve(t)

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
        x0, x1, y0, y1 = ctl.BODY
        inner = (x > x0 + ctl.WALL) & (x < x1 - ctl.WALL) & (y > y0 + ctl.WALL) & (y < ctl.TANK_TOP)
        body = _rect(x, y, (x0, x1, y0, ctl.TANK_TOP)) & ~inner
        paint(body, 101, BODY_CAP, (255, 120, 190))
        # sıvı bütan + üstteki gaz
        liq = inner & (y < ctl.LEVEL + 0.25 * math.sin(t * 3) * (x / 10))
        paint(liq, 102, LIQ)
        col[liq & (np.sin(x * 1.2 + y * 0.5 + t * 2) > 0.92)] = (200, 235, 255)
        paint(inner & ~liq, 103, GAS_C)
        # taş borusu, yay, taş
        f0, f1, fy0, fy1 = ctl.FTUBE
        tube = _rect(x, y, ctl.FTUBE) & ~_rect(x, y, (f0 + 0.6, f1 - 0.6, fy0 + 0.6, fy1 + 1))
        paint(tube, 104, (200, 205, 230))
        bore = _rect(x, y, (f0 + 0.6, f1 - 0.6, fy0 + 0.6, fy1))
        paint(bore, 105, (30, 24, 60))
        fb = ctl.FLINT_TOP - ctl.FLINT_LEN
        n = 9
        pitch = (fb - (fy0 + 0.8)) / n
        u = (y - fy0 - 0.8) / pitch
        zz = ctl.FLINT_X + 1.0 * (2 * np.abs(u - np.floor(u) - 0.5) * 2 - 1)
        spr = bore & (y < fb) & (np.abs(x - zz) < 0.35 * math.sqrt(1 + (4.0 / pitch) ** 2))
        paint(spr, 106, SPRING)
        fl = _rect(x, y, (ctl.FLINT_X - ctl.FLINT_R, ctl.FLINT_X + ctl.FLINT_R, fb, ctl.FLINT_TOP))
        paint(fl, 107, FLINT)
        col[fl & (((x * 7 + y * 3) % 1.0) < 0.2)] = (130, 130, 150)
        # kafa (meme ve taş deliği hariç)
        head = _rect(x, y, (x0, x1, ctl.TANK_TOP, 70.0)) & ~(np.abs(x - ctl.JET_X) < ctl.JET_R + 0.1) & \
            ~_rect(x, y, (f0, f1, 0, 80))
        paint(head, 108, HEAD_CAP, (100, 80, 180))
        # conta (vana)
        seal = _rect(x, y, (ctl.JET_X - 2.2, ctl.JET_X + 2.2, 59.5, 61.6)) & ~(np.abs(x - ctl.JET_X) < 0.5 * v)
        paint(seal, 109, (255, 110, 60))
        # meme
        jx = np.abs(x - ctl.JET_X)
        jet = (jx <= ctl.JET_R) & (y >= ctl.JET_Y0 + l) & (y <= ctl.JET_Y1 + l) & (jx >= ctl.JET_RI)
        jet |= (jx <= 2.3) & (y >= 70.5 + l) & (y <= 71.6 + l) & (jx >= ctl.JET_RI)
        paint(jet, 110, (235, 185, 60), (255, 235, 140))
        ch = (jx < ctl.JET_RI) & (y >= ctl.JET_Y0 + l) & (y <= ctl.JET_Y1 + l)
        paint(ch, 111, (120, 220, 255) if v > 0.05 else (40, 30, 80))
        # kol
        dx, dy = x - ctl.PIVOT[0], y - ctl.PIVOT[1]
        lx = math.cos(a) * dx - math.sin(a) * dy
        ly = math.sin(a) * dx + math.cos(a) * dy
        lev = ((lx >= -9.5) & (lx <= 11.5) & (ly >= -1.0) & (ly <= 1.0)) | \
              ((lx >= 7.5) & (lx <= 11.5) & (ly >= 1.0) & (ly <= 2.6))
        lev &= ~((x > f0) & (x < f1))
        paint(lev, 112, LEVER_CAP, (120, 255, 230))
        paint(np.hypot(dx, dy) < 0.6, 113, (250, 250, 255))
        # rüzgarlık ön duvarı
        g0, g1, gy0, gy1 = ctl.GUARD
        gd = _rect(x, y, (g0, g0 + 0.8, gy0, gy1))
        paint(gd, 114, (170, 180, 215), (240, 245, 255))
        # çark: tırtıklı disk
        wx, wy = ctl.WHEEL
        r = np.hypot(x - wx, y - wy)
        ang = np.arctan2(y - wy, x - wx) - wa
        teeth = 0.35 * (np.abs(((ang * 18 / math.pi) % 2) - 1))
        wh = r <= ctl.WHEEL_R - teeth
        paint(wh, 115, WHEEL_C)
        col[wh & (((ang * 3 / math.pi) % 2) < 1) & (r < ctl.WHEEL_R - 0.8)] = (160, 170, 205)
        paint(r < 0.9, 116, (80, 80, 110))
        return cid, col
    return f


def desk_scene(t):
    sc = r3d.Scene()
    sc.add(r3d.box(-200, 260, -8, 0, -120, 120), (110, 60, 40), 60)
    for k in range(-8, 11):
        sc.add(r3d.box(k * 24 - 0.5, k * 24 + 0.5, 0, 0.01, -120, 120), (90, 48, 32), 61, flat=True)
    lighter_items(sc, t, desk=True)
    # mum (alev her çakışta yanar) + kitap
    sc.add(r3d.cyl_y(58, -12, 9, 0, 46, 16), (255, 240, 220), 62)
    sc.add(r3d.box(57.6, 58.4, 46, 50, -12.4, -11.6), (40, 30, 30), 63)
    sc.add(r3d.box(-70, -20, 0, 10, -40, 10), (90, 200, 255), 64)
    sc.add(r3d.box(-68, -22, 10, 16, -38, 8), (255, 220, 70), 65)
    return sc


# ------------------------------------------------------------------ arka planlar
_g = (_ys / H)[..., None]
MECH_BG = (np.array([12, 8, 40]) * (1 - _g) + np.array([60, 14, 70]) * _g).astype(np.float32)


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    gs = 24
    off = (t * 10) % gs
    m = ((_xs.astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    c = np.array([255, 140, 40]) * (0.3 + 0.7 * k) + np.array([120, 80, 255]) * (1 - k) * 0.5
    bg[m] = bg[m] * 0.6 + c * 0.4
    fx.twinkles(bg, t, n=26, c=(255, 230, 200))
    i, d = kick_index(t)
    if d < 0.4:
        r = 60 + d * 500
        ring = np.abs(np.hypot(_xs - W / 2, _ys - 330) - r) < 3
        bg[ring] = bg[ring] * 0.5 + np.array([255, 150, 60]) * 0.5 * (1 - d / 0.4)
    return bg


DESK_BG = (np.array([20, 14, 60]) * (1 - _g) + np.array([120, 40, 110]) * _g).astype(np.float32)


def desk_bg(t):
    bg = DESK_BG.copy()
    kk = kick(t, 0.2)
    for k in range(20):
        x = 10 + fx.hsh(k, 1) * 340
        y = 10 + fx.hsh(k, 2) * 220
        bg[int(y):int(y) + 2, int(x):int(x) + 2] = (255, 255, 220)
    moon = np.hypot(_xs - 290, _ys - 90) < 24 + 3 * kk
    bg[moon] = (255, 240, 200)
    return bg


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


def fx_layer(col, t, cam, kind):
    """alev, kıvılcım, gaz, kabarcık — sahneye özgü efektler (geçişte her iki kareye de)"""
    s = cam.s
    sl = ctl.slow(t) if kind == 'mech' else 1
    # kabarcıklar (vana açıkken sıvı kaynar)
    v = ctl.valve(t)
    if kind == 'mech' and v > 0.05:
        for k in range(24):
            ph = (t / max(1, sl) * 3 + fx.hsh(k, 5)) % 1.0
            x = -9 + 18 * fx.hsh(k, 6)
            y = 3 + (ctl.LEVEL - 4) * ph
            ax, ay, _ = cam.proj(np.array([x, y, 0.1]))
            if 0 < ax < W and 0 < ay < H and fx.hsh(k, 7) < v:
                fx.ring(col, float(ax), float(ay), max(1.5, 0.5 * s * (0.3 + 0.4 * fx.hsh(k, 8))), (220, 240, 255),
                        0.8, 1.0)
    l = ctl.jet_lift(t)
    jx, jy, _ = cam.proj(np.array([ctl.JET_X, ctl.JET_Y1 + l + 0.2, 0.1]))
    jx, jy = float(jx), float(jy)
    fl = ctl.flame(t)
    # gaz (alev yokken görünür)
    if v > 0.05 and fl < 0.3:
        for k in range(40):
            ph = (t / max(0.5, sl) * 2.2 + fx.hsh(k, 11)) % 1.0
            hh = ph * 26 * s * 0.5
            x = jx + (fx.hsh(k, 12) - 0.5) * hh * 0.7 + math.sin(t * 3 + k) * 2
            y = jy - hh
            a = v * (1 - ph) * 0.7
            if 0 < x < W - 2 and 0 < y < H - 2:
                r = 1 if s < 10 else 2
                col[int(y):int(y) + r, int(x):int(x) + r] = col[int(y):int(y) + r, int(x):int(x) + r] * (1 - a) + \
                    np.array([170, 240, 255]) * a
    # kıvılcımlar
    fx0, fy0, _ = cam.proj(np.array([ctl.FLINT_X - 0.5, ctl.FLINT_TOP + 0.2, 0.2]))
    life = 0.25 * sl
    dt = 0.004 * sl
    tau = t - life
    while tau < t:
        rr = ctl.rolling(tau)
        if rr > 0.05:
            for j in range(4):
                sd = int(tau * 2000) * 5 + j
                ang = math.radians(150 + (fx.hsh(sd, 1) - 0.5) * 70)
                sp = (500 + 700 * fx.hsh(sd, 2)) / sl
                age = t - tau
                x = fx0 + math.cos(ang) * sp * age
                y = fy0 - math.sin(ang) * sp * age + 900 / sl / sl * age * age
                a = max(0.0, 1 - age / life)
                if 2 < x < W - 3 and 2 < y < H - 3:
                    tx = x - math.cos(ang) * sp * 0.012
                    ty = y + math.sin(ang) * sp * 0.012
                    c = (255, 250, 200) if a > 0.5 else (255, 160, 40)
                    fx.star(col, x, y, 2 if s > 15 else 1, c)
                    d = ImageDraw.Draw  # noqa: F841
                    n = 4
                    for q in range(n):
                        px_ = int(tx + (x - tx) * q / n)
                        py_ = int(ty + (y - ty) * q / n)
                        if 0 <= px_ < W and 0 <= py_ < H:
                            col[py_, px_] = col[py_, px_] * (1 - a) + np.array(c) * a
        tau += dt
    # alev
    if fl > 0.01:
        Hf = 16.0 * fl * s * (1 + 0.08 * math.sin(t * 37) + 0.05 * math.sin(t * 23))
        Wf = 5.0 * s * (0.6 + 0.4 * fl)
        R_ = Hf * 1.4
        x0, x1 = int(max(0, jx - R_)), int(min(W, jx + R_))
        y0, y1 = int(max(0, jy - Hf * 0.4 - R_)), int(min(H, jy - Hf * 0.4 + R_))
        if x1 > x0 and y1 > y0:
            xs = _xs[y0:y1, x0:x1].astype(np.float32)
            ys = _ys[y0:y1, x0:x1].astype(np.float32)
            vv = (jy - ys) / max(1.0, Hf)
            uu = (xs - jx) / max(1.0, Wf) - 0.12 * np.sin(vv * 6 - t * 18) * vv
            hw = 1.15 * np.sqrt(np.clip(vv, 0, 1)) * np.clip(1 - vv, 0, 1) ** 0.75
            ins = (vv > 0) & (vv < 1) & (np.abs(uu) < hw)
            sub = col[y0:y1, x0:x1]
            # parıltı
            gl = np.exp(-((xs - jx) ** 2 + (ys - (jy - Hf * 0.4)) ** 2) / (2 * (Hf * 0.45) ** 2)) * 0.55 * fl
            sub += (np.array([255, 150, 40]) - sub * 0.3) * gl[..., None]
            sub[ins] = (255, 130, 30)
            mid = ins & (np.abs(uu) < hw * 0.7) & (vv < 0.85)
            sub[mid] = (255, 220, 90)
            core = ins & (np.abs(uu) < hw * 0.4) & (vv < 0.4)
            sub[core] = (110, 160, 255)
            hot = ins & (np.abs(uu) < hw * 0.3) & (vv > 0.15) & (vv < 0.6)
            sub[hot] = (255, 255, 220)
            col[y0:y1, x0:x1] = sub
    # tutuşma anı
    for c in ctl.ALL:
        d = t - c['b']
        if c['fire'] and 0 <= d < 0.4 and ((kind == 'mech') == (c in ctl.MECH_CYCLES)):
            fx.shock(col, jx, jy - 10, d, c=(255, 200, 80), R=70 if kind == 'mech' else 40)
            fx.burst(col, jx, jy - 10, d, int(c['b'] * 10), c=(255, 220, 120), n=10, R=60 if kind == 'mech' else 30)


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
            fx.speed_lines(col, t, min(1.0, (t - 27.0) / 1.0) * 0.7, n=24, c=(255, 170, 80))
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
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(70, 30, 20), outline=(255, 170, 80), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (255, 220, 180))
    for j in range(6):
        h = int(3 + 14 * k * (0.5 + 0.5 * fx.hsh(j, int(t * 15))))
        d.rectangle([272 + j * 7, 48 - h, 276 + j * 7, 48], fill=(255, 90, 160) if j % 2 else (255, 170, 80))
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
    # ÇAK! baloncuğu her tutuşmada
    for c in ctl.ALL:
        dd = t - c['b']
        if c['fire'] and 0 <= dd < 0.45 * max(1, c['nb'] / 2) and (sc == 'mech') == (c in ctl.MECH_CYCLES):
            key = ('cak', int(c['b'] * 10) % 3)
            if key not in M._cache:
                s_ = Image.new('RGBA', (160, 46), (0, 0, 0, 0))
                sd = ImageDraw.Draw(s_)
                M.text(sd, (6, 6), 'ÇAK!', M.F32, [(255, 170, 60), (255, 90, 160), (255, 240, 90)][key[1]],
                       stroke_width=4, stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(int(c['b'] * 10), 3) - 0.5) * 100
            M.paste_scaled(im, M._cache[key], W * 0.62 + jx, 500 - dd * 40, M.pop_scale(dd) * (1 + 0.15 * k))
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
