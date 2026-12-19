# -*- coding: utf-8 -*-
"""'Bisiklet nasıl çalışır?' — canlı renkli 3B piksel-art video (360x640 çizim, 2x = 720x1280)."""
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
import r3d  # noqa: E402
import btl  # noqa: E402
import fx  # noqa: E402

_spec = importlib.util.spec_from_file_location('mrender', os.path.join(HERE, '..', 'motor_video', 'render.py'))
sys.path.insert(0, os.path.join(HERE, '..', 'motor_video'))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

W, H = 360, 640
OY = 380

# ---- canlı palet
FRAME = (255, 46, 118)
FRAME2 = (255, 120, 60)
RIM = (40, 232, 255)
TIRE = (44, 38, 70)
SPOKE = (220, 226, 255)
GOLD = (255, 204, 54)
SILVER = (206, 216, 244)
CHAIN_A = (176, 186, 226)
CHAIN_B = (110, 120, 172)
PEDAL = (255, 236, 60)
ARM = (196, 160, 255)
SEAT = (90, 40, 140)
BAR = (40, 232, 255)
PAWL = (255, 140, 30)
RATCH = (110, 255, 130)
FHUB = (170, 90, 255)
HUB = (230, 236, 255)

_ys, _xs = np.mgrid[0:H, 0:W]


# ------------------------------------------------------------------ yardımcı meshler
def tube(p0, p1, r, n=8):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = float(np.linalg.norm(d))
    T, N = r3d.cyl_z(0, 0, r, 0, L, n)
    z = d / L
    k = np.cross([0, 0, 1.0], z)
    s = np.linalg.norm(k)
    c = z[2]
    if s < 1e-9:
        R = np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    else:
        k = k / s
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s * K + (1 - c) * K @ K
    return T @ R.T + p0, N @ R.T


def disc_mesh(r, z0, z1, n=40, mask=None):
    ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    side, cap = r3d.extrude([ring], z0, z1)
    return side, cap, mask


def add_m(sc, g, col, oid, ang=0.0, pos=(0, 0), z=0.0):
    side, cap, mask = g
    Mr = r3d.rot_z(math.radians(ang))
    T = (pos[0], pos[1], z)
    if side is not None:
        sc.add(side, col, oid, M=Mr, T=T)
    sc.add(cap, col, oid, M=Mr, T=T, uvmask=(mask, (0, 1)) if mask is not None else None)


def spur(n, rp, z0, z1, mod=0.55, hole=0.0, spokes=0, rim=None, hub=2.0):
    rt, rr = rp + mod, rp - 1.2 * mod
    s = 2 * math.pi / n
    prof = []
    for i in range(n):
        a = i * s
        for da, r in ((0, rr), (0.15, rr), (0.3, rt), (0.5, rt), (0.65, rr)):
            prof.append((a + da * s, r))
    ang = np.array([p[0] for p in prof] + [prof[0][0] + 2 * math.pi])
    rad = np.array([p[1] for p in prof] + [prof[0][1]])
    ring = [(r * math.cos(a), r * math.sin(a)) for a, r in prof]
    side, cap = r3d.extrude([ring], z0, z1)

    def mask(u, v):
        r = np.hypot(u, v)
        th = np.mod(np.arctan2(v, u), 2 * math.pi)
        m = (r <= np.interp(th, ang, rad)) & (r >= hole)
        if spokes and rim:
            k = 2 * math.pi / spokes
            d = np.abs((th + k / 2) % k - k / 2) * r
            m &= ~((r > hub) & (r < rim) & (d > 1.4))
        return m
    return side, cap, mask


# ------------------------------------------------------------------ parçalar
RR = btl.RING_R
G_RING = spur(btl.RING_T, RR, 3.6, 4.4, mod=0.7, hole=1.2, spokes=5, rim=RR - 2.4, hub=3.0)
G_COGS = {n: spur(n, btl.sprocket_r(n), -0.25, 0.25, mod=0.5, hole=2.1) for n, _ in btl.COGS}


