"""Dark half-time trap drum + 808 engine. uret(bolumler, bpm) -> stems (2,N)."""
import subprocess, zlib, functools
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve
SR = 48000
SES = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/sesler/'
NOTALAR = []   # last render's 808 notes: (t, dur, midi_start, midi_end) for checks

# ---------------------------------------------------------------- helpers
def filt(x, tip, f, o=2): return sosfilt(butter(o, f, tip, fs=SR, output='sos'), x)
def norm(x, p=1.): return x * p / (np.abs(x).max() + 1e-9)
def tt(d): return np.arange(int(d*SR)) / SR
def fade(x, a=.0005, r=.008):
    x = x.copy(); na, nr = max(1, int(a*SR)), min(int(r*SR), len(x)//2)
    x[:na] *= np.linspace(0, 1, na); x[-nr:] *= .5+.5*np.cos(np.linspace(0, np.pi, nr)); return x
def oku(ad, d=None, dec=None):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', SES+ad+'.ogg', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(b, np.float32).astype(float); x = norm(x)
    x = x[max(0, np.argmax(np.abs(x) > .06)-20):]
    if d: x = x[:int(d*SR)]
    if dec: x = x*np.exp(-np.arange(len(x))/SR/dec)
    return fade(x)
def pitch(x, st):
    r = 2**(st/12); return np.interp(np.arange(0, len(x)-1, r), np.arange(len(x)), x)
def kat(*xs):
    y = np.zeros(max(len(x) for x in xs))
    for x in xs: y[:len(x)] += x
    return y
def koy(buf, x, t, g=1., pan=0.):
    i = int(round(t*SR)); N = buf.shape[1]
    if x.ndim == 1:
        a = (pan+1)*np.pi/4; x = np.stack([x*np.cos(a), x*np.sin(a)])*1.4142
    s = max(0, -i); e = min(x.shape[1], N-i)
    if e > s: buf[:, i+s:i+e] += g*x[:, s:e]

# ---------------------------------------------------------------- sounds
@functools.lru_cache(None)
def kit():
    r = np.random.default_rng(66); K = {}
    # kick: fast sweep, clipped, 150 ms
    t = tt(.17); f = 49 + 95*np.exp(-t/.020) + 420*np.exp(-t/.0045)
    b = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-(t/.068)**1.7)
    k = np.tanh(3.4*b)*.9
    k = kat(k, .5*filt(filt(r.normal(size=len(t)), 'high', 1800), 'low', 9000)*np.exp(-t/.0028)*.35,
            .30*filt(oku('_kick909', .09, .03), 'high', 700), .25*filt(oku('_kickklub', .1, .03), 'high', 300))
    k = np.tanh(1.5*k + .0); K['kick'] = norm(fade(filt(k, 'high', 32), .0003, .03))
    # clap/snare: body + crack + three claps, then clipping and room
    t = tt(.26); n = r.normal(size=len(t))
    body = (np.sin(2*np.pi*np.cumsum(178+130*np.exp(-t/.011))/SR)*np.exp(-t/.055) + .5*np.sin(2*np.pi*np.cumsum(327+160*np.exp(-t/.008))/SR)*np.exp(-t/.035))
    crack = filt(filt(n, 'high', 1500), 'low', 11000)*np.exp(-t/.062)
    c808 = filt(oku('_clap808', .3, .13), 'high', 500); c909 = filt(oku('_clap909', .3, .11), 'high', 400)
    c1 = filt(pitch(oku('_clap1', .35, .10), -2), 'high', 250); s9 = pitch(oku('_trampet909', .25, .08), -3)
    c = kat(.95*norm(body), .55*norm(crack), .75*norm(c808), .6*norm(c909), .6*norm(c1), .6*norm(s9))
    c = np.tanh(1.7*c); c = filt(c, 'high', 130)
    c = c + .35*filt(c, 'band', [2500, 6500], 1)
    dry = norm(fade(c, .0004, .06))
    ti = tt(.38)
    ir = np.stack([filt(filt(r.normal(size=len(ti)), 'low', 7000), 'high', 350) for _ in 'LR'])*np.exp(-ti/.075)
    ir[:, :int(.009*SR)] = 0
    for d, g in ((.011, 9), (.017, -7), (.026, 6), (.037, 5)): ir[0, int(d*SR)] += g; ir[1, int((d+.0023)*SR)] += g*.9
    def oda(x, w): 
        wet = np.stack([fftconvolve(x, h) for h in ir]); wet *= w/np.abs(wet).max(); wet[:, :len(x)] += x; return wet
    K['oda'] = oda; K['clap'] = oda(dry, .30); K['clapsert'] = oda(np.tanh(2.2*dry)/.98, .42)
    K['snr'] = norm(fade(np.tanh(2*kat(.8*norm(body), .7*norm(crack), .7*norm(s9))), .0004, .05))   # dry roll snare
    K['tersclap'] = fade(oda(norm(kat(norm(crack), norm(c808))), .7).sum(0)[:int(.42*SR)][::-1]*np.linspace(0, 1, int(.42*SR))[:]**1.5, .02, .004)
    # hats: detuned metal squares + noise + 909 transient, 3 round robins
    def metal(d, dec, seed, k=1.):
        q = np.random.default_rng(seed); t = tt(d)
        m = sum(np.sign(np.sin(2*np.pi*f*k*t+q.uniform(0, 6))) for f in (2*205.3, 2*304.4, 2*369.6, 2*522.7, 2*800., 2*540.))
        m = filt(m, 'high', 7200, 4)/3; nn = filt(q.normal(size=len(t)), 'high', 8200, 4)
        return norm((m+.7*nn)*np.exp(-t/dec))
    h9 = filt(oku('_hat909', None, .02), 'high', 6000)
    K['hat'] = [norm(fade(np.tanh(1.6*kat(metal(.075, .017+.003*i, i+1), .6*norm(h9))), .0003, .02)) for i in range(3)]
    K['hats'] = {(i, s): fade(pitch(K['hat'][i], s), .0002, .01) for i in range(3) for s in range(-9, 10)}
    o = kat(metal(.42, .16, 9, .97), .5*filt(oku('_acik909', .4, .14), 'high', 5500))
    K['open'] = norm(fade(np.tanh(1.4*norm(o)), .001, .08))
    # percussion
    K['rim'] = norm(np.tanh(2*filt(oku('_rim808', .12, .03), 'high', 350)))
    t = tt(.14); K['tik'] = norm(fade(np.sin(2*np.pi*1480*t+2.5*np.exp(-t/.01)*np.sin(2*np.pi*2310*t))*np.exp(-t/.022)))
    t = tt(.35); K['tom'] = norm(fade(np.tanh(2*np.sin(2*np.pi*np.cumsum(138+95*np.exp(-t/.03))/SR)*np.exp(-t/.10))+.12*filt(r.normal(size=len(t)), 'high', 2000)*np.exp(-t/.012)))
    K['metal'] = norm(fade(sum(np.sin(2*np.pi*f*tt(.6)+i)*np.exp(-tt(.6)/d) for i, (f, d) in enumerate(((739.99, .16), (1108.7, .12), (1987, .07), (3121, .05), (4713, .03))))))
    K['shk'] = norm(fade(filt(filt(r.normal(size=int(.09*SR)), 'high', 4500), 'low', 11000)*np.sin(np.linspace(0, np.pi, int(.09*SR)))**2))
    # fx
    cy = filt(pitch(oku('_simbal', 1.6), -4), 'high', 900)
    L = int(1.75*SR); v = np.zeros(L); v[:min(L, len(cy))] = cy[:L]; tv = np.arange(L)/SR
    v = norm(v) + .5*filt(r.normal(size=L), 'band', [700, 6000])*np.exp(-tv/.5)
    ters = lambda s: fade(np.roll(v, s)[::-1]*np.exp(-(tv[::-1])/.42), .05, .004)
    K['ters'] = np.stack([norm(ters(0)), norm(ters(331))])
    d = [filt(filt(oku(a, 2.8, .8), 'high', 70), 'low', 6500) for a in ('_darbe1', '_darbe2')]
    t = tt(2.6); boom = np.sin(2*np.pi*np.cumsum(46.25+70*np.exp(-t/.06))/SR)*np.exp(-t/.38)
    imp = np.stack([kat(.7*norm(d[j]), .55*boom, .35*norm(cy)) for j in (0, 1)])
    imp = np.tanh(1.4*imp); lo = filt(imp.mean(0), 'low', 130); K['imp'] = np.stack([norm(fade(lo+x-filt(x, 'low', 130), .001, .4)) for x in imp])
    return K

