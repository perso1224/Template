# Newton sarkacı

Gerçekçi 3B video, 1080x1920, 9,6 sn, kesintisiz döngü. Blender 4.5 (`pip install bpy==4.5.18`, Python 3.11) ve Cycles ile çizildi.

1. `for c in a b c; do python sahne.py $c "range(24)" 810 44 kare; done`
2. `python kurgu.py kare newton_sarkaci.mp4` (opencv-python-headless ve ffmpeg gerekir)

Ahşap dokusu (`mese.jpg`) ve sesler ElevenLabs ile üretildi. Ortam ışığı Blender ile gelen `interior.exr`.
