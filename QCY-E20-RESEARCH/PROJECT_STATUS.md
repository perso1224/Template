# PROJECT STATUS

Last update: 2026-12-12 23:30 (Exp. 3 step 1 analysed)

## Completed
- [x] Cloned and inspected PairFree (`401e377`), OpenQCY-Desktop (`ee7e849`, owner GiorgioRafael), Quicky (`c802dbf`)
- [x] Identified the E20 in source: vendor id 0x4779 / 18297, family JieLi, protocol `jieli` (older class)
- [x] Searched all sources for 4779, A002, 0001, 0002, FE DC BA
- [x] Mapped RCSP framing, opcodes, ADV attributes, QCY items, E20 routing
- [x] Decoded the captured notification (RCSP answer, CUSTOM, status 0, sn 0x16)
- [x] Python toolkit: decoder, analyzer/DB, comparator, safety gate
- [x] 37 tests passing (`python3 -m pytest -q tests`)
- [x] Research documents, protocol spec, UUID/command/packet databases
- [x] iOS Swift sources (not compiled)
- [x] Firmware feasibility report (no modification)

## In progress
- [x] RECOVERY: ANC stuck in transparency after U3; fixed by case power-cycle (OBS-012). Do not write ANC mode 3 again
- [x] U3: firmware stored transparency 03 01 04 (read-back VERIFIED, OBS-008); audible change reported; user stopped ANC-mode work (satisfied with ANC)
- [x] U1: sys-info EQ read answered EMPTY (OBS-009), so no JieLi EQ attribute
- [x] U2: parametric EQ item 22 read: index 9, 2 slots 500 Hz/2200 Hz +1 dB (OBS-010)
- [x] U2b: Heavy Bass via QCY app = 10-band item 22, identical to panel (OBS-011); EQ write builder added (`eq_write_frame`)
- [x] U2c: "Adaptive + Bass v1" sent → user: sounds bad (rejected); asked why
- [x] EXP-006 #2: ANC read = 01 05 00 (adaptive ANC on). Custom-tunnel QCY items verified (OBS-007)
- [x] EXP-006 #1: approved ADV read answered (OBS-006). Channel works, no auth; sleep off, game off, battery 60/30; ANC not an ADV attribute (Q1 answered)
- [x] Exp. 3 step 1: subscribed to 0002 with QCY app closed → PKT-0003 (earbuds-pushed sys-info 09)
- [x] Exp. 3 step 2: two apps cannot see the earbuds at the same time (OBS-005). The passive-monitor idea (H-1) does not work here
- [ ] Exp. 4 (sequential, zero writes): baseline pushes → change ANC in QCY → reconnect nRF → compare

## Blocked
| Task | Limitation | Alternative |
|------|-----------|-------------|
| Capture QCY app → earbuds writes | iOS exposes no HCI log to apps; no sniffer | infer from earbuds' answers (passive monitor) + source code |
| Build/run the iOS app | no Mac/Xcode | nRF Connect manually; cloud macOS CI later |
| SoC part number | no teardown, no doc | firmware version read; physical inspection later |
| Codec / link-layer analysis | iPhone hides these | needs nRF52840 dongle + Wireshark or a Linux/Android host |
| Acoustic measurements (FR, THD, ANC dB) | no measurement mic/coupler | phone-mic relative comparisons only, clearly labelled |

## Session summary (2026-12-13)
User keeps: QCY Adaptive Audio EQ, adaptive ANC, hold = ANC toggle (already works). Remaining optional items: game mode (available in QCY app), key-table read (documentation only).

## Verified discoveries
1. A002 service, 0001 write-without-response, 0002 notify + CCCD (VERIFIED)
2. Advert company 0x521C, vendor id 0x4779 (VERIFIED bytes; SOURCE mapping to E20)
3. PKT-0001 is a well-formed RCSP frame (VERIFIED bytes; layout matches PairFree vector)
4. The E20 pushes unsolicited RCSP commands: PKT-0003 opcode 09, function 00, attr 7 = 00 (VERIFIED bytes; function/attr meaning UNKNOWN)

## Open research questions
Q1 ANC route (item 17 vs ADV 0x0B) · Q2 iOS shared notifications · Q3 firmware version · Q4 parametric EQ item 22 ·
Q5 find-earphone bytes · Q6 FEE8 purpose · Q7 SoC part · Q8 full manufacturer data · Q9 meaning of sys-info function 0x00 attribute 7 (PKT-0003). Details: `research/RESEARCH_REPORT.md` §6.

- Unlock plan: `research/UNLOCK_CANDIDATES.md` (U1-U7)

## Next actions
1. Exp. 4 sequential: does pushed sys-info attr 7 (or any push) change after an ANC change?
2. Exp. 1b: full manufacturer-data screenshot (Q8)
3. Exp. 4: one-setting-at-a-time comparisons (Q1, Q4)
4. U3 transparency test (approval): write 03 01 04, read back, restore 01 05 00
