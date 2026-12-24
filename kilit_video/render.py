# -*- coding: utf-8 -*-
"""'Kilit nasıl çalışır?' — 3B piksel-art video. Çizim 360x640, 2x büyütme = 720x1280."""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
import render as M  # yazı/HUD yardımcıları (önceki videodan)
import r3d
import tl

W, H = 360, 640
OY = 400  # sahnenin ekrandaki dikey merkezi (üstte HUD + başlık)

HOUSING = (198, 62, 52)
HOUS_CAP = (244, 154, 112)
PLUG = (228, 178, 74)
PLUG_CAP = (252, 216, 134)
HOLE = (40, 42, 80)
KEYPIN = (236, 134, 60)
DRIVER = (196, 204, 222)
GREEN = (96, 224, 128)
REDF = (250, 70, 60)
KEY_OK = (240, 204, 92)
KEY_BAD = (128, 160, 220)
STEEL = (170, 178, 200)
BOLT = (206, 212, 228)

# --- arka plan ---------------------------------------------------------------------
_ys, _xs = np.mgrid[0:H, 0:W]
BG = np.zeros((H, W, 3), np.float32)
_g = _ys / H
BG[..., 0] = 14 + 10 * _g
BG[..., 1] = 16 + 12 * _g
BG[..., 2] = 42 + 22 * _g
_grid = (((_xs + _ys) % 22) == 0) | (((_xs - _ys) % 22) == 0)
BG[_grid] = BG[_grid] + np.array([12, 14, 30])

KEY_RIGHT = tl.key_profile(tl.RIGHT_H)
KEY_WRONG = tl.key_profile(tl.WRONG_H)
KEY_MESH = {}
for _n, _p in (('right', KEY_RIGHT), ('wrong', KEY_WRONG)):
    _s, _c = r3d.extrude(_p, -1.0, 1.0)
    KEY_MESH[_n] = (_s, _c, r3d.poly_mask(_p))

HOUSING_M = r3d.box(0, 40, -11, 30, -11, 11)
RING_M = r3d.cyl_x(0, 0, 12.5, -3.0, 0, 28)
PLUG_M = r3d.cyl_x(0, 0, tl.PLUG_R, tl.PLUG_X0, tl.PLUG_X1, 28)
KEYWAY_M = r3d.box(tl.PLUG_X0 - 0.1, tl.PLUG_X1 - 0.5, -7, 4.5, -1.3, 1.3)


def keyway_hole(u, v):
    return ~((u >= -7) & (u <= 4.5) & (np.abs(v) <= 1.3))


def no_caps(mesh):
    T, N = mesh
    k = np.abs(N[:, 1]) < 0.99
    return T[k], N[k]


def caps_fn(psi):
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))

    def f(x, y):
        hous = ((x >= 0) & (x <= 40) & (y >= -11) & (y <= 30)) | ((x >= -3) & (x < 0) & (y * y <= 12.5 ** 2))
        plug = (x >= tl.PLUG_X0) & (x <= tl.PLUG_X1) & (np.abs(y) <= tl.PLUG_R)
        hous &= ~plug
        ly, lz = c * y, -s * y
        kw = (ly >= -7) & (ly <= 4.5) & (np.abs(lz) <= 1.3)
        pch = np.zeros_like(plug)
        for xi in tl.PIN_X:
            hous &= ~((np.abs(x - xi) <= tl.CH_R) & (y >= 8) & (y <= tl.TOP_Y))
            pch |= ((x - xi) ** 2 + lz ** 2 <= tl.CH_R ** 2) & (ly >= 4.0) & (ly <= 8)
        plug &= ~kw & ~pch
        hatch = ((x + y) % 3.2) < 0.55
        cid = np.zeros(x.shape, np.int32)
        cid[hous] = 101
        cid[plug] = 102
        col = np.zeros(x.shape + (3,), np.float32)
        col[hous] = HOUS_CAP
        col[hous & hatch] = (230, 134, 98)
        col[plug] = PLUG_CAP
        col[plug & hatch] = (240, 198, 112)
        return cid, col
    return f


