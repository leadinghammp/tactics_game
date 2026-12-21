"""
One master tilesheet for the whole campaign: graphics/tilesets/master.png + master.json.

    python -m campaign.mastersheet

The renderer (campaign.render, campaign.flavour) reads every pixel it places from this sheet. It is assembled from the
per-biome sheets tilegen writes (each distinct tile stored once, shared by every biome that uses it), the rd-flow-64 materials below and the rd-flow-64 surfaces and props, so
after changing any of those, run this to rebuild it.

master.json
  biomes.<biome>   textures / objects / heights / widths / darker, as in the biome json, with coordinates in master.png
  surfaces.<name>  [x, y] of a seamless 128x128 ground cover (leaves, heather, meadow, boards, carpet, rooftile, brickpave)
  props.<name>     [[x, y, w, h], ...] variants of a set-dressing prop, with alpha
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image

from campaign import cliffs, flavour
from campaign.flavour import nature
from campaign.render import TILESETS

# open turf where the tilegen ramp reads as red earth or blue-grey rather than grass
TURF = {"crimson": (146, 140, 78), "heights": (112, 134, 92), "coast": (128, 156, 98)}


def _turf(tex: np.ndarray, colour) -> np.ndarray:
    lum = tex.astype(np.float32).mean(-1, keepdims=True)
    k = 1 + (lum / float(lum.mean()) - 1) * .9
    out = np.asarray(colour, np.float32) * np.clip(k, .7, 1.3)
    return (np.clip(out, 0, 255) // 6 * 6).astype(np.uint8)


# other grounds whose tilegen ramp is the wrong material for the place
MATERIAL = {
    "crimson": {"sand": (198, 170, 122)},
    "city": {"wall_face": (172, 148, 110), "wall_top": (190, 168, 130)},
    "heights": {"road": (146, 122, 96), "field": (146, 140, 96)},
    "riverlands": {"bog": (92, 102, 66), "sand": (184, 166, 128)}, "frontier": {"bog": (100, 100, 64)}, "thornwick": {"bog": (116, 106, 64), "field": (140, 114, 72)},
    "darkwood": {"bog": (80, 94, 66), "field": (66, 112, 92)}, "fen": {"bog": (98, 98, 62), "field": (136, 134, 78)},
    "coast": {"bog": (110, 118, 84), "sand": (212, 188, 138), "road": (172, 144, 104)},
}


SURFACES = ("meadow", "boards", "carpet", "rooftile", "brickpave")
# still in the tilegen sheets but no longer drawn: cliffs come from campaign.cliffs, walls from the wall textures,
# mountains and hills from campaign.landforms, stairs from the fitted stairs_f / stairs_s sprites, houses from house_L/R/F/W
UNUSED_TEXTURES = {"cliff_top", "cliff_face", "lip"}
UNUSED_OBJECTS = {"mountain", "hill", "cliff_top", "cliff_face", "wall_top", "wall_face", "stairs", "house"}


def build() -> None:
    biomes = sorted(p.stem for p in TILESETS.glob("*.json") if p.stem != "master")
    sheets = {b: np.asarray(Image.open(TILESETS / f"{b}.png").convert("RGBA")).copy() for b in biomes}
    index = {b: json.loads((TILESETS / f"{b}.json").read_text()) for b in biomes}
    for b in biomes:
        swaps = {}
        if b in TURF:
            x, y = index[b]["textures"]["plain"]
            swaps["plain"] = _turf(sheets[b][y:y + 128, x:x + 128, :3], TURF[b])
        for name, colour in MATERIAL.get(b, {}).items():
            x, y = index[b]["textures"][name]
            swaps[name] = _turf(sheets[b][y:y + 128, x:x + 128, :3], colour)
        def now(name):
            x, y = index[b]["textures"][name]
            return swaps.get(name, sheets[b][y:y + 128, x:x + 128, :3])
        # rd-flow-64 materials, each held to the average colour the biome already uses for that surface
        swaps["floor"] = _match(floor(), floor_of(b))
        if "bog" in index[b]["textures"]:
            swaps["bog"] = _toned(peat(), now("bog"))
        for name, make in (("wall_top", walltop), ("wall_face", wallface), ("shallows", ford)):
            if name.startswith("wall") and b in TIMBER:
                continue
            if name == "shallows" and b in ("city", "keep"):
                swaps[name] = now("water").copy()          # a basin or a cistern has no stream bed
                continue
            if name in index[b]["textures"]:
                swaps[name] = _match(make(), now(name))
        swaps["road"] = cobbles() if b == "city" else _match(dirt(), now("road"))
        for name, tex in swaps.items():
            x, y = index[b]["textures"][name]
            sheets[b][y:y + 128, x:x + 128, :3] = tex
            sheets[b][y:y + 128, x:x + 128, 3] = 255
            for c in np.unique(tex.reshape(-1, 3), axis=0):
                index[b]["darker"].setdefault("#%02x%02x%02x" % tuple(c), "#%02x%02x%02x" % tuple((c * .74).astype(int)))

    packer = _Packer()
    master = {"tile": 32, "biomes": {}, "surfaces": {}, "props": {}}
    for b in biomes:
        ix = index[b]
        entry = {k: v for k, v in ix.items() if k not in ("textures", "objects")}
        entry["textures"], entry["objects"] = {}, {}
        master["biomes"][b] = entry
    # grounds and other 128 px materials first, the same material from every biome side by side
    for name in dict.fromkeys(n for b in biomes for n in index[b]["textures"]):
        if name in UNUSED_TEXTURES:
            continue
        kept = []                                   # (look, texture): one per visibly different version
        for b in biomes:
            if name in index[b]["textures"]:
                x, y = index[b]["textures"][name]
                tex = sheets[b][y:y + 128, x:x + 128]
                look = _look(tex)
                same = next((t for l, t in kept if np.abs(l - look).max() < SAME_LOOK), None)
                if same is None:
                    kept.append((look, tex))
                    same = tex
                else:                               # shadows look colours up by value, so carry them over
                    have = {k.lower() for k in index[b]["darker"]}
                    for c in np.unique(same[..., :3].reshape(-1, 3), axis=0):
                        key = "#%02x%02x%02x" % tuple(c)
                        if key not in have:
                            master["biomes"][b]["darker"][key] = "#%02x%02x%02x" % tuple((c * .74).astype(int))
                master["biomes"][b]["textures"][name] = packer.add(same)
    for name in (*SURFACES, *MATERIALS, *FIELDS):
        tex = FIELDS[name]() if name in FIELDS else material(name) if name in MATERIALS else flavour.build_texture(name)
        master["surfaces"][name] = packer.add(np.dstack([tex, np.full(tex.shape[:2], 255, np.uint8)]))
    packer.new_row()
    for name in dict.fromkeys(n for b in biomes for n in index[b]["objects"]):
        if name in UNUSED_OBJECTS:
            continue
        for b in biomes:
            ix = index[b]
            if name not in ix["objects"]:
                continue
            h, w = ix.get("heights", {}).get(name, 32), ix.get("widths", {}).get(name, 32)
            master["biomes"][b]["objects"][name] = [packer.add(sheets[b][y:y + h, x:x + w]) for x, y in ix["objects"][name]]
    for name in flavour.HEIGHT:
        master["props"][name] = [packer.add(spr) + [spr.shape[1], spr.shape[0]] for spr in flavour.build_sprites(name)]

    out = packer.image()
    Image.fromarray(out, "RGBA").save(TILESETS / "master.png")
    (TILESETS / "master.json").write_text(json.dumps(master, indent=1))
    print(f"master.png {out.shape[1]}x{out.shape[0]}: {len(packer.seen)} unique images for {packer.asked} references")


SAME_LOOK = 14


TIMBER = {"fen", "crimson"}          # their walls are palisades (tiles/structures.py WALL_KIND)


def _match(new: np.ndarray, like: np.ndarray) -> np.ndarray:
    """new, with its average colour moved to that of like."""
    f = new.astype(np.float32)
    want = like[..., :3].astype(np.float32).reshape(-1, 3).mean(0)
    k = want / np.maximum(f.reshape(-1, 3).mean(0), 1)
    k = np.clip(k, k.mean() * .84, k.mean() * 1.19)      # brightness moves freely, hue only so far
    return np.clip(f * k, 0, 255).astype(np.uint8)


def _toned(new: np.ndarray, like: np.ndarray) -> np.ndarray:
    """new's light and dark only, in the colour of like: for materials whose own hues are wrong for the place."""
    lum = new.astype(np.float32).mean(-1, keepdims=True)
    want = like[..., :3].astype(np.float32).reshape(-1, 3).mean(0)
    return np.clip(want * (1 + (lum / float(lum.mean()) - 1) * .5), 0, 255).astype(np.uint8)


