# -*- coding: utf-8 -*-
"""'Saat nasıl çalışır?' — 3B piksel-art video (360x640 çizim, 2x = 720x1280)."""
import importlib.util
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kilit_video'))
import r3d  # noqa: E402
import stl  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 400
BRASS = (232, 182, 82)
BRASS2 = (214, 156, 64)
STEEL = (190, 198, 218)
PLATE = (66, 78, 124)
RUBY = (230, 60, 80)
WOOD = (150, 84, 52)

_ys, _xs = np.mgrid[0:H, 0:W]
BG = np.zeros((H, W, 3), np.float32)
_g = _ys / H
BG[..., 0] = 14 + 10 * _g
BG[..., 1] = 16 + 12 * _g
BG[..., 2] = 42 + 22 * _g
_grid = (((_xs + _ys) % 22) == 0) | (((_xs - _ys) % 22) == 0)
BG[_grid] += np.array([12, 14, 30])


# ------------------------------------------------------------------ dişli meshleri
def profile_spur(n, rp, mod=stl.MOD):
    rt, rr = rp + mod, rp - 1.25 * mod
    s = 2 * math.pi / n
    pts = []
    for i in range(n):
        a = i * s
        for da, r in ((0, rr), (0.12, rr), (0.25, rt), (0.47, rt), (0.6, rr)):
            pts.append((a + da * s, r))
    return pts


def profile_escape(n=30, rt=stl.ESC_R, rr=9.6):
    s = 2 * math.pi / n
    pts = []
    for i in range(n):
        a = i * s
        pts += [(a, rr), (a + 0.62 * s, rt), (a + 0.7 * s, rt), (a + 0.74 * s, rr)]
    return pts


def make_gear(prof, z0, z1, hole=0.0, spokes=0, rim=None, hub=3.0, ring_only=None):
    ang = np.array([p[0] for p in prof] + [prof[0][0] + 2 * math.pi])
    rad = np.array([p[1] for p in prof] + [prof[0][1]])
    ring = [(r * math.cos(a), r * math.sin(a)) for a, r in prof]
    side, cap = r3d.extrude([ring], z0, z1)

    def mask(u, v):
        r = np.hypot(u, v)
        th = np.mod(np.arctan2(v, u), 2 * math.pi)
        m = (r <= np.interp(th, ang, rad)) & (r >= hole)
        if ring_only:
            m &= r >= ring_only
        if spokes and rim:
            sw = 1.3
            k = 2 * math.pi / spokes
            d = np.abs((th + k / 2) % k - k / 2) * r
            win = (r > hub) & (r < rim) & (d > sw)
            m &= ~win
        return m
    return side, cap, mask


def gear_add(sc, g, col, oid, ang, pos):
    side, cap, mask = g
    Mr = r3d.rot_z(math.radians(ang))
    T = (pos[0], pos[1], 0)
    sc.add(side, col, oid, M=Mr, T=T)
    sc.add(cap, col, oid, M=Mr, T=T, uvmask=(mask, (0, 1)))


G_BARREL = make_gear(profile_spur(96, 24), -4.5, -1.5, ring_only=20.6)
G_BARREL_BACK = r3d.cyl_z(0, 0, 21.0, -5.0, -4.5, 40)
G_CPIN = make_gear(profile_spur(8, 2), -4.5, -1.5)
G_CWHEEL = make_gear(profile_spur(64, 16), 0.5, 2.5, hole=0.8, spokes=4, rim=13.2, hub=3)
G_TPIN = make_gear(profile_spur(8, 2), 0.5, 2.5)
G_TWHEEL = make_gear(profile_spur(60, 15), -3.6, -1.6, hole=0.8, spokes=5, rim=12.4, hub=2.6)
G_EPIN = make_gear(profile_spur(8, 2), -3.6, -1.6)
G_ESC = make_gear(profile_escape(), 1.0, 2.6, hole=0.8, spokes=4, rim=8.2, hub=2.2)
G_RATCHET = make_gear(profile_escape(16, 6.0, 4.6), -1.4, 0.2)

