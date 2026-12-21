"""
Cliffs and relief for the baked maps.

draw()    turns the C tiles into one continuous rock edge: an organic outline, a stratified face wherever the drop
          is toward the viewer, a lit west side and shaded east side, turf hanging over the top and scree at the foot.
          Rock colour comes from the biome.
relief()  shades a map by its height layer (campaign/maps/<id>.height, one digit 0-9 per tile): higher ground is lit,
          slopes catch or lose the light, the tops run drier and the hollows damper.
"""
from __future__ import annotations

import numpy as np

from campaign import flavour, mapfile

T = 32
# five tones per biome, dark to light
ROCK = {
    "frontier":   ((58, 46, 48), (96, 78, 66), (134, 111, 88), (168, 146, 114), (198, 180, 145)),
    "riverlands": ((48, 48, 50), (82, 80, 74), (116, 110, 96), (150, 142, 122), (182, 174, 150)),
    "thornwick":  ((66, 42, 38), (112, 76, 52), (156, 112, 68), (190, 150, 94), (216, 186, 130)),
    "crimson":    ((60, 28, 38), (104, 50, 48), (148, 80, 62), (182, 116, 84), (210, 156, 116)),
    "fen":        ((42, 38, 40), (72, 64, 52), (102, 92, 66), (132, 122, 86), (162, 152, 112)),
    "darkwood":   ((34, 42, 44), (58, 72, 66), (86, 102, 86), (116, 130, 106), (148, 158, 130)),
    "heights":    ((40, 42, 56), (70, 76, 92), (104, 112, 128), (140, 150, 160), (180, 188, 190)),
    "coast":      ((86, 82, 92), (138, 132, 132), (178, 172, 164), (208, 202, 188), (232, 228, 212)),
    "city":       ((46, 42, 54), (78, 76, 88), (110, 110, 118), (146, 144, 146), (180, 176, 172)),
    "keep":       ((46, 42, 54), (78, 76, 88), (110, 110, 118), (146, 144, 146), (180, 176, 172)),
}
FACE = 24


def _grid_to_pixels(a: np.ndarray) -> np.ndarray:
    """Bilinear upsample of a per-tile float grid to per-pixel."""
    h, w = a.shape

    def axis(n):
        c = np.clip((np.arange(n * T) + .5) / T - .5, 0, n - 1)
        lo = np.minimum(c.astype(int), max(n - 2, 0))
        return lo, np.minimum(lo + 1, n - 1), (c - lo).astype(np.float32)
    y0, y1, fy = axis(h)
    x0, x1, fx = axis(w)
    r = a[y0] * (1 - fy)[:, None] + a[y1] * fy[:, None]
    return r[:, x0] * (1 - fx) + r[:, x1] * fx


def _run(mask: np.ndarray, axis: int, forward: bool, cap: int = 64) -> np.ndarray:
    """For each True pixel, how many True pixels there are from it (inclusive) in one direction; the map edge counts as more rock."""
    a = np.moveaxis(mask, axis, 0)
    if forward:
        a = a[::-1]
    out = np.zeros(a.shape, np.int16)
    run = np.full(a.shape[1:], cap, np.int16)
    for i in range(a.shape[0]):
        run = np.where(a[i], np.minimum(run + 1, cap), 0)
        out[i] = run
    if forward:
        out = out[::-1]
    return np.moveaxis(out, 0, axis)


TOPS = {"g": "plain", "s": "snow", "d": "sand", "p": "floor", "r": "rock"}


def tops(m) -> list:
    """campaign/maps/<id>.top, a grid the size of the map: what covers each cliff tile. '.' (or no file) means the
    same ground as below; g grass, s snow, d sand, p paving, r bare rock."""
    p = mapfile.MAP_DIR / f"{m.id}.top"
    if not p.exists():
        return ["." * m.w] * m.h
    rows = [r for r in p.read_text(encoding="utf-8").split() if r]
    if len(rows) != m.h or any(len(r) != m.w for r in rows):
        raise ValueError(f"{p.name} is not {m.w}x{m.h}")
    return rows


def footprint(m, seed: int):
    """The pixels that are cliff, or None. Drawing and shadows both use it, so a cliff casts its own outline."""
    cells = np.asarray([[c == "C" for c in r] for r in m.terrain])
    if not cells.any():
        return None
    H, W = m.h * T, m.w * T
    n1, n2 = flavour._noise(H, W, 19, seed + 71), flavour._noise(H, W, 6, seed + 72)
    occ = _grid_to_pixels(cells.astype(np.float32)) + (n1 - .5) * .42 + (n2 - .5) * .2
    core = np.zeros((T, T), bool)
    core[7:-5, 7:-7] = True
    rock = (occ > .5) | np.kron(cells, core)
    # never spill far onto a tile a unit can stand on
    keep_clear = np.zeros((T, T), bool)
    keep_clear[9:-9, 9:-9] = True
    rock &= ~np.kron(~cells, keep_clear)
    return rock