def _mosaic(asset: str, seeds) -> np.ndarray:
    """Four candidates laid as quarters, for materials made of whole stones or whole rows."""
    a, b, c, d = _candidates(asset, seeds)
    return _grade(np.vstack([np.hstack([a, b]), np.hstack([c, d])]))


def floor() -> np.ndarray:
    return _mosaic("floor_stone", [1, 2, 5, 6])


def walltop() -> np.ndarray:
    return _mosaic("walltop", [2, 3, 4, 6])


def wallface() -> np.ndarray:
    return _mosaic("wallface", [2, 3, 5, 6])


def dirt() -> np.ndarray:
    srcs = tuple(np.pad(a[4:-4, 4:-4], ((4, 4), (4, 4), (0, 0)), mode="reflect") for a in _candidates("dirt", None))
    tex = _grade(nature.quilt(srcs, 5)).astype(np.float32)
    mean = tex.reshape(-1, 3).mean(0)
    return (mean + (tex - mean) * .42).astype(np.uint8)


def peat() -> np.ndarray:
    return _grade(nature.quilt(tuple(_candidates("peat", [1, 2, 3, 4])), 6))


def ford() -> np.ndarray:
    table = _steps(("umber 1", "slate 1"), ("umber 2", "slate 2"))
    srcs = tuple(nature.recolour(a, table) for a in _candidates("ford", [2, 3, 4, 5]))
    tex = _grade(nature.quilt(srcs, 7)).astype(np.float32)
    mean = tex.reshape(-1, 3).mean(0)
    return (mean + (tex - mean) * .6).astype(np.uint8)


