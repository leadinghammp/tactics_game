"""cast2 - battle figures from scratch (2026-12-08).

A figure is a 3D body of oval cross-sections ("rings") seen 3/4 from the front, drawn straight at its final
size.  The rules that keep it clean frame to frame:

  fixed layers   every part has one draw slot for the whole animation (far arm, far leg, near leg, skirt, torso,
                 cape-front, head, hair, near arm, weapon); nothing swaps unless a key says so
  stuck shading  a pixel's tone comes from the surface normal of its own part under one fixed light, so light and
                 shade move only as smoothly as the part turns
  crisp edges    parts are filled as polygons (no anti-aliasing, no downsampling); each part's outline is drawn in
                 its own material's line tone; staircase corners are cleaned to single-pixel diagonals and lone
                 tone pixels join their neighbours
  master palette every tone is a step of the project's master palette (highlight, base, shade, line)

World units are pixels: x forward (toward the enemy, screen right), y up, z toward the near side.
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PALETTE = json.loads((ROOT / "graphics" / "master_palette.json").read_text())

YAW = math.radians(45)                  # 3/4 toward the viewer
PITCH = math.radians(float(os.environ.get("CAST2_PITCH", "12")))   # camera looking slightly down
LIGHT = np.array([-0.62, 0.58, 0.45])   # screen space: from the upper left and in front
LIGHT = LIGHT / np.linalg.norm(LIGHT)
N_RING = 20
CLEAN_CORNERS = False


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# shade sets that are not a master family but use only master colours: (family, step) for highlight, base, shade, line
VIRTUAL = {
    "charcoal": [("ink", 4), ("ink", 5), ("ink", 6), ("ink", 7)],
    "grey": [("ink", 2), ("ink", 3), ("ink", 5), ("ink", 7)],
    "darkslate": [("slate", 1), ("slate", 2), ("slate", 3), ("slate", 4)],
    "darkumber": [("umber", 1), ("umber", 2), ("umber", 3), ("umber", 4)],
    "navy": [("cerulean", 2), ("cerulean", 3), ("cerulean", 4), ("ink", 7)],
    "royal": [("cerulean", 1), ("cerulean", 2), ("cerulean", 3), ("cerulean", 4)],
    "crimson": [("ember", 1), ("ember", 2), ("ember", 3), ("ember", 4)],
    "forest": [("jade", 1), ("jade", 2), ("jade", 3), ("jade", 4)],
    "darkplum": [("plum", 1), ("plum", 2), ("plum", 3), ("plum", 4)],
    "brass": [("gold", 1), ("gold", 2), ("gold", 3), ("gold", 4)],
    "teal": [("cerulean", 0), ("jade", 1), ("jade", 2), ("jade", 4)],
    "tan": [("skin_fair", 1), ("skin_fair", 2), ("skin_fair", 3), ("skin_fair", 4)],
    "skin_dark": [("skin_deep", 1), ("skin_deep", 2), ("skin_deep", 3), ("skin_deep", 4)],
    "auburn": [("ember", 1), ("ember", 2), ("umber", 2), ("umber", 4)],
}


def tones(family):
    """master family -> (highlight, base, shade, line); the 8-step ink family maps evenly"""
    if family in VIRTUAL:
        return tuple(hexrgb(PALETTE[f][i]) for f, i in VIRTUAL[family])
    r = [hexrgb(c) for c in PALETTE[family]]
    if len(r) == 5:
        return r[0], r[1], r[2], r[4]
    return r[0], r[1], r[3], r[6]                 # the neutrals: light cloth, not grey


def _rev():
    out = {}
    for f in list(PALETTE) + list(VIRTUAL):
        for i, c in enumerate(tones(f)):
            out.setdefault(c, (f, i))
    return out


REV = _rev()                                  # colour -> (shade set, tone): highlight 0, base 1, shade 2, line 3


# ---------------------------------------------------------------------------------------------- 3D helpers
def v3(x, y, z=0.0):
    return np.array([x, y, z], float)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def rot_y(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c])


def project(p, origin):
    """world -> (screen x, screen y, depth toward the viewer)"""
    X, Y, Z = view(p[0], p[1], p[2])
    return origin[0] + X, origin[1] - Y, Z


def view(x, y, z):
    """world vector -> camera (screen right, screen up, toward the viewer); arrays welcome"""
    c, s = math.cos(YAW), math.sin(YAW)
    X = x * c - z * s
    Zy = x * s + z * c
    cp, sp = math.cos(PITCH), math.sin(PITCH)
    return X, y * cp - Zy * sp, Zy * cp + y * sp


def frame_of(axis, side=v3(0, 0, 1)):
    """two unit vectors across `axis`: u (in the plane of axis and forward), l (lateral)"""
    a = unit(axis)
    l = unit(side - a * np.dot(side, a))
    if np.linalg.norm(l) < 1e-6:
        l = v3(0, 0, 1)
    u = np.cross(l, a)
    return u, l


@dataclass
class Ring:
    c: np.ndarray            # centre (world)
    u: np.ndarray            # unit across, forward-ish
    l: np.ndarray            # unit across, lateral
    ru: float                # radius along u
    rl: float                # radius along l
    mat: str = ""            # material of the band that starts at this ring

    def points(self, n=N_RING):
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        return self.c[None] + np.cos(t)[:, None] * self.u[None] * self.ru + np.sin(t)[:, None] * self.l[None] * self.rl


@dataclass
class Part:
    name: str
    rings: list                         # consecutive rings; each pair is one solid section
    slot: int                           # fixed draw order
    mats: list = field(default_factory=list)   # material per section (len = len(rings) - 1)
    far: bool = False                   # one tone darker overall (depth)
    flat: dict = field(default_factory=dict)   # extra pixels {(x, y): (family, tone)} drawn on top
    decals: list = field(default_factory=list)  # surface rules: band / line / folds (see Canvas.draw)
    stamps: list = field(default_factory=list)  # (3D point, normal or None, [(dx, dy, family, tone)])
    flat_ok: bool = False                       # stamps may go outside the part's own pixels
    shade_at: float = 0.6                       # light level below which the shade tone starts
    casts: bool = False                         # darkens what is behind its lower-right edge (near arm)


# ---------------------------------------------------------------------------------------------- raster
def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 3))))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def fill(poly, W, H):
    im = Image.new("1", (W, H), 0)
    if len(poly) >= 3:
        ImageDraw.Draw(im).polygon([(x - 0.5, y - 0.5) for x, y in poly], fill=1)
    return np.asarray(im, bool)


class Canvas:
    def __init__(self, W, H, origin):
        self.W, self.H, self.origin = W, H, origin
        self.rgb = np.zeros((H, W, 3), np.uint8)
        self.a = np.zeros((H, W), bool)
        self.owner = np.full((H, W), -1, int)

    def section_mask(self, r0, r1):
        """screen mask of the solid between two rings; per pixel: t along it, the surface angle and the 3D normal"""
        P0 = np.array([project(p, self.origin) for p in r0.points()])
        P1 = np.array([project(p, self.origin) for p in r1.points()])
        m = fill(hull(np.concatenate([P0[:, :2], P1[:, :2]])), self.W, self.H)
        ys, xs = np.nonzero(m)
        if not len(xs):
            return m, None
        c0, c1 = np.array(project(r0.c, self.origin)), np.array(project(r1.c, self.origin))
        ax = c1[:2] - c0[:2]
        L = np.linalg.norm(ax)
        ax = ax / L if L > 1e-6 else np.array([0.0, 1.0])
        perp = np.array([-ax[1], ax[0]])
        px = np.stack([xs + 0.0, ys + 0.0], -1)
        t = np.clip(((px - c0[:2]) @ ax) / max(L, 1e-6), 0, 1)
        # the ring at t, sampled all round; the pixel takes the front-facing angle whose point lies at its offset
        th = np.linspace(-math.pi, math.pi, 48, endpoint=False)
        lerp = lambda a, b: a[None] + (b - a)[None] * t[:, None]                     # noqa: E731
        c, u, l = lerp(r0.c, r1.c), lerp(r0.u, r1.u), lerp(r0.l, r1.l)
        ru = (r0.ru + (r1.ru - r0.ru) * t)[:, None, None]
        rl = (r0.rl + (r1.rl - r0.rl) * t)[:, None, None]
        cs, sn = np.cos(th)[None, :, None], np.sin(th)[None, :, None]
        P3 = c[:, None] + u[:, None] * ru * cs + l[:, None] * rl * sn                    # n x K x 3
        N3 = u[:, None] * cs / np.maximum(ru, 0.3) + l[:, None] * sn / np.maximum(rl, 0.3)
        N3 /= np.linalg.norm(N3, axis=-1, keepdims=True) + 1e-9
        X, Y, _ = view(P3[..., 0], P3[..., 1], P3[..., 2])
        X, Y = self.origin[0] + X, self.origin[1] - Y
        NX, NY, NZ = view(N3[..., 0], N3[..., 1], N3[..., 2])
        cen = c0[:2][None] + (c1[:2] - c0[:2])[None] * t[:, None]
        off = (X - cen[:, 0:1]) * perp[0] + (Y - cen[:, 1:2]) * perp[1]
        o = (px - cen) @ perp
        cost = np.abs(off - o[:, None]) + (NZ < -0.05) * 1e3
        k = cost.argmin(1)
        i = np.arange(len(k))
        n = np.stack([NX[i, k], NY[i, k], NZ[i, k]], -1)
        return m, dict(ys=ys, xs=xs, t=t, theta=np.degrees(th[k]), n=n)

    def draw(self, part, design):
        mask = np.zeros((self.H, self.W), bool)
        tone_px = {}
        nsec = max(1, len(part.rings) - 1)
        for i, (r0, r1) in enumerate(zip(part.rings, part.rings[1:])):
            m, g = self.section_mask(r0, r1)
            if g is None:
                continue
            base_mat = part.mats[i] if i < len(part.mats) else part.mats[-1]
            new = m[g["ys"], g["xs"]] & ~mask[g["ys"], g["xs"]]
            lam = g["n"] @ LIGHT
            for y, x, t, th, lv, ok in zip(g["ys"], g["xs"], g["t"], g["theta"], lam, new):
                if not ok:
                    continue
                if part.far:
                    lv -= 0.18
                tg = (i + t) / nsec
                mat, force = base_mat, None
                for d in part.decals:
                    kind = d[0]
                    if kind == "band" and d[1] <= tg <= d[2]:
                        mat, force = d[3], d[4]
                    elif kind == "line" and d[3] <= tg <= d[4] and abs((th - d[1] + 180) % 360 - 180) <= d[2]:
                        mat, force = d[5], d[6]
                    elif kind == "diag" and d[4] <= tg <= d[5]:          # a strap winding round: centre angle moves with t
                        cen = d[1] + (d[2] - d[1]) * (tg - d[4]) / max(1e-6, d[5] - d[4])
                        if abs((th - cen + 180) % 360 - 180) <= d[3]:
                            mat, force = d[6], d[7]
                    elif kind == "folds" and d[3] <= tg <= d[4] and math.cos(math.radians(d[1] * (th - d[2]))) > d[5]:
                        force = "fold"
                rim = design["materials"][mat][1]
                tone = 2 if lv < part.shade_at else (0 if (rim and lv > 0.86) else 1)
                if force == "fold":
                    tone = 2 if tone == 1 else tone
                elif force is not None:
                    tone = force
                tone_px[(x, y)] = (mat, tone)
            mask |= m
        # lone tones join their neighbours (same material)
        clean = {}
        for (x, y), (mat, t) in tone_px.items():
            nb = [tone_px.get(q) for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))]
            same = [n[1] for n in nb if n and n[0] == mat]
            if same and t not in same:
                t = max(set(same), key=same.count)
            clean[(x, y)] = (mat, t)
        for (x, y), (mat, t) in clean.items():
            self.rgb[y, x] = tones(design["materials"][mat][0])[t]
        # outline: the part's own border, in the line tone of the material under it
        edge = mask & ~(np.roll(mask, 1, 0) & np.roll(mask, -1, 0) & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
        edge = edge if not CLEAN_CORNERS else pixel_perfect(edge, mask)
        for y, x in zip(*np.nonzero(edge)):
            mat = clean.get((x, y), (part.mats[0] if part.mats else "", 1))[0]
            if mat:
                self.rgb[y, x] = tones(design["materials"][mat][0])[3]
        # cast shadow: a limb in front darkens what is already drawn just below-right of it (away from the light),
        # so an arm in the same cloth as the body behind it still reads as an arm
        if part.casts:
            sh = np.zeros_like(mask)
            sh[1:, 1:] |= mask[:-1, :-1]
            sh[:, 1:] |= mask[:, :-1]
            sh &= self.a & ~mask
            for y, x in zip(*np.nonzero(sh)):
                c = tuple(int(v) for v in self.rgb[y, x])
                fi = REV.get(c)
                if fi and fi[1] < 2:
                    self.rgb[y, x] = tones(fi[0])[2]
                elif fi and fi[1] == 2:
                    self.rgb[y, x] = tones(fi[0])[3]
        # stamps: small fixed pixel patterns at 3D points (eyes, buttons, buckles), only on the side facing us
        for point, normal, pattern in part.stamps:
            x0, y0, _ = project(point, self.origin)
            if normal is not None and view(*normal)[2] < -0.15:
                continue
            for dx, dy, fam, tn in pattern:
                x, y = int(round(x0)) + dx, int(round(y0)) + dy
                if 0 <= x < self.W and 0 <= y < self.H and (mask[y, x] or part.flat_ok):
                    self.rgb[y, x] = tones(fam)[tn]
                    mask[y, x] = True
        for (x, y), mat in part.flat.items():
            if 0 <= x < self.W and 0 <= y < self.H:
                fam, tn = mat
                self.rgb[y, x] = tones(fam)[tn]
                mask[y, x] = True
        self.a |= mask
        self.owner[mask] = part.slot

    def image(self):
        out = np.zeros((self.H, self.W, 4), np.uint8)
        out[..., :3] = self.rgb
        out[..., 3] = self.a * 255
        out[~self.a, :3] = (255, 0, 255)
        return out


def pixel_perfect(edge, mask):
    """remove the inner pixel of every L-shaped corner of a 1 px border (it becomes fill)"""
    e = edge.copy()
    H, W = e.shape
    for y, x in zip(*np.nonzero(edge)):
        def on(dy, dx):
            yy, xx = y + dy, x + dx
            return 0 <= yy < H and 0 <= xx < W and e[yy, xx]
        for (a, b) in (((-1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, -1)), ((0, -1), (-1, 0))):
            if on(*a) and on(*b) and not on(a[0] + b[0], a[1] + b[1]):
                # an L corner: drop the corner pixel only if the shape stays closed without it
                opp = (-a[0] - b[0], -a[1] - b[1])
                if not (0 <= y + opp[0] < H and 0 <= x + opp[1] < W and mask[y + opp[0], x + opp[1]]) or True:
                    inside = 0 <= y + opp[0] < H and 0 <= x + opp[1] < W and mask[y + opp[0], x + opp[1]] \
                        and not e[y + opp[0], x + opp[1]]
                    if inside:
                        e[y, x] = False
                        break
    return e
