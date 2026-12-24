# Bisiklet nasıl çalışır? — 3B piksel-art video

`bisiklet_nasil_calisir.mp4` (720x1280, 35 sn, 30 fps): pedal → krank → aynakol → zincir →
arka dişliler (vites) → serbest teker mandalları. Canlı renkler + küçük efektler (ışıma, parıltı,
şok halkası, hız çizgileri, toz, ışık izi).

- `btl.py` — senaryo, aktarma geometrisi, açılar (görüntü ve ses ortak kullanır)
- `render.py` — 3B sahne (`../kilit_video/r3d.py` rasterleştiricisi), arka planlar, yazılar
- `fx.py` — görüntü efektleri
- `audio.py` — ses: `sfx/` (ElevenLabs ses efektleri) + pedal vuruşlarına kilitli atari müziği
  (`../kilit_video/music.py`)

```
python3 audio.py ses.wav
python3 render.py goruntu.mp4          # ya da parça parça: render.py p0.mp4 part 0 263
ffmpeg -i goruntu.mp4 -i ses.wav -c:v copy -c:a aac -b:a 192k -shortest bisiklet_nasil_calisir.mp4
```
