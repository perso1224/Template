# -*- coding: utf-8 -*-
"""'Uçak motoru nasıl çalışır?' — kesitli 3B turbofan. Sanat 540x960 çizilir (x2), yazılar 360x640 (x3) -> 1080x1920."""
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

# ---- canlı palet: pembe = alçak basınç mili, sarı = yüksek basınç mili, camgöbeği = sabit parçalar
LP, LP_D = np.array([255, 80, 165.]), np.array([190, 40, 120.])
HP, HP_D = np.array([255, 205, 50.]), np.array([205, 140, 20.])
STAT = np.array([90, 215, 225.])
NAC = (225, 232, 250)
NAC_IN = (110, 130, 215)
NAC_CAP, NAC_HI = (70, 110, 255), (130, 170, 255)
COW = (135, 120, 215)
COW_CAP, COW_HI = (120, 70, 220), (170, 120, 255)
STEEL = (180, 190, 220)
LINER = (255, 140, 80)
AIR = np.array([150, 225, 255.])

_kj = json.load(open(os.path.join(HERE, 'kicks.json')))
KICKS, KSTR = np.array(_kj['kicks']), np.array(_kj['strength'])


def kick(t, tau=0.12):
    i = np.searchsorted(KICKS, t + 1e-4) - 1
    return float(KSTR[i] * math.exp(-(t - KICKS[i]) / tau)) if i >= 0 else 0.0


# ------------------------------------------------------------------ parçalar
def _rev(prof, col, oid, n=56):
    T, N = r3n.revolve(prof, n)
    return T, N, np.tile(np.asarray(col, np.float32), (len(T), 1)), oid


def _seg(prof_fn, a, b, k=10):
    x = np.linspace(a, b, k)
    return list(zip(x, prof_fn(x)))


def _striped(prof, c1, c2, oid, n=48, m=8):
    """dönüşü belli olsun diye dilimli boyanan rotor yüzeyi"""
    T, N = r3n.revolve(prof, n)
    a = np.arctan2(T.mean(1)[:, 2], T.mean(1)[:, 1])
    k = (np.floor(a / (2 * math.pi) * m * 2) % 2)[:, None]
    return T, N, (np.asarray(c1) * (1 - k) + np.asarray(c2) * k).astype(np.float32), oid


CASE = [
    _rev(ctl.NOUT, NAC, 10, 72), _rev(ctl.NIN, NAC_IN, 11, 72),
    _rev(ctl.COWL, COW, 12), _rev(ctl.RO, (95, 90, 170), 13),
    _rev(_seg(ctl.ri, 50.5, 66), (120, 120, 170), 14),
    _rev(_seg(ctl.lin_o, ctl.L_X0, ctl.L_X1), LINER, 15), _rev(_seg(ctl.lin_i, ctl.L_X0, ctl.L_X1), LINER, 16),
    _rev([(90, 9), (94, 7.6), (98, 5), (105, 0.3)], STEEL, 17),
]
# kaporta halkaları: turuncu dudak
CASE.append(_rev([(-6.6, 32.2), (-5.6, 34.0), (-3, 35.0)], (255, 120, 60), 18, 72))
LP_BODY = [
    _striped(ctl.HUB, LP, (255, 235, 245), 20, 48, 3),
    _striped(_seg(ctl.ri, 9, 27), LP, LP_D, 21), _striped(_seg(ctl.ri, 71, 88.5, 5), LP, LP_D, 22),
    _striped([(27, 2.2), (72, 2.2)], LP, (255, 170, 215), 23, 18, 3),
    _striped([(27, 2.2), (27, 10.2)], LP_D, LP, 24), _striped([(71, 2.2), (71, 9.2)], LP_D, LP, 24),
]
HP_BODY = [
    _striped(_seg(ctl.ri, 29.6, 50.2), HP, HP_D, 30), _striped([(50.2, 4.6), (66.8, 4.6)], HP, HP_D, 31, 24, 4),
    _striped([(66.8, 9.2), (70.2, 9.2)], HP, HP_D, 32),
    _striped([(29.6, 4.6), (29.6, 8.2)], HP_D, HP, 33), _striped([(50.2, 4.6), (50.2, 10.2)], HP_D, HP, 33),
    _striped([(66.8, 4.6), (66.8, 9.2)], HP_D, HP, 33), _striped([(70.2, 4.6), (70.2, 9.2)], HP_D, HP, 33),
]

