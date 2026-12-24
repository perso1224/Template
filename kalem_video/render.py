# -*- coding: utf-8 -*-
"""'Tükenmez kalem nasıl çalışır?' — kesitli 3B piksel-art video, atari müziğinin kick'lerine tepki veren efektler."""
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
import ktl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 380
RB = ktl.RB

# ---- canlı palet
BODY = (255, 70, 150)
BODY_CAP = (215, 40, 120)
PLUG = (60, 230, 210)
TUBE = (235, 240, 255)
TIP = (255, 196, 70)
TIP_CAP = (230, 160, 40)
BALL = (215, 225, 250)
INK = (40, 90, 255)
INK_HI = (110, 170, 255)
PAPER = (255, 255, 250)

_ys, _xs = np.mgrid[0:H, 0:W]

# ------------------------------------------------------------------ kick'ler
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


# ------------------------------------------------------------------ dönel gövde (torna) meshi
def lathe(prof, n=28):
    """kapalı (r, y) profilini (saat yönü tersine) y ekseni etrafında döndür"""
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


def _samp(f, y0, y1, n):
    return [(f(y), y) for y in np.linspace(y0, y1, n)]


def _profiles():
    body = _samp(ktl.body_ro, ktl.BODY_Y0, ktl.BODY_Y1, 14) + \
        [(ktl.body_ri(y), y) for y in (ktl.BODY_Y1, 18.0, 17.99, ktl.NECK + 0.01, ktl.NECK - 0.01)] + \
        [(ktl.tip_r(y), y) for y in np.linspace(ktl.NECK - 0.02, ktl.BODY_Y0, 6)]
    plug = [(0.35, ktl.BODY_Y1), (3.6, ktl.BODY_Y1), (3.6, ktl.PLUG_Y1), (0.35, ktl.PLUG_Y1)]
    yc = RB + math.sqrt(ktl.RC ** 2 - ktl.CH_R ** 2)
    cav = [(math.sqrt(max(0, ktl.RC ** 2 - (y - RB) ** 2)), y) for y in np.linspace(yc, ktl.LIP, 8)]
    tip = [(ktl.tip_r(ktl.LIP), ktl.LIP), (1.3, 4.0), (1.3, ktl.NECK), (1.1, ktl.NECK), (1.1, ktl.TIP_TOP),
           (ktl.CH_R, ktl.TIP_TOP), (ktl.CH_R, yc)] + cav
    tube = [(ktl.TUBE_RI, ktl.TUBE_Y0), (ktl.TUBE_RO, ktl.TUBE_Y0), (ktl.TUBE_RO, ktl.TUBE_Y1),
            (ktl.TUBE_RI, ktl.TUBE_Y1)]
    return body, plug, tip, tube


_BODY, _PLUG, _TIP, _TUBE = _profiles()
MESH_BODY = lathe(_BODY, 28)
MESH_PLUG = lathe(_PLUG, 28)
MESH_TIP = lathe(_TIP, 24)
MESH_TUBE = lathe(_TUBE, 20)


def pen_items(sc, Mr=None, T=None, body=True):
    if body:
        sc.add(MESH_BODY, BODY, 1, M=Mr, T=T, cut=True)
        sc.add(MESH_PLUG, PLUG, 2, M=Mr, T=T, cut=True)
    sc.add(MESH_TIP, TIP, 3, M=Mr, T=T, cut=True)
    sc.add(MESH_TUBE, TUBE, 4, M=Mr, T=T, cut=True)


