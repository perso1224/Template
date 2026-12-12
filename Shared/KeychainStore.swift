import Foundation
import Security

/// Stores the Claude API key in the Keychain, in the App Group's access group,
/// so the app, its App Intents and the widget extension can all read it.
/// The key never leaves the device except in requests to api.anthropic.com.
enum KeychainStore {
    private static let service = "fisilti.anthropic"
    private static let account = "api-key"

    private static func baseQuery() -> [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
            kSecAttrAccessGroup as String: AppConfig.appGroupID,
        ]
    }

    static func save(_ key: String) throws {
        let trimmed = key.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw KeychainError.empty }
        delete()
        var query = baseQuery()
        query[kSecValueData as String] = Data(trimmed.utf8)
        // Readable after the first unlock, so lock screen widgets and Siri work while locked.
        query[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        let status = SecItemAdd(query as CFDictionary, nil)
        guard status == errSecSuccess else { throw KeychainError.status(status) }
    }

    static func read() -> String? {
        var query = baseQuery()
        query[kSecReturnData as String] = true
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        guard status == errSecSuccess, let data = item as? Data else { return nil }
        let key = String(decoding: data, as: UTF8.self)
        return key.isEmpty ? nil : key
    }

    static func delete() {
        SecItemDelete(baseQuery() as CFDictionary)
    }

    static var hasKey: Bool { read() != nil }
}

enum KeychainError: LocalizedError {
    case empty
    case status(OSStatus)

    var errorDescription: String? {
        switch self {
        case .empty: return "Anahtar boş olamaz."
        case .status(let s): return "Anahtar kaydedilemedi (Keychain hata kodu \(s))."
        }
    }
}
