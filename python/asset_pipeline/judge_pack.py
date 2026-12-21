#!/usr/bin/env python3
"""judge_pack.py - package one animation iteration for an independent judge: 4x contact sheet, 8x action frames, and the motion metrics as text.

    python judge_pack.py <frames_prefix> <out_dir>
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_motion as am                  # noqa: E402


def tile(o, s):
    t = np.zeros((64, 64, 3), np.uint8)
    t[:] = (62, 54, 80)
    m = o[..., 3] > 0
    t[m] = o[..., :3][m]
    return Image.fromarray(t).resize((64 * s, 64 * s), Image.NEAREST)


def main():
    prefix, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    fr = np.load(prefix + "_frames.npy")
    n = len(fr)
    cols = 7
    rows = (n + cols - 1) // cols
    sh = Image.new("RGB", (cols * 256, rows * 256), (30, 30, 30))
    d = ImageDraw.Draw(sh)
    for k, o in enumerate(fr):
        sh.paste(tile(o, 4), ((k % cols) * 256, (k // cols) * 256))
        d.text(((k % cols) * 256 + 4, (k // cols) * 256 + 4), str(k + 1), fill=(255, 255, 0))
    save_png(sh, out / "frames_4x.png")
    act = list(range(4, min(12, n)))
    sh2 = Image.new("RGB", (4 * 512, ((len(act) + 3) // 4) * 512), (30, 30, 30))
    d2 = ImageDraw.Draw(sh2)
    for k, i in enumerate(act):
        sh2.paste(tile(fr[i], 8), ((k % 4) * 512, (k // 4) * 512))
        d2.text(((k % 4) * 512 + 6, (k // 4) * 512 + 6), f"frame {i + 1}", fill=(255, 255, 0))
    save_png(sh2, out / "action_frames_8x.png")
    buf = io.StringIO()
    with redirect_stdout(buf):
        for name, val, want, ok in am.analyse(prefix):
            print(("OK  " if ok else "FLAG") + " " + name + ": " + str(val) + "   (" + want + ")")
    (out / "metrics.txt").write_text(buf.getvalue(), encoding="utf-8")
    print(buf.getvalue())


if __name__ == "__main__":
    main()
