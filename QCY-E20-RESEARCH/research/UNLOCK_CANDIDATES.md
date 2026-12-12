# Capabilities possibly locked by the QCY app but not by the E20 firmware

Goal (user, 2026-12-12): get everything the hardware/firmware can do, including what the QCY app hides.
Method: every candidate is (1) read first, (2) written once with a documented command, (3) read back. If the
read-back shows the new value, the firmware accepted it. (4) The original value is restored on request. Nothing
from the forbidden list is used.

| # | Candidate | Why it may exist | Command source | Risk | Status |
|---|-----------|-----------------|----------------|------|--------|
| U1 | **Full custom 10-band EQ** (any curve, not only 7 presets) | QCY app writes a custom curve type FF for older JieLi | sys-info 08 attr 4 (PairFree sysSetEq) | low (audio only; keep ≤ +8 dB) | **not available**: sys-info EQ empty (OBS-009); use U2 |
| U2 | **Parametric EQ** (frequency + Q per band) | E20 panel has parametric presets with ids 1-6, 9 | item 22 (PairFree, PROTOCOL.md s7) | low | **10 parametric slots VERIFIED (OBS-011); write layout VERIFIED by round trip; custom curve next** |
| U3 | **Transparency mode** | E20 panel lists only adaptive/off, but siblings in the same 0x477x JieLi block (N50, T13 ANC2) have transparency `03 01 04` | item 17 | low; firmware likely ignores if unsupported | **firmware stored 03 01 04 (read-back VERIFIED 23:32); audible change reported; **side effect: ANC got stuck until a case power-cycle (OBS-012), so do not use**** |
| U4 | **ANC scenes and strength** (indoor/commuting/noisy, level 0-2) | siblings' panels; N70 transcript values `01 01 02`, `01 02 02`, `01 03 02` | item 17 | low | HYPOTHESIS |
| U5 | **Hold gesture + extra touch actions** (e.g. ANC toggle) | PairFree issue #35: a T13 ANC2 reported hold keys 9/10 its panel did not list | ADV attr 2 | low; read key table first | **hold gesture exists and toggles ANC (user's daily use, 2026-12-13). Its remapping is not needed by the user. Key table not read** |
| U6 | Prompt (voice/tone) volume | read on every model by PairFree | item 1D | low | not tried |
| U7 | Game mode (low latency) | listed | ADV attr 5 | low | listed feature |

Not reachable by software: codec choice (iPhone uses AAC/SBC), ANC hardware strength beyond firmware limits,
driver/battery hardware, LDAC (not in the E20 panel; chip support unknown).
