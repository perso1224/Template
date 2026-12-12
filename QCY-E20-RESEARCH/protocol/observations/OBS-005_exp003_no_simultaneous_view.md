# OBS-005 — Experiment 3, step 2: two apps cannot see the earbuds together

* Time: 2026-12-12, after 23:15 · Source: user's report (no screenshot)
* Report (Turkish, verbatim): "bi uygulama acikken digerinde kulakligi goremiyorum": while one app is open/connected, the other app does not see the earbuds.

## Interpretation
| Statement | Confidence |
|-----------|------------|
| With nRF Connect and the QCY app, only one can find/use the E20 control endpoint at a time | VERIFIED (user observation) |
| Likely cause: the E20 stops advertising "E20-APP" once an LE client is connected, and both apps find the earbuds by scanning (QCY app scans the 0x521C advert, per PairFree §2) | HYPOTHESIS |
| H-1 (nRF passively receiving QCY app traffic) is **not workable** in this setup | VERIFIED in practice |
| PKT-0001's sender (command sn 0x16) remains UNKNOWN | UNKNOWN |

## Consequence
Switch to the **sequential** method from the brief: connect nRF → record → disconnect → change one setting in QCY → close QCY → reconnect nRF → record → compare.
With zero writes, the only data are frames the earbuds push on their own after subscription (e.g. PKT-0003, opcode 09 attr 7). The experiment checks whether those pushes reflect setting changes.
