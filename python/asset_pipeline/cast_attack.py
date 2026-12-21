#!/usr/bin/env python3
"""cast_attack.py - battle attacks for the rest of the cast on the same method as Ragnar's fable5 (axeman.py):
one painted 45-degree base, procedural limbs and weapon, 12 frames, one figure size, eased spacing with the strike as the fastest step,
smears only on strike steps, effects in solid shapes snapped to the character's locked palette.

    python cast_attack.py <char> <base_dir> <seed> <out_prefix>
Writes <out_prefix>.gif, _sheet.png, _strip.png, _frames.npy and prints a self-check (bounds, weapon-tip spacing, foot sliding, arm crossings, jump arc).
Per-character poses, timing and effects live in cast_moves.py.
"""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import axeman as ax                          # noqa: E402  (shared helpers: denoise, outline, cleanup, repair)
import battle3d as b3                        # noqa: E402
import battle_rig as br                      # noqa: E402
import battle_weapons as bw                  # noqa: E402
import puppet3d as p3                        # noqa: E402
import puppet_build as pb                    # noqa: E402

VIEW = 45
b3.WEAPON_TURN = 0.0
LIMBS = {"ln_thigh", "ln_shin", "ln_foot", "lf_thigh", "lf_shin", "lf_foot", "sw_upper", "sw_fore", "sh_upper", "sh_fore"}
TIP_T = {"spear": 29.6, "staff": 25.4, "sword": None, "bow": 0.0, "axe": 23.6}


