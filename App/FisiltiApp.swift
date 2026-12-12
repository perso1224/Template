import BackgroundTasks
import SwiftUI
import WidgetKit

@main
struct FisiltiApp: App {
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            SettingsView()
        }
        .onChange(of: scenePhase) { _, phase in
            if phase == .background { BackgroundRefresh.schedule() }
        }
        .backgroundTask(.appRefresh(AppConfig.refreshTaskID)) {
            await BackgroundRefresh.run()
        }
    }
}

/// Periodic background refresh (iOS decides the exact timing): weather, rain Live Activity, note of the day.
enum BackgroundRefresh {
    static func schedule() {
        let request = BGAppRefreshTaskRequest(identifier: AppConfig.refreshTaskID)
        request.earliestBeginDate = Date().addingTimeInterval(30 * 60)
        try? BGTaskScheduler.shared.submit(request)
    }

    static func run() async {
        schedule()
        guard let weather = try? await WeatherService.fetch() else { return }
        // In the background an existing activity can be updated or ended, but not started.
        await RainActivityController.evaluate(weather, canStart: false)
        _ = await DailyNoteService.todayNote(weather: weather)
        WidgetCenter.shared.reloadAllTimelines()
    }
}