B = r3n.Blades
ri, ro = ctl.ri, ctl.ro
LPB = [(B(6.2, 6.4, lambda x: ctl.ri(x) - .2, 30.2, 18, 25, 58, .1, 1, 5, 7), 1)]
LPB += [(B(x, 2.1, ri, lambda q: ro(q) - .15, 30, 35, 50, .12, 1, 2, 2), 2 + i) for i, x in enumerate(ctl.LPC_R)]
LPB += [(B(x, 2.2, ri, lambda q: ro(q) - .15, 40, -30, -50, .2, 1, 3, 2), 6 + i) for i, x in enumerate(ctl.LPT_R)]
HPB = [(B(x, 1.7, ri, lambda q: ro(q) - .12, 28 + 2 * i, 38, 52, .12, 1, 2, 2), 12 + i) for i, x in enumerate(ctl.HPC_R)]
HPB += [(B(68.6, 2.3, ri, lambda q: ro(q) - .12, 36, -35, -50, .24, 1, 4, 2), 20)]
STB = [(B(31, 5, ctl.cowl, ctl.nin, 22, -28, -22, .08, 1, 3, 3), 24)]
STB += [(B(x, 1.3, ri, ro, 32, -32, -36, .1, 1, 2, 1), 25 + i) for i, x in enumerate(ctl.LPC_S + ctl.HPC_S)]
STB += [(B(x, 1.7, ri, ro, 34, 34, 42, .2, 1, 3, 1), 40 + i) for i, x in enumerate(ctl.HPT_S + ctl.LPT_S)]
STB += [(B(53.6, .9, 12.0, lambda q: ro(q) + .1, 16, 0, 0, 0, 1, 1, 1), 50)]   # yakıt boruları


def blade_col(b, base, tip):
    v = b.vm[:, None]
    c = base * (1 - v) + tip * v
    c = np.where((b.um < -0.3)[:, None], c * 0.6 + 100, c)          # hücum kenarı parlak
    return np.where((b.bl % 2 == 0)[:, None], c, c * 0.9).astype(np.float32)


for _L, _b, _tp in ((LPB, LP, np.array([255, 190, 225.])), (HPB, HP, np.array([255, 240, 170.])),
                    (STB, STAT, STAT * .8 + 40)):
    for _k, (_bl, _i) in enumerate(_L):
        _bl.col = blade_col(_bl, _b, _tp)
STB[-1][0].col = np.tile(np.array([120, 255, 120], np.float32), (len(STB[-1][0].col), 1))


def _rot(part, a):
    T, N, C, o = part
    c, s = math.cos(a), math.sin(a)
    R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])
    return T @ R, N @ R, C, o


def engine(sc, t, sky=False):
    cc, rc = ctl.case_cut(t), ctl.rotor_cut(t)
    if sky:
        cc = rc = 1e9
    s = ctl.cam(t)[5]
    la, ha = ctl.lp_ang(t), ctl.hp_ang(t)
    for T, N, C, o in CASE:
        sc.add(T, N, C, o, cc)
    if sky or cc > 37:
        sel = [(LPB[0], la, rc)]
        for p in LP_BODY[:1]:
            sc.add(*_rot(p, la), rc)
    else:
        for p in LP_BODY:
            sc.add(*_rot(p, la), rc)
        for p in HP_BODY:
            sc.add(*_rot(p, ha), rc)
        sel = [(b, la, rc) for b in LPB] + [(b, ha, rc) for b in HPB] + [(b, 0.0, cc) for b in STB]
    for (b, i), a, c in sel:
        T, N = b.mesh(a)
        sc.add(T, N, b.col, 1000 * i + (b.bl if s > 6 or i == 1 else 0) + 1000, c)


