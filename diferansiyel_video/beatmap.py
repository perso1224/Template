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
    (0.0, 10.0, 'four', 0.9),      # virajdaki araba
    (10.0, 11.0, 'fill', 0.8),     # içe geçiş
    (11.0, 18.2, 'tense', 0.7),    # içine bakalım
    (18.2, 25.0, 'four', 0.7),     # güç girişi
    (25.0, 31.8, 'four', 0.75),    # düz yol
    (31.8, 39.4, 'full', 0.9),     # viraj
    (39.4, 43.5, 'tense', 0.8),    # buz
    (43.5, 47.0, 'full', 1.0),     # hepsi bir arada
    (47.0, 48.0, 'fill', 0.8),
    (48.0, 99.0, 'four', 0.9),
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
