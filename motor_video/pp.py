# -*- coding: utf-8 -*-
"""Instagram profil fotoğrafı: 180x180 piksel-art, 6x büyütülür = 1080x1080"""
import math, sys
from PIL import Image, ImageDraw
from render import gear_pts, BG, GRID, OUT, YEL, STEEL, STEEL_HI, STEEL_LO

K = 2                     # piksel sıklığı (90 * K)
S = 90 * K
c = S / 2 - 0.5
im = Image.new('RGB', (S, S), BG)
d = ImageDraw.Draw(im)


def p(x, y):              # 90'lık tasarım koordinatı -> çizim pikseli
    return (c + x * K, c + y * K)


def P(pts):
    return [p(x, y) for x, y in pts]


def ell(x, y, r, **kw):
    d.ellipse([c + (x - r) * K, c + (y - r) * K, c + (x + r) * K, c + (y + r) * K], **kw)


for k in range(-S, 2 * S, 9 * K):  # zemin ızgarası
    d.line([(k, 0), (k + S, S)], fill=GRID)
    d.line([(k, S), (k + S, 0)], fill=GRID)
# ikaz şeritli halka
ring = Image.new('RGB', (S, S), YEL)
rd = ImageDraw.Draw(ring)
for k in range(-S, 2 * S, 8 * K):
    rd.polygon([(k, 0), (k + 4 * K, 0), (k + 4 * K + S, S), (k + S, S)], fill=OUT)
m = Image.new('L', (S, S), 0)
md = ImageDraw.Draw(m)
md.ellipse([1, 1, S - 2, S - 2], fill=255)
md.ellipse([7 * K, 7 * K, S - 1 - 7 * K, S - 1 - 7 * K], fill=0)
im.paste(ring, (0, 0), m)
for r, col in ((44.5, OUT), (44, None), (37.5, OUT), (37, (40, 46, 90))):
    ell(0, 0, r, outline=col) if col else None
# patlama parıltısı (yumuşak halkalar)
for r, col in ((31, (60, 32, 66)), (28, (96, 40, 62)), (25, (140, 52, 56)), (21, (184, 70, 50))):
    ell(0, -6, r, fill=col)
# dişli + gölge
d.polygon(P(gear_pts(1, 15.5, 15, 19, 12, 0.13)), fill=(20, 22, 50))
d.polygon(P(gear_pts(0, 14, 15, 19, 12, 0.13)), fill=STEEL_LO, outline=OUT)
d.polygon(P(gear_pts(0, 14, 15, 18, 12, 0.13))[:24], outline=(160, 168, 188))
ell(0, 14, 11, fill=(70, 80, 116), outline=OUT)
for k in range(6):
    a = k * math.pi / 3 + 0.3
    ell(7 * math.cos(a), 14 + 7 * math.sin(a), 2, fill=(44, 50, 82))
ell(0, 14, 4, fill=STEEL, outline=OUT)
ell(-1, 13, 1.5, fill=STEEL_HI)
# biyel
d.polygon(P([(-3, 1), (3, 1), (2.5, 14), (-2.5, 14)]), fill=(150, 158, 178), outline=OUT)
d.line(P([(-1.5, 2), (-1.5, 12)]), fill=(200, 206, 220), width=K)
# alev katmanları
fl = [(-14, -10), (-17, -21), (-10, -16), (-10, -29), (-3, -19), (1, -34), (5, -21), (10, -28), (11, -17), (18, -22), (14, -10)]
d.polygon(P(fl), fill=(230, 80, 36), outline=OUT)
fl1 = [(-12, -10), (-14, -18), (-8, -15), (-8, -25), (-2, -17), (1, -30), (4, -18), (9, -24), (10, -15), (15, -18), (12, -10)]
d.polygon(P(fl1), fill=(255, 140, 40))
fl2 = [(-9, -10), (-8, -18), (-3, -14), (1, -25), (4, -15), (9, -19), (9, -10)]
d.polygon(P(fl2), fill=(255, 210, 80))
d.polygon(P([(-5, -10), (0, -19), (5, -10)]), fill=(255, 246, 200))
# piston
d.rectangle([*p(-15, -10), *p(15, 4)], fill=STEEL, outline=OUT)
d.rectangle([*p(-14, -9.5), *p(-11, 3.5)], fill=STEEL_HI)
d.rectangle([*p(11, -9.5), *p(14.5, 3.5)], fill=(160, 166, 184))
d.line(P([(-14, -9.5), (14, -9.5)]), fill=STEEL_HI, width=1)
for y in (-6.5, -4):
    d.line(P([(-14.5, y), (14.5, y)]), fill=STEEL_LO, width=K)
ell(0, 0, 3, fill=STEEL_LO, outline=OUT)
ell(-0.7, -0.7, 1, fill=(160, 166, 184))
# kıvılcımlar
for x, y in ((-22, -24), (22, -30), (25, -14), (-25, -10), (-18, -33), (15, -36), (-27, -19), (27, -24), (8, -38)):
    x0, y0 = p(x, y)
    d.rectangle([x0, y0, x0 + K - 1, y0 + K - 1], fill=(255, 236, 150))
    d.point([(x0 - 1, y0 + K // 2), (x0 + K, y0 + K // 2), (x0 + K // 2, y0 - 1), (x0 + K // 2, y0 + K)], fill=(255, 160, 60))
im.resize((1080, 1080), Image.NEAREST).save(sys.argv[1])