# ------------------------------------------------------------------ kesit yüzeyleri
def case_caps(t):
    sc_ = ctl.cam(t)[5] * K
    f_ = ctl.fire(t)
    q = 0.35 + 0.65 * ctl.throttle(t)
    tf = ctl.clock(t)

    def fn(x, y, pz):
        r = np.hypot(y, pz)
        cid = np.zeros(x.shape, np.int64)
        col = np.zeros(x.shape + (3,), np.float32)
        hp = 16.0 / sc_
        hatch = ((x + y) % hp) < hp * 0.2

        def paint(m, i, c, hc=None):
            cid[m] = i
            col[m] = c
            if hc is not None:
                col[m & hatch] = hc
        paint((x > -6.5) & (x < 66) & (r > ctl.nin(x)) & (r < ctl.nout(x)), 101, NAC_CAP, NAC_HI)
        paint((x > 15) & (x < 98) & (r > ctl.ro(x)) & (r < ctl.cowl(x)), 102, COW_CAP, COW_HI)
        ex = (x > 50.5) & (x < 66)
        paint(ex & (r < ctl.ri(x)) & (r > ctl.ri(x) - .7), 103, STEEL)
        ls = (x > ctl.L_X0) & (x < ctl.L_X1)
        lo, li = ctl.lin_o(x), ctl.lin_i(x)
        ins = ls & (r < lo) & (r > li)
        if f_ > 0.01:
            u = (x - ctl.L_X0) / (ctl.L_X1 - ctl.L_X0)
            v = np.abs((r - li) / (lo - li) - 0.5) * 2
            sg = np.sign(y)
            n = np.sin(x * 2.3 - tf * 19 + 2.2 * np.sin(r * 2.1 + sg)) + np.sin(x * 4.1 - tf * 31 + r * 3.7 * sg) * .6 \
                + np.sin(r * 5.3 + tf * 9 + x * 1.3) * .5
            heat = 1.15 - v ** 2 * .85 - np.abs(u - .38) * .8 + n * .13
            heat = heat * (0.75 + 0.35 * q) - np.clip(.12 - u, 0, 1) * 4 * v
            heat = np.where(u < f_ * 1.6, heat, 0)
            paint(ins, 104, (70, 20, 60))
            for th, c in ((.18, (190, 30, 60)), (.38, (255, 90, 30)), (.6, (255, 165, 40)), (.8, (255, 230, 100)),
                          (.98, (255, 255, 225))):
                col[ins & (heat > th)] = c
            col[ins & (u < .16) & (v < .45 - u) & (heat > .2)] = (90, 160, 255)
        # delikli alev tüpü duvarı
        hole = (np.abs((x - 56.4) % 2.6 - 1.3) < .32)
        paint(ls & ~hole & ((np.abs(r - lo) < .28) | (np.abs(r - li) < .28)), 105, LINER, (255, 200, 150))
        paint((np.abs(x - ctl.L_X0) < .28) & (r < 14.7) & (r > 9.5) & (np.abs(r - ctl.NOZ_R) > .9), 105, LINER)
        # yakıt borusu + meme
        paint((np.abs(x - 53.6) < .42) & (r > ctl.NOZ_R) & (r < 22), 106, (60, 200, 90))
        paint((np.abs(x - 53.6) < .18) & (r > ctl.NOZ_R) & (r < 22), 107, (190, 255, 150))
        paint((x > 53.0) & (x < 55.4) & (np.abs(r - ctl.NOZ_R) < .8 - .18 * (x - 53)), 108, (60, 200, 90), (150, 255, 150))
        return cid, col
    return fn


def rotor_caps(t):
    sc_ = ctl.cam(t)[5] * K

    def fn(x, y, pz):
        r = np.hypot(y, pz)
        cid = np.zeros(x.shape, np.int64)
        col = np.zeros(x.shape + (3,), np.float32)
        hp = 14.0 / sc_
        hatch = ((x - y) % hp) < hp * 0.25
        rr = ctl.ri(x)
        lp = (x > -4.5) & (x < 88.5) & (r < 2.2)
        lp |= (x > -4.5) & (x < 27) & (r < rr) & (r > rr - 1)
        lp |= (x > 71) & (x < 88.5) & (r < rr) & (r > rr - 1)
        for a in (6.2, 15.5) + tuple(ctl.LPT_R):
            lp |= (np.abs(x - a) < (1.6 if a == 6.2 else .55)) & (r < rr)
        hpm = (x > 29.6) & (x < 70.2) & (r > 3.2) & (r < 4.6)
        hpm |= (x > 29.6) & (x < 50.2) & (r < rr) & (r > rr - .9)
        for a in ctl.HPC_R:
            hpm |= (np.abs(x - a) < .5) & (r < rr) & (r > 3.2)
        hpm |= (np.abs(x - 68.5) < 1.7) & (r < rr) & (r > 3.2)
        cid[lp] = 120
        col[lp] = LP
        col[lp & hatch] = (255, 185, 220)
        cid[hpm] = 121
        col[hpm] = HP
        col[hpm & hatch] = (255, 245, 170)
        return cid, col
    return fn


