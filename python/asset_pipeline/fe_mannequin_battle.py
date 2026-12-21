#!/usr/bin/env python3
"""fe_mannequin_battle.py - the battle animation set for every cast member, painted on their own mannequin variant,
plus comparison sheets (.png) and gifs against the reference packs.

    python fe_mannequin_battle.py <out_dir> <assets_dir>      # assets_dir holds the extracted reference packs

Clips: idle (template idle), attack (wind-up + template combo, 9 frames), hurt (white flash, red tint, recoil),
death (flash, airborne, lying with the weapon dropped). Every frame of a clip lasts the same time, as in the references.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
import os
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_battle as fb              # noqa: E402
import fe_mannequin as mq           # noqa: E402

BG = (62, 54, 80)
MS = {"idle": 100, "attack": 70, "hurt": 80, "death": 90}


def flash_image(im, mode):
    a = np.asarray(im).copy()
    op = a[..., 3] > 0
    shadow = op & (a[..., 0] == mq.SHADOW[0]) & (a[..., 1] == mq.SHADOW[1]) & (a[..., 2] == mq.SHADOW[2])
    body = op & ~shadow
    out = a.copy()
    if mode == "white":
        out[body, :3] = (255, 252, 240)
    else:
        pad = np.pad(body, 1)
        edge = body & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        lum = (a[..., 0] * 3 + a[..., 1] * 6 + a[..., 2]) / 10
        for c, (base, k) in enumerate(((48, 0.62), (10, 0.12), (18, 0.14))):
            out[..., c] = np.where(body, (base + lum * k).astype(np.uint8), out[..., c])
        out[edge, :3] = (238, 40, 52)
    return Image.fromarray(out)


def burst_ring(part, cx, cy):
    """Broken ring of connected arcs plus two-pixel dashes for the sparks: nothing is a lone pixel."""
    ring = set()
    for i in range(48):
        if (i // 6) % 4 == 3:                              # a gap every fourth sixth of the ring
            continue
        a = i * math.pi / 24
        ring.add((int(round(cx + math.cos(a) * 6)), int(round(cy + math.sin(a) * 6))))
    for k in sorted(ring):
        part.put(k[0], k[1], "W", 1)
    for (dx, dy, ex, ey) in [(9, -3, 1, 0), (-8, -5, -1, 0), (3, -9, 0, -1), (8, 6, 1, 0), (-4, 8, 0, 1)]:
        part.put(cx + dx, cy + dy, "W", 0)
        part.put(cx + dx + ex, cy + dy + ey, "W", 0)


def add_burst(im, stage):
    """Impact burst (star, then broken ring) just in front of the body, drawn after the flash so it stays visible."""
    import fe_battle3 as b3
    a = np.asarray(im)
    body = (a[..., 3] > 0) & ~((a[..., 0] == mq.SHADOW[0]) & (a[..., 1] == mq.SHADOW[1]) & (a[..., 2] == mq.SHADOW[2]))
    ys, xs = np.nonzero(body)
    cx, cy = int(xs.max()) - 3, int(ys.min() + 0.34 * (ys.max() - ys.min()))
    part = fb.Part()
    if stage == 0:
        b3.burst(part, cx + 5, cy, stage)
    else:
        burst_ring(part, cx + 5, cy)
    out = im.copy()
    px = out.load()
    for (x, y), (slot, tone) in part.px.items():
        if 0 <= x < mq.CELL and 0 <= y < mq.CELL:
            px[x, y] = tuple(b3.EFFECT[tone]) + (255,)
    return out


def lying_frames(spec):
    """Standing frame turned 90 degrees onto its back, eyes closed, weapon dropped beside it. Two frames: bounce, settle."""
    pal = mq.shifted_palette(spec["P"])
    s2 = {**spec, "weapon_visible": False}
    base = mq.paint_clip(s2, "idle", 10, exprs=["closed"] * 10)[0]
    rot = base.rotate(90, expand=True)
    sh = np.asarray(rot)
    # drop the standing ground shadow: it is repainted flat under the body
    body = (sh[..., 3] > 0) & ~((sh[..., 0] == mq.SHADOW[0]) & (sh[..., 1] == mq.SHADOW[1]) & (sh[..., 2] == mq.SHADOW[2]))
    ys, xs = np.nonzero(body)
    crop = rot.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    arr = np.asarray(crop).copy()
    cb = arr[..., 3] > 0
    sm = (arr[..., 0] == mq.SHADOW[0]) & (arr[..., 1] == mq.SHADOW[1]) & (arr[..., 2] == mq.SHADOW[2])
    arr[cb & sm] = 0
    crop = Image.fromarray(arr)
    ground = 80
    frames = []
    for lift, cx in ((3, 56), (0, 52)):
        im = Image.new("RGBA", (mq.CELL, mq.CELL), (0, 0, 0, 0))
        w, h = crop.size
        # flat shadow
        px = im.load()
        for y in range(ground - 2, ground + 1):
            for x in range(cx - 4, cx + w + 12):
                if ((x - (cx + w / 2.0)) / (w / 2.0 + 8)) ** 2 + ((y - ground + 1) / 1.7) ** 2 <= 1.0:
                    px[x, y] = tuple(mq.SHADOW) + (255,)
        im.alpha_composite(crop, (cx, ground - h - lift))
        # dropped weapon on the ground, hilt toward the body
        if spec.get("weapon"):
            bl, tip = mq.weapon_part(spec, (cx + w + 3, ground - 2 - (1 if lift else 0)), (1.0, 0.0), 17, "rest")
            steel = {k: v for k, v in bl.px.items() if v[0] == "M"}
            bl.outline()
            bl.px.update(steel)
            im.alpha_composite(mq.to_image(bl.px, pal))
        frames.append(im)
    return frames


def battle_set(spec):
    P = mq.paint_clip
    out = {}
    out["idle"] = P(spec, "idle", 10, exprs=[None, None, None, None, None, "blink", None, None, None, None])
    wu = P(spec, "windup", 2, exprs=["focus", "grit"])
    c1 = P(spec, "combo_1", 3, exprs=["shout", "shout", "grit"])
    c2 = P(spec, "combo_1_end", 4, exprs=["grit", "focus", "focus", None])
    out["attack"] = wu + c1 + c2
    hurt = P(spec, "hurt", 3, exprs=["pain", "pain", "wince"])
    idle0 = out["idle"][0]
    f_white, f_red = add_burst(flash_image(hurt[0], "white"), 0), add_burst(flash_image(hurt[1], "red"), 1)
    out["hurt"] = [f_white, f_red, hurt[1], hurt[2], hurt[2], idle0]
    air = P(spec, "death_air", 2, exprs=["pain", "wince"])
    ly = [air[1], air[1]] if spec.get("mount") else lying_frames(spec)
    out["death"] = [f_white, f_red, air[0], air[1], ly[0], ly[1], ly[1]]
    return out


# ------------------------------------------------------------------------------------------------ drawing helpers
def union_box(frames, pad=3):
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for f in frames:
        a = np.asarray(f.convert("RGBA"))[..., 3] > 0
        if a.any():
            ys, xs = np.nonzero(a)
            x0, y0, x1, y1 = min(x0, xs.min()), min(y0, ys.min()), max(x1, xs.max()), max(y1, ys.max())
    return max(0, x0 - pad), max(0, y0 - pad), x1 + 1 + pad, y1 + 1 + pad


def tile(im, box, scale):
    c = Image.new("RGBA", im.size, BG + (255,))
    c.alpha_composite(im.convert("RGBA"))
    c = c.crop(box).convert("RGB")
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def rows_sheet(rows, path, per_row=None, title_fn=None):
    """rows: list of (label, frames, scale). Each row gets its own crop box."""
    F = ImageFont.truetype("arial.ttf", 13)
    tiles_rows = []
    W = 0
    for label, frames, scale in rows:
        box = union_box(frames)
        ts = [tile(f, box, scale) for f in frames]
        tiles_rows.append((label, ts))
        W = max(W, sum(t.width + 4 for t in ts) + 4)
    H = sum(ts[0].height + 22 for _, ts in tiles_rows) + 4
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    y = 2
    for label, ts in tiles_rows:
        d.text((6, y), label, fill=(255, 255, 120), font=F)
        y += 18
        x = 4
        for t in ts:
            sheet.paste(t, (x, y))
            x += t.width + 4
        y += ts[0].height + 4
    save_png(sheet, path)
    return sheet.size


def timeline_gif(rows, path, base_ms=10, max_ms=2400):
    """rows: list of (frames, ms_per_frame, scale). All rows loop on one shared timeline."""
    boxes = [union_box(fr) for fr, _, _ in rows]
    tiles_by = [[tile(f, b, sc) for f in fr] for (fr, _, sc), b in zip(rows, boxes)]
    w = sum(t[0].width + 6 for t in tiles_by) + 6
    h = max(t[0].height for t in tiles_by) + 6
    total = min(max_ms, max(len(fr) * ms for fr, ms, _ in rows))
    frames, durs, last = [], [], None
    for t in range(0, total, base_ms):
        idx = tuple((t // ms) % len(fr) for fr, ms, _ in rows)
        if idx == last and frames:
            durs[-1] += base_ms
            continue
        last = idx
        s = Image.new("RGB", (w, h), BG)
        x = 3
        for (fr, ms, sc), ts, i in zip(rows, tiles_by, idx):
            s.paste(ts[i], (x, h - ts[i].height - 3))
            x += ts[i].width + 6
        frames.append(s.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
        durs.append(base_ms)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=2)


# ------------------------------------------------------------------------------------------------ reference frames
def lp(p):
    p = str(p)
    return p if p.startswith("\\\\?\\") else "\\\\?\\" + os.path.abspath(p)


def sheet_frames(path, fw, fh):
    im = Image.open(lp(path)).convert("RGBA")
    return [im.crop((i * fw, 0, (i + 1) * fw, fh)) for i in range(im.width // fw)]


def dir_frames(d):
    fs = [f for f in os.listdir(lp(d)) if f.lower().endswith(".png")]
    fs.sort(key=lambda s: int(re.findall(r"(\d+)\.png", s)[-1]))
    return [Image.open(lp(os.path.join(d, f))).convert("RGBA") for f in fs]


def find_dir(root, name):
    for dp, dn, fn in os.walk(lp(root)):
        if os.path.basename(dp).lower() == name.lower() and any(f.lower().endswith(".png") for f in fn):
            return dp
    raise KeyError(name)


def fig_height(frames):
    hs = []
    for f in frames:
        a = np.asarray(f.convert("RGBA"))[..., 3] > 0
        ys = np.nonzero(a.any(1))[0]
        hs.append(ys.max() - ys.min() + 1)
    return int(np.median(hs))


def reference_rows(assets):
    A = Path(assets)
    refs = []
    kn = A / "FreeKnight_v1" / "Colour1" / "Outline" / "120x80_PNGSheets" / "_Attack2.png"
    refs.append(("FreeKnight Attack2 (6 frames, 60 ms)", sheet_frames(kn, 120, 80), 60))
    bk = find_dir(A / "Elementals_metal_bladekeeper_FREE_v1_1", "07_1_atk")
    refs.append(("Elementals bladekeeper 1_atk (6 frames, 100 ms)", dir_frames(bk), 100))
    tr = next(Path(lp(A / "Tiny_RPG_Character_Asset_Pack_v1_03b_Fre")).rglob("Soldier-Attack01.png"))
    refs.append(("Tiny RPG soldier Attack01 (6 frames, 100 ms)", sheet_frames(tr, 100, 100), 100))
    oz = A / "male_hero_free" / "individual_sheets"
    c1 = sheet_frames(oz / "male_hero-combo_1.png", 128, 128)
    c2 = sheet_frames(oz / "male_hero-combo_1_end.png", 128, 128)
    refs.append(("Ozzbit hero combo_1 + combo_1_end (7 frames, 70 ms)", c1 + c2, 70))
    return refs


def main(out_dir, assets):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    import fe_mannequin_variants as mv
    for nm in mv.VARIANTS:
        if not (mv.VAR_DIR / nm / "windup.npz").exists():
            mv.build_variant(nm)
            for pc in mv.POSES:
                mv.build_pose_clip(nm, pc)
    entries = [("hero", "Hero", fb.HERO_PARAMS, {})] + list(fb.BATTLE_ROSTER)
    specs = [mq.spec_from_roster(e) for e in entries]
    sets = {}
    for sp in specs:
        sets[sp["key"]] = battle_set(sp)
        for clip, frames in sets[sp["key"]].items():
            for i, f in enumerate(frames):
                c = Image.new("RGBA", f.size, (255, 0, 255, 255))
                c.alpha_composite(f)
                save_png(c.convert("RGB"), out / f"{sp['key']}_{clip}_{i}.png")
    # per clip: a sheet with every character, and a gif with every character side by side
    for clip in ("idle", "attack", "hurt", "death"):
        rows = [(f"{sp['label']}  [{sp['body']}]  -  {clip} ({len(sets[sp['key']][clip])} frames, {MS[clip]} ms each)", sets[sp["key"]][clip], 3) for sp in specs]
        rows_sheet(rows, out / f"cast_{clip}.png")
        timeline_gif([(sets[sp["key"]][clip], MS[clip], 3) for sp in specs], out / f"cast_{clip}.gif")
    # comparison against the references: attack
    refs = reference_rows(assets)
    ours = sets["aldric"]["attack"]
    hero = sets["hero"]["attack"]
    rows = [("OURS  Aldric (heavy mannequin): wind-up + template combo (9 frames, 70 ms)", ours, 4),
            ("OURS  Hero (standard mannequin)", hero, 4)]
    for label, fr, ms in refs:
        h = fig_height(fr)
        rows.append(("REFERENCE  " + label, fr, max(2, round(150 / max(h, 1)))))
    rows_sheet(rows, out / "compare_attack_vs_references.png")
    grows = [(ours, 70, 4)] + [(fr, ms, max(2, round(150 / max(fig_height(fr), 1)))) for _, fr, ms in refs]
    timeline_gif(grows, out / "compare_attack_vs_references.gif")
    # comparison: hit and death against the references that have them
    kn = Path(assets) / "FreeKnight_v1" / "Colour1" / "Outline" / "120x80_PNGSheets"
    hit_rows = [("OURS  Aldric hurt (6 frames, 80 ms)", sets["aldric"]["hurt"], 4),
                ("REFERENCE  Tiny RPG soldier Hurt (4 frames)", sheet_frames(next(Path(lp(Path(assets) / "Tiny_RPG_Character_Asset_Pack_v1_03b_Fre")).rglob("Soldier-Hurt.png")), 100, 100), 7),
                ("REFERENCE  Elementals bladekeeper take_hit (6 frames, 100 ms)", dir_frames(find_dir(Path(assets) / "Elementals_metal_bladekeeper_FREE_v1_1", "12_take_hit")), 4),
                ("OURS  Aldric death (7 frames, 90 ms)", sets["aldric"]["death"], 4),
                ("REFERENCE  FreeKnight Death (10 frames, 60 ms)", sheet_frames(kn / "_Death.png", 120, 80), 4),
                ("REFERENCE  Elementals bladekeeper death (12 frames, 100 ms)", dir_frames(find_dir(Path(assets) / "Elementals_metal_bladekeeper_FREE_v1_1", "13_death")), 3)]
    rows_sheet(hit_rows, out / "compare_hurt_death_vs_references.png")
    timeline_gif([(sets["aldric"]["hurt"], 80, 4), (hit_rows[1][1], 100, 7), (hit_rows[2][1], 100, 4)], out / "compare_hurt_vs_references.gif")
    timeline_gif([(sets["aldric"]["death"], 90, 4), (hit_rows[4][1], 60, 4), (hit_rows[5][1], 100, 3)], out / "compare_death_vs_references.gif")
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    print("done")
