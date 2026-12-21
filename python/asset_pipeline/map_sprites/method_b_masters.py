"""Method B, step 1: standing candidates for the facings that get rigged (left is mirrored from right)."""
import common as cm

SEED = dict(down=1, right=3, up=4)
raw = cm.OUT / "B" / "masters"
raw.mkdir(parents=True, exist_ok=True)
pipe = None
for facing, seed in SEED.items():
    if (raw / f"{facing}_3.png").exists():
        continue
    if pipe is None:
        pipe, pal = cm.rd_pipeline()
    for i, im in enumerate(pipe(cm.caption("idle", facing, 0), n=4, seed=seed, transparent=True, palette=pal,
                                steps=16, guidance=3.5)):
        im.save(raw / f"{facing}_{i}.png")
    print(facing, flush=True)

from PIL import Image
sheet = Image.new("RGBA", (256, 96), (90, 130, 80, 255))
for r, facing in enumerate(SEED):
    for i in range(4):
        cell, size = cm.to_cell(Image.open(raw / f"{facing}_{i}.png"))
        sheet.alpha_composite(Image.fromarray(cell), (i * 64 + 16, r * 32))
        print(facing, i, size)
sheet.resize((1536, 576), 0).save(raw / "candidates.png")
