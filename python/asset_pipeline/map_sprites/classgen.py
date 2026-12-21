"""Map sprites for every class in class_specs.py, built the way the Cavalier was approved (2026-12-18):

  1. model:   method F's 3D model, configured per class (head and headgear, torso design, arms, legs or robe, weapon,
              horse, cart), rendered by F's own projection and map.kiln tidy -> classes/<key>/F/
  2. rd_class.py (RD Flow's Python): the four sample views redrawn from those frames -> classes/<key>/rd/
  3. texture: method G, painting the redraws back onto the model; per view the redraw that best covers the F frame
              is used -> classes/<key>/<key>.png + .json (atlas) + preview
  4. overview / export: the idle poses side by side; the sheets copied to graphics/map_units/ for the game

The Cavalier keeps its approved method G sheet. Usage: classgen.py model|texture|overview|export [key ...]
"""
import json
import shutil
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import class_specs as cs
import common as cm
import finish
import kil
import method_f as f

ROOT = cm.OUT / "classes"
GAME = cm.PY / "graphics" / "map_units"
L = dict(zip(cs.LETTERS, range(1, 17)))
# line colour per colour: one or two steps darker within the class's own ramps, ink only at the bottom of a ramp
DARKER = {"s": "S", "S": "U", "h": "j", "H": "j", "j": "o", "E": "U", "U": "o", "b": "n", "B": "n", "n": "o",
          "m": "d", "M": "d", "d": "o", "g": "U", "w": "d", "o": "o"}
DARK = np.array([L[DARKER[c]] for c in cs.LETTERS], np.float32)
SWORD, LEG_R, LEG_L, TORSO, HEAD, ARM_L, ARM_R, HORSE = range(1, 9)
SPEC = None                                       # the class being built
RISE = 0                                          # rows the rider sits higher than a standing figure


def own(ch):
    return L[ch]


def hexes(spec):
    roles = spec.colours()
    return [cm.MASTER[fam][i] for fam, i in (roles[c] for c in cs.LETTERS)]


def pal(spec):
    return np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] for h in hexes(spec)], np.float32)


# ---------------------------------------------------------------- torso: front, back, side designs (half width 5)
DESIGN = {
    "plate": (("dMmgg", "dmddd", "dMMMM", "dMmBB", "dmmmm", ".dMmm", ".dUMm", ".UUUg", ".nBBB", ".BBbB", ".nBnB"),
              ("dMmmm", "dmmmm", "dMmmm", "dMmmm", "dMMmm", ".dMMm", ".dUMM", ".UUUU", ".nBBB", ".BBBB", ".nBnB"),
              ("..MmmM..", ".MmmmM..", ".MbbbbM.", ".MmmmmM.", ".MmmmmM.", ".MmmmmM.", ".MMmmMM.", ".UUUUUU.",
               ".BBBBBB.", ".BBbbBB.", ".nBBBBn.")),
    "tabard": (("dMmmm", "dMBBB", "dMBBg", "dMggg", "dMBBg", ".dBBg", ".dBBg", ".UUUg", ".nBBg", ".BBBg", ".nBnB"),
               ("dMmmm", "dMBBB", "dMBBB", "dMBBB", "dMBBB", ".dBBB", ".dBBB", ".UUUU", ".nBBB", ".BBBB", ".nBnB"),
               ("..MmmM..", ".MmmmM..", ".BMMMMB.", ".BMMMMB.", ".BMMMMB.", ".BMMMMB.", ".BMMMMB.", ".UUUUUU.",
                ".BBBBBB.", ".BBbbBB.", ".nBBBBn.")),
    "leather": (("nUEEE", "UEEbb", "UEEEb", "UEEEU", "UEEEE", ".UEEU", ".UEEE", ".UUUg", ".UEEE", ".UEEE", ".UEUE"),
                ("nUEEE", "UEEEE", "UEEEE", "UEEEE", "UEEEE", ".UEEE", ".UEEE", ".UUUU", ".UEEE", ".UEEE", ".UEUE"),
                ("..EEEE..", ".EEEEE..", ".EEEEEE.", ".EEEEEE.", ".EEEEEE.", ".EEEEEE.", ".EEEEEE.", ".UUUUUU.",
                 ".EEEEEE.", ".EEEEEE.", ".UEEEEU.")),
    "tunic": (("nBBgg", "nBBBB", "nBbBB", "nBbBB", "nBBBB", ".nBBB", ".nBBB", ".UEEg", ".nBBB", ".BbBB", ".gggg"),
              ("nBBBB", "nBBBB", "nBBBB", "nBBBB", "nBBBB", ".nBBB", ".nBBB", ".UEEE", ".nBBB", ".BBBB", ".gggg"),
              ("..BBBB..", ".BBBBB..", ".BbBBBB.", ".BbBBBB.", ".BBBBBB.", ".BBBBBB.", ".BBBBBB.", ".EEEEEE.",
               ".BBBBBB.", ".BBBBBB.", ".gggggg.")),
    "robe": (("nBBgg", "nBBbg", "nBbBg", "nBbBg", "nBBBg", ".nBBg", ".nBBg", ".gggg", "nBBBg", "nBbBg", "nBBBg"),
             ("nBBBB", "nBBBB", "nBbBB", "nBbBB", "nBBBB", ".nBBB", ".nBBB", ".gggg", "nBBBB", "nBBBB", "nBBBB"),
             ("..BBBB..", ".BBBBB..", ".BbBBBB.", ".BbBBBB.", ".BBBBBB.", ".BBBBBB.", ".BBBBBB.", ".gggggg.",
              ".BBBBBB.", ".BBBBBB.", ".BBBBBB.")),
    "apron": (("nBBbb", "nBBBB", "nBEEE", "nBEEE", "nBEEE", ".nEEE", ".nEEE", ".UEEE", ".nEEE", ".nEEE", ".nEUE"),
              ("nBBBB", "nBBBB", "nBBBB", "nBBBB", "nBBBB", ".nBBB", ".nBBB", ".UUUU", ".nBBB", ".BBBB", ".nBnB"),
              ("..BBBB..", ".BBBBB..", ".BBBBBE.", ".BBBBBE.", ".BBBBBE.", ".BBBBBE.", ".BBBBBE.", ".UUUUUE.",
               ".BBBBBE.", ".BBBBBE.", ".nBBBBE.")),
    "coat": (("nBBgg", "nBBBn", "nBbBg", "nBbBn", "nBbBg", ".nBBn", ".nBBg", ".nBBn", ".nBBg", ".nBBn", ".nBBn"),
             ("nBBBB", "nBBBB", "nBbBB", "nBbBB", "nBBBB", ".nBBB", ".nBBB", ".nBBB", ".nBBB", ".nBBB", ".nBnB"),
             ("..BBBB..", ".BBBBB..", ".BbBBBB.", ".BbBBBB.", ".BBBBBB.", ".BBBBBB.", ".BBBBBB.", ".BBBBBB.",
              ".BBBBBB.", ".BBBBBB.", ".nBBBBn.")),
    "dress": (("nBBgg", "nBBBB", "nBbBB", "nBbBB", "nBBBB", ".nBBB", ".nBBB", ".nBgg", "nBBgg", "nBbgg", "nBBgg"),
              ("nBBBB", "nBBBB", "nBbBB", "nBbBB", "nBBBB", ".nBBB", ".nBBB", ".nggg", "nBBBB", "nBBBB", "nBBBB"),
              ("..BBBB..", ".BBBBB..", ".BbBBBB.", ".BbBBBB.", ".BBBBBB.", ".BBBBBB.", ".BBBBBB.", ".gBBBBg.",
               ".BBBBBg.", ".BBBBBg.", ".BBBBBg.")),
    "vest": (("UEEss", "UEEsS", "UEEsS", "UEEss", "UEEsS", ".UEEs", ".UEEs", ".UUUg", ".nBBB", ".BBbB", ".nBnB"),
             ("UEEEE", "UEEEE", "UEEEE", "UEEEE", "UEEEE", ".UEEE", ".UEEE", ".UUUU", ".nBBB", ".BBBB", ".nBnB"),
             ("..EEEs..", ".EEEEs..", ".EEEEEs.", ".EEEEEs.", ".EEEEEs.", ".EEEEEs.", ".EEEEEs.", ".UUUUUU.",
              ".BBBBBB.", ".BBbbBB.", ".nBBBBn.")),
}
HALF = {"slim": 4, "standard": 5, "broad": 6}


