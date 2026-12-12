# QCYAnalyzer (iOS) — source only

**Status: NOT compiled, NOT tested.** This environment has no macOS/Xcode, and the user has no Mac. These Swift
files are a reviewed starting point, written against Apple's CoreBluetooth API.

What it does once built:
* finds QCY adverts (company 0x521C) and already-connected earbuds (`retrieveConnectedPeripherals` on A002 —
  useful when the QCY app holds the connection);
* subscribes to A002/0002 and logs every notification with a timestamp, decoded as RCSP;
* exports the log as JSON in the same field names as `protocol/PACKET_DATABASE.json`;
* sends nothing unless the user types a HEX frame that passes `SafetyGate.isReadOnly` **and** confirms it.

Building without a Mac (options to evaluate, none tried): a cloud macOS CI runner (e.g. GitHub Actions
`macos-latest`) producing an unsigned build, plus a signing/sideloading route the user is entitled to. Add
`NSBluetoothAlwaysUsageDescription` to Info.plist.

Until then, nRF Connect for Mobile covers the same listen-only workflow manually.