def lock_scene(t):
    st = tl.state(t)
    psi = st['psi']
    Rp = r3d.rot_x(math.radians(psi))
    sc = r3d.Scene()
    sc.add(HOUSING_M, HOUSING, 1, cut=True)
    sc.add(RING_M, (170, 50, 46), 2, cut=True)
    sc.add(PLUG_M, PLUG, 3, M=Rp, cut=True, uvmask=(keyway_hole, (1, 2)))
    sc.add(KEYWAY_M, HOLE, 4, M=Rp, inner=True)
    tips = tl.pin_tips(st)
    blocked_flash = st['blocked'] and int(t * 10) % 2 == 0
    for i, xi in enumerate(tl.PIN_X):
        sc.add(no_caps(r3d.cyl_y(xi, 0, tl.CH_R, 4.0, 8.0, 12)), HOLE, 10 + i, M=Rp, inner=True)
        sc.add(no_caps(r3d.cyl_y(xi, 0, tl.CH_R, 8.0, tl.TOP_Y, 12)), HOLE, 20 + i, inner=True)
        L = tl.KEY_PIN_L[i]
        col = GREEN if i < st['aligned'] else KEYPIN
        sc.add(r3d.cyl_y(xi, 0, tl.PIN_R, tips[i], tips[i] + L, 12, tip=1.1), col, 30 + i, M=Rp)
        dbot = tips[i] + L if abs(psi) < 6 else 8.0
        dcol = DRIVER
        if dbot < 7.9 and (blocked_flash or (8.4 <= t < 12.2 and int(t * 4) % 2 == 0)):
            dcol = REDF
        if i < st['aligned']:
            dcol = (170, 240, 190)
        sc.add(r3d.cyl_y(xi, 0, tl.PIN_R, dbot, dbot + tl.DRIVER_L, 12), dcol, 40 + i)
    if st['key'] != 'none':
        side, cap, mk = KEY_MESH[st['key']]
        off = tl.key_offset(st['ins'])
        kc = KEY_OK if st['key'] == 'right' else KEY_BAD
        sc.add(side, kc, 50, M=Rp, T=(off, 0, 0))
        sc.add(cap, kc, 50, M=Rp, T=(off, 0, 0), uvmask=(mk, (0, 1)))
    sc.add(r3d.box(40, 43, -2.2, 12, -2.2, 2.2), STEEL, 60, M=Rp)
    sc.add(r3d.cyl_x(0, 0, 3.4, 40, 43.2, 12), STEEL, 60, M=Rp)
    bo = tl.bolt_off(psi)
    sc.add(r3d.box(43.5, 49, -4, 4, -8 + bo, 22 + bo), BOLT, 61)
    sc.add(r3d.box(43.2, 49.3, -5, 5, -24, -9), (70, 78, 110), 62)
    return sc, st, tips


def spring_pts(xi, y0, y1, n=7, m=160):
    k = np.linspace(0, 1, m)
    a = k * n * 2 * math.pi
    return np.stack([xi + 1.25 * np.cos(a), y0 + (y1 - y0) * k, 1.25 * np.sin(a)], 1), np.sin(a)


def draw_dots(col, zb, cam, P, c, size=2, front=None):
    sx, sy, dz = cam.proj(P)
    for j in range(len(P)):
        x, y = int(sx[j]), int(sy[j])
        if 0 <= x < W - 1 and 0 <= y < H - 1 and dz[j] > zb[y, x] - 0.6:
            cc = c if front is None or front[j] > 0 else tuple(int(v * 0.6) for v in c)
            col[y:y + size, x:x + size] = cc


