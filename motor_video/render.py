# -*- coding: utf-8 -*-
"""Piksel-art 'Araba motoru nasıl çalışır?' videosunun karelerini çizer.
Çizim 180x320'de yapılır, 4 kat büyütülür (720x1280). Yazılar 360x640'ta, 2 kat."""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import timeline as TL

W, H = 180, 320
TW, TH = 360, 640
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, 'PressStart2P-Regular.ttf')
F8 = ImageFont.truetype(FONT, 8)
F16 = ImageFont.truetype(FONT, 16)
F32 = ImageFont.truetype(FONT, 32)

# --- palet -------------------------------------------------------------------
BG = (16, 19, 46)
GRID = (27, 32, 70)
OUT = (12, 12, 28)
RED = (214, 62, 46)
RED_HI = (244, 112, 80)
RED_LO = (140, 36, 40)
CREAM = (243, 230, 196)
YEL = (247, 197, 66)
BLOCK = (76, 88, 124)
BLOCK_HI = (112, 126, 166)
BLOCK_LO = (52, 60, 92)
BORE = (24, 28, 58)
STEEL = (196, 202, 214)
STEEL_HI = (238, 242, 250)
STEEL_LO = (118, 126, 146)
BRASS = (222, 170, 64)
COPPER = (206, 112, 58)
TEAL = (64, 150, 140)


def lerp(a, b, x):
    return a + (b - a) * x


def lerpc(c1, c2, x):
    x = max(0.0, min(1.0, x))
    return tuple(int(lerp(a, b, x)) for a, b in zip(c1, c2))


def hsh(*a):
    """deterministik sözde rastgele 0..1"""
    v = 0
    for x in a:
        v = (v * 1103515245 + int(x) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 1274126177) & 0xFFFFFFFF
    v ^= v >> 16
    return (v & 0xFFFF) / 65535.0



def text(d, xy, s, font, fill, stroke_width=0, stroke_fill=None):
    """PressStart2P'de büyük İ ve Ö küçük harf gibi göründüğü için: I / O + elle çizilen noktalar"""
    x, y = xy
    plain = s.replace('İ', 'I').replace('Ö', 'O').replace('Ğ', 'G')
    d.text((x, y), plain, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=stroke_fill)
    sz = font.size
    u = max(1, sz // 8)
    for i, ch in enumerate(s):
        if ch not in 'İÖĞ':
            continue
        x0 = x + font.getlength(plain[:i])
        dots = {'İ': [(2 * u, 3 * u)], 'Ö': [(1 * u, 2 * u), (5 * u, 2 * u)], 'Ğ': [(1 * u, 6 * u)]}[ch]
        py = y - 3 * u
        for ox, w in dots:
            px = x0 + ox
            if stroke_width:
                d.rectangle([px - stroke_width, py - stroke_width, px + w - 1 + stroke_width,
                             py + 2 * u - 1 + stroke_width], fill=stroke_fill)
            d.rectangle([px, py, px + w - 1, py + 2 * u - 1], fill=fill)


class Cam:
    def __init__(self, img, cx, cy, z, ax=90, ay=195, sh=(0, 0)):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.cx, self.cy, self.z = cx, cy, z
        self.ax, self.ay = ax + sh[0], ay + sh[1]

    def p(self, x, y):
        return ((x - self.cx) * self.z + self.ax, (y - self.cy) * self.z + self.ay)

    def pts(self, pts):
        return [self.p(x, y) for x, y in pts]

    def poly(self, pts, fill=None, outline=OUT):
        self.d.polygon(self.pts(pts), fill=fill, outline=outline)

    def rect(self, x0, y0, x1, y1, fill=None, outline=OUT):
        a = self.p(x0, y0)
        b = self.p(x1, y1)
        self.d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
                         fill=fill, outline=outline)

    def circle(self, x, y, r, fill=None, outline=OUT):
        cx, cy = self.p(x, y)
        rr = max(0.5, r * self.z)
        self.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=fill, outline=outline)

    def line(self, pts, fill, w=1.0):
        self.d.line(self.pts(pts), fill=fill, width=max(1, int(round(w * self.z))))

    def dot(self, x, y, c, s=1.0):
        sx, sy = self.p(x, y)
        r = max(1, int(round(s * self.z)))
        self.d.rectangle([int(sx), int(sy), int(sx) + r - 1, int(sy) + r - 1], fill=c)


def gear_pts(cx, cy, r0, r1, n, ang):
    pts = []
    for i in range(n):
        a = ang + i * 2 * math.pi / n
        s = 2 * math.pi / n
        for da, r in ((0, r0), (s * 0.2, r1), (s * 0.5, r1), (s * 0.7, r0)):
            pts.append((cx + r * math.cos(a + da), cy + r * math.sin(a + da)))
    return pts


# ============================================================================
#  MOTOR SAHNESİ
# ============================================================================
CRX, CRY = 90.0, 186.0     # krank merkezi
CR, ROD = 16.0, 48.0       # krank yarıçapı, biyel uzunluğu
DECK = 110.0               # silindir kafası alt yüzeyi
BORE_L, BORE_R = 66.0, 114.0
IV_X, EV_X = 76.0, 104.0   # supap x
CAM_Y, CAM_RB, CAM_L = 74.0, 5.0, 5.0
FW_R = 34.0                # volan diş yarıçapı
ST_ANG = math.radians(140)
ST_X = CRX + 40 * math.cos(ST_ANG)
ST_Y = CRY + 40 * math.sin(ST_ANG)