def _tire_mask(u, v):
    r = np.hypot(u, v)
    return (r >= 31.6) & (r <= btl.WHEEL_R)


def _rim_mask(u, v):
    r = np.hypot(u, v)
    return (r >= 29.6) & (r < 31.8)


G_TIRE = disc_mesh(btl.WHEEL_R, -1.6, 1.6, 56, _tire_mask)
G_RIM = disc_mesh(31.8, -1.0, 1.9, 56, _rim_mask)
_RIM_M = r3d.cyl_z(0, 0, 0.1, 0, 0.1, 4)


def _ratch_mask(u, v):
    r = np.hypot(u, v)
    th = np.mod(np.arctan2(v, u), 2 * math.pi)
    k = (th / (2 * math.pi) * 36) % 1.0
    rin = 2.7 + 0.55 * k          # testere dişleri (içe bakan)
    return (r >= rin) & (r <= 3.9)


G_RATCH = disc_mesh(3.9, -0.1, 1.3, 32, _ratch_mask)
G_SHELL = r3d.cyl_z(0, 0, 4.4, -4.0, -0.15, 20)
G_FLANGE = r3d.cyl_z(0, 0, 6.2, -4.6, -3.6, 24)
G_FLANGE2 = r3d.cyl_z(0, 0, 6.2, -0.9, -0.15, 24)
G_FHUB = r3d.cyl_z(0, 0, 1.95, -0.2, 5.6, 14)
G_AXLE = r3d.cyl_z(0, 0, 0.8, -7, 7, 8)

# --- iskelet (statik)
SEAT_TOP = (-13.0, 50.0)
HEAD_TOP = (50.0, 50.0)
HEAD_BOT = (55.0, 36.0)


def build_static():
    sc = r3d.Scene()
    bb = (0, 0, 0)
    st = (SEAT_TOP[0], SEAT_TOP[1], 0)
    ht = (HEAD_TOP[0], HEAD_TOP[1], 0)
    hb = (HEAD_BOT[0], HEAD_BOT[1], 0)
    sc.add(tube(bb, st, 1.7), FRAME, 100)
    sc.add(tube(st, ht, 1.6), FRAME, 100)
    sc.add(tube(bb, hb, 2.0), FRAME, 100)
    sc.add(tube((49.0, 53.0, 0), (56.2, 33.0, 0), 2.2), FRAME2, 101)
    for zz in (-3.2, 3.2):
        sc.add(tube((0, 0, zz * 0.5), (btl.REAR[0], btl.REAR[1], zz), 1.0, 6), FRAME, 102)
        sc.add(tube((SEAT_TOP[0] + 1.2, SEAT_TOP[1] - 5, zz * 0.3), (btl.REAR[0], btl.REAR[1], zz), 0.9, 6), FRAME, 102)
        sc.add(tube((56.0, 34.0, zz * 0.3), (btl.FRONT[0], btl.FRONT[1], zz * 0.8), 1.0, 6), FRAME2, 103)
    sc.add(tube((-13.5, 51.0, 0), (-15.0, 57.0, 0), 1.1, 6), SILVER, 104)
    sc.add(r3d.box(-25, -7, 57, 60, -3.2, 3.2), SEAT, 105)
    sc.add(r3d.box(-24, -11, 60, 61.5, -2.6, 2.6), (150, 80, 220), 105)
    sc.add(tube((49.2, 53.0, 0), (55.0, 58.0, 0), 1.1, 6), SILVER, 106)
    sc.add(tube((55.0, 58.0, -13), (55.0, 58.0, 13), 1.2, 8), BAR, 107)
    for zz in (-13, 13):
        sc.add(tube((55.0, 58.0, zz), (61.0, 53.0, zz * 1.02), 1.2, 6), BAR, 107)
    # bidon
    sc.add(tube((22, 12, 0), (30, 24, 0), 2.8, 10), (60, 255, 170), 108)
    return sc.items


STATIC = build_static()


