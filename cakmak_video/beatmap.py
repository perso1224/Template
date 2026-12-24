# -*- coding: utf-8 -*-
"""Atari müziğinin vuruş ızgarası (130 bpm). Görüntüdeki kick efektleri ve zımba çakışları bu ızgaraya oturur.
`python3 beatmap.py` -> kicks.json"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DUR = 35.0
BPM = 130.0
P = 60.0 / BPM
PH = 0.101           # ilk vuruş

# bölümler: (başlangıç, bitiş, davul türü, kick şiddeti) — audio.py aynı tabloyu kullanır
SECTIONS = [
    (0.0, 2.6, 'four', 0.9),      # giriş: masada çakmak
    (2.6, 3.6, 'fill', 0.8),      # içe geçiş
    (3.6, 8.4, 'tense', 0.7),     # içine bakalım
    (8.4, 13.6, 'tense', 0.6),    # kıvılcım (ağır çekim)
    (13.6, 19.0, 'hats', 0.5),    # gaz açılır (ağır çekim)
    (19.0, 23.0, 'four', 0.75),   # ateş
    (23.0, 30.4, 'full', 1.0),    # hepsi bir arada
    (30.4, 31.2, 'fill', 0.8),    # dışarı
    (31.2, 35.0, 'four', 0.9),    # masa + döngü
]


def section(t):
    for s in SECTIONS:
        if s[0] <= t < s[1]:
            return s
    return SECTIONS[-1]


def beats():
    out = []
    i = 0
    while PH + i * P < DUR:
        out.append(PH + i * P)
        i += 1
    return out


def strength(i, t):
    _, _, kind, s = section(t)
    if kind == 'hats' and i % 4:
        return 0.35
    acc = 1.0 if i % 4 == 0 else (0.85 if i % 4 == 2 else 0.7)
    return max(0.35, min(1.0, s * acc))


if __name__ == '__main__':
    b = beats()
    st = [strength(i, t) for i, t in enumerate(b)]
    json.dump({'kicks': b, 'strength': st, 'period': P, 'phase': PH, 'beats': b, 'cut': DUR},
              open(os.path.join(HERE, 'kicks.json'), 'w'))
    print('vuruş', len(b), 'periyot %.4f' % P)
