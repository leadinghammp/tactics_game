"""Cuts a painted 64x64 master into the parts a rig moves.

A character's master is one RD Flow 64 candidate, colour-locked to 22 colours.  Each part claims the pixels inside
its outline, first come first served; what nobody claims is the torso.  Pixels hidden behind an arm are filled from
their neighbours.  The hand-set data for each character is in paint_chars.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import paint_chars
import paint_classes
import paint_people
from cast2.figure import PALETTE, hexrgb, tones
from cast2.roster import CAST

ROOT = Path(__file__).resolve().parents[1] / "graphics" / "new_character"
INK = np.array(hexrgb(PALETTE["ink"][7]), np.uint8)
W, H, OX = 200, 104, 30
COLOURS = 22                # master colours; weapon, sleeve, outline and effects bring the figure to about 32
GROUND = H - 4

# which fighting style the rig gives a character, from the weapon in cast2's roster
FAMILY = dict(rapier="rapier", spear="spear", sword="sword_shield", longsword="greatsword", cutlass="sword",
              battleaxe="chop", halberd="chop", qstaff="pole", staff="cast", crossstaff="cast", knotstaff="cast",
              dagger="dagger", bow="bow", hammer="chop", tome="cast", none="none")
ARMS = ("farm_n", "uarm_n", "farm_f", "uarm_f")
LEGS = ("foot_n", "shin_n", "thigh_n", "foot_f", "shin_f", "thigh_f")


def lum(rgb):
    return rgb[..., 0] * 0.3 + rgb[..., 1] * 0.59 + rgb[..., 2] * 0.11


def mask_of(poly):
    im = Image.new("L", (64, 64), 0)
    ImageDraw.Draw(im).polygon([(x, y) for x, y in poly], fill=1, outline=1)
    return np.array(im) > 0


def capsule(a, b, radius, beyond=0.0):
    """pixels within `radius` of the bone a->b (run on `beyond` px past b)"""
    yy, xx = np.mgrid[:64, :64]
    ux, uy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(ux, uy) or 1.0
    ux, uy = ux / length, uy / length
    t = np.clip((xx - a[0]) * ux + (yy - a[1]) * uy, 0, length + beyond)
    return np.hypot(xx - a[0] - ux * t, yy - a[1] - uy * t) <= radius


def auto_cuts(J, bulk=1.0):
    """arm and leg outlines worked out from the joints"""
    out = {}
    for k in "nf":
        out["farm_" + k] = capsule(J["el_" + k], J["hand_" + k], 3.1 * bulk, beyond=3.0)
        out["uarm_" + k] = capsule(J["sh_" + k], J["el_" + k], 2.9 * bulk)
    for k in "nf":
        ax, ay = J["ankle_" + k]
        foot = np.zeros((64, 64), bool)
        foot[ay - 1:, max(0, ax - 4):ax + 6] = True
        out["foot_" + k] = foot
        out["shin_" + k] = capsule(J["knee_" + k], J["ankle_" + k], 3.4 * bulk)
        out["thigh_" + k] = capsule(J["hip_" + k], J["knee_" + k], 3.8 * bulk)
    return out


def shrink_outline(part):
    """drop the near-black pixels on the part's own border: every group is outlined again after posing"""
    a = part[..., 3] > 0
    pad = np.pad(a, 1)
    inner = pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:]
    part[a & ~inner & (lum(part[..., :3].astype(float)) < 24)] = 0
    return part


def islands(mask):
    """the separate pieces of a mask (touching by a side or a corner), largest first"""
    left, out = mask.copy(), []
    while left.any():
        stack = [tuple(np.argwhere(left)[0])]
        left[stack[0]] = False
        piece = np.zeros_like(mask)
        while stack:
            y, x = stack.pop()
            piece[y, x] = True
            for ny in range(max(0, y - 1), min(64, y + 2)):
                for nx in range(max(0, x - 1), min(64, x + 2)):
                    if left[ny, nx]:
                        left[ny, nx] = False
                        stack.append((ny, nx))
        out.append(piece)
    return sorted(out, key=lambda q: -int(q.sum()))


def drop_specks(part, least=8):
    """clear islands smaller than `least` pixels: scraps of an arm or boot that its outline missed"""
    for piece in islands(part[..., 3] > 0):
        if piece.sum() < least:
            part[piece] = 0


