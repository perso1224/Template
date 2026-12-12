# E20 custom EQ preset: "Trap / Hip-hop v1"

Built on QCY's own **Default** voicing (panel id 1, master −10 dB), so the factory driver correction stays in place.

| Hz | Gain dB | Q | Type | Change vs Default |
|----|---------|---|------|-------------------|
| 20 | −1.0 | 0.6 | 2 | new: light infrasonic trim (Heavy Bass uses −3) |
| **50** | **+9.0** | 0.6 | 2 | Default +2.5 @ 55 Hz → 808 / sub-bass |
| 215 | −11.0 | 0.8 | 2 | −12 → −11 (a bit more kick body) |
| 568 | −10.5 | 0.5 | 2 | same |
| 1241 | −0.7 | 1.0 | 2 | same |
| 2481 | +8.0 | 1.3 | 2 | 8.7 → 8.0 (vocal presence, less harsh) |
| 5000 | +8.0 | 1.0 | 2 | 9.0 → 8.0 (less sibilance) |
| 6200 | −9.0 | 1.8 | 2 | same (driver notch) |
| 8000 | +9.5 | 1.5 | 3 | 9.0 → 9.5 (hi-hats) |
| 21599 | 0.0 | 0.7 | 2 | pad, as in other presets |

Master −11 dB (Default −10), index 255 = custom (PairFree).

Model (RBJ biquads at 44.1 kHz; **assumes type 2 = peaking, type 3 = high shelf: HYPOTHESIS**): peak response +1.3 dB vs Default's +1.9 dB, so no extra clipping headroom used.
Before the 50 Hz bump went from +7 to +9 (+7 gave +3.3 dB at 50 Hz vs Default), the model also showed +1.3 dB at 100 Hz and about −1 dB from 1–3 kHz. No measurement exists; the effect is subjective until measured.

Write frame (sn 0x0A, 84 bytes, safety `setting_write`):
```
FEDCBAC0FF004C0A2249FFB4FB14009CFF3C0002320084033C0002D700B4FB5000023802E6FB320002D904BAFF640002B10920038200028813200364000238187CFCB40002401FB6039600035F540000460002EF
```
Restore: pick any preset in the QCY app (zero risk), or re-write Heavy Bass (OBS-011).
Status: proposed, not yet sent.