def _reedbed() -> np.ndarray:
    srcs = tuple(np.pad(a[16:], ((16, 0), (0, 0), (0, 0)), mode="reflect") for a in _candidates("reedbed", [1, 3, 4, 6]))
    return _grade(nature.quilt(srcs, 8))


def _rows(asset: str, seed: int, remap=()) -> np.ndarray:
    a = nature.recolour(_candidates(asset, [seed])[0], _steps(*remap))
    return _grade(np.tile(a, (2, 2, 1)))


# surfaces drawn over several tiles by campaign.landforms
FIELDS = {
    "reedbed": _reedbed,
    "crop_wheat": lambda: _match(_rows("crop_wheat", 3), np.full((1, 1, 3), 1) * np.asarray((190, 156, 80))),
    "crop_green": lambda: _rows("crop_green", 2),
    "crop_plough": lambda: _match(_rows("crop_plough", 2), np.full((1, 1, 3), 1) * np.asarray((138, 98, 68))),
}


def _look(tex: np.ndarray) -> np.ndarray:
    """What a material reads as, ignoring its noise seed: mean colour, contrast and coverage."""
    rgb = tex[..., :3].astype(np.float32).reshape(-1, 3)
    return np.concatenate([rgb.mean(0), [rgb.std(0).mean(), tex[..., 3].mean() / 8]])


