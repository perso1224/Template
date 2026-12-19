# -*- coding: utf-8 -*-
"""'Zımba nasıl çalışır?' — kesitli 3B piksel-art video, atari müziğinin kick'lerine tepki veren efektler."""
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
import zbt  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 380
ZS = zbt.ZS

# ---- canlı palet (gece moru + neon)
ARM = (255, 40, 90)
ARM_CAP = (200, 20, 70)
MAG = (200, 210, 245)
MAG_CAP = (150, 160, 210)
BASE = (60, 44, 120)
BASE_CAP = (44, 30, 92)
ANVIL = (230, 236, 255)
RAIL = (130, 140, 200)
STAPLE = (255, 236, 90)
STRIP = (230, 210, 120)
BLADE = (90, 255, 220)
SPRING = (255, 150, 40)
PUSHER = (255, 80, 220)
PAPERS = [(255, 255, 255), (120, 230, 255), (255, 170, 220)]

_ys, _xs = np.mgrid[0:H, 0:W]

# ------------------------------------------------------------------ kick'ler
_KF = os.path.join(HERE, 'kicks.json')
KICKS = np.array(json.load(open(_KF))['kicks']) if os.path.exists(_KF) else np.array([])
KSTR = np.array(json.load(open(_KF))['strength']) if os.path.exists(_KF) else np.array([])


def kick(t, tau=0.12):
    """son kick'ten bu yana sönen darbe (0..1)"""
    if len(KICKS) == 0:
        return 0.0
    i = np.searchsorted(KICKS, t + 1e-4) - 1
    if i < 0:
        return 0.0
    d = t - KICKS[i]
    return float(KSTR[i] * math.exp(-d / tau))


def kick_index(t):
    if len(KICKS) == 0:
        return -1, 9.0
    i = int(np.searchsorted(KICKS, t + 1e-4) - 1)
    return i, (t - KICKS[i]) if i >= 0 else 9.0


# ------------------------------------------------------------------ parçalar
def base_items(sc):
    z0, z1 = -50.0, 50.0
    g0, g1 = ZS - 3.0, ZS + 3.0
    sc.add(r3d.box(-9, 9, 0, 3.2, z0, z1), BASE, 1, cut=True)
    sc.add(r3d.box(-9, 9, 3.2, 4.0, z0, g0), BASE, 1, cut=True)
    sc.add(r3d.box(-9, 9, 3.2, 4.0, g1, z1), BASE, 1, cut=True)
    for xa, xb in ((-9, -6.7), (-4.2, 4.2), (6.7, 9)):
        sc.add(r3d.box(xa, xb, 3.2, 4.0, g0, g1), ANVIL, 2, cut=True)
    # oluk tabanı (parlak)
    for sg in (-1, 1):
        sc.add(r3d.box(min(sg * 4.2, sg * 6.7), max(sg * 4.2, sg * 6.7), 3.05, 3.2, g0, g1), (255, 255, 255), 3,
               cut=True, flat=True)
    # kauçuk ayaklar
    for zz in (-46, 44):
        sc.add(r3d.box(-8, 8, -0.8, 0, zz - 3, zz + 3), (30, 24, 50), 4, cut=True)


def paper_items(sc, px, kind):
    if kind == 'mech':
        x0, x1 = px - 200, px + 40
        zr = (ZS - 26, ZS + 40)
    else:
        x0, x1 = -34, 30
        zr = (ZS - 30, ZS + 22)
    for i, c in enumerate(PAPERS):
        y0 = zbt.PAPER_B + i * 0.4
        sc.add(r3d.box(x0 + i * 0.7, x1 - i * 0.5, y0, y0 + 0.4, zr[0] + i, zr[1] - i * 0.6), c, 10 + i, cut=True)


def mag_rot(st):
    phi = math.asin(st['hm'] / zbt.LEV)
    return phi


def rot_about_hinge(phi):
    """x ekseni etrafında menteşede dönüş: ön yukarı kalkar"""
    R = r3d.rot_x(-phi)
    piv = np.array([0, zbt.YH, zbt.ZH])
    T = piv - R @ piv
    return R, T


