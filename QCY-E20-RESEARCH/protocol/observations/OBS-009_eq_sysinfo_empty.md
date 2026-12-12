# OBS-009 — JieLi sys-info EQ read returns nothing (U1)

* 2026-12-12 23:36 · PKT-0011 (tx) / PKT-0012 (rx)
* TX `FE DC BA C0 07 00 06 08 FF 00 00 00 10 EF` (GET_SYS_INFO, function FF, mask attr 4)
* RX `FE DC BA 00 07 00 03 00 08 FF EF`: status 0, sn 8, function FF, **no attributes**

Conclusion (VERIFIED): the E20 has no JieLi sys-info EQ attribute 4. PairFree's "older JieLi EQ" route does not apply to the E20.
Next: request QCY parametric EQ item 22 (`FE DC BA C0 FF 00 04 09 FE 01 22 EF`), which the E20 panel's parametric presets (ids 1-6, 9) point to.