def piston_geo(th):
    a = math.radians(th)
    pin_y = CRY - (CR * math.cos(a) + math.sqrt(ROD ** 2 - (CR * math.sin(a)) ** 2))
    cp = (CRX + CR * math.sin(a), CRY - CR * math.cos(a))
    return pin_y, cp


def piston_top(th):
    return piston_geo(th)[0] - 8


def cam_lobe(phi, ex):
    """phi: çevrim açısı 0..720. Kam lobunun ekrandaki yönü (derece, 90=aşağı) ve supap açıklığı"""
    off = 315 if ex else 45
    d = phi / 2.0 - off
    d = (d + 180) % 360 - 180
    lift = CAM_L * math.cos(math.radians(2 * d)) if abs(d) < 45 else 0.0
    return 90 + d, max(0.0, lift)


def cam_shape(cx, cy, lobe_deg):
    pts = []
    for i in range(48):
        a = i * 360 / 48
        d = (a - lobe_deg + 180) % 360 - 180
        r = CAM_RB + (CAM_L * math.cos(math.radians(2 * d)) if abs(d) < 45 else 0)
        pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    return pts


INTAKE_PATH = [(-6, 96), (20, 96), (44, 97), (60, 101), (IV_X - 2, 108)]
FUEL_PATH = [(47, 90), (56, 99), (IV_X - 2, 108)]
EXH_PATH = [(EV_X + 2, 108), (118, 100), (136, 98), (160, 100), (176, 110), (186, 132), (190, 160)]


def along(path, s):
    s = max(0.0, min(1.0, s))
    seg = [math.dist(a, b) for a, b in zip(path, path[1:])]
    L = sum(seg) * s
    for (a, b), l in zip(zip(path, path[1:]), seg):
        if L <= l or l == seg[-1]:
            x = 0 if l == 0 else min(1, L / l)
            return (a[0] + (b[0] - a[0]) * x, a[1] + (b[1] - a[1]) * x)
        L -= l
    return path[-1]


NP = 70
AIR = (110, 190, 255)
FUEL = (255, 214, 80)
FIRE = [(255, 255, 235), (255, 226, 96), (255, 150, 40), (228, 70, 36), (150, 70, 60), (140, 140, 150)]


def fire_col(a):
    a = max(0.0, min(0.999, a)) * (len(FIRE) - 1)
    i = int(a)
    return lerpc(FIRE[i], FIRE[i + 1], a - i)


def particle(i, cyc, phi, ptop, t):
    """tek bir gaz parçacığının (x, y, renk) değeri ya da None"""
    fuel = hsh(i, 7) < 0.3
    sx = BORE_L + 3 + hsh(i, cyc, 1) * (BORE_R - BORE_L - 6)
    f = 0.06 + hsh(i, cyc, 2) * 0.88
    e = 50 + hsh(i, cyc, 3) * 130          # odaya varış açısı
    xo = 560 + hsh(i, cyc, 4) * 140        # çıkış açısı
    trav = 34 if fuel else 64
    jit = 0.0
    if phi < e - trav:
        return None
    sy = DECK + f * (ptop - DECK)
    if phi < e:  # borudan giriyor
        s = (phi - (e - trav)) / trav
        path = FUEL_PATH if fuel else INTAKE_PATH
        if s < 0.85:
            x, y = along(path, s / 0.85)
        else:
            q = (s - 0.85) / 0.15
            x0, y0 = path[-1]
            x, y = lerp(x0, sx, q), lerp(y0, sy, q)
        return x, y, FUEL if fuel else AIR
    if phi < 360:
        comp = max(0.0, (phi - 180) / 180)
        jit = comp * 1.2
        col = FUEL if fuel else AIR
        col = lerpc(col, (255, 255, 255), comp * 0.35)
    elif phi < xo:
        dist = math.hypot(sx - 90, sy - DECK)
        age = (phi - 360) - dist * 0.55
        if age < 0:
            col = lerpc(FUEL if fuel else AIR, (255, 255, 255), 0.4)
        else:
            col = fire_col((age / 200.0) ** 1.5)
        jit = 1.5
    else:
        s = (phi - xo) / 70.0
        if s > 1:
            return None
        if s < 0.15:
            q = s / 0.15
            x, y = lerp(sx, EXH_PATH[0][0], q), lerp(sy, EXH_PATH[0][1], q)
        else:
            x, y = along(EXH_PATH, (s - 0.15) / 0.85)
        return x, y, lerpc((150, 140, 150), (90, 90, 110), s)
    k = t * 40 + i
    return sx + jit * math.sin(k * 1.7), sy + jit * math.cos(k * 2.3), col


def draw_bg(img, cam):
    a = np.zeros((H, W, 3), np.uint8)
    a[:] = BG
    ys, xs = np.mgrid[0:H, 0:W]
    wx = (xs - cam.ax) / cam.z + cam.cx
    wy = (ys - cam.ay) / cam.z + cam.cy
    tol = 1.0 / cam.z
    m = ((wx + wy) % 14 < tol) | ((wx - wy) % 14 < tol)
    a[m] = GRID
    img.paste(Image.fromarray(a))


