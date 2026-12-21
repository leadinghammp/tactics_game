import sys
import common as cm
from PIL import Image, ImageDraw
names = sys.argv[1:]
W = Image.new("RGBA", (len(names) * 420, 420), (90, 130, 80, 255))
d = ImageDraw.Draw(W)
for n, name in enumerate(names):
    cell, _ = cm.to_cell(Image.open(cm.OUT / "C" / "raw" / f"{name}.png"))
    W.alpha_composite(Image.fromarray(cell).resize((384, 384), 0), (n * 420 + 24, 24))
    d.text((n * 420 + 200, 0), name, fill=(255, 255, 0, 255))
    for k in range(33):
        d.line([(n * 420 + 24 + k * 12, 24), (n * 420 + 24 + k * 12, 408)], fill=(0, 0, 0, 60))
        d.line([(n * 420 + 24, 24 + k * 12), (n * 420 + 408, 24 + k * 12)], fill=(0, 0, 0, 60))
    for k in range(0, 32, 2):
        d.text((n * 420 + 24 + k * 12, 10), str(k), fill=(255, 255, 255, 255))
        d.text((n * 420 + 6, 24 + k * 12), str(k), fill=(255, 255, 255, 255))
W.save(cm.OUT / "C" / "grid.png")
