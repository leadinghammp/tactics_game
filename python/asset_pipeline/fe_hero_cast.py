#!/usr/bin/env python3
"""fe_hero_cast.py - 32 characters derived from the hand-drawn hero portrait (fe_hero.py).

Everything starts from the hero's explicit pixel rows. A character differs by pixel-level edits only:
  face shape   rows widened or narrowed one pixel at a time at the contour
  features     hand-drawn replacement blocks for eyes, brows, nose, mouth, ear (rows, same format as the hero)
  hair         recolour; bangs, long, ponytail, bun, curly, spiky, bald, hat, helmet, hood overlays
               (overlays never overwrite the face; they are drawn around it)
  beard/gear   overlays and per-pixel accessory lists
  outfit       hero cloak recoloured, or one of the alternative shoulder/collar sets
  palette      fresh ramps per character; half the cast is mirrored to face left
Usage: python fe_hero_cast.py <out_dir> [name ...]
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_pixel as fx            # noqa: E402
import fe_hero as hero           # noqa: E402
import fe_pixel_cast as old      # noqa: E402  (beards, palette helper)
import fe_parts as parts         # noqa: E402  (redrawn hair, headgear, outfits)
from fe_pixel import Canvas      # noqa: E402

W, H = 96, 80

# ============================================================================================ edit helpers
def rows_to_canvas(rows):
    cv, _ = hero.to_canvas(rows)
    return cv


def apply_rows(cv, rows):
    """Hand-drawn replacement block: pixels from rows overwrite the canvas ('~' erases)."""
    for y, segs in rows:
        for x0, tok in segs:
            for i, ch in enumerate(hero.expand(tok)):
                if ch == ".":
                    continue
                if ch == "~":
                    cv.px.pop((x0 + i, y), None)
                    continue
                slot, tone = hero.LEGEND[ch]
                cv.put(x0 + i, y, slot, tone)


def R(y, *segs):
    return hero.R(y, *segs)


def face_run(cv, y):
    """x extent of the contiguous skin run through the face centre at row y (None if absent)."""
    x = 57
    if cv.px.get((x, y), ("", 0))[0] != "S":
        return None
    xl = x
    while cv.px.get((xl - 1, y), ("", 0))[0] == "S":
        xl -= 1
    xr = x
    while cv.px.get((xr + 1, y), ("", 0))[0] == "S":
        xr += 1
    return xl, xr


def widen(cv, y0, y1, left=1, right=1):
    for y in range(y0, y1 + 1):
        run = face_run(cv, y)
        if not run:
            continue
        xl, xr = run
        for k in range(left):
            cv.put(xl - 1 - k, y, "S", cv.px[(xl, y)][1])
            cv.put(xl - k, y, "S", min(cv.px[(xl + 1, y)][1], 3) if k == 0 else cv.px[(xl, y)][1])
        for k in range(right):
            cv.put(xr + 1 + k, y, "S", cv.px[(xr, y)][1])
            cv.put(xr + k, y, "S", cv.px[(xr - 1, y)][1])


def narrow(cv, y0, y1, left=1, right=1):
    for y in range(y0, y1 + 1):
        for _ in range(left):
            run = face_run(cv, y)
            if not run:
                break
            xl, xr = run
            if xr - xl < 12:
                break
            contour = cv.px[(xl, y)]
            behind = cv.px.get((xl - 1, y))
            cv.px[(xl, y)] = behind if behind else ("K", 2)
            cv.put(xl + 1, y, *contour)
        for _ in range(right):
            run = face_run(cv, y)
            if not run:
                break
            xl, xr = run
            if xr - xl < 12:
                break
            contour = cv.px[(xr, y)]
            cv.px.pop((xr, y), None)
            cv.put(xr - 1, y, *contour)


def merge(base, fn, protect):
    tmp = Canvas()
    fn(tmp)
    for (x, y), v in tmp.px.items():
        cur = base.px.get((x, y))
        if cur is not None and protect(cur, x, y):
            continue
        base.px[(x, y)] = v


def protect_face(cur, x, y):
    return cur[0] in ("E", "L") or (cur[0] == "S" and y < 60)


def protect_face_lower_ok(cur, x, y):
    return cur[0] in ("E", "L") or (cur[0] == "S" and y < 44)


def erase_slot(cv, slot, y0=0, y1=H):
    for k in [k for k, v in cv.px.items() if v[0] == slot and y0 <= k[1] < y1]:
        del cv.px[k]


# ============================================================================================ feature blocks
EYE_NEAR = {
    "big": [R(30, 48, "2XXXXX21"), R(31, 48, "3Yuvvvw32"), R(32, 48, "34YwwwW21"), R(33, 48, "23422221"), R(34, 48, "1111111")],
    "sharp": [R(30, 48, "211112XX"), R(31, 48, "34XXXX432"), R(32, 48, "345Yuvv31"), R(33, 48, "2345Yw21")],
    "sleepy": [R(31, 48, "34XXXXXX2"), R(32, 48, "34Yuvv431"), R(33, 48, "23432221")],
    "closed": [R(31, 48, "345444432"), R(32, 48, "34YXXXY31"), R(33, 48, "23433321")],
}
EYE_FAR = {
    "big": [R(30, 63, "1XXXX4"), R(31, 63, "3Yuvvw46"), R(32, 63, "34YwwW46"), R(33, 63, "33222346")],
    "sharp": [R(30, 63, "1233XX"), R(31, 63, "23XXX4"), R(32, 63, "24Yuvv46"), R(33, 63, "345Yw346")],
    "sleepy": [R(32, 63, "2XXXXX46"), R(33, 63, "3Yuv4346")],
    "closed": [R(32, 63, "3YXXXY46"), R(33, 63, "34333346")],
}
BROW = {
    "flat": [R(28, 49, "111111"), R(29, 48, "31455542"), R(29, 62, "1455543")],
    "thick": [R(28, 49, "355553"), R(29, 48, "31455553"), R(29, 62, "1455553")],
    "angry": [R(28, 49, "455311"), R(29, 48, "31224554"), R(29, 62, "1124553"), R(30, 63, "455334")],
}
NOSE = {
    "long": [R(40, 57, "0001100"), R(41, 57, "0001200"), R(42, 57, "0023200"), R(43, 57, "0234430"), R(44, 57, "0134540"), R(45, 57, "0011200")],
    "button": [R(40, 57, "0000000"), R(41, 57, "0001100"), R(42, 57, "0023200"), R(43, 57, "0134430"), R(44, 57, "0011200"), R(45, 57, "0000000")],
    "broad": [R(41, 57, "0023200"), R(42, 57, "0344430"), R(43, 57, "1345431"), R(44, 57, "0123210"), R(45, 57, "0000000")],
}
MOUTH = {
    "smile": [R(48, 56, "0300030"), R(49, 56, "0135530"), R(50, 56, "0011100"), R(51, 56, "1111000")],
    "frown": [R(48, 56, "0000000"), R(49, 56, "0355530"), R(50, 56, "0400040"), R(51, 56, "1111000")],
    "small": [R(49, 56, "0035300"), R(50, 56, "0001100"), R(51, 56, "1111000")],
    "open": [R(48, 56, "0355530"), R(49, 56, "0566650"), R(50, 56, "0455540"), R(51, 56, "1111000")],
}
EAR_POINTED = [R(25, 41, "3"), R(26, 40, "31"), R(27, 40, "312"), R(28, 39, "3112")]
BANGS = [R(25, 53, "cbbbbbbbbd"), R(26, 51, "cbbbbbbbbbbbd"), R(27, 50, "cbbbbbbbbbbbbd"), R(28, 51, "d", 54, "d", 57, "d", 60, "d", 63, "d")]


def bald_dome(cv):
    for (y, xl, xr) in [(8, 48, 60), (9, 45, 63), (10, 43, 65), (11, 42, 67), (12, 41, 68), (13, 40, 69), (14, 40, 70), (15, 39, 71), (16, 39, 71),
                        (17, 38, 72), (18, 38, 72), (19, 38, 72), (20, 38, 72), (21, 38, 72), (22, 38, 72), (23, 38, 72), (24, 40, 72)]:
        for x in range(xl, xr + 1):
            if (x, y) not in cv.px or cv.px[(x, y)][0] == "H":
                cv.put(x, y, "S", 0)
        cv.put(xl, y, "S", 1)
        cv.put(xr, y, "S", 4)
        cv.put(xr - 1, y, "S", 2)
    for (x, y) in [(50, 10), (51, 10), (52, 11), (49, 11), (53, 12)]:
        cv.put(x, y, "S", 0)


# per-pixel accessories on the hero's geometry
def accessories(cv, acc):
    if "freckles" in acc:
        for (x, y) in [(58, 36), (60, 37), (62, 36), (64, 38), (59, 39), (61, 40), (63, 41), (56, 38), (65, 40), (57, 41)]:
            cv.put(x, y, "S", 3)
    if "scar" in acc:
        for i, (x, y) in enumerate([(49, 27), (50, 28), (51, 29), (52, 31), (52, 34), (53, 37), (54, 40), (55, 42)]):
            if cv.px.get((x, y), ("", 0))[0] in ("S",):
                cv.put(x, y, "S", 5)
                cv.put(x - 1, y, "S", 1) if i % 2 == 0 and cv.px.get((x - 1, y), ("", 0))[0] == "S" else None
    if "earring" in acc:
        cv.put(41, 41, "T", 1)
        cv.put(41, 42, "T", 2)
        cv.put(41, 43, "T", 1)
    if "glasses" in acc:
        near = [(x, 28) for x in range(48, 56)] + [(x, 35) for x in range(48, 56)] + [(48, y) for y in range(29, 35)] + [(55, y) for y in range(29, 35)]
        far = [(x, 30) for x in range(62, 69)] + [(x, 36) for x in range(62, 69)] + [(62, y) for y in range(31, 36)] + [(68, y) for y in range(31, 36)]
        for (x, y) in near + far:
            cv.put(x, y, "M", 2)
        for x in range(56, 62):
            cv.put(x, 31, "M", 2)
        for (x, y) in [(48, 28), (49, 28), (62, 30), (63, 30)]:
            cv.put(x, y, "M", 0)
    if "eyepatch" in acc:
        for (y, xl, xr) in [(30, 62, 69), (31, 61, 70), (32, 61, 70), (33, 61, 70), (34, 61, 70), (35, 62, 69), (36, 63, 68)]:
            for x in range(xl, xr + 1):
                cv.put(x, y, "K", 1)
        for (x, y) in [(61, 31), (61, 32), (70, 31), (70, 32), (70, 34)]:
            cv.put(x, y, "K", 3)
        for (x, y) in [(63, 31), (64, 31), (65, 32)]:
            cv.put(x, y, "K", 0)
        for (x, y) in zip(range(61, 44, -1), [31 - (i * 4) // 17 for i in range(17)]):
            cv.put(x, y, "K", 3)
    if "face_paint" in acc:
        for k in range(3):
            for i in range(6):
                cv.put(59 + k * 2 + i // 2, 40 + i, "C", 1 if i % 3 else 2)
    path = [(49, 28), (50, 27), (51, 26), (52, 26), (53, 25), (54, 24), (55, 23), (56, 22), (57, 22), (58, 22), (59, 22), (60, 23), (61, 24), (62, 25), (63, 26)]
    if "circlet" in acc:
        for (x, y) in path:
            cv.put(x, y, "T", 1)
            cv.put(x, y + 1, "T", 2) if cv.px.get((x, y + 1), ("", 0))[0] == "S" else None
        cv.put(57, 22, "C", 1)
        cv.put(58, 22, "C", 2)
    if "headband" in acc:
        for (x, y) in path:
            for dy in (0, 1, 2):
                cv.put(x, y + dy, "C", 1 if dy < 2 else 3)
        for (x, y) in [(44, 33), (43, 34), (42, 35), (41, 36), (43, 35), (42, 36), (41, 37), (40, 38)]:
            cv.put(x, y, "C", 1)


# ============================================================================================ build
def build(P):
    cv = rows_to_canvas(hero.ROWS)
    hs = P["hair_style"]
    face = P["face"]
    # ---- face shape, one pixel at the contour per step
    if face == "square":
        widen(cv, 42, 56, 1, 1)
        widen(cv, 51, 56, 1, 1)
    elif face == "narrow":
        narrow(cv, 30, 54, 1, 1)
        narrow(cv, 46, 54, 1, 0)
    elif face == "round":
        widen(cv, 38, 52, 1, 1)
    # ---- features: hand-drawn blocks
    st = P["eye_style"]
    if st in EYE_NEAR:
        apply_rows(cv, EYE_NEAR[st])
        apply_rows(cv, EYE_FAR[st])
    if P["brow"] in BROW:
        apply_rows(cv, BROW[P["brow"]])
    if P["nose"] in NOSE:
        apply_rows(cv, NOSE[P["nose"]])
    if P["mouth"] in MOUTH:
        apply_rows(cv, MOUTH[P["mouth"]])
    if P["ear"] == "pointed":
        apply_rows(cv, EAR_POINTED)
    # ---- hair
    if hs == "high_ponytail":
        merge(cv, parts.high_ponytail, protect_face)
    if hs in ("bald",):
        erase_slot(cv, "H")
        if "helmet" not in P["acc"]:
            skull = [(8, 48, 60), (9, 45, 63), (10, 43, 65), (11, 42, 67), (12, 41, 68), (13, 40, 69), (14, 40, 70), (15, 39, 71), (16, 39, 71)] +                     [(y, 38, 72) for y in range(17, 33)]
            for (y, xl, xr) in skull:
                for x in range(xl, xr + 1):
                    if (x, y) not in cv.px:
                        t = 0
                        if x == xl:
                            t = 1
                        elif x == xr:
                            t = 4
                        elif x == xr - 1:
                            t = 2
                        elif y <= 10:
                            t = 1
                        cv.put(x, y, "S", t)
            for (x, y) in [(50, 10), (51, 10), (52, 11), (49, 11), (53, 12), (54, 12), (50, 12)]:
                cv.put(x, y, "S", 0)
            for x in range(40, 71):                      # a soft shadow where the scalp meets the brow
                if cv.px.get((x, 27), ("", 0)) == ("S", 0):
                    cv.put(x, 27, "S", 1)
    elif hs == "fringe_bangs" or hs == "side_sweep":
        apply_rows(cv, BANGS)
    elif hs == "ponytail":
        merge(cv, parts.ponytail, protect_face)
    elif hs == "bun":
        merge(cv, parts.bun, protect_face)
    elif hs == "curly":
        merge(cv, parts.curly, protect_face)
    elif hs == "spiky":
        merge(cv, parts.spiky, protect_face)
    elif hs in ("long_straight", "long_wavy"):
        merge(cv, lambda t: parts.long_hair(t, hs == "long_wavy"), protect_face)
    elif hs == "hat":
        erase_slot(cv, "H", 0, 20)
        merge(cv, parts.wizard_hat, protect_face)
    if "helmet" in P["acc"]:
        erase_slot(cv, "H", 0, 30)
        merge(cv, parts.helmet, lambda cur, x, y: cur[0] in ("E", "L") or (cur[0] == "S" and y >= 28))
    if P["hair"] in ("black", "darkbrown") and hs not in ("bald", "hat"):
        parts.darken_sheen(cv)
    # ---- beard and accessories
    if P["beard"] != "none":
        merge(cv, lambda t: old.beard(t, P["beard"]), protect_face_lower_ok)
    accessories(cv, [a for a in P["acc"] if a != "helmet"])
    # age lines
    if P["age"] >= 1:
        for (x, y) in [(60, 42), (61, 43), (62, 44), (62, 45)]:
            if cv.px.get((x, y), ("", 0))[0] == "S":
                cv.put(x, y, "S", 3)
    if P["age"] >= 2:
        for (x, y) in [(55, 26), (56, 26), (57, 26), (62, 27), (63, 27), (67, 35), (67, 36), (50, 36), (51, 36), (52, 36)]:
            if cv.px.get((x, y), ("", 0))[0] == "S":
                cv.put(x, y, "S", 3)
    # ---- outfit: keep the hero's shoulders, change the neckline / strap / collar / fur / plates
    parts.outfit(cv, P["outfit"])
    return cv


def blush(cv):
    """Cheek blush: the portrait pack paints a warm patch under each eye. One pink pixel with warm neighbours per cheek."""
    for (x, y) in [(51, 37), (64, 37)]:
        if cv.px.get((x, y), ("", 0))[0] == "S":
            cv.px[(x, y)] = ("P", 0)
    for (x, y) in [(50, 37), (52, 37), (51, 38), (63, 37), (65, 37), (64, 38)]:
        if cv.px.get((x, y), ("", 0))[0] == "S" and cv.px[(x, y)][1] <= 2:
            cv.px[(x, y)] = ("S", 3)


def sel_out(im, cv, strength=0.58, tint=(46, 22, 36)):
    """Selective outline: each silhouette-edge pixel becomes a darker, warm-tinted version of its own colour
    (both reference portrait sets outline in a coloured dark, never black). Frame borders are not silhouette edges."""
    out = im.copy()
    px, src = out.load(), im.load()
    keys = set(cv.px)
    for (x, y) in keys:
        edge = False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in keys:
                edge = True
                break
        if edge:
            r, g, b = src[x, y]
            px[x, y] = tuple(int(c * (1 - strength) + t * strength * 0.8) for c, t in zip((r, g, b), tint))
    return out


def render(P):
    cv = build(P)
    pal = old.full_palette(P)
    blush(cv)
    im = fx.render(cv, pal)
    im = sel_out(im, cv)
    if P.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


def main(argv):
    out = Path(argv[0]) if argv else Path(".")
    names = [n.lower() for n in argv[1:]]
    out.mkdir(parents=True, exist_ok=True)
    chars = [c for c in old.ROSTER if not names or c["name"].lower() in names]
    BG = (62, 54, 80)
    F = ImageFont.truetype("arial.ttf", 13)
    cols, K = 8, 3
    rows = (len(chars) + cols - 1) // cols
    cw, ch = W * K + 8, H * K + 22
    sheet = Image.new("RGB", (cols * cw + 8, rows * ch + 8), (30, 26, 44))
    d = ImageDraw.Draw(sheet)
    meta = {}
    for i, P in enumerate(chars):
        P = dict(P)
        if P["eye_style"] == "droop":
            P["eye_style"] = "normal"
        if P["brow"] == "arch":
            P["brow"] = "arch"
        im = render(P)
        n = len({c for c in im.getdata()} - {BG})
        save_png(im, out / f"{i + 1:02d}_{P['name'].lower()}.png")
        sheet.paste(im.resize((W * K, H * K), Image.NEAREST), (8 + (i % cols) * cw, 8 + (i // cols) * ch))
        d.text((10 + (i % cols) * cw, 8 + (i // cols) * ch + H * K + 3), f"{P['name']} - {P['role']}", fill=(235, 235, 235), font=F)
        meta[P["name"]] = dict(role=P["role"], colours=n, params={k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()})
        print(f"{i + 1:2d} {P['name']:8s} {P['role']:14s} {n} colours")
    (out / "cast.json").write_text(json.dumps(meta, indent=1))
    save_png(sheet, out / "cast_sheet_3x.png")
    print("sheet:", out / "cast_sheet_3x.png")


if __name__ == "__main__":
    main(sys.argv[1:])
