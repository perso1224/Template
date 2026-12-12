# iPhone Deney Rehberi (Türkçe)

Bu rehber, kulaklıkla yapılacak her fiziksel deneyi adım adım anlatır. Her deneyden sonra ekran görüntüsünü
gönder; sonuçlar `protocol/PACKET_DATABASE.json` ve `protocol/observations/` içine işlenir.

**Genel kural:** Talimat açıkça "gönder" demedikçe nRF Connect'te hiçbir şeye **yazma** (yukarı ok ↑ simgesi).
Sadece dinliyoruz. Yazma gerektiren her adım önce sana HEX koduyla birlikte gösterilecek ve onayın istenecek.

## Deney 1 — Cihazı bulma (yapıldı; eksik: üretici verisinin tamamı)
1. nRF Connect → **Scanner** sekmesi.
2. Listede **QCY AilyBuds E20-APP** satırına dokun (Connect'e değil, satırın kendisine) → detaylar açılır.
3. **Manufacturer Data** satırının tamamını gösteren bir ekran görüntüsü al.
4. Not: Bu verinin sonunda kulaklığın Bluetooth adresi bulunur. Gönderirken son baytları karalayabilirsin;
   bize ilk 11 bayt yeterli (pil yüzdeleri orada).

## Deney 3 — Pasif dinleme (SIRADAKİ)
Amaç: QCY uygulaması kulaklıkla konuşurken, kulaklığın verdiği cevapları nRF Connect üzerinden görebiliyor muyuz?
1. QCY uygulamasını tamamen kapat (uygulama değiştiriciden yukarı kaydır).
2. nRF Connect → E20-APP → **Connect**.
3. Listede **A002** (veya "Unknown Service") servisine dokun.
4. **0002** karakteristiğinin yanındaki **üç aşağı ok** simgesine dokun. Simge dolu/vurgulu hâle gelirse
   kulaklığın gönderdiği verileri dinliyoruz demektir.
5. Ekran görüntüsü al (1. görüntü).
6. QCY uygulamasını aç, kulaklık sayfası yüklenene kadar bekle. **Hiçbir ayarı değiştirme.**
7. nRF Connect'e dön → üstteki/alttaki **Log** (kayıt) bölümünü aç; gelen değerleri gösteren ekran görüntüsü
   al (2. görüntü).
8. Şimdi QCY uygulamasında **yalnızca ANC'yi** kapat (veya açıksa kapat — hangisi olduğunu yaz). nRF Connect
   log'unun yeni ekran görüntüsünü al (3. görüntü).
9. Bana yaz: her adımın saati (yaklaşık), ANC'nin önceki ve sonraki durumu.
