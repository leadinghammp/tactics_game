#!/usr/bin/env python3
"""cast_puppets2.py - the cast puppets rebuilt from the FE joint study (fe_battle_joints.json), one skeleton and part set per character.

What changed from cast_puppets.py (v1, generic tube mannequins):
  * FE proportions: short limbs (arms ~0.25 H, legs ~0.3 H), the head and trunk carry the mass.
  * Poses are TARGET-driven: feet are placed on STAGGERED ground rows, hands are placed ON the weapon line; elbows and knees are solved by IK with a
    preferred bend direction so they flare out and open negative-space windows between limbs and body.
  * Hidden joints: pauldrons, capelets, cuffs, knee cops and boot tops are separate parts laid exactly over the joints.
  * Oversized fists (3.5-4 px) sit where the weapon line crosses the body; the weapon runs parallel to a body line (leg, forearm or torso).
  * Parts are contour profiles (calf and chest bulges, flares, ragged hems), shaded in three tones lit from the upper front, with a dark exterior
    outline and soft separation lines where a part overlaps another.
  * Every part carries its own depth tier and stacking note.
Preview only: nothing here runs the builder pipeline.

Usage: python cast_puppets2.py <out_dir>
"""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from pngio import save_png  # noqa: E402
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

GROUND = 58.0
K = int(__import__("os").environ.get("PUPPET_K", "8"))      # supersampling per pixel (8: smoother contours than 4)
ROUND = float(__import__("os").environ.get("ROUND", "0"))          # corner rounding radius in final pixels (polish pass; 0 = the old hard polygons)
LAYERS = ("back", "far", "body", "near", "front")
TIER = {"back": "background - behind the whole body",
        "far": "midground far side - behind the torso",
        "body": "midground - trunk, head, near leg",
        "near": "foreground - near arm and what it carries, over the trunk",
        "front": "foreground top - drawn over everything"}

# ONE depth scale for every puppet (bigger z = closer to the viewer). Parts are drawn in z order; the layer name is only a label derived from z.
#   0-9   background: hair falling down the back, cloak, scarf tails, quiver, fletchings, hood tail
#   10-19 far leg (thigh, shin, knee cop/boot top, foot)
#   20-29 far arm while it stays BEHIND the trunk (upper arm, pauldron, forearm, held weapon, fist)
#   30-37 near leg; toe 34 under the robe 35, robe split 36, hem trim 37
#   38    neck (it goes INTO the collar, so it sits under the torso)
#   40-44 trunk: torso core 40, tabard / hem / vest 41, strap 42, belt / sash 43, trims, tails, pouch 44
#   45    mantle / capelet: over the shoulders and torso, UNDER the head
#   46-48 far forearm, held weapon and fist when the far hand CROSSES IN FRONT of the chest (still under the head)
#   46.5  scarf knot (under the chin)
#   49    back of the head: back hair / hood back (behind the face, over the mantle)
#   50    face, 51 eye, 52 fringe / front hair, 53 circlet / hood rim
#   55-57 Pip's bow, string, bow hand, arrow (in front of the head, BEHIND the near arm)
#   59    Soraya's hair lock over the near shoulder (over the mantle, under the casting arm)
#   60-63 near arm: upper 60, pauldron 61 (over the upper arm), forearm / cuff 62, hand / palm 63
#   70-72 shield on the near arm, its trim, its boss
def tier_of(z):
    return "back" if z < 10 else "far" if z < 30 else "body" if z < 58 else "near" if z < 70 else "front"

LIGHT = (0.55, -0.83)                     # from the upper front (the target side)


# ------------------------------------------------------------------------------------------------ geometry
def v(a, l):
    r = math.radians(a)
    return (math.cos(r) * l, math.sin(r) * l)


def add(*ps):
    return (sum(p[0] for p in ps), sum(p[1] for p in ps))