def wheel_items(sc, ang, pos, oid, spokes=16, rear=False):
    Mr = r3d.rot_z(math.radians(-ang))
    T = (pos[0], pos[1], 0)
    side, cap, mk = G_TIRE
    sc.add(side, TIRE, oid, T=T)
    sc.add(cap, TIRE, oid, T=T, uvmask=(mk, (0, 1)))
    side, cap, mk = G_RIM
    sc.add(cap, RIM, oid + 1, M=Mr, T=T, uvmask=(mk, (0, 1)))
    # jant işaretleri (dönüş görünsün)
    for k in range(4):
        a = k * 90
        Ma = r3d.rot_z(math.radians(-ang + a))
        sc.add(r3d.box(-1.2, 1.2, 29.4, 31.8, 1.9, 2.2), (255, 60, 200) if k == 0 else (255, 255, 255), oid + 2,
               M=Ma, T=T, flat=True)
    for k in range(spokes):
        a = 360 * k / spokes + (7 if k % 2 else 0)
        zz = 0.9 if k % 2 else -0.9
        Ma = r3d.rot_z(math.radians(-ang + a))
        sc.add(r3d.box(-0.28, 0.28, 3.6, 29.8, zz - 0.2, zz + 0.2), SPOKE, oid + 3, M=Ma, T=T, flat=True)
    if not rear:
        sc.add(r3d.cyl_z(pos[0], pos[1], 3.0, -3.5, 3.5, 12), HUB, oid + 4)
        sc.add(r3d.cyl_z(pos[0], pos[1], 0.9, -5.5, 5.5, 8), SILVER, oid + 5)


def chain_path(rc):
    """zincir döngüsü: üst düz (arka->ön), ön dişli (saat yönü), alt düz, arka dişli"""
    d = btl.BB[0] - btl.REAR[0]
    b = math.asin((RR - rc) / d)
    # üst teğet noktaları (dış teğet), açı = 90 + b  (x ekseni + yönünden)
    a_top = math.pi / 2 + b
    a_bot = -math.pi / 2 - b
    cR = np.array(btl.REAR)
    cF = np.array(btl.BB)
    pR_top = cR + rc * np.array([math.cos(a_top), math.sin(a_top)])
    pF_top = cF + RR * np.array([math.cos(a_top), math.sin(a_top)])
    pF_bot = cF + RR * np.array([math.cos(a_bot), math.sin(a_bot)])
    pR_bot = cR + rc * np.array([math.cos(a_bot), math.sin(a_bot)])
    Ls = float(np.linalg.norm(pF_top - pR_top))
    arcF = RR * (a_top - a_bot)          # saat yönü: a_top'tan a_bot'a azalan
    arcR = rc * (2 * math.pi - (a_top - a_bot))
    segs = [Ls, arcF, Ls, arcR]
    L = sum(segs)

    def at(s):
        s = s % L
        if s < Ls:
            p = pR_top + (pF_top - pR_top) * (s / Ls)
            return p, math.atan2(*(pF_top - pR_top)[::-1])
        s -= Ls
        if s < arcF:
            a = a_top - s / RR
            return cF + RR * np.array([math.cos(a), math.sin(a)]), a - math.pi / 2
        s -= arcF
        if s < Ls:
            p = pF_bot + (pR_bot - pF_bot) * (s / Ls)
            return p, math.atan2(*(pR_bot - pF_bot)[::-1])
        s -= Ls
        a = a_bot - s / rc
        return cR + rc * np.array([math.cos(a), math.sin(a)]), a - math.pi / 2
    return at, L


