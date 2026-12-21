import common as cm
from PIL import Image, ImageDraw
W = Image.new("RGBA", (3 * 420, 420), (90, 130, 80, 255))
d = ImageDraw.Draw(W)
for n, (f, i) in enumerate((("down", 0), ("right", 0), ("up", 1))):
    cell, _ = cm.to_cell(Image.open(cm.OUT / "B" / "masters" / f"{f}_{i}.png"))
    W.alpha_composite(Image.fromarray(cell).resize((384, 384), 0), (n * 420 + 24, 24))
    for k in range(33):
        d.line([(n * 420 + 24 + k * 12, 24), (n * 420 + 24 + k * 12, 408)], fill=(0, 0, 0, 60))
        d.line([(n * 420 + 24, 24 + k * 12), (n * 420 + 408, 24 + k * 12)], fill=(0, 0, 0, 60))
    for k in range(0, 32, 2):
        d.text((n * 420 + 24 + k * 12, 10), str(k), fill=(255, 255, 255, 255))
        d.text((n * 420 + 6, 24 + k * 12), str(k), fill=(255, 255, 255, 255))
W.save(cm.OUT / "B" / "masters" / "grid.png")
