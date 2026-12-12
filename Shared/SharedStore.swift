import Foundation

struct StoredAnswer: Codable, Hashable {
    var question: String
    var answer: String
    var date: Date
    var isComplete: Bool
    var isError: Bool = false
}

struct DailyNote: Codable, Hashable {
    var day: String
    var text: String
    var fromClaude: Bool
}

/// App Group UserDefaults: the bridge between the app process (intents) and the widget extension.
enum SharedStore {
    static var defaults: UserDefaults {
        UserDefaults(suiteName: AppConfig.appGroupID) ?? .standard
    }

    private static func get<T: Decodable>(_ key: String, as type: T.Type) -> T? {
        guard let data = defaults.data(forKey: key) else { return nil }
        return try? JSONDecoder().decode(T.self, from: data)
    }

    private static func set<T: Encodable>(_ value: T?, _ key: String) {
        if let value, let data = try? JSONEncoder().encode(value) {
            defaults.set(data, forKey: key)
        } else {
            defaults.removeObject(forKey: key)
        }
    }

    static var latestAnswer: StoredAnswer? {
        get { get("latestAnswer", as: StoredAnswer.self) }
        set { set(newValue, "latestAnswer") }
    }

    static var dailyNote: DailyNote? {
        get { get("dailyNote", as: DailyNote.self) }
        set { set(newValue, "dailyNote") }
    }

    static var weather: WeatherSnapshot? {
        get { get("weather", as: WeatherSnapshot.self) }
        set { set(newValue, "weather") }
    }

    /// How hard Claude thinks before answering questions (Opus 5.5 `output_config.effort`).
    static var effort: ClaudeEffort {
        get { ClaudeEffort(rawValue: defaults.string(forKey: "effort") ?? "") ?? .low }
        set { defaults.set(newValue.rawValue, forKey: "effort") }
    }

    /// Whether Claude should write the lock screen note of the day (one short request per day).
    static var claudeNoteEnabled: Bool {
        get { defaults.object(forKey: "claudeNote") as? Bool ?? true }
        set { defaults.set(newValue, forKey: "claudeNote") }
    }
}
