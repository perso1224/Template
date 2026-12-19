# -*- coding: utf-8 -*-
"""Küçük görüntü efektleri: ışıma (bloom), doygunluk, vinyet, parıltı, şok halkası,
hız çizgileri, toz, ışık izi. Hepsi 360x640 float RGB dizisi üzerinde çalışır."""
import math

import numpy as np

H, W = 640, 360
_ys, _xs = np.mgrid[0:H, 0:W].astype(np.float32)
_v = ((_xs - W / 2) / (W * 0.75)) ** 2 + ((_ys - H / 2) / (H * 0.75)) ** 2
VIGN = np.clip(1.0 - 0.55 * _v, 0.55, 1.0)[..., None]


def hsh(*a):
    v = 0
    for x in a:
        v = (v * 1103515245 + int(x) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 1274126177) & 0xFFFFFFFF
    v ^= v >> 16
    return (v & 0xFFFF) / 65535.0


def saturate(col, k=1.3, contrast=1.06):
    g = col.mean(axis=2, keepdims=True)
    col = g + (col - g) * k
    return (col - 128) * contrast + 128


def bloom(col, thr=175, amt=0.55):
    b = np.clip(col - thr, 0, None)
    s = b.reshape(H // 4, 4, W // 4, 4, 3).mean(axis=(1, 3))
    for _ in range(2):  # kutu bulanıklığı
        s = (s + np.roll(s, 1, 0) + np.roll(s, -1, 0) + np.roll(s, 1, 1) + np.roll(s, -1, 1)) / 5
    up = np.repeat(np.repeat(s, 4, 0), 4, 1)
    return col + up * amt * 2.2


def finish(col):
    col = saturate(col)
    col = bloom(col)
    col = col * VIGN
    return np.clip(col, 0, 255)


def blend(col, mask, c, a):
    if not mask.any():
        return
    col[mask] = col[mask] * (1 - a) + np.asarray(c, np.float32) * a


def ring(col, x, y, r, c, a=1.0, w=2.0):
    m = np.abs(np.hypot(_xs - x, _ys - y) - r) < w
    blend(col, m, c, a)


def disc_glow(col, x, y, r, c, a=0.6):
    d = np.hypot(_xs - x, _ys - y)
    k = np.clip(1 - d / r, 0, 1) ** 2 * a
    col += (np.asarray(c, np.float32) - col) * k[..., None] * 0.0 + np.asarray(c, np.float32) * k[..., None] * 0.6


def star(col, x, y, s, c):
    """4 kollu piksel yıldız"""
    x, y = int(x), int(y)
    s = int(s)
    for k in range(-s, s + 1):
        for (px, py) in ((x + k, y), (x, y + k)):
            if 0 <= px < W and 0 <= py < H:
                f = 1 - abs(k) / (s + 1)
                col[py, px] = col[py, px] * (1 - f) + np.asarray(c) * f
    if s >= 2:
        for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            px, py = x + dx, y + dy
            if 0 <= px < W and 0 <= py < H:
                col[py, px] = col[py, px] * 0.5 + np.asarray(c) * 0.5


def burst(col, x, y, age, seed, c=(255, 240, 140), n=8, R=40):
    """parıltı patlaması: yıldızlar dışa doğru saçılır"""
    if not (0 <= age < 0.5):
        return
    q = age / 0.5
    for k in range(n):
        a = 2 * math.pi * (k / n + hsh(seed, k) * 0.2)
        r = R * (0.3 + 0.7 * (1 - (1 - q) ** 2)) * (0.6 + 0.4 * hsh(seed, k, 2))
        s = max(0, int(3 * (1 - q) + 0.5))
        star(col, x + r * math.cos(a), y + r * math.sin(a), s, c)


def shock(col, x, y, age, c=(120, 240, 255), R=70, dur=0.45):
    if 0 <= age < dur:
        q = age / dur
        ring(col, x, y, R * (1 - (1 - q) ** 3), c, (1 - q) * 0.9, 2.5 * (1 - q) + 0.8)


def flash(col, age, dur=0.18, c=(255, 255, 255), a=0.7):
    if 0 <= age < dur:
        col[:] = col * (1 - a * (1 - age / dur)) + np.asarray(c, np.float32) * a * (1 - age / dur)


def speed_lines(col, t, amt, c=(255, 255, 255), y0=40, y1=640, n=26):
    if amt <= 0.01:
        return
    for k in range(n):
        sp = 900 + 900 * hsh(k, 1)
        L = 30 + 70 * hsh(k, 2)
        y = int(y0 + (y1 - y0) * hsh(k, 3))
        x = W + L - ((t * sp + hsh(k, 4) * 2000) % (W + 2 * L))
        a = amt * (0.25 + 0.5 * hsh(k, 5))
        xa, xb = int(max(0, x)), int(min(W, x + L))
        if xa < xb and 0 <= y < H:
            ramp_ = np.linspace(a, 0, xb - xa)[:, None]
            col[y, xa:xb] = col[y, xa:xb] * (1 - ramp_) + np.asarray(c) * ramp_


def dust(col, x, y, t, rate=1.0, n=26):
    if rate <= 0.01:
        return
    for k in range(n):
        age = (t * 2.2 * rate + k / n) % 1.0
        px = x - age * 110 * (0.6 + 0.6 * hsh(k, 1))
        py = y - age * 30 * hsh(k, 2) - 4 * math.sin(age * 3)
        s = 2 if age < 0.5 else 1
        c = (255, 200, 120) if k % 3 else (255, 150, 190)
        a = (1 - age) * 0.85
        xi, yi = int(px), int(py)
        if 0 <= xi < W - s and 0 <= yi < H - s:
            col[yi:yi + s, xi:xi + s] = col[yi:yi + s, xi:xi + s] * (1 - a) + np.asarray(c) * a


def trail(col, pts, c=(255, 80, 200)):
    n = len(pts)
    for j, (x, y) in enumerate(pts):
        a = (1 - j / n) * 0.8
        s = 3 if j < n / 3 else 2
        xi, yi = int(x) - 1, int(y) - 1
        if 0 <= xi < W - s and 0 <= yi < H - s:
            col[yi:yi + s, xi:xi + s] = col[yi:yi + s, xi:xi + s] * (1 - a) + np.asarray(c) * a


def twinkles(col, t, n=40, y1=640, c=(255, 255, 255)):
    for k in range(n):
        x = hsh(k, 11) * W
        y = hsh(k, 12) * y1
        ph = (t * (0.6 + hsh(k, 13)) + hsh(k, 14)) % 1.0
        if ph < 0.35:
            star(col, x, y, 2 if ph < 0.18 else 1, c)
