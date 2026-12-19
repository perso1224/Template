# -*- coding: utf-8 -*-
"""Instagram profil fotoğrafı: 90x90 piksel-art, 12x büyütülür = 1080x1080"""
import math, sys
from PIL import Image, ImageDraw
from render import gear_pts, BG, GRID, OUT, RED, RED_HI, RED_LO, YEL, STEEL, STEEL_HI, STEEL_LO, BRASS, lerpc

S = 90
im = Image.new('RGB', (S, S), BG)
d = ImageDraw.Draw(im)
for k in range(-S, 2 * S, 9):  # zemin ızgarası
    d.line([(k, 0), (k + S, S)], fill=GRID)
    d.line([(k, S), (k + S, 0)], fill=GRID)
c = S / 2 - 0.5
# ikaz şeritli halka
ring = Image.new('RGB', (S, S), YEL)
rd = ImageDraw.Draw(ring)
for k in range(-S, 2 * S, 8):
    rd.polygon([(k, 0), (k + 4, 0), (k + 4 + S, S), (k + S, S)], fill=OUT)
m = Image.new('L', (S, S), 0)
md = ImageDraw.Draw(m)
md.ellipse([1, 1, S - 2, S - 2], fill=255)
md.ellipse([7, 7, S - 8, S - 8], fill=0)
im.paste(ring, (0, 0), m)
d.ellipse([1, 1, S - 2, S - 2], outline=OUT)
d.ellipse([7, 7, S - 8, S - 8], outline=OUT)
d.ellipse([8, 8, S - 9, S - 9], outline=(40, 46, 90))
# parıltı halkası (patlama)
for r, col in ((30, (90, 40, 60)), (25, (170, 60, 50))):
    d.ellipse([c - r, c - r - 6, c + r, c + r - 6], fill=col)
# dişli
d.polygon(gear_pts(c, c + 14, 15, 19, 12, 0.13), fill=STEEL_LO, outline=OUT)
d.ellipse([c - 11, c + 3, c + 11, c + 25], fill=(70, 80, 116), outline=OUT)
d.ellipse([c - 4, c + 10, c + 4, c + 18], fill=STEEL, outline=OUT)
# biyel
d.polygon([(c - 3, c + 1), (c + 3, c + 1), (c + 3, c + 14), (c - 3, c + 14)], fill=(150, 158, 178), outline=OUT)
# alev (piston üstü)
fl = [(c - 14, c - 10), (c - 16, c - 20), (c - 10, c - 16), (c - 9, c - 28), (c - 3, c - 19), (c + 1, c - 33),
      (c + 5, c - 20), (c + 10, c - 27), (c + 11, c - 16), (c + 17, c - 21), (c + 14, c - 10)]
d.polygon(fl, fill=(255, 140, 40), outline=OUT)
fl2 = [(c - 9, c - 10), (c - 8, c - 18), (c - 3, c - 14), (c + 1, c - 25), (c + 4, c - 15), (c + 9, c - 19), (c + 9, c - 10)]
d.polygon(fl2, fill=(255, 220, 90))
d.polygon([(c - 4, c - 10), (c + 1, c - 17), (c + 4, c - 10)], fill=(255, 250, 220))
# piston
d.rectangle([c - 15, c - 10, c + 15, c + 4], fill=STEEL, outline=OUT)
d.line([(c - 14, c - 9), (c + 14, c - 9)], fill=STEEL_HI)
d.line([(c - 14, c - 6), (c + 14, c - 6)], fill=STEEL_LO)
d.line([(c - 14, c - 4), (c + 14, c - 4)], fill=STEEL_LO)
d.ellipse([c - 3, c - 3, c + 3, c + 3], fill=STEEL_LO, outline=OUT)
# kıvılcım pikselleri
for x, y in ((c - 22, c - 24), (c + 22, c - 30), (c + 25, c - 14), (c - 25, c - 10), (c - 18, c - 33), (c + 15, c - 36)):
    d.rectangle([x, y, x + 1, y + 1], fill=(255, 236, 150))
im.resize((1080, 1080), Image.NEAREST).save(sys.argv[1])