# ---------------------------------------------------------------- patterns
# 808: "step:len@interval>glideTo" ; x = no kick under it ; after | = extra kicks. 16 steps/bar, clap on 8.
B = {
'verse': ["0:5 6:2 10:4.5|", "0:3 3:4 11:2x 13:3@7|", "0:6.5 10:2 12:4@0>12|7", "0:2 3:2x 6:1.7 11:3|14",
          "0:5.5 7:1x 10:3 14:2@-5|", "0:3 3:3 6:1.5 10:5@12>0|", "0:7 11:1.5 13:3@10>7|3", "0:2.5 3:4.5|10"],
'verse2': ["0:3 3:3x 7:1 10:3 13:3|", "0:6 6:1.7@12x 11:5@0>7|", "2:4 6:2 10:2x 12:2 14:2@-5|0", "0:7 10:5@0>12|3 13",
           "0:2 2:2x 5:3 10:4 14:1.5@7|", "0:4 6:2@10>12 11:4|14", "0:3 3:3 10:1.5 11.5:1.5x 13:3|6", "0:7.5@12>0|10 11"],
'hook': ["0:3 3:3 6:2 10:3 13:3@0>12|", "0:2.5 3:4.5@0>7 10:2 12:1.5x 14:2|", "0:3 3:2x 5:3 10:4@12>0 14:2|7", "0:6 6:1.7 11:1.5 13:3@7>12|3",
         "0:3 3:3 6:1.5x 7.5:1 10:5.5|14", "0:2 2:1.5x 4:3.7 10:2 12:4@0>-5|7", "0:3 3:4@12>0 10:1.5 11.5:1.5 13:3|6", "0:4 4:3.5@0>12|10 11"],
'hook2': ["0:3 3:1.5x 5:3 10:1.5 11.5:4|14", "0:7@0>12 10:3 13:3@10|3 6", "0:3 3:3 6:2@7 11:5@0>12|10", "0:2.5 3:2 6:2 10:1x 11:1x 12:4@12>0|14",
          "0:1.5 1.5:1.5x 3:4.5 10:3@0>7 13:3|", "0:6 7:1x 10:2 12:2 14:2@12|3", "0:3 3:5@0>-5 10:3 13:3@0>12|6 7", "0:2 3:2 6:1.8@12>0|10 11"],
# triplet grid (8th triplet = 2.667 steps)
'switch': ["0:7.5@12>0|", "0:2.4 2.667:4.6 13.333:2.5@7|", "0:5@0>12 10.667:2 13.333:2.6|", "0:7.5|10.667 13.333",
           "0:2.4 5.333:2.2@10>12 10.667:5|", "0:7.8@7>0 13.333:2.5x|", "0:1.2 1.333:1.2x 2.667:5 12:4@0>12|", "0:7@0>-12|"],
'giris': ["0:12|", "", "10:5x@0>12|", "", "0:7|", "13:3x@7|", "0:12@12>0|", "0:3|"],
'kopru': ["0:14x@0>12|", "", "0:7x 10:5x@7>0|", "12:4x|", "0:14x@12>0|", "6:8x|", "0:7|10", "0:5@0>-12|"],
'son': ["0:6 10:5|", "0:7|3", "0:3 3:4 11:4@0>12|", "0:7|", "0:6 11:4|", "0:12@12>0|", "0:7|", "0:14@0>-12|"]}
# hats: one cell per beat
H8 = {'a': [0, 2], 'b': [0, 1, 2, 3], 'c': [0, 1, 2], 'd': [0, 2, 3], 'g': [0], '.': [], 't': [0, 4/3, 8/3], 'u': [2], 'o': [0], 'p': [0, 1],
 's': [i*2/3 for i in range(6)], 'r': [0, 2, 2.5, 3, 3.5], 'R': [i/2 for i in range(8)], 'q': [0, 2, 3, 3.25, 3.5, 3.75], 'e': [0, 1, 2, 2.5, 3],
 'z': [0, 1]+[2+i/3 for i in range(6)], 'Q': [0, 1]+[2+i/4 for i in range(8)], 'y': [0, 1, 1.75, 2.35, 2.8, 3.15, 3.4, 3.6, 3.8], 'k': [0, 2, 2+2/3, 3+1/3]}
