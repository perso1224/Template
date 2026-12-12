# Fısıltı: Kurulum Rehberi (Mac olmadan)

Bu rehber, Mac'in olmadan Fısıltı'yı kendi iPhone'una (iPhone 11, iOS 17 veya üstü) kurmanı sağlar.
Uygulama GitHub'ın macOS sunucularında derlenir, **Ad Hoc** olarak imzalanır ve sana bir `.ipa` dosyası verilir.

> **Önemli:** Claude API anahtarın bu depoya **hiçbir zaman** girmez. Anahtarı yalnızca iPhone'da,
> uygulamanın ayarlar ekranına bir kez yazarsın; iPhone'un Anahtar Zinciri'nde (Keychain) saklanır.

---

## 0. Gerekenler

| Ne | Neden |
|---|---|
| **Apple Developer Program** üyeliği (yıllık 99 $) | Ad Hoc imzalama için zorunlu. Ücretsiz Apple ID ile olmaz. |
| Windows veya Linux bilgisayar | Sertifika isteği (CSR) oluşturmak ve dosyaları base64'e çevirmek için. |
| **OpenSSL** | Windows'ta [Git for Windows](https://git-scm.com/download/win) ile gelen **Git Bash** içinde hazır. Linux'ta zaten var. |
| Claude API anahtarı | [console.anthropic.com](https://console.anthropic.com) → **API Keys** → **Create Key** |

Aşağıdaki örneklerde paket kimliği olarak `com.ADIN.fisilti` kullanılıyor. `ADIN` yerine sana özgü bir şey yaz
(ör. `com.berat.fisilti`), ve **her yerde aynısını** kullan.

---

## 1. iPhone'un UDID'sini bul

UDID, iPhone'una özel 25 (veya 40) karakterlik kimliktir. Ad Hoc uygulama yalnızca kayıtlı UDID'lere kurulabilir.

**Yol A: Windows + kablo (en güvenilir)**
1. Microsoft Store'dan **Apple Devices** uygulamasını (ya da eski Windows'ta **iTunes**) kur.
2. iPhone'u kabloyla bağla, telefonda **Bu Bilgisayara Güven**'e dokun.
3. Cihaz sayfasında **Seri Numarası** yazısına tıkla; tıkladıkça bilgi değişir ve **UDID** görünür.
4. Sağ tıkla → kopyala.

**Yol B: Sadece iPhone ile**
- Safari'de `https://udid.tech` (veya `get.udid.io`) adresini aç, yönergeleri izle.
  Siteler UDID'yi okumak için geçici bir profil yükletir; işin bitince **Ayarlar → Genel → VPN ve Cihaz Yönetimi**'nden profili sil.
  (Bu bir üçüncü taraf sitedir; Yol A daha gizlidir.)

---

## 2. iPhone'u Apple Developer hesabına kaydet

