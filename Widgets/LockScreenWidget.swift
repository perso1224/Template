import SwiftUI
import WidgetKit

struct WeatherNoteEntry: TimelineEntry {
    let date: Date
    let weather: WeatherSnapshot?
    let note: String
}

struct WeatherNoteProvider: TimelineProvider {
    func placeholder(in context: Context) -> WeatherNoteEntry {
        WeatherNoteEntry(date: Date(), weather: .placeholder, note: "Galata'ya bak, acele etme.")
    }

    func getSnapshot(in context: Context, completion: @escaping (WeatherNoteEntry) -> Void) {
        completion(WeatherNoteEntry(
            date: Date(),
            weather: SharedStore.weather ?? .placeholder,
            note: DailyNoteService.cachedOrFallback()))
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<WeatherNoteEntry>) -> Void) {
        Task {
            let weather = await WeatherService.fetchOrCached()
            let note = await DailyNoteService.todayNote(weather: weather)
            let entry = WeatherNoteEntry(date: Date(), weather: weather, note: note)
            // Refresh every 30 minutes, and right after midnight for a new note.
            let next = min(Date().addingTimeInterval(30 * 60), nextMidnight())
            completion(Timeline(entries: [entry], policy: .after(next)))
        }
    }

    private func nextMidnight() -> Date {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = AppConfig.timeZone
        let start = cal.startOfDay(for: Date())
        return cal.date(byAdding: DateComponents(day: 1, minute: 1), to: start) ?? Date().addingTimeInterval(3600)
    }
}

/// Lock screen: today's weather in Beyoğlu + Claude's note of the day.
struct LockScreenWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "LockScreenWeatherNote", provider: WeatherNoteProvider()) { entry in
            LockScreenWidgetView(entry: entry)
                .containerBackground(for: .widget) { Color.clear }
        }
        .configurationDisplayName("Beyoğlu Hava + Günün Notu")
        .description("Bugünün havası ve Claude'un kısa notu.")
        .supportedFamilies([.accessoryCircular, .accessoryRectangular, .accessoryInline])
    }
}

struct LockScreenWidgetView: View {
    @Environment(\.widgetFamily) private var family
    let entry: WeatherNoteEntry

    var body: some View {
        switch family {
        case .accessoryCircular: circular
        case .accessoryInline: inline
        default: rectangular
        }
    }

    private var circular: some View {
        ZStack {
            AccessoryWidgetBackground()
            VStack(spacing: 0) {
                Image(systemName: entry.weather?.symbol ?? "cloud")
                    .font(.system(size: 16))
                    .widgetAccentable()
                Text(entry.weather?.tempText ?? "--")
                    .font(.system(size: 17, weight: .semibold, design: .rounded))
                if let w = entry.weather {
                    Text("\(Int(w.low.rounded()))/\(Int(w.high.rounded()))")
                        .font(.system(size: 9))
                        .foregroundStyle(.secondary)
                }
            }
        }
    }

    private var inline: some View {
        HStack {
            Image(systemName: entry.weather?.symbol ?? "cloud")
            Text("\(entry.weather?.tempText ?? "--") · \(entry.note)")
        }
    }

    private var rectangular: some View {
        VStack(alignment: .leading, spacing: 1) {
            HStack(spacing: 4) {
                Image(systemName: entry.weather?.symbol ?? "cloud")
                    .widgetAccentable()
                if let w = entry.weather {
                    Text("\(w.tempText) \(w.summary)")
                        .font(.headline)
                    Spacer(minLength: 0)
                    if let rain = w.rain {
                        Image(systemName: "umbrella.fill")
                        Text(rain.startsAt, style: .time).font(.caption2)
                    } else {
                        Text("%\(w.rainChance)").font(.caption)
                    }
                } else {
                    Text(AppConfig.placeName).font(.headline)
                }
            }
            Text(entry.note)
                .font(.caption)
                .lineLimit(2)
                .minimumScaleFactor(0.8)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
