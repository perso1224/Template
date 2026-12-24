# -*- coding: utf-8 -*-
"""Hızlı (numba) yazılımsal rasterizer: iki yüzlü üçgenler, parça başına kesit düzlemi, derinlik testli parçacıklar."""
import math

import numpy as np
from numba import njit

LIGHT = np.array([-0.45, 0.70, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
LEVELS = np.array([0.42, 0.58, 0.74, 0.88, 1.0, 1.12], np.float32)


@njit(cache=True)
def _raster(X, Y, D, WZ, C, oid, cut, col, zb, idb):
    H, W = zb.shape
    for i in range(X.shape[0]):
        x0, x1, x2 = X[i]
        y0, y1, y2 = Y[i]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        ax = max(0, int(math.floor(min(x0, x1, x2))))
        bx = min(W - 1, int(math.ceil(max(x0, x1, x2))))
        ay = max(0, int(math.floor(min(y0, y1, y2))))
        by = min(H - 1, int(math.ceil(max(y0, y1, y2))))
        for py in range(ay, by + 1):
            fy = py + 0.5
            for px in range(ax, bx + 1):
                fx = px + 0.5
                w0 = ((x1 - fx) * (y2 - fy) - (x2 - fx) * (y1 - fy)) / ar
                w1 = ((x2 - fx) * (y0 - fy) - (x0 - fx) * (y2 - fy)) / ar
                w2 = 1 - w0 - w1
                if w0 < -1e-5 or w1 < -1e-5 or w2 < -1e-5:
                    continue
                d = w0 * D[i, 0] + w1 * D[i, 1] + w2 * D[i, 2]
                if d <= zb[py, px]:
                    continue
                if w0 * WZ[i, 0] + w1 * WZ[i, 1] + w2 * WZ[i, 2] > cut[i]:
                    continue
                zb[py, px] = d
                idb[py, px] = oid[i]
                col[py, px, 0] = C[i, 0]
                col[py, px, 1] = C[i, 1]
                col[py, px, 2] = C[i, 2]


@njit(cache=True)
def _points(X, Y, D, C, A, r, col, zb):
    H, W = zb.shape
    for i in range(X.shape[0]):
        x, y = int(X[i]), int(Y[i])
        a = A[i]
        for py in range(max(0, y), min(H, y + r)):
            for px in range(max(0, x), min(W, x + r)):
                if D[i] > zb[py, px]:
                    for c in range(3):
                        col[py, px, c] = col[py, px, c] * (1 - a) + C[i, c] * a


@njit(cache=True)
def _edges(col, idb, zb):
    H, W = zb.shape
    out = col.copy()
    for y in range(H - 1):
        for x in range(W - 1):
            a = idb[y, x]
            for b in (idb[y, x + 1], idb[y + 1, x]):
                if a != b:
                    # aynı kademenin palaları arasında yumuşak, parçalar arasında koyu kontur
                    k = 0.5 if (a >= 1000 and b >= 1000 and a // 1000 == b // 1000) else 0.13
                    for c in range(3):
                        out[y, x, c] = min(out[y, x, c], col[y, x, c] * k + (6, 4, 14)[c])
    return out


class Scene:
    def __init__(self):
        self.p = []

    def add(self, T, N, color, oid, cut=1e9, flat=False):
        n = len(T)
        self.p.append((T, N, np.broadcast_to(np.asarray(color, np.float32), (n, 3)),
                       np.broadcast_to(np.asarray(oid, np.int64), (n,)), np.full(n, cut, np.float64),
                       np.full(n, flat)))


def render(sc, cam, bg, caps=()):
    H, W = cam.H, cam.W
    col = bg.astype(np.float32).copy()
    zb = np.full((H, W), -1e9, np.float64)
    idb = np.zeros((H, W), np.int64)
    if sc.p:
        T, N, C, O, K, F = (np.concatenate(a) for a in zip(*sc.p))
        V = (T - cam.t) @ cam.R.T
        nv = N @ cam.R.T
        back = nv[:, 2] < 0
        Nw = np.where(back[:, None], -N, N)
        lam = np.clip(Nw @ LIGHT, 0, 1)
        lv = np.minimum(5, ((0.24 + 0.8 * lam) * 6).astype(int))
        c = C * LEVELS[lv][:, None]
        c = np.where((lv == 5)[:, None], c * 0.86 + 36, c)
        c = np.where(back[:, None], c * 0.85, c)
        c = np.where(F[:, None], C, c).astype(np.float32)
        _raster(cam.ox + V[..., 0] * cam.s, cam.oy - V[..., 1] * cam.s, V[..., 2], T[..., 2], c, O, K, col, zb, idb)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    vx = (xs + 0.5 - cam.ox) / cam.s
    vy = (cam.oy - ys - 0.5) / cam.s
    R = cam.R
    for pz, fn in caps:
        vz = (pz - cam.t[2] - R[0, 2] * vx - R[1, 2] * vy) / R[2, 2]
        wx = cam.t[0] + R[0, 0] * vx + R[1, 0] * vy + R[2, 0] * vz
        wy = cam.t[1] + R[0, 1] * vx + R[1, 1] * vy + R[2, 1] * vz
        cid, cc = fn(wx, wy, pz)
        m = (cid > 0) & (vz > zb - 1e-3)
        zb[m] = vz[m]
        col[m] = cc[m]
        idb[m] = cid[m]
    return _edges(col, idb, zb), zb


def points(col, zb, cam, P, C, A, r):
    if len(P) == 0:
        return
    V = (P - cam.t) @ cam.R.T
    _points(cam.ox + V[:, 0] * cam.s, cam.oy - V[:, 1] * cam.s, V[:, 2], np.asarray(C, np.float32),
            np.asarray(A, np.float32), int(r), col, zb)


# ---------------------------------------------------------------------------- meshler
def _nrm(T):
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    L = np.linalg.norm(N, axis=1)
    ok = L > 1e-9
    return T[ok], N[ok] / L[ok][:, None], ok


def orient(T, N, ref):
    """normaller ref noktasından dışa baksın"""
    s = ((T.mean(1) - ref) * N).sum(1) < 0
    N = N.copy()
    N[s] *= -1
    return T, N


def revolve(prof, n=56, ang=0.0):
    """x ekseni etrafında döndürülen (x, r) profili; normal dışa (eksenden uzağa)"""
    th = ang + np.arange(n + 1) * 2 * math.pi / n
    P = np.array(prof, float)
    G = np.stack([np.repeat(P[:, :1], n + 1, 1), P[:, 1:] * np.cos(th), P[:, 1:] * np.sin(th)], -1)
    a, b, c, d = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]
    T = np.concatenate([np.stack([a, b, c], -2).reshape(-1, 3, 3), np.stack([a, c, d], -2).reshape(-1, 3, 3)])
    T, N, _ = _nrm(T)
    m = T.mean(1)
    ref = np.stack([m[:, 0], 0 * m[:, 0], 0 * m[:, 0]], 1)
    s = ((m - ref) * N).sum(1) < 0
    N[s] *= -1
    return T, N


def box(x0, x1, y0, y1, z0, z1):
    c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    return hexa(c)


def hexa(c):
    """8 köşe (x,y,z ikili sırada)"""
    f = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    T = np.array([[c[a], c[b], c[d]] for a, b, d, e in f] + [[c[a], c[d], c[e]] for a, b, d, e in f])
    T, N, _ = _nrm(T)
    return orient(T, N, c.mean(0))


class Blades:
    """bir kademe pala: kavisli ve burgulu ince yüzeyler, (x, r, açı) olarak saklanır"""

    def __init__(self, x, chord, r0, r1, n, st0, st1, camber=0.12, spin=1, nu=4, nv=4):
        u = np.linspace(-0.5, 0.5, nu + 1)
        v = np.linspace(0, 1, nv + 1)
        U, Vv = np.meshgrid(u, v)
        st = np.radians(st0 + (st1 - st0) * Vv) * spin
        cb = camber * chord * (0.25 - U ** 2) * 4 * spin
        ax = x + chord * U * np.cos(st) - cb * np.sin(st)
        r0_, r1_ = (np.array([f(q) for q in ax.ravel()]).reshape(ax.shape) if callable(f) else np.full(ax.shape, f)
                    for f in (r0, r1))
        R = r0_ + (r1_ - r0_) * Vv
        tg = (chord * U * np.sin(st) + cb * np.cos(st)) / R
        idx = np.arange(U.size).reshape(U.shape)
        a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
        F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
        self.vm = np.tile(Vv.ravel()[F].mean(1), n)
        self.um = np.tile(U.ravel()[F].mean(1), n)
        self.X = np.tile(ax.ravel()[F], (n, 1))
        self.R = np.tile(R.ravel()[F], (n, 1))
        self.TH = (tg.ravel()[F][None] + (np.arange(n) * 2 * math.pi / n)[:, None, None]).reshape(-1, 3)
        self.bl = np.repeat(np.arange(n), len(F))

    def mesh(self, ang):
        th = self.TH + ang
        T = np.stack([self.X, self.R * np.cos(th), self.R * np.sin(th)], -1)
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
        return T, N
