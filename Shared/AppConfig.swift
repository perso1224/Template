import Foundation

/// Values shared by the app and the widget extension.
enum AppConfig {
    /// App Group id, injected into both Info.plist files at build time (from the provisioning profile).
    static var appGroupID: String {
        (Bundle.main.object(forInfoDictionaryKey: "AppGroupID") as? String)
            .flatMap { $0.isEmpty ? nil : $0 } ?? "group.com.example.fisilti"
    }

    // Beyoğlu, İstanbul
    static let placeName = "Beyoğlu"
    static let latitude = 41.0369
    static let longitude = 28.9775
    static let timeZone = TimeZone(identifier: "Europe/Istanbul") ?? .current
    static let locale = Locale(identifier: "tr_TR")

    static let refreshTaskID = "fisilti.refresh"

    /// "2026-12-12" in İstanbul time; used to cache the note of the day.
    static func dayKey(for date: Date = Date()) -> String {
        let f = DateFormatter()
        f.calendar = Calendar(identifier: .gregorian)
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = timeZone
        f.dateFormat = "yyyy-MM-dd"
        return f.string(from: date)
    }

    static func longDate(_ date: Date = Date()) -> String {
        let f = DateFormatter()
        f.locale = locale
        f.timeZone = timeZone
        f.dateFormat = "d MMMM EEEE"
        return f.string(from: date)
    }
}
