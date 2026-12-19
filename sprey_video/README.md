# SPREY ŞİŞESİ NASIL ÇALIŞIR?

720x1280, 35 sn, 30 fps. Kesitli 3B piksel-art: tetik pistonu iter, iki bilyeli tek yönlü vana sıvıyı yönlendirir, memedeki girdap sıvıyı zerrelere böler.
Atari (chiptune) müziği koddan sentezlenir (`../kilit_video/music.py`), 130 bpm ızgarasında; her sıkış bir vuruşa denk gelir, her kick'te ızgara, halka, zoom ve renk kayması nabız atar.

- `beatmap.py` – vuruş ızgarası ve bölümler (`kicks.json`)
- `stl.py` – zaman çizelgesi, geometri, pompa döngüleri, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + ElevenLabs efektleri (`python3 audio.py out.wav`)
