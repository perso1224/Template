import ActivityKit
import Foundation

/// Live Activity: rain approaching Beyoğlu.
struct RainActivityAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var startsAt: Date
        var endsAt: Date?
        var peakMm: Double
        var isRaining: Bool
        var temperature: Double
        var updatedAt: Date
    }

    var place: String
}

/// Live Activity: a long Claude answer streaming in.
/// ActivityKit payloads are limited to 4 KB, so only the tail of the answer travels in the state.
struct AnswerActivityAttributes: ActivityAttributes {
    struct ContentState: Codable, Hashable {
        var tail: String
        var characterCount: Int
        var phase: Phase
    }

    enum Phase: String, Codable, Hashable {
        case thinking, writing, done, failed
    }

    var question: String

    static let maxTailCharacters = 600
    static func tail(of text: String) -> String {
        guard text.count > maxTailCharacters else { return text }
        return "…" + String(text.suffix(maxTailCharacters))
    }
}

extension RainOutlook {
    var intensityText: String {
        switch peakMm {
        case ..<0.5: return "Hafif yağmur"
        case ..<2: return "Yağmur"
        default: return "Kuvvetli yağmur"
        }
    }
}
