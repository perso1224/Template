# QCY-E20-RESEARCH

Reverse-engineering and measurement toolkit for the **QCY AilyBuds E20 (HT13)**, built around an iPhone as the
only Bluetooth test device.

**Key result so far:** the E20 (vendor id `0x4779`) is an older-generation JieLi-family QCY model controlled
through JieLi's RCSP protocol on GATT service `A002` (write `0001`, notify `0002`). The 10-byte notification
`FE DC BA 00 FF 00 02 00 16 EF` is an RCSP *answer* to custom command #0x16 with status success.
See `research/RESEARCH_REPORT.md`.

## Layout

| Path | Content |
|------|---------|
| `PROJECT_STATUS.md` | what is done / blocked / next |
| `DEVELOPMENT_ROADMAP.md` | phases A–F with hardware requirements |
| `DENEY_REHBERI.md` | Turkish step-by-step iPhone experiment guide |
| `research/` | research report, source analysis, support matrix, hardware and firmware notes |
| `protocol/` | protocol spec, UUID / command / packet databases, observations |
| `tools/` | `protocol_decoder.py`, `packet_analyzer.py`, `packet_comparator.py` (Python 3.10+, stdlib only) |
| `tests/` | pytest suite (vectors from PairFree + the user's capture) |
| `ios/QCYAnalyzer/` | Swift/CoreBluetooth sources — **not compiled** |
| `logs/` | capture files and generated reports |

## Quick use

```sh
python3 tools/packet_analyzer.py decode "FE DC BA 00 FF 00 02 00 16 EF"
python3 tools/packet_analyzer.py add --hex "<hex>" --direction rx --trigger "<what you did>" --experiment EXP-003
python3 tools/packet_comparator.py captures logs/before.txt logs/after.txt
python3 tools/packet_analyzer.py safety "<hex you want to send>"
python3 -m pytest -q tests
```

## Safety rules

Read-only first; no random HEX; nothing on the forbidden list (reboot, reset, OTA, rename, system ops) is ever
sent; every write is shown with its source evidence and approved by the user first; original values are recorded
before any change.

## Sources and licences

Facts were taken from PairFree (GPL-3.0, Omega-Destroyer), OpenQCY-Desktop (MIT, GiorgioRafael) and Quicky
(hui1601, no licence → facts only). No code from those projects is copied; the Python decoder is an independent
implementation tested against their published byte vectors.
