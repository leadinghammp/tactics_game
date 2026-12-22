"""The painted cast, rigged and drawn in Rigby2D.  These are the sheets in use.

paint_motion supplies the key poses and the cloth simulation.  Rigby supplies the rig: easing between the arm, trunk
and head keys, leg IK, swinging hair (physics), cape, coat and robe meshes, and the drawing, with its own renderer.
cast2 adds the weapon effects.

    python paint_rigby.py [key ...]   -> for each character (default: all): <key>.rigby, the sheet and the preview GIF
    python paint_rigby.py --strips    -> also a contact strip per clip, for checking poses by eye

Repeated builds: `python -S paint_build.py` (starts a background worker when needed; `... stop` ends it).
"""
from __future__ import annotations

import io
import json
import math
import struct
import subprocess
import sys
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

import paint_chars
import paint_motion as pm
import paint_rig as pr
from cast2 import anim
from cast2.figure import tones

TOOLS = Path(__file__).resolve().parents[3] / "pixel_tools"
RIGBY_SRC = TOOLS / "repos" / "rigby2d" / "src"
RIGS = TOOLS / "rigs" / "tactics_painted"
OUT = pr.ROOT / "paint_proto" / "rigby"
W, H, OX, GROUND = pr.W, pr.H, pr.OX, pr.GROUND
POOL = ThreadPoolExecutor(8)                   # compression
THREADS = ThreadPoolExecutor(3)                # whole output files
UP = 8                                                                 # parts are stored EPX x8, sampled nearest


def to_rig(p):
    return (p[0] - OX, GROUND - p[1])


def rang(a, b):
    """world angle, Y up, of the segment a -> b given in screen or master pixels"""
    return math.degrees(math.atan2(-(b[1] - a[1]), b[0] - a[0]))


def wrap(a):
    return (a + 180) % 360 - 180


# ---------------------------------------------------------------------------------------------- part images
def unpack(v):
    img = np.zeros(v.shape + (4,), np.uint8)
    on = v > 0
    for c, s in ((0, 16), (1, 8), (2, 0)):
        img[..., c][on] = (v[on] >> s) & 255
    img[..., 3][on] = 255
    return img


def outlined(v):
    s = v > 0
    g = np.zeros_like(s)
    g[1:] |= s[:-1]
    g[:-1] |= s[1:]
    g[:, 1:] |= s[:, :-1]
    g[:, :-1] |= s[:, 1:]
    v = v.copy()
    v[g & ~s] = pr.pack(pr.INK)
    return v


def upscale(v):
    return pr.epx(pr.epx(pr.epx(v)))


def stretched(v, a, b, k):
    """scale a 64x64 part by k along a->b, about a"""
    if abs(k - 1) < 0.02:
        return v
    big = upscale(v)
    ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
    yy, xx = np.mgrid[:64, :64] + 0.5
    dx, dy = xx - (a[0] + 0.5), yy - (a[1] + 0.5)
    t = (dx * ux + dy * uy) * (1 / k - 1)
    sx = np.clip(np.floor((dx + ux * t + a[0] + 0.5) * 8).astype(int), 0, 511)
    sy = np.clip(np.floor((dy + uy * t + a[1] + 0.5) * 8).astype(int), 0, 511)
    return big[sy, sx]


def pack_img(p):
    a = p.astype(np.uint32)
    return np.where(p[..., 3] > 0, (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2] | (1 << 24), 0).astype(np.uint32)


def paint_capsule(a, b, ra, rb, tones3, lit=True):
    """a tapered limb on a 64x64 canvas, shaded along its sides: light, base, shade"""
    yy, xx = np.mgrid[:64, :64] + 0.5
    vx, vy = b[0] - a[0], b[1] - a[1]
    n2 = vx * vx + vy * vy or 1.0
    u = np.clip(((xx - a[0]) * vx + (yy - a[1]) * vy) / n2, 0, 1)
    dx, dy = xx - (a[0] + vx * u), yy - (a[1] + vy * u)
    rad = ra + (rb - ra) * u
    side = (dx * vy - dy * vx) / math.sqrt(n2)
    light, base, shade = tones3
    g = np.zeros((64, 64), np.uint32)
    inside = dx * dx + dy * dy <= rad * rad
    g[inside] = base
    g[inside & (side > rad * 0.3)] = light if lit else base
    g[inside & (side < -rad * 0.3)] = shade
    return g


def plot(C, pixels):
    """a cast2 pixel dict on the sheet canvas"""
    g = np.zeros((H, W), np.uint32)
    mats = C.design["materials"]
    for (x, y), (mat, tone) in pixels.items():
        if 0 <= x < W and 0 <= y < H:
            g[y, x] = pr.pack(tones(mats[mat][0])[tone])
    return g


def straight_shin(C, art, side, legs, lit):
    """the master's shin unrolled from its drawn slant onto a straight bone, so only the rig turns it.  `art` is the
    cut part (64x64 packed), `side` the leg it was drawn on; returns it hanging straight down from that knee"""
    knee, ankle = C.J["knee_" + side], C.J["ankle_" + side]
    rgb = np.stack([(art >> s) & 255 for s in (16, 8, 0)], -1)
    art = np.where(pr.lum(rgb) >= 24, art, 0)                          # the master's outline ink is not armour
    if (art > 0).sum() < 8:                                            # hidden by a robe: plain cloth
        return paint_capsule(knee, (knee[0], knee[1] + C.shin + 1), 2.3 * C.bulk, 1.8 * C.bulk, legs, lit)
    length = math.dist(knee, ankle) or 1.0
    ux, uy = (ankle[0] - knee[0]) / length, (ankle[1] - knee[1]) / length
    ys, xs = np.nonzero(art)
    g = np.zeros((64, 64), np.uint32)
    for y in range(knee[1] - 2, min(64, knee[1] + int(C.shin) + 3)):
        t = min(1.0, max(0.0, (y - knee[1]) / C.shin))
        half = (2.4 - 0.6 * t) * C.bulk
        if y <= knee[1] + 1:
            half = 1.6 * C.bulk                # tucked under the thigh, or a knee guard sticks out past it
        for x in range(int(knee[0] - half + 0.5), int(knee[0] + half + 0.5) + 1):
            across = x - knee[0]
            sx, sy = knee[0] + ux * t * length + uy * across, knee[1] + uy * t * length - ux * across
            near = np.argmin((xs - sx) ** 2 + (ys - sy) ** 2)
            g[y, x] = art[ys[near], xs[near]]
    return g


