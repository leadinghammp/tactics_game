"""Builds graphics/pipeline_dashboard.html from template.html and the current files of every painted character.

    python -B build.py        (build the sheets first: python -S paint_build.py)
"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
import paint_chars                                                     # noqa: E402
import paint_draw                                                      # noqa: E402
import paint_motion as pm                                              # noqa: E402
import paint_rig as pr                                                 # noqa: E402
from cast2.roster import ORDER                                         # noqa: E402

GRAPHICS = HERE.parents[1] / "graphics"
SHEETS = pr.ROOT / "paint_proto" / "rigby"


def uri(im):
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def sheet_of(key, width=1024):
    """the sheet's distinct frames, each trimmed and packed once, and per row where each frame sits:
    [x, y, w, h, dx, dy].  The full sheets are too wide for a browser to keep eighteen of them decoded."""
    a = np.array(Image.open(SHEETS / f"{key}_rigby_sheet.png").convert("RGBA"))
    clear = (a[..., 3] == 0) | ((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255))
    a[clear] = 0
    seen, crops, rows = {}, [], []
    for r in range(a.shape[0] // pr.H):
        row = []
        for i in range(a.shape[1] // pr.W):
            cell = a[r * pr.H:(r + 1) * pr.H, i * pr.W:(i + 1) * pr.W]
            ys, xs = np.nonzero(cell[..., 3])
            if not len(ys):
                row.append(None)
                continue
            crop = cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            tag = (crop.shape, crop.tobytes(), int(xs.min()), int(ys.min()))
            if tag not in seen:
                seen[tag] = len(crops)
                crops.append((crop, int(xs.min()), int(ys.min())))
            row.append(seen[tag])
        while row and row[-1] is None:                       # the row ends at its last drawn frame
            row.pop()
        rows.append(row)
    places, x, y, tall = [], 0, 0, 0                         # shelves, left to right
    for crop, dx, dy in crops:
        h, w = crop.shape[:2]
        if x + w > width:
            x, y, tall = 0, y + tall, 0
        places.append([x, y, w, h, dx, dy])
        x, tall = x + w, max(tall, h)
    atlas = np.zeros((y + tall, width, 4), np.uint8)
    for (crop, _, _), (x, y, w, h, _, _) in zip(crops, places):
        atlas[y:y + h, x:x + w] = crop
    colours, index = np.unique(atlas.view(np.uint32)[..., 0], return_inverse=True)
    if len(colours) <= 256:
        im = Image.fromarray(index.reshape(atlas.shape[:2]).astype(np.uint8), "P")
        rgba = colours.view(np.uint8).reshape(-1, 4)
        im.putpalette(rgba[:, :3].tobytes())
        im.info["transparency"] = bytes(rgba[:, 3].tolist())
    else:
        im = Image.fromarray(atlas, "RGBA")
    cells = [[[0, 0, 0, 0, 0, 0] if n is None else places[n] for n in row] for row in rows]
    return uri(im), cells


def capsule_of(key):
    """idle and attack of the same character drawn by kiln_cast.py (Kiln capsule body), cropped and stacked; None if not built"""
    path = SHEETS.parent / "kiln_v2_cast" / f"{key}_sheet.png"
    if not path.exists():
        return None
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    cw, ch = meta["cell"]
    a = np.array(Image.open(path).convert("RGBA"))
    a[(a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)] = 0
    rows = [[a[r * ch:(r + 1) * ch, i * cw:(i + 1) * cw] for i in range(meta["rows"][r]["frames"])] for r in (0, 1)]
    on = np.any([f[..., 3] > 0 for row in rows for f in row], axis=0)
    ys, xs = np.nonzero(on)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    w, h, n = int(x1 - x0), int(y1 - y0), sum(map(len, rows))
    cols = 10
    atlas = np.zeros((-(-n // cols) * h, cols * w, 4), np.uint8)
    for i, f in enumerate(f for row in rows for f in row):
        atlas[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w] = f[y0:y1, x0:x1]
    im = Image.fromarray(atlas, "RGBA")
    if len(im.getcolors(1 << 20)) <= 256:
        im = im.quantize(256, Image.FASTOCTREE)
    return dict(img=uri(im), w=w, h=h, cols=cols, counts=[len(r) for r in rows])


def character(key):
    C = pr.Char(key)
    pm.measure(C)
    parts = pr.cut(C)
    moves = pm.Moves(C)
    keys = moves.attack()
    frames = []
    for p in pm.sample(keys):
        s = pm.solve(C, p)
        hilt, tip = pm.blade_ends(C, p, s)
        frames.append(dict(s={k: [round(v, 1) for v in q] for k, q in s.items() if k != "chest"},
                           a=[round(v, 2) for v in pm.cape_anchor(C, s)], tip=[round(v, 1) for v in tip],
                           hilt=[round(v, 1) for v in hilt], x=round(p["x"], 1), fx=list(p["fx"])))
    t, kf = 0, []
    for ms, _, _ in keys:
        t += ms
        kf.append(min(len(frames) - 1, round(t / pm.FRAME)))

    arms = np.zeros((64, 64), bool)
    for name in pr.ARMS:
        if name in parts:
            arms |= parts[name][..., 3] > 0
    filled = [[int(x), int(y)] for y, x in zip(*np.nonzero(arms & (parts["torso"][..., 3] > 0)))]

    d = C.data
    outlines = d.get("cuts") or {n: (d[n][0] if n == "hair" else d[n])
                                 for n in ("hair", "head", "pauld", "cape", "cape2", "skirt") if n in d}
    cands = sorted((p for p in (C.folder / "candidates").glob("*.png") if p.stem.isdigit()), key=lambda p: int(p.stem))
    sheet, cells = sheet_of(key)
    has_cape = "cape" in parts and (parts["cape"][..., 3] > 0).sum() > 8
    name, _, role = C.design["title"].partition(" - ")
    return dict(
        key=key, name=name, role=role, style=C.family.replace("_", " and "),
        folder=d.get("folder", key), look=paint_draw.LOOKS[d.get("folder", key)], pick=d["pick"],
        cands=[uri(Image.open(p).convert("RGBA")) for p in cands], J=C.J, outlines=outlines,
        parts={n: uri(Image.fromarray(a, "RGBA")) for n, a in parts.items() if (a[..., 3] > 0).any()},
        filled=filled, frames=frames, keys=kf, sheet=sheet, cells=cells, counts=[len(r) for r in cells],
        cape=[[round(v, 3) for v in o] for o in pm.cape_links(C)] if has_cape else None,
        capsule=capsule_of(key),
        ground=pr.GROUND, thigh=round(C.thigh, 2), shin=round(C.shin, 2))


def main():
    keys = [k for k in ORDER if k in paint_chars.CHARS and (SHEETS / f"{k}_rigby_sheet.png").exists()]
    data = [character(k) for k in keys]
    page = (HERE / "template.html").read_text(encoding="utf-8").replace("@DATA@", json.dumps(data, separators=(",", ":")))
    out = GRAPHICS / "pipeline_dashboard.html"
    out.write_text(page, encoding="utf-8")
    print(out, len(data), "characters", len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