def draw(img: np.ndarray, m, biome: str, seed: int, grounds: dict) -> None:
    rock = footprint(m, seed)
    if rock is None:
        return
    H, W = m.h * T, m.w * T
    n1, n2 = flavour._noise(H, W, 19, seed + 71), flavour._noise(H, W, 6, seed + 72)

    py, px = np.mgrid[:H, :W]
    south, north = _run(rock, 0, True), _run(rock, 0, False)
    west, east = _run(rock, 1, False), _run(rock, 1, True)
    face_h = (FACE + (n1 - .5) * 10).astype(np.int16)
    face = rock & (south <= face_h)

    before = img.copy()
    def lay(name, where):
        img[where] = flavour.texture(name)[py[where] % 128, px[where] % 128]

    # The ground already painted runs on over the top: a cliff is the land stepping up, so only the drop is rock. A
    # .top file can put something else up there. The rock pixels are rd-flow-64 (mastersheet.MATERIALS).
    over = np.asarray([list(r) for r in tops(m)])
    for letter, name in TOPS.items():
        where = rock & ~face & np.kron(over == letter, np.ones((T, T), bool))
        if not where.any():
            continue
        if name == "rock":
            lay(f"clifftop_{biome}", where)
        else:
            img[where] = grounds[name]()[where]
    plateau = rock & ~face
    img[plateau] = np.clip(img[plateau] * 1.07, 0, 255).astype(np.uint8)        # higher ground catches a little more light
    lay(f"cliff_{biome}_face", face)
    lip = face & (south > face_h - (3 + n2 * 6).astype(np.int16))               # turf or snow hanging over the drop
    img[lip] = before[lip]
    # a broken rock rim round the rest of the top; the side away from the sun shows a narrow face of its own
    away, toward = (east, west) if flavour.sun()["side"] < 0 else (west, east)
    side = plateau & (away <= 13 + (n2 - .5) * 6)
    lay(f"cliff_{biome}_shade", side)
    rim = plateau & ~side & ((north <= 4 + n2 * 5) | (toward <= 4 + n2 * 5))
    lay(f"clifftop_{biome}", rim)
    crest = plateau & ~side & (south <= face_h + 4)                             # the light catches the brink
    lay(f"clifftop_{biome}", crest)
    # foot: contact shadow and scree on the ground below
    below = np.zeros((H, W), np.int16) + 99
    for k in range(1, 12):
        hit = np.zeros_like(rock)
        hit[k:] = face[:-k]
        below[(below == 99) & hit & ~rock] = k
    sh = below < 5
    img[sh] = (img[sh] * (.66 + .06 * below[sh])[:, None]).astype(np.uint8)      # contact line only; the cast shadow is campaign.sun's


def heights(m) -> np.ndarray | None:
    p = mapfile.MAP_DIR / f"{m.id}.height"
    if not p.exists():
        return None
    rows = [r for r in p.read_text(encoding="utf-8").split() if r]
    if len(rows) != m.h or any(len(r) != m.w for r in rows):
        raise ValueError(f"{p.name} is not {m.w}x{m.h}")
    return np.asarray([[int(c) for c in r] for r in rows], np.float32) / 9


def relief(img: np.ndarray, m, level: np.ndarray, grassy: np.ndarray, seed: int) -> None:
    for _ in range(2):                                  # steps in the height grid become slopes
        p = np.pad(level, 1, mode="edge")
        level = sum(p[dy:dy + m.h, dx:dx + m.w] for dy in range(3) for dx in range(3)) / 9
    h = _grid_to_pixels(level)
    H, W = h.shape
    grain = flavour._noise(H, W, 14, seed + 81) * .7 + flavour._noise(H, W, 3, seed + 82) * .3
    f = img.astype(np.float32)
    dry = grassy & (grain < np.clip((h - .5) * 1.5, 0, .75))
    f[dry] = f[dry] * .42 + np.asarray((166, 138, 78), np.float32) * .58
    damp = grassy & (grain > 1 - np.clip((.28 - h) * 2.2, 0, .6))
    f[damp] = f[damp] * .55 + np.asarray((38, 82, 74), np.float32) * .45
    gy, gx = np.gradient(h)
    ux, uy = flavour.sun()["unit"]
    light = .82 + .34 * h + np.clip((gx * ux + gy * uy) * 34, -.17, .17)
    img[:] = np.clip(f * light[..., None], 0, 255).astype(np.uint8)
