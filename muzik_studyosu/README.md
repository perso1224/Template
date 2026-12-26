# Müzik stüdyosu

Ekransız çalışan, içine VST eklentisi yüklenen stüdyo ve sesi "dinleyen" araç.

- `sh kur.sh`: her şeyi kurar
- `studyo.py`: synth (amsynth, 3276 hazır ses), GM enstrümanları, atari sesleri, 808, davul, VST3 efektleri, otomatik ses dengesi ve master
- `xvfb-run -a v/bin/python karanlik_beat.py`: parçayı üretir. `deneme.py` atari tarzı kısa örnek
- `cehre.py` + `cehre_plan.py`: "Çehre", baştan sona yazılmış 2:12 karanlık trap beati (Sol frig, 105 BPM); `araclar.py`: süzgeç taraması, ters, kekeleme, teyp durması gibi ses araçları
- `kulak_v/bin/python kulak.py dosya.mp4 [--nota]`: ne duyulduğunu, tempoyu, tonu, dengeyi ve kusurları yazar. Tempo iki katı ya da yarısı, ton da akrabası çıkabilir

Kulak, Google YAMNet ve Spotify Basic Pitch modellerini kullanır (ikisi de Apache 2.0). ZamEQ2 eklentisi bozuk ses veriyor, kullanma.

## Ses paketi (`sesler/`, `ornek.py`)
`cehre2.py` bu gerçek kayıtlarla çalar. `ornek.cal(p, 'cello', notalar)` ve `ornek.vur(p, 'clap2', vuruşlar)`.

- Piyano: Salamander Grand Piano, Alexander Holm (CC BY 3.0)
- Çello, kontrbas, korno, trombon, arp: tonejs-instruments (CC BY 3.0)
- TR-808 ve TR-909: fluid-music / open-drums; zil, plak ve kick: Sonic Pi örnekleri
- Koro, çan, bakır, trap alkışı, darbe, yükseliş: ElevenLabs ile bu proje için üretildi

## Taç (`tac.py`, `davul2.py`)
`ornekler/` içindeki iki özgün parçayı (ElevenLabs Music ile bu proje için bestelendi) kesip çeviren karanlık trap beati: 132 BPM, Fa# minör, dönüşte Si minör. `davul2.py` davulları ve kayan 808'i kurar.