ANCHOR_POLY = [[(-8.6, -4.4), (-5.8, -7.8), (-4.0, -5.4), (-1.8, -1.4), (0, -2.4), (1.8, -1.4), (4.0, -5.4),
                (5.8, -7.8), (8.6, -4.4), (3.2, 3.2), (1.0, 4.0), (1.0, 9.0), (-1.0, 9.0), (-1.0, 4.0), (-3.2, 3.2)]]
A_SIDE, A_CAP = r3d.extrude(ANCHOR_POLY, 1.0, 2.6)
A_MASK = r3d.poly_mask(ANCHOR_POLY)
HAND_MIN = [[(-1.3, -4.5), (1.3, -4.5), (0.9, 19.5), (0, 23.0), (-0.9, 19.5)]]
HAND_HOUR = [[(-1.8, -3.5), (1.8, -3.5), (1.4, 11.0), (0, 14.0), (-1.4, 11.0)]]
HAND_SEC = [[(-0.5, -4.0), (0.5, -4.0), (0.35, 10.5), (-0.35, 10.5)]]
HANDS = {}
for _n, _p in (('minute', HAND_MIN), ('hour', HAND_HOUR), ('sec', HAND_SEC)):
    _s, _c = r3d.extrude(_p, 0, 0.6)
    HANDS[_n] = (_s, _c, r3d.poly_mask(_p))


def add_poly(sc, mesh, col, oid, ang, pos, z=0.0, scale=1.0):
    side, cap, mk = mesh
    Mr = r3d.rot_z(math.radians(ang)) @ (np.eye(3) * scale)
    T = (pos[0], pos[1], z)
    sc.add(side, col, oid, M=Mr, T=T)
    sc.add(cap, col, oid, M=Mr, T=T, uvmask=(mk, (0, 1)))


def arbor(sc, pos, z0, z1, oid, r=0.9):
    sc.add(r3d.cyl_z(pos[0], pos[1], r, z0, z1, 10), STEEL, oid)


def spiral_pts(w, rot, m=420):
    """zemberek spirali: w=1 sıkı (merkeze toplanmış)"""
    turns = 7
    k = np.linspace(0, 1, m)
    r0, r1 = 3.2, 20.0
    p = 0.45 + 1.6 * w
    r = r0 + (r1 - r0) * (1 - (1 - k) ** p) if w < 0.5 else r0 + (r1 - r0) * k ** p
    a = math.radians(rot) + k * turns * 2 * math.pi
    return np.stack([stl.BARREL[0] + r * np.cos(a), stl.BARREL[1] + r * np.sin(a), np.full(m, -3.0)], 1)


def draw_dots(col, zb, cam, P, c, size=2):
    sx, sy, dz = cam.proj(P)
    for j in range(len(P)):
        x, y = int(sx[j]), int(sy[j])
        if 0 <= x < W - 1 and 0 <= y < H - 1 and dz[j] > zb[y, x] - 0.6:
            col[y:y + size, x:x + size] = c


