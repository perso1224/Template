# Kilit Nasıl Çalışır? (3B piksel-art kısa video)

720x1280 dikey, 35 sn, 30 fps. Görüntü ve sesler tamamen koddan üretilir.

- `r3d.py` – küçük 3B rasterleştirici (z-tamponu, bantlı gölgeleme, kesit düzlemi, kontur)
- `tl.py` – senaryo, kilit geometrisi, anahtar profilleri, kamera
- `render.py` – sahneler (kapı + kilit kesiti), HUD ve yazılar (360x640 çizilip 2x büyütülür)
- `audio.py` – sentez sesler

```bash
python3 render.py video.mp4 && python3 audio.py ses.wav
ffmpeg -i video.mp4 -i ses.wav -c:v copy -c:a aac -shortest kilit_nasil_calisir.mp4
```