# ------------------------------------------------------------------ hava parçacıkları
_rng = np.random.default_rng(7)
_XG = np.linspace(-34, 150, 800)


def _travel(vel):
    c = np.concatenate([[0], np.cumsum(np.diff(_XG) / vel(_XG[:-1]))])
    return c / c[-1], c[-1]


_cv = ctl.tab((-34, 16), (5, 20), (27, 17), (50, 11), (56, 8), (63, 14), (70, 26), (86, 30), (98, 48), (150, 55))
_bv = ctl.tab((-34, 16), (5, 22), (30, 27), (66, 36), (150, 36))
CT, BT = _travel(_cv), _travel(_bv)
core_o = ctl.tab((-34, 13.5), (-6, 15), (8, 16.6), (15, 16.6))
NC, NB = 3000, 2000
CP = _rng.random((3, NC))
BP = _rng.random((3, NB))
_ck = np.array([-20, 15, 120, 350, 600, 1000, 1500, 1700])
_cc = np.array([[90, 170, 255], [90, 190, 255], [70, 240, 255], [90, 255, 190], [235, 255, 90], [255, 150, 50],
                [255, 235, 150], [255, 255, 235]], float)


def temp_col(T):
    return np.stack([np.interp(T, _ck, _cc[:, j]) for j in range(3)], -1)


def flow(col, zb, cam, t, sky):
    tf = ctl.clock(t)
    s = cam.s / K
    cc = ctl.case_cut(t) if not sky else 1e9
    rc = ctl.rotor_cut(t) if not sky else 1e9
    amt = 1.0 if sky else ctl.ramp(t, 4.6, 6.0)
    zlim = min(cc, rc) if rc < 1e8 else 1e9
    sz = 2 if s < 7 else 3
    for core in (True, False):
        U, (tt_, Tt) = (CP, CT) if core else (BP, BT)
        ph = U[0] + tf / Tt * (1.0 if core else 1.05)
        for q in range(5):
            p = (ph - q * (.0016 if s > 7 else .0026)) % 1.0
            x = np.interp(p, tt_, _XG)
            if core:
                hi = np.where(x < 15, core_o(x), np.where(x < 98, ctl.ro(x), 14.7 - (x - 98) * .02))
                lo = ctl.ri(x)
                f = .06 + .88 * U[1]
            else:
                hi = np.where(x < -6.5, 31.2 + (-6.5 - x) * .22, np.where(x < 66, ctl.nin(x), 30.2 - (x - 66) * .03))
                lo = np.where(x < 15, core_o(x) + .4, np.where(x < 98, ctl.cowl(x), 15.2))
                f = .05 + .9 * U[1]
            r = lo + (hi - lo) * f
            th = U[2] * 2 * math.pi + .5 * np.clip((x - 4) / 5, 0, 1) - .5 * np.clip((x - 28) / 5, 0, 1)
            P = np.stack([x, r * np.cos(th), r * np.sin(th)], 1)
            if core:
                T = ctl.temp(x, t)
                gap = (x > 54) & (x < 64.5) & ((r > ctl.lin_o(x)) | (r < ctl.lin_i(x)))
                C = temp_col(np.where(gap, 60, T))
            else:
                C = np.tile(np.array([70, 150, 255.]), (NB, 1))
            a = amt * (.95 - .19 * q) * np.clip((x + 34) / 14, 0, 1) * np.clip((146 - x) / 45, 0, 1)
            if not core:
                a = a * .75
            if sky:
                m = (x < -7) | (x > 98) if core else (x < -7) | (x > 67)
                a = a * .5
            else:
                m = P[:, 2] < (1.0 if not core else zlim + 1)
                if core and s < 7:
                    m &= (P[:, 2] < 1.5) | (x < 4) | (x > 88)
            r3n.points(col, zb, cam, P[m], C[m], a[m], sz)


