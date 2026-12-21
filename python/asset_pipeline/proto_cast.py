#!/usr/bin/env python3
"""proto_cast.py - side-by-side prototypes of battle-cast renderers on identical poses.

    python proto_cast.py OUT_DIR [character ...]        default: ilsa soraya darius

The Rigby motions are played exactly as the cast build plays them (rig_template cast). Variant A is the current
painter with its usual lean retries; every other variant reuses A's lean for each frame, so any difference between
columns is the art, never the motion. Writes per character <key>_proto.png (rows: variants, columns: picked frames)
and <key>_proto.gif (the variants side by side, Idle + Normal + Critical at the sheet's frame times).
"""
from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bt_core as core                  # noqa: E402
import bt_build as bb                   # noqa: E402
import kiln_cast as kc                  # noqa: E402
import rig_cast                         # noqa: E402
import rig_template                     # noqa: E402

VARIANTS = [("A  painter (now)", None, None), ("B  turned 30", "turn", 30), ("B45 turned 45", "turn", 45),
            ("C  turned 30 + Kiln light", "light", 30)]
ROWS = ("idle", "normal", "crit")
BG = (62, 54, 80)


def frames_for(spec, poses, loop, mode, turn, leans=None):
    posed = [core.mix(p, plant=not p["airborne"]) for p in poses]
    moving = bb.motion(spec, posed, loop, rate=rig_cast.FPS / 14.0)
    out, chosen = [], []
    if mode is None:
        render = kc._render
    else:
        kc.MODE = mode
        kc.set_turn(turn)
        render = kc.render
    for i, (p, (vel, lead, extra)) in enumerate(zip(poses, moving)):
        extra = {k: v for k, v in extra.items() if k in ("air_lift", "cape_state")}
        settle = 1.0 if loop else min(1.0, (len(poses) - 1 - i) / 6.0)
        vel = (max(-1.5, vel[0]) * settle, max(-2.5, min(2.5, vel[1])) * settle)
        if "air_lift" in extra:
            extra["air_lift"] = min(extra["air_lift"], 0.45) * settle
        phase = 2 * math.pi * i / len(poses) if loop else i * 0.5
        tries = (leans[i],) if leans else (0, -2, 2, -3, 3)
        for lean in tries:
            a, info = render(spec, core.mix(p, lead=lead, torso=p["torso"] + lean, **extra), phase, 0.0,
                             dict(vel=vel, calm=0.55 if loop else 1.0))
            if leans or rig_cast.corners(info) <= 10:
                break
        out.append(a)
        chosen.append(lean)
    return out, chosen


def main(argv):
    out = Path(argv[0])
    keys = argv[1:] or ["ilsa", "soraya", "darius"]
    out.mkdir(parents=True, exist_ok=True)
    captured = {}
    names = iter([])

    real_play = rig_cast.play

    def play(rigby, spec, sk, path, name, anim, keys_):
        poses, ms = real_play(rigby, spec, sk, path, name, anim, keys_)
        captured.setdefault(spec["key"], {})[name] = (dict(spec), poses, ms, anim.get("loop", False))
        return poses, ms
    rig_cast.play = play
    rig_cast.draw = lambda spec, poses, loop: ([np.zeros((core.CH, core.CW, 4), np.uint8)] * len(poses),
                                               [dict(canvas={}, lines=set())] * len(poses))   # the real sheets are not needed
    with tempfile.TemporaryDirectory() as tmp:
        try:
            rig_template.main(["cast", tmp] + keys)
        except Exception as e:                                      # noqa: BLE001 - the packing of blank frames may complain
            print("(sheet packing skipped:", type(e).__name__, e, ")")
    kc.install()
    if __import__("os").environ.get("PROTO_FLICKER"):
        for key in keys:
            for name in ("idle", "normal"):
                spec, poses, ms, loop = captured[key][name]
                base, leans = frames_for(spec, poses, loop, None, None)
                line = f"{key:8s} {name:7s}"
                for label, mode, turn in VARIANTS + [("X  capsule (rejected)", "capsule", 30)]:
                    fr = base if mode is None else frames_for(spec, poses, loop, mode, turn, leans)[0]
                    shape = colour = 0.0
                    for f, g in zip(fr, fr[1:]):
                        a_, b_ = f[..., 3] > 0, g[..., 3] > 0
                        shape += (a_ ^ b_).sum() / max(1, a_.sum())
                        both = a_ & b_
                        colour += (np.any(f[..., :3] != g[..., :3], -1) & both).sum() / max(1, both.sum())
                    n = len(fr) - 1
                    line += f" | {label.split()[0]}: shape {100 * shape / n:4.1f}% colour {100 * colour / n:4.1f}%"
                print(line, flush=True)
        return
        rows = {}
        for name in ROWS:
            spec, poses, ms, loop = captured[key][name]
            base, leans = frames_for(spec, poses, loop, None, None)
            rows[name] = (ms, [base] + [frames_for(spec, poses, loop, m, t, leans)[0] for _, m, t in VARIANTS[1:]])
        save(key, rows, out)
        print(key, "done", flush=True)


def crop_box(rows):
    m = np.zeros((core.CH, core.CW), bool)
    for _, variants in rows.values():
        for fr in variants:
            for f in fr:
                m |= f[..., 3] > 0
    ys, xs = np.nonzero(m)
    return xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4


def tile(f, box):
    x0, y0, x1, y1 = box
    t = Image.new("RGBA", (x1 - x0, y1 - y0), BG + (255,))
    t.alpha_composite(Image.fromarray(f[y0:y1, x0:x1]))
    return t


def save(key, rows, out):
    # stills: per row of the sheet, a few frames; variants stacked
    picks = {"idle": [0], "normal": [6, 10, 14], "crit": [10, 16]}
    cols = []
    for name, idx in picks.items():
        ms, variants = rows[name]
        for i in idx:
            i = min(i, len(variants[0]) - 1)
            fr = [v[i] for v in variants]
            m = np.zeros((core.CH, core.CW), bool)
            for f in fr:
                m |= f[..., 3] > 0
            ys, xs = np.nonzero(m)
            box = (xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3)
            cols.append([tile(f, box) for f in fr])
    W = sum(c[0].width + 4 for c in cols)
    H = max(c[0].height for c in cols)
    label_w = 0
    sheet = Image.new("RGB", (W, (H + 4) * len(VARIANTS)), BG)
    x = 0
    for c in cols:
        for r, t in enumerate(c):
            sheet.paste(t.convert("RGB"), (x, r * (H + 4) + (H - t.height)))
        x += c[0].width + 4
    sheet = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
    d = ImageDraw.Draw(sheet)
    for r, (label, _, _) in enumerate(VARIANTS):
        d.text((4, r * (H + 4) * 3 + 2), label, fill=(240, 230, 200))
    sheet.save(out / f"{key}_proto.png")
    # animation: the variants side by side
    box = crop_box(rows)
    frames, times = [], []
    for name in ROWS:
        ms, variants = rows[name]
        for i in range(len(variants[0])):
            strip = Image.new("RGB", ((box[2] - box[0]) * len(variants), box[3] - box[1]), BG)
            for v, fr in enumerate(variants):
                strip.paste(tile(fr[i], box).convert("RGB"), (v * (box[2] - box[0]), 0))
            frames.append(strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST))
            times.append(ms[i])
    frames[0].save(out / f"{key}_proto.gif", save_all=True, append_images=frames[1:], duration=times, loop=0)


if __name__ == "__main__":
    main(sys.argv[1:])
