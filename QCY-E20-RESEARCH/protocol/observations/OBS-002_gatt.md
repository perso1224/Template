# OBS-002 — GATT discovery (Experiment 2)

* Date: before 2026-12-12 · Tool: nRF Connect (iOS)

| Service | Characteristic | Properties | Descriptor | Confidence |
|---------|----------------|------------|------------|------------|
| 0x1800 | (not inspected) | | | VERIFIED service present |
| 0x1801 | (not inspected) | | | VERIFIED service present |
| 0xA002 | 0x0001 | Write Without Response | – | VERIFIED |
| 0xA002 | 0x0002 | Notify | 0x2902 CCCD | VERIFIED |

Matches PairFree/Quicky's JieLi RCSP service exactly (service A002, write 0001, notify 0002). QCY's own A001 service is absent → E20 is controlled through RCSP only.

Open: no FEE8 service after connection; 1800/1801 characteristics not yet listed (device name/appearance — low value).
