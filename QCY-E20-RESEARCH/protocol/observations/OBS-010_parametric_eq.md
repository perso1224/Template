# OBS-010 — Parametric EQ item 22 answered (U2)

* 2026-12-12 23:41 · PKT-0013 (tx) / PKT-0014 (rx) · Screenshot `screenshots/EXP-U2_01_param_eq_read_2341.png`
* RX `FE DC BA 00 FF 00 15 00 09 | 22 11 | 09 | 00 00 | F4 01 64 00 64 00 01 | 98 08 64 00 64 00 01 | EF`

| Field | Bytes | Value | Confidence |
|-------|-------|-------|------------|
| EQ index | 09 | 9 = id of the panel preset "Adaptive Audio" | VERIFIED value, SOURCE mapping |
| master gain | 00 00 | 0.00 dB | VERIFIED, layout SOURCE (PairFree QcyParametric) |
| band 1 | F4 01 / 64 00 / 64 00 / 01 | 500 Hz, +1.00 dB, Q 1.00, type 1 | VERIFIED values |
| band 2 | 98 08 / 64 00 / 64 00 / 01 | 2200 Hz, +1.00 dB, Q 1.00, type 1 | VERIFIED values |

Findings:
1. **The E20's EQ is the QCY parametric EQ (item 22)**, not JieLi sys-info (OBS-009). (VERIFIED)
2. The earbuds report **2 slots**, while the panel's presets carry 9-10 bands. Whether the firmware holds more bands than it reports is UNKNOWN.
3. Type 1 is not used by any panel preset (they use 0, 2, 3). Its filter meaning is UNKNOWN.
4. **Original EQ recorded for restore:** item 22 value `09 00 00 F4 01 64 00 64 00 01 98 08 64 00 64 00 01`.

Next (zero-risk): pick a different preset in the QCY app (e.g. Heavy Bass), then re-read item 22. This shows how the QCY app writes a 10-band preset onto the E20.