def flat_boot(C, colours):
    """a boot seen from the side and a little in front, its sole level: light, base, shade"""
    light, base, shade = colours
    ax, ay = C.J["ankle_f"]
    sole = ay + int(C.ankle_h) - 1
    back, toe = ax - int(round(2 * C.bulk)), ax + int(round(3.5 * C.bulk))
    g = np.zeros((64, 64), np.uint32)
    for y in range(ay - 1, sole + 1):
        end = toe if y >= sole - 1 else toe - 1 if y == sole - 2 else ax + int(round(1.4 * C.bulk))
        g[y, back:end + 1] = base
        g[y, back] = shade
        g[y, end] = light
    g[sole, back:toe + 1] = shade
    return g


def shield_picture(C, at):
    """the shield, face turned toward the viewer and a little toward the enemy, its grip at `at`"""
    spec = C.design["shield"]
    mats = C.design["materials"]
    face, trim = tones(mats[spec["mat"]][0]), tones(mats[spec.get("trim", "gold")][0])
    k = C.k * 4                                                        # drawn large, then sampled down
    outline = dict(heater=[(-5, -7), (5, -7), (5, 0), (3, 5), (0, 8), (-3, 5), (-5, 0)],
                   kite=[(-5, -8), (0, -10), (5, -8), (5, -1), (2, 8), (0, 11), (-2, 8), (-5, -1)],
                   round=[(6.4 * math.cos(i / 8 * math.pi), 6.4 * math.sin(i / 8 * math.pi)) for i in range(16)])
    pts = outline.get(spec["kind"], outline["heater"])
    size = 160
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)

    def big(s):
        return [(size / 2 + x * s * 0.86 * k, size / 2 + y * s * k) for x, y in pts]

    d.polygon(big(1.0), fill=4)                                        # rim
    d.polygon(big(0.76), fill=1)                                       # face
    d.polygon([(x, y) for x, y in big(0.76) if x >= size / 2] + [(size / 2, size / 2 + 6 * k), (size / 2, size / 2 - 5 * k)],
              fill=2)                                                  # the far half falls in shade
    d.ellipse([size / 2 - 1.9 * k, size / 2 - 1.9 * k, size / 2 + 1.9 * k, size / 2 + 1.9 * k], fill=4)
    d.ellipse([size / 2 - 1.3 * k, size / 2 - 1.5 * k, size / 2 + 0.3 * k, size / 2 + 0.1 * k], fill=5)
    small = np.array(im)[2::4, 2::4]                                   # one sample per sheet pixel
    g = np.zeros((H, W), np.uint32)
    x0, y0 = int(round(at[0])) - 20, int(round(at[1])) - 20
    for v, c in ((1, face[1]), (2, face[2]), (4, trim[1]), (5, trim[0])):
        ys, xs = np.nonzero(small == v)
        ok = (xs + x0 >= 0) & (xs + x0 < W) & (ys + y0 >= 0) & (ys + y0 < H)
        g[ys[ok] + y0, xs[ok] + x0] = pr.pack(c)
    return g


def make_parts(C, rest):
    """(name -> (packed image, box in the space it was drawn in), the cape's points at the ready pose)"""
    cut = pr.cut(C)
    for name, sizes in pr.loose_pieces(cut, C.data.get("keep", ())):     # the disconnected-part check
        warn(f"{C.key}: the {name} part is {sizes[0]} px, too small to stand" if len(sizes) == 1 else
             f"{C.key}: the {name} part is in {len(sizes)} separate pieces {sizes}")
    J = C.J
    torso = cut["torso"]
    yy = np.mgrid[:64, :64][0]
    waist = J["hip"][1] - C.waist_up
    band = lambda p, lo, hi: np.where(((yy >= lo) & (yy <= hi))[..., None], p, 0).astype(np.uint8)   # noqa: E731
    src = dict(chest=pack_img(band(torso, 0, waist)), waist=pack_img(band(torso, waist - 1, 63)), head=pack_img(cut["head"]))
    for name in ("tail", "pauld", "skirt"):
        if name in cut:
            src[name] = pack_img(cut[name])

    legs = pr.leg_tones(C, cut)
    boot = pr.colours_of(cut, ("foot_f", "foot_n"), 24)
    if len(boot) > 3:
        colours = tuple(pr.pack(boot[int((len(boot) - 1) * q)]) for q in (0.85, 0.55, 0.2))
    else:                                                              # boots hidden under a robe
        colours = tuple(pr.pack(tones("darkumber")[i]) for i in (0, 1, 2))
    src["foot"] = flat_boot(C, colours)

    sleeves = pr.sleeve_colours(C, cut)

    def cored(a, b, rad, colour):                                      # a solid core, so a turned arm has no gaps
        g = np.zeros((H, W), np.uint32)
        for u in (0.0, 0.33, 0.66):
            pr.disc(g, (J[a][0] + (J[b][0] - J[a][0]) * u, J[a][1] + (J[b][1] - J[a][1]) * u), rad, colour)
        own = pack_img(cut["uarm_n" if a == "sh_n" else "farm_n"])
        g = g[:64, :64].copy()
        g[own > 0] = own[own > 0]
        return g

    for i, k in enumerate("nf"):
        src["uarm_" + k] = cored("sh_n", "el_n", 1.9, sleeves[i])
        src["farm_" + k] = cored("el_n", "hand_n", 1.5, sleeves[i])
        src["thigh_" + k] = paint_capsule(J["hip_n"], J["knee_n"], 3.0 * C.bulk, 2.0 * C.bulk, legs, lit=k == "n")
        art = "f" if k == "n" else "n"                                 # the master's lit boot goes in front
        drawn = pack_img(cut["shin_" + art]) if "shin_" + art in cut else np.zeros((64, 64), np.uint32)
        if "thigh_" + art in cut:                 # trousers that run on below the knee are the top of the shin
            below = pr.capsule(J["knee_" + art], J["ankle_" + art], 2.8 * C.bulk) & (yy >= J["knee_" + art][1])
            drawn = np.where((drawn == 0) & below, pack_img(cut["thigh_" + art]), drawn)
        if C.data.get("legs") == "robe":
            drawn = np.zeros((64, 64), np.uint32)                  # or boot leather is stretched up to the knee
        src["shin_" + k] = straight_shin(C, drawn, art, legs, lit=k == "n")

    # limb art is stretched to the bone's length
    bone = dict(uarm=("sh_n", "el_n", C.uarm), farm=("el_n", "hand_n", C.farm), thigh=("hip_n", "knee_n", C.thigh))
    parts = {}

    def add_part(name, v):
        ys, xs = np.nonzero(v)
        if len(xs):
            x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
            parts[name] = (upscale(v[y0:y1, x0:x1]), (float(x0), float(y0), float(x1 - x0), float(y1 - y0)))

    for name, v in src.items():
        v = outlined(v)
        kind = name.split("_")[0]
        if kind in bone:
            a, b, want = bone[kind]
            v = stretched(v, J[a], J[b], want / math.dist(J[a], J[b]))
        add_part(name, v)

    # the cape, weapons and shield are drawn at rest rather than cut from the master
    nodes = None
    if "cape" in cut and (cut["cape"][..., 3] > 0).sum() > 8:
        nodes = [pm.cape_anchor(C, rest)]
        for off in pm.cape_links(C):
            nodes.append(pm.add(nodes[-1], off))
        wide = C.design["cape"].get("w", 1.0) if C.design.get("cape") else 1.0
        add_part("cape", outlined(pm.cape_picture(pm.cape_colours(cut, C.data.get("cape_picks", (0.4, 0.7, 0.93))), nodes, wide * C.k)))
    hx, hy = pm.held_at(C, rest)
    add_part("weapon", outlined(plot(C, pm.weapon_image(C, pm.weapon_spec(C), hx, hy, 0.0))))
    far = (rest["hand_f"][0] - 0.5, rest["hand_f"][1] - 0.5)
    if C.design.get("offhand"):
        add_part("weapon2", outlined(plot(C, pm.weapon_image(C, C.design["offhand"], far[0], far[1], 0.0))))
    if C.design.get("shield"):
        add_part("shield", outlined(shield_picture(C, rest["hand_f"])))
    return parts, nodes


