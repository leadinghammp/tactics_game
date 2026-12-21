#!/usr/bin/env python3
"""fe_hero.py - ONE complete portrait drawn as explicit pixel rows (no shapes, masks or stamps).

Every row of the 96x80 mug grid is listed as segments (x0, tokens...). A token is either literal pixel
characters ("cbbde") or a run ("12x0" = twelve '0' pixels). Rows were planned against the reference's
pixel dump (face turned right, light from the upper left) but every tone choice is original.

Pixel alphabet
  .  empty
  0-6   skin tones, 0 lightest ... 6 darkest
  a-f   hair tones: a highlight, b base, c edge-mid, d shade, e dark strand, f darkest
  p q r s t   cloth tones: p light, q base, r mid, s dark
  N k l m o   second garment (collar / tunic): N lightest, k base, l mid, m dark, o darkest
  J G H I     trim tones: J lightest, G light, H mid, I dark
  u v w W     iris tones, light to darkest;  X Y   lid line / darkest accent

Usage: python fe_hero.py <out.png> [ref_dir]     (with ref_dir: mine beside the reference on the same grid)
"""
from __future__ import annotations
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fe_pixel as fx  # noqa: E402

W, H = 96, 80

LEGEND = {}
for i in range(7):
    LEGEND[str(i)] = ("S", i)
for i, ch in enumerate("abcdef"):
    LEGEND[ch] = ("H", i)
for i, ch in enumerate("pqrst"):
    LEGEND[ch] = ("C", i)
for i, ch in enumerate("NklmO"):
    LEGEND[ch] = ("K", i)
for i, ch in enumerate("JGHI"):
    LEGEND[ch] = ("T", i)
for i, ch in enumerate("uvwW"):
    LEGEND[ch] = ("E", i)
for i, ch in enumerate("XY"):
    LEGEND[ch] = ("L", i)


def R(y, *segs):
    return (y, list(zip(segs[0::2], segs[1::2])))


def expand(tokens):
    out = []
    for t in tokens if isinstance(tokens, (list, tuple)) else tokens.split():
        m = re.fullmatch(r"(\d+)x(.)", t)
        out.append(m.group(2) * int(m.group(1)) if m else t)
    return "".join(out)


