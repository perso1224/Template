# Saat Nasıl Çalışır? (3B piksel-art kısa video)

720x1280 dikey, 35 sn, 30 fps. Görüntü, ses efektleri ve atari müziği tamamen koddan üretilir.
3B motor (`r3d.py`) ve müzik çalgıları (`music.py`) `kilit_video/` klasöründen, yazı yardımcıları `motor_video/` klasöründen kullanılır.

- `stl.py` – senaryo, dişli oranları (96/64/60 diş, 8'lik pinyonlar, 30 dişli kaçış çarkı), zaman
- `render.py` – oda + mekanizma sahneleri, HUD, yazılar
- `audio.py` – tik-tak, kurma, boşalma, saat çalışı ve sahnelere göre bestelenmiş müzik

```bash
python3 render.py video.mp4 && python3 audio.py ses.wav
ffmpeg -i video.mp4 -i ses.wav -c:v copy -c:a aac -shortest saat_nasil_calisir.mp4
```
