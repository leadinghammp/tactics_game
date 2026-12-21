"""
One showcase sheet per biome: the same small scene (woods, water, walls, stairs, houses, keep, road, bridge) baked
with each tileset, so the sets can be compared side by side.

    python -m campaign.tileset_sheets      -> graphics/tileset_sheets/<biome>.png and all.png
"""
from __future__ import annotations

from PIL import Image, ImageDraw

from campaign import mapfile, render

SCENE = [
    "WWWWWWWT...MMM....",
    "WWWWWWWWT..MMMM...",
    "WWWWWWWT.T..MM.x..",
    "WWWWWT.......hh...",
    ".TWWT.T.##########",
    "........#________#",
    ".H..H...#_FF___c_#",
    "........+_FF_____#",
    "::::::::#________#",
    ".H...H..####G#####",
    "...........:......",
    ",,,..t..h..:..T...",
    ",,,........:......",
    "CCCCSSCCCCC:......",
    "...........:..rr..",
    "~~~~~b~~~~~b~~~===",
    "~~~~~b~~~~~b~~~===",
    "..o.......::...r..",
]
BIOMES = ["frontier", "riverlands", "thornwick", "crimson", "fen", "darkwood", "heights", "coast", "city", "keep"]
OUT = render.GFX / "tileset_sheets"


def main():
    OUT.mkdir(exist_ok=True)
    m = mapfile.MapData(id="showcase", w=len(SCENE[0]), h=len(SCENE), terrain=list(SCENE),
                        marks=[" " * len(SCENE[0])] * len(SCENE))
    ims = []
    for b in BIOMES:
        scene = Image.fromarray(render.bake(m, b), "RGB")
        im = Image.new("RGB", (scene.width, scene.height + 26), (34, 28, 51))
        im.paste(scene, (0, 26))
        ImageDraw.Draw(im).text((8, 7), b.upper(), fill=(230, 222, 210))
        im.save(OUT / f"{b}.png")
        ims.append(im)
    w, h, gap = ims[0].width, ims[0].height, 10
    sheet = Image.new("RGB", (w * 2 + gap, (h + gap) * 5 - gap), (245, 242, 238))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 2) * (w + gap), (i // 2) * (h + gap)))
    sheet.save(OUT / "all.png")
    print(OUT / "all.png")


if __name__ == "__main__":
    main()
