#!/usr/bin/env python3
"""battle_puppet.py - one generated base knight, cut into parts with the rig's labels, re-posed per frame.

Why: redrawing every frame with a diffusion model loses limbs and moves the head (and takes ~20 min per row). Here the model draws the
character ONCE (a base pose with separated limbs); every animation frame is the same painted parts moved by the skeleton, so identity,
limbs and head position cannot drift, and a whole row renders in seconds.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                    # noqa: E402

G = 128                                    # hi-res grid: 2 per cell unit
BASE = br.P(root=(22, 38), lean=2, head=0, sw=(10, -15), sh=(65, 55), ln=(108, 92), lf=(70, 88), blade=-45, cape=(-9, 3), shield_off=(5, 1))
IDS = dict(head=1, torso=2, cape=3, ln_thigh=4, ln_shin=5, ln_foot=6, lf_thigh=7, lf_shin=8, lf_foot=9, sh_upper=10, sh_fore=11,
           shield=12, sw_upper=13, sw_fore=14, blade=15)
ORDER = ["lf_thigh", "lf_shin", "lf_foot", "cape", "torso", "ln_thigh", "ln_shin", "ln_foot", "head", "sh_upper", "sh_fore", "shield",
         "sw_upper", "sw_fore", "blade"]


def draw_labels(look, pose, only=None):
    """The rig drawn as flat label ids (R channel), same geometry as battle_rig.draw_pose.
    `only` draws a single part (its full footprint, no occlusion). Returns a 128x128 id map."""
    im = Image.new("RGB", (br.SIZE, br.SIZE), (0, 0, 0))
    d = ImageDraw.Draw(im)
    j = br.joints(look, pose)
    hv = look.heavy
    K = br.K

    def on(n):
        return only is None or only == n

    def col(n):
        return (IDS[n], 0, 0)

    def cap(a, b, w, n):
        if on(n):
            br.cap(d, a, b, w, col(n))

    hip, kn, an = j["lf"]
    cap(hip, kn, 6.4 * hv, "lf_thigh")
    cap(kn, an, 5.2 * hv, "lf_shin")
    cap(an, br.add(an, (5, 0.6)), 4.2, "lf_foot")
    neck, pel = j["neck"], j["pelvis"]
    cx, cy = pose["cape"]
    if on("cape"):
        d.polygon([br.px(br.add(neck, (-1, 0))), br.px(br.add(neck, (-2.5, 1))), br.px(br.add(pel, (cx - 2, cy + 4))),
                   br.px(br.add(pel, (cx + 3, cy + 12))), br.px(br.add(pel, (-1, 7)))], fill=col("cape"))
    cap(pel, neck, 10.0 * hv, "torso")
    hip, kn, an = j["ln"]
    cap(hip, kn, 6.8 * hv, "ln_thigh")
    cap(kn, an, 5.4 * hv, "ln_shin")
    cap(an, br.add(an, (6, 0.6)), 4.6, "ln_foot")
    hd = j["head"]
    hx, hy = br.px(hd)
    if on("head"):
        d.ellipse([hx - 6.4 * K, hy - 7.6 * K, hx + 5.6 * K, hy + 6.4 * K], fill=col("head"))
        d.polygon([br.px(br.add(hd, (5.2, 0.4))), br.px(br.add(hd, (7.4, 2.6))), br.px(br.add(hd, (5.0, 3.0)))], fill=col("head"))
    sx, sy = br.px(j["sh"][0])
    if on("torso"):
        d.ellipse([sx - 3.6 * K, sy - 3.2 * K, sx + 3.6 * K, sy + 3.4 * K], fill=col("torso"))
    s, e, h = j["sh"]
    cap(s, e, 4.8 * hv, "sh_upper")
    cap(e, h, 4.3 * hv, "sh_fore")
    if on("shield") and look.shield is not None:
        scx, scy = br.px(br.add(h, pose["shield_off"]))
        r = 7.0 * K * hv
        d.ellipse([scx - r, scy - r, scx + r, scy + r], fill=col("shield"))
    s, e, h = j["sw"]
    cap(s, e, 4.6 * hv, "sw_upper")
    cap(e, h, 4.1 * hv, "sw_fore")
    if on("blade") and look.weapon == "sword":
        tip = br.add(h, br.v(pose["blade"], look.wlen))
        br.cap(d, br.add(h, br.v(pose["blade"], 2.5)), tip, 3.3 if look.wlen > 15 else 2.4, col("blade"))
        g1, g2 = br.add(h, br.v(pose["blade"] + 90, 4.2)), br.add(h, br.v(pose["blade"] - 90, 4.2))
        d.line([br.px(g1), br.px(g2)], fill=col("blade"), width=int(2.4 * K))
    elif on("blade"):
        for shp in br.weapon_shapes(look, pose, h, j["sh"][2]):
            if str(shp[-1]).startswith("x_"):
                continue                                  # string and arrow are effects, not part of the rigid weapon
            if shp[0] == "cap":
                br.cap(d, shp[1], shp[2], shp[3], col("blade"))
            elif shp[0] == "poly":
                d.polygon([br.px(q) for q in shp[1]], fill=col("blade"))
            else:
                cx0, cy0 = br.px(shp[1])
                rr = shp[2] * K
                d.ellipse([cx0 - rr, cy0 - rr, cx0 + rr, cy0 + rr], fill=col("blade"))
    return np.asarray(im)[..., 0][4::8, 4::8]


def part_anchor(j, pose, name):
    """(anchor point in cell units, absolute angle in degrees) for each part."""
    def ang(a, b):
        return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if name == "head":
        return j["head"], pose["lean"] * 0.6 + pose["head"]
    if name == "torso":
        return j["pelvis"], pose["lean"]
    if name == "cape":
        tail = br.add(j["pelvis"], (pose["cape"][0], pose["cape"][1] + 8))
        return j["neck"], ang(j["neck"], tail)
    for nm in ("ln", "lf"):
        hip, kn, an = j[nm]
        if name == f"{nm}_thigh":
            return hip, ang(hip, kn)
        if name == f"{nm}_shin":
            return kn, ang(kn, an)
        if name == f"{nm}_foot":
            return an, 0.0
    for nm in ("sh", "sw"):
        s, e, h = j[nm]
        if name == f"{nm}_upper":
            return s, ang(s, e)
        if name == f"{nm}_fore":
            return e, ang(e, h)
    if name == "shield":
        return br.add(j["sh"][2], pose["shield_off"]), 0.0
    if name == "blade":
        return j["sw"][2], pose["blade"]
    raise KeyError(name)


class Puppet:
    def __init__(self, look, base_pose, base_rgba, labels, footprints):
        """base_rgba: 128x128x4 finished base; labels: part id per pixel (0 = none); footprints: name -> full-part bool mask."""
        self.look, self.base_pose = look, base_pose
        self.j0 = br.joints(look, base_pose)
        self.parts = {}
        rgb, alpha = base_rgba[..., :3], base_rgba[..., 3] > 0
        for name, pid in IDS.items():
            vis = alpha & (labels == pid)
            if vis.sum() == 0:
                self.parts[name] = None
                continue
            fp = footprints[name] | vis
            # occluded pixels of the part take the colour of the nearest visible pixel of the same part
            idx = ndi.distance_transform_edt(~vis, return_distances=False, return_indices=True)
            self.parts[name] = (fp, rgb[idx[0], idx[1]])

    def render(self, pose):
        j1 = br.joints(self.look, pose)
        out = np.zeros((G, G, 4), np.uint8)
        yy, xx = np.mgrid[0:G, 0:G].astype(float)
        for name in ORDER:
            pc = self.parts[name]
            if pc is None:
                continue
            fp, col = pc
            a0, t0 = part_anchor(self.j0, self.base_pose, name)
            a1, t1 = part_anchor(j1, pose, name)
            dt = math.radians(t1 - t0)
            c, s = math.cos(-dt), math.sin(-dt)
            ax0, ay0, ax1, ay1 = a0[0] * 2, a0[1] * 2, a1[0] * 2, a1[1] * 2
            dx, dy = xx + 0.5 - ax1, yy + 0.5 - ay1
            sx = c * dx - s * dy + ax0 - 0.5
            sy = s * dx + c * dy + ay0 - 0.5
            ix, iy = np.rint(sx).astype(int), np.rint(sy).astype(int)
            ok = (ix >= 0) & (ix < G) & (iy >= 0) & (iy < G)
            ixc, iyc = np.clip(ix, 0, G - 1), np.clip(iy, 0, G - 1)
            m = ok & fp[iyc, ixc]
            out[m, :3] = col[iyc, ixc][m]
            out[m, 3] = 255
        return out


def to_cell(hi, palette):
    """128 -> 64: box filter, alpha threshold, snap to the base palette (no new colours)."""
    rgb = hi[..., :3].astype(float)
    a = (hi[..., 3] > 0).astype(float)
    w = a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]
    acc = sum(rgb[oy::2, ox::2] * a[oy::2, ox::2, None] for oy in (0, 1) for ox in (0, 1))
    mean = acc / np.maximum(w, 1)[..., None]
    solid = w >= 2
    d = ((mean[:, :, None, :] - palette[None, None, :, :].astype(float)) ** 2).sum(3)
    snapped = palette[np.argmin(d, axis=2)]
    out = np.zeros((64, 64, 4), np.uint8)
    out[solid, :3] = snapped[solid]
    out[solid, 3] = 255
    return out
