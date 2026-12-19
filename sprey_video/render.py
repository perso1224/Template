# -*- coding: utf-8 -*-
"""'Sprey şişesi nasıl çalışır?' — kesitli 3B piksel-art video, atari müziğinin kick'lerine tepki veren efektler."""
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
import stl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 360

# ---- canlı palet
BOTTLE = (150, 210, 255)
BOTTLE_CAP = (110, 170, 240)
LIQ = (120, 255, 110)
LIQ_HI = (200, 255, 170)
HOUSE = (255, 130, 40)
HOUSE_CAP = (230, 100, 20)
COLLAR_C = (255, 80, 150)
TRIG = (255, 60, 140)
TRIG_CAP = (220, 40, 110)
NOZ_C = (255, 230, 60)
PISTON = (235, 240, 255)
BALL = (220, 228, 255)
SPRING = (90, 240, 255)
TUBE_C = (240, 240, 250)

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


# ------------------------------------------------------------------ meshler
def lathe(prof, n=28):
    T, N = [], []
    ang = [2 * math.pi * k / n for k in range(n + 1)]
    for (r0, y0), (r1, y1) in zip(prof, prof[1:] + prof[:1]):
        dr, dy = r1 - r0, y1 - y0
        L = math.hypot(dr, dy)
        if L < 1e-9:
            continue
        nr, ny = dy / L, -dr / L
        for a0, a1 in zip(ang, ang[1:]):
            am = (a0 + a1) / 2
            c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
            P = [(r0 * c0, y0, r0 * s0), (r0 * c1, y0, r0 * s1), (r1 * c1, y1, r1 * s1), (r1 * c0, y1, r1 * s0)]
            nn = (nr * math.cos(am), ny, nr * math.sin(am))
            for tri in ([P[0], P[2], P[1]], [P[0], P[3], P[2]]):
                T.append(tri)
                N.append(nn)
    return np.array(T, float), np.array(N, float)


WALL = 1.5
MESH_BOTTLE = lathe([(0, stl.BOT_Y0), (stl.BOT_R, stl.BOT_Y0), (stl.BOT_R, stl.BOT_Y1), (stl.NECK_R, -18.0),
                     (stl.NECK_R, 0.0), (stl.NECK_R - WALL, 0.0), (stl.NECK_R - WALL, -18.0),
                     (stl.BOT_R - WALL, stl.BOT_Y1 - 1), (stl.BOT_R - WALL, stl.BOT_Y0 + WALL),
                     (0, stl.BOT_Y0 + WALL)], 32)
MESH_TUBE = lathe([(stl.TUBE_RI, stl.TUBE_Y0), (stl.TUBE_RO, stl.TUBE_Y0), (stl.TUBE_RO, stl.TUBE_Y1),
                   (stl.TUBE_RI, stl.TUBE_Y1)], 12)
MESH_COLLAR = lathe([(stl.NECK_R, -4.0), (15.0, -4.0), (15.0, 10.0), (stl.NECK_R, 10.0)], 28)
ZH = 9.0


def r_out(y):
    return np.where(y < stl.BOT_Y1, stl.BOT_R,
                    np.where(y < -18.0, stl.BOT_R + (y - stl.BOT_Y1) * (stl.NECK_R - stl.BOT_R) / (-18.0 - stl.BOT_Y1),
                             stl.NECK_R))


def trig_items(sc, t, desk=False):
    a = stl.trig_angle(t)
    Mr = r3d.rot_z(-a)
    T = (stl.PIVOT[0], stl.PIVOT[1], 0.0)
    sc.add(r3d.box(-3.5, 3.5, -stl.TRIG_L, 4, -6, 6), TRIG, 30, M=Mr, T=T, cut=True)
    sc.add(r3d.box(-7.5, -3.5, -stl.TRIG_L, -stl.TRIG_L + 8, -6, 6), TRIG, 30, M=Mr, T=T, cut=True)


def pump_items(sc, t, desk=False):
    sc.add(MESH_COLLAR, COLLAR_C, 3, cut=True)
    for x0, x1, y0, y1 in stl.HOUSING:
        sc.add(r3d.box(x0, x1, y0, y1, -ZH, ZH), HOUSE, 20, cut=True)
        if not desk:
            sc.add(r3d.box(x0, x1, y0, y1, -ZH, ZH), HOUSE, 20, cut=True, inner=True)
    x0, x1, y0, y1 = stl.NOZZLE
    sc.add(r3d.box(x0, x1, y0, y1, -3.5, 3.5), NOZ_C, 21, cut=True)
    px = stl.piston_x(t)
    if not desk:
        sc.add(r3d.box(px, min(px + stl.PISTON_L, 24.0), 44.4, 51.6, -3.6, 3.6), PISTON, 22, cut=True)
    sc.add(r3d.box(24.0, px + stl.PISTON_L, 46.0, 50.0, -2.0, 2.0), PISTON, 22, cut=True)
    trig_items(sc, t, desk)