def write_atlas(parts, rig, key):
    width = 2048
    x = y = row = 0
    where = {}
    for name, (img, _) in sorted(parts.items(), key=lambda kv: -kv[1][0].shape[0]):
        h, w = img.shape
        if x + w + 2 > width:
            x, y, row = 0, y + row + 2, 0
        where[name] = (x, y, w, h)
        x, row = x + w + 2, max(row, h)
    page = np.zeros((y + row, width), np.uint32)
    for name, (px, py, w, h) in where.items():
        page[py:py + h, px:px + w] = parts[name][0]
    pixels = unpack(page)
    saved = THREADS.submit(Image.fromarray(pixels, "RGBA").save, rig / f"{key}.png", compress_level=1)
    lines = [f"{key}.png", f"size: {width}, {page.shape[0]}", "filter: Nearest, Nearest"]
    for name, (px, py, w, h) in where.items():
        lines += [name, f"bounds: {px}, {py}, {w}, {h}"]
    text = "\n".join(lines) + "\n"
    (rig / f"{key}.atlas").write_text(text, encoding="utf-8")
    return text, pixels, saved


# ---------------------------------------------------------------------------------------------- the skeleton
def local(world, angle, parent_world, parent_angle):
    """a child's x, y, rotation in its parent's frame (rig units, Y up)"""
    dx, dy = world[0] - parent_world[0], world[1] - parent_world[1]
    a = math.radians(-parent_angle)
    return dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a), wrap(angle - parent_angle)


