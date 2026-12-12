# QCY AilyBuds E20 — BLE Protocol Specification (living document)

Confidence tags: **[V]** verified on the user's E20 · **[S]** source code · **[H]** hypothesis · **[?]** unknown.

## 1. Discovery

* Local name `QCY AilyBuds E20-APP` [V]; connectable [V]; advertises 16-bit service `FEE8` [V] (purpose [?]).
* Manufacturer data, company id `0x521C` [V], payload starting `47 79` = vendor id `0x4779` [V]+[S].
  Layout: `research/HARDWARE_ANALYSIS.md` §3.

## 2. GATT

| Service | Characteristic | Properties | Role |
|---------|----------------|------------|------|
| `1800` Generic Access [V] | — | — | standard |
| `1801` Generic Attribute [V] | — | — | standard |
| `A002` (`0000A002-0000-1000-8000-00805F9B34FB` [S]) [V] | `0001` (`00000001-…` [S]) | Write Without Response [V] | phone → earbuds frames [S] |
| | `0002` (`00000002-…` [S]) | Notify, CCCD `2902` [V] | earbuds → phone frames [S] |

The full 128-bit UUIDs are taken from source; CoreBluetooth prints Base-UUID-derived UUIDs in 16-bit form, so
the short display is consistent with them. [S]

## 3. Frame (JieLi RCSP) [S]

```
+----------+-------+--------+-----------+------------------------------+------+
| FE DC BA | flags | opcode | len (BE16)| params (len bytes)           |  EF  |
+----------+-------+--------+-----------+------------------------------+------+
flags: bit7 = 1 command / 0 answer; bit6 = 1 answer wanted
command params: sn, payload...
answer  params: status, sn, payload...       status 0 = success
```

* No checksum. A frame may be split over several notifications; concatenate before parsing.
* Commands the earbuds send with bit6 set must be answered: `FE DC BA 00 <op> 00 02 00 <sn> EF`.
* Sequence numbers are per sender, 0–255, wrapping.

Reference decoder: `tools/protocol_decoder.py` (tested against PairFree's literal vectors).

## 4. Opcodes [S]

| Op | Name | Direction | Project policy |
|----|------|-----------|----------------|
| 03 | GET_TARGET_INFO | phone→ | read (approval) |
| 07 | GET_SYS_INFO | phone→ | EQ read only |
| 08 | SET_SYS_INFO | phone→ | EQ write only (approval) |
| 09 | SYS_INFO_AUTO_UPDATE | ←earbuds | listen |
| 0B | OTA start | phone→ | **forbidden** |
| 0E | FUNCTION | phone→ | **forbidden** |
| C0 | ADV_SET | phone→ | attrs 2,5,8,10,11,12 only (approval) |
| C1 | ADV_GET | phone→ | read (approval) |
| C2/C3 | ADV notify | ←earbuds | listen |
| C4 | ADV_REQUEST_OPERATION | ←earbuds | listen; app re-reads attrs |
| C5 | ADV_SYSTEM_OPERATION | phone→ | **forbidden** |
| D1 | SETTINGS_MTU | phone→ | not used |
| E7 | REBOOT | phone→ | **forbidden** |
| FF | CUSTOM (QCY items) | both | per item |

## 5. ADV attributes (opcodes C0/C1; LTV = length, type, value; length counts type) [S]

0 battery (3 bytes as advert) · 1 device name (**never written**) · 2 key settings (side, gesture, action;
127 = none) · 3 LED · 4 mic channel · 5 work mode (1 normal, 2 game) · 6 product · 8 in-ear · 9 language ·
10 sleep mode (01 on, 02 off) · 11 noise mode · 12 balance (0–100).

## 6. QCY items inside CUSTOM (FF) [S]

`id len value` repeated. Request = `FE 01 <id>`. E20-relevant ids: `17` ANC (mode, scene, value; E20 adaptive
`01 05 00`, off `02 00 00`), `2A` wind (01 on, **00 off on the E20 panel**), `14` timer (minutes set, minutes
left, LE16 each; **0 = power off now**), `22`/`20` parametric EQ, `1D` prompt volume. Full list:
`protocol/COMMAND_DATABASE.json`, `tools/protocol_decoder.py::QCY_ITEMS`.

## 7. Write policy (project rule)

1. Read-only discovery first; nRF Connect/LightBlue only listen until Experiment 6.
2. A frame may be sent only if `python3 tools/packet_analyzer.py safety "<hex>"` returns `read_only` or
   `setting_write`, its source evidence is cited, and the user approved that exact HEX string.
3. Before any `setting_write`, the current value is read and recorded so it can be restored.
4. `forbidden` frames are never sent, regardless of approval.
5. A test that writes a value outside the QCY app's panel is not finished until the restore is sent **and read back** (lesson from OBS-012).

## 8. Packet log

All captured packets live in `protocol/PACKET_DATABASE.json` (raw HEX, timestamp, direction, trigger,
interpretation, confidence). Summary:

| ID | Dir | Raw | Interpretation | Conf. |
|----|-----|-----|----------------|-------|
| PKT-0001 | rx 0002 | `FE DC BA 00 FF 00 02 00 16 EF` | answer, CUSTOM, status 0, sn 0x16, empty | bytes [V], meaning [S] |
| PKT-0002 | adv | `47 79` (prefix only) | vendor id 0x4779 = E20, JieLi family | [V]+[S] |
| PKT-0003 | rx 0002 | `FE DC BA 80 09 00 05 2F 00 02 07 00 EF` | earbuds' command SYS_INFO_AUTO_UPDATE, sn 0x2F, func 00, attr 7 = 00, no answer wanted | bytes [V], frame [S], func/attr [?] |
| PKT-0004 | tx 0001 | `FE DC BA C0 C1 00 05 00 00 00 0D 21 EF` | ADV read mask 0x0D21 (approved) | [V] |
| PKT-0005 | rx 0002 | `FE DC BA 00 C1 00 0D 00 00 02 0A 02 02 05 01 04 00 3C 1E 00 EF` | sleep 02 off, work 01 normal, battery 60/30/– ; attrs 8 and 11 absent | [V] |
| PKT-0006 | tx 0001 | `FE DC BA C0 FF 00 04 01 FE 01 17 EF` | request ANC item 17 (approved) | [V] |
| PKT-0007 | rx 0002 | `FE DC BA 00 FF 00 07 00 01 17 03 01 05 00 EF` | ANC = 01 05 00 adaptive cancelling | [V] |
| PKT-0008 | tx 0001 | `FE DC BA C0 FF 00 06 02 17 03 03 01 04 EF` | set ANC = transparency (hidden in app) | [V] |
| PKT-0009 | tx 0001 | `FE DC BA C0 FF 00 04 03 FE 01 17 EF` | read back ANC | [V] |
| PKT-0010 | rx 0002 | `FE DC BA 00 FF 00 07 00 03 17 03 03 01 04 EF` | ANC = 03 01 04, firmware accepted | [V] |
| PKT-0011 | tx | `FE DC BA C0 07 00 06 08 FF 00 00 00 10 EF` | sys-info EQ read | [V] |
| PKT-0012 | rx | `FE DC BA 00 07 00 03 00 08 FF EF` | empty: no sys-info EQ | [V] |
| PKT-0013 | tx | `FE DC BA C0 FF 00 04 09 FE 01 22 EF` | request item 22 | [V] |
| PKT-0014 | rx | `FE DC BA 00 FF 00 15 00 09 22 11 09 00 00 F4 01 64 00 64 00 01 98 08 64 00 64 00 01 EF` | param EQ idx 9, 500 Hz & 2200 Hz +1 dB | [V] |