# =====================================================================================================
# THE PORTRAIT
# =====================================================================================================
ROWS = [
    # ------------------------------------------------------------------ crown (hair only)
    R(5, 50, "cb 6xa bbd"),
    R(6, 46, "cbb 10xa bbb cd"),
    R(7, 43, "cbde 14xa bbbcd"),
    R(8, 41, "cbbde 17xa bbbcd"),
    R(9, 39, "cbbbde 20xa de bcd"),
    R(10, 37, "c 5xb de 20xa de bbcd"),
    R(11, 36, "c 4xb cde 22xa de bbcd"),
    R(12, 35, "c 5xb cde 22xa de bbbcd"),
    R(13, 34, "c 5xb cde 23xa de 4xb cd"),
    R(14, 33, "c 7xb cd 23xa b de 3xb cd"),
    R(15, 33, "c 8xb cd 20xa 3xb de 3xa bcd"),
    R(16, 32, "c 13xb 15xa 6xb de aa bb cd"),
    R(17, 32, "c 10xb cde ab 10xa 9xb dea 4xb cd"),
    R(18, 31, "c 10xb cdea 6xb dea 14xb 4xa bcd"),
    R(19, 31, "c 9xb cdea 6xb dea 15xb 4xa bcd"),
    R(20, 31, "c 9xb cdea 5xb dea 17xb 4xa bcd"),
    # ------------------------------------------------------------------ forehead and fringe
    R(21, 30, "c 9xb cdea 4xb cdea 19xb dea bcd"),
    R(22, 30, "c 8xb cdea 4xb cdea 4xb d", 56, "0000", 60, "d 10xb dea bcd"),
    R(23, 30, "c 8xb cdea 4xb cdea 3xb d", 55, "111111", 61, "d 9xb dea bcd"),
    R(24, 30, "c 7xb cdea 4xb cdea 3xb d", 54, "11111111", 62, "dd 7xb dea bcd"),
    R(25, 30, "c 7xb cdea 3xb cdea 3xb d", 53, "21 6x0 12", 63, "d 8xb dea cd"),
    R(26, 30, "c 6xb cdea 4xb cdea b d", 51, "21 9x0 12", 64, "8xb dea cd"),
    R(27, 30, "c 5xb cdea 4xb cdea b d", 50, "21 10x0 12", 64, "5xd 3xb dea cd"),
    R(28, 30, "c 5xb cdea 4xb cdea d", 49, "245542 12x0 13", 69, "3xb dea cd"),
    R(29, 30, "c 5xb cde", 39, "2112", 43, "4xb d", 48, "31245542 6x0 1245543", 69, "3xb cdead"),
    R(30, 30, "c 4xb cde", 38, "210013", 44, "bd", 46, "4321111221 7x0 123334", 69, "3xb cdead"),
    # ------------------------------------------------------------------ eyes, ear
    R(31, 30, "c 4xb cde", 38, "313423", 44, "d", 45, "432345XXX432 6x0 123443", 69, "dd b cdead"),
    R(32, 31, "cbbbcde", 38, "314533", 44, "321234Yuvvv31 6x0 2XXXX346", 71, "bcdead"),
    R(33, 31, "cbbbcde", 38, "314642", 44, "2111234Yww21 7x0 3Yuvw346", 71, "bcdead"),
    R(34, 31, "cbbbcde", 38, "323541", 44, "21011111221 8x0 11223246", 71, "bcdead"),
    R(35, 32, "cbbbde", 38, "422431", 44, "2111 18x0 111136", 72, "cdead"),
    R(36, 32, "c 4xb dd", 39, "42321", 44, "2111 18x0 111136", 72, "cdead"),
    R(37, 33, "c 3xb dd", 39, "42211", 44, "2111 18x0 1111136", 73, "dead"),
    R(38, 33, "c 4xb dd", 40, "4211", 44, "2111 18x0 1111136", 73, "de"),
    R(39, 34, "c 3xb dd", 40, "5322", 44, "2111 18x0 111136", 72, "cdd"),
    R(40, 34, "c 4xb dd", 41, "532", 44, "2111 12x0 11 4x0 111136", 72, "cd"),
    # ------------------------------------------------------------------ nose, cheek, jaw
    R(41, 35, "c 4xb dd", 42, "43", 44, "d", 45, "3111 10x0 232 4x0 111136", 72, "d"),
    R(42, 35, "c 7xb cd", 45, "3111 9x0 23443 2x0 111136", 71, "cd"),
    R(43, 36, "c 7xb cd", 46, "3111 8x0 13454 2x0 111136"),
    R(44, 36, "c 8xb cd", 47, "4311 8x0 112 3x0 11136"),
    R(45, 37, "c 7xb cd", 47, "4311 14x0 11136"),
    R(46, 37, "c 8xb cd", 48, "4311 13x0 1136"),
    R(47, 38, "c 8xb cd", 49, "43111 11x0 1136"),
    R(48, 34, "l 13xk lm", 50, "431111 8x0 1136"),
    R(49, 35, "l 13xk lm", 51, "431111 35543 2x0 1136"),
    R(50, 35, "l 14xk lm", 52, "431111 112 2x0 1136"),
    R(51, 36, "l 14xk lm", 53, "4311111 3x0 1136"),
    R(52, 36, "l 15xk lm", 54, "5411111 2x0 113"),
    R(53, 37, "l 15xk lm", 55, "5641000113"),
    R(54, 37, "l 16xk lm", 56, "56653235"),
    R(55, 38, "l 16xk lm", 57, "665556"),
    R(56, 38, "l 17xk lm", 58, "6666"),
    # ------------------------------------------------------------------ neck, collar, shoulders
    R(57, 28, "r 9xp q", 39, "l 12xk m", 53, "5443333445", 66, "q 9xp s"),
    R(58, 22, "r 18xp qr", 43, "l 4xk HG k m", 52, "54333333445", 64, "lkkm", 68, "q 12xp rs"),
    R(59, 18, "r 24xp qr", 45, "lkkHGm", 51, "543222222345", 63, "lk GH 3xk m", 71, "q 13xp rs"),
    R(60, 14, "r q 23xp 6xq r", 46, "lkkHG", 51, "5432111123345", 64, "lk GH 4xk m", 73, "q 14xp rs"),
    R(61, 11, "r qq 25xp 6xq r", 46, "lkkHG", 51, "5432111112345", 64, "lk GH 5xk m", 74, "q 15xp rs"),
    R(62, 9, "r qq 25xp 8xq r", 46, "lkkkHG", 52, "5432211122345", 65, "lk GH 5xk m", 75, "q 16xp rs"),
    R(63, 8, "r qq 23xp 11xq r", 46, "lkkkHG", 52, "5432222222345", 65, "r", 66, "l GH 5xk m", 75, "q 17xp rs"),
    R(64, 7, "r qq 21xp 14xq r", 46, "5xl HG", 53, "54322GG22345", 65, "rr", 67, "l GH 4xk m", 75, "q 18xp rs"),
    R(65, 6, "r 3xq 17xp 18xq r", 46, "5xl HG", 53, "54322HH122345", 66, "rr", 68, "GH 3xk m", 74, "q 19xp rs"),
    R(66, 6, "r 7xq 17xp 14xq r", 46, "6xl HG", 54, "5432I11223345", 67, "rr", 69, "GHkm", 73, "3xq 17xp 2xq r"),
    R(67, 6, "r 7xq 17xs 14xq r", 46, "6xl HG", 54, "5432qr11223345", 68, "rr", 70, "GHm", 73, "3xq 17xs 2xq r"),
    R(68, 6, "r 38xq r", 46, "7xl HG", 55, "5432211122345", 68, "27xr s"),
    R(69, 6, "r 38xq r", 46, "8xl HG", 56, "54321112345", 67, "28xr s"),
    R(70, 6, "39xr s", 46, "8xl HG", 56, "54321112345", 67, "28xr s"),
    R(71, 6, "39xr s", 46, "9xl HG", 57, "543212345", 66, "29xr s"),
    R(72, 6, "10xr 21xq 8xr s", 46, "10xl HG", 58, "5432345", 65, "30xr s"),
    R(73, 6, "10xr 21xs 8xr s", 46, "12xl", 58, "543345", 64, "31xr s"),
    R(74, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
    R(75, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
    R(76, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
    R(77, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
    R(78, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
    R(79, 6, "39xr s", 46, "9xl m 8xl m", 65, "30xr s"),
]


def to_canvas(rows=ROWS, verbose=False):
    cv = fx.Canvas()
    problems = []
    for y, segs in rows:
        covered = []
        for x0, tok in segs:
            s = expand(tok)
            for i, ch in enumerate(s):
                if ch == ".":
                    continue
                if ch not in LEGEND:
                    problems.append(f"row {y}: unknown pixel {ch!r}")
                    continue
                slot, tone = LEGEND[ch]
                cv.put(x0 + i, y, slot, tone)
            covered.append((x0, x0 + len(s) - 1))
        covered.sort()
        for (a0, a1), (b0, b1) in zip(covered, covered[1:]):
            if b0 <= a1:
                problems.append(f"row {y}: segments overlap at x{b0}..{min(a1, b1)}")
            elif b0 > a1 + 1 and verbose:
                problems.append(f"row {y}: gap x{a1 + 1}..{b0 - 1} (transparent)")
    return cv, problems


HERO_PARAMS = dict(skin="pale", hair="silver", eyes="blue", cloth="crimson", cloth2="charcoal", trim="gold", metal="steel")


def render_hero(params=None, rows=ROWS):
    P = dict(HERO_PARAMS)
    P.update(params or {})
    cv, problems = to_canvas(rows)
    return fx.render(cv, fx.palette(P)), problems


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "fe_hero.png"
    ref_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    im, problems = render_hero()
    for p in problems:
        print("WARN", p)
    print("rows:", len(ROWS), " problems:", len(problems), " colours:", len({c for c in im.getdata()}))
    crop = (14, 2, 82, 70)
    a = fx.gridded(im, 8, crop)
    if ref_dir is not None:
        idx = np.load(ref_dir / "idx_n05.npy")
        rgb = np.load(ref_dir / "rgb_n05.npy")
        ref = Image.new("RGB", (W, H), (62, 54, 80))
        px = ref.load()
        for y in range(min(idx.shape[0], H)):
            for x in range(min(idx.shape[1], W)):
                if idx[y, x] >= 0:
                    px[x, y] = tuple(int(v) for v in rgb[idx[y, x]])
        b = fx.gridded(ref, 8, crop)
        sheet = Image.new("RGB", (a.width + b.width + 10, a.height + 20), (20, 20, 30))
        d = ImageDraw.Draw(sheet)
        sheet.paste(a, (0, 20))
        sheet.paste(b, (a.width + 10, 20))
        d.text((4, 4), "MINE (hand-drawn pixel rows)", fill=(255, 255, 0))
        d.text((a.width + 14, 4), "REFERENCE (derived exemplar)", fill=(255, 255, 0))
        save_png(sheet, out)
    else:
        save_png(a, out)
    print("written", out)