# ------------------------------------------------------------------------------------------------ effects kit (palette-snapped, solid shapes)
class FX:
    def __init__(self, pup):
        self.pup = pup
        self.pal = pup.palette.astype(float)

    def c(self, rgb):
        return self.pup.palette[np.argmin(((self.pal - np.array(rgb, float)) ** 2).sum(1))]

    def put(self, o, x, y, rgb, over=False):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < 64 and 0 <= y < 64 and (over or o[y, x, 3] == 0):
            o[y, x, :3] = self.c(rgb)
            o[y, x, 3] = 255

    def disc(self, o, x, y, r, rgb, over=False):
        col = self.c(rgb)
        for yy in range(int(y - r) - 1, int(y + r) + 2):
            for xx in range(int(x - r) - 1, int(x + r) + 2):
                if math.hypot(xx - x, yy - y) <= r and 0 <= xx < 64 and 0 <= yy < 64 and (over or o[yy, xx, 3] == 0):
                    o[yy, xx, :3] = col
                    o[yy, xx, 3] = 255

    def bar(self, o, p, q, w, rgb, over=False):
        """A solid stroke from p to q, w cells wide (never a 1-pixel line)."""
        col = self.c(rgb)
        x0, x1 = int(min(p[0], q[0]) - w) - 1, int(max(p[0], q[0]) + w) + 2
        y0, y1 = int(min(p[1], q[1]) - w) - 1, int(max(p[1], q[1]) + w) + 2
        vx, vy = q[0] - p[0], q[1] - p[1]
        L2 = max(vx * vx + vy * vy, 1e-6)
        for yy in range(max(y0, 0), min(y1, 64)):
            for xx in range(max(x0, 0), min(x1, 64)):
                u = max(0.0, min(1.0, ((xx - p[0]) * vx + (yy - p[1]) * vy) / L2))
                if math.hypot(xx - (p[0] + u * vx), yy - (p[1] + u * vy)) <= w / 2.0 and (over or o[yy, xx, 3] == 0):
                    o[yy, xx, :3] = col
                    o[yy, xx, 3] = 255

    def c_dust(self, rgb):
        """Palette snap that never lands on a skin tone (dust must not read as flesh)."""
        skin = np.array(self.pup.look.skin, float)
        ok = np.sqrt(((self.pal - skin) ** 2).sum(1)) > 60
        d = ((self.pal - np.array(rgb, float)) ** 2).sum(1)
        d[~ok] = 1e12
        return self.pup.palette[np.argmin(d)]

    def puff(self, o, x, y, r, dark=False):
        BODY, LIGHT, DARK = ((176, 162, 138), (206, 192, 166), (128, 116, 100)) if dark else ((206, 192, 166), (236, 226, 205), (150, 136, 116))
        cb, cl, cd = self.c_dust(BODY), self.c_dust(LIGHT), self.c_dust(DARK)
        for yy in range(int(y - r) - 1, int(y + r) + 2):
            for xx in range(int(x - r) - 1, int(x + r) + 2):
                dd = math.hypot(xx - x, yy - y)
                if dd <= r and 0 <= xx < 64 and 0 <= yy < 64 and o[yy, xx, 3] == 0:
                    o[yy, xx, :3] = cl if (yy < y - r * 0.35 and dd < r * 0.85) else cd if yy > y + r * 0.45 else cb
                    o[yy, xx, 3] = 255

    def kick(self, o, x, n=3, size=1.0, seed=0, dark=False):
        """Ground dust at a foot: n puffs hugging the floor line."""
        x = min(max(x, 5.0), 59.0)                         # keep the puffs inside the cell
        rng = np.random.default_rng(seed)
        for k in range(n):
            self.puff(o, x + rng.uniform(-4, 4) * size, 58.8 - rng.uniform(0, 1.6), rng.uniform(1.8, 2.6) * size, dark)

    def spark(self, o, x, y, r=4.0, rgb=(245, 248, 255), rim=(200, 215, 235), over=False):
        """A four-point impact star, arms two cells thick (over=True draws on top of the weapon)."""
        for a in (0, 90, 180, 270):
            ar = math.radians(a)
            self.bar(o, (x, y), (x + math.cos(ar) * r, y + math.sin(ar) * r), 1.8, rim, over)
        for a in (45, 135, 225, 315):
            ar = math.radians(a)
            self.bar(o, (x, y), (x + math.cos(ar) * r * 0.55, y + math.sin(ar) * r * 0.55), 1.4, rim, over)
        self.disc(o, x, y, 1.4, rgb, over)

    def streak(self, o, x0, y, length, w=1.6, rgb=(214, 214, 216), seed=0):
        """A speed streak trailing left from (x0, y): solid, tapering (two tones)."""
        self.bar(o, (x0 - length, y), (x0, y), w, rgb)
        self.bar(o, (x0 - length * 0.45, y), (x0, y), w, (232, 227, 217))

    def thrust(self, o, tip, ang, length=7.0, w=4.0, back=3.0, rgb=(214, 214, 216), core=(232, 227, 217)):
        """A thrust flash: a solid wedge from just behind the tip (w wide) tapering to a point `length` ahead along the weapon,
        with a lighter core; drawn at 4x and majority-downsampled, painted only on empty background."""
        from PIL import Image, ImageDraw
        a = math.radians(ang)
        ux, uy, nx, ny = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        bx, by = tip[0] - ux * back, tip[1] - uy * back
        K = 4
        m = Image.new("L", (64 * K, 64 * K), 0)
        d = ImageDraw.Draw(m)
        for val, ww, ll in ((1, w, length), (2, w * 0.45, length * 0.7)):
            pts = [(bx + nx * ww / 2, by + ny * ww / 2), (tip[0] + ux * ll, tip[1] + uy * ll), (bx - nx * ww / 2, by - ny * ww / 2)]
            d.polygon([(x * K, y * K) for x, y in pts], fill=val)
        a4 = np.asarray(m)
        body = (a4 >= 1).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.5
        hi = (a4 == 2).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.5
        free = o[..., 3] == 0
        o[body & free, :3] = self.c(rgb)
        o[body & hi & free, :3] = self.c(core)
        o[body & free, 3] = 255


def weapon_point(look, pose, J, t, w=0.0):
    a = math.radians(pose["blade"])
    h = J["haft"]
    return (h[0] + math.cos(a) * t - math.sin(a) * w, h[1] + math.sin(a) * t + math.cos(a) * w)


def to_cell(pup, p):
    s = pup.scale
    return (32 + (p[0] - 32) * s, 60.5 + (p[1] - 60.5) * s)


def tip(pup, pose):
    look = pup.look
    J = b3.sh3(look, pose, 1)
    t = look.wlen if look.weapon in ("sword", "dagger") else TIP_T.get(look.weapon, 20.0)
    return to_cell(pup, weapon_point(look, pose, J, t)), J


