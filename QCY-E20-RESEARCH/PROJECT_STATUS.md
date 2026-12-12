# PROJECT STATUS

Last update: 2026-12-12 (milestone 1: source research + toolkit)

## Completed
- [x] Cloned and inspected PairFree (`401e377`), OpenQCY-Desktop (`ee7e849`, owner GiorgioRafael), Quicky (`c802dbf`)
- [x] Identified the E20 in source: vendor id 0x4779 / 18297, family JieLi, protocol `jieli` (older class)
- [x] Searched all sources for 4779, A002, 0001, 0002, FE DC BA
- [x] Mapped RCSP framing, opcodes, ADV attributes, QCY items, E20 routing
- [x] Decoded the captured notification (RCSP answer, CUSTOM, status 0, sn 0x16)
- [x] Python toolkit: decoder, analyzer/DB, comparator, safety gate
- [x] 33 tests passing (`python3 -m pytest -q tests`)
- [x] Research documents, protocol spec, UUID/command/packet databases
- [x] iOS Swift sources (not compiled)
- [x] Firmware feasibility report (no modification)

## In progress
- [ ] Guided Experiment 3 (passive monitor) — waiting for the user's screenshots

## Blocked
| Task | Limitation | Alternative |
|------|-----------|-------------|
| Capture QCY app → earbuds writes | iOS exposes no HCI log to apps; no sniffer | infer from earbuds' answers (passive monitor) + source code |
| Build/run the iOS app | no Mac/Xcode | nRF Connect manually; cloud macOS CI later |
| SoC part number | no teardown, no doc | firmware version read; physical inspection later |
| Codec / link-layer analysis | iPhone hides these | needs nRF52840 dongle + Wireshark or a Linux/Android host |
| Acoustic measurements (FR, THD, ANC dB) | no measurement mic/coupler | phone-mic relative comparisons only, clearly labelled |

## Verified discoveries
1. A002 service, 0001 write-without-response, 0002 notify + CCCD (VERIFIED)
2. Advert company 0x521C, vendor id 0x4779 (VERIFIED bytes; SOURCE mapping to E20)
3. PKT-0001 is a well-formed RCSP frame (VERIFIED bytes; layout matches PairFree vector)

## Open research questions
Q1 ANC route (item 17 vs ADV 0x0B) · Q2 iOS shared notifications · Q3 firmware version · Q4 parametric EQ item 22 ·
Q5 find-earphone bytes · Q6 FEE8 purpose · Q7 SoC part · Q8 full manufacturer data. Details: `research/RESEARCH_REPORT.md` §6.

## Next actions
1. Exp. 3: subscribe to 0002, then use the QCY app; record frames (tests H-1 / Q2)
2. Exp. 1b: full manufacturer-data screenshot (Q8)
3. Exp. 4: one-setting-at-a-time comparisons (Q1, Q4)
4. Exp. 6 (approval needed): ADV read `FE DC BA C0 C1 00 05 00 00 00 0D 21 EF`
