# ZIMBA NASIL ÇALIŞIR?

720x1280, 35 sn, 30 fps. Atari tarzı 8-bit chiptune phonk (ElevenLabs, `sfx/phonk_chip.mp3`) vuruş ızgarasına oturtuldu: her kick'te ızgara, halka, zoom ve renk kayması nabız atar; tüm zımba çakışları vuruşlara denk gelir.

- `beatmap.py` – müziğin kick ızgarasını bulur, 35 sn'ye döngüler (`kicks.json`, `sfx/phonk_35.npy`)
- `zbt.py` – zaman çizelgesi, mekanizma, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + efektler (`python3 audio.py out.wav`)
