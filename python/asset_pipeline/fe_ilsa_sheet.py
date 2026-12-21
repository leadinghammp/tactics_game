#!/usr/bin/env python3
"""fe_ilsa_sheet.py - battle spritesheet for Ilsa Verrane, the new original character.

Structure follows what the 2026-11-18 references have in common (measured, not copied):
  * a sheet is a set of labelled rows: Normal attack, Critical, Dodge (plus idle, hurt, death here),
  * normal attacks run about 10-17 frames, criticals are the longest (anticipation, a burst of speed, a held strike, a flourish),
    dodges are short (4-8 frames) and slide the figure backward,
  * figures are 35-40 px tall, one outline tone per material, flat ground shadow, a bright crescent trail on the strike frames.
The poses are authored here on the mannequin; the slash trail is a crescent built from our own arc maths.

    python fe_ilsa_sheet.py <out_dir>
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_mannequin as mq                      # noqa: E402
import fe_mannequin_gear as gear               # noqa: E402
import fe_mannequin_battle as mqb              # noqa: E402
import fe_mannequin_showcase as sc             # noqa: E402
import fe_mannequin_styles as sty              # noqa: E402

F = sty.F

# -------------------------------------------------------------------------------------------------------- the character
ILSA = dict(key="ilsa", name="Ilsa Verrane", title="Saffron Duelist", temper="calm",
            palette=sc.P("tan", "teal", "amber", "gold", "navy", "bronze", "silver"),
            extra=dict(body="standard", hair_style="ponytail"))

# -------------------------------------------------------------------------------------------------------- authored poses
# arcs: per frame (radius, angle0, angle1, width, dx, dy) around the hand, drawn as a crescent trail; None = no trail
NORMAL = [
    F(6, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
    F(-2, 0, (-42, 1.0), (-110, 1.0), (55, .95), (125, .95), shift=(-1, 0), w=-50, expr="focus"),
    F(-10, -2, (-68, 1.0), (-120, 1.0), (58, .95), (122, .95), shift=(-1, 0), w=-78, expr="grit"),
    F(6, 4, (-52, 1.0), (-118, 1.0), (42, .97), (148, .97), shift=(1, 0), w=-62, expr="grit"),
    F(16, 8, (-28, 1.1), (-122, 1.0), (34, .97), (162, 1.0), shift=(2, 0), w=-34, expr="shout"),
    F(22, 10, (24, 1.15), (-126, 1.0), (30, .97), (172, 1.0), shift=(3, 0), w=26, expr="shout"),
    F(24, 8, (16, 1.2), (-125, 1.0), (28, .97), (176, 1.0), shift=(3, 0), w=14, expr="shout"),
    F(22, 8, (26, 1.15), (-120, 1.0), (30, .97), (174, 1.0), shift=(3, 0), w=28, expr="focus"),
    F(16, 8, (-8, 1.05), (-112, 1.0), (44, .95), (138, .95), shift=(1, 0), w=-10, expr="focus"),
    F(8, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
]
NORMAL_FX = [None, None, None, None, (13, -150, -40, 3.2, -2, -2), (15, -80, 40, 4.0, -4, 0), (13, -30, 50, 2.6, -5, 1), None, None, None]

CRIT = [
    F(6, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
    F(16, 8, (-34, 1.0), (-110, 1.0), (60, .82), (122, .82), shift=(0, 2), w=-40, expr="focus"),
    F(20, 10, (-60, 1.0), (-118, 1.0), (62, .76), (120, .76), shift=(-1, 3), w=-70, expr="grit"),
    F(-6, -2, (-85, 1.0), (-125, 1.0), (66, .8), (116, .8), shift=(-3, 2), w=-95, expr="grit"),
    F(22, 12, (-20, 1.1), (-120, 1.0), (30, .85), (150, .85), shift=(5, -4), plant=False, w=-25, expr="shout"),
    F(24, 8, (18, 1.15), (-124, 1.0), (22, .85), (160, .9), shift=(11, -6), plant=False, w=16, expr="shout"),
    F(26, 8, (12, 1.2), (-125, 1.0), (26, .9), (170, .95), shift=(15, -3), plant=False, w=10, expr="shout"),
    F(26, 8, (12, 1.15), (-125, 1.0), (26, .97), (176, 1.0), shift=(15, 0), w=10, expr="shout"),
    F(26, 8, (24, 1.15), (-125, 1.0), (26, .97), (176, 1.0), shift=(15, 0), w=24, expr="shout"),
    F(22, 10, (-60, 1.05), (-118, 1.0), (36, .97), (160, 1.0), shift=(14, 0), w=-70, expr="focus"),
    F(14, 6, (-100, 1.05), (-110, 1.0), (46, .95), (140, .95), shift=(12, 0), w=-110, expr="focus"),
    F(18, 8, (20, 1.05), (-110, 1.0), (46, .95), (140, .95), shift=(8, 0), w=25, expr="focus"),
    F(12, 6, (-14, 1.0), (-105, 1.0), (50, .95), (130, .95), shift=(3, 0), w=-12, expr="focus"),
    F(6, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
]
CRIT_FX = [None, None, None, None, None, (14, -160, -30, 3.4, -6, -2), (18, -50, 50, 4.6, -10, 2), (15, 20, 80, 3.0, -8, 3), None,
           (12, -170, -70, 3.0, -2, -2), (15, -200, -80, 3.6, 0, -2), None, None, None]

DODGE = [
    F(6, 4, (-18, 1.0), (-105, 1.0), (52, .95), (128, .95), w=-15, expr="focus"),
    F(-14, -6, (-42, 1.0), (-100, 1.0), (70, .95), (108, .95), shift=(-2, 0), w=-48, expr="wide"),
    F(-22, -8, (-30, 1.0), (-95, 1.0), (50, .8), (126, .8), shift=(-6, -4), plant=False, w=-34, expr="wide"),
    F(-18, -6, (-26, 1.0), (-92, 1.0), (62, .75), (112, .75), shift=(-10, -5), plant=False, w=-30, expr="wide"),
    F(-10, -2, (-40, 1.0), (-100, 1.0), (62, .95), (118, .95), shift=(-11, 0), w=-45, expr="focus"),
    F(2, 2, (-24, 1.0), (-104, 1.0), (54, .95), (128, .95), shift=(-7, 0), w=-22, expr="focus"),
]
DODGE_FX = [None] * 6

STYLES = {
    "ilsa_normal": dict(label="Normal attack", weapon="sword", ms=70, frames=NORMAL),
    "ilsa_crit": dict(label="Critical", weapon="sword", ms=70, frames=CRIT),
    "ilsa_dodge": dict(label="Dodge", weapon="sword", ms=80, frames=DODGE),
}
FX = {"ilsa_normal": NORMAL_FX, "ilsa_crit": CRIT_FX, "ilsa_dodge": DODGE_FX}


def register():
    for name, st in STYLES.items():
        sty.STYLES[name] = st
    sty.register()


def fx_hook(px, L, ctx, spec):
    """Crescent trail: a band around the hand that tapers at both ends; drawn behind the body, never overwriting it."""
    cl = ctx["clip"]
    if not cl.startswith("style_ilsa") or "_hand" not in ctx or ctx["_hand"] is None:
        return px
    arcs = FX.get(cl[len("style_"):])
    a = arcs[ctx["idx"]] if arcs else None
    if not a:
        return px
    r0, a0, a1, wd, dx, dy = a
    hx, hy = ctx["_hand"]
    cx, cy = hx + dx, hy + dy
    t0, t1 = math.radians(a0), math.radians(a1)
    for yy in range(int(cy - r0 - wd - 2), int(cy + r0 + wd + 3)):
        for xx in range(int(cx - r0 - wd - 2), int(cx + r0 + wd + 3)):
            r = math.hypot(xx - cx, yy - cy)
            th = math.atan2(yy - cy, xx - cx)
            while th < t0 - math.pi:
                th += 2 * math.pi
            while th > t0 + math.pi:
                th -= 2 * math.pi
            t = (th - t0) / (t1 - t0)
            if not 0.0 <= t <= 1.0:
                continue
            w = wd * math.sin(math.pi * t) ** 0.8
            # crescent: thick on the outer edge, thin and bright on the inner edge
            off = r - r0
            if -0.55 * w <= off <= 0.45 * w and w >= 0.6 and (xx, yy) not in px:
                px[(xx, yy)] = ("W", 3 if abs(off) < 0.35 * w else 2)
    return px


def install():
    register()
    if fx_hook not in gear.HOOKS:
        gear.HOOKS.append(fx_hook)


# -------------------------------------------------------------------------------------------------------- build
def clip_frames(sp, name):
    st = sty.STYLES[name]
    return mq.paint_clip(sp, sty.clip_name(name), len(st["frames"]), exprs=[f["expr"] for f in st["frames"]])


def count_strays(frames):
    n = 0
    for f in frames:
        a = np.asarray(f)[..., 3] > 0
        p = np.pad(a, 1)
        nb = sum(p[1 + dy:1 + dy + a.shape[0], 1 + dx:1 + dx + a.shape[1]].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        n += int((a & (nb == 0)).sum())
    return n


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    install()
    sc.ensure_bodies({"standard"})
    for nm in STYLES:
        sty.build_style("standard", nm)
    sp = sc.spec_of((ILSA["key"], ILSA["name"], ILSA["palette"], ILSA["extra"]))
    sp.update(weapon="sword", temper=ILSA["temper"], offhand=None, two_hand=False)
    sets = mqb.battle_set(sp)
    rows = [("Idle", sets["idle"], 100),
            ("Normal attack", clip_frames(sp, "ilsa_normal"), 70),
            ("Critical", clip_frames(sp, "ilsa_crit"), 70),
            ("Dodge", clip_frames(sp, "ilsa_dodge"), 80),
            ("Hurt", sets["hurt"], 80),
            ("Death", sets["death"], 90)]
    return sp, rows


def pack(rows, path_img, path_json, pad=2):
    """True-size spritesheet: uniform cells (the union box of every frame, so each frame keeps its place in the shared cell),
    one animation per row, magenta key. Alongside it, a JSON with the row/frame layout."""
    boxes = [mqb.union_box(fr, pad=pad) for _, fr, _ in rows]
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    cw, ch = x1 - x0, y1 - y0
    cols = max(len(fr) for _, fr, _ in rows)
    sheet = Image.new("RGB", (cw * cols, ch * len(rows)), (255, 0, 255))
    meta = dict(cell=[int(cw), int(ch)], origin_in_128_cell=[int(x0), int(y0)], rows=[])
    for r, (label, fr, ms) in enumerate(rows):
        for i, f in enumerate(fr):
            c = f.crop((x0, y0, x1, y1))
            bg = Image.new("RGBA", c.size, (255, 0, 255, 255))
            bg.alpha_composite(c)
            sheet.paste(bg.convert("RGB"), (i * cw, r * ch))
        meta["rows"].append(dict(name=label, row=r, frames=len(fr), ms_per_frame=ms))
    save_png(sheet, path_img)
    Path(path_json).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return sheet, meta


def preview(rows, path, scale=3):
    """Labelled preview on a dark ground, like the reference sheets: section titles above each row."""
    boxes = [mqb.union_box(fr, pad=2) for _, fr, _ in rows]
    x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
    x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
    cols = max(len(fr) for _, fr, _ in rows)
    font = ImageFont.truetype("arial.ttf", 15)
    top = 22
    img = Image.new("RGB", (cw * cols, (ch + top) * len(rows)), (62, 54, 80))
    d = ImageDraw.Draw(img)
    for r, (label, fr, ms) in enumerate(rows):
        d.text((6, r * (ch + top) + 3), f"{label}  -  {len(fr)} frames, {ms} ms", fill=(255, 226, 150), font=font)
        for i, f in enumerate(fr):
            c = f.crop((x0, y0, x1, y1)).resize((cw, ch), Image.NEAREST)
            img.paste(c, (i * cw, r * (ch + top) + top), c)
    save_png(img, path)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "ilsa")
    sp, rows = build(out)
    sheet, meta = pack(rows, out / "ilsa_spritesheet.png", out / "ilsa_spritesheet.json")
    preview(rows, out / "ilsa_sheet_preview_3x.png")
    t = mq.tempo(sp)
    mqb.timeline_gif([(fr, int(ms * t), 4) for _, fr, ms in rows[:5]], out / "ilsa_battle.gif")
    print("cell", meta["cell"], "strays", sum(count_strays(fr) for _, fr, _ in rows))