# ------------------------------------------------------------------ mekanizma sahnesi
def paper_items(sc, t, x0, x1):
    s = ktl.S(t)
    zb = -1.2 if x1 - x0 < 30 else -30
    sc.add(r3d.box(x0, x1, -ktl.PAPER_T, 0, zb, 30), PAPER, 10, cut=True)
    # kağıt lifleri (kaymayı görelim diye)
    step = 0.22 if x1 - x0 < 10 else 2.0
    w = 0.05 if x1 - x0 < 10 else 0.4
    k0 = int(math.floor((x0 + s) / step)) - 1
    k1 = int(math.ceil((x1 + s) / step)) + 1
    for k in range(k0, k1):
        u = k * step + fx.hsh(k, 7) * step * 0.6
        x = u - s
        if x0 < x < x1:
            zz = -0.1 - fx.hsh(k, 9) * min(1.0, 8 * step)
            c = (200, 225, 255) if k % 3 else (255, 200, 230)
            sc.add(r3d.box(x - w, x + w, 0, 0.002, zz - w, zz + w), c, 11, flat=True)
    # çizgi (bilyenin bıraktığı mürekkep) — kesit düzleminin arkasındaki yarısı
    if s > 0.001:
        sc.add(r3d.box(max(x0, -s), 0.0, 0, 0.004, -0.28, 0.0), INK, 12, flat=True)


def mech_scene(t):
    sc = r3d.Scene()
    pen_items(sc)
    c = ktl.cam(t)
    span = W / c[5]
    paper_items(sc, t, c[0] - span, c[0] + span)
    return sc


def caps_fn(t):
    ang = ktl.ball_angle(t)
    s = ktl.S(t)
    itop = ktl.ink_top(t)
    film = min(math.pi, s / RB) if s > 0 else 0.0
    sc_ = ktl.cam(t)[5]

    def f(x, y):
        cid = np.zeros(x.shape, np.int32)
        col = np.zeros(x.shape + (3,), np.float32)
        ax = np.abs(x)
        hp = 14.0 / sc_
        hatch = ((x + y) % hp) < hp * 0.18
        # gövde
        yb = np.clip(y, ktl.BODY_Y0, ktl.BODY_Y1)
        ro = np.where(yb < 15, 1.45 + (yb - ktl.BODY_Y0) * (ktl.BODY_RO - 1.45) / (15 - ktl.BODY_Y0), ktl.BODY_RO)
        tr = np.where(y < 4.0, 0.48 + (y - ktl.LIP) * (1.3 - 0.48) / (4.0 - ktl.LIP), np.where(y >= ktl.NECK, 1.1, 1.3))
        ri = np.where(y < ktl.NECK, tr, np.where(y < 18, ktl.TUBE_RO, ktl.BODY_RI))
        m = (y >= ktl.BODY_Y0) & (y <= ktl.BODY_Y1) & (ax <= ro) & (ax >= ri)
        cid[m] = 101
        col[m] = BODY_CAP
        col[m & hatch] = (255, 120, 180)
        m = (y > ktl.BODY_Y1) & (y <= ktl.PLUG_Y1) & (ax <= 3.6) & (ax >= 0.35)
        cid[m] = 102
        col[m] = (40, 190, 175)
        # pirinç uç (kanal + bilye yuvası)
        rb = np.hypot(x, y - RB)
        m = (y >= ktl.LIP) & (y <= ktl.TIP_TOP) & (ax <= tr) & (rb > ktl.RC) & (ax > ktl.CH_R)
        cid[m] = 103
        col[m] = TIP_CAP
        col[m & hatch] = (255, 220, 120)
        # tüp
        m = (y >= ktl.TUBE_Y0) & (y <= ktl.TUBE_Y1) & (ax <= ktl.TUBE_RO) & (ax >= ktl.TUBE_RI)
        cid[m] = 104
        col[m] = (200, 210, 240)
        # mürekkep: tüp + kanal + yuvadaki boşluk
        ink = ((y >= ktl.TIP_TOP) & (y < itop) & (ax < ktl.TUBE_RI)) | \
              ((y >= RB) & (y <= ktl.TIP_TOP) & (ax <= ktl.CH_R)) | \
              ((rb <= ktl.RC) & (rb > RB) & (y > RB + 0.05))
        cid[ink] = 105
        col[ink] = INK
        wav = ink & (np.sin(y * 9 + x * 3 + t * 2) > 0.85)
        col[wav] = INK_HI
        # mürekkep yüzeyindeki tıkaç (jel)
        m = (y >= itop) & (y < itop + 1.2) & (ax < ktl.TUBE_RI)
        cid[m] = 106
        col[m] = (255, 160, 60)
        # bilye: dönen desen + üstündeki mürekkep filmi
        m = rb <= RB
        a = np.arctan2(y - RB, x) - ang
        sect = (np.floor(a / (math.pi / 4)) % 2) == 0
        cid[m] = 107
        col[m] = BALL
        col[m & sect] = (160, 175, 220)
        hl = m & (np.hypot(x + 0.12, y - RB - 0.12) < 0.07)
        col[hl] = (255, 255, 255)
        if film > 0:
            phi = np.arctan2(y - RB, x)          # dünya açısı
            # film: üstten (90°) saat yönünde aşağı doğru 'film' kadar
            d = (math.pi / 2 - phi) % (2 * math.pi)
            fm = m & (rb > RB - 0.04) & (d <= film)
            col[fm] = INK
        # kağıt + üstündeki çizgi
        m = (y < 0) & (y >= -ktl.PAPER_T)
        cid[m] = 108
        col[m] = (235, 238, 250)
        col[m & hatch] = (200, 210, 240)
        if s > 0:
            m = (y >= 0) & (y < 0.03) & (x <= 0) & (x >= -s) & (rb > RB)
            cid[m] = 105
            col[m] = INK
        return cid, col
    return f


