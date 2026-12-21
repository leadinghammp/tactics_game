"""
One sun per map. Everything that depends on where the light is reads it from here: which side of a mountain, hill or cliff is
lit, which way tree and house art is flipped, the direction and length of every cast shadow, and the colour of the light.

A map's time of day is TIMES[map id], default "day".
"""
from __future__ import annotations

import numpy as np

T = 32
# shadow: screen pixels a shadow travels per pixel of height (x east, y south). shade: what a shadow multiplies the ground by.
# light: what the finished map is multiplied by.
PRESETS = {
    "dawn":  dict(shadow=(-1.30, .42), shade=(.66, .64, .76), light=(1.05, .94, .92)),
    "day":   dict(shadow=(.55, .42),   shade=(.60, .63, .73), light=(1.00, 1.00, 1.00)),
    "dusk":  dict(shadow=(1.40, .42),  shade=(.60, .55, .68), light=(1.08, .87, .70)),
    "night": dict(shadow=(.62, .46),   shade=(.72, .74, .84), light=(.50, .57, .80)),
}
TIMES = {
    "a1_mill": "night",            # the brief says so
    "a1_beacon": "dusk",           # a beacon is lit to be seen
    "a3_refuge": "dusk",           # camp fires going
    "a3_spine_burning": "dusk",    # the raid waits for its fires to take
    "a2_wreckers": "dawn",         # the morning after the ship grounded
}

# height in pixels of whatever stands on a tile, and the part of the tile it stands on (left, top, right, bottom)
FULL = (0, 0, 32, 32)
CASTERS = {
    "#": (28, FULL), "+": (28, FULL), "G": (28, FULL), "W": (38, FULL),
    "H": (26, (5, 12, 27, 30)), "F": (38, (3, 6, 29, 30)), "I": (36, (10, 16, 22, 30)),
    "T": (28, (8, 16, 24, 29)), "o": (20, (7, 14, 25, 29)), "c": (10, (7, 16, 25, 29)), "t": (9, (7, 18, 25, 29)),
}


def time_of(map_id: str) -> str:
    return TIMES.get(map_id, "day")


def preset(map_id: str) -> dict:
    p = dict(PRESETS[time_of(map_id)])
    sx, sy = p["shadow"]
    n = float(np.hypot(sx, sy))
    p["unit"], p["reach"] = (sx / n, sy / n), n          # unit vector away from the sun; shadow length per unit height
    p["side"] = -1.0 if sx > 0 else 1.0                  # the side the light comes from: -1 west, +1 east
    return p


def shift(a: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """a moved dy rows down and dx columns right, zero filled."""
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


ROUND = set("Ttoc")                  # a crown or a stack throws a rounded shadow, not a box


def shadows(img: np.ndarray, m, p: dict, indoor: set, rock=None) -> None:
    """Cast the shadows of everything standing on the map onto the ground, in place. Call before the objects are drawn."""
    H, W = m.h * T, m.w * T
    height = np.zeros((H, W), np.float32)
    standing = np.zeros((H, W), bool)
    for y, row in enumerate(m.terrain):
        for x, ch in enumerate(row):
            if ch in CASTERS:
                tall, (l, t, r, b) = CASTERS[ch]
                if ch in ROUND:
                    yy, xx = np.mgrid[t:b, l:r] + .5
                    oval = ((xx - (l + r) / 2) / ((r - l) / 2)) ** 2 + ((yy - (t + b) / 2) / ((b - t) / 2)) ** 2 <= 1
                    np.maximum(height[y * T + t:y * T + b, x * T + l:x * T + r], oval * tall,
                               out=height[y * T + t:y * T + b, x * T + l:x * T + r])
                else:
                    height[y * T + t:y * T + b, x * T + l:x * T + r] = tall
                if ch in "#+G":
                    standing[y * T:(y + 1) * T, x * T:(x + 1) * T] = True
    if rock is not None:                              # cliffs cast from their own outline
        height[rock] = 24
        standing |= rock
    if not height.any():
        return
    ux, uy = p["unit"]
    drop = 1 / p["reach"]
    shade = np.zeros((H, W), bool)
    for k in range(1, int(height.max() * p["reach"]) + 1):
        shade |= shift(height, int(round(k * uy)), int(round(k * ux))) > k * drop
    shade &= ~standing
    for x, y in indoor:                                  # under a roof the sun only leaves a line along the wall
        cell = shade[y * T:(y + 1) * T, x * T:(x + 1) * T]
        cell[8:, :] = False
    img[shade] = (img[shade] * np.asarray(p["shade"], np.float32)).astype(np.uint8)


def grade(img: np.ndarray, p: dict) -> None:
    if p["light"] != (1.0, 1.0, 1.0):
        img[:] = np.clip(img * np.asarray(p["light"], np.float32), 0, 255).astype(np.uint8)