# ------------------------------------------------------------------ mekanizma sahnesi
def clock_frame(t, camt=None):
    g = stl.gear_angles(t)
    sc = r3d.Scene()
    sc.add(r3d.box(-36, 44, -76, 36, -17, -15), PLATE, 1)
    for px, py in ((-32, -72), (40, -72), (-32, 32), (40, 32)):
        sc.add(r3d.cyl_z(px, py, 2.2, -15, 6, 12), BRASS2, 2)
    # sarkaç (arkada)
    pa = stl.pend_deg(t)
    Rp = r3d.rot_z(math.radians(pa))
    piv = np.array([stl.PEND_PIV[0], stl.PEND_PIV[1], 0])
    sc.add(r3d.box(-0.7, 0.7, -stl.PEND_L, 2, -10, -9), STEEL, 3, M=Rp, T=piv)
    sc.add(r3d.cyl_z(0, -stl.PEND_L, 8.5, -11.5, -8.0, 28), BRASS, 4, M=Rp, T=piv)
    sc.add(r3d.box(-2.4, 2.4, -1.5, 3.5, -11, -8), STEEL, 3, M=Rp, T=piv)
    # zemberek kutusu
    gear_add(sc, G_BARREL, BRASS, 10, g['barrel'], stl.BARREL)
    sc.add(G_BARREL_BACK, BRASS2, 11, T=(stl.BARREL[0], stl.BARREL[1], 0))
    arbor(sc, stl.BARREL, -15, 3, 12, 2.2)
    gear_add(sc, G_RATCHET, STEEL, 13, g['arbor'], stl.BARREL)
    sc.add(r3d.box(-1.8, 1.8, -1.8, 1.8, 0, 4.5), STEEL, 14, M=r3d.rot_z(math.radians(g['arbor'])),
           T=(stl.BARREL[0], stl.BARREL[1], 0))
    pawl = 8 + 6 * ((-g['arbor']) % 22.5) / 22.5
    sc.add(r3d.box(0, 5.5, -0.8, 0.8, -1.3, 0.1), (150, 160, 190), 15, M=r3d.rot_z(math.radians(-150 - pawl)),
           T=(stl.BARREL[0] + 7.5, stl.BARREL[1] + 5.5, 0))
    # dişli dizisi
    gear_add(sc, G_CPIN, STEEL, 20, g['center'], stl.CENTER)
    gear_add(sc, G_CWHEEL, BRASS, 21, g['center'], stl.CENTER)
    arbor(sc, stl.CENTER, -15, 10, 22)
    gear_add(sc, G_TPIN, STEEL, 23, g['third'], stl.THIRD)
    gear_add(sc, G_TWHEEL, BRASS, 24, g['third'], stl.THIRD)
    arbor(sc, stl.THIRD, -15, 4, 25)
    gear_add(sc, G_EPIN, STEEL, 26, g['escape'], stl.ESCAPE)
    gear_add(sc, G_ESC, (240, 196, 96), 27, g['escape'], stl.ESCAPE)
    arbor(sc, stl.ESCAPE, -15, 10, 28)
    # çapa
    lift = stl.anchor_lift(t)
    aa = pa * 0.55
    A = (stl.ANCHOR[0], stl.ANCHOR[1] + 9 * lift)
    Ra = r3d.rot_z(math.radians(aa))
    sc.add(A_SIDE, STEEL, 30, M=Ra, T=(A[0], A[1], 2.0 * lift))
    sc.add(A_CAP, STEEL, 30, M=Ra, T=(A[0], A[1], 2.0 * lift), uvmask=(A_MASK, (0, 1)))
    for sx_ in (-5.8, 5.8):
        p = Ra @ np.array([sx_, -7.2, 0])
        sc.add(r3d.box(-0.8, 0.8, -0.9, 0.9, 2.6, 3.0), RUBY, 31, M=Ra, T=(A[0] + p[0], A[1] + p[1], 2.0 * lift))
    arbor(sc, A, -15, 4, 32)
    # ibreler
    if t >= 21.6:
        hd = stl.hand_deg(t)
        add_poly(sc, HANDS['hour'], (40, 44, 70), 40, -hd['hour'], stl.CENTER, 6.6)
        add_poly(sc, HANDS['minute'], (40, 44, 70), 41, -hd['minute'], stl.CENTER, 7.6)
        add_poly(sc, HANDS['sec'], (230, 60, 60), 42, -hd['sec'], stl.ESCAPE, 8.6)
        sc.add(r3d.cyl_z(stl.CENTER[0], stl.CENTER[1], 1.6, 6.5, 8.8, 12), BRASS, 43)
    hx, hy, yaw, pitch, s = camt or stl.cam(t)
    sh = stl.shake(t)
    cam = r3d.Camera((hx, hy, 0), yaw, pitch, s, W, H, OY)
    cam.ox += sh[0]
    cam.oy += sh[1]
    col, zb, idb = r3d.render(sc, cam, BG)
    w, _ = stl.wind(t)
    draw_dots(col, zb, cam, spiral_pts(w, g['arbor']), (170, 210, 255), 2)
    return col, cam