def mech_scene(t):
    sc = r3d.Scene()
    sc.add(MESH_BOTTLE, BOTTLE, 1, cut=True)
    sc.add(MESH_TUBE, TUBE_C, 2, cut=True)
    pump_items(sc, t)
    return sc


def _rect(x, y, r):
    x0, x1, y0, y1 = r
    return (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)


def caps_fn(t):
    sc_ = stl.cam(t)[5]
    px = stl.piston_x(t)
    lo, up = stl.lifts(t)
    a = stl.trig_angle(t)
    of, inf = stl.flows(t)

    def f(x, y):
        cid = np.zeros(x.shape, np.int32)
        col = np.zeros(x.shape + (3,), np.float32)
        hp = 14.0 / sc_
        hatch = ((x + y) % hp) < hp * 0.18
        ax = np.abs(x)

        def paint(m, i, c, hc=None):
            cid[m] = i
            col[m] = c
            if hc is not None:
                col[m & hatch] = hc
        # şişe duvarı + sıvı
        ro = r_out(y)
        wall = ((ax <= ro) & (ax >= ro - WALL) & (y >= stl.BOT_Y0) & (y <= 0)) | \
               ((ax <= stl.BOT_R) & (y >= stl.BOT_Y0) & (y <= stl.BOT_Y0 + WALL))
        paint(wall, 101, BOTTLE_CAP, (180, 225, 255))
        liq = (ax < ro - WALL) & (y > stl.BOT_Y0 + WALL) & (y < stl.LEVEL)
        paint(liq, 102, LIQ)
        col[liq & (np.sin(x * 0.4 + y * 0.25 + t * 3) > 0.93)] = LIQ_HI
        # boru
        tb = (ax <= stl.TUBE_RO) & (ax >= stl.TUBE_RI) & (y >= stl.TUBE_Y0) & (y <= stl.TUBE_Y1)
        paint(tb, 103, (210, 214, 235))
        paint((ax < stl.TUBE_RI) & (y >= stl.TUBE_Y0) & (y <= stl.TUBE_Y1), 102, LIQ)
        # bilezik
        cl = ((ax >= stl.NECK_R) & (ax <= 15) & (y >= -4) & (y < 0)) | ((ax <= 15) & (y >= 0) & (y <= 10) &
                                                                      (ax > stl.TUBE_RO))
        paint(cl, 104, COLLAR_C, (255, 140, 190))
        # tetik
        dx, dy = x - stl.PIVOT[0], y - stl.PIVOT[1]
        lx = math.cos(a) * dx - math.sin(a) * dy
        ly = math.sin(a) * dx + math.cos(a) * dy
        tg = ((np.abs(lx) <= 3.5) & (ly >= -stl.TRIG_L) & (ly <= 4)) | \
             ((lx >= -7.5) & (lx <= -3.5) & (ly >= -stl.TRIG_L) & (ly <= -stl.TRIG_L + 8))
        paint(tg, 110, TRIG_CAP, (255, 110, 170))
        pv = np.hypot(dx, dy) < 1.4
        paint(pv, 111, (250, 250, 255))
        # pompa gövdesi
        hs = np.zeros(x.shape, bool)
        for r in stl.HOUSING:
            hs |= _rect(x, y, r)
        hs &= ~((y >= 10) & (y < 35) & (ax <= stl.TUBE_RO))
        cav = _rect(x, y, stl.CAGE_LO) | _rect(x, y, stl.BORE) | _rect(x, y, stl.CAGE_UP) | _rect(x, y, stl.TOP_CH)
        seat_lo = (y >= 35) & (y < stl.SEAT_LO) & (ax > 1.0)
        seat_up = (y >= 52) & (y < stl.SEAT_UP) & (ax > 0.9) & (ax < 2.4)
        hs &= ~cav | seat_lo | seat_up
        paint(hs, 105, HOUSE_CAP, (255, 170, 80))
        # sıvı: kafes + hazne (pistonun solu) + üst kanal
        lq = ((cav & ~seat_lo & ~seat_up) & ~(_rect(x, y, stl.BORE) & (x > px))) | \
             ((y >= 34) & (y < 35) & (ax < stl.TUBE_RI))
        paint(lq, 102, LIQ)
        col[lq & (np.sin(x * 1.3 - of * 12 + y * 0.5) > 0.9)] = LIQ_HI
        # yay (zikzak)
        x0s = stl.BORE[0] + 0.3
        n = 7
        pitch = max(0.5, (px - x0s) / n)
        u = (x - x0s) / pitch
        zz = 48 + 2.9 * (2 * np.abs(u - np.floor(u) - 0.5) * 2 - 1)
        sp = (x >= x0s) & (x <= px) & (np.abs(y - zz) < 0.55 * np.sqrt(1 + (11.6 / pitch) ** 2) * 0.55)
        paint(sp & _rect(x, y, stl.BORE), 106, SPRING)
        # piston
        pi_ = (x >= px) & (x <= px + stl.PISTON_L) & (((y >= 44.4) & (y <= 51.6) & (x <= 24)) |
                                                       ((y >= 46) & (y <= 50)))
        paint(pi_, 107, (205, 212, 240), (250, 252, 255))
        paint(pi_ & (x <= px + 1.2) & (y >= 44.4), 107, (60, 60, 90))
        # bilyeler
        for cy, r, i in ((stl.SEAT_LO + stl.BALL_LO - 0.5 + lo, stl.BALL_LO, 108),
                         (stl.SEAT_UP + stl.BALL_UP - 0.4 + up, stl.BALL_UP, 109)):
            d = np.hypot(x, y - cy)
            m = d <= r
            paint(m, i, BALL)
            col[m & (np.hypot(x + r * 0.35, y - cy - r * 0.35) < r * 0.3)] = (255, 255, 255)
            col[m & (d > r * 0.8)] = (150, 160, 210)
        # meme: girdap odası + delik
        nz = _rect(x, y, stl.NOZZLE)
        sw = _rect(x, y, stl.SWIRL)
        ho = (x >= stl.SWIRL[1]) & (x <= stl.NOZZLE[1]) & (np.abs(y - stl.HOLE_Y) <= stl.HOLE_R)
        paint(nz & ~sw & ~ho, 112, (235, 200, 40), (255, 245, 150))
        paint(sw | ho, 102, LIQ)
        return cid, col
    return f


