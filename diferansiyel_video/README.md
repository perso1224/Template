# Diferansiyel Nasıl Çalışır?

1080x1920, 30 fps, 51,7 sn. Sahneyi Blendy (`claude/zealous-meitner-azqjmj` dalı, `blendy/`) çizer; piksel tarzı, yazı, efekt ve müzik Python ile eklenir.

`blendy_sahneleri/*.json` dosyaları Blendy'de **Aç** ile açılır, Boşluk ile oynar.

```
python3 beatmap.py && python3 ctl.py          # kicks.json, timeline.json
node grab.mjs BLENDY_KLASORU kareler 0 1551   # BLENDY_KLASORU içinde önce: npm install
ART=kareler python3 render.py goruntu.mp4 part 0 1551
python3 audio.py ses.wav
ffmpeg -i goruntu.mp4 -i ses.wav -c:v copy -c:a aac -shortest diferansiyel_nasil_calisir.mp4
```