def lerp(a, b, f):
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def ang(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def frame(p, a):
    """t along direction a, n to the screen-clockwise side of it (for a bone pointing DOWN, +n = screen left; pointing UP, +n = screen right)."""
    ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
    return lambda t, n: (p[0] + ux * t - uy * n, p[1] + uy * t + ux * n)


def ik(s, t, l1, l2, pref, bend=None):
    """Two-bone reach from s toward t; of the two possible middle joints, take the one furthest along pref (e.g. (1,0) = knee forward)."""
    d = max(0.5, min(dist(s, t), l1 + l2 - 0.05))
    a0 = math.atan2(t[1] - s[1], t[0] - s[0])
    al = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    cands = [(s[0] + math.cos(a0 + k * al) * l1, s[1] + math.sin(a0 + k * al) * l1) for k in (1, -1)]
    mid = max(cands, key=lambda c: (c[0] - s[0]) * pref[0] + (c[1] - s[1]) * pref[1])
    if bend is not None:                                            # anatomy decides, not the preference vector (right-facing body, y down):
        end_ = (s[0] + math.cos(a0) * d, s[1] + math.sin(a0) * d)   # an elbow folds the hand toward the front (turn < 0), a knee folds the shin back (turn > 0)
        def turn(c):
            t1 = math.atan2(c[1] - s[1], c[0] - s[0]); t2 = math.atan2(end_[1] - c[1], end_[0] - c[0])
            return (math.degrees(t2 - t1) + 180) % 360 - 180
        want = -1 if bend == "elbow" else 1
        ok = [c for c in cands if turn(c) * want > 0]
        if ok:
            mid = ok[0]
    end = (s[0] + math.cos(a0) * d, s[1] + math.sin(a0) * d)
    return mid, end


def seg(a, b, prof):
    """Contour along a->b: prof = [(f, w_plus, w_minus)] widths in px on each side; returns a closed polygon."""
    f_ = frame(a, ang(a, b))
    L = dist(a, b)
    left = [f_(f * L, wp) for f, wp, wm in prof]
    right = [f_(f * L, -wm) for f, wp, wm in prof]
    return Bone(left + right[::-1], a, b, prof)


class Bone(list):
    """A seg() contour that remembers its joint ends (a = proximal, b = distal) for the joint-direction check."""
    def __init__(self, pts, a, b, prof=None):
        super().__init__(pts)
        self.ends = (tuple(a), tuple(b))
        self.prof = prof


def rect_on(c, a, hl, hw):
    f_ = frame(c, a)
    return [f_(-hl, -hw), f_(hl, -hw), f_(hl, hw), f_(-hl, hw)]


@dataclass
class Part:
    name: str
    layer: str
    elem: str
    mat: str
    kind: str                # poly | ellipse | line
    geo: object
    note: str = ""
    z: float = None          # depth on the shared scale above; set per character in Z / zfix()


def P(name, layer, elem, mat, pts, note=""):
    return Part(name, layer, elem, mat, "poly", pts, note)


def E(name, layer, elem, mat, c, rx, ry, note=""):
    return Part(name, layer, elem, mat, "ellipse", (c, rx, ry), note)


def Ln(name, layer, elem, mat, a, b, note=""):
    return Part(name, layer, elem, mat, "line", (a, b), note)


# ------------------------------------------------------------------------------------------------ raster + shading
CURVE = int(__import__("os").environ.get("CURVE", "2"))   # Chaikin passes on body contours (0 = the old straight-edged polygons)


def chaikin(pts, it=2):
    """Corner-cutting: each pass replaces every edge's corners with points at 1/4 and 3/4 - a smooth curve through the control polygon."""
    P_ = np.asarray(pts, float)
    for _ in range(it):
        Q_ = np.roll(P_, -1, axis=0)
        P_ = np.stack([0.75 * P_ + 0.25 * Q_, 0.25 * P_ + 0.75 * Q_], 1).reshape(-1, 2)
    return [tuple(p_) for p_ in P_]


def curved(p):
    """Body contours are drawn as curves; the face (authored nose), hair / beards / hoods (spikes), weapons and tiny marks keep their points."""
    if CURVE <= 0 or p.kind != "poly" or p.elem in ("weapon", "head") or len(p.geo) < 4:
        return p.geo
    g = np.asarray(p.geo, float)
    area = 0.5 * abs(np.dot(g[:, 0], np.roll(g[:, 1], 1)) - np.dot(g[:, 1], np.roll(g[:, 0], 1)))
    return chaikin(p.geo, CURVE) if area >= 10 else p.geo


GRID = __import__("os").environ.get("GRID", "1") == "1"     # grid renderer: everything built on pixel centres (no sub-pixel jaggies)
OUTLINE = (34, 28, 51)                                       # uniform silhouette outline (master ink #221C33) in grid mode
_YY, _XX = np.mgrid[0:64, 0:64] + 0.5


def _pc(v):
    """Snap a coordinate to the nearest pixel centre."""
    return np.floor(np.asarray(v, float)) + 0.5


def _disc(cx, cy, r):
    return (_XX - cx) ** 2 + (_YY - cy) ** 2 <= r * r + 0.25


def _clean(m):
    """Mask-level cleanup: one-pixel spurs out, one-pixel notches in (regular edges, no jaggies)."""
    for _ in range(2):
        p_ = np.pad(m, 1)
        n4 = p_[:-2, 1:-1].astype(int) + p_[2:, 1:-1] + p_[1:-1, :-2] + p_[1:-1, 2:]
        m = (m & (n4 >= 2)) | (~m & (n4 >= 3))
    return m


def grid_mask(p):
    """Pixel-aligned rasterisation (FE construction): limbs and shafts are capsules of pixel discs centred on pixel centres along the
    bone, ellipses sit on pixel centres with half-pixel radii, lines are 1-px Bresenham, polygons are curved then cleaned."""
    g = p.geo
    if p.kind == "line":
        a, b = _pc(g[0]), _pc(g[1])
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        m = np.zeros((64, 64), bool)
        for k in range(n + 1):
            x, y = np.floor(a + (b - a) * (k / max(n, 1))).astype(int)
            if 0 <= x < 64 and 0 <= y < 64:
                m[y, x] = True
        return m
    if p.kind == "ellipse":
        (cx, cy), rx, ry = g
        cx, cy = _pc((cx, cy))
        rx, ry = max(0.5, round(rx * 2) / 2), max(0.5, round(ry * 2) / 2)
        m = ((_XX - cx) / rx) ** 2 + ((_YY - cy) / ry) ** 2 <= 1.0 + 0.5 / max(rx, ry) ** 2
        return m
    if hasattr(g, "ends") and getattr(g, "prof", None):
        a, b = np.array(g.ends[0], float), np.array(g.ends[1], float)
        d = b - a
        L = max(np.hypot(*d), 1e-6)
        nrm = np.array([-d[1], d[0]]) / L
        prof = g.prof
        fs = [f for f, _, _ in prof]
        m = np.zeros((64, 64), bool)
        steps = int(L * 2) + 2
        for k in range(steps + 1):
            t = k / steps
            wp = np.interp(t, fs, [w for _, w, _ in prof]); wm = np.interp(t, fs, [w for _, _, w in prof])
            c = a + d * t + nrm * (wp - wm) / 2
            r = max(1.0 if p.elem == "weapon" else 0.5, round((wp + wm) / 2 * 2) / 2 - 0.25)   # weapons: a light core inside the outline
            cx, cy = _pc(c)
            if p.elem == "weapon" and ("shaft" in p.name or p.name == "staff"):
                cx, cy = np.round(c); r = 1.6
            m |= _disc(cx, cy, r)
        return _clean(m)
    return None


def mask_of(p):
    if GRID:
        gm = grid_mask(p)
        if gm is not None:
            if not gm.any():
                return gm
            return gm
    m = Image.new("L", (64 * K, 64 * K), 0)
    d = ImageDraw.Draw(m)
    if p.kind == "poly":
        d.polygon([(x * K, y * K) for x, y in curved(p)], fill=255)
    elif p.kind == "ellipse":
        (cx, cy), rx, ry = p.geo
        d.ellipse([(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K], fill=255)
    elif p.kind == "line":
        a, b = p.geo
        d.line([(a[0] * K, a[1] * K), (b[0] * K, b[1] * K)], fill=255, width=K)
    if ROUND > 0 and p.kind != "line" and p.elem not in ("weapon", "head") and np.asarray(m).mean() * 64 * 64 / 255.0 >= 14:
        # head parts (hair spikes, fringe tips, beards, hoods) keep their crisp shapes: rounding erased them
        from PIL import ImageFilter                              # rounded shapes: corners soften before the 64 px threshold (no stair-step points)
        m = m.filter(ImageFilter.GaussianBlur(ROUND * K))
    arr = np.asarray(m).reshape(64, K, 64, K).mean(axis=(1, 3)) / 255.0
    out = arr >= (0.35 if p.kind == "line" else 0.5)
    if GRID and p.kind == "poly" and out.sum() >= 10 and p.elem != "weapon":
        out = _clean(out)
    if GRID and p.kind == "poly" and p.elem == "weapon" and not hasattr(p.geo, "ends"):
        out = ndi.binary_dilation(out, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))     # blades / heads: a light core inside the outline
    if not out.any() and arr.max() > 0:                         # tiny parts (eyes) keep at least their strongest pixel
        out = arr == arr.max()
    return out


def sample(m, dx, dy):
    """m sampled at (x+dx, y+dy), outside = False."""
    out = np.zeros_like(m)
    H, W = m.shape
    ys, xs = slice(max(0, -dy), min(H, H - dy)), slice(max(0, -dx), min(W, W - dx))
    yd, xd = slice(max(0, dy), min(H, H + dy)), slice(max(0, dx), min(W, W + dx))
    out[ys, xs] = m[yd, xd]
    return out


def tones(col):
    c = np.array(col, float)
    return {"hi": np.minimum(255, c * 1.16 + 16), "mid": c, "sh": c * 0.72, "dk": c * 0.42}


def render(pup, pose, _attach=True):
    if GRID and _attach:
        res = render(pup, pose, _attach=False)
        _, _, order0, owner0 = res
        fix = {}
        for i, q in enumerate(order0):
            if not any(k in q.name for k in ("fist", "hand")) or q.name.startswith(("staff", "weapon")):
                continue
            hv = owner0 == i
            if not hv.any():
                continue
            side = "near" if q.name.startswith("near") else "far"
            ring = ndi.binary_dilation(hv) & ~hv
            arms = [j for j, r in enumerate(order0) if r.name.startswith(side) and j != i and
                    any(k in r.name for k in ("forearm", "bracer", "sleeve", "arm", "cuff"))]
            if arms and not any((owner0[ring] == j).any() for j in arms):
                fa = [order0[j] for j in arms if any(k in order0[j].name for k in ("forearm", "bracer", "sleeve forearm", "cuff"))]
                for r in fa:
                    if r.z < q.z:
                        fix[r.name] = q.z - 0.05
        fi_ = [i for i, q in enumerate(order0) if q.name == "face"]
        if fi_:
            fz = order0[fi_[0]].z
            fv = ndi.binary_dilation(owner0 == fi_[0])
            for i, q in enumerate(order0):
                if q.elem == "weapon" and q.z > fz and not q.name.startswith(("string", "arrow", "bow")) and (fv & (owner0 == i)).any():
                    for r in order0:                                    # the whole weapon goes behind the head together
                        if r.elem == "weapon" and r.z > fz and not r.name.startswith(("string", "arrow", "bow")):
                            fix[r.name] = 48.0 + (r.z % 1) * 0.1
                    break
        if not fix:
            return res
        return render(pup, {**pose, "_zfix": fix}, _attach=False)
    order = zsorted(pup, pose)
    rgb = np.zeros((64, 64, 3), float)
    al = np.zeros((64, 64), bool)
    owner = np.full((64, 64), -1, int)
    matmap = np.full((64, 64), "", dtype=object)
    elemmap_ = np.full((64, 64), "", dtype=object)
    lx, ly = LIGHT
    for i, p in enumerate(order):
        m = mask_of(p)
        if not m.any():
            continue
        t = tones(pup.palette[p.mat])
        if p.kind == "line":
            rgb[m] = t["mid"]; al |= m; owner[m] = i
            continue
        lit = m & ~sample(m, int(round(lx * 1.6)), int(round(ly * 1.6)))
        so = 1.2 if p.name == "face" else 2.2                       # faces: a 1 px shadow edge (2 px read as a sideburn)
        shd = m & ~sample(m, int(round(-lx * so)), int(round(-ly * so)))
        col = np.zeros((64, 64, 3)); col[:] = t["mid"]
        if m.sum() > 4:                                             # tiny parts (ear, pupils) stay flat: their own shadow band would cover them
            col[shd] = t["sh"]; col[lit & ~shd] = t["hi"]
        edge = m & ~ndi.binary_erosion(m, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]), border_value=0)
        if GRID and m.sum() > 12 and not p.name.startswith(("eye", "brow", "mouth")):
            # LAYER RING (template rule): this layer's edge pixels that touch an earlier layer of another limb group or material get a
            # 1 px dark line, drawn in true draw order - near leg over far leg, arm over torso, fringe over face. One limb in one
            # material (upper arm + forearm) stays unbroken.
            ring = np.zeros((64, 64), bool)
            ink = np.zeros((64, 64), bool)                              # similar-valued neighbours get the hard ink line
            my_l = float(np.dot(t["mid"], (0.299, 0.587, 0.114)))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb_m = sample(m, dx, dy)
                nb_own = np.full((64, 64), -1, int)
                ys_, xs_ = slice(max(0, -dy), 64 - max(0, dy)), slice(max(0, -dx), 64 - max(0, dx))
                yd_, xd_ = slice(max(0, dy), 64 - max(0, -dy)), slice(max(0, dx), 64 - max(0, -dx))
                nb_own[ys_, xs_] = owner[yd_, xd_]
                nb_mat = np.full((64, 64), "", dtype=object); nb_mat[ys_, xs_] = matmap[yd_, xd_]
                nb_el = np.full((64, 64), "", dtype=object); nb_el[ys_, xs_] = elemmap_[yd_, xd_]
                rr = edge & ~nb_m & (nb_own >= 0) & ((nb_el != p.elem) | (nb_mat != p.mat))
                ring |= rr
                if rr.any():
                    for mt in set(nb_mat[rr].tolist()) - {"", p.mat}:
                        if mt in pup.palette and abs(float(np.dot(tones(pup.palette[mt])["mid"], (0.299, 0.587, 0.114))) - my_l) < 45:
                            ink |= rr & (nb_mat == mt)
            col[ring] = t["dk"]
            col[ink] = OUTLINE                                          # hair on face, arm on torso of a similar value: one ink line
        else:
            over = edge & al & (owner >= 0) & (matmap != p.mat)         # soft separation over an earlier part of ANOTHER material (no ring for ear on face)
            col[over] = t["sh"] * 0.85
        rgb[m] = col[m]; al |= m; owner[m] = i; matmap[m] = p.mat; elemmap_[m] = p.elem
    # exterior outline: silhouette edge pixels take the darkest tone of their own material
    sil_edge = al & ~ndi.binary_erosion(al, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]), border_value=0)
    for i, p in enumerate(order):
        sel = sil_edge & (owner == i)
        if sel.any() and p.kind != "line":
            rgb[sel] = OUTLINE if GRID else tones(pup.palette[p.mat])["dk"]
    if GRID:
        # BLADE CORE (FE rule): a blade is a light core inside the 1 px outline - never an all-outline line. The core is the mask's
        # interior; a blade too thin to have one gets its long axis (a Bresenham line) as the core.
        for i, p in enumerate(order):
            if p.elem != "weapon" or not (p.mat == "blade" or "shaft" in p.name or p.name == "staff") or p.kind == "line":
                continue
            sel = owner == i
            if sel.sum() < 4:
                continue
            core = sel & ndi.binary_erosion(sel, np.ones((3, 3), bool), border_value=0)
            if core.sum() < 2:
                ys, xs = np.nonzero(sel)
                P_ = np.c_[xs, ys].astype(float) + 0.5
                mu = P_.mean(0)
                w_, v_ = np.linalg.eigh(np.cov((P_ - mu).T) + np.eye(2) * 1e-6)
                ax = v_[:, -1]
                pr_ = (P_ - mu) @ ax
                a_, b_ = mu + ax * (pr_.min() + 0.6), mu + ax * (pr_.max() - 0.6)
                n_ = int(max(abs(b_ - a_))) + 1
                core = np.zeros((64, 64), bool)
                for k_ in range(n_ + 1):
                    x_, y_ = np.floor(a_ + (b_ - a_) * k_ / max(n_, 1)).astype(int)
                    if 0 <= x_ < 64 and 0 <= y_ < 64 and sel[y_, x_]:
                        core[y_, x_] = True
            t = tones(pup.palette[p.mat])
            rgb[core] = t["hi"]
    out = np.zeros((64, 64, 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8); out[..., 3] = al * 255
    # flat ground shadow under the footprint
    cols = np.nonzero(al[50:59].any(0))[0]
    if len(cols):
        cx, hw = (cols.min() + cols.max()) / 2, (cols.max() - cols.min()) / 2 + 2
        yy, xx = np.mgrid[0:64, 0:64]
        sh = (((xx - cx) / hw) ** 2 + ((yy - 58.6) / 1.7) ** 2 <= 1) & ~al
        out[sh, :3] = (38, 32, 46); out[sh, 3] = 255
    names = [p.elem for p in order]
    elem_map = np.full((64, 64), "", dtype=object)
    for i, p in enumerate(order):
        elem_map[owner == i] = p.elem
    return out, elem_map, order, owner


def zsorted(pup, pose):
    parts = pup.build(pose)
    zmap = dict(pup.Z)
    zmap.update(pup.zfix(pose) if hasattr(pup, "zfix") else {})
    zmap.update(pose.get("_zfix", {}))
    missing = [p.name for p in parts if p.name not in zmap and not any(p.name.startswith(k + " ") for k in zmap)]
    assert not missing, f"{pup.name}: no depth for {missing}"
    for p in parts:
        p.z = zmap.get(p.name, next((zmap[k] for k in zmap if p.name.startswith(k + " ")), None))
        p.layer = tier_of(p.z)
    return sorted(parts, key=lambda q: q.z)                      # stable: equal z keeps the authored order


def audit(pup, pose, rules):
    """rules: [(upper, lower)] part-name prefixes: wherever both are drawn on the same pixel, `upper` must win. Checked on real pixels."""
    order = zsorted(pup, pose)
    masks = [mask_of(q) for q in order]
    bad = []
    for up, lo in rules:
        iu = [i for i, q in enumerate(order) if q.name.startswith(up)]
        il = [i for i, q in enumerate(order) if q.name.startswith(lo)]
        for a in iu:
            for b in il:
                if (masks[a] & masks[b]).any() and a < b:
                    bad.append(f"{order[b].name} is drawn over {order[a].name}")
    return bad


# ------------------------------------------------------------------------------------------------ shared body pieces
def trunk(pelvis, lean, L, sh_w, hip_w):
    up = -90 + lean
    tf = frame(pelvis, up)
    top = tf(L, 0)
    side = lean                                                    # the shoulder/hip line is square to the spine
    return dict(tf=tf, top=top, up=up, sh_n=add(top, v(side + 180, sh_w / 2)), sh_f=add(top, v(side, sh_w / 2)),
                hip_n=add(pelvis, v(side + 180, hip_w / 2)), hip_f=add(pelvis, v(side, hip_w / 2)))


def boot(name, layer, elem, mat, ankle, toe_ang, length, h, note, flare=0.0, yaw=None):
    """Foot turned toward the viewer (not a side-view wedge): the near foot turns ~35 deg, the far foot ~15 deg. On screen it gets shorter
    (foreshortened), taller (the top of the foot shows) and the toe dips toward the viewer; the toe box is rounded, wider than the heel."""
    if yaw is None:
        yaw = 35 if name.startswith("near") else 15
    cy = math.cos(math.radians(yaw)); sy = math.sin(math.radians(yaw))
    L, hh = length * cy + 0.8, h * (1 + 0.45 * sy)
    f_ = frame(ankle, toe_ang + yaw * 0.25)
    return P(name, layer, elem, mat, [f_(-1.8, -hh * 0.9 - flare), f_(L * 0.45, -hh * 0.8), f_(L * 0.85, -hh * 0.5), f_(L + 0.3, 0.0), f_(L * 0.9, hh * 0.62),
                                      f_(-1.8, hh * 0.55)], note + f" (turned {yaw} deg toward the viewer)")


def fist(name, layer, elem, mat, c, a, s, note):
    """Rounded fist: knuckle row toward the weapon direction, a thumb bump on the top side (not a square)."""
    h = s / 2
    f_ = frame(c, a)
    return P(name, layer, elem, mat, [f_(-h, -h * 0.7), f_(-h * 0.2, -h - 0.7), f_(h * 0.5, -h - 0.4), f_(h, -h * 0.3), f_(h, h * 0.5), f_(h * 0.4, h),
                                      f_(-h * 0.7, h * 0.9), f_(-h, h * 0.2)], note + " (rounded fist, thumb over the top)")


def face_parts(hf, r=6.2, skin="skin", hair="hair", eye="eye", mouth="mouth", ear=True):
    """Three-quarter head facing right, built from the FE habit: brow ridge, nose tip 1 px proud of the contour, mouth notch, chin, jaw angle,
    ear behind the jaw, near eye 1x2 px, far eye 1 px inside the front edge, a brow stroke. Coordinates scale with the head radius."""
    k = r / 6.2
    H = lambda t, n: hf(t * k, n * k)
    # turned ~25 deg toward the viewer: the far cheek shows past the nose bridge (front contour pushed forward ~1 px), the nose tip still breaks it
    parts = [P("face", "body", "head", skin, [H(5.4, -3.6), H(4.8, 1.4), H(4.4, 5.0), H(2.8, 5.9), H(1.6, 5.6), H(0.6, 6.5), H(-0.4, 5.8), H(-1.6, 5.8),
                                              H(-2.6, 5.4), H(-3.6, 4.6), H(-4.6, 2.6), H(-4.4, 0.2), H(-3.2, -2.4), H(-0.6, -3.8), H(2.4, -4.4)],
               "3/4 face turned toward the viewer: far cheek past the nose bridge, nose tip proud, mouth notch, chin, angled jaw")]
    if ear:
        parts.append(P("face ear", "body", "head", skin, [H(0.9, -2.2), H(0.9, -1.2), H(-1.3, -1.2), H(-1.3, -2.2)], "ear at the back of the jaw, 1 x 2 px"))
    parts += [
        P("eye white", "body", "head", "white", [H(2.3, 1.1), H(2.3, 2.0), H(1.4, 2.0), H(1.4, 1.1)], "1 px eye white BEHIND the pupil: the eye looks toward the target"),
        P("eye near", "body", "head", eye, [H(2.3, 2.0), H(2.3, 2.9), H(0.6, 2.9), H(0.6, 2.0)], "pupil at the front of the eye, 1 x 2 px"),
        P("eye far", "body", "head", eye, [H(2.3, 4.1), H(2.3, 4.9), H(0.6, 4.9), H(0.6, 4.1)], "far eye past the nose bridge: the head is turned toward the viewer"),
        P("brow", "body", "head", "brow", [H(4.0, 1.6), H(4.0, 3.6), H(3.3, 3.8), H(3.3, 1.6)], "brow stroke one row above the eye (gap keeps it from merging)"),
        P("mouth", "body", "head", mouth, [H(-1.9, 3.4), H(-1.9, 4.5), H(-2.6, 4.5), H(-2.6, 3.4)], "mouth, one darker skin pixel"),
    ]
    return parts


# ------------------------------------------------------------------------------------------------ BRISA: shield knight
class Brisa:
    name, cls = "brisa", "shield knight (spear) - soldier/sentinel family"
    L = dict(torso=13.0, thigh=7.6, shin=7.4, uarm=5.4, farm=5.0, head=6.2, sh_w=13.0, hip_w=8.0, spear=46.0)
    palette = dict(skin=(226, 170, 140), white=(236, 232, 224), brow=(140, 44, 25), mouth=(162, 102, 84), hair=(176, 64, 36), steel=(176, 184, 200), steel_dk=(118, 126, 146), crimson=(150, 80, 45), gold=(214, 176, 80),
                   belt=(110, 72, 46), legs=(64, 74, 106), wood=(140, 96, 58), blade=(214, 222, 236), glove=(96, 62, 40), eye=(40, 30, 30))


    Z = {"far thigh": 10, "far greave": 11, "far knee cop": 12, "far sabaton": 13,
         "far upper arm": 20, "far pauldron": 21, "far forearm": 22, "spear shaft": 23, "spear head": 24, "far fist": 25,
         "near thigh": 30, "near greave": 31, "near knee cop": 32, "near sabaton": 33, "neck": 38,
         "breastplate": 40, "chest ridge": 40.5, "tabard front": 41, "belt": 43, "tabard trim": 44,
         "hair back": 49, "face": 50, "eye": 51, "brow": 51.2, "mouth": 51.1, "eye white": 51.05, "hair fringe": 52,
         "near upper arm": 60, "near pauldron": 61, "shield": 70, "shield rim": 71, "shield boss": 72}

    def zfix(self, Q):
        z = {"chest ridge": 44.6} if GRID else {}
        if GRID and hasattr(self, "rig") and "hd_f" in self.rig and self.rig["hd_f"][0] > self.rig["T"]["sh_f"][0] + 3:
            z.update({"far forearm": 47, "far fist": 48})
        return z

    def build(self, Q):
        Ls = self.L
        T = trunk(Q["pelvis"], Q["lean"], Ls["torso"], Ls["sh_w"], Ls["hip_w"])
        tf, top = T["tf"], T["top"]
        neck = add(top, v(T["up"], 2.6))
        head = add(neck, v(-90 + Q["lean"] * 0.4 + Q.get("tilt", 0), Ls["head"] - 0.6))
        kn_n, an_n = ik(T["hip_n"], Q["foot_n"], Ls["thigh"], Ls["shin"], Q.get("knee_n", (1, 0)), bend="knee")
        kn_f, an_f = ik(T["hip_f"], Q["foot_f"], Ls["thigh"], Ls["shin"], Q.get("knee_f", (1, 0)), bend="knee")
        sa, grip = Q["spear_ang"], Q["grip"]
        sp = frame(grip, sa)
        butt, tip = sp(-Q["grip_t"], 0), sp(Ls["spear"] - Q["grip_t"], 0)
        el_f, hd_f = ik(T["sh_f"], grip, Ls["uarm"] * Q.get("fs_f", 1), Ls["farm"] * Q.get("fs_f", 1), Q.get("elbow_f", (0.4, 1)), bend="elbow")
        el_n, hd_n = ik(T["sh_n"], Q["shield_hand"], Ls["uarm"], Ls["farm"], (-1, 0.4), bend="elbow")
        shc = add(hd_n, Q.get("shield_off", (-2.5, -1.5)))
        kf = frame(shc, -90 + Q["lean"] * 0.5 + Q.get("shield_tilt", 0))
        hf = frame(head, -90 + Q["lean"] * 0.4)
        # contour profiles (px half-widths)
        thigh = [(0, 3.0, 3.0), (0.4, 3.1, 2.9), (1, 2.4, 2.4)]
        shin = [(0, 2.3, 2.3), (0.35, 2.9, 2.3), (1, 2.2, 2.1)]
        uarm = [(0, 2.0, 2.0), (0.6, 1.7, 1.7), (1, 1.6, 1.6)]
        farm = [(0, 2.2, 2.2), (0.3, 1.6, 1.6), (0.75, 1.7, 1.7), (1, 1.5, 1.5)]
        toe = 0 if Q.get("toe_n") is None else Q["toe_n"]
        self.rig = {k: v for k, v in locals().items() if k not in ("self", "Q")}     # joints / frames of this pose, for roster variants
        return [
            # far side
            P("far thigh", "far", "front_leg", "legs", seg(T["hip_f"], kn_f, thigh), "far thigh, mostly under the tabard"),
            P("far greave", "far", "front_leg", "steel", seg(kn_f, an_f, shin), "far greave: steel shin, behind the near leg"),
            E("far knee cop", "far", "front_leg", "steel", kn_f, 2.3, 2.1, "round plate laid over the far knee: the joint is hidden"),
            boot("far sabaton", "far", "front_leg", "steel_dk", an_f, Q.get("toe_f", 0), 5.2, 2.4, "far foot, on the HIGHER (further) ground row"),
            P("far upper arm", "far", "front_arm", "steel", seg(T["sh_f"], el_f, uarm), "far upper arm: short, foreshortened toward the spear"),
            P("far forearm", "far", "front_arm", "steel", seg(el_f, hd_f, farm), "far vambrace, ends under the big fist"),
            P("spear shaft", "far", "weapon", "wood", seg(butt, sp(Ls["spear"] - Q["grip_t"] - 7, 0), [(0, 0.8, 0.8), (1, 0.8, 0.8)]),
              "spear shaft parallel to the body axis at rest (and to the straight rear leg in the thrust)"),
            P("spear head", "far", "weapon", "blade", [sp(Ls["spear"] - Q["grip_t"] - 7.5, -1.7), sp(Ls["spear"] - Q["grip_t"] - 3.5, -2.2), tip,
                                                      sp(Ls["spear"] - Q["grip_t"] - 3.5, 2.2), sp(Ls["spear"] - Q["grip_t"] - 7.5, 1.7)], "leaf head above the head line"),
            fist("far fist", "far", "front_arm", "glove", grip, sa, 4.2, "oversized gauntlet fist wrapped over the shaft (drawn after it)"),
            E("far pauldron", "far", "front_arm", "steel", add(T["sh_f"], (0.4, 0.6)), 3.1, 2.7, "far pauldron peeking over the far shoulder, behind the chest"),
            # trunk + near leg + head
            P("near thigh", "body", "rear_leg", "legs", seg(T["hip_n"], kn_n, thigh), "near thigh"),
            P("near greave", "body", "rear_leg", "steel", seg(kn_n, an_n, shin), "near greave"),
            E("near knee cop", "body", "rear_leg", "steel", kn_n, 2.4, 2.2, "plate over the near knee"),
            boot("near sabaton", "body", "rear_leg", "steel_dk", an_n, toe, 5.4, 2.5, "near foot on the LOWER (closer) ground row: the depth anchor"),
            P("breastplate", "body", "torso", "steel", [tf(-0.5, -4.2), tf(5, -4.8), tf(Ls["torso"] - 1, -6.4), tf(Ls["torso"] + 0.6, -3), tf(Ls["torso"] + 0.6, 4),
                                                        tf(Ls["torso"] - 2, 6.6), tf(6, 5.4), tf(-0.5, 4.2)], "wedge breastplate: wide chest, narrow waist; core of the stack"),
            P("chest ridge", "body", "torso", "blade", [tf(2.0, 2.2), tf(Ls["torso"] - 0.8, 2.6), tf(Ls["torso"] - 0.8, 3.5), tf(2.0, 3.1)],
              "breastplate ridge 1-2 px FRONT of centre: the chest is turned toward the viewer, front plane wider than the side"),
            P("tabard front", "body", "torso", "crimson", [tf(Ls["torso"] - 3, -2.4), tf(Ls["torso"] - 3, 3.4), tf(-6.5, 4.4), tf(-8.5, 2.0), tf(-6.8, 0.6), tf(-8.5, -1.0), tf(-6.5, -2.6)],
              "crimson tabard from chest to mid-thigh, split hem; it covers the hip joints"),
            P("tabard trim", "body", "torso", "gold", [tf(-5.6, 4.2), tf(-6.6, 4.4), tf(-6.6, -2.6), tf(-5.6, -2.4)], "gold hem band"),
            P("belt", "body", "torso", "belt", [tf(1.4, -4.6), tf(1.4, 4.8), tf(-0.4, 4.8), tf(-0.4, -4.6)], "belt over the tabard at the waist"),
            P("neck", "body", "head", "skin", seg(top, add(neck, v(-90, 1.5)), [(0, 2.0, 2.0), (1, 1.8, 1.8)]), "neck: shows 2-3 px between collar and jaw"),
            *face_parts(hf, r=Ls["head"]),
            P("hair back", "body", "head", "hair", [hf(-7.0, -2.0), hf(-4.4, -7.2), hf(1.0, -7.8), hf(5.6, -6.2), hf(7.6, -2.0), hf(7.4, 2.4), hf(5.2, 4.8), hf(1.0, 0.0), hf(-3.0, -2.0)],
              "bob behind the face: back of the skull and the nape lock; only shows outside the face"),
            P("hair fringe", "body", "head", "hair", [hf(3.4, -4.6), hf(7.0, -1.0), hf(6.6, 3.8), hf(5.0, 6.2), hf(3.8, 4.2), hf(2.6, 1.0), hf(3.0, -2.0)],
              "fringe swept toward the target, over the brow"),
            # near side
            P("near upper arm", "near", "rear_arm", "steel", seg(T["sh_n"], el_n, uarm), "near (shield) arm: hidden behind the shield except the elbow"),
            E("near pauldron", "near", "rear_arm", "steel", add(T["sh_n"], (-0.6, 0.4)), 3.8, 3.2, "near pauldron over the near shoulder joint: the widest point"),
            P("shield", "near", "shield", "crimson", [kf(8.5, -5.4), kf(10.2, -0.2), kf(8.5, 5.4), kf(-2.5, 5.6), kf(-11, 0.2), kf(-2.5, -5.4)],
              "kite shield on the near forearm, riding the REAR half of the body; hides the near forearm and hand"),
            P("shield rim", "near", "shield", "gold", [kf(8.4, -0.9), kf(9.6, -0.2), kf(8.4, 0.9), kf(-9.6, 0.6), kf(-9.6, -0.6)], "gold stripe down the shield face"),
            E("shield boss", "front", "shield", "gold", kf(2.2, 0), 1.4, 1.4, "boss on the shield, top of the stack"),
        ]

    rest = dict(pelvis=(27, 42.0), lean=3, foot_n=(23.5, 57.4), foot_f=(32, 55.4), knee_n=(1, -0.2), knee_f=(1, -0.2), toe_n=-6, toe_f=8,
                spear_ang=-90, grip=(40.5, 35), grip_t=21, elbow_f=(0.5, 1), shield_hand=(23, 37))
    key = dict(pelvis=(24, 45), lean=26, foot_n=(12, 57.4), foot_f=(37, 55.4), knee_n=(-0.3, -1), knee_f=(1, 0), toe_n=-14, toe_f=4,
               spear_ang=-18, grip=(38, 33), grip_t=24, elbow_f=(0, 1), fs_f=1.0, shield_hand=(25, 39), shield_off=(-2.5, -2.0), shield_tilt=-11.5, tilt=6)


# ------------------------------------------------------------------------------------------------ SORAYA: robed caster
class Soraya:
    name, cls = "soraya", "robed caster (staff) - cleric/mage family"
    L = dict(torso=13.5, uarm=6.0, farm=5.6, head=6.2, sh_w=10.0, staff=46.0)
    palette = dict(skin=(110, 75, 55), white=(236, 232, 224), brow=(150, 140, 150), mouth=(79, 45, 33), hair=(232, 232, 244), robe=(112, 52, 162), robe_lt=(150, 96, 196), mantle=(84, 36, 124), gold=(214, 170, 70),
                   sash=(40, 150, 150), wood=(120, 82, 54), glow=(110, 196, 255), boot=(60, 34, 70), eye=(30, 20, 30))


    Z = {"hair fall": 2, "far sleeve upper": 20, "far sleeve forearm": 22, "far sleeve cuff": 23, "staff": 24, "staff crook": 24.5, "orb": 24.6, "far hand": 25,
         "toe": 34, "robe": 35, "robe split": 36, "hem trim": 37, "neck": 38, "bodice": 40, "bodice lacing": 40.5, "mantle clasp": 45.5, "sash": 43, "sash tail": 44, "mantle": 45,
         "hair back": 49, "face": 50, "eye": 51, "brow": 51.2, "mouth": 51.1, "eye white": 51.05, "hair front": 52, "circlet": 53, "hair lock": 59,
         "near sleeve upper": 60, "near sleeve forearm": 62, "near sleeve cuff": 62.5, "near palm": 63}

    def zfix(self, Q):
        """When the staff hand crosses in front of the chest, the far forearm, cuff, staff and hand come in front of the trunk (still under the head)."""
        if Q["staff_hand"][0] < Q["pelvis"][0] + 6:
            return {"far sleeve forearm": 46, "far sleeve cuff": 46.2, "staff": 47, "staff crook": 47.2, "orb": 47.3, "far hand": 48}
        return {}

    def build(self, Q):
        Ls = self.L
        T = trunk(Q["pelvis"], Q["lean"], Ls["torso"], Ls["sh_w"], 8.0)
        tf, top = T["tf"], T["top"]
        neck = add(top, v(T["up"], 2.6))
        head = add(neck, v(-90 + Q["lean"] * 0.4, Ls["head"] - 0.6))
        hf = frame(head, -90 + Q["lean"] * 0.4)
        sa, grip = Q["staff_ang"], Q["staff_hand"]
        st = frame(grip, sa)
        butt, cap = st(-Q["grip_t"], 0), st(Ls["staff"] - Q["grip_t"], 0)
        orb = st(Ls["staff"] - Q["grip_t"] + 3.0, 0)
        el_f, hd_f = ik(T["sh_f"], grip, Ls["uarm"], Ls["farm"], Q.get("elbow_f", (0.6, 1)), bend="elbow")
        el_n, hd_n = ik(T["sh_n"], Q["hand_n"], Ls["uarm"], Ls["farm"], Q.get("elbow_n", (-0.5, 1)), bend="elbow")
        sw = Q.get("sway", 0.0)
        px = Q["pelvis"][0]
        lift = Q.get("lift", 0.0)                                   # hovering cast: the whole robe leaves the ground (rest pose: 0, guide unchanged)
        hem_b, hem_f = (px - 13 + sw, GROUND - 0.4 - lift), (px + 11 + sw * 0.6, GROUND - 2.0 - lift)      # far hem higher: depth

        def sleeve(nm, layer, elem, sh, el, hd, note):
            """Trumpet sleeve: the cuff widens and its lower edge HANGS (gravity), whatever the arm angle."""
            a = ang(el, hd)
            f_ = frame(hd, a)
            lip = max(f_(0.6, 2.8), f_(0.6, -2.8), key=lambda p: p[1])                 # the lower lip of the cuff
            drop = (lip[0] - 0.8, lip[1] + 3.2)
            return [P(nm + " upper", layer, elem, "robe", seg(sh, el, [(0, 2.4, 2.4), (1, 2.2, 2.2)]), note),
                    P(nm + " forearm", layer, elem, "robe", seg(el, hd, [(0, 2.1, 2.1), (1, 2.0, 2.0)]), nm + " forearm"),
                    P(nm + " cuff", layer, elem, "robe", [f_(-2.6, 2.3), f_(0.8, 3.2), drop, f_(0.8, -3.2), f_(-2.6, -2.3)],
                      nm + ": bell cuff over the wrist with a hanging lip; the wrist joint is hidden")]

        bf = frame((px, Q["pelvis"][1] - 1.5), -90)
        self.rig = {k: v for k, v in locals().items() if k not in ("self", "Q")}     # joints / frames of this pose, for roster variants
        return [
            P("hair fall", "back", "head", "hair", [hf(-2, -4.6), hf(-6.2, -7.6), add(head, (-10.5, 15 + sw * 0.2)), add(head, (-6.5, 21)), add(head, (-2.5, 12)), hf(1, -1)],
              "long hair falling down the back to the waist: background, behind mantle and robe"),
            P("staff", "far", "weapon", "wood", seg(butt, cap, [(0, 0.8, 0.8), (1, 0.8, 0.8)]), "staff parallel to the body axis at rest; tilts back with the hair when casting"),
            P("staff crook", "far", "weapon", "gold", [st(Ls["staff"] - Q["grip_t"] - 1, -1.4), st(Ls["staff"] - Q["grip_t"] + 4.5, -3.4), st(Ls["staff"] - Q["grip_t"] + 6, -1.6),
                                                       st(Ls["staff"] - Q["grip_t"] + 1.5, 0), st(Ls["staff"] - Q["grip_t"] + 6, 1.6), st(Ls["staff"] - Q["grip_t"] + 4.5, 3.4),
                                                       st(Ls["staff"] - Q["grip_t"] - 1, 1.4)], "gold crescent cradling the orb"),
            E("orb", "far", "weapon", "glow", orb, 2.6, 2.6, "orb held in the crescent, above the head at rest"),
            *sleeve("far sleeve", "far", "front_arm", T["sh_f"], el_f, hd_f, "far (staff) arm behind the trunk at the shoulder"),
            fist("far hand", "far", "front_arm", "skin", grip, sa, 3.6, "far hand wrapped round the staff (drawn after it)"),
            P("robe", "body", "robe", "robe", [tf(1.5, -5.0), tf(1.5, 5.0), add(hem_f, (0, 0)), add(lerp(hem_b, hem_f, 0.66), (0, 1.2)), add(lerp(hem_b, hem_f, 0.33), (0, 0.6)), hem_b],
              "robe bell from the waist to the ground: replaces both legs; the far hem sits higher than the near hem"),
            P("robe split", "body", "robe", "robe_lt", [tf(1, 1.4), tf(1, 3.4), add(hem_f, (-2.5, 0.2)), add(hem_f, (-7.5, 0.6))], "under-robe showing in the front split"),
            P("hem trim", "body", "robe", "gold", [add(hem_b, (0, -1.4)), add(lerp(hem_b, hem_f, 0.5), (0, -0.4)), add(hem_f, (0, -1.6)), add(hem_f, (0, 0)),
                                                    add(lerp(hem_b, hem_f, 0.5), (0, 1.2)), hem_b], "gold hem band"),
            P("toe", "body", "robe", "boot", [add(hem_f, (-6, -1.2)), add(hem_f, (-1.5, -1.0)), add(hem_f, (-1.2, 1.2)), add(hem_f, (-6.2, 1.2))], "toe peeking under the front hem"),
            P("bodice", "body", "torso", "robe", [tf(0, -3.8), tf(4, -4.0), tf(Ls["torso"] - 2, -5.2), tf(Ls["torso"] + 0.4, -2.8), tf(Ls["torso"] + 0.4, 3.0), tf(Ls["torso"] - 3.5, 4.2),
                                                  tf(Ls["torso"] - 5.5, 5.4), tf(5, 4.4), tf(2, 3.6), tf(0, 4.2)], "bodice: shoulders, bust line forward, narrow waist, hips flaring into the robe"),
            P("bodice lacing", "body", "torso", "gold", [tf(2.0, 1.8), tf(Ls["torso"] - 2.5, 2.2), tf(Ls["torso"] - 2.5, 3.1), tf(2.0, 2.7)],
              "gold lacing just front of centre: the bodice front plane faces the viewer"),
            P("sash", "body", "torso", "sash", [tf(2.6, -5.0), tf(2.6, 5.2), tf(0.2, 5.2), tf(0.2, -5.0)], "teal sash over the robe seam"),
            P("sash tail", "body", "torso", "sash", [tf(0.6, -3.6), tf(0.6, -1.6), tf(-10, -2.6 - sw * 0.2), tf(-9, -4.8 - sw * 0.2)], "sash tail hanging down the robe"),
            P("neck", "body", "head", "skin", seg(top, add(neck, v(-90, 1.5)), [(0, 1.7, 1.7), (1, 1.5, 1.5)]), "slim neck, visible above the mantle"),
            *face_parts(hf, r=Ls["head"]),
            P("hair back", "body", "head", "hair", [hf(-6.0, -3.0), hf(-3.6, -7.4), hf(2.4, -7.8), hf(6.6, -5.2), hf(7.4, -1.0), hf(6.4, 2.0), hf(1.0, -2.0), hf(-3.0, -2.6)],
              "hair crown behind the face"),
            P("hair front", "body", "head", "hair", [hf(4.0, -4.0), hf(7.0, -2.6), hf(7.2, 1.2), hf(5.4, 3.6), hf(4.6, 1.0), hf(3.6, -1.0)], "side-parted front hair over the brow"),
            P("circlet", "body", "head", "gold", [hf(3.2, -5.6), hf(4.4, -5.6), hf(4.4, 2.8), hf(3.2, 2.8)], "gold circlet across the brow: her accessory"),
            P("mantle", "near", "torso", "mantle", [tf(Ls["torso"] + 1.2, -6.0), tf(Ls["torso"] + 1.6, 4.4), tf(Ls["torso"] - 4.2, 7.4), tf(Ls["torso"] - 6.0, 0.6), tf(Ls["torso"] - 4.4, -7.6)],
              "short mantle over both shoulders: hides the shoulder joints, sits over the far sleeve top"),
            P("mantle clasp", "near", "torso", "gold", [tf(Ls["torso"] - 2.6, 1.8), tf(Ls["torso"] - 2.6, 3.4), tf(Ls["torso"] - 4.2, 3.4), tf(Ls["torso"] - 4.2, 1.8)],
              "gold clasp on the mantle just front of centre: the chest is turned toward the viewer"),
            *sleeve("near sleeve", "near", "rear_arm", T["sh_n"], el_n, hd_n, "near (casting) arm: foreground, crosses in front of the bodice"),
            P("near palm", "near", "rear_arm", "skin", [add(hd_n, v(ang(el_n, hd_n) - 70, 2.0)), add(hd_n, v(ang(el_n, hd_n) - 20, 3.6)), add(hd_n, v(ang(el_n, hd_n) + 10, 3.8)),
                                                       add(hd_n, v(ang(el_n, hd_n) + 40, 3.2)), add(hd_n, v(ang(el_n, hd_n) + 90, 1.6))],
              "open palm, fingers fanned: the magic happens here"),
            P("hair lock", "front", "head", "hair", [hf(-3.6, -4.2), hf(-1.6, -5.6), add(head, (-3.2, 13)), add(head, (-5.6, 12))], "one lock falling over the near shoulder, over the mantle"),
        ]

    rest = dict(pelvis=(28, 42), lean=-2, staff_ang=-90, staff_hand=(39.5, 34), grip_t=22, hand_n=(31.5, 40.5), elbow_n=(-1, 0.6), sway=0.0)
    key = dict(pelvis=(27, 42), lean=14, staff_ang=-116, staff_hand=(30, 37), grip_t=14, elbow_f=(0, 1), hand_n=(50, 26), elbow_n=(0.2, 1), sway=-4.0)


# ------------------------------------------------------------------------------------------------ TOBIAS: cloaked rogue
class Tobias:
    name, cls = "tobias", "cloaked rogue (dagger) - thief family"
    L = dict(spine_lo=6.0, spine_hi=6.2, thigh=7.4, shin=7.2, uarm=6.2, farm=5.8, head=6.0, sh_w=10.0, hip_w=7.0, dagger=10.0)
    palette = dict(skin=(210, 150, 110), white=(236, 232, 224), brow=(128, 53, 26), mouth=(151, 90, 66), hair=(215, 90, 60), jerkin=(124, 78, 50), cloak=(140, 92, 54), lapel=(160, 120, 80), brass=(206, 164, 72), scarf=(206, 160, 52), legs=(112, 82, 58), wrap=(170, 140, 100),
                   boot=(60, 46, 40), blade=(210, 216, 228), gold=(196, 150, 60), belt=(90, 62, 40), eye=(30, 20, 20))


    Z = {"scarf tail A": 4, "scarf tail B": 5, "cloak": 3,
         "far thigh": 10, "far shin": 11, "far boot": 13, "wrap 0": 12,
         "far upper arm": 20, "far forearm": 22, "dagger": 23, "dagger guard": 24, "far fist": 25,
         "near thigh": 30, "near shin": 31, "wrap 1": 32, "near boot": 33, "neck": 38,
         "jerkin": 40, "lapel": 40.5, "buckle hi": 42, "buckle lo": 42, "jerkin hem": 41, "belt": 43, "pouch": 44, "scarf knot": 46.5,
         "hair back": 49, "face": 50, "eye": 51, "brow": 51.2, "mouth": 51.1, "eye white": 51.05, "hair tuft": 52,
         "near upper arm": 60, "near forearm": 62, "near hand": 63}

    def zfix(self, Q):
        if GRID and hasattr(self, "rig") and "hd_f" in self.rig and self.rig["hd_f"][0] > self.rig["sh_f"][0] + 3:
            return {"far forearm": 47, "dagger": 47.5, "dagger guard": 47.6, "far fist": 48}
        return {}

    def build(self, Q):
        Ls = self.L
        pelvis = Q["pelvis"]
        mid = add(pelvis, v(-90 + Q["lean_lo"], Ls["spine_lo"]))
        top = add(mid, v(-90 + Q["lean_hi"], Ls["spine_hi"]))
        sh_n, sh_f = add(top, v(Q["lean_hi"] + 180, Ls["sh_w"] / 2)), add(top, v(Q["lean_hi"], Ls["sh_w"] / 2))
        hip_n, hip_f = add(pelvis, v(Q["lean_lo"] + 180, Ls["hip_w"] / 2)), add(pelvis, v(Q["lean_lo"], Ls["hip_w"] / 2))
        neck = add(top, v(-90 + Q["lean_hi"] * 0.8, 2.4))
        head = add(neck, v(-90 + Q["lean_hi"] * 0.25 + Q.get("tilt", 0), Ls["head"]))
        hf = frame(head, -90 + Q["lean_hi"] * 0.25 + Q.get("tilt", 0))
        lo, hi = frame(pelvis, -90 + Q["lean_lo"]), frame(mid, -90 + Q["lean_hi"])
        kn_n, an_n = ik(hip_n, Q["foot_n"], Ls["thigh"], Ls["shin"], Q.get("knee_n", (-1, -0.3)), bend="knee")
        kn_f, an_f = ik(hip_f, Q["foot_f"], Ls["thigh"], Ls["shin"], Q.get("knee_f", (1, -0.3)), bend="knee")
        el_f, hd_f = ik(sh_f, Q["hand_f"], Ls["uarm"], Ls["farm"], Q.get("elbow_f", (0.3, -1)), bend="elbow")
        el_n, hd_n = ik(sh_n, Q["hand_n"], Ls["uarm"], Ls["farm"], Q.get("elbow_n", (0, 1)), bend="elbow")
        fa = ang(el_f, hd_f)
        da = Q.get("dagger_ang", fa + 180) if Q.get("reverse", True) else fa        # reverse grip: blade hangs down and back from the fist
        df = frame(hd_f, da)
        scarf_a = [neck]
        for a in Q["scarf"]:
            scarf_a.append(add(scarf_a[-1], v(a, 4.0)))
        scarf_b = [add(neck, (0, 1))]
        for a in Q["scarf"]:
            scarf_b.append(add(scarf_b[-1], v(a + 12, 3.4)))
        thigh = [(0, 2.6, 2.6), (0.5, 2.5, 2.4), (1, 2.0, 2.0)]
        shin = [(0, 2.3, 2.5), (0.15, 2.1, 2.0), (0.4, 2.5, 1.9), (1, 1.6, 1.6)]
        arm = [(0, 2.1, 2.1), (0.5, 1.7, 1.7), (1, 1.6, 1.8)]
        wraps = []
        for k, (kn, an, layer, elem) in enumerate(((kn_f, an_f, "far", "front_leg"), (kn_n, an_n, "body", "rear_leg"))):
            for f in (0.35, 0.6):
                c = lerp(kn, an, f)
                wraps.append(P(f"wrap {k} {f}", layer, elem, "wrap", rect_on(c, ang(kn, an) + 25, 0.6, 2.2), "leg wrap band (crosses the shin at an angle)"))

        def strip(pts, w, mat, nm, note):
            polys = []
            for i in range(len(pts) - 1):
                ww = w * (1 - 0.18 * i)
                polys.append(P(f"{nm} {i}", "back", "cape", mat, seg(pts[i], pts[i + 1], [(0, ww, ww), (1, ww * 0.85, ww * 0.85)]), note))
            return polys

        self.rig = {k: v for k, v in locals().items() if k not in ("self", "Q")}     # joints / frames of this pose, for roster variants
        return [
            *strip(scarf_a, 1.7, "scarf", "scarf tail A", "scarf tail streaming behind the head: background"),
            *strip(scarf_b, 1.2, "scarf", "scarf tail B", "second, shorter scarf tail (forked end)"),
            P("cloak", "back", "cape", "cloak", [add(sh_n, (0.5, -1.5)), add(sh_f, (-1, -1.2)), lo(-2, -6.5), add(lo(-6.5, -5), (-1, 0)), lo(-5, -8.5), add(lo(-8, -7.2), (-2, 1)),
                                                lo(-4.5, -11)], "short cloak hanging off the back to the hip with a ragged hem: background"),
            P("far thigh", "far", "front_leg", "legs", seg(hip_f, kn_f, thigh), "far thigh, knee splayed out toward the target"),
            P("far shin", "far", "front_leg", "legs", seg(kn_f, an_f, shin), "far shin"),
            boot("far boot", "far", "front_leg", "boot", an_f, Q.get("toe_f", 0), 5.0, 2.1, "soft far boot on the higher ground row"),
            P("far upper arm", "far", "front_arm", "jerkin", seg(sh_f, el_f, arm), "far (dagger) arm: elbow flared up and out"),
            P("far forearm", "far", "front_arm", "jerkin", seg(el_f, hd_f, arm), "far forearm"),
            P("dagger", "far", "weapon", "blade", [df(1.2, -1.3), df(Ls["dagger"] - 1.8, -1.1), df(Ls["dagger"], 0), df(Ls["dagger"] - 1.8, 1.1), df(1.2, 1.3)],
              "reverse-grip dagger: the blade continues the forearm line back toward the elbow"),
            P("dagger guard", "far", "weapon", "gold", rect_on(df(1.0, 0), da + 90, 2.0, 0.6), "guard"),
            fist("far fist", "far", "front_arm", "skin", hd_f, fa, 3.8, "far fist over the dagger grip"),
            P("near thigh", "body", "rear_leg", "legs", seg(hip_n, kn_n, thigh), "near thigh, knee splayed out backward: opens the leg window"),
            P("near shin", "body", "rear_leg", "legs", seg(kn_n, an_n, shin), "near shin"),
            boot("near boot", "body", "rear_leg", "boot", an_n, Q.get("toe_n", 0), 5.0, 2.2, "near boot on the lower ground row"),
            *wraps,
            P("jerkin", "body", "torso", "jerkin", [lo(-1, -3.4), lo(Ls["spine_lo"], -4.2), hi(Ls["spine_hi"] - 0.8, -5.2), hi(Ls["spine_hi"] + 0.8, -1.6), hi(Ls["spine_hi"] + 0.8, 2.0), hi(Ls["spine_hi"] - 0.6, 4.6), hi(Ls["spine_hi"] * 0.4, 5.4),
                                                    hi(0, 4.4), lo(Ls["spine_lo"] * 0.5, 3.4), lo(-1, 3.8)], "two-piece jerkin following the curled spine, chest forward, waist pinched"),
            P("lapel", "body", "torso", "lapel", [hi(Ls["spine_hi"] + 0.4, 1.2), hi(Ls["spine_hi"] + 0.4, 3.2), lo(Ls["spine_lo"] * 0.5, 2.2), lo(Ls["spine_lo"] * 0.5, 1.2)],
              "lighter lapel/front opening: breaks up the dark trunk"),
            P("buckle hi", "body", "torso", "brass", rect_on(hi(Ls["spine_hi"] * 0.55, 2.6), Q["lean_hi"] - 90, 0.7, 0.7), "brass buckle on the chest strap"),
            P("buckle lo", "body", "torso", "brass", rect_on(hi(Ls["spine_hi"] * 0.05, 2.8), Q["lean_hi"] - 90, 0.7, 0.7), "brass buckle"),
            P("jerkin hem", "body", "torso", "jerkin", [lo(0.5, -4.0), lo(0.5, 4.0), lo(-3.6, 4.4), lo(-2.4, 2.4), lo(-4.2, 0.8), lo(-2.6, -1.0), lo(-4.0, -2.8), lo(-2.4, -4.0)],
              "ragged jerkin hem over the hips: hides the hip joints"),
            P("belt", "body", "torso", "belt", [lo(1.6, -4.2), lo(1.6, 4.2), lo(0.2, 4.2), lo(0.2, -4.2)], "belt"),
            P("pouch", "body", "torso", "belt", rect_on(lo(-1.2, 3.2), Q["lean_lo"] - 90, 1.6, 1.4), "pouch on the far hip"),
            P("neck", "body", "head", "skin", seg(top, add(neck, v(-90, 1.5)), [(0, 1.7, 1.7), (1, 1.5, 1.5)]), "neck, visible under the jaw"),
            *face_parts(hf, r=Ls["head"]),
            P("hair back", "body", "head", "hair", [hf(-5.6, -2.4), hf(-3.2, -8.8), hf(-0.4, -6.0), hf(1.8, -9.4), hf(3.4, -6.2), hf(6.4, -7.8), hf(8.2, -3.0), hf(8.0, 1.0), hf(6.4, 2.6),
                                                    hf(1.0, -2.0), hf(-3.0, -2.6)], "messy hair behind the face, spikes pointing back; volume on the crown"),
            P("hair tuft", "body", "head", "hair", [hf(4.6, -2.6), hf(8.0, -1.0), hf(7.8, 3.0), hf(6.6, 5.6), hf(5.2, 5.4), hf(5.0, 3.0), hf(4.8, 1.0)], "front tuft standing up off the forehead (leaves a brow line of skin)"),
            E("scarf knot", "body", "cape", "scarf", add(neck, (0.4, 0.8)), 3.0, 2.2, "scarf knot over the throat, on top of the collar"),
            P("near upper arm", "near", "rear_arm", "cloak", seg(sh_n, el_n, arm), "near upper arm in the cloak colour: foreground over the jerkin"),
            P("near forearm", "near", "rear_arm", "jerkin", seg(el_n, hd_n, arm), "near forearm reaching forward as a guard"),
            P("near hand", "near", "rear_arm", "skin", [add(hd_n, v(ang(el_n, hd_n) - 80, 1.6)), add(hd_n, v(ang(el_n, hd_n) - 25, 2.6)), add(hd_n, v(ang(el_n, hd_n) + 5, 3.0)), add(hd_n, v(ang(el_n, hd_n) + 35, 2.6)), add(hd_n, v(ang(el_n, hd_n) + 95, 1.6)), add(hd_n, v(ang(el_n, hd_n) + 180, 1.4))], "open guard hand: palm with fingers forward"),
        ]

    rest = dict(pelvis=(26, 47), lean_lo=26, lean_hi=48, tilt=-30, foot_n=(14, 57.4), foot_f=(37, 55.4), toe_n=-4, toe_f=6,
                hand_f=(41, 47), elbow_f=(0.2, -1), hand_n=(38, 37), elbow_n=(0, 1), scarf=(178, 170, 160, 150), dagger_ang=118)
    key = dict(pelvis=(24, 48), lean_lo=42, lean_hi=60, tilt=-36, foot_n=(5, 57.4), foot_f=(41, 55.4), knee_n=(0, -1), toe_n=-18, toe_f=4,
               hand_f=(54, 39), elbow_f=(0, -1), hand_n=(18, 36), elbow_n=(-0.4, 1), scarf=(186, 184, 178, 172), dagger_ang=128)


# ------------------------------------------------------------------------------------------------ PIP: young archer
class Pip:
    name, cls = "pip", "young archer (great bow) - sniper family"
    L = dict(torso=10.5, thigh=6.0, shin=6.0, uarm=5.0, farm=4.6, head=6.2, sh_w=9.0, hip_w=6.4, bow=44.0)
    palette = dict(skin=(235, 190, 150), white=(236, 232, 224), brow=(150, 140, 150), mouth=(169, 114, 90), hair=(240, 200, 60), hood=(70, 116, 58), tunic=(84, 130, 68), sleeve=(150, 172, 100), leather=(124, 86, 52), legs=(118, 106, 64), boot=(92, 62, 40),
                   wood=(150, 100, 56), string=(184, 178, 160), fletch=(232, 227, 217), steel=(214, 214, 216), eye=(40, 30, 30))


    Z = {"fletch": 1, "quiver": 2, "hood tail": 3,
         "far thigh": 10, "far shin": 11, "far boot top": 12, "far boot": 13, "far upper arm": 20, "far bracer": 22,
         "near thigh": 30, "near shin": 31, "near boot top": 32, "near boot": 33, "neck": 38,
         "tunic": 40, "vest": 41, "tunic laces": 41.5, "strap": 42, "belt": 43, "capelet": 45,
         "hood back": 49, "face": 50, "eye": 51, "brow": 51.2, "mouth": 51.1, "eye white": 51.05, "hair fringe": 52, "hood rim": 53,
         "bow limb": 55, "string a": 55.5, "string b": 55.5, "bow hand": 56, "arrow": 57, "arrow head": 57.1,
         "near upper arm": 60, "near forearm": 62, "near hand": 63}

    def zfix(self, Q):
        return {}

    def build(self, Q):
        Ls = self.L
        T = trunk(Q["pelvis"], Q["lean"], Ls["torso"], Ls["sh_w"], Ls["hip_w"])
        tf, top = T["tf"], T["top"]
        neck = add(top, v(T["up"], 2.2))
        head = add(neck, v(-90 + Q["lean"] * 0.4 + Q.get("tilt", 0), Ls["head"] - 0.6))
        hf = frame(head, -90 + Q["lean"] * 0.4 + Q.get("tilt", 0))
        kn_n, an_n = ik(T["hip_n"], Q["foot_n"], Ls["thigh"], Ls["shin"], Q.get("knee_n", (1, 0)), bend="knee")
        kn_f, an_f = ik(T["hip_f"], Q["foot_f"], Ls["thigh"], Ls["shin"], Q.get("knee_f", (1, 0)), bend="knee")
        bow_hand = Q["bow_hand"]
        el_f, hd_f = ik(T["sh_f"], bow_hand, Ls["uarm"], Ls["farm"], Q.get("elbow_f", (0.3, 1)), bend="elbow")
        el_n, hd_n = ik(T["sh_n"], Q["hand_n"], Ls["uarm"], Ls["farm"], Q.get("elbow_n", (-1, 0.3)), bend="elbow")
        bf = frame(hd_f, Q["bow_ang"])
        Lb, bend = Ls["bow"] / 2, Q.get("bend", 2.6)
        limb = [bf(-Lb, -1.6), bf(-Lb + 2, -0.2), bf(-Lb * 0.6, bend * 0.8), bf(-Lb * 0.25, bend), bf(0, bend * 0.9), bf(Lb * 0.25, bend), bf(Lb * 0.6, bend * 0.8),
                bf(Lb - 2, -0.2), bf(Lb, -1.6)]
        str_mid = hd_n if Q.get("draw") else bf(0, -0.6)
        qf = frame(add(T["sh_n"], (0.6, 0.4)), -90 - 32 + Q["lean"])
        thigh = [(0, 2.4, 2.4), (0.5, 2.4, 2.3), (1, 1.9, 1.9)]
        shin = [(0, 2.2, 2.4), (0.15, 2.0, 1.9), (0.4, 2.3, 1.8), (1, 1.6, 1.6)]
        arm = [(0, 2.0, 2.0), (0.5, 1.6, 1.6), (1, 1.5, 1.7)]
        parts = [
            P("quiver", "back", "cape", "leather", [qf(-11, -1.8), qf(3, -2.4), qf(3, 2.4), qf(-11, 1.8)], "quiver diagonal across the back, from the near shoulder down to the far hip"),
            *[P(f"fletch {k}", "back", "cape", "fletch", [qf(2.6, o - 0.8), qf(6.8, o - 1.4 + k * 0.4), qf(6.8, o + 0.4 + k * 0.4), qf(2.6, o + 0.6)], "fletchings fanning above the near shoulder")
              for k, o in enumerate((-1.4, 0.2, 1.6))],
            P("hood tail", "back", "head", "hood", [hf(-2, -5.2), hf(-6.4, -8.4), add(head, (-10.5, 4.4)), hf(-1, -2)], "hood point falling back behind the head"),
            P("far thigh", "far", "front_leg", "legs", seg(T["hip_f"], kn_f, thigh), "far thigh (the bent, unweighted leg)"),
            P("far shin", "far", "front_leg", "legs", seg(kn_f, an_f, shin), "far shin"),
            P("far boot top", "far", "front_leg", "boot", seg(lerp(kn_f, an_f, 0.45), an_f, [(0, 2.6, 2.6), (1, 2.0, 2.0)]), "boot cuff over the far shin"),
            boot("far boot", "far", "front_leg", "boot", an_f, Q.get("toe_f", 4), 4.4, 2.0, "far foot on the higher ground row"),
            P("far upper arm", "far", "front_arm", "sleeve", seg(T["sh_f"], el_f, arm), "far (bow) arm, short and foreshortened"),
            P("far bracer", "far", "front_arm", "leather", seg(el_f, hd_f, [(0, 1.9, 1.9), (1, 1.9, 1.9)]), "leather bracer on the bow forearm"),
            P("near thigh", "body", "rear_leg", "legs", seg(T["hip_n"], kn_n, thigh), "near thigh (the straight weight leg)"),
            P("near shin", "body", "rear_leg", "legs", seg(kn_n, an_n, shin), "near shin"),
            P("near boot top", "body", "rear_leg", "boot", seg(lerp(kn_n, an_n, 0.45), an_n, [(0, 2.7, 2.7), (1, 2.1, 2.1)]), "boot cuff over the near shin"),
            boot("near boot", "body", "rear_leg", "boot", an_n, Q.get("toe_n", -4), 4.6, 2.1, "near foot on the lower ground row"),
            P("tunic", "body", "torso", "tunic", [tf(-4.5, -4.8), tf(0.6, -4.0), tf(4, -4.4), tf(Ls["torso"] - 1, -4.8), tf(Ls["torso"] + 0.6, -2.2), tf(Ls["torso"] + 0.6, 3.4),
                                                  tf(Ls["torso"] - 2.5, 4.8), tf(3.5, 4.0), tf(0.6, 3.6), tf(-3.5, 5.0), tf(-5.0, 2.4), tf(-4.0, 0.4), tf(-5.4, -1.8)],
              "tunic: chest, belted waist, flaring skirt to mid-thigh with a notched hem"),
            P("tunic laces", "body", "torso", "sleeve", [tf(2.0, 1.0), tf(Ls["torso"] - 0.8, 1.4), tf(Ls["torso"] - 0.8, 2.2), tf(2.0, 1.8)],
              "light laces just front of centre: the chest is turned toward the viewer"),
            P("vest", "body", "torso", "leather", [tf(1.5, -3.6), tf(Ls["torso"] - 1.5, -3.8), tf(Ls["torso"] - 1.5, 0.8), tf(1.5, 1.2)], "leather vest"),
            P("strap", "body", "torso", "leather", seg(tf(Ls["torso"] - 0.5, 3.6), tf(0.5, -4.4), [(0, 0.7, 0.7), (1, 0.7, 0.7)]), "quiver strap across the chest"),
            P("belt", "body", "torso", "leather", [tf(1.2, -4.8), tf(1.2, 4.8), tf(-0.2, 4.8), tf(-0.2, -4.8)], "belt"),
            P("neck", "body", "head", "skin", seg(top, add(neck, v(-90, 1.5)), [(0, 1.6, 1.6), (1, 1.4, 1.4)]), "neck, visible under the jaw"),
            *face_parts(hf, r=Ls["head"]),
            P("hood back", "body", "head", "hood", [hf(-6.6, -2.6), hf(-5.0, -7.2), hf(0, -8.4), hf(4.6, -6.6), hf(7.2, -3.0), hf(7.0, 1.6), hf(5.0, 3.6), hf(0, 0), hf(-4.0, -1.0)],
              "hood shell behind the face"),
            P("hair fringe", "body", "head", "hair", [hf(3.0, -3.6), hf(5.6, -2.4), hf(5.6, 2.4), hf(4.2, 3.8), hf(3.2, 1.4)], "fringe under the hood rim, over the brow"),
            P("hood rim", "body", "head", "hood", [hf(5.2, -4.8), hf(7.2, -3.0), hf(7.2, 2.0), hf(6.0, 2.6), hf(6.0, -2.4), hf(4.4, -4.2), hf(-3.0, -4.2), hf(-3.0, -5.4)],
              "hood rim framing the top and back edge of the face"),
            P("capelet", "near", "torso", "hood", [tf(Ls["torso"] + 1.0, -5.6), tf(Ls["torso"] + 1.2, 4.2), tf(Ls["torso"] - 3.8, 6.0), tf(Ls["torso"] - 4.6, 1.0), tf(Ls["torso"] - 3.6, -6.4)],
              "hood capelet over both shoulders: hides the shoulder joints"),
            P("near upper arm", "near", "rear_arm", "sleeve", seg(T["sh_n"], el_n, arm), "near (draw) arm: foreground, light sleeve so the high elbow reads against the hood"),
            P("near forearm", "near", "rear_arm", "leather", seg(el_n, hd_n, arm), "near glove sleeve"),
            fist("near hand", "near", "rear_arm", "skin", hd_n, ang(el_n, hd_n), 3.4, "draw hand"),
            Ln("string a", "front", "weapon", "string", limb[0], str_mid, "string: top of the stack, crosses the body when drawn"),
            Ln("string b", "front", "weapon", "string", str_mid, limb[-1], "string lower half"),
            *[P(f"bow limb {i}", "front", "weapon", "wood", seg(limb[i], limb[i + 1], [(0, 0.95, 0.95), (1, 0.95, 0.95)]), "bow stave taller than Pip, in front of the whole body; recurved tips")
              for i in range(len(limb) - 1)],
            fist("bow hand", "front", "front_arm", "skin", hd_f, Q["bow_ang"], 3.6, "bow hand wrapped over the grip, drawn last"),
        ]
        if Q.get("draw"):
            af = frame(hd_n, ang(hd_n, hd_f))
            Lr = dist(hd_n, hd_f) + 7
            parts += [Ln("arrow", "front", "weapon", "wood", hd_n, af(Lr, 0), "arrow on the shoulder line: draw elbow, hand and arrow make one straight line"),
                      P("arrow head", "front", "weapon", "steel", [af(Lr - 0.4, -1.2), af(Lr + 2.2, 0), af(Lr - 0.4, 1.2)], "arrow head")]
        self.rig = {k: v for k, v in locals().items() if k not in ("self", "Q")}     # joints / frames of this pose, for roster variants
        return parts

    rest = dict(pelvis=(24, 46), lean=0, foot_n=(21.5, 57.4), foot_f=(29, 55.4), knee_f=(1, -0.4), toe_n=-4, toe_f=8,
                bow_hand=(35, 37), bow_ang=-92, bend=2.6, hand_n=(19.5, 45), elbow_n=(-1, 0.2))
    key = dict(pelvis=(22, 46), lean=-4, tilt=-3, foot_n=(17, 57.4), foot_f=(31, 55.4), knee_f=(1, -0.4), toe_n=-6, toe_f=6,
               bow_hand=(36, 31.5), bow_ang=-90, bend=4.2, elbow_f=(0, 1), hand_n=(24.5, 31.5), elbow_n=(-1, -0.7), draw=True)


CAST = [Brisa(), Soraya(), Tobias(), Pip()]

# what must sit above what (upper, lower), checked on real pixels in every pose
AUDIT = {
    "brisa": [("face", "hair back"), ("hair fringe", "face"), ("breastplate", "neck"), ("face", "breastplate"), ("breastplate", "near thigh"),
              ("tabard front", "near thigh"), ("near thigh", "far thigh"), ("near greave", "far greave"), ("breastplate", "far upper arm"),
              ("far fist", "spear shaft"), ("far pauldron", "far upper arm"), ("near pauldron", "near upper arm"), ("near upper arm", "breastplate"),
              ("shield", "near upper arm"), ("shield", "breastplate"), ("shield", "tabard front"), ("shield boss", "shield")],
    "soraya": [("face", "hair back"), ("hair front", "face"), ("bodice", "neck"), ("face", "mantle"), ("hair back", "mantle"), ("mantle", "bodice"),
               ("robe", "toe"), ("robe", "far sleeve upper"), ("bodice", "robe"), ("far hand", "staff"), ("hair lock", "mantle"),
               ("near sleeve", "hair lock"), ("near sleeve", "bodice"), ("near palm", "near sleeve"), ("face", "staff"), ("face", "orb")],
    "tobias": [("face", "hair back"), ("hair tuft", "face"), ("jerkin", "neck"), ("face", "scarf knot"), ("scarf knot", "jerkin"),
               ("jerkin", "cloak"), ("jerkin", "scarf tail"), ("face", "scarf tail"), ("near thigh", "far thigh"), ("jerkin hem", "near thigh"),
               ("jerkin", "far upper arm"), ("far fist", "dagger"), ("near upper arm", "jerkin"), ("near hand", "near forearm")],
    "pip": [("face", "hood back"), ("hood rim", "face"), ("hair fringe", "face"), ("tunic", "neck"), ("face", "capelet"), ("hood back", "capelet"),
            ("capelet", "tunic"), ("tunic", "quiver"), ("face", "quiver"), ("hood back", "hood tail"), ("tunic", "far upper arm"),
            ("near thigh", "far thigh"), ("tunic", "near thigh"), ("bow hand", "bow limb"), ("near hand", "string"), ("near hand", "arrow"),
            ("near upper arm", "bow limb"), ("near upper arm", "string"), ("bow limb", "far bracer"), ("string", "face")],
}


# ------------------------------------------------------------------------------------------------ previews and tables
ECOL = {"head": (255, 230, 0), "torso": (0, 220, 255), "front_arm": (60, 255, 60), "rear_arm": (30, 140, 30), "front_leg": (255, 120, 255),
        "rear_leg": (160, 60, 160), "weapon": (255, 60, 60), "shield": (255, 160, 0), "robe": (0, 120, 255), "cape": (120, 200, 255)}
TCOL = {"back": (80, 140, 255), "far": (60, 200, 200), "body": (80, 230, 80), "near": (255, 120, 40), "front": (255, 40, 200)}


def to_img(out, S, bg=(62, 54, 80)):
    t = np.zeros((64, 64, 3), np.uint8); t[:] = bg
    m = out[..., 3] > 0; t[m] = out[..., :3][m]
    return Image.fromarray(t).resize((64 * S, 64 * S), Image.NEAREST)


def boxes(elem_map):
    b = {}
    for e in ECOL:
        ys, xs = np.nonzero(elem_map == e)
        if len(xs):
            b[e] = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return b


def main(out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    S = 6
    tiles, md, js = [], ["# Puppets v2: stacking, back to front", "", "Tiers:"] + [f"- **{k}**: {v_}" for k, v_ in TIER.items()] + [""], {}
    for pup in CAST:
        row = []
        for label, pose in (("rest", pup.rest), ("key", pup.key)):
            img, emap, order, owner = render(pup, pose)
            np.save(out / f"puppet2_{pup.name}_{label}.npy", img)
            row.append(to_img(img, S))
            bi = to_img(img, S); d = ImageDraw.Draw(bi)
            for e, (x0, y0, x1, y1) in boxes(emap).items():
                d.rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], outline=ECOL[e], width=2); d.text((x0 * S + 3, y0 * S + 2), e, fill=ECOL[e])
            row.append(bi)
            if label == "rest":
                ti = Image.new("RGB", (64 * S, 64 * S), (20, 20, 20)); td = ImageDraw.Draw(ti)
                for i, p in enumerate(order):
                    m = owner == i
                    if m.any():
                        ys, xs = np.nonzero(m)
                        td.point(list(zip((xs * S + S // 2).tolist(), (ys * S + S // 2).tolist())), fill=TCOL[p.layer])
                big = ti.resize((64 * S, 64 * S))
                tdd = ImageDraw.Draw(big)
                lab = Image.fromarray(np.zeros((1, 1, 3), np.uint8))
                tier_img = Image.new("RGB", (64 * S, 64 * S), (20, 20, 20))
                arr = np.zeros((64, 64, 3), np.uint8)
                for i, p in enumerate(order):
                    arr[owner == i] = TCOL[p.layer]
                tier_img = Image.fromarray(arr).resize((64 * S, 64 * S), Image.NEAREST)
                dd = ImageDraw.Draw(tier_img)
                y = 4
                for k_, c in TCOL.items():
                    dd.rectangle([4, y, 14, y + 10], fill=c); dd.text((18, y), k_, fill=(255, 255, 255)); y += 14
                row.append(tier_img)
                # stacking table measured from pixels
                rows_, prev_owner = [], np.full((64, 64), -1, int)
                for i, p in enumerate(order):
                    m = mask_of(p)
                    covers = sorted({order[j].name for j in np.unique(prev_owner[m]) if j >= 0})
                    prev_owner[m] = i
                    rows_.append(dict(order=i + 1, part=p.name, tier=p.layer, element=p.elem, note=p.note, covers=covers, visible_px=int((owner == i).sum())))
                for r in rows_:
                    r["covered_by"] = [q["part"] for q in rows_ if r["part"] in q["covers"]]
                js[pup.name] = rows_
                for r, q in zip(rows_, order):
                    r["z"] = q.z
                md += [f"## {pup.name}: {pup.cls}", "", "| # | z | part | tier | element | note | covers | covered by | visible px |", "|---|---|---|---|---|---|---|---|---|"]
                md += [f"| {r['order']} | {r['z']} | {r['part']} | {r['tier']} | {r['element']} | {r['note']} | {', '.join(r['covers']) or '-'} | {', '.join(r['covered_by']) or '-'} | {r['visible_px']} |"
                       for r in rows_]
                md.append("")
        tiles.append(row)
    W = 5 * (64 * S + 8)
    sheet = Image.new("RGB", (W, len(tiles) * (64 * S + 8)), (14, 14, 14))
    for r, row in enumerate(tiles):
        order_ = [row[0], row[1], row[2], row[3], row[4]]
        for c, im in enumerate(order_):
            sheet.paste(im, (c * (64 * S + 8), r * (64 * S + 8)))
    save_png(sheet, out / "puppets2_sheet.png")
    sil = Image.new("RGB", (4 * 2 * (64 * 3 + 6), 64 * 3), (214, 208, 198))
    x = 0
    for pup in CAST:
        for pose in (pup.rest, pup.key):
            img = render(pup, pose)[0]
            t = np.full((64, 64, 3), 214, np.uint8); t[img[..., 3] > 0] = (30, 26, 36)
            sil.paste(Image.fromarray(t).resize((192, 192), Image.NEAREST), (x, 0)); x += 198
    save_png(sil, out / "puppets2_silhouettes.png")
    md += ["## Depth audit (pixel check of the rules in AUDIT)", ""]
    for pup in CAST:
        for label, pose in (("rest", pup.rest), ("key", pup.key)):
            bad = audit(pup, pose, AUDIT[pup.name])
            md.append(f"- {pup.name} {label}: {len(AUDIT[pup.name])} rules, " + ("all hold" if not bad else "VIOLATIONS: " + "; ".join(bad)))
            print(pup.name, label, "audit:", "ok" if not bad else bad)
    (out / "puppets2_stacking.md").write_text("\n".join(md), encoding="utf-8")
    (out / "puppets2_stacking.json").write_text(json.dumps(js, indent=1))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
