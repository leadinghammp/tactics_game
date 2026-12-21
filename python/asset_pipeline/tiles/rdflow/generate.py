#!/usr/bin/env python3
"""
Raw RD Flow 64 candidates for the nature tiles. One model load, CPU only.

    ~/projects/rd-flow-64/.venv/Scripts/python.exe generate.py [name ...]     -> raw/<name>/<seed>.png

Captions, seeds and palette locks live in captions.py. Existing seeds are skipped.
"""
import os
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("HF_HUB_OFFLINE", "1")
HERE = Path(__file__).resolve().parent
sys.path.append(str(Path.home() / "projects" / "rd-flow-64"))
from rdflow import Pipeline, parse_hex  # noqa: E402

sys.path.append(str(HERE))
from captions import ASSETS, palette_of  # noqa: E402

names = sys.argv[1:] or list(ASSETS)
pipe = None
for name in names:
    a = ASSETS[name]
    out = HERE / "raw" / name
    out.mkdir(parents=True, exist_ok=True)
    seeds = [s for s in range(1, a.get("n", 8) + 1) if not (out / f"{s}.png").exists()]
    if not seeds:
        continue
    if pipe is None:
        pipe = Pipeline.load(None, text_device="cpu", model_device="cpu", precision="auto", compile=False)
    images = pipe(a["caption"], n=len(seeds), seed=seeds[0], transparent=not a.get("opaque"),
                  palette=parse_hex(palette_of(a)), steps=16, guidance=a.get("guidance", 3.5))
    for im, s in zip(images, pipe.timings["seeds"]):
        im.save(out / f"{s}.png")
    print(name, pipe.timings, flush=True)
