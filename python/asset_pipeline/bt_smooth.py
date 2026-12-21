#!/usr/bin/env python3
"""bt_smooth.py - an optional fluid version of every sheet: one in-between pose wherever two key poses are far apart.

    python bt_smooth.py [out_dir] [key ...]     default: graphics/new_character/cast_v13/smooth, all 18

The key poses, their order and the total time of a row stay as in the main sheet; the in-between takes part of the time of the
frame before it. Effects stay on the key frames. The main sheets (Ilsa row lengths) are not touched.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bt_core as core                   # noqa: E402
import bt_paint as pt                    # noqa: E402
import bt_cast                           # noqa: E402
import bt_moves as mv                    # noqa: E402
import bt_build as bb                    # noqa: E402
from bt_core import mix                  # noqa: E402

FAR = 7.0            # pixels a hand, the head or the hips travel before a pose is put in between
TURN = 50.0          # degrees a weapon turns before a pose is put in between
SMOOTHED = ("Normal attack", "Critical", "Dodge")


def lerp(a, b, t):
    return a + (b - a) * t


def turn(a, b, t):
    return a + ((b - a + 180.0) % 360.0 - 180.0) * t


def limb(a, b, t):
    if a[0] == "fk" and b[0] == "fk":
        return ("fk", turn(a[1], b[1], t), turn(a[2], b[2], t))
    if a[0] == "fk" or b[0] == "fk":
        return a if t < 0.5 else b
    return (turn(a[0], b[0], t), lerp(a[1], b[1], t))


def between(a, b, t=0.5):
    p = mix(b, torso=lerp(a["torso"], b["torso"], t), head=lerp(a["head"], b["head"], t),
            shift=(lerp(a["shift"][0], b["shift"][0], t), lerp(a["shift"][1], b["shift"][1], t)),
            bob=int(round(lerp(a["bob"], b["bob"], t))), plant=a["plant"] and b["plant"], wv=a["wv"] and b["wv"], fx=[])
    for k in ("an", "af", "ln", "lf"):
        p[k] = limb(a[k], b[k], t)
    for k in ("w", "oa"):
        if a[k] is not None and b[k] is not None:
            p[k] = turn(a[k], b[k], t)
    if a["draw"] is not None and b["draw"] is not None:
        p["draw"] = lerp(a["draw"], b["draw"], t)
        p["arrow"] = a["arrow"] and b["arrow"]
    return p


def travel(spec, a, b):
    ja, jb = core.solve(spec["body"], a), core.solve(spec["body"], b)
    pts = [(ja["an"][2], jb["an"][2]), (ja["af"][2], jb["af"][2]), (ja["neck"], jb["neck"]), (ja["pelvis"], jb["pelvis"])]
    far = max(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in pts)
    spin = abs((b["w"] - a["w"] + 180.0) % 360.0 - 180.0) if a["w"] is not None and b["w"] is not None else 0.0
    return far, spin


FOLLOWS = {"slash": ("arc", "fade"), "slash_at": ("arc_at", "fade_at"), "arc": ("fade",), "arc_at": ("fade_at",), "loose": ("trail",)}


def one_trail(a, b):
    """True if b shows the next stage of a trail that starts or continues in a: nothing belongs between them."""
    after = {e[0] for e in b["fx"]}
    return any(after & set(FOLLOWS.get(e[0], ())) for e in a["fx"])


def expand(spec, poses, times):
    out, ms = [], []
    for i, p in enumerate(poses):
        out.append(p)
        ms.append(times[i])
        if i + 1 < len(poses):
            far, spin = travel(spec, p, poses[i + 1])
            airborne_change = p["plant"] != poses[i + 1]["plant"]
            if (far >= FAR or spin >= TURN) and not airborne_change and not one_trail(p, poses[i + 1]):
                share = max(30, int(round(times[i] * 0.45 / 10.0)) * 10)
                ms[-1] = max(30, times[i] - share)
                out.append(between(p, poses[i + 1]))
                ms.append(share)
    return out, ms


def build(key):
    spec, rows = bb.build_character(key)
    m = mv.M[key]
    source = {"Normal attack": m["normal"], "Critical": m["crit"], "Dodge": m["dodge"]}
    out = []
    for label, frames, base_ms in rows:
        times = bb.frame_times(label, len(frames), base_ms)
        if label in SMOOTHED:
            poses, times = expand(spec, source[label], times)
            frames = bb.clip(spec, poses)
        out.append((label, frames, base_ms, times))
    return spec, out


def write(key, spec, rows, folder, k=4):
    from PIL import Image
    box = bb.union([f for _, fr, _, _ in rows for f in fr])
    cw, ch = int(box[2] - box[0]), int(box[3] - box[1])
    cols = max(len(r[1]) for r in rows)
    sheet = np.zeros((ch * len(rows), cw * cols, 3), np.uint8)
    sheet[:] = bb.KEY
    meta = dict(character=key, title=spec["title"], body=spec["body"], cell=[cw, ch],
                anchor=[int(core.ANCHOR_X - box[0]), int(core.GROUND - box[1])], key=list(bb.KEY), rows=[])
    seq, used = [], set()
    for r, (label, frames, base_ms, times) in enumerate(rows):
        for i, f in enumerate(frames):
            c = bb.crop(f, box)
            used |= {tuple(int(v) for v in q) for q in np.unique(c[c[..., 3] > 0][:, :3], axis=0)}
            sheet[r * ch:(r + 1) * ch, i * cw:(i + 1) * cw] = bb.over(c, bb.KEY)
        meta["rows"].append(dict(name=label, row=r, frames=len(frames), ms=times))
        seq += list(zip(frames, times)) * (2 if label == "Idle" else 1)
        if label not in ("Idle", "Death"):
            seq.append((rows[0][1][0], 350))
    meta["palette"] = sorted("#%02X%02X%02X" % c for c in used)
    bb.save_sheet(sheet, folder / f"{key}_smooth_sheet.png")
    (folder / f"{key}_smooth_sheet.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    colours = [bb.BG] + sorted(bb.master_colours())
    flat = [v for c in colours for v in c] + [0] * (768 - 3 * len(colours))
    ims = []
    for f, _ in seq:
        rgb = bb.over(bb.crop(f, box), bb.BG)
        code = rgb[..., 0].astype(np.int64) << 16 | rgb[..., 1].astype(np.int64) << 8 | rgb[..., 2]
        ind = np.zeros(code.shape, np.uint8)
        for i, c in enumerate(colours):
            ind[code == (c[0] << 16 | c[1] << 8 | c[2])] = i
        im = Image.fromarray(bb.up(ind, k), "P")
        im.putpalette(flat)
        ims.append(im)
    ims[0].save(folder / f"{key}_smooth.gif", save_all=True, append_images=ims[1:], duration=[t for _, t in seq], loop=0,
                optimize=False, disposal=1)
    return meta, used


def main(argv):
    folder = Path(argv[0]) if argv else bb.ROOT / "new_character" / "cast_v13" / "smooth"
    folder.mkdir(parents=True, exist_ok=True)
    keys = argv[1:] or [c["key"] for c in bt_cast.CAST]
    master = bb.master_colours()
    report = []
    for key in keys:
        spec, rows = build(key)
        meta, used = write(key, spec, rows, folder)
        probs = bb.check(key, [(a, b, c) for a, b, c, _ in rows], used, master)
        counts = "/".join(str(len(r[1])) for r in rows[1:4])
        report.append(f"{key:11s} normal/critical/dodge frames {counts:9s} colours {len(used):2d}  {'OK' if not probs else '; '.join(probs[:4])}")
        print(report[-1], flush=True)
    if len(keys) == len(bt_cast.CAST):
        (folder / "sheet_gate.txt").write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
