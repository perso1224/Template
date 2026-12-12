# Firmware Analysis — Feasibility Report (Phase E)

**Decision: no firmware modification is feasible or justified at this stage.** This document lists what is known,
what is not, and what would be required. Nothing here has been executed.

## 1. What the sources say about the E20's firmware path

| Fact | Source | Confidence |
|------|--------|------------|
| QCY app updates JieLi models with JieLi's OTA SDK (`JLOTAPresenter`) | PairFree PROTOCOL.md (C50i section) | SOURCE |
| OTA starts with RCSP opcode `0B` over LE, then opens RFCOMM on SPP `00001101` for the image | same | SOURCE |
| JieLi authentication (`RcspAuth`, native) lives in the OTA / watch SDKs, not in settings | PairFree PROTOCOL.md §1 | SOURCE |
| Firmware version is target-info attribute 5: two bytes, one digit per nibble (`a.b.c.d`) | PairFree `QcyJieliSession.receive` | SOURCE |
| QCY's panel lists "Firmware update" for the E20 | Quicky `products.json` | SOURCE |

## 2. Unknowns that block any firmware work

| Unknown | Why it matters |
|---------|---------------|
| Exact SoC part number | determines boot ROM, flash format, encryption scheme |
| Firmware image format for this model | JieLi uses its own container formats; the variant for this chip is not verified |
| Whether images are encrypted / signed and with what key | modification without valid signing could brick the device |
| Whether OTA requires `RcspAuth` handshake on this firmware | bypassing authentication is out of scope regardless |
| Flash layout (bootloader, app, config/VM area, TWS pairing area) | required before *reading* anything |
| Recovery path if an update fails | determines risk |

## 3. Publicly available tooling (existence verified, not used)

* `kagaimiq/jl-uboot-tool` on GitHub (repository reachable, HEAD `adb3f18`): a community tool for JieLi chips'
  USB boot/download mode. It needs **wired access to the chip** (USB data lines / test pads), i.e. opening the
  earbuds. Not usable with an iPhone; not used here.
* JieLi's own Android OTA SDK is embedded in QCY's app (per PairFree); its behaviour is documented only in
  PairFree's notes.

## 4. Legitimate, non-invasive firmware information we *can* obtain

1. **Firmware version** via target info (`FE DC BA C0 03 00 06 SN 00 00 00 20 00 EF`) — read-only, documented,
   needs user approval (Exp. 6).
2. **Passive observation** of the QCY app's own firmware-check screen (no update started).
3. **Wider target-info read** (more attribute bits) could expose SDK / product identifiers. Attribute meanings
   beyond 5 are **not documented** in inspected sources, so this is classified *research read*; only after
   the basic read succeeds and with approval.

## 5. Firmware-modification feasibility matrix

| Path | Needs | Risk | Verdict |
|------|-------|------|---------|
| OTA with modified image | image format, signing keys, auth | brick, warranty, likely blocked by auth | **Not pursued** |
| Wired dump via boot ROM | teardown, USB wiring, part id | physical damage | **Not pursued now**; revisit only with spare unit |
| Config tweaks via documented settings | nothing new | low, reversible | **Pursued** (Phase F) |

## 6. Rules (from the project brief, enforced in `tools/protocol_decoder.py::classify_safety`)

No OTA opcodes, no reboot, no system operations, no bootloader commands, no authentication bypass, no writes of
unknown configuration.