def lock_frame(t, camt=None):
    sc, st, tips = lock_scene(t)
    tx, ty, yaw, pitch, s = camt or tl.cam(t)
    cam = r3d.Camera((tx, ty, 0), yaw, pitch, s, W, H, OY)
    col, zb, idb = r3d.render(sc, cam, BG, cut_z=0.0, caps=caps_fn(st['psi']))
    for i, xi in enumerate(tl.PIN_X):
        dbot = tips[i] + tl.KEY_PIN_L[i] if abs(st['psi']) < 6 else 8.0
        P, fr = spring_pts(xi, dbot + tl.DRIVER_L, tl.TOP_Y)
        draw_dots(col, zb, cam, P, (130, 220, 180), 2, fr)
    # kesme çizgisi
    show = None
    if 8.4 <= t < 12.2:
        show = (255, 80, 70)
    elif 19.2 <= t < 21.6:
        show = (110, 255, 140)
    if show:
        x0, y0, _ = cam.proj((tl.PLUG_X0, 8, 0))
        x1, y1, _ = cam.proj((tl.PLUG_X1, 8, 0))
        n = int(math.hypot(x1 - x0, y1 - y0))
        ph = int(t * 30)
        for j in range(n):
            if ((j + ph) // 5) % 2 == 0:
                x = int(x0 + (x1 - x0) * j / n)
                y = int(y0 + (y1 - y0) * j / n)
                col[y - 1:y + 2, x:x + 1] = show
    return col, cam


# --- kapı sahnesi ---------------------------------------------------------------------
WALL = (46, 60, 108)
DOOR = (200, 58, 48)
DOOR_PIV = np.array([-41.0, 0, -3.5])


def door_frame(t, camt=None):
    ds = tl.door_state(t)
    sc = r3d.Scene()
    sc.add(r3d.box(-400, 400, -105, -95, -300, 60), (120, 80, 58), 1)
    for k in range(-8, 9):
        sc.add(r3d.box(k * 40 - 0.6, k * 40 + 0.6, -95, -94.8, -300, 60), (96, 62, 46), 2, flat=True)
    sc.add(r3d.box(-400, -42, -95, 300, -8, -2), WALL, 3)
    sc.add(r3d.box(42, 400, -95, 300, -8, -2), WALL, 3)
    sc.add(r3d.box(-42, 42, 97, 300, -8, -2), WALL, 3)
    sc.add(r3d.box(-48, -42, -95, 103, -8, 0), M.CREAM, 4)
    sc.add(r3d.box(42, 48, -95, 103, -8, 0), M.CREAM, 4)
    sc.add(r3d.box(-48, 48, 97, 103, -8, 0), M.CREAM, 4)
    sc.add(r3d.box(-60, 60, -95, 120, -90, -88), (255, 226, 150), 5, flat=True)
    # tablo
    sc.add(r3d.box(-110, -70, 20, 60, -2, 0), (230, 200, 110), 6)
    sc.add(r3d.box(-106, -74, 24, 56, -1, 0.3), (70, 150, 170), 7)
    a = math.radians(ds['ang'])
    Rd = r3d.rot_y(a)

    def add_d(mesh, col, oid, Mk=None, Tk=None, **kw):
        Mm = Rd @ (Mk if Mk is not None else np.eye(3))
        Tt = (Rd @ ((np.asarray(Tk, float) if Tk is not None else np.zeros(3)) - DOOR_PIV)) + DOOR_PIV
        sc.add(mesh, col, oid, M=Mm, T=Tt, **kw)
    add_d(r3d.box(-41, 41, -95, 96, -5, -2), DOOR, 10)
    add_d(r3d.box(-32, 32, 12, 86, -2, -1.2), (176, 48, 42), 11)
    add_d(r3d.box(-32, 32, -84, 2, -2, -1.2), (176, 48, 42), 11)
    add_d(r3d.cyl_z(28, -14, 4.2, -2, -0.4, 20), (230, 186, 80), 12)
    add_d(r3d.box(27.5, 28.5, -16.6, -12.4, -0.45, -0.35), (30, 30, 50), 13, flat=True)
    add_d(r3d.cyl_z(28, 4, 3.4, -2, -0.8, 20), (200, 206, 222), 14)
    add_d(r3d.box(27, 29, 3, 5, -0.8, 1.6), (200, 206, 222), 14)
    add_d(r3d.box(13, 29, 2.6, 5.4, 1.0, 2.6), (200, 206, 222), 14)
    # anahtar
    side, cap, mk = KEY_MESH['right']
    A = 0.28 * np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)
    Mk = r3d.rot_z(-ds['turn'] * math.pi / 2) @ A
    Tk = (28, -14, -0.4 + (1 - ds['ins']) * 16)
    add_d(side, KEY_OK, 15, Mk, Tk)
    add_d(cap, KEY_OK, 15, Mk, Tk, uvmask=(mk, (0, 1)))
    if camt is None:
        camt = door_cam(t)
    tx, ty, yaw, pitch, s = camt
    cam = r3d.Camera((tx, ty, 0), yaw, pitch, s, W, H, OY)
    col, zb, idb = r3d.render(sc, cam, BG)
    return col, cam


def door_cam(t):
    base = (6, 0, -34, 10, 1.65)
    lockc = (28, -14, -18, 6, 14.0)
    if t < tl.T_IN1:
        x = tl.sm((t - 0.0) / 2.6) * 0.15 + 0.85 * tl.ramp(t, 2.3, 3.6) ** 2
    elif t < 32.0:
        x = 1 - tl.ramp(t, tl.T_OUT1 - 0.4, 31.9)
    else:
        x = 0.0
    return tuple(base[i] + (lockc[i] - base[i]) * x for i in range(5))


