# -*- coding: utf-8 -*-
"""'Fermuar nasıl çalışır?' — canlı renkli 3B piksel-art video (360x640 çizim, 2x = 720x1280)."""
import importlib.util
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
import ztl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 360

# ---- canlı palet
TAPE_L = (255, 70, 140)
TAPE_R = (255, 70, 140)
TOOTH_L = (255, 206, 60)
TOOTH_R = (60, 236, 255)
SLIDER = (214, 222, 255)
SLIDER2 = (150, 160, 220)
TAB = (255, 60, 200)
JACKET = (255, 120, 40)
JACKET2 = (230, 80, 30)
SHIRT = (250, 250, 255)
SHIRT2 = (90, 140, 255)

_ys, _xs = np.mgrid[0:H, 0:W]

# ------------------------------------------------------------------ meshler
T_SIDE, T_CAP = r3d.extrude([ztl.TOOTH], -0.8, 0.8)
T_MASK = r3d.poly_mask([ztl.TOOTH])
_TR = [(-x, y) for x, y in reversed(ztl.TOOTH)]
TR_SIDE, TR_CAP = r3d.extrude([_TR], -0.8, 0.8)
TR_MASK = r3d.poly_mask([_TR])
# kafadaki çukur (göz) — küçük koyu nokta
DIMPLE = r3d.box(0.45, 0.8, -0.18, 0.18, 0.78, 0.84)
DIMPLE_R = r3d.box(-0.8, -0.45, -0.18, 0.18, 0.78, 0.84)


def tooth_add(sc, left, x, y, ang, col, oid, z=0.0):
    Mr = r3d.rot_z(ang)
    T = (x, y, z)
    if left:
        sc.add(T_SIDE, col, oid, M=Mr, T=T)
        sc.add(T_CAP, col, oid, M=Mr, T=T, uvmask=(T_MASK, (0, 1)))
        sc.add(DIMPLE, tuple(int(c * 0.55) for c in col), oid + 1, M=Mr, T=T, flat=True)
    else:
        sc.add(TR_SIDE, col, oid, M=Mr, T=T)
        sc.add(TR_CAP, col, oid, M=Mr, T=T, uvmask=(TR_MASK, (0, 1)))
        sc.add(DIMPLE_R, tuple(int(c * 0.55) for c in col), oid + 1, M=Mr, T=T, flat=True)


def tape_x(side, y, s, t):
    """bant iç kenarının x konumu (diş tabanı)"""
    pl = ztl.pull(t) * 0.5 if y < s + ztl.SL_BOT else 0.0
    off = ztl.sep(y - s) + pl
    return (-ztl.BASE_X - off) if side < 0 else (ztl.BASE_X + off)


def zipper_items(sc, t, s, kind, ylo=-1e9, yhi=1e9):
    pl = ztl.pull(t)
    jit = 0.12 * pl * math.sin(t * 60)
    for side in (-1, 1):
        # bant: dişlerin yanında şerit (parça parça)
        ys = np.arange(ztl.Y0 - 1, ztl.Y1 + 1.01, ztl.P)
        for y in ys:
            if y + ztl.P < ylo or y > yhi:
                continue
            xa = tape_x(side, y, s, t)
            xb = tape_x(side, y + ztl.P, s, t)
            # eğik dörtgen -> bant parçası (iki üçgen), kalın kutu yerine düz
            x0a, x1a = (xa - ztl.TAPE_W, xa + 0.4) if side < 0 else (xa - 0.4, xa + ztl.TAPE_W)
            x0b, x1b = (xb - ztl.TAPE_W, xb + 0.4) if side < 0 else (xb - 0.4, xb + ztl.TAPE_W)
            z = -0.35
            tris = np.array([[(x0a, y, z), (x1a, y, z), (x1b, y + ztl.P, z)],
                             [(x0a, y, z), (x1b, y + ztl.P, z), (x0b, y + ztl.P, z)]])
            nrm = np.array([(0, 0, 1.0), (0, 0, 1.0)])
            col = TAPE_L if side < 0 else TAPE_R
            if kind == 'mech' and int((y - ztl.Y0) / ztl.P) % 2:
                col = tuple(int(c * 0.9) for c in col)
            sc.add((tris, nrm), col, 5 if side < 0 else 6)
            # alt yüz (koyu kenar görünsün)
            sc.add((tris + np.array([0, 0, -0.5]), -nrm), (120, 30, 70), 7, inner=True)
        # dişler
        for k in range(ztl.NT):
            y = ztl.left_y(k) if side < 0 else ztl.right_y(k)
            if y < ylo or y > yhi:
                continue
            d = y - s
            off = ztl.sep(d)
            ang = math.atan(ztl.sep_slope(d) * 0.6) * (1 if side < 0 else -1)
            if d < ztl.SL_BOT:
                off += pl * 0.12 + jit * side
            x = -off if side < 0 else off
            tooth_add(sc, side < 0, x, y, ang, TOOTH_L if side < 0 else TOOTH_R, 20 if side < 0 else 30)
    # alt durdurucu
    sc.add(r3d.box(-3.4, 3.4, ztl.Y0 - 3.4, ztl.Y0 - 1.2, -1.0, 1.0), SLIDER2, 40)


