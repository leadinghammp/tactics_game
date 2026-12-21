import numpy as np
from PIL import Image
import common as cm
cell, _ = cm.to_cell(Image.open(cm.OUT / "B" / "masters" / "down_0.png"))
names = {}
for f, ids in cm.COLOURS:
    for i in ids:
        h = cm.MASTER[f][i]
        names[tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))] = None
letters = dict(zip(names, "sShHjbBnmMdgGwko"))
print("    " + "".join(str(x // 10) for x in range(32)))
print("    " + "".join(str(x % 10) for x in range(32)))
for y in range(32):
    print(f"{y:2}  " + "".join(letters.get(tuple(int(v) for v in cell[y, x, :3]), "?") if cell[y, x, 3] else "." for x in range(32)))