# ------------------------------------------------------------------ oda sahnesi
def room_frame(t, camt=None):
    sc = r3d.Scene()
    sc.add(r3d.box(-400, 400, -150, 300, -12, -8), (44, 58, 104), 1)
    for k in range(-12, 13):
        sc.add(r3d.box(k * 24 - 3, k * 24 + 3, -150, 300, -8, -7.9), (52, 68, 118), 2, flat=True)
    sc.add(r3d.box(-400, 400, -160, -150, -200, 60), (120, 80, 58), 3)
    sc.add(r3d.box(-400, 400, -150, -144, -8, -6), M.CREAM, 4)
    # tablo
    sc.add(r3d.box(46, 86, 0, 40, -8, -6), (230, 200, 110), 5)
    sc.add(r3d.box(50, 82, 4, 36, -7, -5.6), (70, 150, 170), 6)
    sc.add(r3d.box(-86, -50, -20, 30, -8, -6), (230, 200, 110), 5)
    sc.add(r3d.box(-82, -54, -16, 26, -7, -5.6), (200, 110, 120), 7)
    # duvar saati
    sc.add(r3d.box(-24, 24, -76, 40, -8, -1), WOOD, 10)
    sc.add(r3d.box(-28, 28, 40, 46, -9, 0), (120, 64, 40), 11)
    sc.add(r3d.box(-26, 26, -82, -76, -9, 0), (120, 64, 40), 11)
    sc.add(r3d.box(-16, 16, -70, -12, -2, -0.8), (30, 34, 56), 12)
    sc.add(r3d.cyl_z(0, 18, 19.5, -1.5, 0.5, 40), BRASS, 13)
    sc.add(r3d.cyl_z(0, 18, 17.5, -1.0, 1.0, 40), (246, 236, 210), 14)
    for k in range(12):
        a = math.radians(90 - k * 30)
        L = 2.6 if k % 3 == 0 else 1.4
        c, s_ = math.cos(a), math.sin(a)
        Mr = r3d.rot_z(a - math.pi / 2)
        sc.add(r3d.box(-0.6, 0.6, 14.5 - L, 14.5, 1.0, 1.3), (40, 44, 70), 15, M=Mr, T=(0, 18, 0), flat=True)
    hd = stl.hand_deg(t)
    add_poly(sc, HANDS['hour'], (40, 44, 70), 16, -hd['hour'], (0, 18), 1.3, 0.85)
    add_poly(sc, HANDS['minute'], (40, 44, 70), 17, -hd['minute'], (0, 18), 2.0, 0.62)
    add_poly(sc, HANDS['sec'], (220, 60, 60), 18, -hd['sec'], (0, 18), 2.7, 1.25)
    sc.add(r3d.cyl_z(0, 18, 1.2, 1.0, 3.4, 10), BRASS, 19)
    pa = stl.pend_deg(t)
    Rp = r3d.rot_z(math.radians(pa * 1.2))
    sc.add(r3d.box(-0.5, 0.5, -50, 0, -0.6, -0.2), BRASS2, 20, M=Rp, T=(0, -12, 0))
    sc.add(r3d.cyl_z(0, -50, 6, -0.7, 0.4, 24), BRASS, 21, M=Rp, T=(0, -12, 0))
    hx, hy, yaw, pitch, s = camt or room_cam(t)
    cam = r3d.Camera((hx, hy, 0), yaw, pitch, s, W, H, OY)
    col, zb, idb = r3d.render(sc, cam, BG)
    # cam yansıması
    return col, cam