def draw_engine(img, t, th, cx, cy, z, sh=(0, 0), starter_on=False, spark_charge=0.0):
    cam = Cam(img, cx, cy, z, sh=sh)
    draw_bg(img, cam)
    a = math.radians(th)
    phi = th % 720
    cyc = int(th // 720)
    fueled = th >= 0
    pin_y, cp = piston_geo(th)
    ptop = pin_y - 8

    # --- volan (arkada) ---
    cam.poly(gear_pts(CRX, CRY, FW_R - 3, FW_R, 40, a), fill=STEEL_LO)
    cam.circle(CRX, CRY, FW_R - 5, fill=(60, 68, 100))
    for k in range(6):
        ang = a + k * math.pi / 3
        cam.circle(CRX + 20 * math.cos(ang), CRY + 20 * math.sin(ang), 4, fill=(40, 46, 74), outline=None)
    cam.circle(CRX, CRY, 9, fill=(84, 94, 130))

    # --- karter duvarları (kesit) + yağ karteri ---
    cam.rect(48, 168, 54, 206, fill=BLOCK, outline=OUT)
    cam.rect(126, 168, 132, 206, fill=BLOCK, outline=OUT)
    cam.poly([(46, 204), (134, 204), (128, 228), (52, 228)], fill=BLOCK_LO)
    cam.rect(56, 214, 124, 226, fill=(36, 30, 22), outline=None)  # yağ
    cam.line([(56, 214), (124, 214)], (120, 94, 40), 1)

    # --- marş motoru + akü ---
    pin_a = -a * FW_R / 6.0
    cam.poly(gear_pts(ST_X, ST_Y, 4.5, 6.5, 10, pin_a), fill=BRASS)
    cam.rect(ST_X - 2, ST_Y - 2, ST_X - 8, ST_Y + 2, fill=STEEL_LO)
    cam.rect(22, ST_Y - 8, ST_X - 8, ST_Y + 8, fill=(46, 50, 70))
    cam.rect(26, ST_Y - 6, ST_X - 11, ST_Y + 6, fill=COPPER, outline=None)
    for k in range(7):  # dönen sargı çizgileri
        q = (k / 7.0 + pin_a / (2 * math.pi) * 0.5) % 1.0
        yy = ST_Y - 6 + 12 * (0.5 - 0.5 * math.cos(q * math.pi * 2))
        cam.line([(27, yy), (ST_X - 12, yy)], (150, 70, 40), 0.6)
    cam.rect(18, ST_Y - 9, 23, ST_Y + 9, fill=RED_LO)
    # akü
    cam.rect(6, 232, 40, 256, fill=(34, 36, 48))
    cam.rect(6, 232, 40, 238, fill=YEL)
    cam.rect(10, 228, 15, 232, fill=RED)
    cam.rect(31, 228, 36, 232, fill=(60, 60, 70))
    text(cam.d, cam.p(11, 242), '12V', F8, YEL)
    # kablo
    cable = [(12, 228), (12, 220), (20, 214), (20, ST_Y + 9)]
    cam.line(cable, (40, 40, 40), 2)
    if starter_on:
        for k in range(10):
            s = (k / 10.0 + t * 1.6) % 1.0
            x, y = along(cable, s)
            cam.dot(x - 0.5, y - 0.5, (255, 240, 120), 1.2)
        for k in range(3):  # kıvılcımlar
            if hsh(int(t * 30), k) > 0.4:
                cam.dot(ST_X + 3 + 6 * hsh(int(t * 30), k, 1), ST_Y - 4 + 8 * hsh(int(t * 30), k, 2), (255, 250, 200), 0.8)

    # --- blok ---
    cam.rect(56, 108, 124, 172, fill=BLOCK)
    cam.rect(57, 109, 60, 171, fill=BLOCK_HI, outline=None)
    for yy in range(116, 168, 8):  # su kanalları
        cam.rect(58, yy, 64, yy + 4, fill=(40, 70, 120), outline=None)
        cam.rect(116, yy, 122, yy + 4, fill=(40, 70, 120), outline=None)
    cam.rect(BORE_L, DECK, BORE_R, 172, fill=BORE)
    for xx in (BORE_L + 3, BORE_R - 3):
        cam.line([(xx, DECK + 2), (xx, 170)], (36, 42, 80), 0.6)

    # --- yanma odası ısısı ---
    glow = None
    if fueled:
        if 180 <= phi < 360:
            glow = lerpc((24, 28, 58), (60, 50, 90), (phi - 180) / 180)
        elif 360 <= phi < 560:
            q = min(1.0, (phi - 360) / 200) ** 1.8
            glow = lerpc((255, 236, 150), (255, 130, 40), q / 0.35) if q < 0.35 else lerpc((255, 130, 40), (60, 36, 50), ((q - 0.35) / 0.65) ** 0.8)
    if glow:
        cam.rect(BORE_L + 1, DECK + 1, BORE_R - 1, ptop, fill=glow, outline=None)
    # parçacıklar (oda + borular)
    pipe_parts = []
    if fueled:
        for i in range(NP):
            pp = particle(i, cyc, phi, ptop, t)
            if pp:
                pipe_parts.append(pp)
        # önceki çevrimin egzozu (yeni çevrim başında boruda kalanlar)
        if phi < 90 and cyc >= 1:
            for i in range(0, NP, 2):
                pp = particle(i, cyc - 1, phi + 720, ptop, t)
                if pp:
                    pipe_parts.append(pp)
    for x, y, c in pipe_parts:
        if BORE_L < x < BORE_R and y > DECK:
            cam.dot(x, y, c, 1.4)

    # --- krank / biyel / piston ---
    cam.poly([(CRX + 14 * math.cos(a + math.pi / 2 + q), CRY + 14 * math.sin(a + math.pi / 2 + q))
              for q in np.linspace(0, math.pi, 12)] + [(CRX, CRY)], fill=STEEL_LO)
    cam.circle(CRX, CRY, 5, fill=STEEL)
    dx, dy = cp[0] - CRX, pin_y - cp[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * 3, dx / L * 3
    cam.poly([(CRX + dx + nx, pin_y + ny), (CRX + dx - nx, pin_y - ny), (cp[0] - nx, cp[1] - ny), (cp[0] + nx, cp[1] + ny)],
             fill=(150, 158, 178))
    cam.circle(cp[0], cp[1], 5, fill=STEEL)
    cam.circle(cp[0], cp[1], 2, fill=STEEL_LO, outline=None)
    cam.rect(BORE_L + 1, ptop, BORE_R - 1, ptop + 18, fill=STEEL)
    cam.rect(BORE_L + 2, ptop + 1, BORE_R - 2, ptop + 2, fill=STEEL_HI, outline=None)
    for yy in (ptop + 4, ptop + 7):
        cam.line([(BORE_L + 1, yy), (BORE_R - 1, yy)], STEEL_LO, 0.8)
    cam.circle(CRX, pin_y, 3.5, fill=STEEL_LO)

    # --- silindir kafası ---
    cam.rect(54, 84, 126, DECK, fill=BLOCK_LO)
    cam.rect(55, 85, 125, 87, fill=BLOCK, outline=None)
    # emme borusu
    cam.poly([(-30, 88), (54, 88), (54, 92), (70, 104), (IV_X - 6, DECK), (IV_X + 4, DECK), (IV_X + 4, 104), (66, 96), (-30, 96)],
             fill=(20, 26, 54))
    cam.rect(-30, 86, 54, 88, fill=TEAL)
    cam.rect(-30, 103, 54, 105, fill=TEAL)
    cam.rect(-30, 88, 54, 103, fill=(20, 26, 54), outline=None)
    cam.poly([(54, 88), (62, 88), (IV_X + 4, 102), (IV_X + 4, DECK), (IV_X - 6, DECK), (60, 103), (54, 103)], fill=(20, 26, 54), outline=None)
    # egzoz borusu
    cam.poly([(EV_X - 4, DECK), (EV_X - 4, 102), (118, 90), (126, 90), (126, 104), (EV_X + 6, DECK)], fill=(40, 22, 30), outline=None)
    cam.poly([(126, 89), (162, 89), (186, 104), (200, 140), (200, 180), (186, 180), (186, 142), (174, 116), (158, 105), (126, 105)],
             fill=(150, 86, 60))
    cam.poly([(126, 92), (160, 92), (182, 106), (196, 140), (196, 180), (190, 180), (190, 142), (178, 114), (158, 102), (126, 102)],
             fill=(40, 22, 30), outline=None)
    # hava filtresi kutusu
    cam.rect(-40, 78, -4, 112, fill=(46, 90, 84))
    for k in range(7):
        cam.line([(-36 + k * 5, 82), (-36 + k * 5, 108)], (30, 60, 56), 1)
    # boru içindeki parçacıklar
    for x, y, c in pipe_parts:
        if not (BORE_L < x < BORE_R and y > DECK):
            cam.dot(x, y, c, 1.4)

    # enjektör
    cam.poly([(40, 74), (46, 74), (50, 88), (46, 90)], fill=(90, 96, 120))
    cam.rect(38, 68, 48, 75, fill=(30, 30, 40))
    if fueled and 30 < phi < 150:
        for k in range(8):
            s = hsh(k, int(t * 30)) * 0.9
            cam.dot(48 + s * 10 + hsh(k, int(t * 30), 3) * 3 - 1.5, 90 + s * 10, FUEL, 1.0)

    # --- supaplar + kamlar ---
    for vx, ex in ((IV_X, False), (EV_X, True)):
        lobe, lift = cam_lobe(phi, ex)
        if not fueled and th < 0:
            lobe, lift = cam_lobe((th % 720), ex)
        top = CAM_Y + CAM_RB + lift
        cam.rect(vx - 1, top, vx + 1, DECK - 2 + lift, fill=STEEL)
        cam.poly([(vx - 6, DECK + lift), (vx + 6, DECK + lift), (vx + 2, DECK - 3 + lift), (vx - 2, DECK - 3 + lift)],
                 fill=STEEL_HI)
        # yay
        y0, y1 = top + 3, 96.0
        n = 5
        zz = [(vx - 3 if k % 2 == 0 else vx + 3, lerp(y0, y1, k / n)) for k in range(n + 1)]
        cam.line(zz, (120, 200, 120), 0.8)
        cam.rect(vx - 4, top, vx + 4, top + 2, fill=STEEL_LO)
    # supap kapağı
    cam.poly([(56, 84), (56, 70), (60, 62), (120, 62), (124, 70), (124, 84)], fill=RED_LO)
    cam.poly([(58, 82), (58, 70), (61, 64), (119, 64), (122, 70), (122, 82)], fill=(60, 22, 30), outline=None)
    for vx, ex in ((IV_X, False), (EV_X, True)):
        lobe, lift = cam_lobe(phi if fueled else th % 720, ex)
        cam.poly(cam_shape(vx, CAM_Y, lobe), fill=STEEL)
        cam.circle(vx, CAM_Y, 1.8, fill=STEEL_LO, outline=None)
        # supap yeniden çiz (kam altında görünsün)
        top = CAM_Y + CAM_RB + lift
        cam.rect(vx - 4, top, vx + 4, top + 2, fill=STEEL_LO)

    # --- buji ---
    cam.rect(87, 92, 93, DECK, fill=STEEL_LO)
    for yy in range(94, 108, 2):
        cam.line([(87, yy), (93, yy)], OUT, 0.5)
    cam.rect(85, 86, 95, 92, fill=STEEL)
    cam.rect(87, 52, 93, 86, fill=(236, 236, 230))
    for yy in (60, 66, 72):
        cam.rect(86, yy, 94, yy + 2, fill=(210, 210, 204))
    cam.rect(88, 44, 92, 52, fill=(40, 40, 46))
    cam.line([(90, 44), (90, 30), (70, 20)], (40, 40, 46), 2)
    # kıvılcım
    sp = spark_charge
    if fueled and 350 <= phi < 364:
        sp = max(sp, 1.0)
    if sp > 0:
        seed = int(t * 60)
        n = 2 + int(sp * 5)
        for k in range(n):
            pts = [(90, DECK)]
            for j in range(4):
                pts.append((90 + (hsh(seed, k, j) - 0.5) * 8 * sp, DECK + (j + 1) * 1.6 * (0.5 + sp)))
            cam.line(pts, (200, 230, 255) if k % 2 else (255, 255, 255), 0.5)
        cam.circle(90, DECK + 1, 1.5 + 3 * sp, fill=None, outline=(180, 220, 255))
    # egzoz dumanı
    if fueled:
        for k in range(16):
            s = ((t * 0.7 + k / 16.0) % 1.0)
            amt = 1.0 if (540 <= phi or phi < 120 or cyc > 0) else 0.0
            if amt and hsh(k, 3) < 0.8:
                x = 193 + (hsh(k, 1) - 0.5) * 8 * (1 + s * 3)
                y = 182 + s * 50
                cam.circle(x, y, 1.5 + s * 4, fill=lerpc((120, 120, 140), BG, s), outline=None)
    return cam


# ============================================================================
#  ARABA SAHNESİ
# ============================================================================
SKY = [(36, 26, 74), (84, 40, 110), (160, 64, 120), (232, 112, 104), (252, 170, 96)]
CAR_SPEED = 260.0  # px/sn (yakın plan)


def draw_car_scene(img, t, cx=90, cy=160, z=1.0, engine_glow=0.0):
    cam = Cam(img, cx, cy, z, ax=90, ay=160)
    d = cam.d
    # gökyüzü (dither bantlar)
    a = np.zeros((H, W, 3), np.uint8)
    ys, xs = np.mgrid[0:H, 0:W]
    wy = (ys - cam.ay) / z + cy
    v = np.clip((wy - 20) / 190.0, 0, 0.999) * (len(SKY) - 1)
    bay = np.array([[0, 2], [3, 1]]) / 4.0
    v = v + bay[ys % 2, xs % 2] * 0.9
    idx = np.clip(v.astype(int), 0, len(SKY) - 1)
    a[:] = np.array(SKY, np.uint8)[idx]
    img.paste(Image.fromarray(a))
    # güneş
    cam.circle(128, 168, 26, fill=(255, 210, 120), outline=None)
    for k in range(5):
        cam.rect(100, 172 + k * 5, 156, 173 + k * 5 + k * 0.4, fill=lerpc(SKY[3], SKY[4], 0.5), outline=None)
    # uzak şehir
    off = (t * CAR_SPEED * 0.15) % 240
    for k in range(-1, 12):
        bx = k * 24 - off
        h = 30 + hsh(k % 10, 5) * 50
        cam.rect(bx, 220 - h, bx + 18 + hsh(k % 10, 6) * 6, 230, fill=(62, 36, 86), outline=None)
        for wy_ in range(int(224 - h), 222, 6):
            for wx_ in range(int(bx + 3), int(bx + 16), 5):
                if hsh(wx_ - int(bx), wy_, k % 10) > 0.55:
                    cam.rect(wx_, wy_, wx_ + 1, wy_ + 2, fill=(255, 200, 110), outline=None)
    # yakın şehir
    off = (t * CAR_SPEED * 0.4) % 300
    for k in range(-1, 12):
        bx = k * 30 - off
        h = 20 + hsh(k % 10, 9) * 40
        cam.rect(bx, 236 - h, bx + 26, 236, fill=(42, 26, 60), outline=None)
        for wy_ in range(int(240 - h), 232, 7):
            for wx_ in range(int(bx + 3), int(bx + 22), 6):
                if hsh(wx_ - int(bx), wy_, k % 10, 2) > 0.6:
                    cam.rect(wx_, wy_, wx_ + 2, wy_ + 2, fill=(255, 220, 140), outline=None)
    # kaldırım + yol
    cam.rect(-400, 236, 600, 246, fill=(92, 80, 110), outline=None)
    cam.rect(-400, 246, 600, 248, fill=(60, 50, 80), outline=None)
    cam.rect(-400, 248, 600, 400, fill=(44, 40, 62), outline=None)
    off = (t * CAR_SPEED) % 40
    for k in range(-12, 20):
        x = k * 40 - off
        cam.rect(x, 292, x + 20, 295, fill=(230, 210, 160), outline=None)
    # sokak lambaları
    off = (t * CAR_SPEED * 0.8) % 110
    for k in range(-3, 6):
        x = k * 110 - off + 20
        cam.rect(x, 186, x + 2, 238, fill=(30, 22, 44), outline=None)
        cam.rect(x - 6, 184, x + 4, 187, fill=(30, 22, 44), outline=None)
        cam.circle(x - 5, 189, 2, fill=(255, 236, 160), outline=None)

    # --- araba ---
    bob = 0.6 * math.sin(t * 37) if engine_glow < 1 else 0
    def P(pts):
        return [(x, y + bob) for x, y in pts]
    # gölge
    cam.poly([(14, 258), (168, 258), (160, 263), (22, 263)], fill=(24, 22, 40), outline=None)
    # far ışığı
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon(cam.pts([(162, 228), (300, 214), (300, 262), (162, 236)]), fill=(255, 240, 180, 60))
    img.paste(Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB'))
    cam.d = ImageDraw.Draw(img)
    body = P([(16, 222), (22, 216), (34, 214), (52, 192), (64, 188), (100, 188), (110, 190), (126, 212), (152, 216),
              (162, 222), (164, 238), (158, 248), (20, 248), (14, 240)])
    cam.poly(body, fill=RED)
    cam.poly(P([(20, 218), (34, 216), (126, 214), (152, 218), (158, 222), (22, 222)]), fill=RED_HI, outline=None)
    cam.poly(P([(16, 240), (162, 240), (158, 248), (20, 248)]), fill=RED_LO, outline=None)
    cam.rect(18, 230 + bob, 162, 232 + bob, fill=CREAM, outline=None)
    # camlar
    cam.poly(P([(38, 214), (54, 194), (78, 192), (78, 214)]), fill=(120, 176, 226))
    cam.poly(P([(82, 214), (82, 192), (104, 192), (118, 212), (118, 214)]), fill=(120, 176, 226))
    cam.line(P([(60, 212), (70, 196)]), (220, 240, 255), 1.5)
    cam.line(P([(94, 212), (104, 198)]), (220, 240, 255), 1.5)
    cam.line(P([(80, 214), (80, 244)]), RED_LO, 1)
    cam.rect(68, 220 + bob, 74, 222 + bob, fill=RED_LO, outline=None)
    cam.rect(106, 220 + bob, 112, 222 + bob, fill=RED_LO, outline=None)
    # farlar
    cam.rect(156, 222 + bob, 163, 228 + bob, fill=(255, 236, 150))
    cam.rect(14, 222 + bob, 19, 228 + bob, fill=(255, 60, 60))
    # motor ışıltısı (geçişte kaput şeffaflaşır)
    if engine_glow > 0:
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.polygon(cam.pts(P([(126, 214), (152, 218), (162, 222), (162, 240), (126, 240)])),
                   fill=(255, 220, 140, int(160 * engine_glow)))
        img.paste(Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB'))
        cam.d = ImageDraw.Draw(img)
    # tekerlekler
    wa = t * CAR_SPEED / 13.0
    for wx in (46, 134):
        cam.circle(wx, 245, 14, fill=(20, 18, 30), outline=None)
        cam.circle(wx, 245, 12.5, fill=(34, 32, 44))
        cam.circle(wx, 245, 7.5, fill=STEEL)
        for k in range(5):
            ang = wa + k * 2 * math.pi / 5
            cam.line([(wx, 245), (wx + 7 * math.cos(ang), 245 + 7 * math.sin(ang))], STEEL_LO, 1.2)
        cam.circle(wx, 245, 2, fill=STEEL_HI)
    # egzoz pufları
    for k in range(8):
        s = (t * 2.2 + k / 8.0) % 1.0
        cam.circle(12 - s * 40, 246 - s * 8 + bob, 1 + s * 4, fill=lerpc((200, 180, 200), SKY[2], s), outline=None)
    # hız çizgileri
    for k in range(6):
        s = (t * 3 + hsh(k, 1)) % 1.0
        y = 196 + hsh(k, 2) * 50
        x = 180 - s * 260
        cam.line([(x, y), (x + 18, y)], (255, 230, 210), 0.6)
    return cam


# ============================================================================
#  YAZI KATMANI (HUD + başlıklar + etiketler)
# ============================================================================
def tsize(txt, font):
    b = font.getbbox(txt)
    return b[2] - b[0], b[3] - b[1]


def stripes(d, x0, y0, x1, y1):
    d.rectangle([x0, y0, x1, y1], fill=YEL)
    for k in range(-20, int(x1 - x0) + 20, 6):
        d.polygon([(x0 + k, y1), (x0 + k + 3, y1), (x0 + k + 3 + (y1 - y0), y0), (x0 + k + (y1 - y0), y0)], fill=OUT)
    d.rectangle([x1 + 1, y0 - 2, x1 + 30, y1 + 2], fill=(0, 0, 0, 0))


def make_banner(txt, num):
    lines = txt.split('\n')
    tw = max(tsize(l, F16)[0] for l in lines)
    lh = 20
    w = tw + 2 * 22 + 8
    h = len(lines) * lh + 12
    im = Image.new('RGBA', (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 6, w + 6, h + 6], fill=(0, 0, 0, 120))
    d.rectangle([2, 2, w + 2, h + 2], fill=CREAM, outline=OUT, width=2)
    for sx in (5, w - 15):
        sub = Image.new('RGBA', (12, h - 4), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sub)
        sd.rectangle([0, 0, 11, h - 5], fill=YEL)
        for k in range(-h, 12 + h, 6):
            sd.polygon([(k, h), (k + 3, h), (k + 3 + h, 0), (k + h, 0)], fill=OUT)
        im.paste(sub, (sx, 4), sub)
    d.rectangle([2, 2, w + 2, h + 2], outline=OUT, width=2)
    for i, l in enumerate(lines):
        lw = tsize(l, F16)[0]
        x = 2 + (w - lw) // 2
        y = 9 + i * lh
        col = RED if (len(lines) > 1 and i == 0 and 'MOTOR' in l and 'ARABA' in l) else (28, 30, 60)
        text(d, (x, y), l, font=F16, fill=col)
    if num:
        big = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
        big.paste(im, (10, 10), im)
        d = ImageDraw.Draw(big)
        d.ellipse([0, 0, 22, 22], fill=RED, outline=OUT, width=2)
        text(d, (8, 7), str(num), font=F8, fill=CREAM)
        im = big
    return im


def make_ribbon(txt):
    tw, _ = tsize(txt, F8)
    w, h = tw + 16, 14
    im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 2, w + 1, h + 1], fill=(190, 48, 40), outline=CREAM, width=1)
    text(d, (10, 5), txt, font=F8, fill=CREAM)
    return im


def make_label(txt):
    tw, _ = tsize(txt, F8)
    w, h = tw + 10, 14
    im = Image.new('RGBA', (w + 3, h + 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([2, 2, w + 2, h + 2], fill=(0, 0, 0, 140))
    d.rectangle([0, 0, w, h], fill=(250, 246, 232), outline=OUT, width=2)
    text(d, (5, 4), txt, font=F8, fill=OUT)
    return im


_cache = {}


def cached(kind, *args):
    k = (kind,) + args
    if k not in _cache:
        _cache[k] = {'banner': make_banner, 'ribbon': make_ribbon, 'label': make_label}[kind](*args)
    return _cache[k]


def pop_scale(age):
    if age < 0:
        return 0
    if age < 0.12:
        return lerp(0.4, 1.12, age / 0.12)
    if age < 0.22:
        return lerp(1.12, 1.0, (age - 0.12) / 0.1)
    return 1.0


def paste_scaled(dst, im, cx, cy, s):
    if s <= 0.02:
        return
    w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
    sm = im.resize((w, h), Image.NEAREST)
    dst.alpha_composite(sm, (int(cx - w / 2), int(cy - h / 2)))


def draw_gauge(d, cx, cy, v, t):
    r = 15
    d.pieslice([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], 180, 360, fill=OUT)
    cols = [(80, 200, 120), (240, 210, 80), (240, 90, 60)]
    for i, c in enumerate(cols):
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 180 + i * 60, 240 + i * 60, fill=c)
    d.pieslice([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], 180, 360, fill=(36, 40, 72))
    jit = 0.02 * math.sin(t * 50) if v > 0.95 else 0
    ang = math.radians(180 + 180 * max(0, min(1, v + jit)))
    d.line([(cx, cy), (cx + (r - 2) * math.cos(ang), cy + (r - 2) * math.sin(ang))], fill=CREAM, width=2)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=CREAM)


def draw_text_layer(t):
    im = Image.new('RGBA', (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lab, rpm, gv = TL.hud(t)
    # hız etiketi
    tw, _ = tsize(lab, F8)
    fl = lab.startswith('x2') and int(t * 12) % 2 == 0
    d.rectangle([8, 12, 8 + tw + 10, 28], fill=(255, 120, 60) if fl else YEL, outline=OUT, width=2)
    text(d, (13, 17), lab, font=F8, fill=OUT)
    draw_gauge(d, 180, 30, gv, t)
    # devir sayacı
    d.rectangle([236, 10, 352, 30], fill=(36, 40, 72), outline=YEL, width=2)
    text(d, (241, 16), 'DEVİR', font=F8, fill=YEL)
    d.rectangle([284, 13, 349, 27], fill=OUT)
    text(d, (288, 17), '%05d' % int(round(rpm)), font=F8, fill=CREAM)
    if TL.scene(t) != 'engine' and TL.scene(t) != 'car':
        return im
    # başlık
    for t0, t1, num, txt in TL.BANNERS:
        if t0 <= t < t1:
            b = cached('banner', txt, num)
            yc = 72 + b.height // 2 - 12
            paste_scaled(im, b, TW // 2, yc, pop_scale(t - t0))
            ybot = yc + b.height // 2
            for s0, s1, st in TL.SUBS:
                if s0 <= t < s1 and s0 >= t0 - 0.01:
                    r = cached('ribbon', st)
                    paste_scaled(im, r, TW // 2, ybot + 10, pop_scale(t - s0))
    # takip et
    if TL.FOLLOW[0] <= t < TL.FOLLOW[1]:
        s = pop_scale(t - TL.FOLLOW[0])
        if 'follow' not in _cache:
            f = Image.new('RGBA', (300, 90), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f)
            w1, _ = tsize('TAKİP ET', F32)
            text(fd, ((300 - w1) // 2, 6), 'TAKİP ET', font=F32, fill=YEL, stroke_width=3, stroke_fill=OUT)
            for i, l in enumerate(('DAHA FAZLASI', 'İÇİN')):
                w2, _ = tsize(l, F16)
                text(fd, ((300 - w2) // 2, 50 + i * 20), l, font=F16, fill=CREAM, stroke_width=2, stroke_fill=OUT)
            _cache['follow'] = f
        paste_scaled(im, _cache['follow'], TW // 2, 170 + 4 * math.sin(t * 4), s)
    return im


def draw_labels(im, t, cam):
    d = ImageDraw.Draw(im)
    for t0, t1, txt, wp, off in TL.LABELS:
        if t0 <= t < t1:
            sx, sy = cam.p(*wp)
            ax, ay = sx * 2, sy * 2
            lb = cached('label', txt)
            bx = max(lb.width / 2 + 4, min(TW - lb.width / 2 - 4, ax + off[0]))
            by = max(150, min(TH - 20, ay + off[1]))
            age = t - t0
            k = min(1.0, age / 0.2)
            ex, ey = lerp(bx, ax, 1), lerp(by, ay, 1)
            mx, my = lerp(bx, ex, k), lerp(by, ey, k)
            d.line([(bx, by), (mx, my)], fill=OUT, width=4)
            d.line([(bx, by), (mx, my)], fill=(250, 246, 232), width=2)
            if k >= 1:
                d.ellipse([ax - 3, ay - 3, ax + 3, ay + 3], fill=(250, 246, 232), outline=OUT)
            paste_scaled(im, lb, bx, by, pop_scale(age))


# ============================================================================
def dissolve(a, b, x):
    """Bayer dither ile piksel-art geçiş"""
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    ys, xs = np.mgrid[0:H, 0:W]
    m = bay[ys % 4, xs % 4] < x
    out = np.array(a).copy()
    out[m] = np.array(b)[m]
    return Image.fromarray(out)


def engine_frame(t, th, cxyz=None):
    cx, cy, z = cxyz or TL.cam(t)
    sh = TL.shake(t)
    img = Image.new('RGB', (W, H))
    starter = 4.4 <= t < 7.5
    sc = 0.0
    if 15.6 <= t < 16.4:
        sc = (t - 15.6) / 0.8
    cam = draw_engine(img, t, th, cx, cy, z, sh=sh, starter_on=starter, spark_charge=sc)
    return img, cam


def art_frame(t):
    sc = TL.scene(t)
    if sc == 'car':
        if t >= TL.T_OUT1:  # dışarı geçişten sonra kamera yaklaşmasının tersi
            x = min(1.0, (t - TL.T_OUT1) / 0.5)
            z = lerp(3.0, 1.0, x * x * (3 - 2 * x))
            cx, cy = lerp(144, 90, x), lerp(228, 160, x)
            img = Image.new('RGB', (W, H))
            cam = draw_car_scene(img, t, cx, cy, z)
            return img, cam
        img = Image.new('RGB', (W, H))
        return img, draw_car_scene(img, t)
    if sc == 'engine':
        th = TL.theta(t)
        r = abs(TL.rate(t)) / TL.FPS
        n = int(min(24, max(1, math.ceil(r / 14.0))))
        if n == 1:
            img, cam = engine_frame(t, th)
        else:
            acc = None
            for k in range(n):
                tt = t + (k / n - 0.5) / TL.FPS
                im_, cam = engine_frame(tt, TL.theta(tt), TL.cam(t))
                a = np.asarray(im_, np.float32)
                acc = a if acc is None else acc + a
            img = Image.fromarray((acc / n).astype(np.uint8))
            cam = Cam(Image.new('RGB', (1, 1)), *TL.cam(t), sh=TL.shake(t))
        if 0 <= t - TL.FLASH_T < 0.25:
            x = 1 - (t - TL.FLASH_T) / 0.25
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 244, 210)), 0.85 * x)
        return img, cam
    if sc == 'trans_in':
        x = (t - TL.T_IN0) / (TL.T_IN1 - TL.T_IN0)
        z = lerp(1.0, 3.2, x * x)
        cx, cy = lerp(90, 144, min(1, x * 1.5)), lerp(160, 228, min(1, x * 1.5))
        a = Image.new('RGB', (W, H))
        draw_car_scene(a, t, cx, cy, z, engine_glow=min(1, x * 2))
        b, cam = engine_frame(t, TL.theta(t))
        return dissolve(a, b, max(0, (x - 0.45) / 0.5)), cam
    # trans_out
    x = (t - TL.T_OUT0) / (TL.T_OUT1 - TL.T_OUT0)
    b = Image.new('RGB', (W, H))
    draw_car_scene(b, t, 144, 228, 3.0, engine_glow=1 - x)
    th = TL.theta(t)
    acc = None
    n = 16
    for k in range(n):
        tt = t + (k / n - 0.5) / TL.FPS
        im_, cam = engine_frame(tt, TL.theta(tt), TL.cam(t))
        a = np.asarray(im_, np.float32)
        acc = a if acc is None else acc + a
    a = Image.fromarray((acc / n).astype(np.uint8))
    return dissolve(a, b, max(0, min(1, (x - 0.3) / 0.5))), cam


def frame(t):
    art, cam = art_frame(t)
    big = art.resize((W * 4, H * 4), Image.NEAREST).convert('RGBA')
    txt = draw_text_layer(t)
    if TL.scene(t) == 'engine':
        draw_labels(txt, t, cam)
    big.alpha_composite(txt.resize((TW * 2, TH * 2), Image.NEAREST))
    return big.convert('RGB')


def main():
    out = sys.argv[1]
    only = sys.argv[2:]
    if only:  # önizleme kareleri
        for s in only:
            frame(float(s)).save(out.replace('.png', '_%s.png' % s))
        return
    n = int(TL.DUR * TL.FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280',
                          '-r', str(TL.FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / TL.FPS).tobytes())
        if i % 60 == 0:
            print('kare', i, '/', n, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    main()