def widen(half, hw):
    if hw == 4:
        return half[:2] + half[3:]
    if hw == 6:
        return half[:3] + half[2:]
    return half


def full(half):
    h = "." * (7 - len(half)) + half                                     # x 9 .. 22
    return h + h[::-1]


def skirt(kind, hw):
    """robe and dress: six rows below the hips (y 23-28), flaring, with a trimmed hem"""
    front, back, side = [], [], []
    for k in range(6):
        w = min(7, hw + min(2, (k + 1) // 2))
        hem = k == 5
        for out, centre in ((front, "gg" if kind == "dress" else "g"), (back, "B")):
            row = ["n"] + ["B"] * (w - 1)
            if w >= 4 and not hem:
                row[2] = "b"
            if hem:
                row = ["n"] + ["g"] * (w - 1)
            elif centre != "B":
                row[-len(centre):] = list(centre)
            out.append("".join(row))
        side.append(("n" + "g" * 8 + "n") if hem else (".BBBBBBBB." if k < 2 else "BBBBBBBBBB"))
    return front, back, side


def torso_vox(spec, rows=11):
    fr, bk, sd = DESIGN[spec.torso]
    hw = HALF[spec.build]
    front = [full(widen(h, hw)) for h in fr[:rows]]
    back = [full(widen(h, hw)) for h in bk[:rows]]
    side = ["." + r + "." for r in sd[:rows]]
    if spec.legs == "robe" and rows == 11:
        a, b, c = skirt(spec.torso, hw)
        front += [full(h) for h in a]
        back += [full(h) for h in b]
        side += c
    return f.hull(front, back, side, 12 + RISE, 9, 11)


# ---------------------------------------------------------------- head: hair style, beard, headgear
def surface(p, shape):
    x, y, z = p
    return any(q not in shape for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1)))


def shell(region, shape, below=99):
    """one voxel outward around a region, never in front of the face and never above the head (the walk bob would
    push it out of the cell)"""
    face = {(x, y): z for (x, y, z) in shape}
    out = set()
    for (x, y, z) in region:
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
            q = (x + dx, y + dy, z + dz)
            if q in shape or q[1] > below:
                continue
            if dz == 1 and (x, y, z) not in region:
                continue
            out.add(q)
    return out


