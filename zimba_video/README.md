# ZIMBA NASIL ÇALIŞIR?

720x1280, 35 sn, 30 fps. Atari (chiptune) müziği koddan sentezlenir (`../kilit_video/music.py`), 130 bpm ızgarasında: her kick'te ızgara, halka, zoom ve renk kayması nabız atar; tüm zımba çakışları vuruşlara denk gelir.

- `beatmap.py` – 130 bpm vuruş ızgarası ve bölümler (`kicks.json`)
- `zbt.py` – zaman çizelgesi, mekanizma, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + efektler (`python3 audio.py out.wav`)