CLOTH = ("cape", "cape2")    # redrawn from their colours by the simulation, so their own shape is never shown
REDRAWN = LEGS + CLOTH   # never pasted as cut: each is a colour source for something the rig draws itself
OWN = 3.0         # what a stray pays to stay with its own part across a gap


def regroup(parts, keep=(), reach=8):
    """A part must be one piece.  Every stray piece goes to the part it belongs to: the nearest one whose colours
    beside it match.  Its own main piece competes too but is handicapped, so it wins only when nothing closer fits.
    keep = ((x, y, part), ...) from paint_chars names the owner of a stray that nearness gets wrong: the piece
    covering that master pixel stays with, or goes to, that part.  -> [(from, to, pixels, x, y)]"""
    pieces = {n: islands(p[..., 3] > 0) for n, p in parts.items()}
    before = {n: p.copy() for n, p in parts.items()}                        # every stray is judged against the cut
    mains = {n: q[0] for n, q in pieces.items() if q and q[0].sum() >= 4}
    moved = []
    for name, found in pieces.items():
        for piece in found[1:]:
            ys, xs = np.nonzero(piece)
            mine = before[name][ys, xs, :3].astype(float)
            mine = mine[lum(mine) >= 24]
            if not len(mine):                                               # nothing but outline ink
                parts[name][piece] = 0
                continue
            best = (1e9, name)
            for other, main in mains.items():
                oy, ox = np.nonzero(main)
                apart = np.maximum(np.abs(ys[:, None] - oy[None]), np.abs(xs[:, None] - ox[None]))
                gap = int(apart.min())
                if gap > reach or (name in CLOTH and other != name and gap > 1):    # cloth gives only what touches
                    continue
                near = apart.min(0) <= gap + 2
                theirs = before[other][oy[near], ox[near], :3].astype(float)
                theirs = theirs[lum(theirs) >= 24]
                if not len(theirs):
                    continue
                unlike = np.linalg.norm(mine[:, None] - theirs[None], axis=2).min(1).mean()
                score = gap + unlike / 25.0 + (OWN if other == name else 0)
                if score < best[0]:
                    best = (score, other)
            best = next(((0, part) for x, y, part in keep if piece[y, x]), best)
            if best[1] != name and not (name in REDRAWN and best[1] in REDRAWN):
                if best[1] not in REDRAWN:          # the rig draws legs and capes itself, from their own colours:
                    parts[best[1]][piece] = before[name][piece]     # a stray of theirs is only taken off the wrong part
                parts[name][piece] = 0
                moved.append((name, best[1], int(piece.sum()), int(xs.min()), int(ys.min())))
    return moved


SMALL = 8         # a group this size or smaller is presumed to be a bit of something bigger
ALIKE = 48        # colours this close are taken for the same material


