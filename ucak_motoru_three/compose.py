# -*- coding: utf-8 -*-
"""three.js görüntüsünün üstüne yazı katmanını (piksel HUD, etiketler, grafik) ve sesi ekler.
python3 compose.py sanat.mp4 ses.wav cikti.mp4   |   python3 compose.py --png kare_klasoru i..."""
import math
import subprocess
import sys

import numpy as np
from PIL import Image

import timeline as TLN
from timeline import R, ctl

FOV = 26.0


class PCam:
    """scene.js setCam ile aynı perspektif kamera; proj 540x960 uzayında döner"""

    def __init__(self, c, k):
        x, y, z, yaw, pitch, s = c
        s *= 1 + .03 * k
        self.f = 480 / math.tan(math.radians(FOV / 2))
        self.D = 640 / s / (2 * math.tan(math.radians(FOV / 2)))
        self.R = R.r3d.rot_x(math.radians(pitch)) @ R.r3d.rot_y(math.radians(yaw))
        self.t = np.array([x, y, z], float)

    def proj(self, P):
        v = (np.asarray(P, float) - self.t) @ self.R.T
        w = self.f / (self.D - v[..., 2])
        return 270 + v[..., 0] * w, 470 - v[..., 1] * w, v[..., 2]


def layer(i):
    t = i / ctl.FPS
    st = 'desk' if ctl.scene(t) == 'desk' else 'mech'
    return R.text_layer(t, PCam(TLN.cam_at(t, st), R.kick(t, .12)))


def main():
    if sys.argv[1] == '--png':
        for i in sys.argv[3:]:
            f = '%s/k_%s.jpg' % (sys.argv[2], i)
            im = Image.open(f).convert('RGBA')
            im.alpha_composite(layer(int(i)).resize((1080, 1920), Image.NEAREST))
            im.convert('RGB').save(f, quality=92)
        return
    art, wav, out = sys.argv[1:4]
    n = int(round(ctl.DUR * ctl.FPS))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-i', art, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '360x640',
                          '-r', '30', '-i', '-', '-i', wav, '-filter_complex',
                          '[1:v]scale=1080:1920:flags=neighbor[t];[0:v][t]overlay=format=auto,format=yuv420p[v]',
                          '-map', '[v]', '-map', '2:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '12M',
                          '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-frames:v', str(n), out],
                         stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(layer(i).tobytes())
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    main()
