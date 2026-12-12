# OBS-008 — U3: hidden transparency mode accepted by the firmware

* Time: 2026-12-12 23:32 · Screenshot `screenshots/EXP-U3_02_transparency_readback_2332.png` · PKT-0008/0009/0010

1. TX `FE DC BA C0 FF 00 06 02 17 03 03 01 04 EF`: set ANC item 17 = `03 01 04` (transparency). The QCY app does not offer this for the E20.
2. TX `FE DC BA C0 FF 00 04 03 FE 01 17 EF`: read back.
3. RX `FE DC BA 00 FF 00 07 00 03 17 03 03 01 04 EF`: status 0, item 17 = **`03 01 04`**.

| Claim | Confidence |
|-------|------------|
| The E20 firmware accepts and stores ANC mode 3 (transparency), scene 1, value 4 | **VERIFIED** (read-back) |
| The transparency mode is actually active acoustically | UNKNOWN; waiting for the user's listening report |
| The QCY app hides a mode the firmware supports | VERIFIED as far as the stored state; acoustic part pending |

Restore pending: `FE DC BA C0 FF 00 06 04 17 03 01 05 00 EF` (original 01 05 00).
Caution: the firmware stored a value it might not implement. Treat as unlocked only after an audible confirmation.
