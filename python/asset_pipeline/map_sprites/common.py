"""Shared parts of the three map-sprite methods: the frame list, the palette, the rd-flow captions and sheets.

Every method produces the same 42 frames per class as 32x32 RGBA, named <clip>_<facing>_<n>.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PY = HERE.parents[1]
OUT = PY / "graphics" / "map_sprite_compare"
MASTER = json.loads((PY / "graphics" / "master_palette.json").read_text())
CELL = 32
FACINGS = ("down", "left", "right", "up")
COMBAT = ("windup", "slash", "follow", "block", "parry", "hurt")


def frame_list():
    out = [("idle", "down", i) for i in range(2)]
    out += [("walk", f, i) for f in FACINGS for i in range(4)]
    out += [(c, f, 0) for f in FACINGS for c in COMBAT]
    return out


def key(clip, facing, i):
    return f"{clip}_{facing}_{i}"


# The Cavalier's colours, 16 of the master palette (art_style.json map_unit.max_colors).
COLOURS = [("skin_fair", (1, 2)), ("umber", (0, 1, 3)), ("cerulean", (1, 2, 4)), ("slate", (0, 1, 3)),
           ("gold", (1, 3)), ("ink", (0, 5, 7))]


def palette_hex():
    return [MASTER[f][i] for f, ids in COLOURS for i in ids]


def palette_rgb():
    return np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in palette_hex()], np.float32) / 255


WHO = ("A tiny young knight, very small, standing in the middle of the frame and filling less than half of its "
       "height, with wide empty space all around. The head is large for the body, with short brown hair. A blue "
       "tunic with gold trim under a grey steel breastplate, brown boots, and a short straight steel sword. ")
END = ("The background is transparent. A dark outline surrounds the figure, with hard cel shading and light from "
       "the upper left.")
VIEW = {
    "down": "The knight faces the viewer, seen from a high front view, the whole face visible. ",
    "left": "The knight is seen from the side, facing to the left edge of the frame, one eye visible. ",
    "right": "The knight is seen from the side, facing to the right edge of the frame, one eye visible. ",
    "up": "The knight faces away from the viewer, seen from behind, showing the back of the head and no face. ",
}
POSE = {
    ("idle", 0): "The knight stands at ease, sword held low and pointing down. ",
    ("idle", 1): "The knight stands at ease, shoulders dipped a little, sword held low and pointing down. ",
    ("walk", 0): "The knight is walking, left foot planted forward, right foot back. ",
    ("walk", 1): "The knight is walking, both legs close together mid step, body raised. ",
    ("walk", 2): "The knight is walking, right foot planted forward, left foot back. ",
    ("walk", 3): "The knight is walking, legs passing each other mid step, body raised. ",
    ("windup", 0): "The knight raises the sword high above and behind the head, about to strike. ",
    ("slash", 0): "The knight swings the sword hard forward with a bright white curved motion arc behind the blade. ",
    ("follow", 0): "The knight leans forward after a swing, the sword finished low and across the body. ",
    ("block", 0): "The knight holds the sword level in front of the chest with both hands to stop a blow. ",
    ("parry", 0): "The knight sweeps the sword upward and outward to one side, knocking a blow away. ",
    ("hurt", 0): "The knight flinches and leans back from a hit, sword arm flung loose. ",
}


def caption(clip, facing, i):
    return WHO + VIEW[facing] + POSE[(clip, i)] + END


def rd_pipeline():
    """RD Flow 64 on the CPU (the GPU cap), one load for any number of captions."""
    import os
    import sys
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    sys.path.append(str(Path.home() / "projects" / "rd-flow-64"))
    from rdflow import Pipeline, parse_hex
    pipe = Pipeline.load(None, text_device="cpu", model_device="cpu", precision="auto", compile=False)
    return pipe, parse_hex(palette_hex())


def to_cell(img):
    """A 64x64 generated figure -> (32x32 cell, full size of the figure). Cropped only, never resampled:
    feet 2 px above the bottom, the body centred. A figure over 30 px loses its edges and is reported."""
    a = np.array(img.convert("RGBA"))
    a[..., 3] = np.where(a[..., 3] > 127, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    if not len(ys):
        return np.zeros((CELL, CELL, 4), np.uint8), (0, 0)
    size = (int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1)
    head = xs[ys < ys.min() + 8]                # a low sword tip or a raised blade must not move the body
    cx, bottom = int((head.min() + head.max() + 1) // 2), int(ys.max())
    big = np.zeros((64 + 2 * CELL, 64 + 2 * CELL, 4), np.uint8)
    big[CELL:CELL + 64, CELL:CELL + 64] = a
    x0, y0 = CELL + cx - CELL // 2, CELL + bottom - (CELL - 3)
    return big[y0:y0 + CELL, x0:x0 + CELL].copy(), size