# ------------------------------------------------------------------ masa sahnesi
def desk_scene(t):
    sc = r3d.Scene()
    yt = stl.BOT_Y0
    sc.add(r3d.box(-260, 330, yt - 10, yt, -160, 140), (90, 60, 170), 60)
    for k in range(-10, 13):
        sc.add(r3d.box(k * 26 - 0.6, k * 26 + 0.6, yt, yt + 0.01, -160, 140), (74, 48, 150), 61, flat=True)
    sc.add(MESH_BOTTLE, BOTTLE, 1)
    sc.add(r3d.box(-18, 18, -110, -60, 29, 30.6), (255, 255, 255), 5)     # etiket
    sc.add(r3d.box(-12, 12, -96, -90, 30.6, 31), LIQ, 6, flat=True)
    pump_items(sc, t, desk=True)
    # saksı + bitki
    px_, pz_ = 150.0, -10.0
    sc.add(r3d.cyl_y(px_, pz_, 24, yt, yt + 46, 18), (255, 120, 60), 70)
    sc.add(r3d.cyl_y(px_, pz_, 26, yt + 40, yt + 50, 18), (255, 150, 90), 70)
    for k in range(7):
        ang = k * 2 * math.pi / 7 + 0.3
        h = 70 + 50 * fx.hsh(k, 4)
        lean = 0.35
        Mr = r3d.rot_y(ang) @ r3d.rot_z(lean * (1 if k % 2 else -1))
        sc.add(r3d.box(-1.2, 1.2, 0, h, -1.2, 1.2), (60, 200, 90), 71, M=Mr, T=(px_, yt + 46, pz_))
        sc.add(r3d.box(-9, 9, h - 6, h + 18, -1, 1), (90, 240, 110) if k % 2 else (60, 210, 120), 72, M=Mr,
               T=(px_, yt + 46, pz_))
    return sc