def crescent(pup, o, prev, cur, t_out, t_span, w=0.0, n=18, tones=((214, 214, 216), (232, 227, 217))):
    """Solid smear: the band a weapon's business end swept since the previous frame, spanning radially (t_out - span .. t_out), widening
    toward the current frame and touching it, painted only on empty background."""
    from PIL import Image, ImageDraw
    look = pup.look
    outer, inner = [], []
    for k in range(n):
        u = 0.15 + 0.85 * k / (n - 1)
        ps = br.blend(prev, cur, u)
        J = b3.sh3(look, ps, 1)
        t_in = t_out - (1.2 + (t_span - 1.2) * (k / (n - 1)) ** 1.2)
        outer.append(to_cell(pup, weapon_point(look, ps, J, t_out, w)))
        inner.append(to_cell(pup, weapon_point(look, ps, J, t_in, w)))
    K = 4
    m = Image.new("L", (64 * K, 64 * K), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(x * K, y * K) for x, y in outer + inner[::-1]], fill=1)
    d.line([(x * K, y * K) for x, y in outer], fill=2, width=K)
    a4 = np.asarray(m)
    body = (a4 >= 1).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.5
    rim = (a4 == 2).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.3
    fx = FX(pup)
    free = o[..., 3] == 0
    o[body & free, :3] = fx.c(tones[0])
    o[body & rim & free, :3] = fx.c(tones[1])
    o[body & free, 3] = 255


# ------------------------------------------------------------------------------------------------ build
def regrounded(q, look):
    """Keys are authored with 11/11 legs: keep the authored lift but put the lowest foot back on the floor for this build's legs."""
    import math as _m
    def off(T, S):
        return max(T * _m.sin(_m.radians(q["ln"][0])) + S * _m.sin(_m.radians(q["ln"][1])),
                   T * _m.sin(_m.radians(q["lf"][0])) + S * _m.sin(_m.radians(q["lf"][1])))
    lift = 60 - off(11, 11) - q["root"][1]
    bo = look.bone
    q["root"] = (q["root"][0], 60 - off(bo["thigh"], bo["shin"]) - lift)
    return q


def sequence(cfg, look=None):
    poses = []
    for p, (yaw, tw, ht, dp) in cfg["keys"]:
        q = dict(p)
        if look is not None:
            q = regrounded(q, look)
        q["yaw"], q["twist"], q["hturn"], q["depth"] = yaw, tw, ht, dp
        q["root"] = (q["root"][0] + cfg.get("x_shift", 0), q["root"][1] + cfg.get("y_shift", -3.0))
        q.setdefault("hflip", 1)
        poses.append(q)
    return poses, list(cfg["ms"])


def final_clean(frames):
    for o in frames:
        for _ in range(3):
            al = o[..., 3] > 0
            p = np.pad(al, 1)
            nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
            o[al & (nb <= 1), 3] = 0
        lab, k = ndi.label(o[..., 3] > 0, np.ones((3, 3)))
        sz = np.bincount(lab.ravel())
        o[np.isin(lab, [i for i in range(1, k + 1) if sz[i] < 4]), 3] = 0


