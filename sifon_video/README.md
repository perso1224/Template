# SİFON NASIL ÇALIŞIR?

720x1280, 35 sn, 30 fps. Kesitli 3B piksel-art: düğme kolu iter, kol klapeyi kaldırır, tankın suyu çanağa boşalır, dolan boru sifon etkisiyle suyu çeker, şamandıra yeni suyu keser.
Atari (chiptune) müziği koddan sentezlenir (`../kilit_video/music.py`), 130 bpm ızgarasında; düğmeye basış ve hızlanmalar vuruşlara denk gelir.

- `beatmap.py` – vuruş ızgarası ve bölümler (`kicks.json`)
- `ctl.py` – zaman çizelgesi, geometri, su seviyeleri, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + ElevenLabs efektleri (`python3 audio.py out.wav`)
