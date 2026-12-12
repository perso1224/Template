// CoreBluetooth monitor for the QCY E20 A002 service. NOT compiled or tested.
// Listens by default; sends only SafetyGate.isReadOnly frames after an explicit user confirmation in the UI.
import CoreBluetooth
import Foundation

struct LoggedPacket: Codable, Identifiable {
    let id = UUID()
    let timestamp: Date
    let direction: String        // "rx" | "tx" | "adv"
    let characteristic: String
    let rawHex: String
    let interpretation: String
    enum CodingKeys: String, CodingKey { case timestamp, direction, characteristic, rawHex = "raw_hex", interpretation }
}

final class BLEMonitor: NSObject, ObservableObject {
    static let service = CBUUID(string: "0000A002-0000-1000-8000-00805F9B34FB")
    static let writeChar = CBUUID(string: "00000001-0000-1000-8000-00805F9B34FB")
    static let notifyChar = CBUUID(string: "00000002-0000-1000-8000-00805F9B34FB")
    static let qcyCompany: UInt16 = 0x521C

    @Published var status = "idle"
    @Published var packets: [LoggedPacket] = []
    @Published var discovered: [(CBPeripheral, Int, [UInt8])] = []

    private var central: CBCentralManager!
    private var peripheral: CBPeripheral?
    private var writeCharacteristic: CBCharacteristic?
    private let parser = RcspParser()
    private var sn: UInt8 = 0x80   // distinct range from QCY app's counter to tell answers apart (HYPOTHESIS aid)

    override init() {
        super.init()
        central = CBCentralManager(delegate: self, queue: .main)
    }

    func scan() {
        guard central.state == .poweredOn else { status = "Bluetooth not ready"; return }
        // Earbuds already connected by the QCY app are not advertised to us: pick them up first.
        for p in central.retrieveConnectedPeripherals(withServices: [Self.service]) {
            status = "found already-connected \(p.name ?? "?")"
            connect(p)
            return
        }
        central.scanForPeripherals(withServices: nil, options: [CBCentralManagerScanOptionAllowDuplicatesKey: false])
        status = "scanning"
    }

    func connect(_ p: CBPeripheral) {
        central.stopScan()
        peripheral = p
        p.delegate = self
        central.connect(p)
        status = "connecting"
    }

    /// Sends a frame only if it is a documented read. The caller must have shown the HEX to the user and got approval.
    @discardableResult
    func sendApprovedRead(_ frameHex: String) -> String {
        guard let bytes = Hex.bytes(frameHex), let f = RcspParser().feed(bytes).first, f.bytes == bytes else { return "malformed" }
        guard SafetyGate.isReadOnly(f) else { return "refused: not a documented read" }
        guard let p = peripheral, let c = writeCharacteristic else { return "not connected" }
        p.writeValue(Data(bytes), for: c, type: .withoutResponse)
        log("tx", "0001", bytes)
        return "sent"
    }

    func nextSn() -> UInt8 { defer { sn &+= 1 }; return sn }

    func exportJSON() -> Data? {
        let enc = JSONEncoder()
        enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        enc.dateEncodingStrategy = .iso8601
        return try? enc.encode(packets)
    }

    private func log(_ dir: String, _ ch: String, _ bytes: [UInt8]) {
        var text = "no RCSP frame"
        let frames = dir == "rx" ? parser.feed(bytes) : RcspParser().feed(bytes)
        if !frames.isEmpty {
            text = frames.map { f in
                let kind = f.isCommand ? "command" : "answer status=\(f.status ?? 0)"
                return String(format: "%@ op=%02X sn=%d payload=[%@]", kind, f.opcode, Int(f.sn ?? 0), Hex.string(f.payload))
            }.joined(separator: "; ")
        }
        packets.append(LoggedPacket(timestamp: Date(), direction: dir, characteristic: ch, rawHex: Hex.string(bytes), interpretation: text))
    }
}

extension BLEMonitor: CBCentralManagerDelegate {
    func centralManagerDidUpdateState(_ c: CBCentralManager) { status = "state \(c.state.rawValue)" }

    func centralManager(_ c: CBCentralManager, didDiscover p: CBPeripheral, advertisementData ad: [String: Any], rssi: NSNumber) {
        guard let m = ad[CBAdvertisementDataManufacturerDataKey] as? Data, m.count >= 2 else { return }
        let bytes = [UInt8](m)
        let company = UInt16(bytes[0]) | UInt16(bytes[1]) << 8   // little-endian on air
        guard company == Self.qcyCompany else { return }
        if !discovered.contains(where: { $0.0.identifier == p.identifier }) {
            discovered.append((p, rssi.intValue, bytes))
            packets.append(LoggedPacket(timestamp: Date(), direction: "adv", characteristic: "manufacturer",
                                        rawHex: Hex.string(Array(bytes.prefix(4))) + " …(addresses redacted)",
                                        interpretation: "QCY advert, vendor id \(bytes.count >= 4 ? String(format: "0x%02X%02X", bytes[2], bytes[3]) : "?")"))
        }
    }

    func centralManager(_ c: CBCentralManager, didConnect p: CBPeripheral) {
        status = "connected; discovering"
        p.discoverServices([Self.service])
    }

    func centralManager(_ c: CBCentralManager, didDisconnectPeripheral p: CBPeripheral, error: Error?) {
        status = "disconnected \(error?.localizedDescription ?? "")"
        writeCharacteristic = nil
    }
}

extension BLEMonitor: CBPeripheralDelegate {
    func peripheral(_ p: CBPeripheral, didDiscoverServices error: Error?) {
        for s in p.services ?? [] where s.uuid == Self.service {
            p.discoverCharacteristics([Self.writeChar, Self.notifyChar], for: s)
        }
    }

    func peripheral(_ p: CBPeripheral, didDiscoverCharacteristicsFor s: CBService, error: Error?) {
        for c in s.characteristics ?? [] {
            if c.uuid == Self.notifyChar { p.setNotifyValue(true, for: c) }
            if c.uuid == Self.writeChar { writeCharacteristic = c }
        }
        status = "listening on 0002"
    }

    func peripheral(_ p: CBPeripheral, didUpdateValueFor c: CBCharacteristic, error: Error?) {
        guard c.uuid == Self.notifyChar, let v = c.value else { return }
        let bytes = [UInt8](v)
        log("rx", "0002", bytes)
        // Earbud-initiated commands that want an answer: PairFree/QCY answer them. This monitor does NOT answer
        // automatically (listen-only by default); answering would be enabled only after an approved experiment.
    }
}
