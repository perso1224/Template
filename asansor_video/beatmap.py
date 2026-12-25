# -*- coding: utf-8 -*-
"""Atari müziğinin vuruş ızgarası (130 bpm). Görüntüdeki kick efektleri bu ızgaraya oturur.
`python3 beatmap.py` -> kicks.json"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DUR = 1551 / 30.0      # 112 vuruş: döngü vuruşa oturur
BPM = 130.0
P = 60.0 / BPM
PH = 0.101

SECTIONS = [
    (0.0, 3.0, 'four', 0.9),       # giriş: lobi
    (3.0, 4.0, 'fill', 0.8),       # içe geçiş
    (4.0, 10.0, 'tense', 0.7),     # içine bakalım
    (10.0, 16.0, 'four', 0.7),     # motor
    (16.0, 22.0, 'four', 0.75),    # karşı ağırlık
    (22.0, 24.9, 'tense', 0.7),    # halatlar
    (24.9, 30.0, 'four', 0.9),     # düşüş
    (30.0, 33.0, 'full', 1.0),     # fren
    (33.0, 37.6, 'hats', 0.6),     # güvende
    (37.6, 47.0, 'full', 1.0),     # hepsi bir arada
    (47.0, 48.0, 'fill', 0.8),     # dışarı
    (48.0, 99.0, 'four', 0.9),     # lobi + döngü
]


def section(t):
    for s in SECTIONS:
        if s[0] <= t < s[1]:
            return s
    return SECTIONS[-1]


def beats():
    return [PH + i * P for i in range(int((DUR - PH) / P) + 1) if PH + i * P < DUR - 0.05]


def strength(i, t):
    _, _, kind, s = section(t)
    if kind == 'hats' and i % 4:
        return 0.35
    acc = 1.0 if i % 4 == 0 else (0.85 if i % 4 == 2 else 0.7)
    return max(0.35, min(1.0, s * acc))


if __name__ == '__main__':
    b = beats()
    json.dump({'kicks': b, 'strength': [strength(i, t) for i, t in enumerate(b)], 'period': P, 'phase': PH,
               'beats': b, 'cut': DUR}, open(os.path.join(HERE, 'kicks.json'), 'w'))
    print('vuruş', len(b))
