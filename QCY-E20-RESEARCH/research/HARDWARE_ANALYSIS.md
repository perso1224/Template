# Hardware Analysis

## 1. Identity

| Property | Value | Confidence |
|----------|-------|------------|
| Retail name | QCY AilyBuds E20 | user |
| Internal model | HT13 | user (not seen in any inspected source) |
| BLE local name | `QCY AilyBuds E20-APP` | VERIFIED |
| QCY vendor id | `0x4779` (18297) | VERIFIED bytes, SOURCE mapping |
| QCY company id | `0x521C` (21020) | VERIFIED display; SOURCE (QCY `BuildConfig.CompanyID`) |
| Chip family | JieLi | SOURCE (vendor-id rule `(id & 0xF0) == 0x70`; Quicky `vendorType "jl"`) |
| SoC part number | **UNKNOWN** | — |
| Flash size / layout | **UNKNOWN** | — |
| Firmware version | **UNKNOWN** (readable via target info attr 5) | — |

The `-APP` name suffix is the BLE control endpoint; classic-audio pairing appears under a different name/address.
QCY's app connects over LE to the device that sent the advert, which is **not** the classic address
(PairFree PROTOCOL.md §2). (SOURCE)

## 2. Radio observations (iPhone, nRF Connect)

| Item | Value | Notes |
|------|-------|-------|
| Connectable | yes | VERIFIED |
| Advertised service | `FEE8` | VERIFIED; no matching GATT service after connect; purpose UNKNOWN |
| RSSI | ≈ −61 dBm | VERIFIED, single reading; distance/orientation not recorded |
| DFU advertisement | no | VERIFIED |
| GATT services | 1800, 1801, A002 | VERIFIED |
| A002 / 0001 | Write Without Response | VERIFIED |
| A002 / 0002 | Notify, CCCD 2902 | VERIFIED |

What is **not** observable from an iPhone: link-layer parameters (connection interval, PHY), codec
negotiation details (A2DP/AAC/SBC), HCI traffic of other apps. See `research/FIRMWARE_ANALYSIS.md` §5 and
`DEVELOPMENT_ROADMAP.md` for the hardware that would unlock them.

## 3. Advert manufacturer data layout (SOURCE: PairFree `QcyAdvert`, OpenQCY `QcyAdvertisement`)

| Byte (after company id) | Meaning |
|-------------------------|---------|
| 0–1 | vendor id, big-endian → `47 79` on the E20 (VERIFIED) |
| 3 | colour `(b & 0x0E) >> 1` |
| 5, 6, 7 | battery left / right / case: bit 7 charging, low 7 bits percent (0 or >100 = unknown) |
| 11–16 | one earbud's classic address, order 12 11 13 16 15 14 |
| 18–23 | other earbud's address, order 19 18 20 23 22 21 (all zero = same) |

QCY's app requires ≥ 20 bytes. Use `python3 tools/packet_analyzer.py advert "<hex>"` once the full payload is
captured. **Privacy:** addresses are personal identifiers — redact bytes 11–23 before committing.

## 4. Pending hardware observations

- [ ] Full manufacturer data (Exp. 1 repeat, screenshot of the manufacturer row expanded)
- [ ] Advert changes when earbuds are in/out of the case (battery bytes → validates layout)
- [ ] Firmware version (target info)
