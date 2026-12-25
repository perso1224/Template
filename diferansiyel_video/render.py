# -*- coding: utf-8 -*-
"""'Diferansiyel nasıl çalışır?' — görüntüyü Blendy çizer (grab.mjs, 540x960), burada piksel tarzı, efekt ve yazı eklenir (x2), yazılar 360x640 (x3) -> 1080x1920."""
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
sys.path.append(os.path.join(HERE, '..', 'ucak_motoru_video'))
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

_kj = json.load(open(os.path.join(HERE, 'kicks.json')))
KICKS, KSTR = np.array(_kj['kicks']), np.array(_kj['strength'])


def kick(t, tau=0.12):
    i = np.searchsorted(KICKS, t + 1e-4) - 1
    return float(KSTR[i] * math.exp(-(t - KICKS[i]) / tau)) if i >= 0 else 0.0


BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAYM = BAY[_ys.astype(int) % 4, _xs.astype(int) % 4]


class PCam:
    """Blendy'nin perspektif kamerası (45°)"""

    def __init__(self, pos, tg):
        self.p = np.array(pos, float)
        f = np.array(tg, float) - self.p
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.s = H / 2 / math.tan(math.radians(22.5))

    def proj(self, P):
        v = np.asarray(P, float) - self.p
        z = v @ self.f
        return W / 2 + v @ self.r * self.s / z, H / 2 - v @ self.u * self.s / z, z


ART = os.environ.get('ART', '')
_g = (_ys / H)[..., None]
BG = (np.array([26, 22, 104]) * (1 - _g) + np.array([120, 34, 140]) * _g).astype(np.float32)
SKY = (np.array([70, 190, 255]) * (1 - _g) + np.array([190, 240, 255]) * _g).astype(np.float32)


def backdrop(t, kind):
    if kind == 'araba':
        return SKY.copy()
    bg = BG.copy()
    k = kick(t, .18)
    g = 45
    m = ((_xs + t * 14) % g < 2) | ((_ys + t * 8) % g < 2)
    bg[m] += np.array([26, 26, 60], np.float32) * (.6 + .8 * k)
    for i in range(3):
        r = 180 + 110 * i + 16 * k
        fx.ring(bg, W / 2, H / 2, r, (110, 90, 255), .22, 3)
    if ctl.ICE - .4 < t < ctl.ALL:
        bg += (np.array([10, 60, 130], np.float32) - bg) * .45 * ctl.ice(t)
    fx.twinkles(bg, t, n=40, y1=H, c=(255, 240, 200))
    return bg


def layer3(t, kind):
    """Blendy karesi -> kontur + dışa vurum"""
    i = int(round(t * ctl.FPS))
    col = np.asarray(Image.open('%s/%s_%d.png' % (ART, kind, i)).convert('RGB')).astype(np.float32)
    n = np.asarray(Image.open('%s/%s_%dn.png' % (ART, kind, i)).convert('RGB')).astype(np.int16)
    n = n.copy()
    for ax in (0, 1):                               # komşu yüzler arası tek piksellik çatlakları kapat
        a, b = np.roll(n, 1, ax), np.roll(n, -1, ax)
        m = (a[..., 2] == b[..., 2]) & (n[..., 2] != a[..., 2]) & (np.abs(a - b).max(-1) < 12)
        n[m] = a[m]
        col = np.where(m[..., None], (np.roll(col, 1, ax) + np.roll(col, -1, ax)) / 2, col)
    ids = n[..., 2]
    col = np.where((ids == 0)[..., None], backdrop(t, kind), col * 1.12 + 6)
    edge = np.zeros(ids.shape, bool)
    crease = np.zeros(ids.shape, bool)
    for ax in (0, 1):
        s = np.roll(n, 1, ax)
        d = s[..., 2] != ids
        edge |= d
        crease |= ~d & (np.abs(s[..., :2] - n[..., :2]).max(-1) > 46)
    edge[0] = edge[:, 0] = crease[0] = crease[:, 0] = False
    col[crease] = col[crease] * .62
    col[edge] = col[edge] * .18 + np.array([16, 8, 44], np.float32) * .82
    return col