# ------------------------------------------------------------------ gökyüzü sahnesi
def _wing():
    """geriye ok açılı kanat + pilon + gövde"""
    out = []
    pr = [(-0.5, 0), (-.46, .035), (-.3, .06), (0, .055), (.5, 0), (0, -.03), (-.3, -.035), (-.46, -.02)]

    def sec(z, xc, ch, y):
        return np.array([(xc + ch * a, y + ch * b, z) for a, b in pr])
    S = [sec(-120, 48, 120, 40), sec(0, 74, 82, 46), sec(190, 128, 34, 56)]
    for A, Bb in zip(S, S[1:]):
        n = len(pr)
        T = []
        for k in range(n):
            j = (k + 1) % n
            T += [[A[k], Bb[k], Bb[j]], [A[k], Bb[j], A[j]]]
        T, N, _ = r3n._nrm(np.array(T))
        out.append((*r3n.orient(T, N, T.mean(1) * [0, 0, 1] + [90, 45, 0]), (215, 225, 245), 80))
    c = np.array([[x, y, z] for x, y in ((14, 35), (22, 44), (72, 30), (92, 46)) for z in (-2, 2)], float)
    out.append((*r3n.hexa(c), (170, 180, 215), 81))
    fus = [(-150, 1), (-140, 17), (-120, 30), (-95, 38), (-60, 41), (260, 41)]
    T, N = r3n.revolve(fus, 40)
    m = T.mean(1)
    a = np.arctan2(m[:, 1], m[:, 2])
    C = np.where((np.abs(a + .15) < .22)[:, None], (255, 80, 150), np.where((a < -.37)[:, None], (150, 165, 215),
                                                                            (240, 244, 255)))
    out.append((T + np.array([0, 46, -122.]), N, C, 82))
    for k in range(26):
        out.append((*r3n.box(-88 + k * 13, -83 + k * 13, 56, 64, -83.6, -82), (40, 60, 130), 83))
    return out


WING = _wing()
SKY = np.stack([np.interp(_ys[:, 0] / H, [0, .5, 1], c) for c in ((40, 60, 255), (70, 170, 190), (190, 200, 165))],
               -1)[:, None].astype(np.float32) * np.ones((1, W, 1), np.float32)


def sky_bg(t):
    bg = SKY.copy()
    k = kick(t, .18)
    for i in range(16):
        d = .35 + .65 * fx.hsh(i, 1)
        span = W + 320
        laps = 2 + int(5 * d)
        x = (fx.hsh(i, 2) * span + laps * span * t / ctl.DUR * 4) % span - 160
        y = 60 + 860 * fx.hsh(i, 3)
        R = 26 + 50 * d
        for j in range(5):
            m = ((_xs - x - (j - 2) * R * .7) / R) ** 2 + ((_ys - y + (2 - abs(j - 2)) * R * .22) / (R * .5)) ** 2 < 1
            bg[m] = bg[m] * (.55 - .25 * d) + np.array([228, 226, 244]) * (.45 + .25 * d)
    return bg * (1 + .05 * k)


_g = (_ys / H)[..., None]
MECH_BG = (np.array([10, 12, 48]) * (1 - _g) + np.array([44, 14, 84]) * _g).astype(np.float32)


def mech_bg(t):
    bg = MECH_BG.copy()
    k = kick(t, 0.18)
    off = int(t * 14) % 36
    m = ((_xs.astype(int) % 36) == 0) | (((_ys.astype(int) + off) % 36) == 0)
    c = np.array([70, 120, 255]) * (.35 + .65 * k) + np.array([120, 80, 255]) * (1 - k) * .3
    bg[m] = bg[m] * .7 + c * .3
    fx.twinkles(bg, t, n=30, y1=H, c=(200, 225, 255))
    i = int(np.searchsorted(KICKS, t + 1e-4) - 1)
    d = t - KICKS[i] if i >= 0 else 9
    if d < .4:
        fx.ring(bg, W / 2, OY, 90 + d * 750, (90, 150, 255), .45 * (1 - d / .4), 2.5)
    return bg