1. [developer.apple.com/account/resources/devices](https://developer.apple.com/account/resources/devices/list) → **Devices** → **+**
2. Platform: **iOS**, Device Name: `iPhone 11`, Device ID (UDID): 1. adımdaki değer → **Continue** → **Register**.

---

## 3. Dağıtım sertifikası (Apple Distribution) ve `.p12` dosyası

Git Bash'i (veya Linux terminalini) aç, boş bir klasörde çalış:

```bash
# 1) Özel anahtar ve sertifika isteği (CSR)
openssl genrsa -out fisilti.key 2048
openssl req -new -key fisilti.key -out fisilti.csr -subj "//CN=Fisilti Dagitim/C=TR"
```
> Git Bash'te `-subj` başındaki **çift eğik çizgi** (`//CN=…`) gereklidir. Linux'ta tek eğik çizgi kullan: `"/CN=Fisilti Dagitim/C=TR"`.

2. [Certificates](https://developer.apple.com/account/resources/certificates/list) → **+** → **Apple Distribution** → **Continue**
   → `fisilti.csr` dosyasını yükle → **Download**. İnen dosya: `distribution.cer`. Aynı klasöre koy.

3. `.p12` dosyasını oluştur (şifreyi kendin belirle, not et):
```bash
openssl x509 -inform DER -in distribution.cer -out distribution.pem
openssl pkcs12 -export -legacy -inkey fisilti.key -in distribution.pem \
  -name "Fisilti Distribution" -out fisilti.p12 -passout pass:BURAYA_GUCLU_BIR_SIFRE
```
> `-legacy` **önemli**: OpenSSL 3 olmadan oluşturulan .p12'yi macOS içe aktaramaz. Komut `-legacy` için hata verirse
> (OpenSSL 1.1), sadece o kelimeyi sil.

`fisilti.key` ve `fisilti.p12` dosyalarını güvenli bir yerde sakla; **depoya koyma** (`.gitignore` zaten engelliyor).

---

## 4. App Group ve App ID'ler

[Identifiers](https://developer.apple.com/account/resources/identifiers/list) sayfasında:

1. **App Group oluştur:** **+** → **App Groups** → Description: `Fisilti`, Identifier: `group.com.ADIN.fisilti` → Register.
2. **Uygulama App ID'si:** **+** → **App IDs** → **App** →
   - Description: `Fisilti`, Bundle ID (**Explicit**): `com.ADIN.fisilti`
   - Capabilities listesinde **App Groups**'u işaretle → **Continue** → **Register**.
   - Oluşan App ID'ye tıkla → App Groups yanında **Configure** → `group.com.ADIN.fisilti`'yi seç → **Save**.
3. **Widget App ID'si:** Aynısını tekrarla, Bundle ID: `com.ADIN.fisilti.widgets` (**sonu tam olarak `.widgets`**),
   App Groups → aynı grup.

> Siri, Kestirmeler ve Canlı Etkinlikler için ek bir yetenek (capability) açman **gerekmez**.

---

## 5. Ad Hoc provisioning profilleri (uygulama + widget eklentisi)

[Profiles](https://developer.apple.com/account/resources/profiles/list) → **+** → **Distribution** altında **Ad Hoc**:

| Profil | App ID | Sertifika | Cihaz | Profil adı (örnek) |
|---|---|---|---|---|
| Uygulama | `com.ADIN.fisilti` | 3. adımdaki Apple Distribution | iPhone 11 | `Fisilti AdHoc` |
| Widget eklentisi | `com.ADIN.fisilti.widgets` | aynı | iPhone 11 | `Fisilti Widgets AdHoc` |

İkisini de indir (`.mobileprovision`). Profil **App Groups ayarlandıktan sonra** oluşturulmalı; önce oluşturduysan
profili **Edit → Save** ile yenile ve yeniden indir.

---

## 6. Team ID

[developer.apple.com/account](https://developer.apple.com/account) → **Membership details** → **Team ID** (10 karakter, ör. `AB12CD34EF`).

---

## 7. Dosyaları base64 metne çevir

GitHub secret'ları metin olmalı. Her dosyayı tek satırlık base64'e çevir.

**Windows PowerShell** (her komut sonucu panoya kopyalar; hemen ilgili secret'a yapıştır):
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\fisilti\fisilti.p12")) | Set-Clipboard
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\fisilti\Fisilti_AdHoc.mobileprovision")) | Set-Clipboard
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\fisilti\Fisilti_Widgets_AdHoc.mobileprovision")) | Set-Clipboard
```

**Git Bash / Linux:**
```bash
base64 -w0 fisilti.p12 > p12.b64
base64 -w0 Fisilti_AdHoc.mobileprovision > app.b64
base64 -w0 Fisilti_Widgets_AdHoc.mobileprovision > widgets.b64
```
(`.b64` dosyalarını not defteriyle açıp içeriğini kopyala; iş bitince sil.)

---

## 8. GitHub'a secret'ları ekle

Depoda: **Settings → Secrets and variables → Actions → New repository secret**. Şu **5** secret'ı ekle
(isimler birebir aynı olmalı):

| Secret adı | Değer |
|---|---|
| `P12_BASE64` | `fisilti.p12` dosyasının base64 metni |
| `P12_PASSWORD` | 3. adımda `.p12` için verdiğin şifre |
| `PROFILE_APP_BASE64` | Uygulama profilinin (`com.ADIN.fisilti`) base64 metni |
| `PROFILE_WIDGETS_BASE64` | Widget profilinin (`com.ADIN.fisilti.widgets`) base64 metni |
| `TEAM_ID` | 6. adımdaki Team ID |

Paket kimliği ve App Group ayrıca girilmez: iş akışı bunları profillerden okur ve tutarlı olup olmadıklarını
kontrol eder (Team ID, `.widgets` eki, ortak App Group, kayıtlı cihaz). Bir şey uymazsa hata mesajı Türkçe olarak
neyin yanlış olduğunu söyler.

> **Claude API anahtarını buraya EKLEME.** Ona derleme sırasında ihtiyaç yok; anahtar sadece telefonda girilir.

---

## 9. `.ipa`'yı derle

1. Depoda **Actions** sekmesi → soldan **iOS build (ad hoc .ipa)** → **Run workflow** → dalı seç → **Run workflow**.
   (Kod `main` veya `claude/…` dallarına her gönderildiğinde de kendiliğinden çalışır.)
2. Yaklaşık 5–10 dakika sürer. Bitince çalıştırmanın sayfasının altında **Artifacts** bölümünde
   `Fisilti-<numara>-ipa` görünür; indir ve zip'i aç → `Fisilti.ipa`.

Secret'lar eksikse iş akışı yine çalışır ama sadece kodun derlendiğini kontrol eder ve `.ipa` üretmez
(özette "İmzalama secret'ları eksik" uyarısı çıkar).

---

## 10. `.ipa`'yı iPhone'a kur

Ad Hoc imzalı uygulama **yalnızca profillere eklenmiş iPhone'lara** kurulur. Mac'siz iki kolay yol:

**Yol A: Diawi (sadece tarayıcı)**
1. Bilgisayarda [diawi.com](https://www.diawi.com) → `Fisilti.ipa`'yı sürükle → **Send**.
2. Verilen bağlantıyı iPhone'da **Safari** ile aç → **Install** → ana ekranda uygulama yüklenir.
   (`.ipa` içinde API anahtarı yoktur; yine de bağlantıyı paylaşma.)

**Yol B: Windows + kablo**
- IPA yükleyebilen bir Windows aracıyla (ör. 3uTools → *Apps → Import & Install*) `.ipa`'yı kur.
  Aracın uygulamayı **yeniden imzalamadan** yüklediğinden emin ol.

> Uygulama Ad Hoc (dağıtım) imzalı olduğu için iPhone'da **Geliştirici Modu açman gerekmez**.
> "Uygulama doğrulanamadı / yüklenemedi" hatası alırsan neredeyse her zaman UDID profilde yoktur:
> 2. ve 5. adımları kontrol et, profilleri yeniden indirip secret'ları güncelle, tekrar derle.

---

## 11. İlk ve son açılış: API anahtarı

1. Fısıltı'yı **bir kez** aç → anahtarı yapıştır → **Kaydet** → **Test et** (`Çalışıyor ✓` görmelisin).
2. Canlı Etkinlik izni sorulursa **İzin Ver**. (Kapalıysa: Ayarlar → Fısıltı → Canlı Etkinlikler.)

Bundan sonra uygulamayı açman gerekmez.

---

## 12. Yüzeyleri ekle

**Kilit ekranı (hava + günün notu)**
Kilit ekranına uzun bas → **Özelleştir** → **Kilit Ekranı** → saatin altındaki widget alanı → **Fısıltı**:
yuvarlak (sıcaklık), dikdörtgen (hava + not) ya da saatin üstündeki satır (satır içi).

**Ana ekran (küçük / orta / büyük)**
Ana ekrana uzun bas → sol üstte **+** → **Fısıltı** → boyutu seç.
- **Sor** düğmesi widget'ın sorusunu Claude'a sorar. Yanıt kilit ekranında canlı akar, bitince widget'ta görünür.
- Soruyu değiştirmek için widget'a uzun bas → **Widget'ı Düzenle** → *Düğme sorusu*.
- Büyük widget'ta ayrıca "Akşam ne yapsam?" ve **yağmur kontrolü** düğmeleri var.

**Siri**
"Hey Siri, **Fısıltı'ya sor**" → Siri "Ne sormak istersin?" der → soruyu söyle → yanıt, o an hangi ekrandaysan
üstünde kart olarak çıkar. Uzun yanıt için: "Hey Siri, **Fısıltı canlı sor**".

**Arkaya Dokunma (Back Tap)**
1. **Kestirmeler** uygulaması → **+** → **Eylem Ekle** → "Fısıltı" ara → **Claude'a Sor**.
   *Soru* alanını boş bırak (her seferinde sorar) ya da önce **Metni Dikte Et** eylemini ekleyip onu *Soru*'ya bağla (sesle sorarsın).
   Kestirmeye bir ad ver: "Claude'a Sor".
2. **Ayarlar → Erişilebilirlik → Dokunma → Arkaya Dokunma → İki Kez Dokun** → listeden "Claude'a Sor".
3. Telefonun arkasına iki kez vur → soru kutusu açılır → yanıt mevcut ekranın üstünde kart olarak gelir.

**Yağmur uyarısı (Canlı Etkinlik)**
iOS, uygulama arka plandayken Canlı Etkinlik *başlatmaya* izin vermez; bu yüzden kontrolü bir otomasyon tetikler:
1. **Kestirmeler → Otomasyon → +** → **Günün Saati** → ör. 08:00 → **Hemen Çalıştır**.
2. Eylem: **Yağmuru Kontrol Et** (Fısıltı).
3. İstediğin saatler için tekrarla (ör. 08:00, 12:00, 16:00, 19:00).
Önümüzdeki 2 saatte Beyoğlu'na yağmur bekleniyorsa kilit ekranında geri sayımlı bir etkinlik açılır; yağmur
başlayınca bildirim bandı çıkar, yağmur bitince kendiliğinden kapanır. Sonraki güncellemeleri arka plan yenilemesi yapar.

---

## Bakım

- **Profil süresi:** Ad Hoc profiller ve dağıtım sertifikası 1 yıl geçerlidir. Süre dolunca 3–5. adımları yenile,
  secret'ları güncelle, iş akışını tekrar çalıştır ve yeniden kur.
- **Yeni cihaz eklemek:** 1–2. adım → iki profili de **Edit** ile yeni cihazı seçerek yenile → secret'ları güncelle → derle.
- **Güncelleme kurmak:** Yeni `.ipa`'yı aynı yolla kurman yeterli; API anahtarı ve ayarlar korunur.

## Güvenlik notları

- API anahtarı depoda, iş akışında ya da `.ipa`'da **yok**; sadece iPhone'un Anahtar Zinciri'nde.
  Uygulama ve widget'lar ona App Group erişim grubu üzerinden ulaşır; sadece `api.anthropic.com`'a gönderilir.
- Bu depo **herkese açık**. Herkese açık depolarda iş akışı çıktıları (artifact) GitHub hesabı olan herkes
  tarafından indirilebilir. `.ipa` gizli bilgi içermez ve yalnızca senin cihazına kurulabilir, ama istersen
  depoyu **Settings → General → Danger Zone → Change visibility** ile gizli yapabilirsin
  (gizli depolarda macOS dakikaları ücretsiz kotadan 10 kat hızlı düşer).
- Secret'lar GitHub tarafından şifreli tutulur ve kayıtlarda maskelenir; iş akışı her çalıştırmanın sonunda
  geçici anahtar zincirini ve profilleri siler.

## Maliyet

Model: **Claude Opus 5.5** (girdi 4 $ / çıktı 20 $, milyon token başına). Günün notu günde bir kısa istektir.
Uygulamadaki **Yanıt derinliği** ayarı: *Hızlı* (önerilen, Siri ve widget için), *Dengeli*, *Derin* (daha yavaş, daha pahalı).