def slider_items(sc, t, s, kind):
    lift = ztl.top_plate_lift(t) if kind == 'mech' else 0.0
    b, tp = s + ztl.SL_BOT, s + ztl.SL_TOP
    # alt plaka (yamuk): altta dar, üstte geniş
    plate = [[(-3.6, b), (3.6, b), (5.6, tp), (-5.6, tp)]]
    side, cap = r3d.extrude(plate, -1.5, -0.9)
    sc.add(side, SLIDER2, 50)
    sc.add(cap, SLIDER2, 50, uvmask=(r3d.poly_mask(plate), (0, 1)))
    # kama (elmas) — Y kanalının ortası
    wedge = [[(0, s + 0.6), (1.15, s + 2.6), (1.0, tp), (-1.0, tp), (-1.15, s + 2.6)]]
    side, cap = r3d.extrude(wedge, -0.9, 0.9)
    sc.add(side, (255, 90, 200), 51)
    sc.add(cap, (255, 90, 200), 51, uvmask=(r3d.poly_mask(wedge), (0, 1)))
    # yan duvarlar
    for sg in (-1, 1):
        wall = [[(sg * 3.6, b), (sg * 4.2, b), (sg * 6.2, tp), (sg * 5.6, tp)]]
        if sg < 0:
            wall = [list(reversed(wall[0]))]
        side, cap = r3d.extrude(wall, -0.9, 0.9)
        sc.add(side, SLIDER, 52)
        sc.add(cap, SLIDER, 52, uvmask=(r3d.poly_mask(wall), (0, 1)))
    # üst plaka + kulak (kaldırılabilir)
    zl = 1.0 + 9.0 * lift
    if lift < 0.98:
        side, cap = r3d.extrude(plate, 0.9 + 9.0 * lift, 1.6 + 9.0 * lift)
        sc.add(side, SLIDER, 53)
        sc.add(cap, SLIDER, 53, uvmask=(r3d.poly_mask(plate), (0, 1)))
        sc.add(r3d.box(-1.0, 1.0, s - 1.5, s + 2.5, zl + 0.6, zl + 1.6), SLIDER2, 54)
        # çekme kulağı: aşağı sarkar, hareketle sallanır
        sw = 0.3 * math.tanh(ztl.slider_speed(t) / 40.0)
        Mt = r3d.rot_x(-0.9 + sw)
        tab = [[(-1.7, 0), (1.7, 0), (2.3, -9.5), (0, -11.0), (-2.3, -9.5)]]
        tside, tcap = r3d.extrude(tab, -0.35, 0.35)
        T = (0, s - 0.5, zl + 1.4)
        sc.add(tside, TAB, 55, M=Mt, T=T)
        sc.add(tcap, TAB, 55, M=Mt, T=T, uvmask=(r3d.poly_mask(tab), (0, 1)))
        sc.add(r3d.box(-0.7, 0.7, -8.6, -6.6, 0.36, 0.42), (255, 255, 255), 56, M=Mt, T=T, flat=True)