class Rig:
    """one character's bones, images and keys"""

    def __init__(self, C):
        self.C = C
        self.moves = pm.Moves(C)
        self.rest = pm.solve(C, self.moves.guard)
        self.parts, self.nodes = make_parts(C, self.rest)
        J, parts = C.J, self.parts
        held = "farm_f" if C.is_bow else "farm_n"
        parent = dict(hip="root", waist="hip", head="waist", uarm_n="waist", uarm_f="waist", farm_n="uarm_n",
                      farm_f="uarm_f", thigh_n="hip", thigh_f="hip", shin_n="thigh_n", shin_f="thigh_f", foot_n="root",
                      foot_f="root", weapon=held)
        if "weapon2" in parts:
            parent["weapon2"] = "farm_f"
        if "shield" in parts:
            parent["shield"] = "farm_f"
        if "skirt" in parts:
            _, (x0, y0, w, h) = parts["skirt"]
            hip, ankle = J["hip"][1], J["ankle_f"][1]
            self.hem_depth = max(0.15, min(1.0, (y0 + h - hip) / max(1, ankle - hip)))     # 1: a robe to the ankles
            self.hem_at = dict(hem_b=(x0 + w * 0.2, y0 + h), hem_f=(x0 + w * 0.8, y0 + h))
            parent.update(hem_b="root", hem_f="root")
        self.parent = parent
        self.order = list(parent)
        self.setup = self.world(self.moves.guard, self.rest)
        # each image's own direction, taken from the master joints
        self.master_ang = dict(hip=0.0, waist=0.0, head=0.0, foot=0.0, weapon=0.0, uarm=rang(J["sh_n"], J["el_n"]),
                               farm=rang(J["el_n"], J["hand_n"]), thigh=rang(J["hip_n"], J["knee_n"]),
                               shin=-90.0)                             # shins are redrawn hanging straight

    def hem_point(self, s, leg):
        """the place on a leg level with the hem"""
        d = self.hem_depth * 2
        a, b = (s["hip_" + leg], s["knee_" + leg]) if d <= 1 else (s["knee_" + leg], s["ankle_" + leg])
        return pm.mix(a, b, d if d <= 1 else d - 1)

    def world(self, p, s):
        """bone -> (position on screen, world angle Y up) for a solved pose"""
        C = self.C
        b = dict(hip=(s["hip"], -p["lean"] * 0.5), waist=(s["waist"], -s["chest"]), head=(s["neck"], -p["head"]))
        for k in "nf":
            b["uarm_" + k] = (s["sh_" + k], rang(s["sh_" + k], s["el_" + k]))
            b["farm_" + k] = (s["el_" + k], rang(s["el_" + k], s["hand_" + k]))
            b["foot_" + k] = (s["ankle_" + k], 0.0)
            b["thigh_" + k] = (s["hip_" + k], rang(s["hip_" + k], s["knee_" + k]))
            b["shin_" + k] = (s["knee_" + k], rang(s["knee_" + k], s["ankle_" + k]))
        b["weapon"] = (pm.held_at(C, s), p["w"])
        if "weapon2" in self.parts:
            b["weapon2"] = ((s["hand_f"][0] - 0.5, s["hand_f"][1] - 0.5), p["w2"])
        if "shield" in self.parts:                                     # tilted, turning a little with the forearm
            swing = max(-22.0, min(22.0, 0.2 * wrap(rang(s["el_f"], s["hand_f"]) + 45)))
            b["shield"] = (s["hand_f"], -10.0 + swing)
        if "skirt" in self.parts:                                      # the hem goes where the legs go
            for name, leg in (("hem_b", "f"), ("hem_f", "n")):
                m = self.hem_at[name]
                at = (self.rest["hip"][0] + m[0] - C.J["hip"][0], self.rest["hip"][1] + m[1] - C.J["hip"][1])
                now, was = self.hem_point(s, leg), self.hem_point(self.rest, leg)
                b[name] = ((at[0] + now[0] - was[0], min(GROUND - 1.0, at[1] + now[1] - was[1])), 0.0)
        return b

    def locals_of(self, b):
        out = {}
        for n in self.order:
            pos, ang = b[n]
            par = self.parent[n]
            ppos, pang = ((0.0, 0.0), 0.0) if par == "root" else (to_rig(b[par][0]), b[par][1])
            out[n] = local(to_rig(pos), ang, ppos, pang)
        return out

    def skeleton(self):
        C, J, parts, setup = self.C, self.C.J, self.parts, self.setup
        bones = [dict(name="root")]
        loc = self.locals_of(setup)
        for n in self.order:
            x, y, r = loc[n]
            length = dict(thigh=C.thigh, shin=C.shin, uarm=C.uarm, farm=C.farm).get(n.split("_")[0], 4)
            bones.append(dict(name=n, parent=self.parent[n], x=round(x, 3), y=round(y, 3), rotation=round(r, 3),
                              length=round(length, 3)))

        def chain(prefix, parent, parent_pos, parent_ang, pts):
            """a chain of bones along screen points, for a weighted mesh"""
            out = []
            ppos, pang = to_rig(parent_pos), parent_ang
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]
                ang = rang(a, b)
                x, y, r = local(to_rig(a), ang, ppos, pang)
                name = f"{prefix}{i + 1}"
                bones.append(dict(name=name, parent=parent, x=round(x, 3), y=round(y, 3), rotation=round(r, 3),
                                  length=round(math.dist(a, b), 3)))
                out.append((name, to_rig(a), ang, to_rig(b)))
                parent, ppos, pang = name, to_rig(a), ang
            return out

        head = setup["head"]

        def off(p):                                       # a master point, carried with the head
            return (head[0][0] + p[0] - J["neck"][0], head[0][1] + p[1] - J["neck"][1])

        tail_c = []
        if "tail" in parts:
            line = C.data.get("hair_line") or C.data["hair"][1]
            tail_c = chain("tail", "head", head[0], head[1], [off(p) for p in line])
        cape_c = chain("cape", "waist", setup["waist"][0], setup["waist"][1], self.nodes) if "cape" in parts else []
        index = {b["name"]: i for i, b in enumerate(bones)}

        def region(name, master_joint, key):
            """the image placed so that its master joint sits on the bone's origin"""
            _, (x0, y0, w, h) = parts[name]
            cx, cy = x0 + w / 2 - (master_joint[0] + 0.5), (master_joint[1] + 0.5) - (y0 + h / 2)
            base = self.master_ang[key]
            a = math.radians(-base)
            return dict(path=name, x=round(cx * math.cos(a) - cy * math.sin(a), 3),
                        y=round(cx * math.sin(a) + cy * math.cos(a), 3), rotation=round(-base, 3), width=w, height=h)

        def placed(name, at, angle):
            """an image drawn on the sheet canvas at the ready pose, hung on a bone at `at`"""
            _, (x0, y0, w, h) = parts[name]
            cx, cy = x0 + w / 2 - at[0] - 0.5, at[1] + 0.5 - y0 - h / 2
            a = math.radians(-angle)
            return dict(path=name, x=round(cx * math.cos(a) - cy * math.sin(a), 3),
                        y=round(cx * math.sin(a) + cy * math.cos(a), 3), rotation=round(-angle, 3), width=w, height=h)

        def mesh(name, corners, weigh, cols=4, rows=12):
            """a grid over the image; `weigh` gives each vertex its [(bone, origin, angle, weight)]"""
            (x0, y0, x1, y1) = corners                                   # rig units
            verts, uvs, tris = [], [], []
            border = [(i, 0) for i in range(cols + 1)] + [(cols, j) for j in range(1, rows + 1)]
            border += [(i, rows) for i in range(cols - 1, -1, -1)] + [(0, j) for j in range(rows - 1, 0, -1)]
            order = border + [(i, j) for j in range(1, rows) for i in range(1, cols)]      # Spine: hull vertices first
            at = {v: n for n, v in enumerate(order)}
            for i, j in order:
                u, v = i / cols, j / rows
                px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
                uvs.extend((u, v))
                pick = weigh(px, py, u, v)
                total = sum(w for *_, w in pick)
                verts.append(len(pick))
                for bname, a, ang, wgt in pick:
                    lx, ly, _ = local((px, py), 0.0, a, ang)
                    verts.extend((index[bname], round(lx, 3), round(ly, 3), round(wgt / total, 4)))
            for j in range(rows):
                for i in range(cols):
                    a, b, c, d = at[(i, j)], at[(i + 1, j)], at[(i + 1, j + 1)], at[(i, j + 1)]
                    tris.extend((a, b, c, a, c, d))
            _, (_, _, w, h) = parts[name]
            return dict(type="mesh", path=name, uvs=uvs, triangles=tris, vertices=verts, hull=len(border), width=w, height=h)

        def along_chain(chain_bones):
            """weighted to the two chain bones nearest to the vertex"""
            def weigh(px, py, u, v):
                near = []
                for bname, a, ang, b in chain_bones:
                    ax, ay = b[0] - a[0], b[1] - a[1]
                    t = max(0.0, min(1.0, ((px - a[0]) * ax + (py - a[1]) * ay) / (ax * ax + ay * ay)))
                    near.append((math.hypot(px - a[0] - ax * t, py - a[1] - ay * t), bname, a, ang))
                near.sort()
                return [(bname, a, ang, 1.0 / (d + 0.4) ** 3) for d, bname, a, ang in near[:2]]
            return weigh

        draw = {}
        if "cape" in parts:                              # drawn on the canvas at the setup pose
            _, (x0, y0, w, h) = parts["cape"]
            a, b = to_rig((x0, y0)), to_rig((x0 + w, y0 + h))
            draw["cape"] = ("waist", mesh("cape", (a[0], a[1], b[0], b[1]), along_chain(cape_c)))
        if "tail" in parts:                              # cut from the master, so it sits relative to the neck
            _, (x0, y0, w, h) = parts["tail"]
            a, b = to_rig(off((x0 - 0.5, y0 - 0.5))), to_rig(off((x0 - 0.5 + w, y0 - 0.5 + h)))
            draw["tail"] = ("head", mesh("tail", (a[0], a[1], b[0], b[1]), along_chain(tail_c)))
        if "skirt" in parts:                             # held at the belt, its hem following the two legs
            _, (x0, y0, w, h) = parts["skirt"]

            def top(p):
                return (setup["hip"][0][0] + p[0] - J["hip"][0], setup["hip"][0][1] + p[1] - J["hip"][1])

            a, b = to_rig(top((x0 - 0.5, y0 - 0.5))), to_rig(top((x0 - 0.5 + w, y0 - 0.5 + h)))
            hip, back, front = [(n, to_rig(setup[n][0]), setup[n][1]) for n in ("hip", "hem_b", "hem_f")]

            def hang(px, py, u, v):
                low = v ** 1.3
                return [t for t in ((*hip, 1.0 - low), (*back, low * (1 - u)), (*front, low * u)) if t[3] > 0.001]

            draw["skirt"] = ("hip", mesh("skirt", (a[0], a[1], b[0], b[1]), hang, cols=6, rows=8))

        for k in "nf":
            art = "f" if k == "n" else "n"
            draw["uarm_" + k] = ("uarm_" + k, region("uarm_" + k, J["sh_n"], "uarm"))
            draw["farm_" + k] = ("farm_" + k, region("farm_" + k, J["el_n"], "farm"))
            draw["shin_" + k] = ("shin_" + k, region("shin_" + k, J["knee_" + art], "shin"))
            draw["foot_" + k] = ("foot_" + k, region("foot", J["ankle_f"], "foot"))
            draw["thigh_" + k] = ("thigh_" + k, region("thigh_" + k, J["hip_n"], "thigh"))
        draw["waist"] = ("hip", region("waist", J["hip"], "hip"))
        draw["chest"] = ("waist", region("chest", (J["hip"][0], J["hip"][1] - C.waist_up), "waist"))
        draw["head"] = ("head", region("head", J["neck"], "head"))
        if "pauld" in parts:                             # the pauldron rides the chest at the near shoulder
            px, py, _ = local(to_rig(setup["uarm_n"][0]), 0.0, to_rig(setup["waist"][0]), setup["waist"][1])
            pa = region("pauld", J["sh_n"], "waist")
            pa["x"], pa["y"] = round(pa["x"] + px, 3), round(pa["y"] + py, 3)
            draw["pauld"] = ("waist", pa)
        if "weapon" in parts:                            # folk carry nothing: their weapon picture is empty
            draw["weapon"] = ("weapon", placed("weapon", setup["weapon"][0], 0.0))
        if "weapon2" in parts:
            draw["weapon2"] = ("weapon2", placed("weapon2", setup["weapon2"][0], 0.0))
        if "shield" in parts:
            draw["shield"] = ("shield", placed("shield", setup["shield"][0], setup["shield"][1]))

        back_to_front = ("cape", "tail", "uarm_f", "farm_f", "weapon2", "shin_f", "foot_f", "thigh_f", "shin_n", "foot_n",
                         "thigh_n", "skirt", "waist", "chest", "head", "shield", "uarm_n", "farm_n", "pauld", "weapon")
        names = [n for n in back_to_front if n in draw]
        slots = [dict(name=n, bone=draw[n][0], attachment=n) for n in names]
        attach = {n: {n: draw[n][1]} for n in names}
        return dict(skeleton=dict(spine="4.2.00", images="./images/"), bones=bones, slots=slots,
                    skins=[dict(name="default", attachments=attach)], animations={})


