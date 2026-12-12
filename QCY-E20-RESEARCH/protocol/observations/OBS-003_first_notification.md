# OBS-003 — First notification on A002/0002 (Experiment 3, unguided)

* Date/time: not recorded · Tool: nRF Connect (iOS) · Packet: PKT-0001

Raw: `FE DC BA 00 FF 00 02 00 16 EF` (10 bytes) — VERIFIED

Decoded (tools/packet_analyzer.py decode):

| Field | Bytes | Meaning | Confidence |
|-------|-------|---------|------------|
| head | FE DC BA | RCSP start | SOURCE |
| flags | 00 | answer, no reply wanted | SOURCE |
| opcode | FF | CUSTOM | SOURCE |
| length | 00 02 | 2 params | SOURCE |
| status | 00 | success | SOURCE |
| sn | 16 | answers command #22 | SOURCE |
| end | EF | RCSP end | SOURCE |

Trigger: unknown. nRF Connect did not write. Hypothesis (H-1): the QCY app was connected through the same iOS link and sent custom command sn 0x16; the earbuds' answer reached every subscriber, including nRF Connect. To be tested in guided Experiment 3.
