# OBS-012 — ANC control missing in the QCY app after U3 (side effect)

* 2026-12-12, after the EQ tests · Source: user report: "anc modu kayboldu ... qcy uygulamasinda da acamiyorum" (the ANC mode disappeared; it cannot be turned on in the QCY app either)

Most likely cause (HYPOTHESIS, high): the U3 test left ANC item 17 at `03 01 04` (transparency). The E20's QCY panel knows only `01 05 00` (adaptive) and `02 00 00` (normal). The app likely cannot map the unknown state, so its ANC control is missing or unusable. The restore write (`... 17 03 01 05 00`) was given to the user but was never confirmed as sent.

Recovery plan: write `FE DC BA C0 FF 00 06 0C 17 03 01 05 00 EF` (original value, recorded in OBS-007), then read back with `FE DC BA C0 FF 00 04 0D FE 01 17 EF`. Fallback: earbuds into the case, lid closed for 10 s.

Lesson: after any write of a value outside the app's panel, confirm the restore by read-back before moving to another topic. Added to the write policy.

## 23:53 read-back
`FE DC BA 00 FF 00 07 00 0D 17 03 03 01 04 EF`: ANC is **still 03 01 04**. This confirms the cause hypothesis: the stuck state is transparency. Whether the restore write was sent is unclear (nRF shows only the last write).
Next: off `02 00 00` (sn 0E) → adaptive `01 05 00` (sn 0F) → read (sn 10). Fallback: case reset.

## 23:55 read-back after off and adaptive writes
`FE DC BA 00 FF 00 07 00 10 17 03 03 01 04 EF`: **still 03 01 04**. The write answers were not seen, so it is UNKNOWN whether the firmware rejected the writes (non-zero status) or accepted and ignored them.
Next: (1) case power-cycle, then read; (2) if still stuck, send the adaptive write alone and screenshot 0002 at once to see its answer status.