def magazine_items(sc, st, t):
    phi = mag_rot(st)
    R, T = rot_about_hinge(phi)
    zf = ZS + 1.0
    for sg in (-1, 1):
        if sg > 0 and zbt.open_side(t):
            continue
        sc.add(r3d.box(min(sg * 6.4, sg * 7.4), max(sg * 6.4, sg * 7.4), 5.2, 9.4, -40, zf), MAG, 20, M=R, T=T,
               cut=True)
    if not zbt.open_side(t):
        sc.add(r3d.box(-7.4, 7.4, 9.0, 9.4, -40, ZS - 0.5), MAG, 20, M=R, T=T, cut=True)
    sc.add(r3d.box(-5.5, 5.5, 5.6, 8.6, -40, ZS - 0.5), RAIL, 21, M=R, T=T)
    # tel şeridi
    front = ZS - 0.35 + (zbt.STEP * st['adv'] if st['slot_empty'] else 0.0)
    if st['slot_empty'] and st['adv'] >= 1.0:
        front = ZS + 0.25
    back = front - 20.0
    y0 = zbt.STAPLE_Y0
    sc.add(r3d.box(-6.2, 6.2, y0 + zbt.LEG_L, y0 + zbt.LEG_L + zbt.CROWN_T, back, front), STRIP, 22, M=R, T=T)
    for sg in (-1, 1):
        sc.add(r3d.box(sg * 6.0 - 0.22, sg * 6.0 + 0.22, y0, y0 + zbt.LEG_L, back, front), STRIP, 22, M=R, T=T)
    for k in range(0, 33, 2):   # tel çizgileri
        zz = front - k * zbt.STEP - 0.05
        sc.add(r3d.box(-6.2, 6.2, y0 + zbt.LEG_L + zbt.CROWN_T, y0 + zbt.LEG_L + zbt.CROWN_T + 0.02, zz - 0.06,
                       zz), (150, 120, 60), 23, M=R, T=T, flat=True)
    # itici + yay
    pz = back - 1.6
    sc.add(r3d.box(-6.2, 6.2, 8.6, 9.0, pz, back), PUSHER, 24, M=R, T=T)
    sc.add(r3d.box(-1.4, 1.4, 9.0, 11.0, pz, pz + 1.2), PUSHER, 24, M=R, T=T)
    z_end = -39.0
    n = 22
    for k in range(n):
        zz = z_end + (pz - z_end) * (k + 0.5) / n
        sc.add(r3d.cyl_z(0, 9.0, 1.1, zz - 0.2, zz + 0.2, 10), SPRING, 25, M=R, T=T)
    sc.add(r3d.box(-0.25, 0.25, 8.75, 9.25, z_end, pz), SPRING, 25, M=R, T=T)


def arm_items(sc, st, t):
    phi = math.asin(st['arm_lift'] / zbt.LEV)
    R, T = rot_about_hinge(phi)
    if not zbt.open_side(t):
        sc.add(r3d.box(-8.5, 8.5, 10.5, 13.5, -48, ZS + 2.5), ARM, 30, M=R, T=T, cut=True)
        sc.add(r3d.box(-6.0, 6.0, 13.5, 14.6, -30, ZS - 4), (255, 120, 160), 31, M=R, T=T, cut=True)
    # bıçak (telin hemen üstünde)
    tip = zbt.STAPLE_Y0 + zbt.LEG_L + zbt.CROWN_T
    sc.add(r3d.box(-6.2, 6.2, tip, 10.5, ZS - 0.25, ZS + 0.25), BLADE, 32, M=R, T=T)
    # menteşe pimi
    sc.add(r3d.cyl_x(zbt.YH, zbt.ZH, 1.6, -9.6, 9.6, 14), (230, 230, 255), 33)


def staple_items(sc, off, x, oid, z=ZS, lift=0.0):
    y_crown = zbt.STAPLE_Y0 + zbt.LEG_L - off + lift
    sc.add(r3d.box(x - 6.2, x + 6.2, y_crown, y_crown + zbt.CROWN_T, z - 0.25, z + 0.25), STAPLE, oid)
    for sg in (-1, 1):
        pts = zbt.leg_points(off, sg)
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            xa, xb = xa + x, xb + x
            ya, yb = ya + lift, yb + lift
            L = math.hypot(xb - xa, yb - ya)
            if L < 1e-4:
                continue
            ang = math.atan2(yb - ya, xb - xa)
            Mr = r3d.rot_z(ang)
            sc.add(r3d.box(-0.03, L + 0.03, -0.2, 0.2, -0.25, 0.25), STAPLE, oid, M=Mr, T=(xa, ya, z))