def head_voxels(spec):
    shape = set(f.NOSE)
    for y, (x0, x1, z0, z1) in f.HEAD_ROWS.items():
        xc, zc, rx, rz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0 + 1) / 2, (z1 - z0 + 1) / 2
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if abs((x - xc) / rx) ** 2.5 + abs((z - zc) / rz) ** 2.5 <= 1.0:
                    shape.add((x, y, z))
    style, gear = spec.style, spec.head

    def hairy(x, y, z):
        if style == "none":
            return False
        if style == "long" and abs(x - 15.5) >= 3.5 and y <= 12:
            return True
        return f.is_hair(x, y, z)

    extra = set()
    if style == "long":                                                   # a curtain down the back, locks by the face
        for y in range(9, 18):
            for x in range(11, 21):
                for z in range(9, 13):
                    if ((x - 15.5) / 5.2) ** 2 + ((z - 11.0) / 1.8) ** 2 <= 1 and y <= 16 + (abs(x - 15.5) < 3):
                        extra.add((x, y, z))
        for y in range(9, 14):
            for z in range(13, 18):
                extra |= {(10, y, z), (21, y, z)} if y <= 12 else {(11, y, z), (20, y, z)}
    if style == "bun":
        extra |= {(x, y, z) for x in range(13, 19) for y in range(2, 8) for z in range(8, 13)
                  if (x - 15.5) ** 2 + (y - 4.5) ** 2 + (z - 10.5) ** 2 <= 2.1 ** 2}
    extra -= shape
    hair = {p for p in shape if hairy(*p)} | extra
    lowest = {}
    for x, y, z in hair:
        lowest[x] = max(lowest.get(x, 0), y)
    vox = {}
    for p in shape | extra:
        x, y, z = p
        if p not in hair:
            vox[p] = "s"
        elif y >= 11 and y == lowest[x]:
            vox[p] = "j"
        else:
            top = (x, y - 1, z) not in shape | extra
            vox[p] = "h" if (top and abs(x - 15.5) + abs(z - 15.5) <= 3) or f.strand(x, y, z) else "H"
    if style in ("short", "long", "bun"):
        for y, row in f.HAIR_FRONT.items():
            for x, ch in enumerate(row, 11):
                zs = [z for (u, v, z) in shape if (u, v) == (x, y)]
                if ch != "." and zs and (x, y, max(zs)) in hair:
                    vox[(x, y, max(zs))] = {"j": "j", "H": "H", "h": "h"}[ch]
    if spec.beard:
        for (x, y, z), c in list(vox.items()):
            if c == "s" and y >= 11 and z >= 16 and (x, y, z) not in f.NOSE:
                vox[(x, y, z)] = "H" if y == 11 else "j" if y == 12 and abs(x - 15.5) > 2 else "H"
        for x in range(14, 18):
            for z in range(16, 19):
                vox[(x, 13, z)] = "j"
    face = {p for p, c in vox.items() if c == "s" and p in shape}
    if gear == "hood":
        cover = {p for p in shape | extra if p[1] <= 7 or p[2] <= 15 or abs(p[0] - 15.5) >= 3.5}
        hood = cover | shell(cover, shape | extra)
        for y in (12, 13):
            hood |= {(x, y, z) for x in range(10, 22) for z in range(10, 22)
                     if ((x - 15.5) / 5.4) ** 2 + ((z - 15.5) / 4.4) ** 2 <= 1
                     and not (z >= 17 and abs(x - 15.5) < 3.5)}              # the chin stays clear
        rim = {p for p in hood if any((p[0] + dx, p[1] + dy, p[2]) in face for dx, dy in ((1, 0), (-1, 0), (0, 1)))}
        low = max(p[1] for p in hood)
        for p in hood:
            vox[p] = "b" if p[1] <= 3 else "n" if p in rim or p[1] == low else "B"
        for p in face:
            if p[1] == 8:
                vox[p] = "S"                                             # the hood's shadow on the brow
            if "mask" in spec.extras and p[1] >= 11:
                vox[p] = "n"
    elif gear in ("helmet", "openhelm", "greathelm"):
        region = {p for p in shape | extra if p[1] <= (12 if gear == "greathelm" else 7)}
        helm = region | shell(region, shape | extra)
        if gear == "openhelm":
            cheeks = {p for p in shape if 8 <= p[1] <= 11 and abs(p[0] - 15.5) >= 3.5}
            helm |= cheeks | {q for q in shell(cheeks, shape) if q[1] >= 8}
        top, low = min(p[1] for p in helm), max(p[1] for p in helm)
        front = {}
        for (x, y, z) in helm:
            front[(x, y)] = max(front.get((x, y), z), z)
        for p in helm:
            vox[p] = "m" if p[1] == top else "d" if p[1] == low else "M"
            if gear == "greathelm" and p[0] in (15, 16) and p[2] == front[(p[0], p[1])] and p[1] <= 8:
                vox[p] = "g"
        if gear == "helmet":
            for x in (15, 16):
                for y in (8, 9):
                    zs = [z for (u, v, z) in shape if (u, v) == (x, y)]
                    vox[(x, y, max(zs) + 1)] = "M"
    elif gear == "cap":
        region = {p for p in shape | extra if p[1] <= 6}
        cap = region | shell(region, shape | extra, below=6)
        low = max(p[1] for p in cap)
        for p in cap:
            vox[p] = "b" if p[1] == min(q[1] for q in cap) else "n" if p[1] == low else "B"
        for x in range(12, 20):
            zs = [z for (u, v, z) in shape if (u, v) == (x, 7)]
            vox[(x, 7, max(zs) + 1)] = "n"
    elif gear == "hat":
        for p in [p for p in vox if p[1] <= 4]:
            del vox[p]
        for y in (3, 4):
            for x in range(11, 21):
                for z in range(11, 21):
                    if (x - 15.5) ** 2 + (z - 15.5) ** 2 <= 4.2 ** 2:
                        vox[(x, y, z)] = "b" if y == 3 else "g"
        for x in range(8, 24):
            for z in range(8, 24):
                r = (x - 15.5) ** 2 + (z - 15.5) ** 2
                if r <= 6.9 ** 2:
                    vox[(x, 5, z)] = "n" if r > 5.9 ** 2 else "B"
        for y in (3, 4):
            vox[(20, y, 13)] = vox[(21, y, 13)] = "w"                    # a feather at the back of the crown
    elif gear in ("headband", "bandage", "goggles"):
        rows, ch = dict(headband=((6, 7), "g"), bandage=((5, 6), "w"), goggles=((5, 6), "E"))[gear]
        for p in [p for p in shape | extra if p[1] in rows and surface(p, shape | extra)]:
            vox[p] = ch
        if gear == "headband":
            for y in (6, 7, 8):
                zs = [z for (u, v, z) in shape if (u, v) == (15, y)]
                vox[(15, y, min(zs) - 1)] = vox[(16, y, min(zs) - 1)] = "g"
        if gear == "goggles":
            for (x, y), ch in {(13, 5): "m", (14, 5): "g", (13, 6): "g", (14, 6): "g",
                               (18, 5): "m", (17, 5): "g", (18, 6): "g", (17, 6): "g"}.items():
                zs = [z for (u, v, z) in shape if (u, v) == (x, y)]
                vox[(x, y, max(zs))] = ch
    return {(x, y + RISE, z): own(c) for (x, y, z), c in vox.items()}


F_EYES, F_BLINK = dict(f.FRONT_EYES), dict(f.BLINK)              # the Cavalier's eyes (configure() overwrites f's)


def eye_marks(spec):
    if spec.head == "greathelm":
        slit = {(x, 9 + RISE): "o" for x in range(12, 20)}
        slit.update({(x, 11 + RISE): "d" for x in (13, 14, 17, 18)})
        return slit, slit
    return ({(x, y + RISE): c for (x, y), c in F_EYES.items()},
            {(x, y + RISE): c for (x, y), c in F_BLINK.items()})


# ---------------------------------------------------------------- arms, legs
ARMS = dict(plate=(((0.22, "m"), (0.34, "g"), (0.62, "M", "m"), (0.84, "d", "M"), (1.0, "s")), 1.6, 2.3),
            mail=(((0.25, "B"), (0.62, "M", "m"), (0.84, "E"), (1.0, "s")), 1.6, 2.0),
            cloth=(((0.78, "B", "b"), (0.86, "n"), (1.0, "s")), 1.5, 1.8),
            bare=(((0.2, "E"), (0.76, "s"), (0.86, "U"), (1.0, "s")), 1.5, 1.8),
            robe=(((0.7, "B", "b"), (0.84, "g"), (1.0, "s")), 1.7, 1.9))
LEGS = dict(boots=(((0.45, "n", "B"), (0.62, "U"), (0.8, "E", "E"), (1.0, "U", "E")), ("E", "U")),
            greaves=(((0.45, "M", "m"), (0.62, "d"), (0.8, "M", "m"), (1.0, "d", "M")), ("M", "d")),
            trousers=(((0.62, "n", "B"), (0.8, "n"), (1.0, "U", "E")), ("E", "U")))
