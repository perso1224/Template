# OBS-001 — Advertising (Experiment 1)

* Date: before 2026-12-12 (user's own session, before guided experiments)
* Tool: nRF Connect for Mobile, iOS
* Screenshot: not yet stored in the project (ask user to add to `observations/screenshots/`)

| Field | Value | Confidence |
|-------|-------|------------|
| Name | QCY AilyBuds E20-APP | VERIFIED |
| Connectable | Yes | VERIFIED |
| Advertised service | FEE8 | VERIFIED |
| Manufacturer company id (as displayed) | 0x521C | VERIFIED |
| Manufacturer payload prefix | 47 79 | VERIFIED |
| RSSI | ≈ −61 dBm | VERIFIED |
| DFU advertisement | No | VERIFIED |

Interpretation: `47 79` = QCY vendor id 0x4779 = "QCY AilyBuds E20" (PairFree devices.json, Quicky products.json), chip family JieLi. Packet record: PKT-0002.

Missing: full manufacturer payload (battery bytes validate the layout), timestamp.
