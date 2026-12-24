# Araba Motoru Nasıl Çalışır? (piksel-art kısa video)

720x1280 dikey, 35 sn, 30 fps. Görüntü ve seslerin hepsi koddan üretilir (telifsiz).

- `timeline.py` – senaryo: krank açısı, kamera, HUD, başlıklar, etiketler
- `render.py` – piksel-art çizim (180x320 çizilip 4 kat büyütülür)
- `audio.py` – sentez sesler (marş, supap, emme, sıkıştırma, buji, patlama, egzoz, bas ritmi)
- Font: Press Start 2P (SIL Open Font License)

```bash
pip install numpy pillow scipy
python3 render.py video.mp4
python3 audio.py ses.wav
ffmpeg -i video.mp4 -i ses.wav -c:v copy -c:a aac -shortest araba_motoru_nasil_calisir.mp4
```