# ------------------------------------------------------------------ kare
def make_cam(t, kind):
    x, y, z, yaw, pitch, s = ctl.DESK_CAM if kind == 'desk' else ctl.cam(t if ctl.scene(t) != 'desk' else ctl.T_IN1)
    k = kick(t, .1)
    c = r3d.Camera((x, y, z), yaw, pitch, s * K * (1 + .03 * k), W, H, OY)
    j = 2.0 * k + (2.2 * ctl.throttle(t) if kind == 'mech' and t > ctl.STEPS[2][0] else 0)
    c.ox += j * math.sin(t * 97)
    c.oy += j * math.cos(t * 83)
    if kind == 'desk':
        c.oy += 5 * math.sin(2 * math.pi * t * 12 / ctl.DUR)
    return c


def glow(col, x, y, r, c, a):
    d2 = (_xs - x) ** 2 + (_ys - y) ** 2
    col += np.asarray(c, np.float32) * (np.exp(-d2 / (2 * r * r)) * a)[..., None]


def base_frame(t, kind):
    cam = make_cam(t, kind)
    sc = r3n.Scene()
    sky = kind == 'desk'
    engine(sc, t, sky)
    caps = []
    if sky:
        for T, N, C, o in WING:
            sc.add(T, N, C, o)
    else:
        cc, rc = ctl.case_cut(t), ctl.rotor_cut(t)
        if cc < 37:
            caps.append((cc, case_caps(t)))
        if rc < 18.9:
            caps.append((rc, rotor_caps(t)))
    col, zb = r3n.render(sc, cam, sky_bg(t) if sky else mech_bg(t), caps)
    flow(col, zb, cam, t, sky)
    effects3d(col, zb, cam, t, kind)
    return col, cam


def effects3d(col, zb, cam, t, kind):
    s = cam.s
    P = lambda *p: tuple(float(v) for v in cam.proj(np.array(p, float))[:2])
    f, th = ctl.fire(t), ctl.throttle(t)
    if kind == 'desk':
        x, y = P(108, 0, 0)
        glow(col, x, y, 40, (255, 150, 60), .5 + .2 * math.sin(t * 40))
        return
    if f > 0 and ctl.case_cut(t) < 5:
        for sg in (1, -1):
            x, y = P(59, 12 * sg, 0)
            glow(col, x, y, 3.8 * s, (255, 120, 30), f * (.3 + .25 * th) * (1 + .1 * math.sin(t * 31)))
        x, y = P(108, 0, 0)
        glow(col, x, y, 9 * s, (255, 90, 40), f * .55 * th)
    # yakıt sisi
    if 24.2 < t < 30.5:
        rng = np.arange(150)
        h1 = np.array([fx.hsh(k, 1) for k in rng])
        h2 = np.array([fx.hsh(k, 2) for k in rng])
        ph = (ctl.clock(t) * 1.6 + h1) % 1.0
        L = 6.5 if f < .5 else 2.6
        for sg in (1, -1):
            p = np.stack([55.3 + L * ph, sg * (ctl.NOZ_R + (h2 - .5) * 1.5 * L * .55 * ph), 0 * ph + .2], 1)
            r3n.points(col, zb, cam, p, np.tile([170, 255, 130.], (150, 1)), ctl.ramp(t, 24.2, 24.8) * (1 - ph * .7), 3)
    d = t - ctl.IGN
    if 0 <= d < .6:
        x, y = P(58, 12, 0)
        fx.shock(col, x, y, d, c=(255, 220, 120), R=240, dur=.6)
        fx.burst(col, x, y, d, 5, c=(255, 240, 170), n=16, R=190)
        fx.flash(col, d, .2, (255, 200, 120), .5)
    for tb, g in ctl.STEPS:
        d = t - tb
        if 0 <= d < .5:
            x, y = P(104, 0, 0)
            fx.shock(col, x, y, d, c=(255, 190, 100), R=90 + 130 * g, dur=.5)
            fx.burst(col, x, y, d, int(g * 9), c=(255, 230, 150), n=12, R=60 + 90 * g)
            if g == 1:
                fx.flash(col, d, .16, (255, 235, 210), .5)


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


