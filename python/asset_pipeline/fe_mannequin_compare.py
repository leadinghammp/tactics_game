#!/usr/bin/env python3
"""Comparison sheets (.png) and side-by-side gifs: template | reference art | ours, per clip.

    python fe_mannequin_compare.py <out_dir> <reference_dir_with_male_hero_free>
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq          # noqa: E402

BG = (62, 54, 80)


def ref_frames(ref_dir, clip, n):
    im = Image.open(Path(ref_dir) / "individual_sheets" / f"male_hero-{clip}.png").convert("RGBA")
    return [im.crop((i * 128, 0, i * 128 + 128, 128)) for i in range(n)]


def union_box(frames, pad=4):
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for f in frames:
        a = np.asarray(f)[..., 3] > 0
        if a.any():
            ys, xs = np.nonzero(a)
            x0, y0, x1, y1 = min(x0, xs.min()), min(y0, ys.min()), max(x1, xs.max()), max(y1, ys.max())
    return max(0, x0 - pad), max(0, y0 - pad), min(128, x1 + 1 + pad), min(128, y1 + 1 + pad)


def flat(im, box, scale):
    c = Image.new("RGBA", im.size, BG + (255,))
    c.alpha_composite(im)
    return c.crop(box).convert("RGB").resize(((box[2] - box[0]) * scale, (box[3] - box[1]) * scale), Image.NEAREST)


def clip_sheet(clip, n, rows, scale, path, labels):
    allf = [f for _, fr in rows for f in fr]
    box = union_box(allf)
    tw, th = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
    F = ImageFont.truetype("arial.ttf", 13)
    sheet = Image.new("RGB", (n * (tw + 4) + 4, len(rows) * (th + 20) + 4), BG)
    d = ImageDraw.Draw(sheet)
    for r, (name, fr) in enumerate(rows):
        d.text((6, r * (th + 20) + 3), f"{labels[r]}  -  {clip} ({n} frames)", fill=(255, 255, 120), font=F)
        for i, f in enumerate(fr):
            sheet.paste(flat(f, box, scale), (4 + i * (tw + 4), r * (th + 20) + 18))
    save_png(sheet, path)
    return sheet.size


def clip_gif(clip, rows, scale, path, ms):
    allf = [f for _, fr in rows for f in fr]
    box = union_box(allf)
    n = len(rows[0][1])
    tw, th = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
    frames = []
    for i in range(n):
        s = Image.new("RGB", (len(rows) * (tw + 6) + 6, th + 6), BG)
        for r, (_, fr) in enumerate(rows):
            s.paste(flat(fr[i], box, scale), (6 + r * (tw + 6), 3))
        frames.append(s.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=ms, loop=0, disposal=2)


def build(out_dir, ref_dir, spec, tag, clips=None, scale=4):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for clip, n in mq.CLIP_LIST:
        if clips and clip not in clips:
            continue
        tpl = mq.template_frames(clip, n)
        ref = ref_frames(ref_dir, clip, n)
        ours = mq.paint_clip(spec, clip, n)
        rows = [("template", tpl), ("reference", ref), ("ours", ours)]
        clip_sheet(clip, n, rows, scale, out / f"cmp_{tag}_{clip}.png", ["template mannequin", "reference (Ozzbit hero)", "ours painted on the template"])
        clip_gif(clip, rows, scale, out / f"cmp_{tag}_{clip}.gif", mq.FPS_MS[clip])
        for i, f in enumerate(ours):
            c = Image.new("RGBA", f.size, (255, 0, 255, 255))
            c.alpha_composite(f)
            save_png(c.convert("RGB"), out / f"{tag}_{clip}_{i}.png")
    return out


def cast_outputs(out_dir, clips=("idle", "run", "combo_1", "combo_1_end", "jump"), scale=3):
    """One sheet (.png) and one gif per clip with every cast member on its own mannequin variant."""
    import fe_battle as fb
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    entries = [("hero", "Hero (standard)", fb.HERO_PARAMS, {})] + list(fb.BATTLE_ROSTER)
    specs = [mq.spec_from_roster(e) for e in entries]
    for clip in clips:
        n = dict(mq.CLIP_LIST)[clip]
        rows = [(sp["key"], mq.paint_clip(sp, clip, n)) for sp in specs]
        labels = [f"{sp['label']}  [{sp['body']}]" for sp in specs]
        clip_sheet(clip, n, rows, scale, out / f"cast_{clip}.png", labels)
        # gif: all characters side by side
        allf = [f for _, fr in rows for f in fr]
        box = union_box(allf)
        tw, th = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
        frames = []
        for i in range(n):
            s = Image.new("RGB", (len(rows) * (tw + 4) + 4, th + 6), BG)
            for r, (_, fr) in enumerate(rows):
                s.paste(flat(fr[i], box, scale), (4 + r * (tw + 4), 3))
            frames.append(s.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
        frames[0].save(out / f"cast_{clip}.gif", save_all=True, append_images=frames[1:], duration=mq.FPS_MS[clip], loop=0, disposal=2)
        for sp, (_, fr) in zip(specs, rows):
            for i, f in enumerate(fr):
                cimg = Image.new("RGBA", f.size, (255, 0, 255, 255))
                cimg.alpha_composite(f)
                save_png(cimg.convert("RGB"), out / f"{sp['key']}_{clip}_{i}.png")


if __name__ == "__main__":
    import fe_battle as fb
    if sys.argv[1] == "--cast":
        cast_outputs(sys.argv[2], clips=sys.argv[3:] or ("idle", "run", "combo_1", "combo_1_end", "jump"))
        print("cast ok")
        sys.exit(0)
    out = sys.argv[1]
    ref = sys.argv[2]
    spec = mq.spec_from_roster(("hero", "Hero", fb.HERO_PARAMS, {}))
    build(out, ref, spec, "hero", clips=sys.argv[3:] or None)
    print("ok")