def _steps(*pairs) -> dict:
    """Palette remap from ("family step", "family step") pairs, for nature.recolour."""
    def rgb(s):
        fam, i = s.split()
        return nature.MASTER[fam][int(i)]
    return {rgb(a): rgb(b) for a, b in pairs}


def _ramp(fam: str, src, dst, to=None) -> list:
    return [(f"{fam} {a}", f"{to or fam} {b}") for a, b in zip(src, dst)]


def _hex(c) -> tuple:
    return tuple(int(min(max(v, 0), 255)) for v in c)


# the grass colour of each biome, which its hillsides are remapped around
SLOPE_GREEN = {"frontier": (82, 140, 108), "riverlands": (82, 140, 108), "thornwick": (206, 170, 104), "crimson": (138, 132, 74),
               "fen": (82, 140, 108), "darkwood": (58, 116, 100), "heights": (106, 126, 86), "coast": (120, 146, 92),
               "city": (82, 140, 108), "keep": (82, 140, 108)}


def _slope(biome: str, kind: str) -> list:
    steps, gains = ((0, 1, 2), (1.3, 1.14, .98)) if kind == "lit" else ((2, 3, 4), (.9, .76, .64))
    base = SLOPE_GREEN[biome]
    return [(nature.MASTER["jade"][i], _hex(v * g for v in base)) for i, g in zip(steps, gains)]


def _cliff(biome: str, kind: str) -> list:
    ramp = cliffs.ROCK[biome]                                        # five tones, dark to light
    steps, to = {"face": ((1, 2, 3, 4), (3, 2, 1, 0)), "shade": ((1, 2, 3, 4), (2, 1, 0, 0)), "top": ((1, 2, 3), (4, 3, 2))}[kind]
    return [(nature.MASTER["slate"][i], ramp[j]) for i, j in zip(steps, to)]


# per-biome stone for the rd-flow-64 flagstones: remaps of the candidates' own colours
_F = lambda *pairs: _steps(*pairs)
FLOORS = {
    "heights": [("umber 0", "slate 0"), ("ink 2", "ink 3")], "coast": [("ink 3", "ink 2"), ("ink 4", "ink 3"), ("slate 1", "ink 1")],
    "crimson": [("slate 1", "skin_deep 1"), ("ink 3", "skin_deep 0")], "thornwick": [("slate 1", "umber 0"), ("ink 3", "gold 2")],
    "fen": [("umber 0", "umber 1"), ("ink 2", "ink 4")], "darkwood": [("umber 0", "slate 2"), ("ink 2", "ink 4")],
}


def _candidates(asset: str, seeds) -> list:
    paths = sorted((nature.RAW / asset).glob("*.png"), key=lambda p: int(p.stem))
    return [np.asarray(Image.open(p).convert("RGBA")) for p in paths if seeds is None or int(p.stem) in seeds]


def _grade(tex: np.ndarray) -> np.ndarray:
    f = tex[..., :3].astype(np.float32)
    grey = f.mean(-1, keepdims=True)
    g = flavour.GRADE
    return np.clip((grey + (f - grey) * (.5 + g["saturation"] / 2)) * g["value"], 0, 255).astype(np.uint8)


def floor_of(biome: str) -> np.ndarray:
    """Four flagstone candidates laid as quarters, so the stones stay whole."""
    a, b, c, d = (nature.recolour(x, _steps(*FLOORS.get(biome, []))) for x in _candidates("flagstone", [2, 3, 5, 6]))
    return _grade(np.vstack([np.hstack([a, b]), np.hstack([c, d])]))


def cobbles() -> np.ndarray:
    return _grade(nature.quilt(tuple(_candidates("cobble_mixed", [1, 3, 4, 5])), 11))


