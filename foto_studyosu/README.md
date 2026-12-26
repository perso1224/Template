# Fotoğraf stüdyosu
Bulut makinede kodla kullanılan, katman + maske mantığında fotoğraf düzeltme motoru (`fotostudyo.py`). Kurulum: `bash kur.sh`. Örnek: `v/bin/python ornek_portre.py foto.jpg cikti/foto 7680`

| İş | Komut |
|---|---|
| Otomatik düzelt | `f.oto()` |
| Işık, renk | `pozlama, isi, beyaz, ton, kontrast, egri, doygunluk, renk, tonla, kenar, gren, parilti` |
| Netlik | `netlik, doku, keskin, pus, gurultu, bulanik` |
| Yüz | `f.leke(), f.yumusat(), f.goz()` |
| Portre ışığı | `kaldir` (dolgu ışığı), `dodge_burn`, `ten_esit`, `film`, `gunes`, `f.goz_canlandir()` |
| Mercek | `f.mercek_bulanik(güç, f.derinlik([(x,y,uzaklık),...]))` |
| Silme | `f.sil(maske)`; kablo, tel, çatlak için `f.tel([(x,y),...])` |
| Maske | `f.maske('konu','arka','sac','ten','yuzten','kiyafet','gokyuzu','goz','dudak','dis','nokta','parlak','daire','gecis')` |
| Arka plan | `f.arka_bulanik(), f.arka_degis(dosya ya da renk)` |
| Kadraj | `f.geometri(aci, kirp)` |
| Birkaç pozdan gerçek HDR | `birlestir(dosyalar, süreler)` |
| Çıktı | `f.kaydet('ad', uzun=7680)`: JPG, 16 bit TIFF, Ultra HDR JPG |

Tek fotoğraftan üretilen HDR, parlak yerleri tahminle genişletir; 8K büyütmede ayrıntının bir kısmını model tahmin eder.

Çalışma uzayı doğrusal Display P3: TIFF ve HDR P3, normal JPG sRGB çıkar. Büyütme modeli yalnızca net yerlerde ayrıntı ekler; bulanık yerde ve ciltte kısılır.

Kaynaklar: ISNet (IMG.LY paketi, AGPL), LaMa, MediaPipe, Upscayl modelleri (AGPL), libultrahdr. Ticari kullanım öncesi lisanslarına bak.
