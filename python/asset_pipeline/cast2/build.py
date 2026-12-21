"""python -m cast2.build OUT_DIR [keys...]   (from asset_pipeline): battle sheets for the cast.

Per character: KEY_sheet.png (one row per clip, 200x76 cells, #FF00FF behind transparent pixels), KEY_sheet.json (atlas
with frame counts and hit frames), KEY_anim.gif (all rows, 3x, with a practice post at the enemy's centre).
Plus lineup.png (everyone in their stance). Runs characters in parallel worker processes (CPU only).
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .anim import ENEMY, FRAME_MS, follow, render, sample, save
from .moves import clips
from .roster import CAST, ORDER

OX = 30


def hit_frames(poses):
    return [i for i, p in enumerate(poses) if "spark" in p["fx"] and (i == 0 or "spark" not in poses[i - 1]["fx"])]


def one(args):
    key, out = args
    out = Path(out)
    d = CAST[key]
    rows, atlas_rows = [], []
    for r, (name, keys, loop) in enumerate(clips(d)):
        poses = follow(sample(keys, loop=loop))
        rows.append((name, render(d, poses, ox=OX)))
        atlas_rows.append(dict(name=name, row=r, frames=len(poses), loop=loop, hit_frames=hit_frames(poses)))
    save(rows, out / f"{key}_sheet.png", out / f"{key}_anim.gif", enemy_x=OX + ENEMY)
    H, W = rows[0][1][0].shape[:2]
    atlas = dict(sheet=f"{key}_sheet.png", title=d["title"], cell=[W, H], anchor=[OX, H - 4], frame_ms=FRAME_MS,
                 enemy_centre_x=OX + ENEMY, rows=atlas_rows)
    (out / f"{key}_sheet.json").write_text(json.dumps(atlas, indent=1))
    return key, {a["name"]: (a["frames"], a["hit_frames"]) for a in atlas_rows}


def main(out_dir, keys):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=6) as ex:
        for key, info in ex.map(one, [(k, str(out)) for k in keys]):
            print(key, info, flush=True)
    from .lineup import main as lineup
    lineup(str(out / "lineup.png"), ORDER)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ORDER)
