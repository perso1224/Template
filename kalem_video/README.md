# TÜKENMEZ KALEM NASIL ÇALIŞIR?

720x1280, 35 sn, 30 fps. Kesitli 3B piksel-art: uçtaki 0.7 mm bilye, mürekkep kanalı, bilyenin dönüp mürekkebi kağıda sürmesi, arkadan giren hava.
Atari (chiptune) müziği koddan sentezlenir (`../kilit_video/music.py`), 130 bpm ızgarasında; her kick'te ızgara, halka, zoom ve renk kayması nabız atar, yazma hızı da vuruşlarda ileri atılır.

- `beatmap.py` – vuruş ızgarası ve bölümler (`kicks.json`)
- `ktl.py` – zaman çizelgesi, geometri, yazma hızı, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + ElevenLabs efektleri (`python3 audio.py out.wav`)
