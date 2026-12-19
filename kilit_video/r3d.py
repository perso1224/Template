# -*- coding: utf-8 -*-
"""Küçük bir yazılımsal 3B rasterleştirici: ortografik kamera, z-tamponu,
toon (bantlı) gölgeleme, kesit düzlemi, nesne konturları. Piksel-art görünüm için."""
import math

import numpy as np

LIGHT = np.array([-0.45, 0.78, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
OUTLINE = np.array([14, 14, 30], np.float32)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


# ---------------------------------------------------------------------------- meshler
def _quad(a, b, c, d):
    return [[a, b, c], [a, c, d]]


def box(x0, x1, y0, y1, z0, z1):
    p = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
    T, N = [], []
    faces = [
        ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (-1, 0, 0)),
        ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), (1, 0, 0)),
        ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0), (0, -1, 0)),
        ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 1, 0)),
        ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, -1)),
        ((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)),
    ]
    for a, b, c, d, n in faces:
        for tri in _quad(p(*a), p(*b), p(*c), p(*d)):
            T.append(tri)
            N.append(n)
    return np.array(T, float), np.array(N, float)


def cyl_y(cx, cz, r, y0, y1, n=14, tip=0.0):
    """y ekseni boyunca silindir; tip>0 ise altta koni uç"""
    T, N = [], []
    ang = [2 * math.pi * k / n for k in range(n + 1)]
    yb = y0 + tip
    for a0, a1 in zip(ang, ang[1:]):
        p0 = (cx + r * math.cos(a0), cz + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cz + r * math.sin(a1))
        am = (a0 + a1) / 2
        nr = (math.cos(am), 0, math.sin(am))
        for tri in _quad((p0[0], yb, p0[1]), (p1[0], yb, p1[1]), (p1[0], y1, p1[1]), (p0[0], y1, p0[1])):
            T.append(tri)
            N.append(nr)
        T.append([(cx, y1, cz), (p0[0], y1, p0[1]), (p1[0], y1, p1[1])])
        N.append((0, 1, 0))
        if tip > 0:
            T.append([(cx, y0, cz), (p0[0], yb, p0[1]), (p1[0], yb, p1[1])])
            k = r / math.hypot(r, tip)
            N.append((math.cos(am) * (1 - k), -k, math.sin(am) * (1 - k)))
        else:
            T.append([(cx, y0, cz), (p0[0], y0, p0[1]), (p1[0], y0, p1[1])])
            N.append((0, -1, 0))
    return np.array(T, float), np.array(N, float)


def cyl_x(cy, cz, r, x0, x1, n=24, caps=True):
    T, N = [], []
    ang = [2 * math.pi * k / n for k in range(n + 1)]
    for a0, a1 in zip(ang, ang[1:]):
        p0 = (cy + r * math.cos(a0), cz + r * math.sin(a0))
        p1 = (cy + r * math.cos(a1), cz + r * math.sin(a1))
        am = (a0 + a1) / 2
        nr = (0, math.cos(am), math.sin(am))
        for tri in _quad((x0, p0[0], p0[1]), (x1, p0[0], p0[1]), (x1, p1[0], p1[1]), (x0, p1[0], p1[1])):
            T.append(tri)
            N.append(nr)
        if caps:
            T.append([(x1, cy, cz), (x1, p0[0], p0[1]), (x1, p1[0], p1[1])])
            N.append((1, 0, 0))
            T.append([(x0, cy, cz), (x0, p0[0], p0[1]), (x0, p1[0], p1[1])])
            N.append((-1, 0, 0))
    return np.array(T, float), np.array(N, float)


def cyl_z(cx, cy, r, z0, z1, n=24):
    T, N = cyl_x(cx, cy, r, z0, z1, n)
    # (x,y,z) <- (y,z,x) eksen değiştir: x ekseni silindiri z eksenine çevir
    perm = [1, 2, 0]
    T = T[..., perm]
    N = N[..., perm]
    return T, N


def extrude(rings, z0, z1):
    """çokgen (delikli olabilir) z boyunca ekstrüzyon. Ön/arka yüzler maske ile."""
    T, N = [], []
    for ring in rings:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        sgn = 1 if area > 0 else -1
        for a, b in zip(ring, ring[1:] + ring[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            n = (dy / L * sgn, -dx / L * sgn, 0)
            for tri in _quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)):
                T.append(tri)
                N.append(n)
    xs = [p[0] for p in rings[0]]
    ys = [p[1] for p in rings[0]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    caps = []
    for z, nz in ((z1, 1), (z0, -1)):
        for tri in _quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)):
            caps.append((tri, (0, 0, nz)))
    return (np.array(T, float), np.array(N, float)), (np.array([c[0] for c in caps], float),
                                                     np.array([c[1] for c in caps], float))


def poly_mask(rings):
    """çift-tek kuralı ile çokgen içi testi (vektörel)"""
    edges = []
    for ring in rings:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            edges.append((a[0], a[1], b[0], b[1]))
    E = np.array(edges)

    def f(u, v):
        inside = np.zeros(u.shape, bool)
        for x0, y0, x1, y1 in E:
            c = ((y0 > v) != (y1 > v))
            with np.errstate(divide='ignore', invalid='ignore'):
                xi = x0 + (v - y0) * (x1 - x0) / (y1 - y0)
            inside ^= c & (u < xi)
        return inside
    return f


# ---------------------------------------------------------------------------- sahne
class Scene:
    def __init__(self):
        self.items = []

    def add(self, mesh, color, oid, M=None, T=None, cut=False, inner=False, uvmask=None, flat=False):
        tris, nrm = mesh
        if M is not None:
            tris = tris @ M.T
            nrm = nrm @ M.T
        if T is not None:
            tris = tris + np.asarray(T, float)
        self.items.append(dict(tris=tris, nrm=nrm, col=np.array(color, np.float32), oid=oid, cut=cut,
                               inner=inner, uvmask=uvmask, M=M, T=T, flat=flat))