# ------------------------------------------------------------------ masa sahnesi
TILT = math.radians(-24)
PEN_M = r3d.rot_y(math.radians(30)) @ r3d.rot_z(TILT)


def desk_scene(t):
    sc = r3d.Scene()
    sc.add(r3d.box(-260, 260, -8, -1.0, -200, 200), (120, 80, 200), 60)
    for k in range(-10, 11):
        sc.add(r3d.box(k * 26 - 0.6, k * 26 + 0.6, -1.0, -0.99, -200, 200), (100, 64, 176), 61, flat=True)
    sc.add(r3d.box(-60, 60, -1.0, -0.4, -40, 50), PAPER, 62)
    for k in range(-3, 6):   # çizgili kağıt
        sc.add(r3d.box(-60, 60, -0.4, -0.39, k * 9 - 0.25, k * 9 + 0.25), (140, 200, 255), 63, flat=True)
    sc.add(r3d.box(-48, -47, -0.4, -0.38, -40, 50), (255, 120, 150), 63, flat=True)
    u = ktl.desk_u(t)
    pts = [ktl.script_point(v) for v in np.arange(0, u, 1.4)] + [ktl.script_point(u)]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        L = math.hypot(xb - xa, zb - za)
        if L < 1e-4:
            continue
        a = math.atan2(zb - za, xb - xa)
        sc.add(r3d.box(-0.2, L + 0.2, 0, 0.05, -0.45, 0.45), INK, 64, M=r3d.rot_y(-a), T=(xa, -0.4, za), flat=True)
    px, pz = pts[-1]
    pen_items(sc, PEN_M, (px, -0.4, pz))
    # kalem kapağı + silgi kutusu
    sc.add(r3d.box(30, 50, -1.0, 10, -60, -42), (60, 230, 210), 65)
    sc.add(r3d.cyl_y(-58, -28, 7, -1, 30, 14), (255, 220, 60), 66)
    return sc


