#!/usr/bin/env python3
"""pngio.py - the one way this project saves images: PNG.

A magenta key background (#FF00FF) becomes real transparency (alpha 0). The hidden pixels keep the key colour, so code that
still colour-keys an RGB copy of the image keeps working.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

KEY = (255, 0, 255)


def keyed(img):
    """The image as it will be stored: RGB or RGBA; exact key pixels and invisible pixels are (KEY, alpha 0)."""
    if isinstance(img, np.ndarray):
        img = Image.fromarray(img)
    if img.mode == "P" and "transparency" in img.info:
        img = img.convert("RGBA")
    if img.mode in ("LA", "PA"):
        img = img.convert("RGBA")
    if img.mode not in ("RGB", "RGBA"):
        return img
    a = np.array(img.convert("RGBA"))
    hidden = (a[..., 3] == 0) | ((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255))
    if not hidden.any():
        return img
    a[hidden] = KEY + (0,)
    return Image.fromarray(a, "RGBA")


def save_png(img, path, *_unused, **__unused):
    """Save `img` (PIL image or array) as PNG; the suffix is forced to .png. Returns the path written."""
    path = Path(path).with_suffix(".png")
    keyed(img).save(path, "PNG", optimize=False, compress_level=6)
    return path
