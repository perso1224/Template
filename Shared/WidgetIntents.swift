import AppIntents
import Foundation
import WidgetKit

// These intents are compiled into the app AND the widget extension (widget buttons need the type),
// but as LiveActivityIntents the system always runs `perform()` in the app's process,
// launched in the background. The WIDGET_EXTENSION copy is never executed.

/// Home screen widget button: asks Claude, streams the answer into a Live Activity,
/// then shows it in the widget.
struct AskFromWidgetIntent: LiveActivityIntent {
    static var title: LocalizedStringResource = "Widget'tan Claude'a Sor"
    static var isDiscoverable: Bool = false

    @Parameter(title: "Soru")
    var question: String

    init() {}

    init(question: String) {
        self.question = question
    }

    func perform() async throws -> some IntentResult {
        #if !WIDGET_EXTENSION
        _ = await AnswerActivityController.run(question: question, effort: SharedStore.effort)
        #endif
        return .result()
    }
}

/// Checks rain for the next two hours and starts / updates / ends the rain Live Activity.
/// Run it from a widget button, Siri, or a Shortcuts time-of-day automation.
struct CheckRainIntent: LiveActivityIntent {
    static var title: LocalizedStringResource = "Yağmuru Kontrol Et"
    static var description = IntentDescription("Beyoğlu için önümüzdeki 2 saatte yağmur bekleniyorsa kilit ekranında canlı etkinlik başlatır.")

    init() {}

    func perform() async throws -> some IntentResult & ProvidesDialog {
        var message = "Kontrol edildi."
        #if !WIDGET_EXTENSION
        message = await RainActivityController.checkNow()
        #endif
        return .result(dialog: "\(message)")
    }
}