def room_cam(t):
    base = (0, -14, -26, 6, 2.55)
    dial = (0, 18, -14, 4, 12.0)
    if t < stl.T_IN1:
        x = 0.12 * tl_sm(t / 2.6) + 0.88 * stl.ramp(t, 2.3, 3.6) ** 2
    elif t < 32.0:
        x = 1 - stl.ramp(t, stl.T_OUT1 - 0.4, 31.9)
    else:
        x = 0.0
    return tuple(base[i] + (dial[i] - base[i]) * x for i in range(5))


def tl_sm(x):
    return stl.sm(x)


# ------------------------------------------------------------------ yazı katmanı
def clock_icon(d, cx, cy, secs):
    d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=M.CREAM, outline=M.OUT, width=2)
    for k in range(12):
        a = math.radians(k * 30)
        d.point((cx + 10 * math.cos(a), cy + 10 * math.sin(a)), fill=M.OUT)
    m = (secs % 3600) / 3600 * 2 * math.pi
    h = (secs % 43200) / 43200 * 2 * math.pi
    d.line([(cx, cy), (cx + 6 * math.sin(h), cy - 6 * math.cos(h))], fill=M.OUT, width=3)
    d.line([(cx, cy), (cx + 10 * math.sin(m), cy - 10 * math.cos(m))], fill=(190, 48, 40), width=2)


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab = stl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = (lab.startswith('x2') or lab.startswith('KONTROL')) and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 120, 60) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    secs = stl.clock_seconds(t)
    clock_icon(d, 180, 20, secs)
    s12 = int(secs) % 43200
    hh = s12 // 3600 or 12
    d.rectangle([270, 10, 352, 30], fill=(36, 40, 72), outline=M.YEL, width=2)
    M.text(d, (278, 16), '%02d:%02d:%02d' % (hh, (s12 // 60) % 60, s12 % 60), M.F8, M.CREAM)
    sc = stl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    for t0, t1, num, txt in stl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0))
            for s0, s1, s_ in stl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    r = M.cached('ribbon', s_)
                    M.paste_scaled(im, r, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if stl.FOLLOW[0] <= t < stl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - stl.FOLLOW[0]))
    if sc == 'clock':
        for t0, t1, txt, wp, off in stl.LABELS:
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


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def nsub(t):
    """hareket bulanıklığı için alt kare sayısı"""
    r = stl.clock_rate(t)
    e = stl.extra_rate(t)
    if r >= 480 or e > 2500:
        return 6
    if r >= 120 or e > 800:
        return 4
    if r >= 60:
        return 3
    return 1


def art(t):
    sc = stl.scene(t)
    if sc == 'room':
        return room_frame(t)
    if sc == 'clock':
        n = nsub(t)
        if n == 1:
            return clock_frame(t)
        acc, ct = None, stl.cam(t)
        for k in range(n):
            c, cam = clock_frame(t + (k / n - 0.5) / stl.FPS, ct)
            acc = c if acc is None else acc + c
        return acc / n, cam
    if sc == 'trans_in':
        x = (t - stl.T_IN0) / (stl.T_IN1 - stl.T_IN0)
        a, _ = room_frame(t)
        b, cam = clock_frame(t)
        m = BAYM < stl.clamp((x - 0.35) / 0.55)
        a[m] = b[m]
        return a, cam
    x = (t - stl.T_OUT0) / (stl.T_OUT1 - stl.T_OUT0)
    a, cam = clock_frame(t)
    b, _ = room_frame(t)
    m = BAYM < stl.clamp((x - 0.3) / 0.55)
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
    n = int(stl.DUR * stl.FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280',
                          '-r', str(stl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / stl.FPS).tobytes())
        if i % 30 == 0:
            print('kare', i, '/', n, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    main()