H = {
'verse': ["aaar", "adas", "aabk", "arto", "acaq", "daab", "aska", "ar.Q"],
'verse2': ["abak", "adrO"[:3]+"o", "tabz", "aaqa", "dasa", "abeo", "ktar", "aRg."],
'hook': ["abrb", "bzdq", "adso", "bebR", "adyb", "sbao", "bqdz", "bRtQ"],
'hook2': ["bdbs", "rbeo", "bbQd", "tsby", "ebbq", "dzbo", "bRak", "Qbs."],
'switch': ["tg.t", "gto.", "t.st", "g.tQ", "ttg.", ".tos", "gst.", "t.gR"],
'giris': ["g.g.", "gua.", "g.at", "a.gr", "ag.a", "gtu.", "aaok", "arg."],
'kopru': ["g...", ".u.t", "g.t.", "..gs", "t...", "g.uo", "at.t", "tsR."],
'son': ["aaak", "ada.", "atgo", "a.ar", "aag.", "gta.", "g.g.", "g..."]}
# percussion: r rim, i tick, m metal, w tom, h shaker  "letter step"
P = {
'verse': ["r7", "r5 r13", "i3 r14.5", "m0 r7", "r7 h11 h15", "r2.667 r5.333", "i11 i12.5 r15", "w12 w13.5 w15"],
'verse2': ["r7 i13", "w14 w15", "r3 r5 h12", "m4 r15", "r7 r11 i14", "i2 i3.5 r13", "h6 r7 w15", "w10.667 w12 w13.333"],
'hook': ["r7 h2 h6 h14", "r5 i11 r15", "m0 r7 w15", "r2.667 r5.333 i13", "h2 h6 r7 r13.5", "i3 i4.5 w14 w15", "r7 m12", "w10 w11.5 w13"],
'hook2': ["m0 r7 r15", "h2 h6 h10 i13", "r5 w6 w7 r14", "i2.667 i4 i5.333 r15", "r7 h11 h15", "m4 r13", "w3 r7 r11.5 i14", "w10 w11 w13"],
'switch': ["m0 r10.667", "r5.333 r13.333", "i2.667 i4 i5.333", "w10.667 w12 w13.333", "m8 r14.667", "r2.667 r4", "i10.667 i13.333", "w9.333 w10.667 w12"],
'giris': ["", "r7", "", "i10.667 i13.333", "m0", "r7", "r5 i14", "w12 w14"],
'kopru': ["m0", "r10.667", "i5.333", "", "m4", "r7 r14.667", "i10.667 i12", "w8 w10.667 w13.333"],
'son': ["r7", "", "m0 r13", "r7", "", "i11", "m0", ""]}
OLC = [6, 8, 9, 11, 1, 2, 4]   # F# natural minor pitch classes
def gam(m):
    while int(round(m)) % 12 not in OLC: m -= 1
    return m