LEG_RADIUS = {"slim": (1.5, 1.7), "standard": (1.7, 1.9), "broad": (1.9, 2.1)}


# ---------------------------------------------------------------- weapons (part 1: kept crisp, outlined in ink)
def basis(d):
    d = np.array(d, float) / np.linalg.norm(d)
    u = np.cross(d, (0, 0, 1))
    if np.linalg.norm(u) < 0.3:
        u = np.cross(d, (0, 1, 0))
    u /= np.linalg.norm(u)
    return d, u, np.cross(d, u)


def dot(vol, p, ch, part=SWORD):
    x, y, z = np.clip(np.floor(np.asarray(p) + 0.5).astype(int), 0, 31)
    vol[z, y, x] = own(ch) + 100 * part
    f.mark(z, y, x, ("sword",))


def shaft(vol, hand, d, t0, t1, ch="E"):
    for t in np.arange(t0, t1 + 1e-6, 0.25):
        dot(vol, hand + d * t, ch)


def w_sword(vol, hand, d, body):
    d, u, v = basis(d)
    for t in np.arange(1.5, 9.6, 0.25):
        for du in (-1, 0, 1):
            if t < 7.9 or (t < 8.7 and du < 1) or du == 0:
                for dv in (0, 1):
                    dot(vol, hand + d * t + (u * du + v * dv) * 0.9, "w" if (du, dv) == (-1, 0) else "M" if du == 1 else "m")
    for t in (-2, -1, 0, 1, 2):
        dot(vol, hand + d * 1.2 + u * t * 0.9, "g")
    dot(vol, hand - d * 0.6, "E")
    dot(vol, hand - d * 1.5, "g")


def w_dagger(vol, hand, d, body):
    d, u, v = basis(d)
    for t in np.arange(1.2, 5.1, 0.25):
        for du in (-0.5, 0.5):
            if t < 4.4 or du < 0:
                dot(vol, hand + d * t + u * du * 0.9, "w" if du < 0 else "M")
    for t in (-1, 0, 1):
        dot(vol, hand + d * 0.8 + u * t * 0.9, "g")
    dot(vol, hand - d * 0.5, "E")
    dot(vol, hand - d * 1.2, "g")


def w_axe(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -1.5, 7.5)
    for t in np.arange(4.8, 7.9, 0.25):
        reach = 2 + (t - 4.8) / 3.1 * 1.4
        for du in np.arange(1, reach + 0.01, 0.5):
            for dv in (0, 0.9):
                dot(vol, hand + d * t + u * du * 0.9 + v * dv, "m" if du + 0.5 > reach else "M")
    for t in (5.8, 6.4):
        dot(vol, hand + d * t - u * 0.9, "d")


def w_hammer(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -1.5, 5.5)
    for t in (5.5, 6.2, 6.9):
        for du in (-2, -1, 0, 1, 2):
            for dv in (-0.45, 0.45):
                dot(vol, hand + d * t + u * du * 0.9 + v * dv, "d" if abs(du) == 2 else "m" if t < 6 else "M")


def w_lance(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -3.5, 8.0)
    dot(vol, hand + d * 8.2, "g")
    for t in np.arange(8.5, 10.6, 0.25):
        for du in (-0.5, 0.5):
            if t < 10 or du < 0:
                dot(vol, hand + d * t + u * du * 0.9, "m" if du < 0 else "M")


def w_staff(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -5.0, 7.0)
    for a in np.radians(np.arange(0, 360, 20)):
        dot(vol, hand + d * (8.6 + 1.6 * np.sin(a)) + u * 1.6 * np.cos(a), "g")
    dot(vol, hand + d * 8.6, "w")


def w_stick(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -5.0, 6.0)
    dot(vol, hand + d * 6.3, "U")


def w_bow(vol, hand, d, body):
    d, u, v = basis(d)
    out = hand - body
    out = out - d * (out @ d)
    out = out / (np.linalg.norm(out) + 1e-9)                              # the bow bulges away from the body
    for t in np.arange(-5.5, 5.51, 0.25):
        dot(vol, hand + d * t + out * 1.7 * (1 - (t / 5.5) ** 2), "U" if abs(t) > 4.8 or abs(t) < 0.6 else "E")
        if abs(t) < 5.3:
            dot(vol, hand + d * t - out * 0.2, "w")


def w_tome(vol, hand, d, body):
    d, u, v = basis(d)
    for t in np.arange(-0.8, 2.41, 0.5):
        for du in np.arange(-1.3, 1.31, 0.65):
            for dv in (0.0, 0.9):
                corner = abs(t - 0.8) > 1.5 and abs(du) > 1.2
                ch = "g" if corner else "w" if (du > 1.2 and dv == 0.0) else "n"
                dot(vol, hand + d * t + u * du * 0.9 + v * dv, ch)


def w_scroll(vol, hand, d, body):
    d, u, v = basis(d)
    for du in np.arange(-1.6, 1.61, 0.4):
        for a in np.radians(np.arange(0, 360, 45)):
            dot(vol, hand + d * 0.6 + u * du + (d * np.cos(a) + v * np.sin(a)) * 0.7, "E" if abs(du) > 1.3 else "w")
    dot(vol, hand + d * 0.6 + v * 0.9, "g")


def w_shovel(vol, hand, d, body):
    d, u, v = basis(d)
    shaft(vol, hand, d, -2.5, 6.0)
    for du in (-1, 0, 1):
        dot(vol, hand - d * 2.5 + u * du * 0.9, "E")
    for t in np.arange(6.2, 9.1, 0.25):
        for du in (-1, 0, 1):
            if t < 8.6 or du == 0:
                dot(vol, hand + d * t + u * du * 0.9, "d" if abs(du) == 1 or t > 8.6 else "M")


def w_none(vol, hand, d, body):
    pass


WEAPONS = dict(sword=w_sword, dagger=w_dagger, axe=w_axe, hammer=w_hammer, lance=w_lance, staff=w_staff,
               stick=w_stick, bow=w_bow, tome=w_tome, scroll=w_scroll, shovel=w_shovel, none=w_none)
# pose -> (weapon hand direction from the shoulder, weapon direction, lean forward)
SWING = dict(f.POSE)
CHOP = dict(SWING, rest=((-0.45, 0.89, 0.1), (0.0, -0.95, 0.3), 0),     # axe and hammer carried head up; raised
            windup=((-0.6, -0.7, -0.25), (0.1, -0.9, -0.4), -1),         # heads kept inside the cell
            parry=((-0.7, -0.4, 0.55), (0.05, -0.7, 0.7), 0))