def jacket_items(sc, t, s):
    """ceket panelleri: iç kenar fermuar bandını takip eder"""
    for side in (-1, 1):
        ys = np.arange(ztl.Y0 - 6, ztl.Y1 + 8.01, 4.0)
        edge = []
        for y in ys:
            yy = min(max(y, ztl.Y0), ztl.Y1)
            x = tape_x(side, yy, s, t) + side * (ztl.TAPE_W - 0.6)
            edge.append((x, y))
        outer = side * 70
        ring = [(outer, ys[0])] + edge + [(outer, ys[-1])]
        side_m, cap = r3d.extrude([ring], -1.2, -0.4)
        sc.add(side_m, JACKET2, 60 + side)
        sc.add(cap, JACKET, 60 + side, uvmask=(r3d.poly_mask([ring]), (0, 1)))
        # cep + dikiş
        sc.add(r3d.box(side * 22 - 9, side * 22 + 9, -40, -26, -0.4, -0.1), JACKET2, 63 + side)
        sc.add(r3d.box(side * 22 - 9, side * 22 + 9, -27, -26, -0.1, 0.1), (255, 230, 120), 66 + side, flat=True)
        for k in range(6):
            sc.add(r3d.box(side * 66, side * 66 + side * 0.01 + 0.6 * side, ztl.Y0 + 8 + k * 20, ztl.Y0 + 13 + k * 20,
                           -0.4, -0.3), (255, 220, 140), 68, flat=True)
    # içindeki tişört (V açılınca görünür)
    sc.add(r3d.box(-60, 60, ztl.Y0 - 6, ztl.Y1 + 8, -4.0, -3.4), SHIRT, 70)
    for k in range(12):
        y = ztl.Y0 - 4 + k * 11
        sc.add(r3d.box(-60, 60, y, y + 4, -3.4, -3.3), SHIRT2, 71, flat=True)
    # yaka
    sc.add(r3d.box(-30, -6, ztl.Y1 + 2, ztl.Y1 + 10, -1.4, 0.0), JACKET2, 72)
    sc.add(r3d.box(6, 30, ztl.Y1 + 2, ztl.Y1 + 10, -1.4, 0.0), JACKET2, 72)


def scene_for(t, kind, camt=None):
    s = ztl.slider_at(t, kind)
    sc = r3d.Scene()
    if kind == 'mech':
        x, y, yaw, pitch, sc_ = camt or ztl.cam(t)
        span = 330.0 / sc_ + 8
        zipper_items(sc, t, s, kind, y - span, y + span)
    else:
        zipper_items(sc, t, s, kind)
        jacket_items(sc, t, s)
    slider_items(sc, t, s, kind)
    return sc


# ------------------------------------------------------------------ arka planlar
MECH_BG = np.zeros((H, W, 3), np.float32)
_g = (_ys / H)[..., None]
MECH_BG[:] = np.array([24, 14, 84]) * (1 - _g) + np.array([140, 26, 120]) * _g


def mech_bg(t):
    bg = MECH_BG.copy()
    gs = 24
    off = (t * 6) % gs
    m = (((_xs).astype(int) % gs) == 0) | (((_ys + off).astype(int) % gs) == 0)
    bg[m] = bg[m] * 0.6 + np.array([90, 230, 255]) * 0.4
    fx.twinkles(bg, t, n=30, c=(255, 240, 255))
    return bg


JBG = np.zeros((H, W, 3), np.float32)
JBG[:] = np.array([60, 200, 255]) * (1 - _g) + np.array([255, 150, 220]) * _g


def jacket_bg(t):
    bg = JBG.copy()
    # duvardaki büyük daireler / desen
    for k in range(7):
        cx = fx.hsh(k, 1) * W
        cy = fx.hsh(k, 2) * H
        r = 20 + 30 * fx.hsh(k, 3)
        d = np.hypot(_xs - cx, _ys - cy + 8 * math.sin(t * 1.3 + k))
        m = d < r
        bg[m] = bg[m] * 0.82 + np.array([255, 255, 255]) * 0.18
    # askı çubuğu
    bg[70:76] = (90, 60, 140)
    bg[64:70, 175:185] = (230, 230, 255)
    fx.twinkles(bg, t, n=18, c=(255, 255, 255))
    return bg


# ------------------------------------------------------------------ kare
def zip_frame(t, kind, camt=None):
    if kind == 'mech':
        x, y, yaw, pitch, s = camt or ztl.cam(t)
        bg = mech_bg(t)
    else:
        x, y, yaw, pitch, s = 0.0, 0.0, -18, 14, 2.6
        if camt and len(camt) == 5 and t >= ztl.T_IN0 and t < ztl.T_OUT1:
            pass
        bg = jacket_bg(t)
    cam = r3d.Camera((x, y, 0), yaw, pitch, s, W, H, OY)
    sh = ztl.shake(t)
    cam.ox += sh[0]
    cam.oy += sh[1]
    col, zb, idb = r3d.render(scene_for(t, kind, camt), cam, bg)
    return col, cam