def koklu(b, iv):   # interval on root b, pulled into the scale
    return b if iv == 0 else (b+iv if iv % 12 == 0 else gam(b+iv))
SIRA2 = [0, 5, 2, 1, 4, 3, 6, 7]   # 2nd pass through a phrase: re-ordered + mutated
def parse(s):
    p, _, k = s.partition('|'); nt = []
    for w in p.split():
        kick = 'x' not in w; w = w.replace('x', ''); a, _, iv = w.partition('@'); st, ln = map(float, a.split(':'))
        i0, _, i1 = iv.partition('>'); i0 = float(i0 or 0); nt.append([st, ln, i0, float(i1) if i1 else i0, kick])
    return nt, [float(x) for x in k.split()]

def uret(bolumler, bpm=132.14):
    K = kit(); bar = 240/bpm; st = bar/16; nb = len(bolumler); N = int(round(nb*bar*SR))
    S = {k: np.zeros((2, N)) for k in ('kick', '808', 'clap', 'hat', 'perc', 'fx')}
    kicks, notes, opens, closed = [], [], [], []; NOTALAR.clear(); onceki = None
    say = {}
    for b, m in enumerate(bolumler):
        tip, i, n = m['tip'], m.get('i', 0), m.get('n', 8); T = b*bar
        rn = np.random.default_rng([b+7, zlib.crc32(tip.encode())])
        son = i == n-1; ilk = i == 0
        sonraki = bolumler[b+1] if b+1 < nb else None
        gecis = sonraki is not None and sonraki.get('i', 0) == 0
        if ilk: say[tip] = say.get(tip, -1)+1
        if gecis and sonraki['tip'] != 'yok': koy(S['fx'], K['ters'], T+bar-K['ters'].shape[1]/SR, .55 if 'hook' in sonraki['tip'] else .38)
        if tip == 'yok': onceki = tip; continue
        tur = i//8 + say[tip]; j = i % 8; jj = j if tur % 2 == 0 else SIRA2[j]
        if son and n % 8 and n >= 4: jj = 7
        hook = 'hook' in tip; sert = hook or tip == 'switch'
        if ilk and (hook or tip in ('switch', 'verse', 'verse2', 'son')) and b: koy(S['fx'], K['imp'], T, .62 if sert else .42)
        # how this bar ends: step from which each group drops out
        dol = None; kes = {'808': 16, 'hat': 16, 'perc': 16}
        if tip in ('verse', 'verse2', 'hook', 'hook2', 'switch'):
            if son or j == 7: dol = ('rulo', 'uclu', 'sus', 'tom')[(b//8+tur+len(tip)) % 4]
            elif j == 3: dol = ('kucuk', 'hatsiz', 'cift')[(b//4) % 3]
        if dol in ('rulo', 'uclu', 'tom'): kes = {'808': 12 if dol != 'tom' else 10, 'hat': 12, 'perc': 12}
        if dol == 'sus': kes = {'808': 9, 'hat': 16, 'perc': 9}
        if dol == 'hatsiz': kes['hat'] = 12
        # 808 + kick
        nt, ek = parse(B[tip][jj])
        if tur >= 1 and j not in (0, 7) and nt:     # mutate repeats
            z = rn.integers(4)
            if z == 0 and len(nt) > 2: nt.pop(1)
            elif z == 1 and nt[-1][0] < 13 and nt[-1][1] > 2.5 and nt[-1][2] == nt[-1][3]: nt[-1][3] = 12.
            elif z == 2: ek = ek+[7. if tip != 'switch' else 6.667]
            elif z == 3 and nt[-1][0] >= 10: nt[-1][2] = 12. if nt[-1][2] == 0 else 0.
        for s, l, a, z, kv in nt:
            if s >= kes['808']: continue
            kok = m['kok2'] if s >= 8 and m.get('kok2') else m['kok']; kok = kok if kok >= 27 else kok+12
            a = 0. if s == 0 and a not in (0., 12., 7.) else a
            notes.append([T+s*st, min(l, 16-s, kes['808']-s+.0)*st, koklu(kok, a), koklu(kok, z), {'switch': 1.45, 'hook': 1.2, 'hook2': 1.25, 'giris': .75, 'kopru': .8}.get(tip, 1.), .92 if s % 4 else 1.])
            if kv: kicks.append((T+s*st, 1. if s in (0, 10) else .9))
        kicks += [(T+s*st, .8) for s in ek if s < kes['808']]
        # clap / snare
        if tip in ('verse', 'verse2', 'hook', 'hook2', 'switch', 'son') or (tip == 'giris' and i >= n//2) or (tip == 'kopru' and i >= n-2):
            g = {'verse': .9, 'verse2': .93, 'switch': .98, 'giris': .6, 'kopru': .7, 'son': .82}.get(tip, 1.)
            koy(S['clap'], K['clapsert' if sert else 'clap'], T+8*st, g)
            if hook and j in (1, 5): koy(S['clap'], K['clap'], T+(15 if j == 1 else 14.5)*st, .38)
            if tip == 'verse2' and j in (2, 6): koy(S['clap'], K['clap'], T+13*st, .3)
            if tip == 'switch' and j in (1, 4): koy(S['clap'], K['clap'], T+13.333*st, .42)
            if sert and j in (0, 4) or (tip[:5] == 'verse' and j == 4): koy(S['fx'], K['tersclap'], T+8*st-len(K['tersclap'])/SR, .22)
        # hats
        kod = H[tip][jj]
        if tur >= 1 and j != 7:
            kod = list(kod); q = rn.integers(4); kod[q] = {'a': 'd', 'b': 'e', 'r': 'k', 'd': 'z', 't': 's', 's': 'r', 'k': 'q', 'e': 'b', 'z': 'Q', 'g': 'a'}.get(kod[q], 'a'); kod = ''.join(kod)
        if kod == onceki: kod = kod[1:]+kod[0]
        onceki = kod
        if dol == 'sus': kod = kod[:2]+'.Q' if hook else kod[:2]+'..'
        hg = {'giris': .62, 'kopru': .6, 'son': .8, 'switch': .92, 'verse': .85, 'verse2': .9}.get(tip, 1.)
        for v, h in enumerate(kod):
            c = H8[h]; rulo = len(c) >= 5 and h != 'e'; yon = rn.choice([-1, 1]); derin = rn.integers(3, 8); rp = rn.uniform(-.5, .5)
            for q, x in enumerate(c):
                s = v*4+x
                if s >= kes['hat']: continue
                u = q/max(1, len(c)-1)
                if rulo and x >= 1.5: ps = int(round(yon*derin*u)); g = .42+.48*(u if yon > 0 else 1-.6*u); pan = rp*(2*u-1)
                else: ps = int(rn.integers(-1, 2)); g = 1. if x == 0 and v % 2 == 0 else .82 if x == 0 else .66 if x == 2 else .46; pan = .12
                g *= hg*rn.uniform(.9, 1.06)
                closed.append((T+s*st+(0 if x == 0 or rulo else rn.uniform(-.001, .005)), ps, g, pan))
            if h == 'o': opens.append((T+(v*4+2)*st, hg*.62))
        if hook and j in (0, 4): opens.append((T+14*st, .5))
        # perc
        for w in P[tip][jj].split():
            s = float(w[1:]); 
            if s >= kes['perc'] and dol != 'tom': continue
            ad, pn, g = {'r': ('rim', .38, .6), 'i': ('tik', -.55, .34), 'm': ('metal', -.35, .38), 'w': ('tom', .22, .62), 'h': ('shk', .6, .42)}[w[0]]
            x = K[ad]
            if ad == 'tom': x = pitch(x, -s/2+5); pn = -.4+s/16*.8
            elif ad == 'tik': x = pitch(x, rn.choice([0, 3, -4]))
            if (b+int(s)) % 2 and ad in ('rim', 'tik'): pn = -pn
            koy(S['perc'], x, T+s*st, g*rn.uniform(.85, 1.05), pn)
            if ad in ('rim', 'metal') and j % 2: # dotted echo throws
                for e in (1, 2): koy(S['perc'], filt(x, 'low', 3500/e), T+(s+3*e)*st, g*.32**e, -pn)
        # fills
        if dol == 'rulo':
            c = list(np.arange(12, 14, .5))+list(np.arange(14, 16, .25))
            for q, s in enumerate(c): koy(S['fx'], pitch(K['snr'], -5+q*.9), T+s*st, .16+.36*(q/len(c))**1.3, .3*np.sin(q))
        elif dol == 'uclu':
            for q, s in enumerate((12, 12+4/3, 12+8/3, 12+10/3)): koy(S['fx'], pitch(K['snr'], (4, 0, -4, -7)[q]), T+s*st, .34+.06*q, (-.4, .4, -.2, 0)[q])
        elif dol == 'tom':
            for q, s in enumerate((10, 11, 12, 12.667, 13.333, 14, 15)): koy(S['fx'], pitch(K['tom'], (5, 5, 2, 0, -2, -5, -9)[q]), T+s*st, .42+.02*q, -.5+q/6)
        elif dol == 'kucuk':
            for q, s in enumerate((14, 14.5, 15, 15.5)): koy(S['fx'], pitch(K['snr'], 2+q), T+s*st, .13+.07*q, .2)
        elif dol == 'cift':
            koy(S['clap'], K['clap'], T+14*st, .45); koy(S['clap'], K['clap'], T+15*st, .6)
    # --- render hats (open choked by next closed)
    closed.sort(); ct = np.array([c[0] for c in closed]+[1e9])
    for q, (t, ps, g, pan) in enumerate(closed): koy(S['hat'], K['hats'][(q % 3, max(-9, min(9, ps)))], t, .30*g, pan)
    for t, g in opens:
        nx = ct[np.searchsorted(ct, t+.03)]-t; x = K['open'][:max(int(.05*SR), int(min(nx, .42)*SR))]
        koy(S['hat'], fade(x, .001, .012), t, .34*g, -.2)
    # --- kick + duck curve
    kt = {}
    for t, g in kicks: kt[round(t, 4)] = max(g, kt.get(round(t, 4), 0))
    duck = np.ones(N); pre = int(.004*SR); td = np.arange(int(.2*SR))/SR
    eg = np.concatenate([1-.62*(.5-.5*np.cos(np.linspace(0, np.pi, pre))), 1-.62*np.exp(-(td/.045)**1.5)])
    sk = []
    for t, g in sorted(kt.items()):
        if sk and t-sk[-1][0] < .8*st: continue      # no flamming kicks
        sk.append((t, g))
    for t, g in sk:
        koy(S['kick'], K['kick'], t, .74*g); i = int(round(t*SR))-pre; s = max(0, -i); e = min(len(eg), N-i)
        if e > s: duck[i+s:i+e] = np.minimum(duck[i+s:i+e], eg[s:e])
    # --- 808: mono voice, phase restarts at zero, saturation driven by envelope
    notes.sort(key=lambda x: x[0]); sub = np.zeros(N); kir = np.zeros(N)
    for q, (t, d, a, z, dr, v) in enumerate(notes):
        if q+1 < len(notes): d = min(d, notes[q+1][0]-t)
        i0 = int(round(t*SR)); L = min(int(d*SR), N-i0)
        if L < 400: continue
        x = np.arange(L)/SR; p = np.full(L, float(a))
        if a != z:
            gt = min(.13, d*.3); bas = d*.42; u = np.clip((x-bas)/gt, 0, 1); p += (z-a)*u*u*(3-2*u)
        NOTALAR.append((t, L/SR, a, z))
        p += 17*np.exp(-x/.011)
        ph = 2*np.pi*np.cumsum(440*2**((p-69)/12))/SR
        env = v*(.72+.28*np.exp(-x/.09))*np.exp(-x/1.5)
        w = np.sin(ph)+.10*np.sin(2*ph)
        y = np.tanh(1.75*dr*env*w)
        h = np.tanh(6.5*dr*env*(np.sin(ph)+.35*np.sin(2*ph+.4)))-.6*np.tanh(1.2*env*np.sin(ph))
        r = min(int(.022*SR), L//3); e = np.ones(L); e[-r:] = .5+.5*np.cos(np.linspace(0, np.pi, r)); na = 72; e[:na] *= np.linspace(0, 1, na)
        sub[i0:i0+L] += y*e; kir[i0:i0+L] += h*e*dr**.5
    kir = filt(filt(kir, 'high', 170, 2), 'low', 1400, 2)
    y = filt(sub, 'low', 420, 1)+1.0*kir
    y = filt(np.tanh(1.0*y), 'high', 26, 2)*duck*.6
    S['808'][:] = y
    # --- bus glue
    S['clap'] = np.tanh(S['clap']*1.5)*.72; S['perc'] = filt(S['perc'], 'high', 90)*.45; S['fx'] = np.tanh(S['fx'])*.6
    S['hat'] = filt(S['hat'], 'high', 400)*.9
    nf = int(.004*SR)
    for x in S.values(): x[:, -nf:] *= np.linspace(1, 0, nf)
    return S

if __name__ == '__main__':
    import time, sys, wave
    yap = [('giris', 8), ('hook', 8), ('verse', 16), ('hook2', 8), ('switch', 8), ('kopru', 4), ('verse2', 8), ('hook', 8), ('son', 4)]
    r = [30, 30, 37, 26, 30, 28, 35, 37]; bl = []
    for tp, n in yap: bl += [dict(kok=r[(len(bl)) % 8], tip=tp, i=0, n=n) | dict(kok=r[(len(bl)+k) % 8], i=k) for k in range(n)]
    t0 = time.time(); S = uret(bl); print('bars', len(bl), 'sec', round(time.time()-t0, 1))
    db = lambda x: round(20*np.log10(x+1e-9), 1)
    for k, x in S.items():
        print(k, x.shape, 'peak', db(np.abs(x).max()), 'rms', db(np.sqrt((x**2).mean())), 'nan', int((~np.isfinite(x)).sum()), 'dc', round(x.mean(), 5))
    y = S['808'][0]; F = np.abs(np.fft.rfft(y))**2; f = np.fft.rfftfreq(len(y), 1/SR)
    print('808 >150Hz %', 100*F[f > 150].sum()/F.sum(), '150-900 %', 100*F[(f > 150) & (f < 900)].sum()/F.sum())
    print('808 maxstep', np.abs(np.diff(y)).max(), ' >3k residual peak dB', db(np.abs(sosfiltfilt(butter(4, 3000, 'high', fs=SR, output='sos'), y)).max()))
    lo = sosfiltfilt(butter(2, 160, 'low', fs=SR, output='sos'), y); C = []
    def olc(t0, t1, m):
        s = lo[int(t0*SR):int(t1*SR)]; z = np.where((s[:-1] < 0) & (s[1:] >= 0))[0]
        if len(z) < 5: return
        z = z + s[z]/(s[z]-s[z+1]); C.append(1200*np.log2((len(z)-1)*SR/(z[-1]-z[0])/(440*2**((m-69)/12))))
    for t, d, a, z in NOTALAR:
        if a == z and d > .3: olc(t+.13, t+d-.04, a)
        if a != z and d > .4: olc(t+d*.42+min(.13, d*.3)+.03, t+d-.04, z)
    C = np.array(C); print('808 notes', len(NOTALAR), 'glides', sum(a != z for _, _, a, z in NOTALAR), 'measured', len(C), 'cents median', np.median(C), 'p95|c|', np.percentile(np.abs(C), 95), 'max', np.abs(C).max())
    M = sum(S.values()); print('sum peak', db(np.abs(M).max()), 'rms', db(np.sqrt((M**2).mean())))
    q = int(round(240/132.14*SR)); hs = [np.round(np.abs(S['hat'][0, int(b*240/132.14*SR):][:q-9]).reshape(-1), 1) for b in range(72)]
    e = [np.array([x[i:i+1362].max() for i in range(0, len(x)-1362, 1362)]) > .02 for x in hs]; print('identical adjacent hat bars', [b for b in range(71) if (e[b] == e[b+1]).all()])
    ofs = 0
    for tp, n in yap:
        a, c = int(ofs*240/132.14*SR), int((ofs+n)*240/132.14*SR); print(tp, {k: db(np.sqrt((x[:, a:c]**2).mean())) for k, x in S.items()}); ofs += n
    w = wave.open(sys.path[0]+'/davul2_test.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(M.T*.7, -1, 1)*32767).astype('<i2').tobytes()); w.close()
