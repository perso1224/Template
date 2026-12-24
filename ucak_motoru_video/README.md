# UÇAK MOTORU NASIL ÇALIŞIR?

1080x1920, 51,7 sn, 30 fps. Kesitli 3B turbofan: fan, alçak/yüksek basınç kompresörü (dönen + sabit palalar), yanma odası, türbinler, iç içe iki mil. Altta motor boyunca basınç ve sıcaklık grafiği (yaklaşık kalkış değerleri).
Atari (chiptune) müziği koddan sentezlenir (`../kilit_video/music.py`), 130 bpm; tutuşma ve devir artışları vuruşlara denk gelir.

- `r3n.py` – numba ile hızlı 3B çizici, pala ve dönel yüzey üreticileri (`pip install numba`)
- `beatmap.py` – vuruş ızgarası ve bölümler (`kicks.json`)
- `ctl.py` – zaman çizelgesi, geometri, hava tabloları, kamera, yazılar
- `render.py` – görüntü (`python3 render.py out.mp4 part a b` ile parçalı)
- `audio.py` – müzik + ElevenLabs efektleri (`python3 audio.py out.wav`)