POLE = dict(rest=((-0.3, 0.9, 0.3), (0.05, -1, 0.12), 0),
            windup=((-0.5, 0.5, -0.7), (0.05, -0.15, 1), -1),
            slash=((-0.4, 0.55, 0.73), (0.05, 0.1, 1), 2),
            follow=((-0.45, 0.65, 0.6), (0.1, 0.3, 0.95), 2),
            block=((-0.45, 0.05, 0.89), (1, -0.15, 0.05), 0),
            parry=((-0.85, -0.3, 0.45), (0.35, -0.9, 0.25), 0),
            hurt=((-0.85, 0.5, -0.2), (0.15, -0.95, -0.3), -2))
BOW = dict(rest=((-0.3, 0.9, 0.3), (0.05, -1, 0.15), 0),
           windup=((-0.2, 0.15, 0.97), (0, -1, 0), 0),
           slash=((-0.15, 0.1, 0.98), (0.1, -1, 0), 1),
           follow=((-0.3, 0.3, 0.9), (0.25, -1, 0.1), 1),
           block=((-0.45, 0.05, 0.89), (1, -0.2, 0), 0),
           parry=((-0.8, -0.3, 0.5), (0.3, -1, 0.3), 0),
           hurt=((-0.85, 0.5, -0.2), (-0.25, 0.9, -0.3), -2))
HOLD = dict(rest=((-0.3, 0.85, 0.45), (0, -0.4, 0.9), 0),
            windup=((-0.4, -0.55, 0.73), (0, -0.9, 0.4), -1),
            slash=((-0.35, 0.1, 0.93), (0, -1, 0.1), 1),
            follow=((-0.5, 0.4, 0.77), (0.2, -0.8, 0.5), 1),
            block=((-0.45, 0.05, 0.89), (0, -1, 0.1), 0),
            parry=((-0.85, -0.3, 0.45), (0.2, -0.9, 0.3), 0),
            hurt=((-0.85, 0.5, -0.2), (0, 0.6, -0.8), -2))
EMPTY = dict(SWING, rest=((-0.3, 0.95, 0.1), (0, 1, 0), 0))
STAFF = dict(POLE)
SCROLL = dict(HOLD)
# idle is a ready stance, not a doll standing to attention (user, 2026-12-18): the weapon up and toward the enemy,
# the off hand in guard, a forward lean; non-combatants stand easy with the weight on one leg
SWING["idle"] = ((-0.5, 0.45, 0.74), (-0.35, -0.8, 0.5), 1)            # sword raised up and out, readable head-on
CHOP["idle"] = ((-0.5, 0.5, 0.7), (-0.2, -0.9, 0.4), 1)                # axe head raised beside the shoulder
POLE["idle"] = ((-0.35, 0.6, 0.7), (0.35, -0.6, 0.72), 1)              # lance slanted across the body, point up
STAFF["idle"] = ((-0.35, 0.7, 0.6), (0.12, -0.92, 0.35), 0)            # staff held out and tilted forward
BOW["idle"] = ((-0.25, 0.6, 0.75), (0.25, -0.95, 0.2), 1)              # bow up in front, half ready
HOLD["idle"] = ((-0.3, 0.35, 0.9), (0, -0.9, 0.4), 1)                  # book raised, spell hand out
SCROLL["idle"] = ((-0.3, 0.6, 0.75), (0, -0.6, 0.8), 0)
EMPTY["idle"] = ((-0.35, 0.8, 0.45), (0, 1, 0), 0)
GUARD = dict(sword=(0.3, 0.45, 0.85), dagger=(0.3, 0.45, 0.85), axe=(-0.25, 0.6, 0.75), hammer=(-0.25, 0.6, 0.75),
             lance=(-0.35, 0.55, 0.75), bow=(0.2, 0.55, 0.8), tome=(0.3, 0.35, 0.88), staff=(0.3, 0.75, 0.55),
             stick=(0.3, 0.8, 0.5), shovel=(-0.3, 0.6, 0.7), scroll=(0.25, 0.7, 0.65), none=(0.3, 0.85, 0.4))
POSES = dict(sword=SWING, dagger=SWING, axe=CHOP, hammer=CHOP, lance=POLE, staff=STAFF, stick=STAFF, shovel=STAFF,
             bow=BOW, tome=HOLD, scroll=SCROLL, none=EMPTY)


# ---------------------------------------------------------------- horse and cart
def blob(vol, centre, radii, ch, part, where=None):
    c, r = np.array(centre, float), np.array(radii, float)
    inside = (((f.GRID - c) / r) ** 2).sum(-1) <= 1
    if where is not None:
        inside &= where
    x, y, z = np.nonzero(inside)
    vol[z, y, x] = own(ch) + 100 * part
    return inside


def tube(vol, a, b, radius, ch, part):
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a
    t = np.clip(((f.GRID - a) @ ab) / (ab @ ab), 0, 1)
    hit = ((f.GRID - (a + t[..., None] * ab)) ** 2).sum(-1) <= radius ** 2
    x, y, z = np.nonzero(hit)
    vol[z, y, x] = own(ch) + 100 * part
    return hit


