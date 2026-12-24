# Fermuar nasıl çalışır? — 3B piksel-art video

`fermuar_nasil_calisir.mp4` (720x1280, 35 sn): dişler (kırlangıç kuyruğu kafa/boyun), sürgünün Y kanalı,
kama ile açma, yandan çekme testi, hızlanan git-gel. Sesler: ElevenLabs efektleri (`sfx/`) + her diş
kilitlenmesine senkron atari müziği.

```
python3 audio.py ses.wav
python3 render.py goruntu.mp4      # ya da parça: render.py p0.mp4 part 0 263
ffmpeg -i goruntu.mp4 -i ses.wav -c:v copy -c:a aac -b:a 192k -shortest fermuar_nasil_calisir.mp4
```