LEVELS = np.array([0.56, 0.72, 0.86, 1.0, 1.1], np.float32)


def shade(col, lam):
    i = min(len(LEVELS) - 1, int(lam * len(LEVELS)))
    c = col * LEVELS[i]
    if i == len(LEVELS) - 1:
        c = c * 0.85 + 255 * 0.15
    return np.clip(c, 0, 255)


class Camera:
    def __init__(self, target, yaw, pitch, s, W, H, oy=None):
        self.R = rot_x(math.radians(pitch)) @ rot_y(math.radians(yaw))
        self.t = np.asarray(target, float)
        self.s = s
        self.W, self.H = W, H
        self.ox = W / 2
        self.oy = oy if oy is not None else H / 2

    def proj(self, P):
        V = (np.asarray(P, float) - self.t) @ self.R.T
        return self.ox + V[..., 0] * self.s, self.oy - V[..., 1] * self.s, V[..., 2]


def render(scene, cam, bg, cut_z=None, caps=None):
    """caps: fonksiyon(x,y) -> (id dizisi 0=yok, renk dizisi) kesit düzlemi z=cut_z için"""
    W, H = cam.W, cam.H
    zb = np.full((H, W), -1e9, np.float32)
    col = bg.astype(np.float32).copy()
    idb = np.zeros((H, W), np.int32)
    R = cam.R
    for it in scene.items:
        T = it['tris']
        if len(T) == 0:
            continue
        V = (T - cam.t) @ R.T
        SX = cam.ox + V[..., 0] * cam.s
        SY = cam.oy - V[..., 1] * cam.s
        DZ = V[..., 2]
        nv = it['nrm'] @ R.T
        nn = np.linalg.norm(it['nrm'], axis=1, keepdims=True) + 1e-9
        lam = np.clip((it['nrm'] / nn) @ LIGHT, 0, 1)
        lam = 0.15 + 0.85 * lam
        um = it['uvmask']
        if um is not None:
            Minv = np.linalg.inv(it['M']) if it['M'] is not None else np.eye(3)
            Tl = (T - (np.asarray(it['T']) if it['T'] is not None else 0)) @ Minv.T
        for i in range(len(T)):
            face = nv[i, 2] > 1e-6
            if it['inner']:
                if face:
                    continue
                c = shade(it['col'], np.clip(0.15 + 0.85 * max(0, -float((it['nrm'][i] / nn[i]) @ LIGHT)), 0, 1))
            else:
                if not face:
                    continue
                c = it['col'] if it['flat'] else shade(it['col'], lam[i])
            xs, ys = SX[i], SY[i]
            x0 = max(0, int(math.floor(xs.min())))
            x1 = min(W - 1, int(math.ceil(xs.max())))
            y0 = max(0, int(math.floor(ys.min())))
            y1 = min(H - 1, int(math.ceil(ys.max())))
            if x0 > x1 or y0 > y1:
                continue
            area = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
            if abs(area) < 1e-9:
                continue
            px = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
            py = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
            w0 = ((xs[1] - px) * (ys[2] - py) - (xs[2] - px) * (ys[1] - py)) / area
            w1 = ((xs[2] - px) * (ys[0] - py) - (xs[0] - px) * (ys[2] - py)) / area
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not m.any():
                continue
            d = w0 * DZ[i, 0] + w1 * DZ[i, 1] + w2 * DZ[i, 2]
            if cut_z is not None and (it['cut'] or it['inner']):
                wz = w0 * T[i, 0, 2] + w1 * T[i, 1, 2] + w2 * T[i, 2, 2]
                m &= wz <= cut_z + 1e-3
            if um is not None:
                fn, ax = um
                u = w0 * Tl[i, 0, ax[0]] + w1 * Tl[i, 1, ax[0]] + w2 * Tl[i, 2, ax[0]]
                v = w0 * Tl[i, 0, ax[1]] + w1 * Tl[i, 1, ax[1]] + w2 * Tl[i, 2, ax[1]]
                m &= fn(u, v)
            zs = zb[y0:y1 + 1, x0:x1 + 1]
            m &= d > zs
            if not m.any():
                continue
            zs[m] = d[m]
            col[y0:y1 + 1, x0:x1 + 1][m] = c
            idb[y0:y1 + 1, x0:x1 + 1][m] = it['oid']
    # --- kesit düzlemi kapakları
    if caps is not None and cut_z is not None:
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        vx = (xs + 0.5 - cam.ox) / cam.s
        vy = (cam.oy - ys - 0.5) / cam.s
        # dünya p = t + R^T v ;  p.z = cut_z
        vz = (cut_z - cam.t[2] - R[0, 2] * vx - R[1, 2] * vy) / R[2, 2]
        wx = cam.t[0] + R[0, 0] * vx + R[1, 0] * vy + R[2, 0] * vz
        wy = cam.t[1] + R[0, 1] * vx + R[1, 1] * vy + R[2, 1] * vz
        cid, ccol = caps(wx, wy)
        m = (cid > 0) & (vz > zb - 1e-3)
        zb[m] = vz[m]
        col[m] = ccol[m]
        idb[m] = cid[m]
    # --- konturlar
    e = np.zeros((H, W), bool)
    e[:, :-1] |= idb[:, :-1] != idb[:, 1:]
    e[:-1, :] |= idb[:-1, :] != idb[1:, :]
    col[e] = OUTLINE
    return col, zb, idb