def effects(col, t, cam):
    if ctl.scene(t) == 'mech':
        for t0, t1, txt, wp, off in ctl.LABELS:
            if 0 <= t - t0 < .5:
                ax, ay = anchor(cam, wp, t)
                fx.burst(col, ax * K, ay * K, t - t0, len(txt) * 7, c=(255, 240, 190), n=7, R=36)
        if t >= ctl.STEPS[1][0]:
            fx.speed_lines(col, t, ctl.throttle(t) * .7, n=34, y1=H, c=(150, 210, 255))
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
    """motor boyunca basınç ve sıcaklık grafiği + imleç"""
    a = ctl.ramp(t, 5.6, 6.2)
    if a <= 0:
        return None
    dy = int((1 - a) * 130)
    y0, y1 = PY0 + dy, PY1 + dy
    d.rectangle([PX0 - 6, y0 - 26, PX1 + 6, y1 + 8], fill=(14, 12, 44), outline=(110, 150, 255), width=2)
    X = lambda x: PX0 + (x + 8) / 114 * (PX1 - PX0)
    cx = ctl.cursor(t)
    for x in (12, 28.5, 52, 66, 90):
        for yy in range(y0, y1, 6):
            d.line([X(x), yy, X(x), yy + 2], fill=(70, 80, 150))
    xs = np.arange(PX0, PX1 + 1, 2)
    ex = (xs - PX0) / (PX1 - PX0) * 114 - 8
    pv = np.sqrt(ctl.P_TAB(ex) / 42)
    tv = ctl.temp(ex, t) / 1700
    for v, c in ((pv, (80, 220, 255)), (tv, (255, 130, 50))):
        for i, xx in enumerate(xs):
            yy = int(y1 - v[i] * (y1 - y0 - 2))
            on = ex[i] <= cx
            if on:
                d.rectangle([xx, yy, xx + 1, y1], fill=c + (45,))
        pts = [(int(xx), int(y1 - q * (y1 - y0 - 2))) for xx, q in zip(xs, v)]
        d.line(pts, fill=tuple(int(q * .45) for q in c), width=2)
        on = [p for p, e in zip(pts, ex) if e <= cx]
        if len(on) > 1:
            d.line(on, fill=c, width=2)
    c0 = X(ctl.clamp(cx, -8, 106))
    d.line([c0, y0 - 2, c0, y1], fill=(255, 255, 255), width=1)
    d.rectangle([c0 - 2, y0 - 4, c0 + 2, y0], fill=(255, 255, 255))
    M.text(d, (PX0, y0 - 19), 'BASINÇ %d BAR' % round(float(ctl.P_TAB(cx))), M.F8, (120, 230, 255))
    s = 'SICAKLIK %d C' % (round(float(ctl.temp(cx, t)) / 10) * 10)
    w, _ = M.tsize(s, M.F8)
    M.text(d, (PX1 - w, y0 - 19), s, M.F8, (255, 170, 90))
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
    hot = lab in ('DEVİR ARTIYOR!', 'TAM GAZ') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if hot else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ctl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(20, 26, 90), outline=(120, 170, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (210, 230, 255))
    g = ctl.throttle(t)
    for j in range(10):
        on = j < round(g * 10)
        c = ((90, 230, 255) if j < 5 else (255, 210, 60) if j < 8 else (255, 80, 110)) if on else (40, 44, 90)
        h = 4 + int(j * .7) + (int(4 * k) if on else 0)
        d.rectangle([302 + j * 5, 48 - h, 305 + j * 5, 48], fill=c)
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
    for tb, txt, ln in ctl.POPS:
        dd = t - tb
        if 0 <= dd < ln:
            key = ('pop', txt)
            if key not in M._cache:
                s_ = Image.new('RGBA', (230, 50), (0, 0, 0, 0))
                M.text(ImageDraw.Draw(s_), (6, 6), txt, M.F32, (255, 255, 255), stroke_width=4, stroke_fill=M.OUT)
                M._cache[key] = s_
            M.paste_scaled(im, M._cache[key], 200, 470 - dd * 20, M.pop_scale(dd) * (1 + .15 * k))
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
