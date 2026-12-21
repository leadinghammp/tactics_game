"""Loads map.kiln from kiln_v2. Run with a Python that has numpy, Pillow and llvmlite."""
import sys
from pathlib import Path

import numpy as np

import common as cm

sys.path.insert(0, str(Path.home() / "projects" / "kiln_v2"))
import kiln  # noqa: E402

MOD = kiln.load(str(cm.HERE / "map.kiln"))
PAL = cm.palette_rgb()


def u8(a):
    return (np.asarray(a) * 255 + 0.5).astype(np.uint8)


def compose(layers, edge, ink):
    rgba = MOD.compose(np.ascontiguousarray(layers, np.float32), np.asarray(edge, np.float32), PAL, float(ink))
    return u8(rgba)


def lock(frames):
    return u8(MOD.lock(np.ascontiguousarray(frames, np.float32) / 255, PAL))
