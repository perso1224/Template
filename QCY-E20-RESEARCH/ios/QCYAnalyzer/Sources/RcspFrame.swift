// RCSP frame model and parser — Swift port of tools/protocol_decoder.py
// (itself a port of PairFree RcspFrame.kt). NOT compiled: no Xcode in this environment.
import Foundation

struct RcspFrame: Equatable {
    static let head: [UInt8] = [0xFE, 0xDC, 0xBA]
    static let end: UInt8 = 0xEF

    let flags: UInt8
    let opcode: UInt8
    let params: [UInt8]

    var isCommand: Bool { flags & 0x80 != 0 }
    var wantsAnswer: Bool { flags & 0x40 != 0 }
    var sn: UInt8? { isCommand ? params.first : (params.count >= 2 ? params[1] : nil) }
    var status: UInt8? { isCommand ? nil : params.first }
    var payload: [UInt8] { Array(params.dropFirst(isCommand ? 1 : 2)) }

    var bytes: [UInt8] {
        let n = params.count
        return RcspFrame.head + [flags, opcode, UInt8((n >> 8) & 0xFF), UInt8(n & 0xFF)] + params + [RcspFrame.end]
    }

    static func command(opcode: UInt8, sn: UInt8, payload: [UInt8], wantsAnswer: Bool = true) -> RcspFrame {
        RcspFrame(flags: 0x80 | (wantsAnswer ? 0x40 : 0), opcode: opcode, params: [sn] + payload)
    }

    /// Answer to a command the earbuds sent (status 0), as PairFree RcspFrame.answer.
    static func answer(to f: RcspFrame) -> RcspFrame {
        RcspFrame(flags: 0x00, opcode: f.opcode, params: [0, f.sn ?? 0])
    }
}

/// Reassembles frames that may span several notifications.
final class RcspParser {
    private var buf: [UInt8] = []

    func feed(_ data: [UInt8]) -> [RcspFrame] {
        buf += data
        var out: [RcspFrame] = []
        while true {
            guard let start = indexOfHead() else {
                buf = Array(buf.suffix(2))
                return out
            }
            if start > 0 { buf.removeFirst(start) }
            guard buf.count >= 7 else { return out }
            let length = Int(buf[5]) << 8 | Int(buf[6])
            if length > 0x1000 { buf.removeFirst(); continue }
            let total = 7 + length + 1
            guard buf.count >= total else { return out }
            if buf[total - 1] != RcspFrame.end { buf.removeFirst(); continue }
            out.append(RcspFrame(flags: buf[3], opcode: buf[4], params: Array(buf[7..<(7 + length)])))
            buf.removeFirst(total)
        }
    }

    private func indexOfHead() -> Int? {
        guard buf.count >= 3 else { return nil }
        for i in 0...(buf.count - 3) where buf[i] == 0xFE && buf[i + 1] == 0xDC && buf[i + 2] == 0xBA { return i }
        return nil
    }
}

enum Hex {
    static func string(_ b: [UInt8]) -> String { b.map { String(format: "%02X", $0) }.joined(separator: " ") }
    static func bytes(_ s: String) -> [UInt8]? {
        let clean = s.replacingOccurrences(of: "0x", with: "").filter { $0.isHexDigit }
        guard clean.count % 2 == 0 else { return nil }
        var out: [UInt8] = []
        var i = clean.startIndex
        while i < clean.endIndex {
            let j = clean.index(i, offsetBy: 2)
            guard let v = UInt8(clean[i..<j], radix: 16) else { return nil }
            out.append(v); i = j
        }
        return out
    }
}

/// Mirror of tools/protocol_decoder.py classify_safety: only documented reads are sendable from the app.
enum SafetyGate {
    static func isReadOnly(_ f: RcspFrame) -> Bool {
        guard f.isCommand else { return false }
        switch f.opcode {
        case 0x03, 0xC1: return true                                   // target info, ADV read
        case 0x07: return f.payload == [0xFF, 0x00, 0x00, 0x00, 0x10]  // EQ sys-info read
        case 0xFF: return f.payload.count == 3 && f.payload[0] == 0xFE && f.payload[1] == 0x01 // QCY REQUEST
        default: return false
        }
    }
}
