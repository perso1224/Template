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
    (0.0, 3.0, 'four', 0.9),       # giriş: uçuş
    (3.0, 4.0, 'fill', 0.8),       # içe geçiş
    (4.0, 10.2, 'tense', 0.7),     # içine bakalım
    (10.2, 16.2, 'four', 0.7),     # fan
    (16.2, 23.6, 'tense', 0.7),    # sıkıştırma
    (23.6, 30.0, 'four', 0.85),    # yanma
    (30.0, 36.0, 'four', 0.8),     # türbin
    (36.0, 41.6, 'hats', 0.6),     # iki mil
    (41.6, 47.0, 'full', 1.0),     # tam gaz
    (47.0, 48.0, 'fill', 0.8),     # dışarı
    (48.0, 99.0, 'four', 0.9),     # uçuş + döngü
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
