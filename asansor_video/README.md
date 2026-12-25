# Asansör Nasıl Çalışır?

1080x1920, 30 fps, 51,7 sn. Görüntü `../ucak_motoru_video/r3n.py` ile çizilir, müzik kodla üretilir, efektler ElevenLabs.

```
python3 beatmap.py                          # vuruş ızgarası -> kicks.json
python3 audio.py ses.wav
python3 render.py parca.mp4 part 0 1551     # veya: render.py kare.png 8.0 25.1
ffmpeg -i parca.mp4 -i ses.wav -c:v copy -c:a aac -shortest asansor_nasil_calisir.mp4
```
