# E20 custom EQ preset: "Adaptive + Bass v1"

User preference (2026-12-12): QCY's "Adaptive Audio" EQ sounds best; wants that character, for pop-rap / trap / hip-hop.

Base: the panel's **Adaptive Audio** curve (id 9, master −10 dB, PairFree devices.json). Only one band changed:

| Hz | Gain dB | Q | Type | Change |
|----|---------|---|------|--------|
| 25 | 0.0 | 0.5 | 0 | same |
| **50** | **+8.0** | **0.6** | 2 | was 55 Hz +2.6 dB Q0.5 → sub-bass / 808 |
| 215 | −11.1 | 0.8 | 2 | same |
| 568 | −9.6 | 0.5 | 2 | same |
| 1581 | −0.8 | 1.0 | 2 | same |
| 2481 | +9.5 | 1.3 | 2 | same |
| 4560 | +6.4 | 1.0 | 2 | same |
| 6145 | +5.5 | 3.3 | 2 | same |
| 8900 | +9.0 | 1.5 | 3 | same |
| 21599 | 0.0 | 0.7 | 2 | same |

Master −10 dB (same as Adaptive). Index 255 (custom).

Model (RBJ, 44.1 kHz; type 2 = peaking, type 3 = high shelf assumed, HYPOTHESIS): identical to Adaptive above about 300 Hz, the same peak (+2.2 dB at about 11.8 kHz, so no added clipping risk), **+5.4 dB at 50 Hz, +2.5 dB at 100 Hz**.

Caveat: when "Adaptive Audio" (index 9) is active, the earbuds report only 2 bands (500 Hz / 2200 Hz +1 dB, type 1; OBS-010). The firmware may run extra adaptive processing for index 9. This custom curve copies the panel's static curve under index 255, so any such dynamic part is NOT reproduced. Compare by ear.

Write frame (sn 0x0B, safety `setting_write`):
```
FEDCBAC0FF004C0B2249FF18FC19000000320000320020033C0002D700AAFB500002380240FC3200022D06B0FF640002B109B603820002D0118002640002011826024A0102C42284039600035F540000460002EF
```
Restore: choose "Adaptive Audio" in the QCY app.
Status: proposed, not yet sent.

## Result (2026-12-12)
Sent by the user. Verdict: **"yok bu kotu oldu"** (it sounds bad). No read-back.
Status: **rejected**. Restore: Adaptive Audio in the QCY app.
Hypotheses (unverified): (a) index 9 runs firmware-side adaptive processing that a static curve cannot copy; (b) +8 dB at 50 Hz is boomy or distorts on this driver; (c) the custom index 255 is handled differently from preset ids.
