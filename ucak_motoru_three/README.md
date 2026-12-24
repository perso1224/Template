# UÇAK MOTORU NASIL ÇALIŞIR? (three.js)

1080x1920, 51,7 sn, 30 fps. `../ucak_motoru_video` senaryosunun three.js ile yeniden çizilmiş hâli: PBR metal malzemeler, gölge, perspektif kamera, parlama, kalınlığı olan palalar, gölgelendiriciyle çizilen kesit yüzeyleri ve alev.

    npm install
    python3 timeline.py                       # senaryo -> timeline.json
    node grab.mjs parca.mp4 0 388             # kareleri başsız Chromium'da çizer (parçalar paralel çalışabilir)
    python3 ../ucak_motoru_video/audio.py ses.wav
    python3 compose.py sanat.mp4 ses.wav ucak_motoru_threejs.mp4

- `scene.js` – motor, uçak, gökyüzü, hava akışı, ışıklar (`window.draw(kare)`)
- `timeline.py` – kamera, dönüş, kesit ve gaz kolu değerleri
- `compose.py` – piksel yazı katmanı, etiketler, basınç/sıcaklık grafiği, ses