def cams(t, kind):
    return PCam(*ctl.cam(t, kind))


def art(t):
    sc = ctl.scene(t)
    if sc == 'desk':
        return layer3(t, 'araba'), cams(t, 'araba')
    if sc == 'mech':
        return layer3(t, 'dif'), cams(t, 'dif')
    q = ctl.ramp(t, ctl.T_IN0 + .3, ctl.T_IN1 - .05) if sc == 'trans_in' else 1 - ctl.ramp(t, ctl.T_OUT0 + .1, ctl.T_OUT1 - .3)
    a, b = layer3(t, 'araba'), layer3(t, 'dif')
    return np.where((BAYM < q)[..., None], b, a), cams(t, 'dif')


def anchor(cam, wp, t):
    p = wp(t) if callable(wp) else wp
    ax, ay, _ = cam.proj(np.asarray(p, float))
    return float(ax) / K, float(ay) / K


def effects(col, t, cam):
    k = kick(t, .09)
    P = lambda *p: tuple(float(v) for v in cam.proj(p)[:2])
    sc = ctl.scene(t)
    if sc == 'desk':
        for s in (-1.7, 1.7):                       # egzoz/toz ve hız
            x, y = P(s, .1, -3.0)
            for j in range(9):
                age = (t * 2.4 + j / 9 + (s > 0) * .05) % 1
                px, py = x + (fx.hsh(j, 3) - .5) * 26 * (1 + age), y + age * 46
                r = int(2 + 3 * (1 - age))
                fx.blend(col, (np.abs(_xs - px) < r) & (np.abs(_ys - py) < r), (255, 240, 210), .55 * (1 - age))
        fx.speed_lines(col, t, .35, n=14)
        return
    if sc != 'mech':
        fx.flash(col, abs(t - (ctl.T_IN0 + .62 if sc == 'trans_in' else ctl.T_OUT0 + .4)), .2, (255, 230, 160), .5)
        return
    if 18.4 < t < 25:                               # diş temasında parıltı
        x, y = P(-.1, .1, 1.5)
        if k > .3:
            fx.star(col, x, y, 5 * k, (255, 255, 220))
    i = ctl.ice(t)
    if i > 0:                                       # buzda patinaj: kar tozu
        x, y = P(-3.5, -1.45, -.6)
        for j in range(26):
            age = (t * 2.2 + fx.hsh(j, 1)) % 1
            a = 2.4 + 1.0 * fx.hsh(j, 2)
            r = age * (60 + 90 * fx.hsh(j, 4))
            px, py = x + r * math.cos(a) * 1.0, y - r * math.sin(a) * .8 + 50 * age * age
            fx.blend(col, (np.abs(_xs - px) < 2.5) & (np.abs(_ys - py) < 2.5), (225, 255, 255), .9 * (1 - age) * i)
    for tb, p, c, R in [(ctl.TURN, (0, 0, 0), (255, 200, 90), 330), (ctl.ICE, (-3.5, 0, 0), (150, 245, 255), 260)] + \
            [(s, (3.5 if j % 2 else -3.5, 0, 0), (120, 255, 90) if j % 2 == 0 else (60, 220, 255), 150) for j, s in enumerate(ctl.SWAPS)]:
        d = t - tb
        if 0 <= d < .55:
            x, y = P(*p)
            fx.shock(col, x, y, d, c=c, R=R, dur=.55)
            fx.burst(col, x, y, d, int(tb * 7), c=c, n=12, R=R * .7)
            fx.flash(col, d, .12, c, .25)


TW_, TH_ = 360, 640
PX0, PX1, PY0, PY1 = 18, 342, 536, 596


def num(v):
    return ('%.1f' % v).replace('.', ',')


