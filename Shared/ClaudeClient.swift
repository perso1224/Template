import Foundation

enum ClaudeEffort: String, CaseIterable, Codable, Identifiable {
    case low, medium, high
    var id: String { rawValue }
    var title: String {
        switch self {
        case .low: return "Hızlı"
        case .medium: return "Dengeli"
        case .high: return "Derin"
        }
    }
}

enum ClaudeError: LocalizedError, CustomLocalizedStringResourceConvertible {
    case missingKey
    case invalidKey
    case rateLimited
    case overloaded
    case refused
    case empty
    case http(Int, String)
    case network(String)

    var errorDescription: String? {
        switch self {
        case .missingKey: return "API anahtarı yok. Fısıltı uygulamasını bir kez açıp Claude API anahtarını kaydet."
        case .invalidKey: return "API anahtarı geçersiz. Uygulamadan yeni anahtar gir."
        case .rateLimited: return "Çok fazla istek gönderildi; biraz sonra tekrar dene."
        case .overloaded: return "Claude şu an yoğun; biraz sonra tekrar dene."
        case .refused: return "Claude bu soruyu yanıtlamadı."
        case .empty: return "Boş yanıt geldi."
        case .http(let code, let msg): return "Claude API hatası (\(code)): \(msg)"
        case .network(let msg): return "Bağlantı hatası: \(msg)"
        }
    }

    var localizedStringResource: LocalizedStringResource {
        "\(errorDescription ?? "Hata")"
    }
}

/// Minimal Claude Messages API client over raw HTTP (there is no official Swift SDK).
/// Always streams (Server-Sent Events) so long answers never hit request timeouts
/// and Live Activities can show text as it arrives.
struct ClaudeClient {
    static let model = "claude-opus-5-5"
    static let endpoint = URL(string: "https://api.anthropic.com/v1/messages")!
    static let apiVersion = "2026-10-21"
    /// Server-side refusal fallback: if a safety classifier declines, the API retries on a fallback model in the same call.
    static let fallbackBeta = "server-side-fallback-2026-07-01"

    static let defaultSystem = """
    Sen kullanıcının iPhone'unda, uygulama açılmadan çalışan kısa ve net bir asistansın. \
    Kullanıcı İstanbul Beyoğlu'nda yaşıyor. Hangi dilde sorulursa o dilde yanıt ver (çoğunlukla Türkçe). \
    Yanıtın küçük bir kartta veya kilit ekranında görünecek: Markdown başlık, tablo ya da kod bloğu kullanma; \
    kısa paragraflar ve gerekirse basit madde işaretleri (•) kullan. Gereksiz giriş cümlesi yazma.
    """

    let apiKey: String

    static func fromKeychain() throws -> ClaudeClient {
        guard let key = KeychainStore.read() else { throw ClaudeError.missingKey }
        return ClaudeClient(apiKey: key)
    }

    /// Sends one question and returns the full answer text.
    /// `onText` receives the accumulated answer each time new text arrives.
    func ask(
        _ prompt: String,
        system: String = ClaudeClient.defaultSystem,
        effort: ClaudeEffort,
        maxTokens: Int = 16000,
        onText: ((String) async -> Void)? = nil
    ) async throws -> String {
        let body: [String: Any] = [
            "model": Self.model,
            "max_tokens": maxTokens,
            "stream": true,
            "system": system,
            // Thinking is always adaptive on Opus 5.5; effort is the only depth control.
            "output_config": ["effort": effort.rawValue],
            "fallbacks": "default",
            "messages": [["role": "user", "content": prompt]],
        ]
        var request = URLRequest(url: Self.endpoint)
        request.httpMethod = "POST"
        request.timeoutInterval = 120
        request.setValue("application/json", forHTTPHeaderField: "content-type")
        request.setValue(apiKey, forHTTPHeaderField: "x-api-key")
        request.setValue(Self.apiVersion, forHTTPHeaderField: "anthropic-version")
        request.setValue(Self.fallbackBeta, forHTTPHeaderField: "anthropic-beta")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        var attempt = 0
        while true {
            attempt += 1
            do {
                return try await stream(request, onText: onText)
            } catch let error as ClaudeError {
                // Retry transient failures that happen before any text arrived.
                switch error {
                case .overloaded, .rateLimited, .http(500...599, _):
                    if attempt < 3 {
                        try await Task.sleep(nanoseconds: UInt64(attempt) * 2_000_000_000)
                        continue
                    }
                default: break
                }
                throw error
            }
        }
    }

    private func stream(_ request: URLRequest, onText: ((String) async -> Void)?) async throws -> String {
        let bytes: URLSession.AsyncBytes
        let response: URLResponse
        do {
            (bytes, response) = try await URLSession.shared.bytes(for: request)
        } catch {
            throw ClaudeError.network(error.localizedDescription)
        }
        guard let http = response as? HTTPURLResponse else { throw ClaudeError.network("Yanıt yok") }

        if http.statusCode != 200 {
            var data = Data()
            for try await byte in bytes {
                data.append(byte)
                if data.count > 32_768 { break }
            }
            let message = (try? JSONDecoder().decode(ErrorEnvelope.self, from: data))?.error.message
                ?? String(decoding: data, as: UTF8.self)
            switch http.statusCode {
            case 401, 403: throw ClaudeError.invalidKey
            case 429: throw ClaudeError.rateLimited
            case 529: throw ClaudeError.overloaded
            default: throw ClaudeError.http(http.statusCode, message)
            }
        }

        var text = ""
        var stopReason: String?
        let decoder = JSONDecoder()
        do {
            for try await line in bytes.lines {
                guard line.hasPrefix("data:") else { continue }
                let payload = line.dropFirst(5).trimmingCharacters(in: .whitespaces)
                guard let data = payload.data(using: .utf8),
                      let event = try? decoder.decode(StreamEvent.self, from: data) else { continue }

                switch event.type {
                case "content_block_start":
                    // A fallback block means another model takes over the answer; start the text again.
                    if event.contentBlock?.type == "fallback" { text = "" }
                case "content_block_delta":
                    if event.delta?.type == "text_delta", let piece = event.delta?.text {
                        text += piece
                        await onText?(text)
                    }
                case "message_delta":
                    if let reason = event.delta?.stopReason { stopReason = reason }
                case "error":
                    let kind = event.error?.type ?? ""
                    if kind == "overloaded_error" && text.isEmpty { throw ClaudeError.overloaded }
                    throw ClaudeError.http(http.statusCode, event.error?.message ?? kind)
                default:
                    break
                }
            }
        } catch let error as ClaudeError {
            throw error
        } catch {
            if text.isEmpty { throw ClaudeError.network(error.localizedDescription) }
            text += " …"
        }

        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        if stopReason == "refusal" && trimmed.isEmpty { throw ClaudeError.refused }
        guard !trimmed.isEmpty else { throw ClaudeError.empty }
        return stopReason == "max_tokens" ? trimmed + " …" : trimmed
    }
}

private struct StreamEvent: Decodable {
    let type: String
    let delta: Delta?
    let contentBlock: Block?
    let error: APIError?

    struct Delta: Decodable {
        let type: String?
        let text: String?
        let stopReason: String?
        enum CodingKeys: String, CodingKey {
            case type, text
            case stopReason = "stop_reason"
        }
    }

    struct Block: Decodable { let type: String? }

    enum CodingKeys: String, CodingKey {
        case type, delta, error
        case contentBlock = "content_block"
    }
}

private struct APIError: Decodable {
    let type: String?
    let message: String?
}

private struct ErrorEnvelope: Decodable {
    let error: APIError
}