def nsub(t):
    v = abs(ztl.slider_speed(t))
    sc = ztl.scene(t)
    if sc == 'mech':
        x, y, yaw, pitch, s = ztl.cam(t)
        pix = v * s / ztl.FPS
    else:
        pix = v * 2.6 / ztl.FPS
    if pix > 30:
        return 5
    if pix > 10:
        return 3
    return 1


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def blurred(t, kind):
    n = nsub(t)
    ct = ztl.cam(t) if kind == 'mech' else None
    if n == 1:
        return zip_frame(t, kind, ct)
    acc = None
    for k in range(n):
        c, cam = zip_frame(t + (k / n - 0.5) / ztl.FPS * 0.8, kind, ct)
        acc = c if acc is None else acc + c
    return acc / n, cam


def art(t):
    sc = ztl.scene(t)
    if sc in ('jacket', 'mech'):
        return blurred(t, sc)
    if sc == 'trans_in':
        x = (t - ztl.T_IN0) / (ztl.T_IN1 - ztl.T_IN0)
        a, _ = zip_frame(t, 'jacket')
        b, cam = zip_frame(t, 'mech')
        m = BAYM < ztl.clamp((x - 0.3) / 0.6)
        a[m] = b[m]
        return a, cam
    x = (t - ztl.T_OUT0) / (ztl.T_OUT1 - ztl.T_OUT0)
    a, cam = zip_frame(t, 'mech')
    b, _ = zip_frame(t, 'jacket')
    m = BAYM < ztl.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, cam


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def arrow(col, x0, y0, x1, y1, c, w=3):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n):
        f = i / max(1, n - 1)
        x, y = int(x0 + (x1 - x0) * f), int(y0 + (y1 - y0) * f)
        if 0 <= x < W - w and 0 <= y < H - w:
            col[y - w // 2:y + w // 2 + 1, x - w // 2:x + w // 2 + 1] = c
    ang = math.atan2(y1 - y0, x1 - x0)
    for da in (-2.5, 2.5):
        for i in range(10):
            x = int(x1 + i * math.cos(ang + da))
            y = int(y1 + i * math.sin(ang + da))
            if 1 <= x < W - 2 and 1 <= y < H - 2:
                col[y - 1:y + 2, x - 1:x + 2] = c


def effects(col, t, cam):
    sc = ztl.scene(t)
    if sc == 'jacket':
        s = ztl.jacket_slider(t)
        v = abs(ztl.slider_speed(t))
        if v > 5:
            ax, ay = anchor(cam, (0, s, 2), t)
            for j in range(10):
                fx.star(col, ax + (fx.hsh(j, int(t * 30)) - 0.5) * 40, ay + (fx.hsh(j, 7, int(t * 30)) - 0.5) * 30, 1,
                        (255, 255, 200))
        for tt0 in (1.75, 32.9):
            if 0 <= t - tt0 < 0.5:
                ax, ay = anchor(cam, (0, s, 2), t)
                fx.burst(col, ax, ay, t - tt0, 17, c=(255, 250, 160), n=10, R=50)
                fx.shock(col, ax, ay, t - tt0, c=(255, 255, 255), R=70)
        return
    if sc != 'mech':
        return
    for t0, t1, txt, wp, off in ztl.LABELS:
        if 0 <= t - t0 < 0.5:
            ax, ay = anchor(cam, wp, t)
            fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(255, 250, 160), n=7, R=26)
    # kilitlenen her diş: küçük kıvılcım (ağır çekimde)
    if 8.0 <= t < 18.0:
        s = ztl.slider(t)
        y_lock = s + ztl.SL_BOT
        k = int((y_lock - ztl.Y0) / (ztl.P / 2))
        yk = ztl.Y0 + k * ztl.P / 2
        ds = ztl.slider_speed(t)
        if ds > 0.1:
            age = (y_lock - yk) / ds
            ax, ay = anchor(cam, (0, yk, 0.9), t)
            fx.burst(col, ax, ay, age, k, c=(120, 255, 200) if k % 2 else (255, 230, 90), n=6, R=18)
            fx.shock(col, ax, ay, age, c=(255, 255, 255), R=26, dur=0.35)
    # açılırken kamanın ayırdığı diş
    if 18.3 <= t < 22.8:
        s = ztl.slider(t)
        ax, ay = anchor(cam, (0, s + 0.6, 1.0), t)
        if int(t * 4) % 2 == 0:
            fx.star(col, ax, ay - 4, 3, (255, 120, 220))
    # kuvvet okları
    p = ztl.pull(t)
    if p > 0.05:
        ax, ay = anchor(cam, (0, -4, 0), t)
        L = 60 * p
        fx.flash(col, t - 24.1, 0.12, (255, 255, 255), 0.35)
        arrow(col, ax - 50, ay, ax - 50 - L, ay, (255, 240, 60))
        arrow(col, ax + 50, ay, ax + 50 + L, ay, (255, 240, 60))
    for k in (1, 2, 4):
        a = ztl.ACC[k][0]
        if 0 <= t - a < 0.5:
            fx.shock(col, W / 2, 340, t - a, c=(255, 120, 220), R=170, dur=0.5)
    if t >= 28.8:
        fx.speed_lines(col, t, min(1.0, (t - 28.8) / 1.0) * 0.8, n=26)


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab = ztl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ztl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(36, 20, 90), outline=(60, 236, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (180, 250, 255))
    # kapanma çubuğu
    f = ztl.closed_count(t) / ztl.NT
    d.rectangle([352 - 80, 34, 352, 40], fill=(36, 20, 90), outline=M.OUT)
    if f > 0:
        d.rectangle([353 - 80, 35, 353 - 80 + int(78 * f), 39], fill=(255, 206, 60))
    sc = ztl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    for t0, t1, num, txt in ztl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0))
            for s0, s1, s_ in ztl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if ztl.FOLLOW[0] <= t < ztl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f_ = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f_)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f_
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - ztl.FOLLOW[0]))
    if sc == 'mech':
        for t0, t1, txt, wp, off in ztl.LABELS:
            if t0 <= t < t1:
                ax, ay = anchor(cam, wp, t)
                lb = M.cached('label', txt)
                bx = max(lb.width / 2 + 4, min(W - lb.width / 2 - 4, ax + off[0]))
                by = max(150, min(H - 20, ay + off[1]))
                k = min(1.0, (t - t0) / 0.2)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=M.OUT, width=4)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=(250, 246, 232), width=2)
                if k >= 1:
                    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=M.OUT)
                M.paste_scaled(im, lb, bx, by, M.pop_scale(t - t0))
        # çekme testinde "KİLİTLİ!" baloncuğu
        for t0 in (24.1, 25.1):
            dd = t - t0
            if 0 <= dd < 0.8:
                key = 'kilitli'
                if key not in M._cache:
                    s_ = Image.new('RGBA', (200, 30), (0, 0, 0, 0))
                    sd = ImageDraw.Draw(s_)
                    M.text(sd, (6, 6), 'KİLİTLİ!', M.F16, (110, 255, 140), stroke_width=3, stroke_fill=M.OUT)
                    M._cache[key] = s_
                M.paste_scaled(im, M._cache[key], W / 2 + 40 * (1 if t0 > 25 else -1), 470 - dd * 30, M.pop_scale(dd))
        # açılırken "ÇIT" baloncukları
        if 18.4 <= t < 22.8 or 8.4 <= t < 17.8:
            s = ztl.slider(t)
            ax, ay = anchor(cam, (0, s + ztl.SL_BOT, 1.0), t)
            k = int(t / 0.45)
            age = t - k * 0.45
            if age < 0.4:
                key = ('cit', k % 3)
                if key not in M._cache:
                    s_ = Image.new('RGBA', (70, 24), (0, 0, 0, 0))
                    sd = ImageDraw.Draw(s_)
                    M.text(sd, (4, 4), 'ÇIT', M.F16, [(255, 240, 80), (110, 255, 140), (255, 120, 220)][k % 3],
                           stroke_width=2, stroke_fill=M.OUT)
                    M._cache[key] = s_
                M.paste_scaled(im, M._cache[key], ax + 90 + (fx.hsh(k, 1) - 0.5) * 60, ay + 30 - age * 40,
                               M.pop_scale(age))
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
                          '-r', str(ztl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / ztl.FPS).tobytes())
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
    encode(out, 0, int(ztl.DUR * ztl.FPS))


if __name__ == '__main__':
    main()