def chain_items(sc, t, ex, zc):
    rc, _, _ = btl.cog_state(t)
    at, L = chain_path(rc)
    n = int(L / btl.PITCH)
    sp = L / n
    trav = math.radians(btl.body(t)) * rc
    for i in range(n):
        s = i * sp + trav
        p, a = at(s)
        if p[0] < btl.REAR[0] - 12 + 34 * ex:
            continue
        z = 4.0 + (zc - 4.0) * btl.clamp((btl.BB[0] - p[0]) / (btl.BB[0] - btl.REAR[0])) + 9 * ex * btl.clamp(
            (btl.BB[0] - 8 - p[0]) / 30)
        Ma = r3d.rot_z(a)
        if i % 2:
            sc.add(r3d.box(-sp * 0.55, sp * 0.55, -0.55, 0.55, -0.45, 0.45), CHAIN_A, 60, M=Ma, T=(p[0], p[1], z))
        else:
            sc.add(r3d.box(-sp * 0.42, sp * 0.42, -0.42, 0.42, -0.62, 0.62), CHAIN_B, 61, M=Ma, T=(p[0], p[1], z))


def freehub_items(sc, t, ex):
    R = btl.REAR
    wa = btl.wheel(t)
    ba = btl.body(t)
    sc.add(G_SHELL, HUB, 70, T=(R[0], R[1], 0))
    sc.add(G_FLANGE, HUB, 71, T=(R[0], R[1], 0))
    sc.add(G_FLANGE2, HUB, 71, T=(R[0], R[1], 0))
    add_m(sc, G_RATCH, RATCH, 72, -wa, R)
    sc.add(G_FHUB, FHUB, 73, M=r3d.rot_z(math.radians(-ba)), T=(R[0], R[1], 0))
    sc.add(G_AXLE, SILVER, 74, T=(R[0], R[1], 0))
    # mandallar
    rel = btl.at(btl.REL, t)
    coasting = btl.wheel_rate(t) > btl.at(btl.BR, t) + 1
    f = (rel % 10.0) / 10.0
    tilt = (8 + 22 * (1 - f) ** 2) if coasting else 30
    for k in range(3):
        phi = math.radians(90 - ba + 120 * k)
        hinge = (R[0] + 2.0 * math.cos(phi), R[1] + 2.0 * math.sin(phi))
        Ma = r3d.rot_z(phi - math.pi / 2 + math.radians(tilt))
        sc.add(r3d.box(-1.7, 0.0, -0.36, 0.36, 0.1, 1.15), PAWL, 75, M=Ma, T=(hinge[0], hinge[1], 0))
    # kaset
    _, zc, _ = btl.cog_state(t)
    for n, z in btl.COGS:
        add_m(sc, G_COGS[n], SILVER if n != 21 else (176, 190, 236), 80 + n, -ba, R, z + 9 * ex)
    sc.add(r3d.cyl_z(R[0], R[1], 2.2, 1.6 + 9 * ex, 5.1 + 9 * ex, 12), (130, 140, 190), 79)
    return zc


def derailleur_items(sc, t, zc, ex):
    R = btl.REAR
    rc, _, _ = btl.cog_state(t)
    z = zc + 9 * ex
    sc.add(r3d.box(R[0] - 2.5, R[0] + 2.5, -rc - 4.5, -rc - 2.4, z - 0.4, z + 2.2), (70, 70, 110), 90)
    sc.add(r3d.cyl_z(R[0] + 1.5, -rc - 6.5, 1.6, z - 0.4, z + 0.4, 12), (255, 80, 200), 91)
    sc.add(r3d.cyl_z(R[0] + 3.5, -rc - 12.5, 1.6, z - 0.4, z + 0.4, 12), (255, 80, 200), 91)
    sc.add(r3d.box(R[0] + 0.5, R[0] + 4.6, -rc - 13.5, -rc - 5.5, z + 0.5, z + 0.9), (90, 90, 140), 92)


