"""cast2 animation: keyed poses -> frames at 40 ms, with hold / snap easing and follow-through on hair and cape.

A clip is a list of keys (pose, ms, ease): the pose is reached `ms` after the previous key, along `ease`:
  smooth  ease in and out     snap  fast start, soft landing (strikes)     hold  stays, then jumps
  linear  constant speed (dashes)                                          slow  slow start
Hair and cape swing come from a damped spring driven by the root's real movement, so nothing is keyed twice.

Keys may also carry, outside the joint angles:
  fx   a tuple of frame effects, used on every frame moving toward that key:
       smear (the blade's sweep since the last frame, in the weapon's family), flash (cream, ART_STYLE critical),
       dim (highlights off, ART_STYLE hurt), fade1 fade2 fade3 (death: one tone darker, ink, dark ink),
       alpha50 alpha25 gone (death: ordered drop-out)
  air  True when the figure is off the ground; otherwise the lowest pixel is planted on the ground line
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .body import STAND, build
from .figure import PALETTE, Canvas, hexrgb, tones

FRAME_MS = 40
CREAM = hexrgb(PALETTE["ink"][0])
INK = [hexrgb(c) for c in PALETTE["ink"]]
LOOKUP = {hexrgb(c): (fam, i) for fam, ramp in PALETTE.items() for i, c in enumerate(ramp)}


def ease(kind, u):
    if kind == "snap":
        return 1 - (1 - u) ** 3
    if kind == "hold":
        return 0.0 if u < 1 else 1.0
    if kind == "slow":
        return u ** 2
    if kind == "linear":
        return u
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return {k: a.get(k, STAND[k]) + (b.get(k, STAND[k]) - a.get(k, STAND[k])) * u for k in STAND}


def sample(keys, loop=False):
    """keys -> list of poses, one per FRAME_MS"""
    times = [0]
    for _, ms, _ in keys[1:]:
        times.append(times[-1] + ms)
    # every key on the frame grid, so a run of one-frame keys (flips) shows each key exactly
    times = [int(round(t / FRAME_MS)) * FRAME_MS for t in times]
    total = times[-1] + (keys[0][1] if loop else 0)
    seq = keys + ([keys[0]] if loop else [])
    tt = times + ([total] if loop else [])
    poses = []
    n = int(round(total / FRAME_MS)) + (0 if loop else 1)
    for i in range(n):
        t = min(i * FRAME_MS, total)
        j = max(k for k in range(len(tt)) if tt[k] <= t)
        if j >= len(seq) - 1:
            p = dict(STAND, **{k: v for k, v in seq[-1][0].items() if k in STAND})
            src = seq[-1][0]
        else:
            u = (t - tt[j]) / max(1, tt[j + 1] - tt[j])
            a = dict(STAND, **{k: v for k, v in seq[j][0].items() if k in STAND})
            b = dict(STAND, **{k: v for k, v in seq[j + 1][0].items() if k in STAND})
            p = mix(a, b, ease(seq[j + 1][2], u))
            src = seq[j + 1][0] if u > 0 else seq[j][0]
        p["fx"] = tuple(src.get("fx", ()))
        p["air"] = bool(src.get("air", False))
        p["launch"] = bool(src.get("launch", False))
        poses.append(p)
    return poses


def follow(poses, stiff=0.35, damp=0.55, gain=0.9):
    """hair and cape trail the root: a damped spring on the root's x and y speed"""
    vx = [0.0] + [b["x"] - a["x"] for a, b in zip(poses, poses[1:])]
    s = v = 0.0
    out = []
    for p, dv in zip(poses, vx):
        target = dv * 3.0 * gain
        v = v * damp + (target - s) * stiff
        s += v
        q = dict(p)
        q["cape"] = p["cape"] + min(5.0, max(-2.0, s * 0.35))
        q["tail"] = p["tail"] + min(6.0, max(-2.0, s * 0.45))
        out.append(q)
    return out


# ---------------------------------------------------------------------------------------------- frame effects
def _recolour(img, fn):
    out = img.copy()
    m = img[..., 3] > 0
    px = img[m][:, :3].astype(np.int64)                        # fn once per colour, not once per pixel
    colours, which = np.unique((px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2], return_inverse=True)
    new = [fn(c, LOOKUP.get(c)) for c in (((v >> 16) & 255, (v >> 8) & 255, v & 255) for v in colours.tolist())]
    if new:
        rgb = out[..., :3]
        rgb[m] = np.array(new, np.uint8)[which]
    return out


