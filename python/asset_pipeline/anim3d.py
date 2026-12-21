#!/usr/bin/env python3
"""anim3d.py - build one character's 3D-yaw animation from its five generated views.

    python anim3d.py <char> <views_dir> <seed> <out_prefix>
"""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle3d as b3                        # noqa: E402
import battle_weapons as bw                  # noqa: E402
import battle_styles3d as s3                 # noqa: E402
import puppet3d as p3                        # noqa: E402
import puppet_build as pb                    # noqa: E402


def build(ch, views_dir, seed, prefix):
    look = bw.LOOKS[ch]
    base_poses = {v: b3.view_pose(bw.BASES[ch], v) for v in b3.VIEWS}
    rgbas = {v: np.load(Path(views_dir) / f"{ch}_{v}_{seed}_128.npy") for v in b3.VIEWS}
    pup = p3.Puppet3D(look, base_poses, rgbas)
    poses, ms = s3.sequence(ch)
    poses = poses + [poses[0]]
    ms = ms + [ms[0] + 40]
    frames = [pup.cell(p) for p in poses]
    s3.effects(ch, pup, poses, frames, bw.TIP[ch])
    pb.save(frames, prefix, ms)
    return frames, pup


if __name__ == "__main__":
    ch, vd, seed, prefix = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    frames, pup = build(ch, vd, seed, prefix)
    print(ch, len(frames), "frames, palette", len(pup.palette), "isolated pixels", pb.checks(frames))