# ---------------------------------------------------------------------------------------------- keys
# cubic Bezier handles (time fraction, value fraction) that reproduce cast2's eases exactly
CURVE = dict(smooth=(1 / 3, 0.0, 2 / 3, 1.0), snap=(1 / 3, 1.0, 2 / 3, 1.0), slow=(1 / 3, 0.0, 2 / 3, 1 / 3))
KEYED = ("waist", "head", "uarm_n", "uarm_f", "farm_n", "farm_f", "weapon")     # authored keys, editable in Rigby
# one key per frame: ground contact, the lift of a travelling foot, and what hangs from the arms and legs
BAKED = ("hip", "foot_n", "foot_f", "shield", "hem_b", "hem_f")
CAPE = ("cape1", "cape2", "cape3", "cape4")


def timeline(points, names):
    """[(seconds, values, ease used to ARRIVE)] -> Spine keys; the curve sits on the key a segment starts from"""
    out = []
    for i, (t, values, _) in enumerate(points):
        key = {n: round(v, 3) for n, v in zip(names, values)}
        if t:
            key["time"] = round(t, 3)
        if i + 1 < len(points):
            t1, v1, ease = points[i + 1]
            if ease == "hold":
                key["curve"] = "stepped"
            elif ease in CURVE and any(abs(a - b) > 1e-4 for a, b in zip(values, v1)):
                x1, y1, x2, y2 = CURVE[ease]
                key["curve"] = [round(q, 4) for a, b in zip(values, v1)
                                for q in (t + (t1 - t) * x1, a + (b - a) * y1, t + (t1 - t) * x2, a + (b - a) * y2)]
        out.append(key)
    return out


