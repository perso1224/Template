import ActivityKit
import SwiftUI
import WidgetKit

// iPhone 11 has no Dynamic Island: the lock screen view below is what the user sees,
// both on the lock screen and as the banner when an update alerts.
// The Dynamic Island closures are required by the API and kept minimal.

private let accent = Color(red: 0.85, green: 0.47, blue: 0.34)

struct RainLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: RainActivityAttributes.self) { context in
            RainLockScreenView(context: context)
                .activityBackgroundTint(Color(red: 0.10, green: 0.18, blue: 0.30))
                .activitySystemActionForegroundColor(.white)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.leading) {
                    Image(systemName: "cloud.rain.fill")
                }
                DynamicIslandExpandedRegion(.trailing) {
                    Text(context.state.startsAt, style: .time)
                }
                DynamicIslandExpandedRegion(.bottom) {
                    Text(context.state.isRaining ? "Yağmur yağıyor" : "Yağmur yaklaşıyor")
                }
            } compactLeading: {
                Image(systemName: "cloud.rain.fill")
            } compactTrailing: {
                Text(context.state.startsAt, style: .time)
            } minimal: {
                Image(systemName: "cloud.rain.fill")
            }
        }
    }
}

struct RainLockScreenView: View {
    let context: ActivityViewContext<RainActivityAttributes>

    private var state: RainActivityAttributes.ContentState { context.state }
    private var outlook: RainOutlook {
        RainOutlook(startsAt: state.startsAt, endsAt: state.endsAt, peakMm: state.peakMm, isRainingNow: state.isRaining)
    }

    var body: some View {
        HStack(spacing: 14) {
            Image(systemName: state.peakMm >= 2 ? "cloud.heavyrain.fill" : "cloud.rain.fill")
                .font(.system(size: 36))
                .symbolRenderingMode(.multicolor)
            VStack(alignment: .leading, spacing: 3) {
                Text("\(context.attributes.place) · \(outlook.intensityText)")
                    .font(.headline)
                if state.isRaining {
                    if let end = state.endsAt {
                        Text("Dinmesi bekleniyor: \(end, style: .time)")
                    } else {
                        Text("Yağmur sürüyor — şemsiyeni al.")
                    }
                } else {
                    HStack(spacing: 4) {
                        Text("Başlıyor:")
                        Text(state.startsAt, style: .relative)
                            .monospacedDigit()
                        Text("(\(state.startsAt, style: .time))")
                    }
                }
                Text("\(Int(state.temperature.rounded()))° · güncellendi \(state.updatedAt, style: .time)")
                    .font(.caption2)
                    .opacity(0.7)
            }
            .font(.subheadline)
            Spacer(minLength: 0)
        }
        .foregroundStyle(.white)
        .padding(16)
    }
}

struct AnswerLiveActivity: Widget {
    var body: some WidgetConfiguration {
        ActivityConfiguration(for: AnswerActivityAttributes.self) { context in
            AnswerLockScreenView(context: context)
                .activityBackgroundTint(Color(red: 0.14, green: 0.11, blue: 0.09))
                .activitySystemActionForegroundColor(.white)
        } dynamicIsland: { context in
            DynamicIsland {
                DynamicIslandExpandedRegion(.bottom) {
                    Text(context.state.tail).lineLimit(4)
                }
            } compactLeading: {
                Image(systemName: "sparkles")
            } compactTrailing: {
                Text("\(context.state.characterCount)")
            } minimal: {
                Image(systemName: "sparkles")
            }
        }
    }
}

struct AnswerLockScreenView: View {
    let context: ActivityViewContext<AnswerActivityAttributes>

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                    .foregroundStyle(accent)
                Text(context.attributes.question)
                    .font(.caption.weight(.semibold))
                    .lineLimit(1)
                Spacer(minLength: 0)
                Text(phaseText)
                    .font(.caption2)
                    .opacity(0.7)
            }
            if context.state.tail.isEmpty {
                Text("Claude düşünüyor…")
                    .font(.subheadline)
                    .opacity(0.8)
            } else {
                // Show the most recent lines; the full answer lands in the home screen widget.
                Text(context.state.tail)
                    .font(.subheadline)
                    .foregroundStyle(context.state.phase == .failed ? Color.red : Color.white)
                    .lineLimit(5)
                    .truncationMode(context.state.phase == .done ? .tail : .head)
            }
        }
        .foregroundStyle(.white)
        .padding(16)
    }

    private var icon: String {
        switch context.state.phase {
        case .thinking: return "ellipsis.bubble"
        case .writing: return "text.bubble"
        case .done: return "checkmark.bubble"
        case .failed: return "exclamationmark.bubble"
        }
    }

    private var phaseText: String {
        switch context.state.phase {
        case .thinking: return "düşünüyor"
        case .writing: return "\(context.state.characterCount) karakter"
        case .done: return "bitti"
        case .failed: return "hata"
        }
    }
}
