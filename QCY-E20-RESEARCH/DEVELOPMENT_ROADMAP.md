# Development Roadmap

| Phase | Goal | Needs | State |
|-------|------|-------|-------|
| A | Source research | internet | **done** (milestone 1) |
| B | Protocol analysis + toolkit | Python | **done** for available data; grows with each capture |
| C | iPhone experiments 1–6 | iPhone, nRF Connect, QCY app, user | Exp 1–2 done, 3 next |
| D | Toolkit: viewer, comparator, DBs, JSON, reports | Python | **done** v1; iOS app source ready, unbuilt |
| E | Firmware feasibility | — | report done; **no modification** |
| F | Performance | see below | not started |

## Phase C experiment sequence
1. Discovery (done, needs full manufacturer data)
2. GATT (done)
3. Passive notification monitor while using the QCY app
4. State comparison, one setting at a time: ANC → wind → game → sleep → EQ preset → balance
5. Protocol identification: align captures with `COMMAND_DATABASE.json`, raise confidence levels
6. Controlled reads (approval each): ADV read `0xD21`, target-info firmware, ANC request; then documented writes
   with original value recorded

## Phase F — what can honestly be measured
| Area | With iPhone only | Needs extra hardware |
|------|------------------|----------------------|
| EQ | apply documented presets/curves; A/B listening notes | measurement mic + ear coupler for real FR |
| Volume / distortion | — | coupler + audio interface |
| ANC | on/off relative SPL with phone mic (rough, labelled) | coupler / head-and-torso setup |
| Latency | game mode on/off with a tap-to-sound video at 240 fps (rough) | loopback rig |
| Codec | iOS uses AAC/SBC; not visible to apps | sniffer or Android dev options |
| Battery | timed discharge logs from advert battery bytes, mode by mode | — (feasible now) |
| Stability | reconnect counts/time from nRF/app logs | — |

## Hardware that would unlock the most
1. nRF52840 USB dongle (~10 USD) + a PC → BLE sniffer (link layer, connection params, QCY app writes on air)
2. Any Android phone → HCI snoop log of the QCY app (all writes, exact command bytes)
3. Measurement mic (e.g. calibrated USB mic) + simple coupler → frequency response / ANC attenuation