def crank_items(sc, t):
    ca = btl.crank(t)
    add_m(sc, G_RING, GOLD, 50, -ca, btl.BB)
    Ma = r3d.rot_z(math.radians(-ca))
    sc.add(r3d.box(-1.5, 1.5, -1.5, btl.CRANK_L + 1.5, 4.6, 6.4), ARM, 51, M=Ma, T=(0, 0, 0))
    Mb = r3d.rot_z(math.radians(-ca + 180))
    sc.add(r3d.box(-1.5, 1.5, -1.5, btl.CRANK_L + 1.5, -6.4, -4.6), ARM, 52, M=Mb, T=(0, 0, 0))
    sc.add(r3d.cyl_z(0, 0, 1.3, -7, 7, 10), SILVER, 53)
    sc.add(r3d.cyl_z(0, 0, 2.6, 4.2, 6.6, 12), (255, 80, 200), 54)
    a = math.radians(ca)
    for sgn, zz, oid in ((1, 9.6, 55), (-1, -9.6, 56)):
        px, py = sgn * btl.CRANK_L * math.sin(a), sgn * btl.CRANK_L * math.cos(a)
        sc.add(r3d.box(px - 4.2, px + 4.2, py - 1.1, py + 1.1, zz - 3.0, zz + 3.0), PEDAL, oid)
        sc.add(r3d.box(px - 4.6, px + 4.6, py - 0.4, py + 0.4, zz - 3.3, zz + 3.3), (40, 40, 70), oid + 10)


def bike_scene(t):
    ex = btl.explode(t)
    sc = r3d.Scene()
    sc.items = [it for it in STATIC if not (ex > 0.3 and it['oid'] == 102)]
    wheel_items(sc, btl.wheel(t), btl.FRONT, 10)
    wheel_items(sc, btl.wheel(t), btl.REAR, 20, rear=True, spokes=0 if ex > 0.3 else 16)
    zc = freehub_items(sc, t, ex)
    derailleur_items(sc, t, zc, ex)
    chain_items(sc, t, ex, zc)
    crank_items(sc, t)
    return sc


# ------------------------------------------------------------------ arka planlar
SKY0 = np.array([40, 120, 255], np.float32)
SKY1 = np.array([255, 120, 200], np.float32)
SKY2 = np.array([255, 200, 110], np.float32)