class Track:
    """rotate and translate keys for one bone, turning the short way from key to key"""

    def __init__(self, setup):
        self.sx, self.sy, self.sr = setup
        self.rot, self.pos, self.last = {}, {}, 0.0

    def add(self, t, loc, ease):
        x, y, r = loc
        r = self.last + wrap(r - self.sr - self.last)
        self.last = r
        self.rot[t] = ((r,), ease)
        self.pos[t] = ((x - self.sx, y - self.sy), ease)

    def keys(self):
        def pts(d):
            return [(t, *d[t]) for t in sorted(d)]
        return dict(rotate=timeline(pts(self.rot), ("value",)), translate=timeline(pts(self.pos), ("x", "y")))


def animate(rig, sk):
    """-> (animations for the skeleton, [(clip, loop)], {clip: the sampled poses}, {clip: the solved joints})"""
    C = rig.C
    setup = rig.locals_of(rig.setup)
    bones = {b["name"]: b for b in sk["bones"]}
    cape = [n for n in CAPE if n in bones]
    cape_setup = {n: (bones[n]["x"], bones[n]["y"], bones[n]["rotation"]) for n in cape}
    clips = rig.moves.clips()
    keyed, baked = list(KEYED), [n for n in BAKED if n in rig.parent]
    if "weapon2" in rig.parent:
        keyed.append("weapon2")
    if C.is_bow or any(pose["grip"] or pose["pull"] for _, keys, _ in clips for _, pose, _ in keys):
        # a hand that holds on to something has to be solved on every frame, and so does the arm it holds on to
        baked += [n for n in keyed if n.startswith(("uarm", "farm", "weapon"))]
        keyed = [n for n in keyed if n not in baked]
    anims, sampled, solved = {}, {}, {}
    for name, keys, loop in clips:
        poses = pm.sample(keys, loop=loop)
        joints = [pm.solve(C, p) for p in poses]
        total = sum(ms for ms, _, _ in keys[1:]) / 1000
        track = {n: Track(setup[n]) for n in keyed + baked}
        track.update({n: Track(cape_setup[n]) for n in cape})

        t = 0.0
        for i, (ms, pose, ease) in enumerate(keys):
            t += ms / 1000 if i else 0.0
            loc = rig.locals_of(rig.world(pose, pm.solve(C, pose)))
            for n in keyed:
                lag = 0.05 if n == "head" else 0.07 if n.endswith("arm_f") else 0.0
                if lag and i == 0:
                    track[n].add(lag, loc[n], "linear")
                track[n].add(round(min(total, t + lag) if i else 0.0, 3), loc[n], ease)

        cloth = pm.Chain(pm.cape_links(C))
        if loop and cape:                                             # run it once first so the loop joins up
            for s in joints:
                cloth.step(pm.cape_anchor(C, s))
        first = None
        for i, (p, s) in enumerate(zip(poses, joints)):
            when = i * pm.FRAME / 1000
            world = rig.world(p, s)
            loc = rig.locals_of(world)
            for n in baked:
                track[n].add(when, loc[n], "linear")
            frame = {}
            if cape:
                pts = cloth.step(pm.cape_anchor(C, s))
                ppos, pang = to_rig(world["waist"][0]), world["waist"][1]
                for k, n in enumerate(cape):
                    ang = rang(pts[k], pts[k + 1])
                    frame[n] = local(to_rig(pts[k]), ang, ppos, pang)
                    ppos, pang = to_rig(pts[k]), ang
            first = first or (loc, frame)
            for n in cape:
                track[n].add(when, frame[n], "linear")
        if loop:                                                      # close the loop on its first frame
            for n in baked:
                track[n].add(total, first[0][n], "linear")
            for n in cape:
                track[n].add(total, first[1][n], "linear")
        anims[name] = dict(bones={n: tr.keys() for n, tr in track.items()})
        sampled[name], solved[name] = poses, joints
    return anims, [(name, loop) for name, _, loop in clips], sampled, solved


def rig_json(rig):
    sk = rig.skeleton()
    sk["ik"] = [dict(name="leg_" + s, order=i, bones=["thigh_" + s, "shin_" + s], target="foot_" + s, bendPositive=False)
                for i, s in enumerate("nf")]
    if "tail" in rig.parts:
        sk["physics"] = [dict(name="p_tail%d" % i, order=i + 1, bone="tail%d" % i, rotate=1, inertia=0.3, strength=130,
                              damping=0.7, gravity=0) for i in (1, 2, 3)]
    sk["animations"], loops, poses, joints = animate(rig, sk)
    return sk, loops, poses, joints


# ---------------------------------------------------------------------------------------------- render
def save_work(parts, project, path):
    """the .rigby work file, to open and pose by hand"""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        z.writestr("project.json", project)
        for name, (img, _) in parts.items():
            f = io.BytesIO()
            Image.fromarray(unpack(img), "RGBA").save(f, "PNG", compress_level=1)
            z.writestr(f"images/{name}.png", f.getvalue())