def stapler_scene(t, kind):
    st = zbt.state(t, kind)
    sc = r3d.Scene()
    base_items(sc)
    paper_items(sc, st['px'], kind)
    magazine_items(sc, st, t)
    arm_items(sc, st, t)
    if not st['slot_empty'] and st['staple_off'] is not None:
        staple_items(sc, st['staple_off'], 0.0, 40, lift=st['hm'])
    elif not st['slot_empty']:
        staple_items(sc, 0.0, 0.0, 40, lift=st['hm'])
    for i, xp in enumerate(zbt.placed(t, kind)):
        x = xp + st['px'] if kind == 'mech' else 0.0
        if -60 < x < 60:
            staple_items(sc, zbt.PUSH, x, 41 + i % 2)
    if kind == 'desk':
        desk_items(sc, t)
    return sc, st


def desk_items(sc, t):
    sc.add(r3d.box(-160, 160, -6, -0.8, -120, 120), (150, 90, 60), 60)
    for k in range(-8, 9):
        sc.add(r3d.box(k * 20 - 0.4, k * 20 + 0.4, -0.8, -0.79, -120, 120), (120, 70, 46), 61, flat=True)
    # kalemlik + kalemler
    sc.add(r3d.cyl_y(-40, -20, 9, -0.8, 22, 16), (60, 220, 200), 62)
    for k, c in enumerate(((255, 220, 60), (255, 80, 120), (120, 160, 255))):
        sc.add(r3d.cyl_y(-43 + k * 3, -20 + (k - 1) * 2, 1.3, 20, 34 + k * 3, 6), c, 63 + k)
    # yapışkan notlar
    sc.add(r3d.box(28, 46, -0.8, 0.4, -10, 8), (255, 240, 90), 66)
    sc.add(r3d.box(30, 48, 0.4, 1.0, -8, 10), (255, 140, 200), 67)


# ------------------------------------------------------------------ kesit kapakları
def caps_fn(t, kind):
    st = zbt.state(t, kind)
    hm = st['hm']
    al = st['arm_lift']
    px = st['px']
    zc = zbt.cut_z(t)

    def f(x, y):
        cid = np.zeros(x.shape, np.int32)
        col = np.zeros(x.shape + (3,), np.float32)
        hatch = ((x + y) % 1.6) < 0.28
        # taban + örs oluğu
        base = (np.abs(x) <= 9) & (y >= 0) & (y <= 4.0)
        if abs(zc - ZS) < 3:
            groove = (np.abs(x) >= 4.2) & (np.abs(x) <= 6.7) & (y > 3.05)
            base &= ~groove
            anv = base & (y >= 3.2)
        else:
            anv = np.zeros_like(base)
        cid[base] = 101
        col[base] = BASE_CAP
        col[base & hatch] = (90, 70, 170)
        cid[anv] = 102
        col[anv] = (190, 196, 230)
        # kağıt katmanları
        for i, c in enumerate(PAPERS):
            y0 = zbt.PAPER_B + i * 0.4
            m = (y >= y0) & (y < y0 + 0.4) & (x >= px - 200 + i * 0.7) & (x <= px + 40 - i * 0.5)
            cid[m] = 103 + i
            col[m] = np.array(c) * 0.85
        # şarjör yan duvarları
        for sg in (-1, 1):
            m = (np.abs(x) >= 6.4) & (np.abs(x) <= 7.4) & (np.sign(x) == sg) & (y >= 5.2 + hm) & (y <= 9.4 + hm)
            cid[m] = 110
            col[m] = MAG_CAP
            col[m & hatch] = (220, 226, 255)
        # kol
        m = (np.abs(x) <= 8.5) & (y >= 10.5 + al) & (y <= 13.5 + al)
        cid[m] = 111
        col[m] = ARM_CAP
        col[m & hatch] = (255, 100, 140)
        return cid, col
    return f