def horse(vol, i, walking, bob):
    """a compact horse under the rider, head toward +z: brown coat lit from above, dark mane and tail, a saddle cloth
    in the rider's colours"""
    s = (1.5, 0, -1.5, 0)[i] if walking else 0
    for x, z, sign in ((13.8, 19.0, 1), (17.2, 19.0, -1), (13.8, 10.5, -1), (17.2, 10.5, 1)):
        top, foot = (x, 22.5 + bob, z), (x, 28.0, z + sign * s)
        tube(vol, top, foot, 0.95, "E", HORSE)
        tube(vol, (x, 26.6, z + sign * s * 0.9), foot, 0.95, "U", HORSE)
    G = f.GRID
    body = blob(vol, (15.5, 21.4 + bob, 14.6), (3.1, 2.6, 6.6), "E", HORSE)
    blob(vol, (15.5, 21.4 + bob, 14.6), (3.1, 2.6, 6.6), "h", HORSE, where=G[..., 1] <= 19.6 + bob)
    blob(vol, (15.5, 21.4 + bob, 14.6), (3.1, 2.6, 6.6), "U", HORSE, where=G[..., 1] >= 23.4 + bob)
    blob(vol, (15.5, 20.4 + bob, 14.6), (3.4, 1.6, 3.6), "B", HORSE, where=body & (G[..., 1] <= 21.5 + bob))
    blob(vol, (15.5, 20.4 + bob, 14.6), (3.4, 1.6, 3.6), "g", HORSE,
         where=body & (np.abs(G[..., 1] - (21.5 + bob)) < 0.5))
    tube(vol, (15.5, 20.0 + bob, 19.5), (15.5, 15.8 + bob, 22.4), 1.7, "E", HORSE)
    tube(vol, (15.5, 19.0 + bob, 18.6), (15.5, 15.0 + bob, 21.3), 1.0, "j", HORSE)
    tube(vol, (15.5, 15.2 + bob, 22.6), (15.5, 17.6 + bob, 26.0), 1.35, "E", HORSE)
    tube(vol, (15.5, 17.2 + bob, 25.4), (15.5, 17.8 + bob, 26.4), 1.2, "U", HORSE)
    tube(vol, (15.5, 15.6 + bob, 23.4), (15.5, 16.4 + bob, 25.0), 1.45, "U", HORSE)       # the bridle band
    tube(vol, (15.5, 15.0 + bob, 22.8), (15.5, 17.4 + bob, 26.0), 1.35, "E", HORSE)
    for x in (14.4, 16.6):
        tube(vol, (x, 14.4 + bob, 22.0), (x, 13.4 + bob, 21.8), 0.6, "E", HORSE)
    tube(vol, (15.5, 20.0 + bob, 8.4), (15.5, 25.0, 6.8), 1.0, "j", HORSE)


def cart(clip, i):
    """a two-wheeled supply cart, shafts toward +z, a canvas cover over the load"""
    vol = np.zeros((32, 32, 32), np.float32)
    G = f.GRID
    bob = -(i % 2) if clip == "walk" else 1 if clip == "hurt" else 0
    x, y, z = G[..., 0], G[..., 1], G[..., 2]
    bed = (x >= 10) & (x <= 21) & (y >= 17 + bob) & (y <= 20 + bob) & (z >= 9) & (z <= 21)
    for m, ch in ((bed, "E"), (bed & (np.abs(y - (19 + bob)) < 0.5), "U"), (bed & (np.abs(y - (17 + bob)) < 0.5), "h")):
        q = np.nonzero(m)
        vol[q[2], q[1], q[0]] = own(ch) + 100 * TORSO
    cover = ((x - 15.5) / 5.6) ** 2 + ((y - (17.0 + bob)) / 6.2) ** 2 <= 1
    cover &= (y < 17 + bob) & (z >= 10) & (z <= 20)
    for m, ch in ((cover, "B"), (cover & (y <= 12.5 + bob), "b"), (cover & np.isin(np.floor(z + 0.5), (11, 15, 19)), "n")):
        q = np.nonzero(m)
        vol[q[2], q[1], q[0]] = own(ch) + 100 * TORSO
    turn = np.radians(i * 22.5 if clip == "walk" else 0)
    for wx in (9, 22):
        dy, dz = y - 23.5, z - 15.0
        r = np.hypot(dy, dz)
        a = np.arctan2(dy, dz) - turn
        disc = (np.abs(x - wx) < 0.5) & (r <= 4.6)
        spoke = (np.abs(np.sin(2 * a)) < 0.5 / np.maximum(r, 0.5)) | (np.abs(np.cos(2 * a)) < 0.5 / np.maximum(r, 0.5))
        for m, ch in ((disc & (r > 3.5), "U"), (disc & (r <= 3.5) & spoke, "E"), (disc & (r < 1.2), "M")):
            q = np.nonzero(m)
            vol[q[2], q[1], q[0]] = own(ch) + 100 * LEG_R
    for sx, ex in ((11, 12), (20, 19)):
        tube(vol, (sx, 20 + bob, 21), (ex, 23, 28.5), 0.7, "E", LEG_L)
    return vol


# ---------------------------------------------------------------- posing
def pose(clip, i):
    spec = SPEC
    if spec.model == "cart":
        return cart(clip, i)
    vol = np.zeros((32, 32, 32), np.float32)
    table = f.POSE
    hand_dir, w_dir, _ = table.get(clip, table["rest"])
    bob, lean = f.motion(clip, i)
    walking = clip == "walk"
    hw = HALF[spec.build]
    if spec.model == "rider":
        horse(vol, i, walking, bob)
        for x, out in ((13.0, -1.2), (18.0, 1.2)):
            part = LEG_R if x < 15 else LEG_L
            hip, knee, foot = np.array((x, 18.6 + bob, 15.5)), np.array((x + out, 21.0 + bob, 17.6)), \
                np.array((x + out, 24.0 + bob, 16.8))
            f.limb(vol, part, hip, knee, ((1.0, "n", "B"),), 1.3)
            f.limb(vol, part, knee, foot, ((0.4, "E"), (1.0, "U", "E")), 1.2)
        swing = 0
    else:
        swing = (1, 0, -1, 0)[i] if walking else 0
        if spec.legs == "robe":
            for x, k in ((13.5, 0), (17.5, 1)):
                ahead = {0: (1, 0), 2: (0, 1)}.get(i, (0, 0))[k] if walking else k
                for bx in (int(x) - 1, int(x), int(x) + 1):
                    for bz in range(19, 22 + ahead):
                        vol[bz, 28, bx] = own("U") + 100 * (LEG_R if k == 0 else LEG_L)
                        f.mark(bz, 28, bx, ("boot", 1))
        else:
            bands, foot = LEGS[spec.legs]
            r, root = LEG_RADIUS[spec.build]
            fighter = spec.group != "npc"
            spread = 0.0
            if walking:
                stride, lift = ((3, -3), (0, 0), (-3, 3), (0, 0))[i], ((0, 1), (0, 2), (1, 0), (2, 0))[i]
            elif clip == "idle":                                          # feet apart, the off foot forward
                stride, lift, spread = ((-1, 2), (0, 0), 1.5) if fighter else ((0, 1), (0, 0), 0.0)
            else:
                stride, lift, spread = (-2, 2), (0, 0), 1.0
            knee_ch = "g" if spec.arms == "plate" else "M" if spec.arms == "mail" else None
            for part, x, s, up in ((LEG_R, 13.0, stride[0], lift[0]), (LEG_L, 18.0, stride[1], lift[1])):
                ax = x + spread * (-0.8 if x < 15.5 else 0.8)
                hip, ankle = np.array((x, 21.5 + bob, f.C)), np.array((ax, 26.0 - up, f.C + s))
                f.limb(vol, part, hip, ankle, bands, r, root)
                if knee_ch and spec.legs in ("boots", "greaves"):
                    knee = hip + 0.5 * (ankle - hip) + (0, 0, 1.4)
                    for q in np.argwhere(((f.GRID - knee) ** 2).sum(-1) <= 1.1 ** 2):
                        vol[q[2], q[1], q[0]] = own(knee_ch) + 100 * part
                        f.mark(q[2], q[1], q[0], ("knee", 0))
                zc = int(np.floor(f.C + s))
                bc = int(np.floor(ax + 0.5)) if spread else int(x)
                for bx in (bc - 1, bc, bc + 1):
                    for by in (27 - up, 28 - up):
                        for bz in range(zc - 1, zc + 3):
                            if not (by == 27 - up and bz == zc + 2):
                                row = by - 27 + up
                                vol[bz, by, bx] = f.TEX.get(("boot", row), own(foot[row])) + 100 * part
                                f.mark(bz, by, bx, ("boot", row))
    body = (0, bob, 0)
    f.put(vol, f.TORSO_VOX, TORSO, body, lean)
    f.put(vol, f.HEAD_VOX, HEAD, body, lean)
    bands, r, root = ARMS[spec.arms]
    sx = 16 - hw - 0.5
    shoulder = np.array((sx, 14.5 + RISE + bob, f.C + f.leaned(14.5, lean)))
    d = np.array(hand_dir, float)
    hand = shoulder + f.ARM_LENGTH * d / np.linalg.norm(d)
    f.limb(vol, ARM_R, shoulder, hand, bands, r, root)
    other = dict(block=(-0.25, 0.3, 0.92), idle=GUARD[spec.weapon]).get(clip, (0.35, 0.94, 0.45 * swing))
    if spec.weapon == "bow" and clip in ("windup", "slash", "follow"):
        other = (0.25, 0.2, 0.95)
    other = np.array(other, float)
    shoulder_l = np.array((31 - sx, 14.5 + RISE + bob, f.C + f.leaned(14.5, lean)))
    f.limb(vol, ARM_L, shoulder_l, shoulder_l + f.ARM_LENGTH * other / np.linalg.norm(other), bands, r, root)
    WEAPONS[spec.weapon](vol, hand, w_dir, np.array((15.5, hand[1], f.C)))
    return vol


