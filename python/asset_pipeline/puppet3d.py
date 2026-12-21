#!/usr/bin/env python3
"""puppet3d.py - re-pose one character's painted views (side, 3/4, front, 3/4 back, back + their mirrors) through a 3D-yaw skeleton.

For every frame the view whose yaw is nearest the pose's body yaw supplies the painted parts; each part is moved by an affine map
built from the projected joints (rotation, plus scaling along the limb for foreshortening). Mirrored views come from rendering the mirrored
pose (yaw -> 180 - yaw, chirality flipped) and flipping the canvas. Parts the base view never showed fall back to a flat part colour.
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle_rig as br                     # noqa: E402
import battle3d as b3                       # noqa: E402
import battle_puppet as bp                  # noqa: E402
import portrait_finish as pf                # noqa: E402

G = 128
ORDER_IDS = b3.IDS


TARGET_H = 108                       # figure height in the 128 grid (54 cells of the 64 cell)
SHADOW, SHADOW_RX, SHADOW_RY = (44, 38, 60), 10.0, 2.0


def scale_about(hi, s, px=64.0, py=121.0):
    """Uniform scale of the 128 canvas about the ground point (nearest sampling)."""
    if abs(s - 1.0) < 1e-3:
        return hi
    yy, xx = np.mgrid[0:G, 0:G].astype(float)
    sx = np.rint(px + (xx + 0.5 - px) / s - 0.5).astype(int)
    sy = np.rint(py + (yy + 0.5 - py) / s - 0.5).astype(int)
    ok = (sx >= 0) & (sx < G) & (sy >= 0) & (sy < G)
    out = np.zeros_like(hi)
    out[ok] = hi[sy[ok], sx[ok]]
    return out


def scale_xy(hi, sx, sy, px=64.0, py=121.0):
    yy, xx = np.mgrid[0:G, 0:G].astype(float)
    ix = np.rint(px + (xx + 0.5 - px) / sx - 0.5).astype(int)
    iy = np.rint(py + (yy + 0.5 - py) / sy - 0.5).astype(int)
    ok = (ix >= 0) & (ix < G) & (iy >= 0) & (iy < G)
    out = np.zeros_like(hi)
    out[ok] = hi[iy[ok], ix[ok]]
    return out


def tidy(o):
    """Fill one-pixel pinholes (empty pixel whose 8 neighbours are mostly solid) with the commonest neighbour colour."""
    a = o[..., 3] > 0
    p = np.pad(a, 1)
    nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    holes = (~a) & (nb >= 7)
    for y, x in zip(*np.nonzero(holes)):
        cols = [tuple(o[y + dy, x + dx, :3]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                if (dy or dx) and 0 <= y + dy < 64 and 0 <= x + dx < 64 and o[y + dy, x + dx, 3] > 0]
        if cols:
            o[y, x, :3] = max(set(cols), key=cols.count)
            o[y, x, 3] = 255


def norm(a):
    a = (a + 180) % 360 - 180
    return a


def mirror_pose(p):
    q = copy.deepcopy(p)
    q["yaw"] = norm(180 - p.get("yaw", 0))
    q["twist"] = -p.get("twist", 0)
    q["hturn"] = -p.get("hturn", 0)
    q["root"] = (64 - p["root"][0], p["root"][1])
    return q


def geo(look, pose, chir=1):
    """part -> (anchor x, anchor y, angle deg, length) in cell units, from the projected joints."""
    J = b3.sh3(look, pose, chir)
    yh, ys = J["_yh"], J["_ys"]

    def A(n):
        return (J[n][0], J[n][1])
    ang = b3.ang2

    def seg(a, b):
        return (a[0], a[1], ang(a, b), math.hypot(b[0] - a[0], b[1] - a[1]))
    g = {}
    g["head"] = (J["head"][0], J["head"][1], ang(A("neck"), A("head")), 0.0)
    g["torso"] = seg(A("pelvis"), A("neck"))
    g["torso"] = g["torso"][:3] + (0.0,)
    g["cape"] = A("neck") + (ang(A("neck"), A("pelvis")), 0.0)
    for nm in ("ln", "lf"):
        g[f"{nm}_thigh"] = seg(A(nm + "_hip"), A(nm + "_knee"))
        g[f"{nm}_shin"] = seg(A(nm + "_knee"), A(nm + "_ankle"))
        g[f"{nm}_foot"] = A(nm + "_ankle") + (0.0, 0.0)
    for nm in ("sw", "sh"):
        g[f"{nm}_upper"] = seg(A(nm + "_shoulder"), A(nm + "_elbow"))
        g[f"{nm}_fore"] = seg(A(nm + "_elbow"), A(nm + "_hand"))
    h = A("haft")
    a = math.radians(pose["blade"])
    tip = (h[0] + math.cos(a) * math.cos(ys * b3.WEAPON_TURN) * 10, h[1] + math.sin(a) * 10)
    g["blade"] = seg(h, tip)
    return g


class View:
    def __init__(self, look, base_pose, rgba, maxdist=4):
        self.look, self.base_pose = look, base_pose
        lab = b3.render(look, base_pose, mode="labels")
        al = rgba[..., 3] > 0
        d, (iy, ix) = ndi.distance_transform_edt(lab == 0, return_indices=True)
        out = lab.copy()
        rows = np.arange(G)[:, None] * np.ones((1, G), int)
        near = (lab == 0) & al & (d <= maxdist) & (rows < 108)
        out[near] = lab[iy[near], ix[near]]
        keep = al & (out > 0)
        self.rgba = rgba.copy()
        self.rgba[..., 3] = np.where(keep, 255, 0)
        self.labels = np.where(keep, out, 0)
        self.geo0 = geo(look, base_pose)
        self.parts = {}
        for name, pid in ORDER_IDS.items():
            vis = keep & (self.labels == pid)
            fp = b3.render(look, base_pose, mode="labels", only=name) == pid
            if name.startswith(("ln_", "lf_")) or name.startswith(("sw_", "sh_")):
                fp = ndi.binary_dilation(fp, np.ones((3, 3), bool)) if name.startswith(("ln_", "lf_")) else fp       # legs: one hi-res pixel fatter
            if vis.sum() < 4:
                twin = {"ln_": "lf_", "lf_": "ln_", "sw_": "sh_", "sh_": "sw_"}[name[:3]] + name[3:] if name[:3] in ("ln_", "lf_", "sw_", "sh_") else None
                tv = (keep & (self.labels == ORDER_IDS[twin])) if twin else None
                if tv is not None and tv.sum() >= 4:                       # a hidden part takes the commonest colour of its twin (same trousers / sleeve)
                    cols = [tuple(c) for c in rgba[..., :3][tv]]
                    flat = np.array(max(set(cols), key=cols.count), np.uint8)
                    self.parts[name] = (fp, np.broadcast_to(flat, rgba[..., :3].shape).copy())
                else:
                    self.parts[name] = (fp, None)
                continue
            idx = ndi.distance_transform_edt(~vis, return_distances=False, return_indices=True)
            colmap = rgba[..., :3][idx[0], idx[1]]
            if name.endswith("_fore"):                                   # forearms: lift the dark bracer/sleeve tones so they separate from the chest
                lum = colmap.astype(float) @ np.array([0.299, 0.587, 0.114])
                lift = np.clip(colmap.astype(float) * 1.35 + 10, 0, 255)
                colmap = np.where((lum < 105)[..., None], lift, colmap).astype(np.uint8)        # only the dark tones: skin and highlights stay as painted
            self.parts[name] = (fp | vis, colmap)


class Puppet3D:
    def __init__(self, look, base_poses, rgbas, palette_colours=20, views=None):
        """base_poses/rgbas: view yaw -> pose / finished 128 RGBA. One shared palette is locked across all views."""
        self.vids = tuple(views or b3.VIEWS)
        mos = np.concatenate([rgbas[v][..., :3] for v in self.vids], axis=1)
        locked = np.asarray(pf.palette_lock(Image.fromarray(mos), palette_colours)).copy()
        self.views = {}
        for i, v in enumerate(self.vids):
            r = rgbas[v].copy()
            r[..., :3] = locked[:, i * G:(i + 1) * G]
            self.views[v] = View(look, base_poses[v], r)
        al = np.concatenate([self.views[v].rgba[..., 3][..., None] > 0 for v in self.vids], axis=1)[..., 0]
        self.palette = np.unique(mos_locked(locked, al), axis=0)
        self.look = look
        self.base_pose0 = base_poses[self.vids[0]]
        hi = self.render(self.base_pose0, skip=("blade",))
        rows = np.nonzero((hi[..., 3] > 0).any(1))[0]
        self.fig_h = int(rows.max() - rows.min() + 1)
        self.scale = max(0.85, min(1.15, TARGET_H / self.fig_h))        # one standard figure height for every character

    def pick(self, pose):
        yaw = norm(pose.get("yaw", 0) + 0.5 * pose.get("twist", 0))
        best = None
        for v in self.vids:
            for mir in (False, True):
                yv = v if not mir else norm(180 - v)
                key = (abs(norm(yaw - yv)), mir)
                if best is None or key < best[0]:
                    best = (key, v, mir)
        return best[1], best[2]

    def render(self, pose, skip=(), only=None):
        v, mir = self.pick(pose)
        view = self.views[v]
        p2 = mirror_pose(pose) if mir else pose
        chir = -1 if mir else 1
        g1 = geo(self.look, p2, chir)
        _, its = b3.items(self.look, p2, chir)
        seen, order = set(), []
        for _, part, *_ in its:
            if part not in seen:
                seen.add(part)
                order.append(part)
        out = np.zeros((G, G, 4), np.uint8)
        yy, xx = np.mgrid[0:G, 0:G].astype(float)
        proc = getattr(self, "proc", ())
        J1 = b3.sh3(self.look, p2, chir) if proc else None
        for name in order:
            if name in skip or (only and name not in only):
                continue
            if name in proc:
                out = self.draw_weapon(out, J1, p2) if name == "blade" else self.draw_proc(out, name, J1, chir)
                if name == "blade" and not only:
                    out = self.draw_fist(out, J1, "sw")
                    if self.look.weapon == "bow" and (p2.get("nock") or 0) > 0.5:
                        out = self.draw_fist(out, J1, "sh")           # the draw hand holds the string
                continue
            fp, col = view.parts[name]
            if not fp.any():
                continue
            ax0, ay0, t0, L0 = view.geo0[name]
            ax1, ay1, t1, L1 = g1[name]
            k = 1.0
            if L0 > 3 and name not in ("torso", "head", "cape", "blade") and not name.endswith("_foot"):      # the weapon is never stretched
                k = max(0.8, min(1.3, L1 / L0))
            if name.endswith("_foot"):
                t0 = t1 = 0.0
            u0 = (math.cos(math.radians(t0)), math.sin(math.radians(t0)))
            u1 = (math.cos(math.radians(t1)), math.sin(math.radians(t1)))
            dx, dy = xx + 0.5 - ax1 * 2, yy + 0.5 - ay1 * 2
            p = (dx * u1[0] + dy * u1[1]) / k                      # along the part axis (destination -> source)
            q = -dx * u1[1] + dy * u1[0]
            if name == "blade" and p2.get("hflip", 1) != view.base_pose.get("hflip", 1):
                q = -q                                                 # mirror the painted axe across its haft: the edge leads the swing
            sx = ax0 * 2 + p * u0[0] - q * u0[1] - 0.5
            sy = ay0 * 2 + p * u0[1] + q * u0[0] - 0.5
            ix, iy = np.rint(sx).astype(int), np.rint(sy).astype(int)
            ok = (ix >= 0) & (ix < G) & (iy >= 0) & (iy < G)
            ixc, iyc = np.clip(ix, 0, G - 1), np.clip(iy, 0, G - 1)
            m = ok & fp[iyc, ixc]
            if col is None:
                c = np.array(b3.colour_of(self.look, name, "metal" if name == "blade" else None), np.uint8)
                c = self.palette[np.argmin(((self.palette.astype(float) - c) ** 2).sum(1))]
                out[m, :3] = c
            else:
                out[m, :3] = col[iyc, ixc][m]
            out[m, 3] = 255
        if mir:
            out = out[:, ::-1].copy()
        return out

    def hires(self, pose, extra=1.0, dy=0.0, **kw):
        """Rendered pose at the standard size, then 'depth': a slightly larger, lower figure when it comes toward the viewer."""
        hi = scale_about(self.render(pose, **kw), self.scale * extra)
        sq = float(pose.get("squash", 0.0))
        if sq:
            hi = scale_xy(hi, 1.0 + 0.04 * sq, 1.0 - 0.06 * sq)                      # landing squash: a little lower and wider
        if dy:
            sh = int(round(dy * 2))
            hi = np.roll(hi, sh, axis=0)
            if sh > 0:
                hi[:sh] = 0
        return hi

    def _pal(self, c):
        pal = self.palette.astype(float)
        return tuple(int(v) for v in self.palette[np.argmin(((pal - np.array(c, float)) ** 2).sum(1))])

    def draw_proc(self, out, name, J, chir=1):
        """Limbs drawn as solid, outlined capsules in the character's own palette colours: legs and arms keep their full width in any pose
        (rotating thin painted limbs turns them into ribbons). Colours come from the look; outlines are a darkened tone of each fill."""
        S = 2.0
        L = self.look
        hv = L.heavy
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)

        def P(k):
            return (J[k][0] * S, J[k][1] * S)

        def cap(a, b, w, fill):
            ol = self._pal(tuple(c * 0.42 for c in fill))
            for col, ww in ((ol, w + 3.0), (fill, w)):
                d.line([a, b], fill=col + (255,), width=int(round(ww)))
                for q in (a, b):
                    r = ww / 2.0
                    d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=col + (255,))

        def shade(c, f):
            return self._pal(tuple(v * f for v in c))
        trousers, boot, tunic, bracer, skin = (self._pal(L.legs or L.armour), self._pal(L.boot or L.armour_dark), self._pal(L.armour),
                                              self._pal(L.bracer or L.armour_dark), self._pal(L.skin))
        yh = J["_yh"]
        if name[:3] in ("ln_", "lf_"):
            side = name[:2]
            k = 1.0 if side == "ln" else 0.82
            if name.endswith("_thigh"):
                cap(P(side + "_hip"), P(side + "_knee"), 8.4 * hv * S * 0.85, shade(trousers, k))
            elif name.endswith("_shin"):
                cap(P(side + "_knee"), P(side + "_ankle"), 6.4 * hv * S * 0.85, shade(trousers, k))
                a, b = P(side + "_knee"), P(side + "_ankle")
                cap((a[0] + (b[0] - a[0]) * 0.55, a[1] + (b[1] - a[1]) * 0.55), b, 5.9 * hv * S * 0.85, shade(boot, 1.0))       # boot shaft
                if L.fur:                                                                                                       # fur cuff at the top of the boot
                    cap((a[0] + (b[0] - a[0]) * 0.50, a[1] + (b[1] - a[1]) * 0.50), (a[0] + (b[0] - a[0]) * 0.56, a[1] + (b[1] - a[1]) * 0.56), 6.0 * hv * S * 0.85, self._pal((158, 112, 70)))
            else:
                an = J[side + "_ankle"]
                toe = ((an[0] + 4.4 * math.cos(yh)) * S, (an[1] + 0.9) * S)
                cap((an[0] * S, an[1] * S), toe, 4.6 * hv * S * 0.85, shade(boot, 1.0))
        else:
            side = name[:2]
            k = 1.0 if side == "sw" else 0.85
            if name.endswith("_upper"):
                cap(P(side + "_shoulder"), P(side + "_elbow"), 4.9 * hv * S * 0.95, shade(tunic, 1.18 * k))
            else:
                a, b = P(side + "_elbow"), P(side + "_hand")
                mid = (a[0] + (b[0] - a[0]) * 0.4, a[1] + (b[1] - a[1]) * 0.4)
                cap(a, mid, 4.5 * hv * S * 0.95, shade(tunic, 1.18 * k))
                cap(mid, b, 4.6 * hv * S * 0.95, shade(tuple(min(255, c * 1.12 + 6) for c in bracer), k))
                r = 2.46 * hv * S
                hand = self._pal(L.skin)
                for col, rr in ((self._pal((83, 47, 24)), r + 1.5), (hand, r)):
                    d.ellipse([b[0] - rr, b[1] - rr, b[0] + rr, b[1] + rr], fill=col + (255,))
        return np.array(img)

    # the axe in cells, relative to the rear hand: t along the haft, w across it (+w = the edge side, scaled by hflip so it can roll over)
    AXE_HEAD = [(16.0, 1.5), (15.3, 4.6), (12.8, 9.6), (15.6, 11.4), (19.2, 12.1), (22.6, 11.2), (24.0, 9.7), (22.9, 5.2), (22.3, 1.5)]
    AXE_EDGE = [(12.8, 9.6), (15.6, 11.4), (19.2, 12.1), (22.6, 11.2), (24.0, 9.7)]
    AXE_SOCKET = [(16.6, -1.6), (16.6, 1.6), (22.5, 1.6), (22.5, -1.6)]
    AXE_POLL = [(18.0, -1.6), (18.0, -3.4), (21.4, -3.4), (21.4, -1.6)]

    def draw_axe(self, out, J, pose):
        """The axe drawn the same way in every frame: two-tone haft with a dark pommel, a bearded head with a small poll, three metal tones
        (cheek, bevel, bright cutting edge). hflip is a continuous multiplier: +-1 full face, small values show the head turning over."""
        S = 2.0
        h = J["haft"]
        a = math.radians(pose["blade"])
        f = float(pose.get("hflip", 1))
        dr = (math.cos(a), math.sin(a))
        pp = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))

        def at(t, w):
            return ((h[0] + dr[0] * t + pp[0] * w * f) * S, (h[1] + dr[1] * t + pp[1] * w * f) * S)
        wood, wood_d, wood_l = self._pal((169, 86, 42)), self._pal((83, 47, 24)), self._pal((201, 111, 39))
        cheek, bevel, edge = self._pal((185, 182, 181)), self._pal((214, 214, 216)), self._pal((232, 227, 217))
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)

        def line(p, q, w, col):
            d.line([p, q], fill=col + (255,), width=max(1, int(round(w))))
            r = w / 2.0
            for c in (p, q):
                d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col + (255,))
        line(at(-5.0, 0), at(22.8, 0), 2.0 * S, wood)                              # haft
        up = 1.0 if pp[1] < 0 else -1.0                                            # the side of the haft that faces up catches the light
        line(((h[0] + dr[0] * -3.5 + pp[0] * 0.45 * up) * S, (h[1] + dr[1] * -3.5 + pp[1] * 0.45 * up) * S),
             ((h[0] + dr[0] * 15.5 + pp[0] * 0.45 * up) * S, (h[1] + dr[1] * 15.5 + pp[1] * 0.45 * up) * S), 1.0 * S, wood_l)
        c = at(-5.2, 0)
        d.ellipse([c[0] - 1.2 * S, c[1] - 1.2 * S, c[0] + 1.2 * S, c[1] + 1.2 * S], fill=wood + (255,))          # pommel: a small knob in the haft colour
        d.polygon([at(t, w) for t, w in self.AXE_SOCKET], fill=cheek + (255,))
        d.polygon([at(t, w) for t, w in self.AXE_POLL], fill=cheek + (255,))
        res = np.array(img)
        m = Image.new("L", (G, G), 0)
        ImageDraw.Draw(m).polygon([at(t, w) for t, w in self.AXE_HEAD], fill=255)
        mask = np.asarray(m) > 0
        ys, xs = np.nonzero(mask)
        if len(xs):
            px, py = xs + 0.5, ys + 0.5
            E = [at(t, w) for t, w in self.AXE_EDGE]
            dist = np.full(len(xs), 1e9)
            for (x1, y1), (x2, y2) in zip(E[:-1], E[1:]):
                vx, vy = x2 - x1, y2 - y1
                u = np.clip(((px - x1) * vx + (py - y1) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
                dist = np.minimum(dist, np.hypot(px - (x1 + u * vx), py - (y1 + u * vy)))
            dist /= S                                                              # in cells
            col = np.where((dist < 1.05)[:, None], np.array(edge), np.where((dist < 4.2)[:, None], np.array(bevel), np.array(cheek)))
            res[ys, xs, :3] = col
            res[ys, xs, 3] = 255
        return res

    # ------------------------------------------------------------------ the other weapons, drawn the same way in every frame
    def _frame(self, J, pose, anchor="haft", ang=None):
        S = 2.0
        h = J[anchor]
        a = math.radians(pose["blade"] if ang is None else ang)
        dr = (math.cos(a), math.sin(a))
        pp = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))

        def at(t, w):
            return ((h[0] + dr[0] * t + pp[0] * w) * S, (h[1] + dr[1] * t + pp[1] * w) * S)
        up = 1.0 if pp[1] < 0 else -1.0                      # +w faces up when up = 1
        return at, up, dr, pp

    def _poly_mask(self, pts):
        m = Image.new("L", (G, G), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        return np.asarray(m) > 0

    def _line(self, d, p, q, w, col):
        d.line([p, q], fill=col + (255,), width=max(1, int(round(w))))
        r = w / 2.0
        for c in (p, q):
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col + (255,))

    def _blade_poly(self, res, at, up, poly, ridge):
        """A steel blade: the half facing up in the bevel tone, the half facing down in the cheek tone, a bright ridge along the middle."""
        S = 2.0
        cheek, bevel, edge = self._pal((185, 182, 181)), self._pal((214, 214, 216)), self._pal((232, 227, 217))
        pts = [at(t, w) for t, w in poly]
        mask = self._poly_mask(pts)
        ys, xs = np.nonzero(mask)
        if not len(xs):
            return res
        (x1, y1), (x2, y2) = at(ridge[0], 0), at(ridge[1], 0)
        vx, vy = x2 - x1, y2 - y1
        L = max(math.hypot(vx, vy), 1e-6)
        side = ((xs + 0.5 - x1) * -vy + (ys + 0.5 - y1) * vx) / L / S      # signed distance from the ridge line, cells (+ = +w side)
        side *= 1.0 if (at(0, 1)[0] - at(0, 0)[0]) * -vy + (at(0, 1)[1] - at(0, 0)[1]) * vx > 0 else -1.0
        col = np.where((np.abs(side) < 0.55)[:, None], np.array(edge), np.where((side * up > 0)[:, None], np.array(bevel), np.array(cheek)))
        res[ys, xs, :3] = col
        res[ys, xs, 3] = 255
        return res

    def draw_spear(self, out, J, pose):
        """Two-tone ash haft, a steel socket band and a leaf-shaped head with a lit ridge."""
        S = 2.0
        at, up, dr, pp = self._frame(J, pose)
        wood, wood_l = self._pal(self.look.wood), self._pal(tuple(min(255, c * 1.25 + 10) for c in self.look.wood))
        cheek = self._pal((185, 182, 181))
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)
        self._line(d, at(-8.0, 0), at(21.0, 0), 1.9 * S, wood)
        self._line(d, at(-6.5, 0.45 * up), at(18.0, 0.45 * up), 0.9 * S, wood_l)
        self._line(d, at(18.6, 0), at(21.4, 0), 3.0 * S, cheek)                     # socket band
        res = np.array(img)
        return self._blade_poly(res, at, up, [(20.8, 0), (22.2, 2.5), (25.0, 2.8), (28.2, 1.3), (29.6, 0), (28.2, -1.3), (25.0, -2.8), (22.2, -2.5)],
                                (21.4, 29.0))

    def draw_staff(self, out, J, pose):
        """Dark wooden staff, a gold cap with two prongs, and the glowing orb (light core, glow body, darker rim)."""
        S = 2.0
        at, up, dr, pp = self._frame(J, pose)
        L = self.look
        wood, wood_l = self._pal(L.wood), self._pal(tuple(min(255, c * 1.3 + 12) for c in L.wood))
        gold = self._pal(L.bracer or (206, 160, 62))
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)
        self._line(d, at(-8.0, 0), at(20.5, 0), 1.4 * S, wood)                   # slim staff (a wider one read as a club)
        self._line(d, at(-6.5, 0.3 * up), at(18.0, 0.3 * up), 0.6 * S, wood_l)
        self._line(d, at(19.2, 0), at(21.6, 0), 3.2 * S, gold)                    # cap
        for w in (-1, 1):
            self._line(d, at(21.2, 1.4 * w), at(24.6, 3.1 * w), 1.0 * S, gold)    # prongs cradling the orb
        c = at(25.4, 0)
        glow = self._pal(L.glow)
        rim = self._pal(tuple(v * 0.62 for v in L.glow))
        core = self._pal(tuple(min(255, v * 0.35 + 170) for v in L.glow))
        for col, r in ((rim, 3.5), (glow, 2.8), (core, 1.4)):
            d.ellipse([c[0] - r * S, c[1] - r * S, c[0] + r * S, c[1] + r * S], fill=col + (255,))
        return np.array(img)

    def draw_dagger(self, out, J, pose):
        """Short dagger: leather grip, brass guard and pommel, a tapering steel blade with a lit ridge."""
        S = 2.0
        at, up, dr, pp = self._frame(J, pose)
        L = self.look
        n = L.wlen
        brass, leather = self._pal((196, 150, 60)), self._pal((83, 47, 24))
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)
        self._line(d, at(-2.6, 0), at(0.8, 0), 1.6 * S, leather)                   # grip
        c = at(-3.0, 0)
        d.ellipse([c[0] - 1.1 * S, c[1] - 1.1 * S, c[0] + 1.1 * S, c[1] + 1.1 * S], fill=brass + (255,))
        self._line(d, at(1.0, -2.6), at(1.0, 2.6), 1.2 * S, brass)                 # cross guard
        res = np.array(img)
        return self._blade_poly(res, at, up, [(1.5, 1.15), (n - 2.4, 1.0), (n, 0), (n - 2.4, -1.0), (1.5, -1.15)], (1.6, n - 0.6))

    def draw_bow(self, out, J, pose):
        """Longbow at the bow hand, aimed from the draw hand through the bow hand when nocked (screen space, so the string meets the drawn hand),
        curved limbs with a dark grip wrap, the string, and the arrow while drawn."""
        S = 2.0
        L = self.look
        nock = pose.get("nock")
        h, r = J["haft"], J["sh_hand"]
        if nock is not None and nock > 2.5:
            ang = math.degrees(math.atan2(h[1] - r[1], h[0] - r[0]))
        else:
            ang = pose["blade"]
        at, up, dr, pp = self._frame(J, pose, ang=ang)
        wood, wood_l, wrap = self._pal(L.wood), self._pal(tuple(min(255, c * 1.3 + 12) for c in L.wood)), self._pal((83, 47, 24))
        string = self._pal((232, 227, 217))
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)
        limb = [(-2.8, -11.0), (-0.4, -7.5), (1.3, -3.6), (1.8, 0.0), (1.3, 3.6), (-0.4, 7.5), (-2.8, 11.0)]
        top, bot = at(*limb[0]), at(*limb[-1])
        if nock is not None and nock > 0.5:
            mid = (r[0] * S, r[1] * S)
        else:
            mid = at(-2.6, 0)
        d.line([top, mid, bot], fill=string + (255,), width=max(1, int(round(0.6 * S))))
        for p, q in zip(limb[:-1], limb[1:]):
            self._line(d, at(*p), at(*q), 1.7 * S, wood)
        for p, q in zip(limb[1:3], limb[2:4]):
            self._line(d, at(p[0] + 0.35, p[1]), at(q[0] + 0.35, q[1]), 0.7 * S, wood_l)
        self._line(d, at(1.6, -1.5), at(1.6, 1.5), 2.0 * S, wrap)                  # grip wrap
        if nock is not None and nock > 2.5:                                         # the arrow: shaft from the string, steel head, pale fletching
            shaft, fl = self._pal((201, 160, 100)), self._pal((232, 227, 217))
            tail = (mid[0] / S - h[0], mid[1] / S - h[1])
            t_tail = tail[0] * dr[0] + tail[1] * dr[1]
            self._line(d, at(t_tail, 0), at(14.5, 0), 0.8 * S, shaft)
            d.polygon([at(t_tail + 0.3, 0), at(t_tail - 1.6, 1.4), at(t_tail + 2.2, 0)], fill=fl + (255,))
            d.polygon([at(t_tail + 0.3, 0), at(t_tail - 1.6, -1.4), at(t_tail + 2.2, 0)], fill=fl + (255,))
        res = np.array(img)
        if nock is not None and nock > 2.5:
            res = self._blade_poly(res, at, up, [(14.2, 1.3), (17.8, 0), (14.2, -1.3)], (14.3, 17.4))
        return res

    def draw_weapon(self, out, J, pose):
        w = self.look.weapon
        if w == "axe":
            return self.draw_axe(out, J, pose)
        if w == "spear":
            return self.draw_spear(out, J, pose)
        if w == "staff":
            return self.draw_staff(out, J, pose)
        if w == "bow":
            return self.draw_bow(out, J, pose)
        return self.draw_dagger(out, J, pose)

    def draw_fist(self, out, J, side="sw"):
        """The near hand drawn again over the haft, so the fingers wrap the handle and the grip reads."""
        S = 2.0
        img = Image.fromarray(out)
        d = ImageDraw.Draw(img)
        b = (J[side + "_hand"][0] * S, J[side + "_hand"][1] * S)
        r = 2.46 * self.look.heavy * S
        for col, rr in ((self._pal((83, 47, 24)), r + 1.5), (self._pal(self.look.skin), r)):
            d.ellipse([b[0] - rr, b[1] - rr, b[0] + rr, b[1] + rr], fill=col + (255,))
        return np.array(img)

    def cell(self, pose):
        depth = float(pose.get("depth", 0.0))
        extra, dy = 1.0 + getattr(self, "depth_scale", 0.05) * depth, 0.0     # coming toward the viewer: slightly larger, feet stay on the ground line
        o = bp.to_cell(self.hires(pose, extra, dy), self.palette)
        tidy(o)
        self.shadow(o, pose, extra, dy)
        return o

    def shadow(self, o, pose, extra=1.0, dy=0.0):
        """The same ground shadow under every character; it shrinks as the feet leave the ground."""
        v, mir = self.pick(pose)
        p2 = mirror_pose(pose) if mir else pose
        J = b3.sh3(self.look, p2, -1 if mir else 1)
        ax = [J["ln_ankle"][0], J["lf_ankle"][0]]
        gx = sum(ax) / 2
        gx = 64 - gx if mir else gx
        gx = 32 + (gx - 32) * self.scale
        lift = max(0.0, getattr(self, "ground", 60.5) - max(J["ln_ankle"][1], J["lf_ankle"][1]))
        shrink = max(0.35, 1.0 - lift / 16.0)
        rx = SHADOW_RX * shrink * extra
        for y in range(58, 64):
            for x in range(int(gx - rx) - 1, int(gx + rx) + 2):
                if 0 <= x < 64 and ((x - gx) / rx) ** 2 + ((y - 61.2 - dy * 0.5) / (SHADOW_RY * extra * max(0.6, shrink))) ** 2 <= 1.0 and o[y, x, 3] == 0:
                    o[y, x, :3] = SHADOW
                    o[y, x, 3] = 255


def mos_locked(locked, al):
    return locked[al]