# ------------------------------------------------------------------ arka planlar
_g = (_ys / H)[..., None]
MECH_BG = (np.array([10, 30, 50]) * (1 - _g) + np.array([40, 20, 100]) * _g).astype(np.float32)


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    gs = 24
    off = (t * 10) % gs
    m = ((_xs.astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    c = np.array([120, 255, 140]) * (0.3 + 0.7 * k) + np.array([255, 120, 200]) * (1 - k) * 0.5
    bg[m] = bg[m] * 0.6 + c * 0.4
    fx.twinkles(bg, t, n=26, c=(220, 255, 230))
    i, d = kick_index(t)
    if d < 0.4:
        r = 60 + d * 500
        ring = np.abs(np.hypot(_xs - W / 2, _ys - 330) - r) < 3
        bg[ring] = bg[ring] * 0.5 + np.array([140, 255, 160]) * 0.5 * (1 - d / 0.4)
    return bg


DESK_BG = (np.array([20, 60, 110]) * (1 - _g) + np.array([120, 230, 200]) * _g).astype(np.float32)


def desk_bg(t):
    bg = DESK_BG.copy()
    bg[60:230, 200:330] = (255, 220, 120)
    bg[60:230, 263:267] = (200, 120, 60)
    bg[143:147, 200:330] = (200, 120, 60)
    kk = kick(t, 0.2)
    sun = np.hypot(_xs - 240, _ys - 110) < 22 + 4 * kk
    bg[sun] = (255, 250, 200)
    return bg


# ------------------------------------------------------------------ kare
def make_cam(t, kind):
    x, y, z, yaw, pitch, s = stl.cam(t) if kind == 'mech' else stl.DESK_CAM
    k = kick(t, 0.1)
    s = s * (1 + 0.05 * k)
    cam = r3d.Camera((x, y, z), yaw, pitch, s, W, H, OY)
    cam.ox += 2.5 * k * math.sin(t * 97)
    cam.oy += 2.5 * k * math.cos(t * 83)
    return cam


def pen_frame(t, kind):
    cam = make_cam(t, kind)
    if kind == 'mech':
        col, _, _ = r3d.render(mech_scene(t), cam, mech_bg(t), cut_z=stl.cut_z(t), caps=caps_fn(t))
    else:
        col, _, _ = r3d.render(desk_scene(t), cam, desk_bg(t))
    return col, cam


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def art(t):
    sc = stl.scene(t)
    if sc in ('desk', 'mech'):
        return pen_frame(t, sc)
    x = (t - stl.T_IN0) / (stl.T_IN1 - stl.T_IN0) if sc == 'trans_in' else (t - stl.T_OUT0) / (stl.T_OUT1 - stl.T_OUT0)
    a, ca = pen_frame(t, 'desk' if sc == 'trans_in' else 'mech')
    b, cb = pen_frame(t, 'mech' if sc == 'trans_in' else 'desk')
    m = BAYM < stl.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, (cb if sc == 'trans_in' else ca)


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def _poly_pts(poly, offset, spacing, n):
    seg = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(poly, poly[1:])]
    total = sum(s[2] for s in seg)
    out = []
    for i in range(n):
        p = (i * spacing + offset) % total
        for a, b, L in seg:
            if p <= L:
                out.append((a[0] + (b[0] - a[0]) * p / L, a[1] + (b[1] - a[1]) * p / L, 0.05))
                break
            p -= L
    return out


def flow_particles(t):
    of, inf = stl.flows(t)
    px = stl.piston_x(t)
    pts = _poly_pts([(px - 0.8, 48.5), (1.0, 48.5), (0.0, 51.0), (0.0, 56.0), (1.5, 57.0), (40.4, 57.0)],
                    of * 50.0, 2.6, 26)
    pts += _poly_pts([(0.0, -140.0), (0.0, 34.0), (0.0, 41.0), (2.0, 46.0)], inf * 60.0, 3.0, 64)
    # girdap odası
    for i in range(8):
        ang = i * 2 * math.pi / 8 + of * 26.0
        pts.append((41.9 + 1.0 * math.cos(ang), 57.0 + 1.4 * math.sin(ang), 0.05))
    return pts


def mist(col, t, cam, nozzle_xy, dirx):
    """memeden çıkan zerreler (ekran uzayında)"""
    sl = stl.slow(t) if stl.scene(t) == 'mech' else 1
    v = 900.0 / sl
    life = min(1.4, 420.0 / v + 0.2)
    dt = 0.006 * max(1, sl)
    nx, ny = nozzle_xy
    big = cam.s > 20
    tau = t - life
    k = 0
    while tau < t:
        dp = stl.press(tau + dt) - stl.press(tau)
        if dp > 0 and stl.scene(tau) == stl.scene(t):
            n = int(min(6, 2 + dp * 60))
            for j in range(n):
                sd = int(tau * 1000) * 7 + j
                ang = (fx.hsh(sd, 1) - 0.5) * 0.6
                sp = v * (0.6 + 0.6 * fx.hsh(sd, 2))
                age = t - tau
                x = nx + dirx * math.cos(ang) * sp * age
                y = ny + math.sin(ang) * sp * age + 60 * age * age
                if 0 <= x < W - 3 and 0 <= y < H - 3:
                    r = 2 if big else 1
                    a = max(0.0, 1 - age / life)
                    c = np.array([200, 255, 210]) if j % 3 else np.array([255, 255, 255])
                    col[int(y):int(y) + r + 1, int(x):int(x) + r + 1] = \
                        col[int(y):int(y) + r + 1, int(x):int(x) + r + 1] * (1 - a) + c * a
        tau += dt
        k += 1


def effects(col, t, cam):
    sc = stl.scene(t)
    if sc == 'mech':
        for t0, t1, txt, wp, off in stl.LABELS:
            if 0 <= t - t0 < 0.5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(220, 255, 200), n=7, R=26)
        if cam.s > 4:
            pts = np.array(flow_particles(t))
            ax, ay, _ = cam.proj(pts)
            r = 1 if cam.s < 20 else 2
            for x, y in zip(ax, ay):
                if r <= x < W - r - 1 and r <= y < H - r - 1:
                    col[int(y) - r + 1:int(y) + r, int(x) - r + 1:int(x) + r] = (240, 255, 230)
        nz = anchor(cam, (stl.HOLE_X, stl.HOLE_Y, 0.0), t)
        mist(col, t, cam, nz, 1)
        if t >= 27.0:
            fx.speed_lines(col, t, min(1.0, (t - 27.0) / 1.0) * 0.7, n=24, c=(160, 255, 180))
    else:
        nz = anchor(cam, (stl.HOLE_X, stl.HOLE_Y, 0.0), t)
        mist(col, t, cam, nz, 1)
    for c in stl.ALL:
        d = t - c[0]
        if 0 <= d < 0.45 and (sc == 'mech') == (c in stl.MECH_CYCLES):
            ax, ay = anchor(cam, (stl.HOLE_X, stl.HOLE_Y, 0.0), t)
            fx.shock(col, ax, ay, d, c=(200, 255, 220), R=50)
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
    lab = stl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = stl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(20, 60, 50), outline=(140, 255, 160), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (200, 255, 210))
    for j in range(6):
        h = int(3 + 14 * k * (0.5 + 0.5 * fx.hsh(j, int(t * 15))))
        d.rectangle([272 + j * 7, 48 - h, 276 + j * 7, 48], fill=(255, 90, 160) if j % 2 else (140, 255, 160))
    sc = stl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    bounce = 1.0 + 0.06 * k
    for t0, t1, num, txt in stl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0) * bounce)
            for s0, s1, s_ in stl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if stl.FOLLOW[0] <= t < stl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f_ = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f_)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f_
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - stl.FOLLOW[0])
                       * bounce)
    if sc == 'mech':
        for t0, t1, txt, wp, off in stl.LABELS:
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
    # FIŞ! baloncuğu her sıkışta
    for c in stl.ALL:
        dd = t - c[0]
        if 0 <= dd < 0.45 * max(1, c[4] / 2) and (sc == 'mech') == (c in stl.MECH_CYCLES):
            key = ('fis', int(c[0] * 10) % 3)
            if key not in M._cache:
                s_ = Image.new('RGBA', (150, 46), (0, 0, 0, 0))
                sd = ImageDraw.Draw(s_)
                M.text(sd, (6, 6), 'FIŞ!', M.F32, [(140, 255, 160), (255, 120, 200), (255, 230, 60)][key[1]],
                       stroke_width=4, stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(int(c[0] * 10), 3) - 0.5) * 100
            M.paste_scaled(im, M._cache[key], W * 0.62 + jx, 480 - dd * 40, M.pop_scale(dd) * (1 + 0.15 * k))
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
                          '-r', str(stl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / stl.FPS).tobytes())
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
    encode(out, 0, int(stl.DUR * stl.FPS))


if __name__ == '__main__':
    main()