# --- yazı katmanı ---------------------------------------------------------------------
def draw_lock_icon(d, cx, cy, opened):
    col = (110, 230, 140) if opened else (250, 90, 70)
    sh = -6 if opened else 0
    d.rectangle([cx - 9, cy - 16 + sh, cx + 9, cy - 3 + sh], outline=M.OUT, width=6)
    d.rectangle([cx - 9, cy - 16 + sh, cx + 9, cy - 3 + sh], outline=M.CREAM, width=2)
    d.rectangle([cx - 8, cy - 14 + sh, cx + 8, cy - 2 + sh], fill=(0, 0, 0, 0))
    if opened:
        d.rectangle([cx + 2, cy - 8, cx + 11, cy - 1], fill=(0, 0, 0, 0))
    d.rectangle([cx - 13, cy - 4, cx + 13, cy + 14], fill=col, outline=M.OUT, width=2)
    d.rectangle([cx - 2, cy + 1, cx + 1, cy + 8], fill=M.OUT)


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab, al, opened = tl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 120, 60) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    lk = Image.new('RGBA', (40, 40), (0, 0, 0, 0))
    draw_lock_icon(ImageDraw.Draw(lk), 20, 22, opened)
    im.alpha_composite(lk, (160, 2))
    d.rectangle([262, 10, 352, 30], fill=(36, 40, 72), outline=M.YEL, width=2)
    M.text(d, (268, 16), 'PİM', M.F8, M.YEL)
    M.text(d, (304, 16), '%d/5' % al, M.F8, (130, 240, 150) if al == 5 else M.CREAM)
    sc = tl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    for t0, t1, num, txt in tl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0))
            for s0, s1, s_ in tl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    r = M.cached('ribbon', s_)
                    M.paste_scaled(im, r, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if tl.FOLLOW[0] <= t < tl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - tl.FOLLOW[0]))
    if sc == 'lock':
        for t0, t1, txt, wp, off in tl.LABELS:
            if t0 <= t < t1:
                p = wp(t) if callable(wp) else wp
                ax, ay, _ = cam.proj(p)
                lb = M.cached('label', txt)
                bx = max(lb.width / 2 + 4, min(W - lb.width / 2 - 4, ax + off[0]))
                by = max(150, min(H - 20, ay + off[1]))
                k = min(1.0, (t - t0) / 0.2)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=M.OUT, width=4)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=(250, 246, 232), width=2)
                if k >= 1:
                    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=M.OUT)
                M.paste_scaled(im, lb, bx, by, M.pop_scale(t - t0))
    return im


# ---------------------------------------------------------------------------------------
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def art(t):
    sc = tl.scene(t)
    if sc == 'door':
        return door_frame(t)
    if sc == 'lock':
        n = 1
        if t >= tl.CYC_T0:
            i, p, d = tl.cycle_at(t)
            n = 1 if d >= 0.4 else (3 if d >= 0.2 else 5)
        if n == 1:
            return lock_frame(t)
        acc = None
        ct = tl.cam(t)
        for k in range(n):
            c, cam = lock_frame(t + (k / n - 0.5) / tl.FPS, ct)
            acc = c if acc is None else acc + c
        return acc / n, cam
    if sc == 'trans_in':
        x = (t - tl.T_IN0) / (tl.T_IN1 - tl.T_IN0)
        a, _ = door_frame(t)
        b, cam = lock_frame(t)
        m = BAYM < tl.clamp((x - 0.35) / 0.55)
        a[m] = b[m]
        return a, cam
    x = (t - tl.T_OUT0) / (tl.T_OUT1 - tl.T_OUT0)
    a, cam = lock_frame(t)
    b, _ = door_frame(t)
    m = BAYM < tl.clamp((x - 0.3) / 0.55)
    a[m] = b[m]
    return a, cam


def frame(t):
    col, cam = art(t)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert('RGBA')
    img.alpha_composite(text_layer(t, cam))
    return img.convert('RGB').resize((720, 1280), Image.NEAREST)


def main():
    out = sys.argv[1]
    if len(sys.argv) > 2:
        for s in sys.argv[2:]:
            frame(float(s)).save(out.replace('.png', '_%s.png' % s))
        return
    a, b = 0, int(tl.DUR * tl.FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280',
                          '-r', str(tl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(i / tl.FPS).tobytes())
        if i % 30 == 0:
            print('kare', i, '/', b, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    main()