F_MOTION = f.motion


def crouch(clip, i):
    """fighters sink a pixel into their stance when idle (knees bent); everything else as method F"""
    bob, lean = F_MOTION(clip, i)
    return (1 if clip == "idle" and SPEC.group != "npc" and SPEC.legs != "robe" else bob), lean


def ride(clip, i):
    """the rider sits still in the saddle (the horse's legs walk): no bob, or the helmet leaves the cell"""
    return 0, F_MOTION(clip, i)[1]


def configure(spec):
    """point method F at this class: its colours, model, poses"""
    global SPEC, RISE
    SPEC, RISE = spec, (-1 if spec.model == "rider" else 0)
    f.motion = ride if spec.model == "rider" else crouch
    f.L, f.PAL, f.DARKER, f.DARK, f.own = L, pal(spec), DARKER, DARK, own
    f.TEX, f.LABELS = {}, None
    f.POSE = POSES[spec.weapon]
    f.pose = pose
    if spec.model == "cart":
        f.HEAD_VOX, f.TORSO_VOX, f.FRONT_EYES, f.BLINK = {}, {}, {}, {}
    else:
        f.HEAD_VOX = head_voxels(spec)
        f.TORSO_VOX = torso_vox(spec, 8 if spec.model == "rider" else 11)
        f.FRONT_EYES, f.BLINK = eye_marks(spec)
    f.FRONT_Z = {}
    for (x, y, z) in f.HEAD_VOX:
        f.FRONT_Z[(x, y)] = max(f.FRONT_Z.get((x, y), z), z)


# ---------------------------------------------------------------- captions for the redraws
def captions(spec):
    first, _, rest = spec.look.partition(". ")
    where = "in the middle of the frame" if spec.model == "rider" else "standing in the middle of the frame"
    who = (f"A tiny {first}, very small, {where} and filling less than half of its height, with wide empty space "
           f"all around. The head is large for the body. {rest.rstrip('.')}. " if rest else
           f"A tiny {first}, very small, {where}, with wide empty space all around. The head is large for the body. ")
    view = {k: v.replace("The knight", "The figure") for k, v in cm.VIEW.items()}
    ready = ("The figure stands in a ready fighting stance, feet apart, leaning in, weapon raised toward the foe. "
             if spec.group != "npc" else "The figure stands easy, weight on one leg. ")
    pose = {("idle", 0): ready,
            ("walk", 1): "The figure is walking, both legs close together mid step, body raised. "}
    if spec.model == "rider":
        pose = {k: "The rider sits upright in the saddle, the horse standing. " for k in pose}
    return {cm.key(c, fa, i): who + view[fa] + pose[(c, i)] + cm.END
            for (c, fa, i) in (("idle", "down", 0), ("walk", "right", 1), ("walk", "up", 1), ("walk", "left", 1))}


# ---------------------------------------------------------------- sheets
def write_sheet(out, name, frames):
    out.mkdir(parents=True, exist_ok=True)
    sheet = np.zeros((32 * len(finish.ROWS), 32 * 8, 4), np.uint8)
    atlas = {}
    for r, row in enumerate(finish.ROWS):
        for c, k in enumerate(row):
            sheet[r * 32:r * 32 + 32, c * 32:c * 32 + 32] = frames[cm.key(*k)]
            atlas[cm.key(*k)] = [c * 32, r * 32, 32, 32]
    sheet[sheet[..., 3] == 0] = 0
    Image.fromarray(sheet).save(out / f"{name}.png")
    (out / f"{name}.json").write_text(json.dumps(atlas, indent=1))
    big = Image.new("RGBA", (256, sheet.shape[0]), finish.GRASS)
    big.alpha_composite(Image.fromarray(sheet))
    big.resize((big.width * 4, big.height * 4), 0).save(out / "preview_4x.png")
    return finish.measure(frames)


def build_model(spec):
    configure(spec)
    keys, packed, rgba = f.render()
    frames = {cm.key(*k): rgba[n] for n, k in enumerate(keys)}
    m = write_sheet(ROOT / spec.key / "F", spec.key, frames)
    (ROOT / spec.key / "palette.json").write_text(json.dumps(hexes(spec)))
    (ROOT / spec.key / "captions.json").write_text(json.dumps(captions(spec), indent=1))
    return m