# ------------------------------------------------------------------ arka planlar
MECH_BG = np.zeros((H, W, 3), np.float32)
_g = (_ys / H)[..., None]
MECH_BG[:] = np.array([16, 6, 40]) * (1 - _g) + np.array([90, 10, 90]) * _g


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    gs = 24
    off = (t * 10) % gs
    m = (((_xs).astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    c = np.array([255, 60, 200]) * (0.3 + 0.7 * k) + np.array([90, 230, 255]) * (1 - k) * 0.7
    bg[m] = bg[m] * 0.55 + c * 0.45
    fx.twinkles(bg, t, n=26, c=(255, 240, 255))
    # kick'te nabız gibi büyüyen halka
    i, d = kick_index(t)
    if d < 0.4:
        r = 60 + d * 500
        ring = np.abs(np.hypot(_xs - W / 2, _ys - 330) - r) < 3
        bg[ring] = bg[ring] * 0.5 + np.array([255, 80, 220]) * 0.5 * (1 - d / 0.4)
    return bg


DESK_BG = np.zeros((H, W, 3), np.float32)
DESK_BG[:] = np.array([40, 20, 90]) * (1 - _g) + np.array([255, 80, 160]) * _g


def desk_bg(t):
    bg = DESK_BG.copy()
    # pencere + neon tabela
    bg[60:200, 40:160] = (30, 40, 110)
    bg[60:200, 98:102] = (20, 20, 60)
    bg[128:132, 40:160] = (20, 20, 60)
    for k in range(12):
        x = 45 + fx.hsh(k, 1) * 110
        y = 65 + fx.hsh(k, 2) * 130
        bg[int(y):int(y) + 2, int(x):int(x) + 2] = (255, 255, 200)
    kk = kick(t, 0.2)
    neon = np.array([90, 255, 230]) * (0.6 + 0.4 * kk)
    bg[90:94, 210:320] = neon
    bg[150:154, 210:320] = neon
    bg[90:154, 210:214] = neon
    bg[90:154, 316:320] = neon
    return bg


# ------------------------------------------------------------------ kare
def stapler_frame(t, kind, camt=None):
    x, y, z, yaw, pitch, s = camt or zbt.cam(t)
    k = kick(t, 0.1)
    s = s * (1 + 0.05 * k)          # kick'te zoom vuruşu
    cam = r3d.Camera((x, y, z), yaw, pitch, s, W, H, OY)
    sh = zbt.shake(t)
    cam.ox += sh[0] + 2.5 * k * math.sin(t * 97)
    cam.oy += sh[1] + 2.5 * k * math.cos(t * 83)
    bg = mech_bg(t) if kind == 'mech' else desk_bg(t)
    sc, st = stapler_scene(t, kind)
    cz = zbt.cut_z(t) if kind == 'mech' else None
    col, zb, idb = r3d.render(sc, cam, bg, cut_z=cz, caps=caps_fn(t, kind) if cz is not None else None)
    return col, cam


def nsub(t):
    kind = 'mech' if zbt.scene(t) == 'mech' else 'desk'
    if kind == 'mech' and t >= 23.0:
        for a, d in zbt.ACC:
            if a <= t < a + d:
                return 4 if d <= 0.4 else (2 if d <= 0.8 else 1)
    if kind == 'desk':
        for c in zbt.DESK_CYCLES:
            if c[0] - 0.05 <= t < c[3] + 0.05:
                return 3
    return 1


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def blurred(t, kind):
    n = nsub(t)
    ct = zbt.cam(t)
    if n == 1:
        return stapler_frame(t, kind, ct)
    acc = None
    for k in range(n):
        c, cam = stapler_frame(t + (k / n - 0.5) / zbt.FPS * 0.8, kind, ct)
        acc = c if acc is None else acc + c
    return acc / n, cam


def art(t):
    sc = zbt.scene(t)
    if sc in ('desk', 'mech'):
        return blurred(t, sc)
    if sc == 'trans_in':
        x = (t - zbt.T_IN0) / (zbt.T_IN1 - zbt.T_IN0)
        a, _ = stapler_frame(t, 'desk')
        b, cam = stapler_frame(t, 'mech')
        m = BAYM < zbt.clamp((x - 0.3) / 0.6)
        a[m] = b[m]
        return a, cam
    x = (t - zbt.T_OUT0) / (zbt.T_OUT1 - zbt.T_OUT0)
    a, cam = stapler_frame(t, 'mech')
    b, _ = stapler_frame(t, 'desk')
    m = BAYM < zbt.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, cam


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def effects(col, t, cam):
    sc = zbt.scene(t)
    kind = 'mech' if sc == 'mech' else 'desk'
    for c in zbt.cycles(kind):
        d = t - c[1]
        if 0 <= d < 0.5:
            ax, ay = anchor(cam, (0, zbt.PAPER_T, ZS), t)
            fx.burst(col, ax, ay, d, int(c[1] * 10), c=(255, 240, 120), n=10, R=60 if kind == 'mech' else 30)
            fx.shock(col, ax, ay, d, c=(255, 255, 255), R=120 if kind == 'mech' else 50)
            if kind == 'mech':
                fx.flash(col, d, 0.1, (255, 255, 255), 0.35)
    if sc == 'mech':
        for t0, t1, txt, wp, off in zbt.LABELS:
            if 0 <= t - t0 < 0.5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(255, 250, 160), n=7, R=26)
        # bükülürken bacak uçlarında kıvılcım
        st = zbt.state(t)
        if st['staple_off'] is not None and st['staple_off'] > 1.4 and st['off'] < zbt.PUSH - 0.01:
            for sg in (-1, 1):
                p = zbt.leg_points(st['staple_off'], sg)[-1]
                ax, ay = anchor(cam, (p[0], p[1], ZS), t)
                if int(t * 20) % 2 == 0:
                    fx.star(col, ax, ay, 3, (255, 255, 160))
        if t >= 27.8:
            fx.speed_lines(col, t, min(1.0, (t - 27.8) / 1.0) * 0.8, n=26, c=(255, 120, 230))
    # kick: renk kayması (kromatik) + hafif parlama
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
    lab = zbt.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = zbt.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(36, 20, 90), outline=(90, 255, 220), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (180, 250, 255))
    # kick göstergesi (küçük ekolayzer)
    for j in range(6):
        h = int(3 + 14 * k * (0.5 + 0.5 * fx.hsh(j, int(t * 15))))
        d.rectangle([272 + j * 7, 48 - h, 276 + j * 7, 48], fill=(255, 60, 200) if j % 2 else (90, 255, 220))
    sc = zbt.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    bounce = 1.0 + 0.06 * k
    for t0, t1, num, txt in zbt.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0) * bounce)
            for s0, s1, s_ in zbt.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if zbt.FOLLOW[0] <= t < zbt.FOLLOW[1]:
        if 'follow' not in M._cache:
            f_ = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f_)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f_
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - zbt.FOLLOW[0])
                       * bounce)
    kind = 'mech' if sc == 'mech' else 'desk'
    if sc == 'mech':
        for t0, t1, txt, wp, off in zbt.LABELS:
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
    # ÇAT! baloncuğu her çakışta
    for c in zbt.cycles(kind):
        dd = t - c[1]
        if 0 <= dd < 0.45:
            key = ('cat', int(c[1] * 10) % 3)
            if key not in M._cache:
                s_ = Image.new('RGBA', (160, 46), (0, 0, 0, 0))
                sd = ImageDraw.Draw(s_)
                M.text(sd, (6, 6), 'ÇAT!', M.F32, [(255, 80, 60), (90, 255, 220), (255, 230, 60)][key[1]],
                       stroke_width=4, stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(int(c[1] * 10), 3) - 0.5) * 120
            M.paste_scaled(im, M._cache[key], W / 2 + jx, 470 - dd * 40, M.pop_scale(dd) * (1 + 0.15 * k))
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
                          '-r', str(zbt.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / zbt.FPS).tobytes())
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
    encode(out, 0, int(zbt.DUR * zbt.FPS))


if __name__ == '__main__':
    main()