class Renderer:
    """the Node process that draws; it can stay running between builds"""

    def __init__(self):
        self.node = subprocess.Popen(["node", str(Path(__file__).with_name("paint_rigby_render.mjs")), str(RIGBY_SRC)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def ask(self, head, pixels):
        job = json.dumps(head).encode() + b"\n"
        self.node.stdin.write(struct.pack("<I", len(job) + pixels.nbytes))
        self.node.stdin.write(job)
        self.node.stdin.write(pixels)
        self.node.stdin.flush()
        size = self.node.stdout.read(4)
        if len(size) < 4:
            raise RuntimeError("the Rigby renderer stopped; its message is above")
        return self.node.stdout.read(struct.unpack("<I", size)[0])

    def close(self):
        self.node.stdin.close()
        self.node.wait()


def shares(counts, loops, n=4):
    """split the clips between n workers so that the busiest has as little to do as possible"""
    bins = [[0, []] for _ in range(n)]
    for name in sorted(counts, key=counts.get, reverse=True):
        least = min(bins, key=lambda b: b[0])
        least[0] += counts[name]
        least[1].append(dict(name=name, loop=dict(loops)[name]))
    return [b[1] for b in bins]


def render_job(renderer, sk, atlas, pixels, counts, loops):
    """-> ({clip: [frames on the sheet's 200x104 canvas]}, the .rigby project JSON)"""
    out = renderer.ask(dict(skeleton=sk, atlas=atlas, page=[pixels.shape[1], pixels.shape[0]],
                            workers=shares(counts, loops)), pixels)
    cut = out.index(b"\n")
    head = json.loads(out[:cut])
    at, res = cut + 1, {}
    for c in head["clips"]:
        w, h, (ox, oy), n = c["width"], c["height"], c["origin"], c["count"]
        x, y = int(round(OX - ox)), int(round(GROUND - oy))        # where the frame's corner falls on the canvas
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        f = np.frombuffer(out, np.uint8, w * h * 4 * n, at).reshape(n, h, w, 4)
        at += w * h * 4 * n
        canvas = np.zeros((n, H, W, 4), np.uint8)
        canvas[:, y0:y1, x0:x1] = f[:, y0 - y:y1 - y, x0 - x:x1 - x]
        res[c["name"]] = list(canvas)
    return {n: res[n] for n, _ in loops}, head["project"]


MAGENTA = np.frombuffer(bytes((255, 0, 255, 0)), np.uint32)[0]


def bow_string(C, p, s, img):
    """the string, from the bow's tips to the drawing hand or straight, and the arrow on it"""
    spec = pm.weapon_spec(C)
    bx, by = pm.held_at(C, s)
    dx, dy = pm.along(p["w"])
    half = spec["length"] / 2
    tips = [(bx - dy * k * half - dx * 3.5, by + dx * k * half - dy * 3.5) for k in (-1, 1)]
    nock = (s["hand_n"][0], s["hand_n"][1]) if p["draw"] > 0.5 else (bx - dx * 3.5, by - dy * 3.5)
    im = Image.fromarray(img, "RGBA")
    d = ImageDraw.Draw(im)
    ink = tuple(int(v) for v in pr.INK) + (255,)
    for tip in tips:
        d.line([tip, nock], fill=ink)
    if p["arrow"] > 0.5:
        end = (bx + dx * 5, by + dy * 5)
        d.line([nock, end], fill=tones("umber")[1] + (255,))
        d.point([end, (end[0] + dx, end[1] + dy)], fill=tones("slate")[0] + (255,))
        d.point([(nock[0] - dy, nock[1] + dx), (nock[0] + dy, nock[1] - dx)], fill=tones("ember")[1] + (255,))
    return np.array(im)


PLUS = np.array(((0, 1, 0), (1, 1, 1), (0, 1, 0)), bool)      # pixels touching by a side


def join_slivers(img, small=pr.SMALL):
    """A limb peeking out from behind another is walled off by that one's outline and reads as a loose object.  A patch
    of `small` pixels or fewer joins the larger shape across one line of outline.  With none there it is left alone: a
    dagger is made of small patches.  Changes `img` (a canvas, before the effects) in place."""
    v = img.view(np.uint32)[..., 0]
    ink = np.frombuffer(bytes((*pr.INK, 255)), np.uint32)[0]
    labels, n = ndimage.label((v >= 0x80000000) & (v != ink))
    if not n:
        return
    sizes = np.bincount(labels.ravel(), minlength=n + 1)
    boxes = ndimage.find_objects(labels)
    for k in np.flatnonzero(sizes[1:] <= small) + 1:
        ys, xs = boxes[k - 1]
        box = slice(max(0, ys.start - 2), ys.stop + 2), slice(max(0, xs.start - 2), xs.stop + 2)
        near, pix = labels[box], v[box]
        patch = near == k
        wall = ndimage.binary_dilation(patch, PLUS) & (pix == ink)
        big = (near > 0) & (sizes[near] > small)
        bridge = wall & ndimage.binary_dilation(big, PLUS)
        for y, x in zip(*np.nonzero(bridge)):                  # the line takes the colour of the shape it joins
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < pix.shape[0] and 0 <= xx < pix.shape[1] and big[yy, xx]:
                    pix[y, x] = pix[yy, xx]
                    break


def with_fx(C, clip_frames, poses, joints):
    """cast2's weapon effects on Rigby's frames"""
    d = C.design
    blade = d["weapon"].get("blade", "slate")
    ctx = dict(blade_fam=d["materials"][blade][0], fx_fam=anim.fx_family(d), enemy=(OX + anim.ENEMY, GROUND - 24),
               launch=(OX + 20, GROUND - 30), ground=GROUND, history=[])
    loosed = ("bolt", "orb", "wave", "arrow")
    for p, s in zip(poses, joints):                                   # where this clip's spell or arrow starts
        if any(f.startswith(loosed) for f in p["fx"]):
            ctx["launch"] = pm.blade_ends(C, p, s)[1]
            break
    out, prev = [], None
    for p, s, img in zip(poses, joints, clip_frames):
        v = img.view(np.uint32)[..., 0]                      # Rigby's alpha is already 0 or 255
        hard = v >= 0x80000000
        img = np.where(hard, v | 0xFF000000, MAGENTA).view(np.uint8).reshape(H, W, 4)
        join_slivers(img)
        if C.is_bow and "gone" not in p["fx"]:
            img = bow_string(C, p, s, img)
        ends = pm.blade_ends(C, p, s)
        ctx["body_mask"] = hard
        raw = img
        if p["fx"]:
            img = anim.apply_fx(img, p["fx"], prev, ends, ctx)
        ctx["history"].append((raw, hard))
        prev = ends
        out.append(img)
    return out


def _kiln_v2_core():
    """kiln_v2/cast/core.py, loaded by path (it needs only numpy), for its PNG writer"""
    mod = sys.modules.get("kiln_v2_cast_core")
    if mod is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("kiln_v2_cast_core", TOOLS.parent / "kiln_v2" / "cast" / "core.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules["kiln_v2_cast_core"] = mod
    return mod


def save_sheet(res, path):
    """one row per clip, magenta behind; written by kiln_v2's PNG writer (Up filter, deflate on several cores)"""
    cols = max(map(len, res.values()))
    sheet = np.empty((H * len(res), cols * W, 4), np.uint8)
    px = sheet.view(np.uint32)[..., 0]
    px[:] = MAGENTA
    for r, frames in enumerate(res.values()):
        for c, f in enumerate(frames):
            px[r * H:(r + 1) * H, c * W:(c + 1) * W] = f.view(np.uint32)[..., 0]
    _kiln_v2_core().write_png(path, sheet)


def save_gif(res, path, scale=3, bg=(62, 54, 80)):
    """the same picture anim.save makes, with one shared palette built from the pixels that differ from the backdrop"""
    back = Image.new("RGBA", (W, H), bg + (255,))
    post, px = anim.dummy(H, anim.lowest(res["stand"][0]), OX + anim.ENEMY)
    back.alpha_composite(post, (px, 0))
    back = np.array(back)[..., :3].astype(np.uint32)
    packed_back = (back[..., 0] << 16) | (back[..., 1] << 8) | back[..., 2]
    seq, ends = [], [0]
    for frames in res.values():
        seq += frames + [frames[-1]] * 6
        ends.append(len(seq))
    f = np.stack(seq).reshape(-1, 4)
    on = np.flatnonzero(f[:, 3])
    top, under = f[on].astype(np.uint32), back.reshape(-1, 3)[on % (W * H)]
    a = top[:, 3:]
    rgb = (top[:, :3] * a + under * (255 - a) + 127) // 255
    packed = (rgb[:, 0] << 16) | (rgb[:, 1] << 8) | rgb[:, 2]
    colours = np.unique(np.concatenate([packed, np.unique(packed_back)]))
    if len(colours) > 256:
        raise ValueError(f"{len(colours)} colours: too many for one GIF palette")
    index = np.tile(np.searchsorted(colours, packed_back).astype(np.uint8).ravel(), len(seq))
    index[on] = np.searchsorted(colours, packed)
    index = index.reshape(len(seq), H, W)
    palette = [int(c >> s) & 255 for c in colours for s in (16, 8, 0)]

    def encode(k):
        """one clip as a GIF of its own; a clip starts on a new picture, so no held frame is split"""
        ims = []
        for frame in index[ends[k]:ends[k + 1]]:
            im = Image.fromarray(frame, "P").resize((W * scale, H * scale), Image.NEAREST)
            im.putpalette(palette)
            ims.append(im)
        part = Path(f"{path}.{k}.part")                        # a real file lets Pillow encode outside Python's lock
        ims[0].save(part, "GIF", save_all=True, append_images=ims[1:], duration=anim.FRAME_MS, loop=0, optimize=False)
        data = part.read_bytes()
        part.unlink()
        return data

    Path(path).write_bytes(join_gifs(list(POOL.map(encode, range(len(res))))))


def join_gifs(parts):
    """GIFs sharing a size and palette, as one: the first one's header, then every part's frames"""
    def frames_at(g):
        i = 13 + (3 * 2 ** ((g[10] & 7) + 1) if g[10] & 0x80 else 0)          # signature, screen, palette
        while g[i] == 0x21 and g[i + 1] != 0xF9:                             # loop count and comments
            i += 2
            while g[i]:
                i += g[i] + 1
            i += 1
        return i

    end = 13 + (3 * 2 ** ((parts[0][10] & 7) + 1) if parts[0][10] & 0x80 else 0)      # where the palette stops
    assert all(p[6:end] == parts[0][6:end] for p in parts), "the parts do not share one size and palette"
    return b"".join([parts[0][:-1], *(p[frames_at(p):-1] for p in parts[1:]), b";"])


WARNINGS = []      # what a build found wrong; the worker hands these back to the caller


def warn(text):
    WARNINGS.append("WARNING " + text)
    print(WARNINGS[-1], file=sys.stderr)


def knee_bend(C):
    """degrees each knee is bent in the ready pose"""
    s = pm.solve(C, pm.Moves(C).guard)
    return [round(abs(wrap(rang(s["hip_" + k], s["knee_" + k]) - rang(s["knee_" + k], s["ankle_" + k])))) for k in "nf"]


def build(key, renderer=None):
    """one character; pass a running Renderer to skip Node's start"""
    own = renderer is None
    renderer = renderer or Renderer()                 # Node loads Rigby while the parts are cut and keyed
    folder = RIGS / key
    folder.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    C = pr.Char(key)
    pm.measure(C)
    if max(knee_bend(C)) > 20:
        warn(f"{key}: stands with knees bent {knee_bend(C)} degrees")
    rig = Rig(C)
    atlas, pixels, saved = write_atlas(rig.parts, folder, key)
    sk, loops, poses, joints = rig_json(rig)
    (folder / f"{key}.json").write_text(json.dumps(sk), encoding="utf-8")
    res, project = render_job(renderer, sk, atlas, pixels, {n: len(p) for n, p in poses.items()}, loops)
    old_darker, old_line = anim._darker, anim._line_like
    anim._darker = lambda c, fi: old_darker(c, fi) if fi else tuple(int(v * 0.68) for v in c)
    anim._line_like = lambda c, fi: old_line(c, fi) if fi else anim._lum(c) < 30
    try:
        res = {n: with_fx(C, res[n], poses[n], joints[n]) for n in res}
    finally:
        anim._darker, anim._line_like = old_darker, old_line
    gif = THREADS.submit(save_gif, res, OUT / f"{key}_rigby_anim.gif")
    work = THREADS.submit(save_work, rig.parts, project, folder / f"{key}.rigby")
    save_sheet(res, OUT / f"{key}_rigby_sheet.png")
    gif.result(), work.result(), saved.result()
    if own:
        renderer.close()
    return res


def build_all(keys=(), renderer=None):
    """the named characters, or every one that has been set up -> {key: {clip: frames}}"""
    keys = list(keys) or list(paint_chars.CHARS)
    own = renderer is None
    renderer = renderer or Renderer()
    try:
        return {key: build(key, renderer) for key in keys}
    finally:
        if own:
            renderer.close()


def main():
    keys = [a for a in sys.argv[1:] if not a.startswith("-")]
    for key, res in build_all(keys).items():
        if "--strips" in sys.argv:
            for name in res:
                pm.strip(res[name], OUT / f"strip_{key}_{name}.png", step=2 if len(res[name]) > 16 else 1)
        print(key, {n: len(f) for n, f in res.items()})


if __name__ == "__main__":
    main()
