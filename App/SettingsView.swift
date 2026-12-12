import ActivityKit
import SwiftUI
import WidgetKit

/// The only screen. Open it once to save the API key; everything else lives in widgets, Siri and Live Activities.
struct SettingsView: View {
    @State private var keyInput = ""
    @State private var hasKey = KeychainStore.hasKey
    @State private var effort = SharedStore.effort
    @State private var claudeNote = SharedStore.claudeNoteEnabled
    @State private var status: String?
    @State private var busy = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    if hasKey {
                        Label("API anahtarı kayıtlı", systemImage: "checkmark.seal.fill")
                            .foregroundStyle(.green)
                    }
                    SecureField(hasKey ? "Yeni anahtar (değiştirmek için)" : "sk-ant-…", text: $keyInput)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .font(.system(.body, design: .monospaced))
                    Button("Kaydet") { save() }
                        .disabled(keyInput.trimmingCharacters(in: .whitespaces).isEmpty)
                    if hasKey {
                        Button("Test et") { Task { await test() } }
                            .disabled(busy)
                        Button("Anahtarı sil", role: .destructive) {
                            KeychainStore.delete()
                            hasKey = false
                            status = "Anahtar silindi."
                        }
                    }
                } header: {
                    Text("Claude API anahtarı")
                } footer: {
                    Text("Anahtar yalnızca bu iPhone'un Anahtar Zinciri'nde (App Group ile widget'larla paylaşılır) saklanır ve sadece api.anthropic.com'a gönderilir. Anahtarı console.anthropic.com → API Keys bölümünden alabilirsin.")
                }

                Section {
                    Picker("Yanıt derinliği", selection: $effort) {
                        ForEach(ClaudeEffort.allCases) { Text($0.title).tag($0) }
                    }
                    .onChange(of: effort) { _, value in SharedStore.effort = value }
                    Toggle("Günün notunu Claude yazsın", isOn: $claudeNote)
                        .onChange(of: claudeNote) { _, value in
                            SharedStore.claudeNoteEnabled = value
                            WidgetCenter.shared.reloadAllTimelines()
                        }
                } header: {
                    Text("Ayarlar")
                } footer: {
                    Text("Model: \(ClaudeClient.model). “Hızlı” Siri ve widget için önerilir; “Derin” daha yavaş ve daha pahalıdır. Günün notu günde bir kısa istek kullanır.")
                }

                Section("Dene") {
                    Button("Yağmuru kontrol et (canlı etkinlik)") {
                        Task {
                            busy = true
                            status = await RainActivityController.checkNow()
                            busy = false
                        }
                    }
                    .disabled(busy)
                    Button("Canlı etkinlikle örnek soru") {
                        Task {
                            busy = true
                            let r = await AnswerActivityController.run(
                                question: "Beyoğlu'nda bu akşam yürüyüş için 3 rota öner.", effort: effort)
                            status = r.isError ? r.answer : "Yanıt kilit ekranında ve widget'ta."
                            busy = false
                        }
                    }
                    .disabled(busy || !hasKey)
                    if !ActivityAuthorizationInfo().areActivitiesEnabled {
                        Text("Canlı Etkinlikler kapalı: Ayarlar → Fısıltı → Canlı Etkinlikler.")
                            .font(.footnote).foregroundStyle(.orange)
                    }
                }

                if let status {
                    Section { Text(status).font(.callout) }
                }

                Section("Nasıl kullanılır") {
                    Text("• Kilit ekranına uzun bas → Özelleştir → Kilit Ekranı → widget ekle → Fısıltı (hava + günün notu).")
                    Text("• Ana ekrana uzun bas → + → Fısıltı: küçük, orta, büyük widget. Düğmeye basınca Claude yanıtlar; widget'ı düzenleyerek düğme sorusunu değiştir.")
                    Text("• “Hey Siri, Fısıltı'ya sor” → sorunu söyle; yanıt ekranın üstünde kart olarak gelir.")
                    Text("• Arkaya Dokunma: Kestirmeler'de “Claude'a Sor” eylemiyle bir kestirme oluştur, sonra Ayarlar → Erişilebilirlik → Dokunma → Arkaya Dokunma → İki Kez Dokun → o kestirme.")
                    Text("• Yağmur uyarısı: Kestirmeler → Otomasyon → Günün Saati (ör. 08:00, 12:00, 17:00) → “Yağmuru Kontrol Et” → Hemen Çalıştır.")
                }
                .font(.footnote)
            }
            .navigationTitle("Fısıltı")
        }
    }

    private func save() {
        do {
            try KeychainStore.save(keyInput)
            keyInput = ""
            hasKey = true
            status = "Kaydedildi. Artık uygulamayı açmana gerek yok."
            SharedStore.dailyNote = nil
            WidgetCenter.shared.reloadAllTimelines()
            BackgroundRefresh.schedule()
        } catch {
            status = error.localizedDescription
        }
    }

    private func test() async {
        busy = true
        defer { busy = false }
        do {
            let client = try ClaudeClient.fromKeychain()
            let reply = try await client.ask("Tek kısa cümleyle merhaba de.", effort: .low, maxTokens: 2000)
            status = "Çalışıyor ✓ — \(reply)"
        } catch {
            status = error.localizedDescription
        }
    }
}
