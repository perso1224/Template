#!/bin/sh
# Eklentileri ve ses motorunu kurar (Ubuntu 24.04, root). Ortam: $1 (varsayılan ./v)
set -e
apt-get update -qq
apt-get install -y -qq --no-install-recommends dpf-plugins-vst3 dragonfly-reverb-vst3 zam-plugins amsynth zynaddsubfx-vst fluidsynth fluid-soundfont-gm xvfb xauth ffmpeg
python3.12 -m venv "${1:-v}" 2>/dev/null || uv venv -p python3.12 "${1:-v}"
if [ -x "${1:-v}/bin/pip" ]; then "${1:-v}/bin/pip" install -q dawdreamer==0.9.0 numpy scipy; else uv pip install -q -p "${1:-v}/bin/python" dawdreamer==0.9.0 numpy scipy; fi
# kulak.py ayrı ortam ister (Python 3.11): kulak_v
uv venv -q -p python3.11 kulak_v; uv pip install -q -p kulak_v/bin/python ai-edge-litert onnxruntime librosa scipy 'setuptools<80' mir_eval pretty_midi resampy; uv pip install -q --no-deps -p kulak_v/bin/python basic-pitch