def texture(spec):
    """method G for this class: the redraws painted back onto the model"""
    import method_g as g
    configure(spec)
    folder = ROOT / spec.key
    rd = folder / "rd"
    g.RD = rd
    g.PAL = [tuple(int(round(v * 255)) for v in c) for c in f.PAL]
    g.L = L
    g.HAIR = {L[c] for c in "hHj"}
    g.SKIN = {L[c] for c in "sS"}
    g.DARKER = {L[a]: L[b] for a, b in DARKER.items()}

    def f_frame(view):
        sheet = np.array(Image.open(folder / "F" / f"{spec.key}.png").convert("RGBA"))
        x, y, w, h = json.loads((folder / "F" / f"{spec.key}.json").read_text())[view]
        return sheet[y:y + h, x:x + w, 3] > 0

    ramp = {L[c]: grp for grp in ("sS", "hHj", "EU", "bBn", "mMd", "g", "w", "o") for c in grp}

    def fits(key, colour, facing, before):
        part = key[0]
        fam = lambda c: "skin" if c in g.SKIN else "hair" if c in g.HAIR else ramp[c]   # headgear keeps its material
        if part == HEAD:
            if before in g.SKIN:                # faces keep the model's clean skin: redraw shading read as stubble
                return colour == before
            if facing == "down" and spec.head in ("none", "headband", "bandage", "goggles"):
                return fam(colour) == fam(before) or (colour in g.HAIR and fam(before) == "skin" and key[1][1] <= 9 + RISE)
            return fam(colour) == fam(before)
        if part == TORSO:
            if key[1][1] <= 13 + RISE:           # the collar under the chin: redraws put mouth and chin colours there
                return colour == before
            return ramp[colour] == ramp[before] or colour == L["g"]    # shading within its material, or trim
        return True

    def fill(tex):
        """unseen head and torso voxels take the nearest painted voxel of the same material, else keep their own"""
        for part, vox in ((HEAD, f.HEAD_VOX), (TORSO, f.TORSO_VOX)):
            done = {k[1]: c for k, c in tex.items() if k[0] == part and isinstance(k[1], tuple)}
            for p, c in vox.items():
                if p in done:
                    continue
                same = [(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]), d) for q, d in done.items()
                        if ramp[vox[q]] == ramp[c]]
                if same and min(same)[0] <= 3:
                    tex[(part, p)] = min(same)[1]
        return tex

    g.f_frame, g.fits, g.fill = f_frame, fits, fill
    seeds = sorted({int(p.stem.split("_seed")[1].split("_")[0]) for p in rd.glob("*_64.png")})
    choice = {}
    for facing, (clip, i) in g.SAMPLE.items():
        view = cm.key(clip, facing, i)
        ref = f_frame(view)
        best = max(seeds, key=lambda s: g.registered(view, s, ref)[2])
        choice[facing] = {"*": best}
    g.SEED = choice
    found, report = g.samples()
    f.TEX = g.fill(g.choose(found))
    keys, packed, rgba = f.render()
    frames = {cm.key(*k): rgba[n] for n, k in enumerate(keys)}
    m = write_sheet(folder, spec.key, frames)
    m.update(seeds={k: v["*"] for k, v in choice.items()}, registration=report, textured_keys=len(f.TEX))
    (folder / "metrics.json").write_text(json.dumps(m, indent=1))
    return m


def cavalier():
    """the approved Cavalier: method G's sheet, re-keyed to transparent"""
    folder = ROOT / "cavalier"
    folder.mkdir(parents=True, exist_ok=True)
    sheet = np.array(Image.open(cm.OUT / "G" / "cavalier_map.png").convert("RGBA"))
    sheet[sheet[..., 3] == 0] = 0
    Image.fromarray(sheet).save(folder / "cavalier.png")
    shutil.copy(cm.OUT / "G" / "cavalier_map.json", folder / "cavalier.json")


def overview():
    """the idle pose of every class, players / enemies / non-combatants in rows, 6x, on grass"""
    groups = [[s for s in cs.SPECS if s.group == g] for g in ("player", "enemy", "npc")]
    scale, cw, lab = 6, 34, 12
    cols = max(len(g) for g in groups)
    im = Image.new("RGBA", (cols * cw * scale, len(groups) * (32 * scale + lab * 2)), (40, 44, 52, 255))
    d = ImageDraw.Draw(im)
    for r, row in enumerate(groups):
        for c, spec in enumerate(row):
            folder = ROOT / spec.key
            sheet = Image.open(folder / f"{spec.key}.png").convert("RGBA")
            x, y, w, h = json.loads((folder / f"{spec.key}.json").read_text())["idle_down_0"]
            tile = Image.new("RGBA", (32, 32), finish.GRASS)
            tile.alpha_composite(sheet.crop((x, y, x + w, y + h)))
            px, py = c * cw * scale + scale, r * (32 * scale + lab * 2)
            im.paste(tile.resize((32 * scale, 32 * scale), 0), (px, py + lab * 2))
            d.text((px + 2, py + 6), spec.name, fill=(235, 235, 235, 255))
    im.save(ROOT / "idle_all.png")
    return ROOT / "idle_all.png"


def export():
    """the finished sheets into the game: graphics/map_units/<key>.png + <key>.json"""
    GAME.mkdir(parents=True, exist_ok=True)
    for spec in cs.SPECS:
        for ext in ("png", "json"):
            shutil.copy(ROOT / spec.key / f"{spec.key}.{ext}", GAME / f"{spec.key}.{ext}")
    (GAME / "classes.json").write_text(json.dumps({s.key: dict(name=s.name, group=s.group) for s in cs.SPECS},
                                                  indent=1))


def main():
    step, keys = sys.argv[1], sys.argv[2:] or [s.key for s in cs.SPECS]
    t0 = time.time()
    if step == "model":
        for k in keys:
            if k != "cavalier":
                m = build_model(cs.BY_KEY[k])
                print(k, m["width"], m["height"], "edge", m["frames_touching_cell_edge"], "colours", m["colours"])
    elif step == "texture":
        cavalier()
        for k in keys:
            if k == "cavalier":
                continue
            spec = cs.BY_KEY[k]
            if spec.model == "cart":                                     # no redraws: the model is the sprite
                configure(spec)
                keys_, _, rgba = f.render()
                write_sheet(ROOT / k, k, {cm.key(*q): rgba[n] for n, q in enumerate(keys_)})
                print(k, "model only")
                continue
            m = texture(spec)
            print(k, m["seeds"], "edge", m["frames_touching_cell_edge"], "textured", m["textured_keys"])
    elif step == "overview":
        print(overview())
    elif step == "export":
        export()
    print(f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
