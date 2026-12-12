import AppIntents
import SwiftUI
import WidgetKit

/// Siri / Shortcuts / Back Tap: ask Claude without opening the app.
/// The answer appears as a snippet over whatever is on screen.
struct AskClaudeIntent: AppIntent {
    static var title: LocalizedStringResource = "Claude'a Sor"
    static var description = IntentDescription("Uygulamayı açmadan Claude'a soru sorar; yanıt ekranın üstünde kart olarak görünür.")
    static var openAppWhenRun: Bool = false

    @Parameter(title: "Soru", requestValueDialog: IntentDialog("Ne sormak istersin?"))
    var question: String

    static var parameterSummary: some ParameterSummary {
        Summary("Claude'a sor: \(\.$question)")
    }

    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        let client = try ClaudeClient.fromKeychain()
        let answer = try await client.ask(question, effort: SharedStore.effort)
        let stored = StoredAnswer(question: question, answer: answer, date: Date(), isComplete: true)
        SharedStore.latestAnswer = stored
        WidgetCenter.shared.reloadAllTimelines()

        // `full` is spoken when there is no screen to look at (e.g. AirPods); `supporting` sits above the card.
        let spoken = answer.count > 400 ? String(answer.prefix(400)) + "…" : answer
        return .result(
            dialog: IntentDialog(full: "\(spoken)", supporting: "Claude"),
            view: AnswerSnippetView(answer: stored))
    }
}

/// Same question, but the answer streams into a lock screen Live Activity (good for long answers).
struct AskClaudeLiveIntent: LiveActivityIntent {
    static var title: LocalizedStringResource = "Claude'a Sor (Canlı Etkinlik)"
    static var description = IntentDescription("Uzun yanıtlar için: yanıt kilit ekranında canlı etkinlik olarak akar, bitince kart olarak da gösterilir.")
    static var openAppWhenRun: Bool = false

    @Parameter(title: "Soru", requestValueDialog: IntentDialog("Ne sormak istersin?"))
    var question: String

    static var parameterSummary: some ParameterSummary {
        Summary("Claude'a canlı sor: \(\.$question)")
    }

    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        guard KeychainStore.hasKey else { throw ClaudeError.missingKey }
        let stored = await AnswerActivityController.run(
            question: question, effort: max(SharedStore.effort, .medium))
        let dialog: IntentDialog = stored.isError ? IntentDialog("\(stored.answer)") : IntentDialog("Yanıt hazır.")
        return .result(dialog: dialog, view: AnswerSnippetView(answer: stored))
    }
}

/// Shows the last answer again.
struct ShowLatestAnswerIntent: AppIntent {
    static var title: LocalizedStringResource = "Son Claude Yanıtı"
    static var openAppWhenRun: Bool = false

    func perform() async throws -> some IntentResult & ProvidesDialog & ShowsSnippetView {
        guard let latest = SharedStore.latestAnswer, latest.isComplete else {
            return .result(dialog: "Henüz bir yanıt yok.", view: AnswerSnippetView(answer: nil))
        }
        return .result(dialog: "Son yanıt", view: AnswerSnippetView(answer: latest))
    }
}

extension ClaudeEffort: Comparable {
    private var rank: Int { ClaudeEffort.allCases.firstIndex(of: self) ?? 0 }
    static func < (a: ClaudeEffort, b: ClaudeEffort) -> Bool { a.rank < b.rank }
}

struct AnswerSnippetView: View {
    let answer: StoredAnswer?

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if let answer {
                Label(answer.question, systemImage: "questionmark.bubble")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(.secondary)
                    .lineLimit(2)
                Text(answer.answer)
                    .font(.body)
                    .foregroundStyle(answer.isError ? .red : .primary)
                    .fixedSize(horizontal: false, vertical: true)
                Text(answer.date, style: .time)
                    .font(.caption2)
                    .foregroundStyle(.tertiary)
            } else {
                Text("Henüz bir yanıt yok. “Claude'a Sor” kısayolunu dene.")
                    .font(.body)
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct FisiltiShortcuts: AppShortcutsProvider {
    static var appShortcuts: [AppShortcut] {
        AppShortcut(
            intent: AskClaudeIntent(),
            phrases: [
                "\(.applicationName)'ya sor",
                "\(.applicationName) ile konuş",
                "\(.applicationName) soru",
            ],
            shortTitle: "Claude'a Sor",
            systemImageName: "sparkles")
        AppShortcut(
            intent: AskClaudeLiveIntent(),
            phrases: [
                "\(.applicationName) canlı sor",
                "\(.applicationName) uzun yanıt",
            ],
            shortTitle: "Canlı Yanıt",
            systemImageName: "text.bubble")
        AppShortcut(
            intent: CheckRainIntent(),
            phrases: [
                "\(.applicationName) yağmur var mı",
                "\(.applicationName) yağmur kontrol",
            ],
            shortTitle: "Yağmur Kontrolü",
            systemImageName: "cloud.rain")
        AppShortcut(
            intent: ShowLatestAnswerIntent(),
            phrases: ["\(.applicationName) son yanıt"],
            shortTitle: "Son Yanıt",
            systemImageName: "clock.arrow.circlepath")
    }
}
