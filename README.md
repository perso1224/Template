# Fısıltı

Açman gerekmeyen bir iPhone uygulaması (SwiftUI, iOS 17+, iPhone 11'de çalışır). Claude, telefonu kullanırken
etrafta belirir:

| Yüzey | Ne gösterir |
|---|---|
| **Kilit ekranı widget'ları** (yuvarlak, dikdörtgen, satır içi) | Beyoğlu'nun bugünkü havası + Claude'un günün notu |
| **Ana ekran widget'ları** (küçük, orta, büyük) | Claude'un son yanıtı, hava durumu, soru soran etkileşimli düğme (App Intents) |
| **Canlı Etkinlik** (kilit ekranı + bildirim bandı; iPhone 11'de Dynamic Island yok) | Yaklaşan yağmur, ya da akarak gelen uzun bir Claude yanıtı |
| **Siri / Kestirmeler / Arkaya Dokunma** | Uygulamayı açmadan soru; yanıt mevcut ekranın üstünde kart (snippet) olarak |

Uygulama yalnızca bir kez, kendi Claude API anahtarını girmek için açılır. Anahtar iPhone'un Anahtar Zinciri'nde,
App Group erişim grubunda saklanır ve widget eklentisiyle buradan paylaşılır. **Depoda anahtar yoktur.**

**Kurulum (Mac gerekmez): [KURULUM.md](KURULUM.md)**

## Yapı

```
project.yml                 XcodeGen tanımı (.xcodeproj CI'da üretilir)
App/                        Uygulama: ayarlar ekranı, Siri intent'leri + snippet, App Shortcuts,
                            Canlı Etkinlik yöneticileri, arka plan yenileme
Widgets/                    Widget eklentisi: kilit ekranı, ana ekran, iki Canlı Etkinlik görünümü
Shared/                     İkisinde de derlenir: Claude istemcisi, Keychain, App Group deposu,
                            hava durumu (Open-Meteo), günün notu, ActivityAttributes, widget düğmesi intent'leri
.github/workflows/ios.yml   macOS runner: derleme kontrolü ya da Ad Hoc imzalı .ipa
```

## Teknik notlar

- **Claude API:** Swift için resmi SDK olmadığından Messages API doğrudan HTTP ile, her zaman **akış (SSE)** olarak çağrılır
  (`Shared/ClaudeClient.swift`). Model `claude-opus-5-5`; düşünme her zaman uyarlamalı, derinlik `output_config.effort`
  ile ayarlanır (uygulamada *Hızlı / Dengeli / Derin*). Güvenlik sınıflandırıcısı reddederse API'nin sunucu tarafı yedek
  modeli (`fallbacks: "default"`) aynı çağrıda devreye girer.
- **Hava durumu:** [Open-Meteo](https://open-meteo.com) (anahtarsız). Yağmur tespiti, 15 dakikalık yağış tahmininde önümüzdeki
  2 saat içinde ≥ 0,1 mm olan ilk dilim.
- **Canlı Etkinlik başlatma:** iOS, arka plandaki bir uygulamanın Canlı Etkinlik *başlatmasına* izin vermez. Bu yüzden başlatma
  `LiveActivityIntent`'lerle yapılır (widget düğmesi, Siri, Kestirmeler otomasyonu): sistem bunları uygulamanın işleminde,
  arka planda çalıştırır. Arka plan yenilemesi var olan etkinliği yalnızca günceller/bitirir.
- **Uzun yanıtlar:** ActivityKit verisi 4 KB ile sınırlı olduğundan Canlı Etkinlik yanıtın son ~600 karakterini gösterir,
  saniyede en fazla bir kez güncellenir; tam yanıt widget'a ve "Son Yanıt" kestirmesine kaydedilir.
