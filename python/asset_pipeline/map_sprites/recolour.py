"""Faction and skin-tone recolours of the class map sheets.

Every class sheet is drawn with exactly its class's 16 colours, one colour per role (class_specs.LETTERS):
the main cloth ramp b B n, the trim g, the skin s S. A faction swaps the cloth ramp and trim for its own; a skin tone
swaps the two skin colours. Everything else (hair, leather, metal, eyes, ink) stays, so a recoloured unit keeps its
class's design and shading exactly. A colour that the class also uses for another role is left alone (white cloth
and the eye whites share ink0), so eyes and blade edges never change.

  python recolour.py <class|all> --faction blue --skin deep [--src game|classes] [--out DIR]
  python recolour.py demo        -> classes/recolour_demo.png (one class in every faction and skin)

In code: recolour(rgba, key, faction=None, skin=None) -> rgba. FACTIONS and SKINS hold the colour choices.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

import class_specs as cs
import common as cm

ROOT = cm.OUT / "classes"
GAME = cm.PY / "graphics" / "map_units"
M = cm.MASTER

# faction -> cloth ramp (light, base, dark) + trim, all from the master palette
FACTIONS = {
    "blue": (M["cerulean"][1], M["cerulean"][2], M["cerulean"][4], M["gold"][1]),
    "red": (M["ember"][1], M["ember"][2], M["ember"][4], M["gold"][1]),
    "green": (M["jade"][1], M["jade"][2], M["jade"][4], M["gold"][1]),
    "gold": (M["gold"][1], M["gold"][2], M["umber"][3], M["ink"][0]),
    "purple": (M["plum"][0], M["plum"][2], M["plum"][4], M["gold"][1]),
    "grey": (M["ink"][2], M["ink"][3], M["ink"][5], M["ember"][1]),
}
# skin tone -> (light, shade)
SKINS = {
    "light": (M["skin_fair"][0], M["skin_fair"][1]),
    "fair": (M["skin_fair"][1], M["skin_fair"][2]),
    "tan": (M["skin_deep"][0], M["skin_deep"][1]),
    "deep": (M["skin_deep"][1], M["skin_deep"][2]),
}
CLOTH, SKIN = "bBn", "sS"


def roles(key):
    """role letter -> hex of a class's palette"""
    if key == "cavalier":                                        # method F's palette: same roles, its own letters
        hexes = cm.palette_hex()
        hexes[12] = M["umber"][4]
        return dict(zip("sShHjbBnmMdgUwko", hexes))
    return dict(zip(cs.LETTERS, json.loads((ROOT / key / "palette.json").read_text())))


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mapping(key, faction=None, skin=None):
    """{old rgb: new rgb} for the roles that change"""
    r = roles(key)
    owners = {}
    for letter, h in r.items():
        owners.setdefault(h.upper(), set()).add(letter)
    swap = {}
    if faction:
        swap.update(zip(CLOTH + "g", FACTIONS[faction]))
    if skin:
        swap.update(zip(SKIN, SKINS[skin]))
    out = {}
    for letter, new in swap.items():
        old = r[letter].upper()
        mine = set(CLOTH + "g") if letter in CLOTH + "g" else set(SKIN)
        if owners[old] <= mine:                                  # never a colour another role also uses
            out[rgb(old)] = rgb(new)
    return out


def recolour(rgba, key, faction=None, skin=None):
    a = np.array(rgba, copy=True)
    src = a.copy()
    for old, new in mapping(key, faction, skin).items():
        a[(src[..., :3] == old).all(-1) & (src[..., 3] > 0), :3] = new
    return a


def sheet(key, src="classes"):
    folder = GAME if src == "game" else ROOT / key
    return np.array(Image.open(folder / f"{key}.png").convert("RGBA"))


def demo(key="soldier"):
    """one class: a row per faction, a column per skin tone, idle frame 0 at 6x on grass"""
    at = json.loads((ROOT / key / f"{key}.json").read_text())
    x, y, w, h = at["idle_down_0"]
    base = sheet(key)
    S = 6
    im = Image.new("RGBA", ((len(SKINS) + 1) * 33 * S, len(FACTIONS) * 33 * S), (40, 44, 52, 255))
    for r, fac in enumerate(FACTIONS):
        for c, sk in enumerate([None] + list(SKINS)):
            cell = recolour(base, key, fac, sk)[y:y + h, x:x + w]
            t = Image.new("RGBA", (32, 32), (90, 130, 80, 255))
            t.alpha_composite(Image.fromarray(cell))
            im.paste(t.resize((32 * S, 32 * S), 0), (c * 33 * S, r * 33 * S))
    out = ROOT / "recolour_demo.png"
    im.save(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key")
    ap.add_argument("--faction", choices=list(FACTIONS))
    ap.add_argument("--skin", choices=list(SKINS))
    ap.add_argument("--src", choices=("classes", "game"), default="classes")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    if args.key == "demo":
        print(demo())
        return
    keys = [s.key for s in cs.SPECS] if args.key == "all" else [args.key]
    out = args.out or (GAME / "recoloured")
    out.mkdir(parents=True, exist_ok=True)
    for key in keys:
        name = "_".join([key] + [v for v in (args.faction, args.skin) if v])
        Image.fromarray(recolour(sheet(key, args.src), key, args.faction, args.skin)).save(out / f"{name}.png")
        print(out / f"{name}.png")


if __name__ == "__main__":
    main()
