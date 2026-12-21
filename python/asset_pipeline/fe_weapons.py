#!/usr/bin/env python3
"""fe_weapons.py - weapons as their own templates.

Each weapon is a small local-space template: pixels in a frame where x runs along the weapon from pommel/butt to tip and
y runs across it, plus named anchor points: grips (where hands hold it), tip, and for the bow the string anchors. In use a
weapon is placed by its grip: the main grip lands on the unit's near hand and the weapon turns to the direction chosen from
the forearm or the swing. A second grip, for two-handed weapons, tells the painter where the far hand has to reach.
Placement is by inverse mapping, so rotated weapons have no holes. Scale follows the unit's size.

Codes: a b c = steel light/base/shade, t u = gold, w x = wood light/shade, r = cloth, e f g = eye-colour orb, o = outline.
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fe_battle import Part      # noqa: E402

CODE = {"a": ("M", 0), "b": ("M", 1), "c": ("M", 2), "t": ("T", 1), "u": ("T", 2), "w": ("B", 1), "x": ("B", 2), "r": ("C", 1), "s": ("C", 3),
        "e": ("E", 0), "f": ("E", 1), "g": ("E", 3), "k": ("K", 1)}
WEAPONS = {}


def reg(name, D, grips, length, two_handed=False, anchors=None):
    WEAPONS[name] = dict(px=D, grips=grips, length=length, two_handed=two_handed, anchors=anchors or {})


def row(D, x0, x1, y, code):
    for x in range(x0, x1 + 1):
        D[(x, y)] = code


def disc(D, cx, cy, r, codes=("a", "b", "c")):
    for y in range(int(cy - r - 1), int(cy + r + 2)):
        for x in range(int(cx - r - 1), int(cx + r + 2)):
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            if d2 <= r * r:
                D[(x, y)] = codes[0] if (x - cx) + (y - cy) < -r * 0.5 else (codes[2] if (x - cx) + (y - cy) > r * 0.5 else codes[1])


def _build():
    # ---- sword: pommel, grip, crossguard, 3-wide blade tapering to a point
    D = {}
    D[(0, 0)] = "t"; D[(0, 1)] = "u"
    row(D, 1, 4, 0, "w"); row(D, 1, 4, 1, "x")
    for y in range(-2, 4):
        D[(5, y)] = "t" if y in (0, 1) else "u"
    for x in range(6, 15):
        D[(x, -1)] = "a"; D[(x, 0)] = "b"; D[(x, 1)] = "c"
    D[(15, -1)] = "a"; D[(15, 0)] = "b"; D[(16, 0)] = "a"; D[(17, 0)] = "a"
    reg("sword", D, [(2.5, 0.5)], 18)

    # ---- greatsword: long two-handed blade, five wide with a fuller
    D = {}
    D[(0, 0)] = "t"; D[(0, 1)] = "u"
    row(D, 1, 7, 0, "w"); row(D, 1, 7, 1, "x")
    for y in range(-4, 6):
        D[(8, y)] = "t" if y in (0, 1) else "u"
    for x in range(9, 21):
        for y, c in zip(range(-2, 3), "aabcc"):
            D[(x, y)] = c
        D[(x, 0)] = "a" if x % 3 else "b"
    for x, ys in ((21, (-1, 0, 1)), (22, (-1, 0)), (23, (0,)), (24, (0,))):
        for y in ys:
            D[(x, y)] = "a" if y <= 0 else "c"
    reg("greatsword", D, [(3.0, 0.5), (6.0, 0.5)], 25, two_handed=True)

    # ---- dagger
    D = {}
    row(D, 0, 3, 0, "w"); row(D, 0, 3, 1, "x")
    for y in range(-2, 4):
        D[(4, y)] = "t" if y in (0, 1) else "u"
    for x in range(5, 10):
        D[(x, 0)] = "a"; D[(x, 1)] = "c"
    D[(10, 0)] = "a"; D[(11, 0)] = "a"
    reg("dagger", D, [(1.5, 0.5)], 12)

    # ---- axe: shaft with a crescent head on the -y side and a small back spike
    D = {}
    row(D, 0, 16, 0, "w"); row(D, 0, 16, 1, "x")
    for y, (xa, xb) in {-5: (14, 15), -4: (13, 16), -3: (12, 17), -2: (12, 17), -1: (12, 16)}.items():
        for x in range(xa, xb + 1):
            D[(x, y)] = "a" if (x >= xb - 1 or y == -5) else ("b" if y <= -3 else "c")
    for x in (12, 13):
        D[(x, 2)] = "c"
    D[(12, 3)] = "c"
    reg("axe", D, [(3.0, 0.5), (8.0, 0.5)], 18)

    # ---- spear: long shaft, binding, leaf head
    D = {}
    row(D, 0, 26, 0, "w"); row(D, 0, 26, 1, "x")
    D[(25, 0)] = "t"; D[(25, 1)] = "t"; D[(26, 0)] = "t"; D[(26, 1)] = "t"
    for x, ys in ((27, (0, 1)), (28, (-1, 0, 1, 2)), (29, (-1, 0, 1, 2)), (30, (0, 1)), (31, (0,)), (32, (0,))):
        for y in ys:
            D[(x, y)] = "a" if y <= 0 else "c"
        if len(ys) >= 4:
            D[(x, 0)] = "a"; D[(x, 1)] = "b"
    reg("spear", D, [(10.0, 0.5), (15.0, 0.5)], 33)

    # ---- warhammer: heavy block head, two-handed
    D = {}
    row(D, 0, 18, 0, "w"); row(D, 0, 18, 1, "x")
    for x in range(16, 23):
        for y in range(-4, 6):
            D[(x, y)] = "a" if (x == 16 or y <= -3) else ("c" if (x == 22 or y >= 4) else "b")
    reg("hammer", D, [(4.0, 0.5), (9.0, 0.5)], 23, two_handed=True)

    # ---- mace
    D = {}
    row(D, 0, 11, 0, "w"); row(D, 0, 11, 1, "x")
    disc(D, 13.5, 0.5, 3.2)
    for dx, dy in ((17, 0), (17, 1), (13, -4), (14, -4), (13, 5), (14, 5), (10, -2), (10, 3)):
        D[(dx, dy)] = "t"
    reg("mace", D, [(3.0, 0.5)], 18)

    # ---- staff: pole, grip wraps, orb in gold prongs. Eye-colour orb ties it to the unit.
    D = {}
    row(D, 0, 27, 0, "w"); row(D, 0, 27, 1, "x")
    for x in (9, 10, 15, 16):
        D[(x, 0)] = "t"; D[(x, 1)] = "u"
    disc(D, 30, 0.5, 2.6, ("e", "f", "g"))
    for (x, y) in ((27, -2), (28, -3), (29, -3), (28, 3), (29, 4), (27, 3)):
        D[(x, y)] = "t"
    reg("staff", D, [(10.0, 0.5), (16.0, 0.5)], 34)

    # ---- bow: limbs curve forward of the grip; tips hold the string anchors
    D = {}
    for y in range(-11, 12):
        x = int(round(3.3 * (1 - (y / 11.5) ** 2)))
        D[(x, y)] = "w"; D[(x - 1, y)] = "x"
    D[(3, -1)] = "t"; D[(3, 0)] = "t"; D[(3, 1)] = "t"
    reg("bow", D, [(3.0, 0.0)], 4, anchors={"tip_top": (0.0, -11.0), "tip_bot": (0.0, 11.0), "nock": (0.0, 0.0)})

    # ---- shield: round, rim, boss, held at its centre
    D = {}
    for y in range(-7, 8):
        for x in range(-7, 8):
            d = math.hypot(x, y)
            if d <= 6.6:
                D[(x, y)] = "a" if (d > 5.3 and x + y < 0) else ("c" if d > 5.3 else ("r" if d > 2.2 else "a"))
    D[(0, 0)] = "t"; D[(-1, 0)] = "t"; D[(0, -1)] = "t"; D[(1, 0)] = "u"; D[(0, 1)] = "u"
    reg("shield", D, [(0.0, 0.0)], 13)


_build()


def rot(v, deg):
    r = math.radians(deg)
    return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))


def place(kind, hand, angle_deg, scale=1.0, grip=0):
    """Place a weapon with grip number `grip` on `hand`, local +x turned to `angle_deg` (image coordinates, 0 = right,
    90 = down). Returns (Part, anchors) with world positions for grips, tip and any named anchors."""
    w = WEAPONS[kind]
    g = w["grips"][min(grip, len(w["grips"]) - 1)]
    D = w["px"]
    xs = [k[0] for k in D]; ys = [k[1] for k in D]
    reach = int(max(max(abs(x - g[0]) for x in xs), max(abs(y - g[1]) for y in ys)) * scale + 3)
    hx, hy = hand
    part = Part()
    for y in range(int(hy) - reach, int(hy) + reach + 1):
        for x in range(int(hx) - reach, int(hx) + reach + 1):
            lx, ly = rot((x - hx, y - hy), -angle_deg)
            lx, ly = g[0] + lx / scale, g[1] + ly / scale
            c = D.get((int(round(lx)), int(round(ly))))
            if c:
                part.put(x, y, *CODE[c])

    def world(p):
        wx, wy = rot(((p[0] - g[0]) * scale, (p[1] - g[1]) * scale), angle_deg)
        return (hx + wx, hy + wy)
    anchors = {"grips": [world(q) for q in w["grips"]], "tip": world((w["length"], 0.5)), "two_handed": w["two_handed"]}
    for k, q in w["anchors"].items():
        anchors[k] = world(q)
    return part, anchors


def preview(path):
    """Sheet of every weapon template: local orientation with its grips marked, then placed at three angles."""
    from PIL import Image, ImageDraw, ImageFont
    import fe_battle as fb
    import fe_mannequin as mq
    pal = mq.shifted_palette(fb.HERO_PARAMS)
    K = 5
    names = list(WEAPONS)
    cell = 56
    sheet = Image.new("RGB", (cell * K * 4 + 8, (cell * K // 2 + 20) * len(names) + 8), (62, 54, 80))
    d = ImageDraw.Draw(sheet)
    F = ImageFont.truetype("arial.ttf", 13)
    for r, nm in enumerate(names):
        y0 = 4 + r * (cell * K // 2 + 20)
        d.text((6, y0), f"{nm}  (grips: {WEAPONS[nm]['grips']}, two-handed: {WEAPONS[nm]['two_handed']})", fill=(255, 255, 120), font=F)
        for c, ang in enumerate((0, -35, 35, 90)):
            im = Image.new("RGBA", (cell, cell // 2 + 8), (0, 0, 0, 0))
            px = im.load()
            part, an = place(nm, (14, cell // 4 + 4), ang)
            for (x, y), (slot, tone) in part.px.items():
                if 0 <= x < im.width and 0 <= y < im.height:
                    px[x, y] = tuple(mq.colour(slot, tone, pal)) + (255,)
            hx, hy = 14, cell // 4 + 4
            if 0 <= hx < im.width and 0 <= hy < im.height:
                px[hx, hy] = (255, 0, 255, 255)                 # the hand, where grip 1 lands
            g2 = an["grips"][1] if len(an["grips"]) > 1 else None
            if g2 and 0 <= int(g2[0]) < im.width and 0 <= int(g2[1]) < im.height:
                px[int(g2[0]), int(g2[1])] = (0, 255, 255, 255)   # second grip
            bg = Image.new("RGBA", im.size, (62, 54, 80, 255))
            bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB").resize((im.width * K, im.height * K), Image.NEAREST), (4 + c * cell * K, y0 + 18))
    save_png(sheet, path)


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "weapon_templates.png")
    print("ok")
