import SwiftUI
import WidgetKit

@main
struct FisiltiWidgetBundle: WidgetBundle {
    var body: some Widget {
        LockScreenWidget()
        HomeWidget()
        RainLiveActivity()
        AnswerLiveActivity()
    }
}
