# Source Code Analysis

Every statement cites a file. Line references are to the commits listed in `RESEARCH_REPORT.md` §2.

## 1. PairFree (Kotlin, GPL) — the primary source

PairFree is a multi-brand earbuds app (Android, Windows, Linux). Its QCY support was written from a decompile of
QCY app 4.0.7 (`com.qcymall.googleearphonesetup`) that the PairFree author made outside the repository; the
repository holds only the resulting facts and their own code. **PairFree states that no QCY model has been tried
with it** (`docs/qcy/PROTOCOL.md` line 3), and the E20 row says "Not tested" (`docs/devices/qcy.md` line 63).

### 1.1 Files and what they implement

| File | Role | E20 relevance |
|------|------|---------------|
| `data/qcy/devices.json` (entry `vendor_id 18297`) | per-model capabilities imported from QCY's server panels | defines E20 ANC values, EQ, settings, touch, `zero_off: ["2A"]` |
| `data/qcy/commands.json` | service/characteristic UUIDs, QCY item ids, JieLi opcodes, ADV attribute numbers | complete table, generated into `JieliWire` / `QcyItem` constants by `android/protocol/tables.gradle.kts` |
| `.../qcy/RcspFrame.kt` | RCSP frame build (`bytes()`), parse (`RcspParser.feed`), LTV helper, `answer()` | the decoder in `tools/protocol_decoder.py` reproduces it exactly |
| `.../qcy/QcyJieliSession.kt` | translates QCY items to RCSP for JieLi models; safety allow-list `allowed()` | routing for **older** JieLi models (the E20 class) |
| `.../qcy/QcySession.kt` | model-independent settings logic (QCY items) | ANC packing, switches, EQ |
| `.../qcy/QcyPacket.kt` | QCY A001 packets and `QcyAdvert.parse` | advert layout |
| `QcyJieliTest.kt` | unit tests with literal byte vectors | used as ground truth in `tests/test_protocol.py` |

### 1.2 RCSP framing (`RcspFrame.kt`)

```kotlin
val params = (if (command) byteArrayOf(sn) else byteArrayOf(status, sn)) + payload
val flags  = (if (command) 0x80 else 0) or (if (wantsAnswer) 0x40 else 0)
HEAD(FE DC BA) + flags + opcode + len_hi + len_lo + params + EF
```

Parser rules (`RcspParser.feed`): bytes before `FE DC BA` are dropped; header is 7 bytes; length above `0x1000`
forces a resync; a frame whose last byte is not `EF` is dropped one byte at a time; a frame can span several
notifications. **No checksum.**

### 1.3 Routing for older JieLi models (`QcyJieliSession.attribute()`)

```kotlin
IN_EAR, WEARING -> ADV_IN_EAR (8)
GAME_MODE       -> ADV_WORK_MODE (5)    unless jieli_custom
SLEEP_MODE      -> ADV_SLEEP_MODE (10)  unless jieli_custom
BALANCE         -> ADV_BALANCE (12)     every JieLi model
ANC_SETTING     -> ADV_NOISE_MODE (11)  only if panel has jieli_noise   (E20: no)
else            -> QCY item in custom opcode FF
```

Reads: battery → ADV attr 0, firmware → target info attr 5 (`GET_TARGET_INFO` mask `0x20`, platform 0),
EQ → `GET_SYS_INFO` function `FF` mask `00 00 00 10`.

Earbud-initiated frames: commands that want an answer are answered with status 0 and the same sn
(`RcspFrame.answer`); opcode `C4` (ADV_REQUEST_OPERATION) makes the app re-read the tracked attributes;
opcode `09` carries EQ changes.

Answers to custom *writes* are ignored (`writes` set, issue #190) — matching QCY's empty callback.

### 1.4 Safety allow-list (`QcyJieliSession.allowed()`)

Forbidden: opcodes `0E`, `C5`, `E7` (`NEVER_SEND`); QCY items `01 02 03 0D 18 1E 1F 25 26 34 3E 3F`
inside custom; ADV writes outside `{2,5,8,10,11,12}` (so no rename); system-info reads/writes other than EQ.
`tools/protocol_decoder.py::classify_safety` implements the same list plus OTA opcode `0B` (from PROTOCOL.md's
OTA description).

## 2. Quicky (Go, no licence — facts only)

* `internal/product/products.json` — QCY server product list. E20 object: `vendorId 18297`,
  `vendorType "jl"`, `modelId 21020` (= `0x521C`, the company id), ANC modes `66816` / `131072`, settings
  `cmdid 42/16/9`, `find_earphone: true`, `channel_balance: true`, `device_name: true`,
  `auto_off_timer {cmdid 20, repeat 65000}`, firmware-update / reset / delete-pairing entries.
* `docs/protocol.md` "JL / JL-NEW" — independent description of the same frame; adds: retries (3 × 2 s by sn),
  connect handshake (target info, time sync via `C0` LTV, then settings sweep), old-JL read masks `0xD21` and
  `0xFFFFFFFF`, ANC on old-JL through ADV `0xB`.

**Disagreement with PairFree:** ANC routing on old-JL (Quicky: ADV `0xB`; PairFree: custom item `17` unless
`jieli_noise`). Recorded as open question Q1.

## 3. OpenQCY-Desktop (C#, MIT)

Targets the MeloBuds N70 (`23872/23877`) over service `A001` (`Protocol/QcyUuids.cs`). No JieLi code.
Relevant facts: advert parser identical to PairFree's (`QcyAdvertisement.Parse`), A001 item framing
`FF len id len value`, a real N70 transcript (`docs/protocol-research.md`). The QCY item semantics
(e.g. `17` ANC triple, `2A` wind) are the same items the E20 receives inside RCSP custom frames.

## 4. Features: implemented vs. merely listed (for the E20)

| Feature | PairFree implements for E20 class | Byte evidence | Tried on hardware |
|---------|-----------------------------------|---------------|-------------------|
| Battery read | yes (ADV 0) | test vector | no (no QCY model tried) |
| Firmware read | yes (target info 5) | code | no |
| ANC adaptive/off | yes (item 17) | N70 A001 transcript for the item value; RCSP wrap by code | no |
| Wind detection | yes (item 2A, off=00) | N70 read `ff032a0101` | no |
| Game / sleep / balance | yes (ADV 5/10/12) | code | no |
| EQ (sys-info attr 4) | yes | test `theEqOfAnOlderJieLiModelIsJieLisSystemInformation` | no; issue #75: an older JieLi model never answered |
| Touch keys | yes (ADV 2) | code | no |
| Auto-off timer | yes (item 14) | N70 read `ff061404ffff0000` | no |
| Find earphone | **no** | none | — |
| Rename / reset / OTA | deliberately **never** | — | — |
