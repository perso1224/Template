import ActivityKit
import Foundation
import WidgetKit

/// Streams a Claude answer into a lock screen Live Activity, then saves it for the widgets.
enum AnswerActivityController {
    /// Returns the stored answer (complete or error). Never throws, so widget buttons always end cleanly.
    @discardableResult
    static func run(question rawQuestion: String, effort: ClaudeEffort) async -> StoredAnswer {
        let question = rawQuestion.trimmingCharacters(in: .whitespacesAndNewlines)
        SharedStore.latestAnswer = StoredAnswer(question: question, answer: "", date: Date(), isComplete: false)
        WidgetCenter.shared.reloadAllTimelines()

        var activity: Activity<AnswerActivityAttributes>?
        if ActivityAuthorizationInfo().areActivitiesEnabled {
            let attributes = AnswerActivityAttributes(question: String(question.prefix(120)))
            let state = AnswerActivityAttributes.ContentState(tail: "", characterCount: 0, phase: .thinking)
            activity = try? Activity.request(
                attributes: attributes,
                content: ActivityContent(state: state, staleDate: Date().addingTimeInterval(10 * 60)),
                pushType: nil)
        }

        let throttle = Throttle(interval: 1.0)
        let result: StoredAnswer
        do {
            let client = try ClaudeClient.fromKeychain()
            let answer = try await client.ask(question, effort: effort, maxTokens: 32000) { text in
                guard let activity, throttle.shouldFire() else { return }
                let state = AnswerActivityAttributes.ContentState(
                    tail: AnswerActivityAttributes.tail(of: text), characterCount: text.count, phase: .writing)
                await activity.update(ActivityContent(state: state, staleDate: Date().addingTimeInterval(10 * 60)))
            }
            result = StoredAnswer(question: question, answer: answer, date: Date(), isComplete: true)
            if let activity {
                let state = AnswerActivityAttributes.ContentState(
                    tail: AnswerActivityAttributes.tail(of: answer), characterCount: answer.count, phase: .done)
                // A banner on the home screen (iPhone 11 has no Dynamic Island) when the answer is ready.
                await activity.update(
                    ActivityContent(state: state, staleDate: nil),
                    alertConfiguration: AlertConfiguration(
                        title: "Claude yanıtladı",
                        body: "\(String(answer.prefix(120)))",
                        sound: .default))
                await activity.end(ActivityContent(state: state, staleDate: nil),
                                   dismissalPolicy: .after(Date().addingTimeInterval(20 * 60)))
            }
        } catch {
            let message = error.localizedDescription
            result = StoredAnswer(question: question, answer: message, date: Date(), isComplete: true, isError: true)
            if let activity {
                let state = AnswerActivityAttributes.ContentState(tail: message, characterCount: 0, phase: .failed)
                await activity.end(ActivityContent(state: state, staleDate: nil),
                                   dismissalPolicy: .after(Date().addingTimeInterval(5 * 60)))
            }
        }

        SharedStore.latestAnswer = result
        WidgetCenter.shared.reloadAllTimelines()
        return result
    }
}

/// Starts, updates or ends the "rain approaching" Live Activity.
enum RainActivityController {
    /// Fetch weather and evaluate. Starting a Live Activity is allowed here because
    /// this runs inside a LiveActivityIntent (or with the app in the foreground).
    static func checkNow() async -> String {
        guard let weather = try? await WeatherService.fetch() else {
            return "Hava durumu alınamadı."
        }
        WidgetCenter.shared.reloadAllTimelines()
        return await evaluate(weather, canStart: true)
    }

    @discardableResult
    static func evaluate(_ weather: WeatherSnapshot, canStart: Bool) async -> String {
        let existing = Activity<RainActivityAttributes>.activities.first

        guard let rain = weather.rain else {
            if let existing {
                await existing.end(existing.content, dismissalPolicy: .after(Date().addingTimeInterval(10 * 60)))
            }
            return "Önümüzdeki 2 saatte \(AppConfig.placeName) için yağmur beklenmiyor. \(weather.summary), \(weather.tempText)."
        }

        let state = RainActivityAttributes.ContentState(
            startsAt: rain.startsAt, endsAt: rain.endsAt, peakMm: rain.peakMm,
            isRaining: rain.isRainingNow, temperature: weather.temperature, updatedAt: Date())
        let stale = (rain.endsAt ?? rain.startsAt).addingTimeInterval(30 * 60)
        let content = ActivityContent(state: state, staleDate: stale)

        let minutes = max(0, Int(rain.startsAt.timeIntervalSinceNow / 60))
        let message = rain.isRainingNow
            ? "\(AppConfig.placeName)'da şu an \(rain.intensityText.lowercased()) var."
            : "\(AppConfig.placeName)'da yaklaşık \(minutes) dakika içinde \(rain.intensityText.lowercased()) bekleniyor."

        if let existing {
            let wasRaining = existing.content.state.isRaining
            let alert: AlertConfiguration? = (!wasRaining && rain.isRainingNow)
                ? AlertConfiguration(title: "Yağmur başladı", body: "\(message)", sound: .default)
                : nil
            await existing.update(content, alertConfiguration: alert)
        } else if canStart, ActivityAuthorizationInfo().areActivitiesEnabled {
            _ = try? Activity.request(
                attributes: RainActivityAttributes(place: AppConfig.placeName),
                content: content, pushType: nil)
        }
        return message
    }
}

/// Limits Live Activity updates to about one per second while text streams in.
final class Throttle {
    private let interval: TimeInterval
    private var last = Date.distantPast
    private let lock = NSLock()

    init(interval: TimeInterval) { self.interval = interval }

    func shouldFire() -> Bool {
        lock.lock(); defer { lock.unlock() }
        let now = Date()
        guard now.timeIntervalSince(last) >= interval else { return false }
        last = now
        return true
    }
}
