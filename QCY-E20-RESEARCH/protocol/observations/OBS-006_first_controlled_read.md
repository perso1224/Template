# OBS-006 — First controlled read (EXP-006 #1), user-approved

* Time: 2026-12-12 23:28 · Screenshot `screenshots/EXP-006_01_adv_read_2328.png` · Packets PKT-0004 (tx), PKT-0005 (rx)

TX `FE DC BA C0 C1 00 05 00 00 00 0D 21 EF` = ADV_GET, sn 0, mask 0x0D21 (battery, work mode, in-ear, sleep, noise mode).
RX `FE DC BA 00 C1 00 0D 00 00 | 02 0A 02 | 02 05 01 | 04 00 3C 1E 00 | EF`

| Attribute | Value | Meaning | Confidence |
|-----------|-------|---------|------------|
| 10 SLEEP_MODE | 02 | off | VERIFIED value, SOURCE meaning |
| 5 WORK_MODE | 01 | normal (game mode off) | VERIFIED value, SOURCE meaning |
| 0 BATTERY | 3C 1E 00 | left 60 %, right 30 %, case unknown (00); none charging | VERIFIED value, SOURCE layout |
| 8 IN_EAR | — | not returned → no in-ear attribute | VERIFIED absence |
| 11 NOISE_MODE | — | not returned → ANC is not a JieLi ADV attribute on the E20 | VERIFIED absence |

## Conclusions
1. **The control channel works with no authentication.** The command written to 0001 was answered on 0002 with status 0. (VERIFIED)
2. **The PairFree/Quicky routing model is confirmed for the E20:** ADV opcodes C1 with LTV answers. (VERIFIED)
3. **Q1 answered:** NOISE_MODE (11) is absent, so the E20's ANC must go through QCY item 17 in the custom command, as PairFree says (Quicky's general old-JL note does not apply to this model). (VERIFIED absence + SOURCE)
4. Battery was in an uneven state (60/30) when recorded. Note this for power tests.