def check(pup, poses, frames, cfg):
    """What a reviewer would check, in numbers."""
    look = pup.look
    out = []
    tips, Js = [], []
    for p in poses:
        t, J = tip(pup, p)
        tips.append(t)
        Js.append(J)
    steps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(tips, tips[1:] + tips[:1])]
    strike = cfg.get("strike", [])
    big = int(np.argmax(steps[:-1])) + 1
    out.append(("weapon-tip travel into each frame", " ".join(f"{s:.0f}" for s in [steps[-1]] + steps[:-1]),
                f"largest into frame {big} (strike frames {strike})", (not strike) or big in strike))
    bad = []
    for i, o in enumerate(frames):
        a = o[..., 3] > 0
        a[57:] = False                                     # the shadow and dust rows
        if a.any():
            r = np.nonzero(a.any(1))[0]; c = np.nonzero(a.any(0))[0]
            if r.min() < 1 or c.min() < 1 or c.max() > 62:
                bad.append(f"{i}:top{r.min()}/l{c.min()}/r{c.max()}")
    out.append(("figure and weapon inside the cell", ", ".join(bad) or "all", "touching an edge = cropped", not bad))
    lift = [max(0.0, 60.0 + cfg.get("y_shift", -3.0) - max(J["ln_ankle"][1], J["lf_ankle"][1])) for J in Js]
    slides = []
    for i in range(len(Js) - 1):
        if lift[i] < 0.6 and lift[i + 1] < 0.6:
            for side in ("ln_ankle", "lf_ankle"):
                ya, yb = Js[i][side][1], Js[i + 1][side][1]
                ga = max(Js[i]["ln_ankle"][1], Js[i]["lf_ankle"][1]); gb = max(Js[i + 1]["ln_ankle"][1], Js[i + 1]["lf_ankle"][1])
                if ga - ya < 0.8 and gb - yb < 0.8:
                    slides.append((abs(Js[i][side][0] - Js[i + 1][side][0]), i + 1, side[:2]))
    w = max(slides) if slides else (0, 0, "")
    out.append(("planted-foot slide (cells)", f"{w[0]:.1f} at frame {w[1]} ({w[2]})", "< 3 unless the move is a step", w[0] < 3 or cfg.get("steps_ok")))

    def seg_x(p1, p2, p3, p4):
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
        return (ccw(p1, p3, p4) * ccw(p2, p3, p4) < 0) and (ccw(p1, p2, p3) * ccw(p1, p2, p4) < 0)
    cross = []
    for i, J in enumerate(Js):
        near = [(J["sw_shoulder"][:2], J["sw_elbow"][:2]), (J["sw_elbow"][:2], J["sw_hand"][:2])]
        far = [(J["sh_shoulder"][:2], J["sh_elbow"][:2]), (J["sh_elbow"][:2], J["sh_hand"][:2])]
        if any(seg_x(a[0], a[1], b[0], b[1]) for a in near[:1] for b in far[:1]):
            cross.append(i)
    out.append(("upper arms crossing", str(cross) if cross else "none", "want none", not cross))
    if max(lift) > 1.0:
        pk = int(np.argmax(lift))
        ok = all(lift[i] <= lift[i + 1] + 0.6 for i in range(pk)) and all(lift[i] >= lift[i + 1] - 0.6 for i in range(pk, len(lift) - 1))
        out.append(("airborne arc", " ".join(f"{v:.0f}" for v in lift), "one rise, one fall", ok))
    chg = ax.step_changes(frames)
    out.append(("largest frame-to-frame change", f"{max(chg):.0f}%", "information only (12 frames, no in-betweens)", True))
    out.append(("isolated pixels", pb.checks(frames), "want 0", pb.checks(frames) == 0))
    for name, val, want, ok in out:
        print(f"{'OK ' if ok else 'FIX'}  {name:36s} {val}   ({want})")
    return sum(1 for *_, ok in out if not ok)


def build(ch, base_dir, seed, prefix):
    import cast_moves as cm
    cfg = cm.CAST[ch]
    look = bw.LOOKS[ch]
    base = b3.view_pose(bw.BASES[ch], VIEW)
    pup = p3.Puppet3D(look, {VIEW: base}, {VIEW: ax.denoise(np.load(Path(base_dir) / f"{ch}_{VIEW}_{seed}_128.npy"))}, views=(VIEW,))
    pup.ground = 60.5 + cfg.get("y_shift", -3.0)
    pup.proc = LIMBS | {"blade"}
    pup.scale = 0.95
    pup.depth_scale = 0.0
    poses, ms = sequence(cfg, look)
    frames = ax.build_frames(pup, poses)
    cfg["effects"](pup, poses, frames, FX(pup))
    final_clean(frames)
    pb.save(frames, prefix, ms)
    print(f"{ch}: {len(frames)} frames, palette {len(pup.palette)}, max step change {max(ax.step_changes(frames)):.0f}%")
    n = check(pup, poses, frames, cfg)
    print(f"{n} checks to fix")
    return pup, poses, frames


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
