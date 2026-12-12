import Foundation

/// The short "note of the day" shown on the lock screen.
/// Claude writes it once a day (cached in the App Group); a built-in list covers missing key / no network.
enum DailyNoteService {
    static let fallbackNotes = [
        "Bugün bir şeyi yavaşça yap.",
        "Kısa bir yürüyüş, uzun bir düşünceden iyidir.",
        "Bir arkadaşına haber ver.",
        "Su içmeyi unutma.",
        "Küçük bir işi şimdi bitir.",
        "Galata'ya bak, acele etme.",
        "Bugün bir şey öğren, bir şey öğret.",
        "Telefonu bırak, gökyüzüne bak.",
        "Bir çay molası hak ettin.",
        "Plan yap ama esnek kal.",
    ]

    static func fallback(for date: Date = Date()) -> String {
        let day = Calendar.current.ordinality(of: .day, in: .year, for: date) ?? 0
        return fallbackNotes[day % fallbackNotes.count]
    }

    /// Today's note if already cached, otherwise the fallback (no network).
    static func cachedOrFallback() -> String {
        if let note = SharedStore.dailyNote, note.day == AppConfig.dayKey() { return note.text }
        return fallback()
    }

    /// Returns today's note, asking Claude at most once per day.
    static func todayNote(weather: WeatherSnapshot?) async -> String {
        let today = AppConfig.dayKey()
        if let note = SharedStore.dailyNote, note.day == today, note.fromClaude || !SharedStore.claudeNoteEnabled {
            return note.text
        }
        guard SharedStore.claudeNoteEnabled, let client = try? ClaudeClient.fromKeychain() else {
            let text = fallback()
            SharedStore.dailyNote = DailyNote(day: today, text: text, fromClaude: false)
            return text
        }
        var context = "Tarih: \(AppConfig.longDate())."
        if let w = weather {
            context += " Beyoğlu havası: \(w.summary), \(Int(w.temperature.rounded()))°C (en yüksek \(Int(w.high.rounded()))°, en düşük \(Int(w.low.rounded()))°), yağış ihtimali %\(w.rainChance)."
        }
        let prompt = """
        \(context)
        Kilit ekranı için bugünün notunu yaz: tek cümle, en fazla 55 karakter, Türkçe, \
        sıcak ve pratik (havaya uygun küçük bir öneri olabilir). Emoji, tırnak ve açıklama yok; sadece notu yaz.
        """
        do {
            var text = try await client.ask(prompt, effort: .low, maxTokens: 4000)
            text = text.trimmingCharacters(in: CharacterSet(charactersIn: "\"“”' \n"))
            if text.count > 80 { text = String(text.prefix(78)) + "…" }
            SharedStore.dailyNote = DailyNote(day: today, text: text, fromClaude: true)
            return text
        } catch {
            return fallback()
        }
    }
}
