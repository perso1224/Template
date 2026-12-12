# Device Support Matrix

Neighbouring vendor ids in the `0x477x` block — all "older JieLi" (`jl`) QCY models — from PairFree
`data/qcy/devices.json` (imported from QCY's server panels). It shows which E20 features are shared with
siblings, so evidence from those models (e.g. PairFree issues about the T13 ANC2) can be weighed for the E20.

| Vendor id | Model | ANC modes | Transparency | Wind | Game | Sleep | Multipoint/LDAC | Balance | Parametric presets | `jieli_noise` |
|-----------|-------|-----------|--------------|------|------|-------|-----------------|---------|--------------------|---------------|
| 0x4771 | DT10 | cancel/transp/off | ✔ | – | ✔ | ✔ | – | ✔ | – | ✔ |
| 0x4772 | T13 ANC | cancel/transp/off | ✔ | – | ✔ | ✔ | – | ✔ | – | ✔ |
| 0x4775 | Crossky GTR | – | – | – | ✔ | ✔ | – | ✔ | – | – |
| 0x4776 | T13 ANC2 (PairFree's "older JieLi" test model) | cancel/transp/off | ✔ | – | ✔ | ✔ | – | ✔ | ✔ | ✔ |
| 0x4778 | AilyBuds E10 | – | – | – | ✔ | ✔ | ✔ / ✔ | ✔ | ✔ | – |
| **0x4779** | **AilyBuds E20** | **adaptive / off** | **–** | **✔ (2A)** | ✔ | ✔ | – | ✔ | ✔ | **–** |
| 0x477A | MeloBuds N50 | cancel(scenes)/transp/off | ✔ | – | ✔ | ✔ | multipoint | ✔ | ✔ | – |
| 0x477E | T37 ANC AilyBuds | adaptive / off | – | ✔ (2A) | ✔ | ✔ | – | ✔ | ✔ | – |
| 0x477F | T35 AilyBuds | – | – | – | ✔ | ✔ | ✔ / ✔ | ✔ | ✔ | – |

Observations (SOURCE):

* The **T37 ANC AilyBuds (0x477E)** has the identical feature set to the E20 (adaptive/off ANC, wind, sleep,
  game, parametric presets). It is the closest sibling; evidence from it would transfer best.
* The E20 is one of the models **without** `jieli_noise`, so PairFree sends its ANC as QCY item `17` in the custom
  command — whereas DT10/T13 ANC/T13 ANC2 use JieLi's ADV noise attribute. This is why open question Q1 matters.
* Newer JieLi models (`jieli_custom`, ids `0x807x`, `0x9071`) carry battery/firmware/game/sleep as QCY items;
  the E20 does **not** belong to that group (`0x4779 & 0x80F0 = 0x0070`).

## Verification state per E20 feature

| Feature | Listed by QCY panel | Implemented in PairFree | Observed on user's E20 |
|---------|--------------------|--------------------------|------------------------|
| A002 service, 0001 write-no-response, 0002 notify | – | ✔ | **✔ VERIFIED** |
| RCSP answer frame | – | ✔ | **✔ VERIFIED (PKT-0001)** |
| Vendor id 0x4779 in advert | ✔ | ✔ | **✔ VERIFIED (first 2 bytes)** |
| ANC adaptive / off | ✔ | ✔ | ✗ not yet |
| Wind detection | ✔ | ✔ | ✗ |
| Game mode | ✔ | ✔ | ✗ |
| Sleep mode | ✔ | ✔ | ✗ |
| Balance | ✔ | ✔ | ✗ |
| EQ 10-band ±8 dB, 7 presets | ✔ | ✔ | ✗ |
| Touch keys | ✔ | ✔ | ✗ |
| Auto-off timer | ✔ | ✔ | ✗ |
| Find earphone | ✔ | ✗ | ✗ |
| Firmware version | – | ✔ | ✗ |
