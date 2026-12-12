import AppIntents
import SwiftUI
import WidgetKit

/// Edit the widget (long press → Edit Widget) to change the question its button asks.
struct HomeWidgetConfigIntent: WidgetConfigurationIntent {
    static var title: LocalizedStringResource = "Fısıltı"
    static var description = IntentDescription("Claude'un son yanıtı, hava durumu ve soru düğmesi.")

    @Parameter(title: "Düğme sorusu", default: "Bugün Beyoğlu'nda ne yapsam?")
    var question: String
}

struct HomeEntry: TimelineEntry {
    let date: Date
    let answer: StoredAnswer?
    let weather: WeatherSnapshot?
    let question: String
    let hasKey: Bool
}

struct HomeProvider: AppIntentTimelineProvider {
    func placeholder(in context: Context) -> HomeEntry {
        HomeEntry(
            date: Date(),
            answer: StoredAnswer(question: "Bugün ne giysem?", answer: "Hafif bir mont ve şemsiye yeterli.", date: Date(), isComplete: true),
            weather: .placeholder, question: "Bugün Beyoğlu'nda ne yapsam?", hasKey: true)
    }

    func snapshot(for configuration: HomeWidgetConfigIntent, in context: Context) async -> HomeEntry {
        if context.isPreview { return placeholder(in: context) }
        return HomeEntry(date: Date(), answer: SharedStore.latestAnswer, weather: SharedStore.weather,
                         question: configuration.question, hasKey: KeychainStore.hasKey)
    }

    func timeline(for configuration: HomeWidgetConfigIntent, in context: Context) async -> Timeline<HomeEntry> {
        let weather = await WeatherService.fetchOrCached()
        let entry = HomeEntry(date: Date(), answer: SharedStore.latestAnswer, weather: weather,
                              question: configuration.question, hasKey: KeychainStore.hasKey)
        return Timeline(entries: [entry], policy: .after(Date().addingTimeInterval(30 * 60)))
    }
}

struct HomeWidget: Widget {
    var body: some WidgetConfiguration {
        AppIntentConfiguration(kind: "FisiltiHome", intent: HomeWidgetConfigIntent.self, provider: HomeProvider()) { entry in
            HomeWidgetView(entry: entry)
                .containerBackground(for: .widget) {
                    LinearGradient(colors: [Color(red: 0.16, green: 0.12, blue: 0.10),
                                            Color(red: 0.32, green: 0.20, blue: 0.14)],
                                   startPoint: .topLeading, endPoint: .bottomTrailing)
                }
        }
        .configurationDisplayName("Fısıltı")
        .description("Claude'un son yanıtı, Beyoğlu havası ve tek dokunuşla soru.")
        .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
    }
}

private let accent = Color(red: 0.85, green: 0.47, blue: 0.34)

struct HomeWidgetView: View {
    @Environment(\.widgetFamily) private var family
    let entry: HomeEntry

    var body: some View {
        Group {
            switch family {
            case .systemSmall: small
            case .systemMedium: medium
            default: large
            }
        }
        .foregroundStyle(.white)
    }

    // MARK: Sizes

    private var small: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                weatherBadge
                Spacer()
                askButton(compact: true)
            }
            answerText(lines: 4)
            Spacer(minLength: 0)
        }
    }

    private var medium: some View {
        HStack(alignment: .top, spacing: 12) {
            VStack(alignment: .leading, spacing: 4) {
                weatherBlock
                Spacer(minLength: 0)
                askButton(compact: false)
            }
            .frame(width: 108, alignment: .leading)
            VStack(alignment: .leading, spacing: 4) {
                questionLine
                answerText(lines: 5)
                Spacer(minLength: 0)
            }
        }
    }

    private var large: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top) {
                weatherBlock
                Spacer()
                if let rain = entry.weather?.rain {
                    VStack(alignment: .trailing, spacing: 2) {
                        Image(systemName: "umbrella.fill").foregroundStyle(accent)
                        Text(rain.isRainingNow ? "Yağıyor" : "Yağmur")
                            .font(.caption2)
                        if !rain.isRainingNow {
                            Text(rain.startsAt, style: .time).font(.caption.bold())
                        }
                    }
                }
            }
            Divider().overlay(.white.opacity(0.3))
            questionLine
            answerText(lines: 10)
            Spacer(minLength: 0)
            HStack(spacing: 8) {
                askButton(compact: false)
                quickButton("Akşam ne yapsam?", icon: "moon.stars")
                Button(intent: CheckRainIntent()) {
                    Image(systemName: "cloud.rain")
                        .frame(maxWidth: .infinity)
                }
                .tint(.white.opacity(0.25))
            }
            .font(.caption.weight(.semibold))
        }
    }

    // MARK: Parts

    private var weatherBadge: some View {
        HStack(spacing: 3) {
            Image(systemName: entry.weather?.symbol ?? "cloud")
                .symbolRenderingMode(.multicolor)
            Text(entry.weather?.tempText ?? "--")
                .font(.headline)
        }
    }

    private var weatherBlock: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(AppConfig.placeName).font(.caption2).opacity(0.7)
            HStack(spacing: 4) {
                Image(systemName: entry.weather?.symbol ?? "cloud")
                    .symbolRenderingMode(.multicolor)
                Text(entry.weather?.tempText ?? "--")
                    .font(.system(size: 28, weight: .semibold, design: .rounded))
            }
            if let w = entry.weather {
                Text(w.summary).font(.caption)
                Text("↑\(Int(w.high.rounded()))° ↓\(Int(w.low.rounded()))° · %\(w.rainChance)")
                    .font(.caption2).opacity(0.8)
            }
        }
    }

    @ViewBuilder
    private var questionLine: some View {
        if let a = entry.answer, !a.question.isEmpty {
            Text(a.question)
                .font(.caption.weight(.semibold))
                .foregroundStyle(accent)
                .lineLimit(1)
        }
    }

    @ViewBuilder
    private func answerText(lines: Int) -> some View {
        if !entry.hasKey {
            Text("Fısıltı'yı bir kez aç ve API anahtarını kaydet.")
                .font(.caption)
        } else if let a = entry.answer {
            if !a.isComplete {
                Label("Düşünüyor…", systemImage: "ellipsis")
                    .font(.caption)
                    .opacity(0.8)
            } else {
                Text(a.answer)
                    .font(.caption)
                    .foregroundStyle(a.isError ? Color.red : Color.white)
                    .lineLimit(lines)
                    .minimumScaleFactor(0.85)
            }
        } else {
            Text("Düğmeye bas: “\(entry.question)”")
                .font(.caption)
                .opacity(0.8)
        }
    }

    private func askButton(compact: Bool) -> some View {
        Button(intent: AskFromWidgetIntent(question: entry.question)) {
            if compact {
                Image(systemName: "sparkles")
            } else {
                Label("Sor", systemImage: "sparkles")
                    .frame(maxWidth: .infinity)
            }
        }
        .tint(accent)
        .disabled(isBusy)
    }

    /// Pending for at most 3 minutes, so a killed request never locks the button.
    private var isBusy: Bool {
        guard let a = entry.answer, !a.isComplete else { return false }
        return Date().timeIntervalSince(a.date) < 180
    }

    private func quickButton(_ question: String, icon: String) -> some View {
        Button(intent: AskFromWidgetIntent(question: question)) {
            Image(systemName: icon).frame(maxWidth: .infinity)
        }
        .tint(.white.opacity(0.25))
    }
}
