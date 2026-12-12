import Foundation

struct RainOutlook: Codable, Hashable {
    var startsAt: Date
    var endsAt: Date?
    /// Highest precipitation in one 15‑minute slot (mm).
    var peakMm: Double
    var isRainingNow: Bool
}

struct WeatherSnapshot: Codable, Hashable {
    var fetchedAt: Date
    var temperature: Double
    var apparent: Double
    var code: Int
    var isDay: Bool
    var windKmh: Double
    var high: Double
    var low: Double
    var rainChance: Int
    var rain: RainOutlook?

    var symbol: String { WeatherCode.symbol(code, isDay: isDay) }
    var summary: String { WeatherCode.text(code) }
    var tempText: String { "\(Int(temperature.rounded()))°" }

    static let placeholder = WeatherSnapshot(
        fetchedAt: Date(), temperature: 14, apparent: 12, code: 2, isDay: true,
        windKmh: 12, high: 16, low: 9, rainChance: 20, rain: nil)
}

/// Weather for Beyoğlu from Open-Meteo (free, no API key).
enum WeatherService {
    static func fetch() async throws -> WeatherSnapshot {
        var c = URLComponents(string: "https://api.open-meteo.com/v1/forecast")!
        c.queryItems = [
            .init(name: "latitude", value: String(AppConfig.latitude)),
            .init(name: "longitude", value: String(AppConfig.longitude)),
            .init(name: "current", value: "temperature_2m,apparent_temperature,weather_code,is_day,wind_speed_10m"),
            .init(name: "daily", value: "temperature_2m_max,temperature_2m_min,precipitation_probability_max"),
            .init(name: "minutely_15", value: "precipitation"),
            .init(name: "forecast_minutely_15", value: "12"),
            .init(name: "forecast_days", value: "1"),
            .init(name: "timezone", value: "Europe/Istanbul"),
        ]
        var request = URLRequest(url: c.url!)
        request.timeoutInterval = 20
        let (data, response) = try await URLSession.shared.data(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else {
            throw URLError(.badServerResponse)
        }
        let r = try JSONDecoder().decode(OpenMeteoResponse.self, from: data)
        let snapshot = WeatherSnapshot(
            fetchedAt: Date(),
            temperature: r.current.temperature_2m,
            apparent: r.current.apparent_temperature ?? r.current.temperature_2m,
            code: r.current.weather_code,
            isDay: (r.current.is_day ?? 1) == 1,
            windKmh: r.current.wind_speed_10m ?? 0,
            high: r.daily?.temperature_2m_max.first.flatMap { $0 } ?? r.current.temperature_2m,
            low: r.daily?.temperature_2m_min.first.flatMap { $0 } ?? r.current.temperature_2m,
            rainChance: Int((r.daily?.precipitation_probability_max?.first.flatMap { $0 } ?? 0).rounded()),
            rain: rainOutlook(r.minutely_15))
        SharedStore.weather = snapshot
        return snapshot
    }

    /// Fetches fresh weather, or falls back to the cached copy.
    static func fetchOrCached() async -> WeatherSnapshot? {
        if let fresh = try? await fetch() { return fresh }
        return SharedStore.weather
    }

    /// Rain within the next two hours (≥ 0.1 mm in a 15‑minute slot).
    static func rainOutlook(_ m: OpenMeteoResponse.Minutely?, now: Date = Date()) -> RainOutlook? {
        guard let m, let values = m.precipitation else { return nil }
        let threshold = 0.1
        let horizon = now.addingTimeInterval(2 * 3600)
        let slots: [(Date, Double)] = zip(m.time, values).compactMap { t, v in
            guard let d = parseLocal(t) else { return nil }
            return (d, v ?? 0)
        }
        // Keep the slot that contains "now" and everything after it.
        let upcoming = slots.filter { $0.0.addingTimeInterval(15 * 60) > now }
        guard let startIndex = upcoming.firstIndex(where: { $0.1 >= threshold && $0.0 <= horizon }) else { return nil }
        let start = upcoming[startIndex].0
        var end: Date?
        var peak = 0.0
        for (date, value) in upcoming[startIndex...] {
            if value >= threshold {
                peak = max(peak, value)
            } else {
                end = date
                break
            }
        }
        return RainOutlook(startsAt: max(start, now), endsAt: end, peakMm: peak, isRainingNow: start <= now)
    }

    private static func parseLocal(_ s: String) -> Date? {
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_US_POSIX")
        f.timeZone = AppConfig.timeZone
        f.dateFormat = "yyyy-MM-dd'T'HH:mm"
        return f.date(from: s)
    }
}

struct OpenMeteoResponse: Decodable {
    struct Current: Decodable {
        let temperature_2m: Double
        let apparent_temperature: Double?
        let weather_code: Int
        let is_day: Int?
        let wind_speed_10m: Double?
    }
    struct Daily: Decodable {
        let temperature_2m_max: [Double?]
        let temperature_2m_min: [Double?]
        let precipitation_probability_max: [Double?]?
    }
    struct Minutely: Decodable {
        let time: [String]
        let precipitation: [Double?]?
    }
    let current: Current
    let daily: Daily?
    let minutely_15: Minutely?
}

/// WMO weather codes → SF Symbol and Turkish text.
enum WeatherCode {
    static func symbol(_ code: Int, isDay: Bool) -> String {
        switch code {
        case 0: return isDay ? "sun.max.fill" : "moon.stars.fill"
        case 1, 2: return isDay ? "cloud.sun.fill" : "cloud.moon.fill"
        case 3: return "cloud.fill"
        case 45, 48: return "cloud.fog.fill"
        case 51, 53, 55, 56, 57: return "cloud.drizzle.fill"
        case 61, 63, 80, 81: return "cloud.rain.fill"
        case 65, 82: return "cloud.heavyrain.fill"
        case 66, 67: return "cloud.sleet.fill"
        case 71, 73, 75, 77, 85, 86: return "cloud.snow.fill"
        case 95, 96, 99: return "cloud.bolt.rain.fill"
        default: return "cloud.fill"
        }
    }

    static func text(_ code: Int) -> String {
        switch code {
        case 0: return "Açık"
        case 1: return "Az bulutlu"
        case 2: return "Parçalı bulutlu"
        case 3: return "Kapalı"
        case 45, 48: return "Sisli"
        case 51, 53, 55: return "Çiseleme"
        case 56, 57: return "Dondurucu çiseleme"
        case 61: return "Hafif yağmur"
        case 63: return "Yağmurlu"
        case 65: return "Kuvvetli yağmur"
        case 66, 67: return "Dondurucu yağmur"
        case 71, 73, 75, 77: return "Karlı"
        case 80, 81: return "Sağanak"
        case 82: return "Kuvvetli sağanak"
        case 85, 86: return "Kar sağanağı"
        case 95: return "Gök gürültülü"
        case 96, 99: return "Dolulu fırtına"
        default: return "Bulutlu"
        }
    }
}
