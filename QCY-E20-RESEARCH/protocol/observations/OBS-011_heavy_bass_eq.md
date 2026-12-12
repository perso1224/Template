# OBS-011 — QCY app's Heavy Bass preset as stored by the E20 (U2b)

* 2026-12-12 23:45 · sequential method: Heavy Bass chosen in QCY app → QCY closed → nRF reconnect → item 22 read
* PKT-0015 / PKT-0016 · Screenshot `screenshots/EXP-U2b_heavy_bass_read_2345.png`

Answer item 22 (73 bytes): index **3**, master **−10.00 dB**, **10 bands**:

| Hz | Gain dB | Q | Type |
|----|---------|---|------|
| 20 | −3.0 | 0.6 | 2 |
| 55 | +6.0 | 0.5 | 2 |
| 215 | −8.0 | 0.8 | 2 |
| 568 | −9.6 | 0.5 | 2 |
| 1581 | −2.0 | 1.0 | 2 |
| 2481 | +5.0 | 1.3 | 2 |
| 4560 | +3.0 | 1.0 | 2 |
| 6145 | −5.5 | 3.3 | 2 |
| 8900 | +4.0 | 1.5 | 3 |
| 21599 | 0.0 | 0.7 | 2 |

Findings (VERIFIED):
1. Byte-identical to the panel preset "Heavy Bass" (id 3, master −10). Proves the screenshot transcription and the item-22 layout.
2. The E20 stores **10 parametric slots** (frequency, gain, Q, filter type per band) plus a master gain. This is the full "unlocked" EQ surface: any frequency and Q, not only the app's fixed curves.
3. Every QCY preset (Default too) carries deep cuts around 215–568 Hz plus treble peaks. This is the vendor's driver voicing. A custom curve should start from the **Default** voicing, not from flat: flat would remove the factory correction. (Reasoned engineering note; subjective until measured.)
4. Restore path with zero risk: pick a preset in the QCY app.