# Materials for landforms larger than a tile: name -> (rd-flow-64 asset, seeds or None, mirrored, palette remap).
# Each is quilted by nature.quilt into a seamless 128 px field. A mirrored source turns the strokes to run down the east flank.
_S, _U = (0, 1, 2), (0, 1, 2)
MATERIALS = {
    **{f"slope_{b}_{k}": (f"slope_{k}", None, k == "shade", _slope(b, k)) for b in SLOPE_GREEN for k in ("lit", "shade")},
    **{f"cliff_{b}_{k}": ("cliff", [1, 3, 6, 7], False, _cliff(b, k)) for b in cliffs.ROCK for k in ("face", "shade")},
    **{f"clifftop_{b}": ("rockground", None, False, _cliff(b, "top")) for b in cliffs.ROCK},
    "mtn_grey_0": ("rock_shade", [2, 3, 5], True, []),
    "mtn_grey_1": ("rock_lit", None, True, _ramp("slate", _S, (2, 3, 4))),
    "mtn_grey_2": ("rock_lit", None, False, _ramp("slate", _S, (1, 2, 3))),
    "mtn_grey_3": ("rock_lit", None, False, []),
    "mtn_warm_0": ("rock_shade_warm", [1, 2, 3, 5, 6], True, [("umber 4", "umber 3"), ("umber 3", "umber 2"), ("umber 2", "umber 1")]),
    "mtn_warm_1": ("rock_lit_warm", [4, 5, 6], True, _ramp("umber", _U, (1, 2, 3)) + [("gold 3", "umber 0")]),
    "mtn_warm_2": ("rock_lit_warm", [4, 5, 6], False, [("gold 3", "umber 0")]),
    "mtn_warm_3": ("rock_lit_warm", [4, 5, 6], False, [("umber 0", "gold 2"), ("umber 1", "umber 0"), ("umber 2", "umber 1"), ("gold 3", "gold 1")]),
    "mtn_snow_0": ("snow_shade", None, True, [("gale 0", "slate 0"), ("gale 1", "slate 1"), ("gale 2", "slate 2"), ("slate 1", "slate 3")]),
    "mtn_snow_1": ("snow_shade", None, True, [("gale 0", "ink 1"), ("gale 1", "slate 0"), ("gale 2", "slate 1"), ("slate 1", "slate 2")]),
    "mtn_snow_2": ("snow_lit", None, False, []),
}


def material(name: str) -> np.ndarray:
    asset, seeds, mirror, remap = MATERIALS[name]
    table = dict(remap) if remap and not isinstance(remap[0][0], str) else _steps(*remap)
    srcs = tuple(nature.recolour(a[:, ::-1].copy() if mirror else a, table) for a in _candidates(asset, seeds))
    return _grade(nature.quilt(srcs, sum(map(ord, name))))


class _Packer:
    """Shelf packer that stores each distinct image once; adding the same pixels again returns the first position."""

    def __init__(self, width: int = 2304, gap: int = 8):
        self.width, self.gap = width, gap
        self.x = self.y = self.row = 0
        self.seen, self.placed, self.asked = {}, [], 0

    def new_row(self) -> None:
        if self.x:
            self.x, self.y, self.row = 0, self.y + self.row + self.gap, 0

    def add(self, img: np.ndarray) -> list:
        self.asked += 1
        key = (img.shape, img.tobytes())
        if key not in self.seen:
            h, w = img.shape[:2]
            if self.x + w > self.width:
                self.new_row()
            self.seen[key] = (self.x, self.y)
            self.placed.append((self.x, self.y, img))
            self.x += w + self.gap
            self.row = max(self.row, h)
        return list(self.seen[key])

    def image(self) -> np.ndarray:
        out = np.zeros((self.y + self.row, self.width, 4), np.uint8)
        for x, y, img in self.placed:
            out[y:y + img.shape[0], x:x + img.shape[1]] = img
        return out


if __name__ == "__main__":
    build()
