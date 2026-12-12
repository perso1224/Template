# OBS-007 — ANC state read (EXP-006 #2), user-approved

* Time: 2026-12-12 23:30 · Screenshot `screenshots/EXP-006_02_anc_read_2330.png` · PKT-0006 (tx), PKT-0007 (rx)

TX `FE DC BA C0 FF 00 04 01 FE 01 17 EF`: CUSTOM, sn 1, QCY REQUEST for item 17.
RX `FE DC BA 00 FF 00 07 00 01 17 03 01 05 00 EF`: answer, status 0, sn 1, item 17 = `01 05 00`.

| Byte | Meaning | Confidence |
|------|---------|------------|
| 01 | mode 1 = noise cancelling | VERIFIED value, SOURCE meaning |
| 05 | scene 5 = adaptive | VERIFIED value, SOURCE meaning; equals E20 panel value 0x010500 |
| 00 | value (unused for adaptive) | VERIFIED |

Conclusions: QCY items tunnelled in RCSP custom work on the E20 (VERIFIED). The earbuds' answer echoes the request sn. **Original ANC value recorded for restore: `01 05 00`.**

Next (U3, transparency): write `17 03 03 01 04` → read back → restore `17 03 01 05 00`.
