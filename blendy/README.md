# Blendy

Tek dosyalık 3B modelleme ve video kurgu programı. `index.html` tarayıcıda açılır, internet gerekmez.

- `src/main.js`: 3B editör, `src/mesh.js`: şekiller ve modifier'lar (kenar yuvarlama dahil)
- `src/look.js`: ışık ortamları ve dokular, `src/cine.js`: hızlı ve gerçekçi render
- `src/studio.js`: kurgu bölümü, `src/grade.js`: renk ve yeşil perde, `src/encode.js`: MP4 çıktısı, `src/db.js`: tarayıcı deposu
- Derleme: `sh build.sh`

Gerçekçi render `three-gpu-pathtracer` 0.0.23 kullanır. Daha yeni sürümler yalnızca WebGPU ile çalışır, yükseltme.
