# OBS-004 — Experiment 3, step 1: subscription with the QCY app closed

* Time: 2026-12-12 23:15 (phone clock) · Tool: nRF Connect (iOS) · Packet: PKT-0003
* Screenshot: `screenshots/EXP-003_01_subscribe_2315.png`
* Preconditions (per guide): QCY app closed, nRF Connect connected, notifications enabled on A002/0002, nothing written.

## Screen contents
GATT view: 1800, 1801, A002 (0001 Write Without Response; 0002 Notify with CCCD 2902). The 0002 value field shows
`FEDC BA80 0900 052F 0002 0700 EF (ByteArray)`; UTF8 view N/A. Device bar: "QCY AilyBuds E20-APP — Connected".
Consistent with OBS-002 (no new services or characteristics).

## Decoding — `FE DC BA 80 09 00 05 2F 00 02 07 00 EF`
| Off | Bytes | Field | Meaning | Confidence |
|-----|-------|-------|---------|------------|
| 0 | FE DC BA | head | RCSP start | SOURCE |
| 3 | 80 | flags | **command** from the earbuds, no answer wanted | SOURCE |
| 4 | 09 | opcode | SYS_INFO_AUTO_UPDATE — earbuds announce a changed system setting | SOURCE |
| 5 | 00 05 | length | 5 parameter bytes | SOURCE (size checks) |
| 7 | 2F | sn | earbuds' own counter = 47 | SOURCE |
| 8 | 00 | function | JieLi sys-info function 0x00 | UNKNOWN meaning (sources only document 0xFF public) |
| 9 | 02 07 00 | LTV | length 2, attribute 7, value 00 | structure SOURCE, meaning UNKNOWN |
| 12 | EF | end | RCSP end | SOURCE |

## Findings
1. **New:** the E20 sends unsolicited RCSP *commands* (pushes), not only answers. First observed opcode `09`. (VERIFIED)
2. Since the frame asks for no answer, staying silent is correct protocol behaviour; nothing needs to be sent. (SOURCE)
3. The earbuds' sequence counter was already at 47 → the earbuds have sent many frames since power-on, to some earlier client. (HYPOTHESIS)
4. Attribute 7 of function 0x00 is undocumented. Value `00` now; watching whether it changes with an action is the way to identify it. Not guessed.

## Pending for this experiment
Screenshot of nRF Connect's Log tab (all notifications with times), then QCY app open with no change, then one ANC change.