def grown(mask):
    """the mask and everything touching it"""
    p = np.pad(mask, 1)
    return np.logical_or.reduce([p[1 + dy:65 + dy, 1 + dx:65 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])


def runs(mask, rgb):
    """the pixels of a mask in touching groups of like colour"""
    left, out = mask.copy(), []
    for sy, sx in zip(*np.nonzero(mask)):
        if not left[sy, sx]:
            continue
        left[sy, sx] = False
        stack, group = [(sy, sx)], np.zeros_like(mask)
        while stack:
            y, x = stack.pop()
            group[y, x] = True
            for ny in range(max(0, y - 1), min(64, y + 2)):
                for nx in range(max(0, x - 1), min(64, x + 2)):
                    if left[ny, nx] and np.linalg.norm(rgb[ny, nx] - rgb[y, x]) <= ALIKE:
                        left[ny, nx] = False
                        stack.append((ny, nx))
        out.append(group)
    return out


def settle(parts, keep=(), hips=40):
    """A part can be in one piece and still hold the edge of its neighbour, where an outline reaches too far.  A run of
    one colour, SMALL pixels or fewer, on a border goes over when that colour carries on beside it in the neighbour
    more than twice as much as in its own part.  One enclosed by its own part (an eye, a buckle) is left alone, as is
    one that is half its part (a thin upper arm), and nothing above the hips is given up to a leg.
    -> [(from, to, pixels, x, y)]"""
    names = list(parts)
    owner, rgb = np.full((64, 64), -1), np.zeros((64, 64, 3))
    for i, n in enumerate(names):
        a = parts[n][..., 3] > 0
        owner[a], rgb[a] = i, parts[n][a, :3]
    lit = (owner >= 0) & (lum(rgb) >= 24)
    before = {n: p.copy() for n, p in parts.items()}                    # every group is judged against the same cut
    moved = []
    for i, name in enumerate(names):
        if name in REDRAWN:
            continue
        for group in runs((owner == i) & lit, rgb):
            if group.sum() > min(SMALL, (owner == i).sum() / 2) or any(group[y, x] for x, y, _ in keep):
                continue
            touch = grown(group) & ~group
            ys, xs = np.nonzero(grown(grown(group)) & ~group & lit)
            if not len(ys):
                continue
            like = np.linalg.norm(rgb[ys, xs][:, None] - rgb[group][None], axis=2).min(1) <= ALIKE
            support = np.bincount(owner[ys, xs][like], minlength=len(names))
            own, support[i] = support[i], 0
            j = int(support.argmax())
            along = (group & grown(owner == j)).sum()           # how much of the run lies against the neighbour
            if support[j] < 3 or support[j] <= 2 * own or 2 * along < group.sum():
                continue
            if {name, names[j]} == {"head", "tail"}:            # one head of hair: colour cannot say where it parts
                continue
            if names[j] in LEGS and np.nonzero(group)[0].min() <= hips:
                continue
            if (names[j] == "head" and own) or (name == "head" and names[j] in ARMS):
                continue                                                # a face takes no stray coat, and rides no arm
            if names[j] not in REDRAWN:                                 # as above: legs and capes take nothing
                parts[names[j]][group] = before[name][group]
            parts[name][group] = 0
            gy, gx = np.nonzero(group)
            moved.append((name, names[j], int(group.sum()), int(gx.min()), int(gy.min())))
    return moved


def absorb(parts, keep=()):
    """whatever is still a separate speck, SMALL pixels or fewer, joins the part it touches most, or goes if it
    touches nothing.  -> [(from, to or "-", pixels, x, y)]"""
    moved = []
    for name in list(parts):
        if name in REDRAWN:
            continue
        for speck in islands(parts[name][..., 3] > 0)[1:]:
            if speck.sum() > SMALL or any(speck[y, x] for x, y, _ in keep):
                continue
            touch = grown(speck) & ~speck
            contact = {n: int((p[..., 3] > 0)[touch].sum()) for n, p in parts.items() if n != name}
            to = max(contact, key=contact.get)
            if not contact[to]:
                to = "-"
            elif to not in REDRAWN:
                parts[to][speck] = parts[name][speck]
            parts[name][speck] = 0
            ys, xs = np.nonzero(speck)
            moved.append((name, to, int(speck.sum()), int(xs.min()), int(ys.min())))
    return moved


def thick(mask):
    """the pixels held by some 2x2 block of the mask: its body, without spurs and one-pixel tails"""
    p = np.pad(mask, 1)
    block = p[:-1, :-1] & p[1:, :-1] & p[:-1, 1:] & p[1:, 1:]                # 65x65: a block by its top left corner
    return block[:-1, :-1] | block[1:, :-1] | block[:-1, 1:] | block[1:, 1:]


def fold(parts, keep=()):
    """Two things too slight to move on their own.  A part of SMALL pixels or fewer is not a part: it joins what it
    touches (an arm its own arm first).  A spur of SMALL pixels or fewer that touches another part more than its own
    body joins that one; a spur of outline ink just goes.  -> [(from, to or "-", pixels, x, y)]"""
    moved = []

    def send(name, bit, to):
        ys, xs = np.nonzero(bit)
        if to != "-" and (to not in REDRAWN or name in LEGS):          # legs and capes take only from legs
            parts[to][bit] = parts[name][bit]
        parts[name][bit] = 0
        moved.append((name, to, int(bit.sum()), int(xs.min()), int(ys.min())))

    def touching(name, bit):
        ring = grown(bit) & ~bit
        return {n: int((p[..., 3] > 0)[ring].sum()) for n, p in parts.items() if n != name}

    held = lambda bit: any(bit[y, x] for x, y, _ in keep)                                   # noqa: E731
    for name in list(parts):                                            # whole parts first, smallest first
        if name in CLOTH:
            continue
        a = parts[name][..., 3] > 0
        if not 0 < a.sum() <= SMALL or held(a):
            continue
        for bit in islands(a):
            near = touching(name, bit)
            arm = [n for n in ARMS if name in ARMS and n != name and n[-2:] == name[-2:] and near.get(n)]
            to = arm[0] if arm else max(near, key=near.get)
            send(name, bit, to if near[to] else "-")

    for name in list(parts):
        if name in CLOTH:
            continue
        a = parts[name][..., 3] > 0
        for bit in islands(a & ~thick(a)):
            if bit.sum() > SMALL or held(bit) or 2 * bit.sum() > a.sum():
                continue
            rgb = parts[name][bit, :3].astype(float)
            if (lum(rgb) < 24).all():
                send(name, bit, "-")
                continue
            ring = grown(bit) & ~bit
            own = int((a & ring).sum())
            near = {n: c for n, c in touching(name, bit).items()
                    if not (n == "head" or {name, n} == {"head", "tail"} or (name == "head" and n in ARMS))}
            to = max(near, key=near.get) if near else None
            if to and near[to] > own:
                send(name, bit, to)
    return moved


def loose_pieces(parts, keep=(), least=1):
    """the check on the finished cut: parts still in more than one piece -> [(name, [sizes])].  A piece that `keep`
    holds apart on purpose is not counted"""
    out = []
    for name, p in parts.items():
        total = int((p[..., 3] > 0).sum())
        if name not in CLOTH and 0 < total <= SMALL:                   # too small to be a part at all
            out.append((name, [total]))
        if name in REDRAWN:
            continue
        held = [(x, y) for x, y, part in keep if part == name]
        found = [q for i, q in enumerate(islands(p[..., 3] > 0)) if not (i and any(q[y, x] for x, y in held))]
        sizes = [int(q.sum()) for q in found if q.sum() >= least]
        if len(sizes) > 1:
            out.append((name, sizes))
    return out


def fill_from(part, want, floor, down=3, across=1, ceil=256):
    """give each wanted empty pixel the colour of the nearest lit pixel of the same part"""
    want = want & (part[..., 3] == 0)
    light = lum(part[..., :3].astype(float))
    ys, xs = np.nonzero((part[..., 3] > 0) & (light > floor) & (light < ceil))
    if not len(ys):
        return
    for y, x in zip(*np.nonzero(want)):
        k = np.argmin((ys - y) ** 2 * down + (xs - x) ** 2 * across)
        part[y, x] = part[ys[k], xs[k]]


class Char:
    """one character: its hand-set data, roster design and everything measured from them"""

    def __init__(self, key):
        d = paint_chars.CHARS[key]
        self.key, self.data = key, d
        self.design = CAST.get(key) or paint_classes.CAST.get(key) or paint_people.CAST[key]
        self.J = d["J"]
        self.family = d.get("family") or ("dual" if key == "nerys" else "spellblade" if key == "varek"
                                          else FAMILY[self.design["weapon_name"]])
        self.folder = ROOT / "paint_proto" / d.get("folder", key)
        self.master = self.folder / "candidates" / f"{d['pick']}.png"
        rows = np.nonzero(np.array(Image.open(self.master).convert("RGBA"))[..., 3].max(1) > 127)[0]
        self.floor = int(rows[-1]) + 1                                   # the master's ground line
        J = self.J
        self.k = d.get("k") or max(0.8, min(1.2, (self.floor - J["neck"][1]) / 41.0))        # size against Ilsa
        self.bulk = d.get("bulk") or max(1.0, self.design["body"]["limb"])   # how thick the limbs are cut and drawn
        self.thigh, self.shin = 12.0 * self.k, 11.5 * self.k
        self.uarm, self.farm = 9.0 * self.k, 8.0 * self.k
        ax, ay = J["ankle_f"]
        boot = np.nonzero(np.array(Image.open(self.master).convert("RGBA"))[ay:, max(0, ax - 4):ax + 6, 3].max(1) > 127)[0]
        self.ankle_h = max(5.5, min(8.5, (int(boot[-1]) if len(boot) else 6) + 1.5))         # ankle above the sole
        trunk = J["hip"][1] - J["neck"][1]
        self.waist_up = round(trunk * 4 / 15)
        self.chest_up = trunk - self.waist_up
        self.sh_off = {k: (J["sh_" + k][0] - J["neck"][0], J["sh_" + k][1] - J["neck"][1]) for k in "nf"}


def cut(C):
    """name -> the part's pixels on a 64x64 canvas"""
    d = C.data
    m = np.array(Image.open(C.master).convert("RGBA"))
    free = m[..., 3] > 127
    q = Image.fromarray(m[free][:, :3][None], "RGB").quantize(COLOURS, method=Image.Quantize.MEDIANCUT, kmeans=6,
                                                              dither=Image.Dither.NONE)
    m[free, :3] = np.array(q.convert("RGB"))[0]

    if "cuts" in d:
        masks = {n: mask_of(p) for n, p in d["cuts"].items()}
    else:
        auto = auto_cuts(C.J, C.bulk)
        given = lambda n: mask_of(d[n]) if n in d else None                                  # noqa: E731
        order = [("tail", mask_of(d["hair"][0]) if "hair" in d else None), ("head", given("head")),
                 ("pauld", given("pauld")), *((n, given(n) if n in d else auto[n]) for n in ARMS),
                 ("cape", given("cape")), ("cape2", given("cape2")), ("skirt", given("skirt")),
                 *((n, given(n) if n in d else auto[n]) for n in LEGS)]
        masks = {n: v for n, v in order if v is not None}

    parts, taken_by_arms = {}, np.zeros((64, 64), bool)
    for name, mask in masks.items():
        take = free & mask
        free &= ~take
        p = np.zeros_like(m)
        p[take] = m[take]
        parts[name] = shrink_outline(p)
        if name in ARMS:
            taken_by_arms |= take
    torso = np.zeros_like(m)
    torso[free] = m[free]
    torso = shrink_outline(torso)
    parts["torso"] = torso
    keep = d.get("keep", ())
    C.moved = regroup(parts, keep)                                                # no part may carry a piece that belongs to another,
    C.moved += settle(parts, keep, max(C.J["hip_n"][1], C.J["hip_f"][1]) + 4)     # nor the edge of its neighbour,
    C.moved += fold(parts, keep)                                                  # nor scraps too slight to stand
    C.moved += regroup(parts, keep)                                               # (moving an edge can part a piece)
    C.moved += fold(parts, keep)                                                  # (and that can leave a scrap)
    C.moved += absorb(parts, keep)                                                # nor a speck of its own
    taken_by_arms = np.logical_or.reduce([parts[n][..., 3] > 0 for n in ARMS if n in parts] or [taken_by_arms])

    held = {n: p[..., 3] > 0 for n, p in parts.items()}       # what each part really owns, before anything is filled in
    J = C.J
    if "cape_fill" in d:
        fill_from(parts["cape"], mask_of(d["cape_fill"]), 50, down=1, across=3)
    behind = mask_of(d["torso_fill"]) if "torso_fill" in d else (
        taken_by_arms & mask_of([(J["sh_n"][0] + 1, J["sh_n"][1] - 1), (J["sh_f"][0], J["sh_f"][1] - 1),
                                 (J["hip_f"][0] + 2, J["hip_f"][1] + 2), (J["hip_n"][0] - 2, J["hip_n"][1] + 2)]))
    fill_from(torso, behind, 24 if "fill_ceil" in d else 40, ceil=d.get("fill_ceil", 256))     # keep trim out of it
    if "cuts" not in d:
        drop_specks(torso)
        if "skirt" in parts:
            drop_specks(parts["skirt"])
    if "skirt" in parts:
        fill_from(parts["skirt"], taken_by_arms & masks["skirt"], 14 if "fill_ceil" in d else 40, ceil=d.get("fill_ceil", 256))

    for name in ("torso", "skirt", "cape"):                 # a filled patch that touches nothing real is not the part
        if name in parts:
            for piece in islands(parts[name][..., 3] > 0):
                if not (piece & held[name]).any():
                    parts[name][piece] = 0

    if d.get("sleeve") == "slate":                           # the dark sleeve one step lighter, to read over the tunic
        for name in ("uarm_n", "farm_n"):
            p = parts[name]
            dark = (p[..., 3] > 0) & (lum(p[..., :3].astype(float)) < 75)
            step = np.where(lum(p[..., :3].astype(float)) < 40, 3, 2)
            for st in (2, 3):
                p[dark & (step == st), :3] = hexrgb(PALETTE["slate"][st])
    return parts


def colours_of(parts, names, floor=32):
    """the lit colours of some parts, dark to light (one entry per pixel)"""
    px = [parts[n][parts[n][..., 3] > 0][:, :3] for n in names if n in parts]
    px = np.concatenate(px) if px else np.zeros((0, 3), np.uint8)
    px = [tuple(int(v) for v in c) for c in px]
    return sorted((c for c in px if lum(np.array(c, float)) > floor), key=lambda c: lum(np.array(c, float)))


def leg_tones(C, parts):
    """light, base, shade for the drawn trouser legs"""
    if C.data.get("legs") == "robe":                        # only boots show below a floor-length robe
        cols = []
    elif C.data.get("legs") == "blue":
        cols = sorted({c for c in colours_of(parts, ("thigh_n", "thigh_f"), 0) if c[2] > c[0] + 40},
                      key=lambda c: lum(np.array(c, float)))
        picks = (1.0, 0.75, 0.35)
    elif C.data.get("legs") == "green":                     # boots reach the knee: take the trouser colour only
        cols = [c for c in colours_of(parts, ("thigh_n", "thigh_f"), 0) if c[1] > c[0] + 12]
        picks = (1.0, 0.75, 0.3)
    elif C.data.get("legs") == "grey":
        cols = [c for c in colours_of(parts, ("thigh_n", "thigh_f", "shin_n", "shin_f"), 45) if max(c) - min(c) < 24]
        picks = (0.8, 0.55, 0.15)
    elif C.data.get("legs") == "gold":
        cols = [c for c in colours_of(parts, ("thigh_n", "thigh_f"), 0) if c[0] > c[2] + 60 and c[1] > c[2] + 40]
        picks = (1.0, 0.7, 0.04)
    else:
        cols = colours_of(parts, ("thigh_n", "thigh_f", "shin_n", "shin_f"))
        picks = (0.74, 0.5, 0.25)
    if len(cols) < (2 if C.data.get("legs") == "blue" else 4):               # legs hidden by a robe
        robe = colours_of(parts, ("skirt",), 24)
        if len(robe) >= 4:                                                  # a dark shade of the robe itself
            return tuple(pack(robe[int((len(robe) - 1) * q)]) for q in (0.4, 0.25, 0.1))
        t = tones(C.design["materials"][C.design["legs"]["trousers"]][0])
        return tuple(pack(t[i]) for i in (0, 1, 2))
    return tuple(pack(cols[int((len(cols) - 1) * q)]) for q in picks)


def sleeve_colours(C, parts):
    """the solid core inside each arm: near, far"""
    if C.data.get("sleeve") == "slate":
        return pack(tones("slate")[1]), pack(tones("slate")[2])
    arm = ("uarm_n",) if C.data.get("sleeve") == "upper" else ("uarm_n", "farm_n")   # a cloth sleeve above plate
    cols = colours_of(parts, arm, 36) or [(90, 70, 60)]
    base = cols[len(cols) // 2]
    return pack(base), pack(tuple(int(v * 0.74) for v in base))


def epx(a):
    """Scale2x on a packed-colour array"""
    p = np.pad(a, 1, mode="edge")
    c, up, dn, lf, rt = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    out = np.repeat(np.repeat(c, 2, 0), 2, 1)
    out[0::2, 0::2] = np.where((lf == up) & (lf != dn) & (up != rt), up, c)
    out[0::2, 1::2] = np.where((up == rt) & (up != lf) & (rt != dn), rt, c)
    out[1::2, 0::2] = np.where((dn == lf) & (dn != rt) & (lf != up), lf, c)
    out[1::2, 1::2] = np.where((rt == dn) & (rt != up) & (dn != lf), dn, c)
    return out


def ang(v):
    return math.atan2(v[1], v[0])


def vec(a, b):
    return (b[0] - a[0], b[1] - a[1])


def disc(layer, at, r, colour):
    yy, xx = np.mgrid[:layer.shape[0], :layer.shape[1]]
    layer[((xx + 0.5 - at[0]) ** 2 + (yy + 0.5 - at[1]) ** 2 <= r * r) & (layer == 0)] = colour


def pack(rgb):
    return (1 << 24) | (int(rgb[0]) << 16) | (int(rgb[1]) << 8) | int(rgb[2])


BG = (72, 72, 88, 255)


def flat(f, scale):
    bg = Image.new("RGBA", (f.shape[1], f.shape[0]), BG)
    bg.alpha_composite(Image.fromarray(f, "RGBA"))
    return bg.resize((bg.width * scale, bg.height * scale), Image.NEAREST)