def panel(im, d, t):
    """alttaki göstergeler: yol farkı, tur sayacı, devirler"""
    def vis(a, b):
        return ctl.ramp(t, a, a + .5) * (1 - ctl.ramp(t, b - .4, b))
    CY, LI, PU, PI, GO = (40, 215, 255), (110, 245, 80), (150, 110, 255), (255, 70, 145), (255, 195, 50)
    if t < 10:
        a = vis(3.9, 9.9)
        q = min(1.0, max(0.0, (t - 4.4) / 3.6))
        rows = [('İÇ TEKERİN YOLU', 8.2 * q, 'M', CY, 10.6), ('DIŞ TEKERİN YOLU', 10.6 * q, 'M', LI, 10.6)]
    elif t < 25:
        a = vis(18.8, 24.9)
        c = ctl.phases(t)[0] - ctl.phases(19.2)[0] if t > 19.2 else 0
        rows = [('ŞAFT', 4 * c / 2 / math.pi, 'TUR', PI, 4.6), ('AYNA DİŞLİ', c / 2 / math.pi, 'TUR', GO, 4.6)]
    else:
        a = vis(25.4, 47.0)
        w = 400 * ctl.wc(t) / 1.25
        e = ctl.dd(t)
        rows = [('İÇ TEKER' if t < ctl.ICE - .5 else 'SOL TEKER', w * (1 - e), '', CY, 1000), ('KAFES', w, '', PU, 1000),
                ('DIŞ TEKER' if t < ctl.ICE - .5 else 'SAĞ TEKER', w * (1 + e), '', LI, 1000)]
    if a <= 0:
        return None
    dy = int((1 - a) * 130)
    y0, y1 = PY0 + dy, PY1 + dy
    d.rectangle([PX0 - 6, y0 - 26, PX1 + 6, y1 + 8], fill=(14, 12, 44), outline=(110, 150, 255), width=2)
    st = 27 if len(rows) == 3 else 38
    for i, (n, v, u, c, mx) in enumerate(rows):
        y = y0 - 18 + i * st + (0 if len(rows) == 3 else 5)
        M.text(d, (PX0, y), n, M.F8, c)
        s = '%s %s' % (num(v), u) if u else '%d TUR/DK' % (round(v / 5) * 5)
        w, _ = M.tsize(s, M.F8)
        M.text(d, (PX1 - w, y), s, M.F8, c)
        h = 9 if len(rows) == 3 else 15
        d.rectangle([PX0, y + 11, PX1, y + 11 + h], fill=(34, 32, 84))
        if v > .001:
            d.rectangle([PX0, y + 11, PX0 + (PX1 - PX0) * min(1, v / mx), y + 11 + h], fill=c)
    return dy


def text_layer(t, cam):
    im = Image.new('RGBA', (TW_, TH_), (0, 0, 0, 0))
    sc = ctl.scene(t)
    if sc in ('mech', 'desk'):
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
    hot = ctl.ICE <= t < ctl.ALL and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 90, 160) if hot else M.YEL, outline=M.OUT, width=2)
    M.text(d, (13, 17), lab, M.F8, M.OUT)
    r = ctl.hud_right(t)
    rw, _ = M.tsize(r, M.F8)
    d.rectangle([352 - rw - 12, 10, 352, 30], fill=(20, 26, 90), outline=(120, 170, 255), width=2)
    M.text(d, (352 - rw - 6, 16), r, M.F8, (210, 230, 255))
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
    if sc in ('mech', 'desk'):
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
    for i, (tb, txt, ln, mech) in enumerate(ctl.POPS):
        dd = t - tb
        if 0 <= dd < ln and mech == (sc == 'mech'):
            key = ('pop', txt)
            if key not in M._cache:
                w, _ = M.tsize(txt, M.F32)
                s_ = Image.new('RGBA', (w + 14, 50), (0, 0, 0, 0))
                M.text(ImageDraw.Draw(s_), (6, 6), txt, M.F32, (255, 235, 90) if 'NG' in txt else (255, 255, 255), stroke_width=4,
                       stroke_fill=M.OUT)
                M._cache[key] = s_
            jx = (fx.hsh(i, 3) - .5) * 60
            M.paste_scaled(im, M._cache[key], 180 + jx, 462 - dd * 20, M.pop_scale(dd) * (1 + .15 * k))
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
