# QCY AilyBuds E20 (HT13) — Research Report

Status date: 2026-12-12. Author: project toolkit (Claude Code session). Scope: Phase A + B.

Evidence levels used throughout the project:

| Level | Meaning |
|-------|---------|
| **VERIFIED** | Seen on the user's own E20 (nRF Connect, iPhone) |
| **SOURCE** | Stated in inspected source code / data files, not yet seen on the E20 |
| **HYPOTHESIS** | A reasoned inference that an experiment must confirm |
| **UNKNOWN** | No evidence |

## 1. Executive summary

1. **The E20 is identified in source code.** The manufacturer payload's first bytes `47 79` are the QCY
   vendor id `0x4779` = **18297**, which PairFree's `data/qcy/devices.json` and Quicky's
   `internal/product/products.json` (a dump of QCY's own server data) both list as **"QCY AilyBuds E20"**,
   vendor type **`jl` (JieLi)**. (VERIFIED bytes + SOURCE mapping, two independent sources.)
2. **The A002 service is JieLi's RCSP transport.** PairFree (`commands.json`, `QcyJieliSession.kt`) and
   Quicky (`docs/service.md`, `docs/protocol.md`) both document service `0000A002-…`, write `00000001`, notify
   `00000002` — exactly the GATT table the user saw. QCY's own `A001` service is **not** on the E20. (VERIFIED + SOURCE)
3. **The captured notification is fully explained by the RCSP frame format.**
   `FE DC BA 00 FF 00 02 00 16 EF` = RCSP *answer* frame, opcode `FF` (custom), status `00` (success),
   sequence number `0x16`, no payload. Its layout is byte-identical to PairFree's unit-test vector
   `fedcba00ff00020009ef` (same frame, sn 9). (Framing: SOURCE, high confidence. Meaning of the
   preceding command: UNKNOWN.)
4. **The E20 is an "older JieLi" QCY model** (`0x4779 & 0x80F0 != 0x8070`). For this class, QCY's app routes
   game mode, sleep mode, in-ear, balance, battery and key map through JieLi **ADV attributes** (opcodes
   `C0`/`C1`) and everything else (ANC, wind detection, timer) through QCY items tunnelled in RCSP custom
   opcode `FF`. (SOURCE)
5. **No authentication is needed for settings** according to PairFree's reading of QCY app 4.0.7: JieLi's
   `RcspAuth` is only in the OTA/watch SDKs. (SOURCE, not yet confirmed on E20.)
6. **Exact SoC part number: UNKNOWN.** The vendor-id rule only gives the *family* (JieLi). No part number is
   claimed anywhere in this project.

## 2. Sources inspected

| Source | Version | What was read |
|--------|---------|---------------|
| [Omega-Destroyer/PairFree](https://github.com/Omega-Destroyer/PairFree) (GPL) | commit `401e377` (2026-12-09) | `docs/qcy/PROTOCOL.md`, `data/qcy/commands.json`, `data/qcy/devices.json` (E20 entry), `data/qcy/test_vectors.json`, `android/protocol/.../qcy/RcspFrame.kt`, `QcyJieliSession.kt`, `QcyPacket.kt`, `QcyModels.kt`, `tables.gradle.kts`, `QcyJieliTest.kt` |
| [GiorgioRafael/OpenQCY-Desktop](https://github.com/GiorgioRafael/OpenQCY-Desktop) (MIT) | commit `ee7e849` (2026-09-05) | `Protocol/QcyUuids.cs`, `QcyAdvertisement.cs`, `docs/protocol-research.md` |
| [hui1601/Quicky](https://github.com/hui1601/Quicky) (no licence → facts only) | commit `c802dbf` | `internal/product/products.json` (E20 panel), `docs/protocol.md` (JL section), `docs/service.md` |
| Apple CoreBluetooth documentation | — | used for the iOS strategy (Phase C) |

**Note on the brief:** the brief names `Omega-Destroyer/OpenQCY-Desktop`; that repository does not exist or is
not accessible. PairFree itself links OpenQCY-Desktop to **GiorgioRafael**, and that repository was cloned.
OpenQCY-Desktop contains **no JieLi / A002 / E20 code** — it targets the MeloBuds N70 on service A001 — so it
is useful only for the shared advert layout and QCY item semantics.

Search results (all three repos, every file):

| Pattern | Hits |
|---------|------|
| `4779` / `18297` | PairFree `devices.json`, `docs/apps/qcy.md`, `docs/devices/qcy.md`; Quicky `products.json`. None in OpenQCY. |
| `A002` | PairFree `commands.json`, `PROTOCOL.md`; Quicky `docs/service.md`, `docs/protocol.md`. None in OpenQCY. |
| `00000001` / `00000002` | as A002 (write / notify) |
| `FE DC BA` | PairFree `RcspFrame.kt`, `QcyJieliTest.kt`; Quicky `docs/protocol.md` |

## 3. What QCY's server says the E20 offers (Quicky dump, PairFree import)

| Feature | Panel data | Wire route (older JieLi) | Confidence |
|---------|-----------|--------------------------|------------|
| ANC: Adaptive | `startcmdid 66816` = `0x010500` | QCY item `17` value `01 05 00` in custom `FF` (PairFree) — **or** ADV attr `0x0B` (Quicky's old-JL note). **Conflict, see §6** | SOURCE / open |
| ANC: Normal (off) | `131072` = `0x020000` | item `17` `02 00 00` | SOURCE |
| Transparency | **not listed** for the E20 | — | SOURCE (absent) |
| Anti-wind noise | `cmdid 42` = item `2A`; panel writes off as `00` | custom `FF`: `2A 01 01/00` | SOURCE |
| Sleeping mode | `cmdid 16` = item `10` | ADV attr `10` (`0A`), 01 on / 02 off | SOURCE |
| Gaming mode | `cmdid 9` = item `09` | ADV attr `5` work mode, 2 game / 1 normal | SOURCE |
| Channel balance | `channel_balance: true` | ADV attr `12` (`0C`), 0–100 | SOURCE |
| Auto-off timer | `auto_off_timer cmdid 20, repeat 65000` | item `14`; **0 minutes powers off** | SOURCE |
| EQ | 10 bands 31 Hz–16 kHz, ±8 dB, 7 presets (parametric definitions with ids 1–6, 9) | sys-info `07`/`08` attr 4 (PairFree for older JL) | SOURCE |
| Touch keys | single/double/triple; 8 actions | ADV attr 2 (side, gesture, action) | SOURCE |
| Find earphone | `find_earphone: true` | **not implemented by PairFree; command bytes UNKNOWN** | SOURCE (feature listed only) |
| Device name | `device_name: true` | ADV attr 1 — **never written by this project** | SOURCE |
| Firmware update / reset / delete pairing | listed | **forbidden** in this project | SOURCE |

## 4. The observed notification, byte by byte

```
FE DC BA | 00    | FF     | 00 02      | 00     | 16  | EF
head     | flags | opcode | param len  | status | sn  | end
```

| Off | Bytes | Field | Meaning | Confidence |
|-----|-------|-------|---------|-----------|
| 0 | `FE DC BA` | head | RCSP frame start | SOURCE (PairFree, Quicky) |
| 3 | `00` | flags | bit 7 = 0 → **answer**, bit 6 = 0 → no reply expected | SOURCE |
| 4 | `FF` | opcode | custom command (QCY items tunnelled) | SOURCE |
| 5 | `00 02` | length | 2 parameter bytes, big-endian; consistent with total size 10 | SOURCE + arithmetic check |
| 7 | `00` | status | 0 = success | SOURCE |
| 8 | `16` | sn | answers the command with sequence number 0x16 (22) | SOURCE |
| 9 | `EF` | end | RCSP frame end | SOURCE |

**Checksum:** RCSP has **no checksum** in either source; integrity is the head, the length and the `EF`
trailer. (SOURCE)

**Alternative reading rejected:** `0x16` is also QCY item id BALANCE, but in an answer frame byte 8 is the
sequence number by construction; there is no item list (that would need `id len value`).

**Who sent command 0x16?** nRF Connect sends nothing unless asked. The most likely sender is the QCY app,
which was probably still connected to the earbuds via iOS (sequence number 22 ≈ the QCY app's opening sweep
of reads/writes). An empty-payload answer to a custom command is what PairFree describes for *writes*
(`JLDeviceImpl.sendCustomCMD` ignores it). **HYPOTHESIS** — Experiment 3/4 will test it.

**Important iOS consequence (HYPOTHESIS):** iOS multiplexes one Bluetooth LE link between apps. If notifications
from `0002` reach nRF Connect while the QCY app talks to the earbuds, nRF Connect becomes a **passive monitor of
every earbuds→phone frame**, including answers carrying setting values. It cannot see the QCY app's writes.
This is the most valuable experiment available without new hardware.

## 5. Protocol model (consolidated)

See `protocol/BLE_PROTOCOL.md` for the full specification and `protocol/COMMAND_DATABASE.json` for byte
templates. Short form:

```
frame   = FE DC BA flags opcode len_hi len_lo params EF
command : flags = 0xC0 (command + answer wanted), params = sn payload
answer  : flags = 0x00,                           params = status sn payload
custom  : opcode FF, payload = QCY items: id len value [id len value ...]
read    : custom payload FE 01 <item>
```

## 6. Conflicts and open questions

| # | Question | Evidence so far | How to resolve |
|---|----------|-----------------|----------------|
| Q1 | **Answered (OBS-006): item 17.** ADV 0x0B was requested and not returned. Was: does the E20 take ANC through item `17` (custom) or ADV attr `0x0B`? | PairFree: item 17 unless panel has `jieli_noise` (E20 does not). Quicky: old-JL maps ANC to ADV `0xB`. | Passive monitor while switching ANC in QCY app (Exp. 4) |
| Q2 | Can nRF Connect receive notifications while the QCY app is connected? | **Answered: no in practice.** Only one app can see the earbuds at a time (OBS-005) | closed; use the sequential method |
| Q3 | Firmware version | none | Read-only target-info request (after approval) or passive capture |
| Q4 | Does the E20 answer the parametric EQ item `22`? | Panel lists parametric presets with ids | Passive capture of QCY app EQ screen |
| Q5 | Find-earphone command bytes | listed in panel, not in any source | Passive capture only; never guess |
| Q6 | What is advertised service `FEE8` for? | Not in any QCY source | Not needed for control; document only |
| Q7 | Exact SoC part | family JieLi only | Firmware/teardown evidence (Phase E) |
| Q8 | Remaining manufacturer-data bytes | only `47 79` recorded | Screenshot of full manufacturer data |
| Q9 | Sys-info function `00`, attribute 7 (PKT-0003, value `00`) | undocumented in all sources | Watch whether the value changes with one action at a time |

## 7. Missing evidence (what we do not have)

- Any **phone→earbuds** traffic from the QCY app (iOS exposes no HCI log; no sniffer available).
- Firmware version, SoC part number, flash size.
- Full manufacturer data bytes and the time of PKT-0001.
- Any answer frame with a non-empty payload from the E20.

## 8. Recommended next experiments (in order)

1. **Exp. 3 — passive monitor:** subscribe to `0002` in nRF Connect, then open the QCY app and change one
   setting; check whether frames appear in nRF Connect's log. Zero writes.
2. **Exp. 4 — state comparison:** one setting at a time (ANC, wind, game, sleep, EQ preset), comparing the
   answer/notice frames with `tools/packet_comparator.py`.
3. **Exp. 6 — first controlled read (needs approval):** `FE DC BA C0 C1 00 05 00 00 00 0D 21 EF`
   (ADV read: battery, work mode, in-ear, sleep, noise mode — Quicky's mask `0xD21`). Read-only, but still a
   write to `0001`, so it is presented to the user for explicit approval first.