def road_bg(t, cam):
    gx, gy, _ = cam.proj(np.array([0.0, -btl.WHEEL_R, 0.0]))
    gy = float(gy)
    hor = gy - 70
    bg = np.zeros((H, W, 3), np.float32)
    top = np.clip(_ys / max(1.0, hor), 0, 1)[..., None]
    c = np.where(top < 0.65, SKY0 + (SKY1 - SKY0) * (top / 0.65), SKY1 + (SKY2 - SKY1) * ((top - 0.65) / 0.35))
    bg[:] = c
    dist = math.radians(btl.wheel(t)) * btl.WHEEL_R * cam.s
    # güneş
    sx, sy = 270, hor - 120
    d = np.hypot(_xs - sx, _ys - sy)
    bg[d < 30] = (255, 250, 190)
    ring_ = (d >= 30) & (d < 44)
    bg[ring_] = bg[ring_] * 0.6 + np.array([255, 230, 150]) * 0.4
    for b_ in range(3):  # güneş şeritleri
        yy = int(sy + 8 + b_ * 8)
        bg[yy:yy + 2 + b_, sx - 30:sx + 30][d[yy:yy + 2 + b_, sx - 30:sx + 30] < 30] = SKY1
    # bulutlar
    for k_ in range(6):
        cx = (fx.hsh(k_, 1) * 600 - dist * 0.06) % 560 - 100
        cy = 60 + fx.hsh(k_, 2) * (hor - 200)
        for j in range(4):
            ox = (j - 1.5) * 14
            r = 13 - abs(j - 1.5) * 3
            m = np.hypot(_xs - cx - ox, (_ys - cy) * 1.4) < r
            bg[m] = (255, 236, 250)
            m2 = m & (_ys > cy + 3)
            bg[m2] = (255, 190, 230)
    # tepeler
    for layer, (amp, base, spd, colh) in enumerate(((36, 44, 0.12, (60, 200, 140)), (24, 22, 0.25, (40, 220, 90)))):
        xs = np.arange(W)
        hh = base + amp * (0.5 + 0.5 * np.sin((xs + dist * spd) / (60 + 30 * layer) + layer * 2)) \
            + 8 * np.sin((xs + dist * spd) / 17 + layer)
        m = _ys > (hor - hh[None, :])
        bg[m] = colh
        m2 = m & (_ys < (hor - hh[None, :] + 3))
        bg[m2] = np.array(colh) * 0.7 + 255 * 0.3
    # ağaçlar
    for k_ in range(7):
        tx = (k_ * 90 + fx.hsh(k_, 5) * 50 - dist * 0.45) % 630 - 60
        ty = hor + 6
        th = 26 + fx.hsh(k_, 6) * 16
        bg[int(ty - 10):int(ty + 2), int(max(0, tx - 2)):int(max(0, min(W, tx + 2)))] = (130, 70, 60)
        m = np.hypot(_xs - tx, (_ys - (ty - th * 0.6)) * 0.8) < th * 0.42
        bg[m] = (20, 190, 110)
        m2 = m & ((_xs - tx) + (_ys - (ty - th * 0.6)) < -4)
        bg[m2] = (120, 255, 140)
    # çim + yol
    bg[_ys >= hor] = (70, 230, 90)
    stripe = ((_xs + dist * 0.8).astype(int) // 6 + _ys // 3) % 2 == 0
    bg[(_ys >= hor) & stripe] = (90, 245, 110)
    r0, r1 = int(gy - 22), int(gy + 26)
    bg[r0:r1] = (96, 80, 150)
    bg[r0:r0 + 2] = (240, 240, 255)
    bg[r1 - 2:r1] = (240, 240, 255)
    dash = ((_xs + dist) % 48) < 24
    my = int(gy + 12)
    bg[my:my + 3][dash[my:my + 3]] = (255, 220, 60)
    return bg, gy


MECH_BG = np.zeros((H, W, 3), np.float32)
_g = (_ys / H)[..., None]
MECH_BG[:] = np.array([30, 16, 90]) * (1 - _g) + np.array([150, 30, 130]) * _g


def mech_bg(t, cam):
    bg = MECH_BG.copy()
    gs = 24
    off = (math.radians(btl.body(t)) * 3) % gs
    m = (((_xs + off).astype(int) % gs) == 0) | (((_ys + off * 0.5).astype(int) % gs) == 0)
    bg[m] = bg[m] * 0.6 + np.array([90, 230, 255]) * 0.4
    fx.twinkles(bg, t, n=34, c=(255, 240, 255))
    return bg


# ------------------------------------------------------------------ kare çizimi
def bike_frame(t, camt=None, kind=None):
    kind = kind or ('road' if btl.scene(t) in ('road',) else 'mech')
    hx, hy, yaw, pitch, s = camt or btl.cam(t)
    cam = r3d.Camera((hx, hy, 0), yaw, pitch, s, W, H, OY)
    sh = btl.shake(t)
    cam.ox += sh[0]
    cam.oy += sh[1]
    if kind == 'road':
        bg, gy = road_bg(t, cam)
        # gölge
        sxR, _, _ = cam.proj(np.array([btl.REAR[0], 0, 0.0]))
        sxF, _, _ = cam.proj(np.array([btl.FRONT[0], 0, 0.0]))
        sm_ = (np.abs(_ys - gy - 2) < 3) & (_xs > sxR - 30) & (_xs < sxF + 30)
        bg[sm_] = bg[sm_] * 0.55
    else:
        bg = mech_bg(t, cam)
    sc = bike_scene(t)
    col, zb, idb = r3d.render(sc, cam, bg)
    return col, cam


def nsub(t):
    w = btl.wheel_rate(t)
    c = btl.crank_rate(t)
    sc = btl.scene(t)
    if sc == 'mech':
        if c >= 1000 or w >= 3000:
            return 5
        if c >= 500 or w >= 1500:
            return 3
        return 1
    return 3


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys % 4, _xs % 4]


