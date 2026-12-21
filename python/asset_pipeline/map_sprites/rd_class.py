"""rd_pass.py for every class: the four sample views of each class's F frames redrawn by RD Flow 64, entered part way
along the run, palette locked to the class's 16 colours. One model load for all classes. CPU only.

Usage (rd-flow-64's Python): rd_class.py [--seeds 4] [--start 0.5] [key ...]
Reads classes/<key>/F/<key>.png, palette.json, captions.json; writes classes/<key>/rd/<view>_seed<n>_64.png.
"""
import argparse
import json
import time

import numpy as np
from PIL import Image

import class_specs as cs
import common as cm
import rd_pass

ROOT = cm.OUT / "classes"
SKIP = {"cavalier", "cart"}                       # the Cavalier is approved; the cart has no face or clothes to paint


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, default=0.5)
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("keys", nargs="*")
    args = ap.parse_args()
    keys = [k for k in (args.keys or [s.key for s in cs.SPECS]) if k not in SKIP]
    pipe, _ = cm.rd_pipeline()
    from rdflow import parse_hex
    seeds = list(range(1, args.seeds + 1))
    for key in keys:
        t0 = time.time()
        folder = ROOT / key
        out = folder / "rd"
        out.mkdir(exist_ok=True)
        sheet = np.array(Image.open(folder / "F" / f"{key}.png").convert("RGBA"))
        atlas = json.loads((folder / "F" / f"{key}.json").read_text())
        palette = parse_hex(json.loads((folder / "palette.json").read_text()))
        caps = json.loads((folder / "captions.json").read_text())
        for view in rd_pass.VIEWS:
            x, y, w, h = atlas[view]
            cell = sheet[y:y + h, x:x + w].copy()
            for s, im in zip(seeds, rd_pass.redraw(pipe, caps[view], rd_pass.to_model(cell), seeds, args.start, palette)):
                im.save(out / f"{view}_seed{s}_64.png")
        print(key, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
