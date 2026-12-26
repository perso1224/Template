#!/bin/bash
# Fotoğraf stüdyosunu temiz bir bulut makineye kurar (modeller depoya konmaz, buradan iner)
set -e; cd "$(dirname "$0")"; D=$(pwd); T=$(mktemp -d); mkdir -p modeller araclar
apt-get install -y -q libgles2 libegl1 libjpeg-dev cmake ninja-build g++ nasm libimage-exiftool-perl >/dev/null
python3.11 -m venv v; v/bin/pip install -q opencv-contrib-python-headless pillow pillow-heif rawpy scipy mediapipe==1.5.0 onnxruntime ncnn==1.0.20261020 ai-edge-litert
G=https://storage.googleapis.com/mediapipe-models
for u in image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite interactive_segmenter/magic_touch/float32/1/magic_touch.tflite face_landmarker/face_landmarker/float16/1/face_landmarker.task; do curl -sf -o modeller/$(basename $u) $G/$u; done
cd $T; for p in @imgly/background-removal-node@1.4.5 @fytbob/ai-models@1.0.0; do mkdir x; (cd x; npm pack $p --silent >/dev/null; tar xzf *.tgz); mv x/package $(echo $p | tr -dc a-z); rm -r x; done
mv fytbobaimodels/models/lama_inpaint.onnx $D/modeller/lama.onnx
python3 -I - imglybackgroundremovalnode/dist/ $D/modeller/isnet.onnx <<'P'
import json,sys
d,o=sys.argv[1:];r=json.load(open(d+'resources.json'))['/models/medium'];o=open(o,'wb')
for c in r['chunks']:o.write(open(d+c['hash'],'rb').read())
assert o.tell()==r['size']
P
GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/upscayl/upscayl u; cp u/resources/models/{high-fidelity,upscayl-standard,upscayl-lite}-4x.* $D/modeller/
git clone -q --depth 1 https://github.com/google/libultrahdr h; cmake -S h -B b -G Ninja -DUHDR_BUILD_EXAMPLES=1 -DUHDR_BUILD_DEPS=0 -DCMAKE_BUILD_TYPE=Release >/dev/null; ninja -C b ultrahdr_app >/dev/null; cp b/ultrahdr_app $D/araclar/
rm -rf "$T"; echo hazır