def blurred(t, kind):
    n = nsub(t)
    if n == 1:
        return bike_frame(t, kind=kind)
    acc, ct = None, btl.cam(t)
    for k in range(n):
        c, cam = bike_frame(t + (k / n - 0.5) / btl.FPS * 0.8, ct, kind)
        acc = c if acc is None else acc + c
    return acc / n, cam


def art(t):
    sc = btl.scene(t)
    if sc == 'road':
        return blurred(t, 'road')
    if sc == 'mech':
        return blurred(t, 'mech')
    if sc == 'trans_in':
        x = (t - btl.T_IN0) / (btl.T_IN1 - btl.T_IN0)
        a, _ = bike_frame(t, kind='road')
        b, cam = bike_frame(t, kind='mech')
        m = BAYM < btl.clamp((x - 0.3) / 0.6)
        a[m] = b[m]
        return a, cam
    x = (t - btl.T_OUT0) / (btl.T_OUT1 - btl.T_OUT0)
    a, cam = bike_frame(t, kind='mech')
    b, _ = bike_frame(t, kind='road')
    m = BAYM < btl.clamp((x - 0.3) / 0.6)
    a[m] = b[m]
    return a, cam


def label_anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax), float(ay)


def coast(t):
    return 17.6 <= t < btl.ENGAGE_T


def effects(col, t, cam):
    sc = btl.scene(t)
    if sc == 'road':
        gx, gy, _ = cam.proj(np.array([btl.REAR[0], -btl.WHEEL_R, 0.0]))
        fx.dust(col, float(gx) - 6, float(gy) - 2, t, rate=btl.crank_rate(t) / btl.REAL)
        fx.speed_lines(col, t, 0.35, y0=60, y1=float(gy) - 40, n=14)
        return
    if sc != 'mech':
        return
    # pedal ışık izi
    if 3.9 <= t < 12.0:
        pts = []
        for j in range(14):
            ax, ay = label_anchor(cam, btl._pedal, t - j * 0.03)
            pts.append((ax, ay))
        fx.trail(col, pts, (255, 90, 220))
    # etiket patlamaları
    for t0, t1, txt, wp, off in btl.LABELS:
        if 0 <= t - t0 < 0.5:
            ax, ay = label_anchor(cam, wp, t)
            fx.burst(col, ax, ay, t - t0, hash(txt) & 0xffff, c=(255, 250, 160), n=7, R=26)
    # vites değişimi
    for k, ts in enumerate(btl.SHIFT_TIMES):
        if 0 <= t - ts < 0.5:
            ax, ay = label_anchor(cam, (btl.REAR[0], btl.REAR[1] + btl.cog_state(t)[0], btl.cog_state(t)[1]), t)
            fx.shock(col, ax, ay, t - ts, c=(120, 255, 160), R=90)
            fx.burst(col, ax, ay, t - ts, 300 + k, c=(160, 255, 200), n=10, R=50)
    # kilitlenme
    d = t - btl.ENGAGE_T
    if 0 <= d < 0.6:
        ax, ay = label_anchor(cam, btl._pawl, t)
        fx.flash(col, d, 0.16, (255, 250, 220), 0.6)
        fx.shock(col, ax, ay, d, c=(255, 200, 80), R=140, dur=0.5)
        fx.burst(col, ax, ay, d, 999, c=(255, 220, 90), n=12, R=80)
    # x2 halkaları
    for k in range(1, 5):
        tk = 25.6 + 0.8 * k
        if 0 <= t - tk < 0.5:
            fx.shock(col, W / 2, 330, t - tk, c=(255, 120, 220), R=170, dur=0.5)
    if t >= 27.2:
        fx.speed_lines(col, t, min(1.0, (t - 27.2) / 1.6) * 0.9, n=30)


TIK_COLS = [(255, 240, 80), (110, 255, 140), (255, 120, 220)]