def _lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def _darker(c, fi):
    if fi is None:
        return c
    fam, i = fi
    ramp = PALETTE[fam]
    return hexrgb(ramp[min(len(ramp) - 1, i + (1 if len(ramp) == 5 else 2))])


def _to_ink(c, fi, lo):
    k = int(round((1 - _lum(c) / 255) * 7))
    return INK[max(lo, min(7, k + 1))]


def _line_like(c, fi):
    return fi is not None and (fi[1] == 4 if len(PALETTE[fi[0]]) == 5 else fi[1] >= 6)


BAYER = np.array([[0, 2], [3, 1]])


def _px(out, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= y < out.shape[0] and 0 <= x < out.shape[1]:
        out[y, x, :3], out[y, x, 3] = c, 255


def _star(out, x, y, big=False):
    for dx, dy, c in ((0, 0, CREAM), (1, 0, CREAM), (-1, 0, CREAM), (0, 1, CREAM), (0, -1, CREAM),
                      (2, 0, INK[2]), (-2, 0, INK[2]), (0, 2, INK[2]), (0, -2, INK[2])):
        _px(out, x + dx * (2 if big else 1), y + dy * (2 if big else 1), c)
        if big:
            _px(out, x + dx, y + dy, c)


def _num(fx, name):
    for f in fx:
        if f.startswith(name):
            try:
                return float(f[len(name):])
            except ValueError:
                continue
    return None


def _ring(out, cx, cy, rx, ry, c, step=6, phase=0.0, front=None, under=None):
    """an ellipse of pixels; front=True draws only the near (lower) half, False the far half;
    under: draw only on empty pixels (behind the body)"""
    for k in np.arange(0, 360, step):
        q = math.radians(k + phase)
        x, y = cx + math.cos(q) * rx, cy + math.sin(q) * ry
        if front is not None and (math.sin(q) >= 0) != front:
            continue
        xi, yi = int(round(x)), int(round(y))
        if under is not None and 0 <= yi < out.shape[0] and 0 <= xi < out.shape[1] and under[yi, xi]:
            continue
        _px(out, x, y, c)


GLYPHS = [((0, 0), (0, -1), (0, 1)), ((-1, 0), (0, 0), (1, 0)), ((0, 0), (1, -1), (-1, 1)), ((0, -1), (0, 0), (1, 0)),
          ((-1, -1), (0, 0), (1, -1)), ((0, 0),)]


def magic_circle(out, cx, cy, r, stage, fam, flat=0.32, spin=0.0, body=None):
    """a rune circle: on the ground (flat ~0.3, drawn behind the body at the back) or upright (flat < 0: seen edge-on
    toward the enemy, rx = r * |flat|). stage 1..4: a ring draws on, the inner ring and runes, the star, full glow"""
    lt, base, sh, ln = tones(fam)
    upright = flat < 0
    rx, ry = (r * -flat, r) if upright else (r, r * flat)
    st = int(stage)
    def put(x, y, c, k):
        under = None if upright else body
        if under is not None and math.sin(k) < 0:            # the far half of a ground circle goes behind the body
            xi, yi = int(round(x)), int(round(y))
            if 0 <= yi < out.shape[0] and 0 <= xi < out.shape[1] and under[yi, xi]:
                return
        _px(out, x, y, c)
    span = 360 if st > 1 else 200
    for k in np.arange(0, span, 3 if r > 8 else 6):
        q = math.radians(k + spin)
        put(cx + math.cos(q) * rx, cy + math.sin(q) * ry, lt if st < 4 else CREAM, q)
        if st >= 2:
            put(cx + math.cos(q) * rx * 0.7, cy + math.sin(q) * ry * 0.7, base, q)
    if st >= 2:                                              # runes between the rings
        for i, k in enumerate(range(0, 360, 30)):
            q = math.radians(k - spin * 1.5 + 15)
            gx, gy = cx + math.cos(q) * rx * 0.85, cy + math.sin(q) * ry * 0.85
            for dx, dy in GLYPHS[i % len(GLYPHS)]:
                put(gx + dx * (0.5 if upright else 1), gy + dy * (1 if upright else 0.5), lt if st >= 3 else sh, q)
    if st >= 3:                                              # a five-point star inside
        pts = [(cx + math.cos(math.radians(90 + 144 * i + spin)) * rx * 0.66,
                cy - math.sin(math.radians(90 + 144 * i + spin)) * ry * 0.66) for i in range(6)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for j in range(n + 1):
                u = j / max(1, n)
                put(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, base if st == 3 else lt, math.atan2(y0 + (y1 - y0) * u - cy, 1))
    if st >= 4 and not upright:                              # motes rising from the rim
        for i, k in enumerate(range(10, 360, 40)):
            q = math.radians(k + spin)
            x = cx + math.cos(q) * rx
            for j in range(1 + (i % 3)):
                _px(out, x, cy + math.sin(q) * ry - 3 - j * 3 - (i % 2) * 2, lt if j == 0 else base)


def _feet(body, ground):
    cols = np.nonzero(body[max(0, ground - 6):ground + 1].any(0))[0] if body is not None else []
    return (float(cols.mean()) if len(cols) else 40.0), (int(cols.min()) if len(cols) else 30), (int(cols.max()) if len(cols) else 50)


def stage_fx(out, fx, ctx):
    """the new large effects: afterimages, speed lines, dust, quakes, magic circles, delayed slashes, arrow rain"""
    body = ctx.get("body_mask")
    ground = ctx.get("ground", out.shape[0] - 4)
    ex, ey = ctx["enemy"]
    lt, base, sh, ln = tones(ctx["fx_fam"])
    hist = ctx.get("history", [])
    if "ghost" in fx and hist:                               # afterimages: where the body was 2 and 4 frames ago
        for age in (4, 2):
            if len(hist) < age:
                continue
            img = hist[-age][0]
            m = (img[..., 3] > 0) & (out[..., 3] == 0)
            ys, xs = np.nonzero(m)
            for y, x in zip(ys, xs):
                if (x + y) % 2 or (age == 4 and y % 2):           # a checker, sparser for the older one
                    continue
                out[y, x, :3] = sh if age == 2 else ln
                out[y, x, 3] = 255
    if "speed" in fx and body is not None:                   # speed lines streaming back from the body
        rows = np.nonzero(body.any(1))[0]
        for y in rows[1::4]:
            xs = np.nonzero(body[y])[0]
            n = 5 + (int(y) * 7) % 9
            for k in range(2, 2 + n):
                if k > n - 2 and k % 2:
                    continue
                _px(out, xs.min() - k - 2, y, INK[2] if k < n / 2 else INK[4])
    if "fall" in fx and body is not None:                    # streaks above a body falling fast
        cols = np.nonzero(body.any(0))[0]
        for x in cols[::3]:
            ys = np.nonzero(body[:, x])[0]
            n = 8 + (int(x) * 5) % 9
            for k in range(2, 2 + n):
                if k > n - 2 and k % 2:
                    continue
                _px(out, x, ys.min() - k - 1, INK[2] if k < n / 2 else INK[4])
    for name, cx_fn in (("dust", None), ("edust", None)):
        dv = _num(fx, name)
        if dv is None:
            continue
        mid, lo, hi = _feet(body, ground) if name == "dust" else (ex, ex - 6, ex + 6)
        st = int(dv)
        rad = [3, 6, 9][st - 1]
        c1, c2 = tones("umber")[0], tones("umber")[1]
        for side, x0 in ((-1, lo), (1, hi)):
            for k in range(rad):
                y = ground - (rad - k) * 0.35 * (1 if st < 3 else 0.6) - (1 if k % 3 == 0 else 0)
                x = x0 + side * (k + 1)
                if st == 3 and k % 2:
                    continue
                _px(out, x, y, c1 if k > rad // 2 else c2)
                if k > 1 and st < 3:
                    _px(out, x, y - 1, c1)
    q = _num(fx, "quake")                                    # a ground shockwave at the enemy's feet, stage 1..3
    if q is not None:
        st = int(q)
        r = [6, 13, 20][st - 1]
        _ring(out, ex, ground, r, r * 0.22, lt if st < 3 else base, step=4)
        _ring(out, ex, ground, r * 0.7, r * 0.15, CREAM if st == 1 else lt, step=6)
        for i, dx in enumerate((-9, -4, 3, 8, 12, -13)):      # cracks and flying stones
            if st >= 2:
                _px(out, ex + dx, ground - (st * 2 + i % 3) * (1 + i % 2), tones("umber")[1])
                _px(out, ex + dx + 1, ground - (st * 2 + i % 3) * (1 + i % 2), tones("umber")[2])
        for dx, dy in ((0, 0), (1, 0), (2, 1), (3, 1), (-1, 0), (-2, 1), (-3, 1), (-4, 2)):
            _px(out, ex + dx, ground + dy * 0.5, INK[5])
    for name, centre in (("circle", "self"), ("ecircle", "enemy")):
        c = _num(fx, name)
        if c is None:
            continue
        if centre == "self":
            cx = _feet(body, ground)[0]
            magic_circle(out, cx, ground - 1, 21, c, ctx["fx_fam"], 0.32, spin=c * 25, body=body)
        else:
            magic_circle(out, ex, ground - 1, 19, c, ctx["fx_fam"], 0.32, spin=c * 25)
    sg = _num(fx, "sigil")                                   # an upright rune circle in front of the weapon tip
    if sg is not None:
        sx, sy = ctx["launch"] if ctx.get("blade") is None else ctx["blade"][1]
        r = 10 if sg < 4 else 12
        cx = sx + 6
        if body is not None:                                 # clear of the body (a staff knob next to the face)
            band = body[max(0, int(sy) - r):int(sy) + r + 1]
            cols = np.nonzero(band.any(0))[0]
            if len(cols):
                cx = max(cx, cols.max() + r * 0.42 + 3)
        magic_circle(out, cx, sy, r, sg, ctx["fx_fam"], -0.42, spin=sg * 30)
    sl = _num(fx, "slashes")                                 # slashes appearing on the enemy after the blow (1..3)
    if sl is not None:
        st = int(sl)
        lines = [((-12, -16), (12, 14)), ((-12, 12), (12, -14)), ((-14, -2), (14, 0))]
        for i, ((x0, y0), (x1, y1)) in enumerate(lines[:st]):
            n = 30
            for j in range(n + 1):
                u = j / n
                w = 1 - abs(u - 0.5) * 2
                x, y = ex + x0 + (x1 - x0) * u, ey + y0 + (y1 - y0) * u
                _px(out, x, y, CREAM if i == st - 1 else lt)
                if w > 0.4:
                    _px(out, x, y + 1, lt if i == st - 1 else base)
    rn = _num(fx, "rain@")                                   # arrows raining on the enemy from above
    if rn is not None:
        for i, (dx, delay) in enumerate(((-10, 0.0), (4, 0.15), (-2, 0.3), (12, 0.1), (-16, 0.25), (8, 0.4), (-6, 0.08),
                                         (16, 0.33), (0, 0.2), (-20, 0.38))):
            u = (rn - delay) / (1 - 0.4)
            if u <= 0:
                continue
            u = min(1.0, u)
            x, y = ex + dx - 8 * (1 - u), -8 + (ground - 2 + i % 3 * 2) * u
            if u >= 1:                                       # stuck in the ground, half sunk
                y = ground - 4 + i % 3
            for k in range(11 if u < 1 else 6):
                _px(out, x - k * 0.5, y - k, tones("umber")[1] if k < 8 else tones("ember")[1])
            _px(out, x + 0.5, y + 1, tones("slate")[0])
            if u < 1:
                for k in range(3, 9):                        # a motion streak
                    _px(out, x - k * 0.5 - 2, y - k - 6, INK[3])
    return out


def apply_fx(img, fx, prev_blade, blade, ctx):
    out = img.copy()
    ctx["blade"] = blade
    out = stage_fx(out, fx, ctx)
    blade_fam, fx_fam = ctx["blade_fam"], ctx["fx_fam"]
    if "smear" in fx and prev_blade is not None and blade is not None:
        sm = Image.new("L", (img.shape[1], img.shape[0]), 0)
        d = ImageDraw.Draw(sm)
        (h0, t0), (h1, t1) = prev_blade, blade
        a0 = math.atan2(t0[1] - h0[1], t0[0] - h0[0])
        a1 = math.atan2(t1[1] - h1[1], t1[0] - h1[0])
        dturn = (math.degrees(a1 - a0) + 180) % 360 - 180
        turn = abs(dturn)
        if turn < 25:
            # the sweep between the two blade positions, plus a tapering streak behind the tip
            d.polygon([h0, t0, t1, h1], fill=1)
            d.line([t0, t1], fill=1, width=3)
        else:
            # a swing: a fan about the current hilt, from the old blade direction to the new one (the body's own
            # travel is left out, so a cut made on the run does not smear back along the path)
            L0 = math.hypot(t0[0] - h0[0], t0[1] - h0[1])
            L1 = math.hypot(t1[0] - h1[0], t1[1] - h1[1])
            n = max(2, int(turn / 8))
            pts = [h1]
            for i in range(n + 1):
                u = i / n
                q = a0 + math.radians(dturn) * u
                L = L0 + (L1 - L0) * u
                pts.append((h1[0] + math.cos(q) * L, h1[1] + math.sin(q) * L))
            d.polygon(pts, fill=1)
        m = (np.array(sm) > 0) & (out[..., 3] == 0)
        if turn < 25:
            # a thrust: keep only the part ahead of the hilt, so the streak does not trail back through the body
            L = math.hypot(t1[0] - h1[0], t1[1] - h1[1]) or 1.0
            ux, uy = (t1[0] - h1[0]) / L, (t1[1] - h1[1]) / L
            yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
            m &= ((xx - h1[0]) * ux + (yy - h1[1]) * uy) > 3
        else:
            # a swing: a crescent, so drop the inner part near the hilts
            yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
            r_in = 0.62 * math.hypot(t1[0] - h1[0], t1[1] - h1[1])
            m &= np.hypot(xx - h1[0], yy - h1[1]) > r_in
        lt, base, sh, _ = tones(blade_fam)
        ys, xs = np.nonzero(m)
        tx, ty = t1
        L1 = math.hypot(t1[0] - h1[0], t1[1] - h1[1]) or 1.0
        for y, x in zip(ys, xs):
            if turn < 25:
                near = math.hypot(x - tx, y - ty) < 5
                c = lt if near else base
            else:
                # a swing: bright at the rim and toward the new blade, dithered out toward where it came from
                r = math.hypot(x - h1[0], y - h1[1]) / L1
                q = math.atan2(y - h1[1], x - h1[0])
                u = ((math.degrees(q - a0) + 540) % 360 - 180) / dturn if dturn else 1.0
                if u < 0.3 and (x + y) % 2:
                    continue
                c = lt if (r > 0.86 or u > 0.8) else (base if r > 0.72 or u > 0.45 else sh)
            out[y, x, :3] = c
            out[y, x, 3] = 255
    if "glint" in fx and blade is not None:                # a cream star on the weapon tip (critical wind-up)
        _star(out, blade[1][0], blade[1][1])
    ex, ey = ctx["enemy"]
    b = _num(fx, "bolt")                                   # a spell bolt between the launch point and the enemy
    if b is not None:
        sx, sy = ctx["launch"]
        x, y = sx + (ex - sx) * b, sy + (ey - sy) * b
        lt, base, sh, ln = tones(fx_fam)
        for k in range(1, 7):
            _px(out, x - k * 1.0, y, sh if k > 3 else base)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (0, -1), (-1, 0)):
            _px(out, x + dx, y + dy, CREAM if (dx, dy) == (0, 0) else lt)
    lob = _num(fx, "lob") or 0.0                           # arc height of arrows and orbs (px)
    for name in ("arrow", "arrowb", "sky", "knife"):
        a = _num(fx, name + "@") if name != "arrow" else _num(fx, "arrow")
        if a is None:
            continue
        # arrow: from the launch point; sky: falls from above the enemy; knife: a thrown blade; arrowb: a second arrow
        sx, sy = ctx["launch"]
        tx, ty = ex + 12, ey
        if name == "arrowb":
            sy, ty = sy + 3, ty + 4
        if name == "sky":
            sx, sy, tx, ty = ex - 10, -6, ex + 6, ey + 2
        if name == "knife":
            tx, ty = ex + 6, ey - 2
        h = lob if name in ("arrow", "arrowb") else 0.0
        def at(u):
            return sx + (tx - sx) * u, sy + (ty - sy) * u - 4 * h * u * (1 - u)
        x, y = at(a)
        x0, y0 = at(max(0.0, a - 0.05))
        ang = math.atan2(y - y0, x - x0) if a > 0 else math.atan2(ty - sy, tx - sx)
        ux, uy = math.cos(ang), math.sin(ang)
        if "trail" in fx:                                  # a frost or fire trail in the character's fx family
            lt, base, sh, _ = tones(ctx["fx_fam"])
            for k in range(10, 22):
                if k % 2 == 0 or k < 14:
                    _px(out, x - ux * k, y - uy * k + (1 if k % 4 == 0 else 0), lt if k < 15 else base)
        if name == "knife":
            spin = a * 900
            vx, vy = math.cos(math.radians(spin)), math.sin(math.radians(spin))
            for k in range(-3, 4):
                _px(out, x + vx * k, y + vy * k, tones("slate")[0] if k > 0 else tones("umber")[2])
            continue
        for k in range(0, 10):
            _px(out, x - ux * k, y - uy * k, tones("umber")[1])
        _px(out, x + ux, y + uy, tones("slate")[0])
        _px(out, x - ux * 9 - uy, y - uy * 9 + ux, tones("ember")[1])
        _px(out, x - ux * 9 + uy, y - uy * 9 - ux, tones("ember")[1])
    o = _num(fx, "orb")                                    # a slow, wobbling orb (healer), on an arc of `lob`
    if o is not None:
        sx, sy = ctx["launch"]
        x = sx + (ex - sx) * o
        y = sy + (ey - sy) * o - 4 * lob * o * (1 - o) + math.sin(o * 18) * 2
        lt, base, sh, ln = tones(ctx["fx_fam"])
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if dx * dx + dy * dy <= 5:
                    _px(out, x + dx, y + dy, CREAM if dx * dx + dy * dy <= 1 else (lt if dx + dy < 1 else base))
        for k in (4, 7, 10):
            _px(out, x - k * (ex - sx) / max(1, abs(ex - sx)), y + math.sin(o * 18 - k * 0.5) * 2, sh)
    wv = _num(fx, "wave")                                  # a crescent of force flying from the blade (spellblade)
    if wv is not None:
        sx, sy = ctx["launch"]
        x, y = sx + (ex - sx) * wv, sy + (ey - sy) * wv
        lt, base, sh, ln = tones(ctx["fx_fam"])
        for k in range(-9, 10):
            cx = x - 4 * (1 - (k / 9.0) ** 2) * -1 - 4
            _px(out, cx + 4, y + k, CREAM if abs(k) < 4 else lt)
            _px(out, cx + 3, y + k, lt if abs(k) < 7 else base)
            _px(out, cx + 1, y + k * 0.9, base)
            if abs(k) < 6:
                _px(out, cx - 2, y + k * 0.8, sh)
    pl = _num(fx, "pillar")                                # a beam of light falling onto the enemy, stage 1..4
    if pl is not None:
        lt, base, sh, ln = tones(ctx["fx_fam"])
        st = int(pl)
        foot = ey + 24
        top, bot = {1: (0, ey - 30), 2: (0, foot), 3: (0, foot), 4: (0, foot)}[st]
        half = {1: 0, 2: 1, 3: 3, 4: 2}[st]
        for yy in range(top, int(bot)):
            for dx in range(-half - 1, half + 2):
                a = abs(dx)
                c = CREAM if a == 0 or (st == 3 and a == 1) else (lt if a < half else (base if a == half else sh))
                if a == half + 1 and (yy + dx) % 2:          # dithered soft edge
                    continue
                if st == 4 and (yy // 2 + dx) % 2:
                    continue
                _px(out, ex + dx, yy, c)
        if st >= 3:                                         # a splash ring on the ground
            for k in range(0, 360, 20):
                q = math.radians(k)
                rr = 10 if st == 3 else 13
                _px(out, ex + math.cos(q) * rr, foot + math.sin(q) * 2.5, lt if st == 3 else base)
    g = _num(fx, "gather")                                 # sparks drawn in toward the weapon tip (charging), stage 1..3
    if g is not None and blade is not None:
        lt, base, sh, ln = tones(ctx["fx_fam"])
        tx, ty = blade[1]
        rad = [14, 9, 5][int(g) - 1]
        for k in range(0, 360, 45):
            q = math.radians(k + g * 20)
            _px(out, tx + math.cos(q) * rad, ty + math.sin(q) * rad, lt if k % 90 else CREAM)
            _px(out, tx + math.cos(q) * (rad + 2), ty + math.sin(q) * (rad + 2), base)
    if "aura" in fx:                                       # a glow around the weapon (enchanted blade, holy charge)
        body = ctx.get("body_mask")
        lt, base, sh, ln = tones(ctx["fx_fam"])
        wmask = (img[..., 3] > 0) & ~(body if body is not None else False)       # the weapon only, not other effects
        grow = wmask.copy()
        H, W = wmask.shape
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                grow[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] |= wmask[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
        edge = grow & (out[..., 3] == 0)
        out[edge, :3] = lt
        out[edge, 3] = 255
    r = _num(fx, "burst")                                  # an impact bloom at the enemy, stage 1..4
    if r is not None:
        lt, base, sh, ln = tones(fx_fam)
        rad = [2, 4, 7, 9][int(r) - 1]
        for k in range(0, 360, 12 if rad > 4 else 30):
            q = math.radians(k)
            for dr, c in ((0, lt if r < 3 else base), (-1, CREAM if r < 3 else lt)):
                _px(out, ex + math.cos(q) * (rad + dr), ey + math.sin(q) * (rad + dr) * 0.8, c)
        if r <= 2:
            _star(out, ex, ey, big=r == 2)
        else:
            for k in range(0, 360, 45):
                q = math.radians(k + 22)
                _px(out, ex + math.cos(q) * (rad + 3), ey + math.sin(q) * (rad + 3) * 0.8, lt)
    if "spark" in fx:                                      # the hit: a star where the weapon meets the enemy
        sy = ey - 2 + (_num(fx, "at") or 0)
        if blade is not None:
            (hx, hy), (tx, ty) = blade
            if min(hx, tx) <= ex + 2 <= max(hx, tx) and abs(tx - hx) > 2:    # where the blade crosses the enemy
                sy = max(ey - 20, min(ey + 18, hy + (ty - hy) * (ex + 2 - hx) / (tx - hx)))
        _star(out, ex + 2, sy, big=True)
    if "dim" in fx:
        out = _recolour(out, lambda c, fi: hexrgb(PALETTE[fi[0]][1]) if fi and fi[1] == 0 else c)
    if "flash" in fx:
        body = ctx.get("body_mask")
        fl = _recolour(out, lambda c, fi: INK[4] if _line_like(c, fi) else CREAM)
        out = np.where(body[..., None], fl, out) if body is not None else fl
    if "fade1" in fx:
        out = _recolour(out, _darker)
    if "fade2" in fx:
        out = _recolour(out, lambda c, fi: _to_ink(c, fi, 4))
    if "fade3" in fx:
        out = _recolour(out, lambda c, fi: INK[6] if _lum(c) > 60 else INK[7])
    keep = {"alpha50": 2, "alpha25": 1, "gone": 0}
    for k, n in keep.items():
        if k in fx:
            H, W = out.shape[:2]
            thr = np.tile(BAYER, (H // 2 + 1, W // 2 + 1))[:H, :W]
            drop = thr >= n
            out[drop, 3] = 0
            out[drop, :3] = (255, 0, 255)
    return out


# ---------------------------------------------------------------------------------------------- rendering
WEAPON_SLOTS = None


def draw(design, pose, W, H, ox):
    """-> (image, (hilt, tip) of the main weapon, lowest row of the body without weapons)"""
    from .body import SLOTS
    cv = Canvas(W, H, (ox, H - 4))
    blade = None
    for part in build(design, pose, (ox, H - 4)):
        cv.draw(part, design)
        if part.name == "weapon":
            blade = (part.hilt, part.tip)
    wslots = {SLOTS.index("weapon"), SLOTS.index("weapon_f")}
    body = cv.a & ~np.isin(cv.owner, list(wslots))
    rows = np.nonzero(body.any(1))[0]
    return cv.image(), blade, (int(rows[-1]) if len(rows) else None), body


def shift(a, dy):
    """move rows down by dy (up if negative); what leaves the cell is dropped, not wrapped"""
    out = np.zeros_like(a)
    if a.ndim == 3:
        out[..., :3] = (255, 0, 255)
    if dy >= 0:
        out[dy:] = a[:a.shape[0] - dy]
    else:
        out[:dy] = a[-dy:]
    return out


def lowest(img):
    rows = np.nonzero(img[..., 3].any(1))[0]
    return int(rows[-1]) if len(rows) else None


def reach(design, pose, W=200, H=76, ox=40):
    """how far right of the root the weapon tip is in `pose` (pixels, with x = 0)"""
    _, blade, _, _ = draw(design, dict(STAND, **{k: v for k, v in dict(pose, x=0.0).items() if k in STAND}), W, H, ox)
    return blade[1][0] - ox


def fx_family(design):
    W = design["weapon"]
    f = design.get("fx") or W.get("gem") or W.get("blade", "slate")
    return design["materials"][f][0] if f in design["materials"] else f


ENEMY = 125


def render(design, poses, W=200, H=104, ox=30):
    ground = draw(design, dict(STAND), W, H, ox)[2]
    b = design["weapon"].get("blade", "slate")
    ctx = dict(blade_fam=design["materials"][b][0] if b in design["materials"] else b, fx_fam=fx_family(design),
               enemy=(ox + ENEMY, ground - 24), launch=(ox + 20, ground - 30), ground=ground, history=[])
    frames, prev = [], None
    for p in poses:
        img, blade, lo, body = draw(design, {k: v for k, v in p.items() if k in STAND}, W, H, ox)
        if not p.get("air") and lo is not None and lo != ground:  # plant the body's lowest pixel on the ground line
            dy = ground - lo
            img = shift(img, dy)
            body = shift(body, dy)
            if blade is not None:
                blade = ((blade[0][0], blade[0][1] + dy), (blade[1][0], blade[1][1] + dy))
        if p.get("launch") and blade is not None:          # projectiles leave from the weapon tip of this frame
            ctx["launch"] = blade[1]
        ctx["body_mask"] = body
        raw = img
        img = apply_fx(img, p.get("fx", ()), prev, blade, ctx)
        ctx["history"].append((raw, body))
        prev = blade
        frames.append(img)
    return frames


def dummy(H, ground, x):
    """a grey practice post at the enemy's centre, for judging reach in previews only"""
    post = Image.new("RGBA", (12, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(post)
    c = INK[5]
    d.rectangle([4, ground - 40, 7, ground], fill=c)
    d.rectangle([1, ground - 34, 10, ground - 22], fill=c)
    d.ellipse([3, ground - 46, 8, ground - 40], fill=c)
    return post, x - 6


def save(frames_rows, out_png, out_gif, bg=(62, 54, 80), scale=3, enemy_x=None):
    """rows: [(name, frames)] -> a sheet (one row per clip) and a gif of all clips in order"""
    H, W = frames_rows[0][1][0].shape[:2]
    cols = max(len(f) for _, f in frames_rows)
    sheet = np.zeros((H * len(frames_rows), W * cols, 4), np.uint8)
    sheet[..., :3] = (255, 0, 255)
    for r, (_, frames) in enumerate(frames_rows):
        for c, f in enumerate(frames):
            sheet[r * H:(r + 1) * H, c * W:(c + 1) * W] = f
    Image.fromarray(sheet).save(out_png)
    ground = lowest(frames_rows[0][1][0])
    ims = []
    # the post stands where the enemy's centre is
    for _, frames in frames_rows:
        for f in frames:
            t = Image.new("RGBA", (W, H), bg + (255,))
            if enemy_x is not None:
                post, px = dummy(H, ground, enemy_x)
                t.alpha_composite(post, (px, 0))
            t.alpha_composite(Image.fromarray(f))
            ims.append(t.convert("RGB").resize((W * scale, H * scale), Image.NEAREST))
        ims += [ims[-1]] * 6                                    # a short rest between clips
    ims[0].save(out_gif, save_all=True, append_images=ims[1:], duration=FRAME_MS, loop=0)


def slot_reach(design, pose, slot, W=200, H=104, ox=40):
    """how far right of the root the rightmost pixel of one body slot (shield, foot_n, ...) is in `pose`"""
    from .body import SLOTS
    cv = Canvas(W, H, (ox, H - 4))
    for part in build(design, dict(STAND, **{k: v for k, v in dict(pose, x=0.0).items() if k in STAND}), (ox, H - 4)):
        cv.draw(part, design)
    cols = np.nonzero((cv.owner == SLOTS.index(slot)).any(0))[0]
    return int(cols[-1]) - ox if len(cols) else 0
