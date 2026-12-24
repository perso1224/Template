# -*- coding: utf-8 -*-
"""Senaryoyu (../ucak_motoru_video/ctl.py) kare kare JSON'a döker: three.js sahnesi bunu oynatır."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ucak_motoru_video'))
import ctl  # noqa: E402
import render as R  # noqa: E402

SKY_CAM = (30.0, 14.0, -12.0, 42, -3, 2.3)


def cam_at(t, kind):
    if kind == 'desk':
        return (SKY_CAM[0], SKY_CAM[1], SKY_CAM[2], SKY_CAM[3] - 6 * ((t if t < 10 else t - ctl.DUR) / 4), SKY_CAM[4],
                SKY_CAM[5])
    if ctl.scene(t) == 'desk':
        t = ctl.T_IN1
    x, y, z, yaw, pitch, s = ctl.cam(t)
    k = max(0.0, min(1.0, (4.4 - s) / 1.1))        # perspektifte genel görünüm kadraja sığsın
    return (x - 5 * k, y, z, yaw, pitch, s * (1 - .09 * k))


def state(i):
    t = i / ctl.FPS
    s = ctl.scene(t)
    ki = int(R.np.searchsorted(R.KICKS, t + 1e-4) - 1)
    return dict(t=t, scene=s, sky=cam_at(t, 'desk') if s != 'mech' else None,
                mech=cam_at(t, 'mech') if s != 'desk' else None,
                cc=min(ctl.case_cut(t), 60), rc=min(ctl.rotor_cut(t), 60), lp=ctl.lp_ang(t), hp=ctl.hp_ang(t),
                clk=ctl.clock(t), fire=ctl.fire(t), thr=ctl.throttle(t), k=R.kick(t, .12), kd=t - R.KICKS[ki] if ki >= 0 else 9,
                ign=t - ctl.IGN, steps=[t - b for b, _ in ctl.STEPS],
                x=(t - ctl.T_IN0) if s == 'trans_in' else (t - ctl.T_OUT0) if s == 'trans_out' else 0)


if __name__ == '__main__':
    P = {k: getattr(ctl, k) for k in ('NOUT', 'NIN', 'COWL', 'RO', 'RI', 'HUB', 'LPC_R', 'LPC_S', 'HPC_R', 'HPC_S',
                                      'HPT_S', 'HPT_R', 'LPT_R', 'LPT_S', 'L_X0', 'L_X1', 'NOZ_R')}
    P['LO'] = [(ctl.L_X0, 14.6), (57, 15.6), (62, 15.4), (ctl.L_X1, 13.0)]
    P['LI'] = [(ctl.L_X0, 9.6), (57, 8.6), (62, 8.7), (ctl.L_X1, 9.4)]
    json.dump(dict(dur=ctl.DUR, geo=P, frames=[state(i) for i in range(int(round(ctl.DUR * ctl.FPS)))]),
              open(os.path.join(HERE, 'timeline.json'), 'w'))