def text_layer(t, cam):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab = btl.hud(t)
    tw, _ = M.tsize(lab, M.F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if fl else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = btl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(36, 20, 90), outline=(40, 232, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (180, 250, 255))
    sc = btl.scene(t)
    if sc in ('trans_in', 'trans_out'):
        return im
    for t0, t1, num, txt in btl.BANNERS:
        if t0 <= t < t1:
            b = M.cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            M.paste_scaled(im, b, W // 2, yc, M.pop_scale(t - t0))
            for s0, s1, s_ in btl.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    rb = M.cached('ribbon', s_)
                    M.paste_scaled(im, rb, W // 2, yc + b.height // 2 + 10, M.pop_scale(t - s0))
    if btl.FOLLOW[0] <= t < btl.FOLLOW[1]:
        if 'follow' not in M._cache:
            f = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f)
            w1, _ = M.tsize('TAKİP ET', M.F32)
            M.text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', M.F32, M.YEL, stroke_width=3, stroke_fill=M.OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = M.tsize(l, M.F16)
                M.text(fd, ((300 - w2) // 2, 50 + i * 20), l, M.F16, M.CREAM, stroke_width=2, stroke_fill=M.OUT)
            M._cache['follow'] = f
        M.paste_scaled(im, M._cache['follow'], W // 2, 110 + 4 * math.sin(t * 4), M.pop_scale(t - btl.FOLLOW[0]))
    if sc == 'mech':
        for t0, t1, txt, wp, off in btl.LABELS:
            if t0 <= t < t1:
                ax, ay = label_anchor(cam, wp, t)
                lb = M.cached('label', txt)
                bx = max(lb.width / 2 + 4, min(W - lb.width / 2 - 4, ax + off[0]))
                by = max(150, min(H - 20, ay + off[1]))
                k = min(1.0, (t - t0) / 0.2)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=M.OUT, width=4)
                d.line([(bx, by), (bx + (ax - bx) * k, by + (ay - by) * k)], fill=(250, 246, 232), width=2)
                if k >= 1:
                    d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=M.OUT)
                M.paste_scaled(im, lb, bx, by, M.pop_scale(t - t0))
        # TIK baloncukları
        if coast(t):
            ax, ay = label_anchor(cam, btl._pawl, t)
            for j in range(3):
                k = int((t - 17.6) / 0.3) - j
                if k < 0:
                    continue
                age = t - (17.6 + k * 0.3)
                if age > 0.55:
                    continue
                tx = ax + 60 + (fx.hsh(k, 1) - 0.5) * 120
                ty = ay - 70 - age * 50 + (fx.hsh(k, 2) - 0.5) * 50
                key = ('tik', k % 3)
                if key not in M._cache:
                    s_ = Image.new('RGBA', (60, 24), (0, 0, 0, 0))
                    sd = ImageDraw.Draw(s_)
                    M.text(sd, (4, 4), 'TIK', M.F16, TIK_COLS[k % 3], stroke_width=2, stroke_fill=M.OUT)
                    M._cache[key] = s_
                M.paste_scaled(im, M._cache[key], tx, ty, M.pop_scale(age) * (1 - max(0, age - 0.4) / 0.15))
        dd = t - btl.ENGAGE_T
        if 0 <= dd < 1.0:
            if 'klak' not in M._cache:
                s_ = Image.new('RGBA', (200, 50), (0, 0, 0, 0))
                sd = ImageDraw.Draw(s_)
                M.text(sd, (6, 6), 'KLAK!', M.F32, (255, 90, 60), stroke_width=4, stroke_fill=M.OUT)
                M._cache['klak'] = s_
            ax, ay = label_anchor(cam, btl._pawl, t)
            M.paste_scaled(im, M._cache['klak'], min(W - 100, max(100, ax + 20)), max(200, ay - 110),
                           M.pop_scale(dd) * (1.0 + 0.1 * math.sin(dd * 30) * (1 - dd)))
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
                          '-r', str(btl.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(frame(i / btl.FPS).tobytes())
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
    encode(out, 0, int(btl.DUR * btl.FPS))


if __name__ == '__main__':
    main()
