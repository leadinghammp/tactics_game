"""Contact sheet of raw candidates: python sheet.py out.png name [name ...] (one row per name, seeds left to right)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
out, names = sys.argv[1], sys.argv[2:]
S, L = 3, 16
rows = [sorted((HERE / "raw" / n).glob("*.png"), key=lambda p: int(p.stem)) for n in names]
cell = 64 * S + 6
im = Image.new("RGB", (cell * max(map(len, rows)), (cell + L) * len(rows)), (200, 190, 200))
d = ImageDraw.Draw(im)
for r, (n, ps) in enumerate(zip(names, rows)):
    for c, p in enumerate(ps):
        t = Image.open(p).convert("RGBA").resize((64 * S, 64 * S), Image.NEAREST)
        im.paste(t, (c * cell, r * (cell + L) + L), t)
        d.text((c * cell + 4, r * (cell + L) + 3), f"{n} {p.stem}", fill=(0, 0, 0))
im.save(out)