# ------------------------------------------------------------------ arka planlar
_g = (_ys / H)[..., None]
MECH_BG = (np.array([8, 20, 50]) * (1 - _g) + np.array([60, 20, 110]) * _g).astype(np.float32)


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    gs = 24
    off = (t * 10) % gs
    m = ((_xs.astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    c = np.array([80, 140, 255]) * (0.3 + 0.7 * k) + np.array([255, 90, 200]) * (1 - k) * 0.5
    bg[m] = bg[m] * 0.6 + c * 0.4
    fx.twinkles(bg, t, n=26, c=(220, 240, 255))
    i, d = kick_index(t)
    if d < 0.4:
        r = 60 + d * 500
        ring = np.abs(np.hypot(_xs - W / 2, _ys - 330) - r) < 3
        bg[ring] = bg[ring] * 0.5 + np.array([90, 170, 255]) * 0.5 * (1 - d / 0.4)
    return bg


DESK_BG = (np.array([30, 16, 80]) * (1 - _g) + np.array([255, 110, 150]) * _g).astype(np.float32)


def desk_bg(t):
    bg = DESK_BG.copy()
    kk = kick(t, 0.2)
    neon = np.array([90, 200, 255]) * (0.6 + 0.4 * kk)
    bg[70:74, 40:320] = neon
    for k in range(14):
        x = 20 + fx.hsh(k, 1) * 320
        y = 20 + fx.hsh(k, 2) * 160
        bg[int(y):int(y) + 2, int(x):int(x) + 2] = (255, 255, 220)
    return bg


# ------------------------------------------------------------------ kare
def make_cam(t, kind):
    x, y, z, yaw, pitch, s = ktl.cam(t) if kind == 'mech' else ktl.DESK_CAM
    k = kick(t, 0.1)
    s = s * (1 + 0.05 * k)
    cam = r3d.Camera((x, y, z), yaw, pitch, s, W, H, OY)
    cam.ox += 2.5 * k * math.sin(t * 97)
    cam.oy += 2.5 * k * math.cos(t * 83)
    return cam


def pen_frame(t, kind):
    cam = make_cam(t, kind)
    if kind == 'mech':
        sc = mech_scene(t)
        cz = ktl.cut_z(t)
        col, _, _ = r3d.render(sc, cam, mech_bg(t), cut_z=cz, caps=caps_fn(t))
    else:
        col, _, _ = r3d.render(desk_scene(t), cam, desk_bg(t))
    return col, cam


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def art(t):
    sc = ktl.scene(t)
    if sc in ('desk', 'mech'):
        return pen_frame(t, sc)
    x = (t - ktl.T_IN0) / (ktl.T_IN1 - ktl.T_IN0) if sc == 'trans_in' else (t - ktl.T_OUT0) / (ktl.T_OUT1 - ktl.T_OUT0)
    a, ca = pen_frame(t, 'desk' if sc == 'trans_in' else 'mech')
    b, cb = pen_frame(t, 'mech' if sc == 'trans_in' else 'desk')
    m = BAYM < ktl.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, (cb if sc == 'trans_in' else ca)


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def ink_particles(t):
    """kanaldan inen, bilyenin sağından dolaşıp kağıda bırakılan mürekkep damlacıkları"""
    s = ktl.S(t)
    yc = 2 * RB + 0.02
    L1 = 2.6 - yc
    L2 = math.pi * (RB + 0.01)
    out = []
    sp = 0.09
    for i in range(70):
        p = (i * sp + s * 1.0) % (70 * sp)
        if p < L1:
            out.append((0.0 + 0.05 * math.sin(i * 1.7), 2.6 - p, 0.02))
        elif p < L1 + L2:
            a = math.pi / 2 - (p - L1) / (RB + 0.01)
            out.append(((RB + 0.015) * math.cos(a), RB + (RB + 0.015) * math.sin(a), 0.02))
        else:
            out.append((-(p - L1 - L2), 0.015, 0.02))
    return out


def effects(col, t, cam):
    sc = ktl.scene(t)
    if sc == 'mech':
        for t0, t1, txt, wp, off in ktl.LABELS:
            if 0 <= t - t0 < 0.5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(200, 240, 255), n=7, R=26)
        if 8.4 <= t < 10.2:     # zum çizgileri
            fx.speed_lines(col, t, math.sin(math.pi * (t - 8.4) / 1.8) * 0.9, n=30, c=(160, 210, 255))
        if t >= 9.6 and not (19.6 <= t < 23.2) and cam.s > 40:
            pts = np.array(ink_particles(t))
            ax, ay, _ = cam.proj(pts)
            for x, y in zip(ax, ay):
                if 1 <= x < W - 2 and 1 <= y < H - 2:
                    col[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2] = (150, 230, 255)
            # yazarken temas noktasında vuruş kıvılcımı
            i, d = kick_index(t)
            if ktl.speed(t) > 0 and d < 0.35 and KSTR[i] > 0.85:
                ax0, ay0 = anchor(cam, (0, 0, 0), t)
                fx.burst(col, ax0, ay0, d, i, c=(120, 200, 255), n=8, R=40)
        if 20.2 <= t < 23.0:    # hava kabarcıkları: arkadaki delikten tüpe
            it = ktl.ink_top(t)
            for k in range(10):
                ph = (t * 0.9 + k / 10) % 1.0
                yy = ktl.PLUG_Y1 - (ktl.PLUG_Y1 - it - 1.5) * ph
                xx = 0.5 * math.sin(k * 2.1 + t * 5)
                ax, ay = anchor(cam, (xx, yy, 0.05), t)
                fx.ring(col, ax, ay, 2 + 1.5 * fx.hsh(k, 3), (220, 250, 255), 0.9, 1.2)
        if t >= 27.0:
            fx.speed_lines(col, t, min(1.0, (t - 27.0) / 1.0) * 0.7, n=24, c=(120, 180, 255))
    k = kick(t, 0.09)
    if k > 0.05:
        sft = int(round(3 * k))
        if sft:
            col[:, sft:, 0] = col[:, :-sft, 0]
            col[:, :-sft, 2] = col[:, sft:, 2]
        col *= (1 + 0.12 * k)


def inset(d, t):
    """sol altta: o ana kadar yazılan el yazısı (üstten görünüş)"""
    if not (ktl.W0 <= t < ktl.T_OUT0 and ktl.scene(t) == 'mech') or 19.4 <= t < 23.0:
        return
    x0, y0, w, h = 10, 520, 150, 84
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(250, 250, 240), outline=M.OUT, width=2)
    for k in range(1, 4):
        d.line([(x0 + 2, y0 + k * 21), (x0 + w - 2, y0 + k * 21)], fill=(170, 210, 255), width=1)
    M.text(d, (x0 + 4, y0 - 12), 'KAĞIT', M.F8, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
    u = ktl.S(t) * 2.2
    pts = []
    for v in np.arange(0, u, 0.6):
        a = v / 2.2
        px = 1.25 * a - 2.9 * math.sin(a)
        pz = -4.2 * math.cos(a)
        pts.append((px, pz))
    if not pts:
        return
    sh = max(0.0, pts[-1][0] - 26)
    line = [(x0 + 8 + (px - sh) * 4.6, y0 + h / 2 + pz * 7) for px, pz in pts if px - sh > -1.5]
    if len(line) > 1:
        d.line(line, fill=INK, width=2)
    d.ellipse([line[-1][0] - 3, line[-1][1] - 3, line[-1][0] + 3, line[-1][1] + 3], fill=(255, 70, 150))


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = kick(t, 0.12)
    lab = ktl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ktl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(20, 30, 90), outline=(110, 180, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (190, 230, 255))
    for j in range(6):
        h = int(3 + 14 * k * (0.5 + 0.5 * fx.hsh(j, int(t * 15))))
        d.rectangle([272 + j * 7, 48 - h, 276 + j * 7, 48], fill=(255, 70, 150) if j % 2 else (110, 180, 255))
    sc = ktl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    bounce = 1.0 + 0.06 * k
    for t0, t1, num, txt in ktl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0) * bounce)
            for s0, s1, s_ in ktl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if ktl.FOLLOW[0] <= t < ktl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f_ = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f_)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f_
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - ktl.FOLLOW[0])
                       * bounce)
    if sc == 'mech':
        for t0, t1, txt, wp, off in ktl.LABELS:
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
        inset(d, t)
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
                          '-r', str(ktl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / ktl.FPS).tobytes())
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
    encode(out, 0, int(ktl.DUR * ktl.FPS))


if __name__ == '__main__':
    main()
