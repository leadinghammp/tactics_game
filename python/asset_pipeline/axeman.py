#!/usr/bin/env python3
"""axeman.py - Ragnar's LEAPING SIDE SWING with a large axe, on the accepted one-painted-base puppet method.

    python axeman.py <views_dir> <out_prefix> [seed]

Principles taken from the 2026-11-18 axe references (never copied): an open, wide stance; the weapon on a big arc far from the body; torso twist
and coil before the swing; the off arm thrown out for balance; a heavy wide landing. Anatomy rules are enforced by the rig (elbows and knees flex only
one way). The axe is always drawn in the foreground and carries a dark outline.
"""
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parent))
import resource_cap as _rc  # noqa: E402,F401  (25% CPU cap and GPU duty-cycle throttle while the window in resource_cap.json is open)
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import battle3d as b3                        # noqa: E402
import battle_rig as br                      # noqa: E402
import battle_weapons as bw                  # noqa: E402
import battle_styles as bs                   # noqa: E402
import chain_gen as cg                       # noqa: E402
import battle_puppet as bp                   # noqa: E402
import puppet3d as p3                        # noqa: E402
import puppet_build as pb                    # noqa: E402

VIEW = 45
b3.WEAPON_TURN = 0.0               # the weapon stays full length and side-on: its handle must not change from frame to frame
def plant(*a, gap=8, squash=0.0, **kw):
    p = bs.plant(*a, **kw)
    p["gap"] = gap
    p["squash"] = squash                                  # hand spacing on the haft for this pose
    return p


G2 = dict(grip2=True)              # two hands on the haft: both elbows are solved against the handle
# each key: planar pose (wide stance, knees flexed the natural way, front knee deep) + (yaw, twist, hturn, depth)
TUCK_N, TUCK_F = (38, 140), (22, 132)                        # a bent-knee leap: thighs forward, shins folded back, feet under and behind the hips                        # a real tuck: thighs near horizontal, shins straight down, knees about 95 degrees
KEYS = [
    # 0 ready: very open stance, front knee bent, axe low and forward in both hands
    (plant(18, 14, (125, 150), (45, 118), sw=(65, 40), blade=-20, gap=8, **G2), (45, 0, -10, 0.0)),
    # 1 coil: deep sink on the ground, shoulders turned away, the haft cocked back at waist height (held: anticipation)
    (plant(19, 27, (136, 160), (34, 130), sw=(100, 62), blade=128, gap=8, **G2), (52, -24, -14, 0.0)),
    # 2 upswing starts (slow out of the coil): the body begins to rise; the head turns over during the fast step that follows
    (plant(19, 24, (133, 158), (37, 129), sw=(94, 56), blade=121, gap=8, **G2), (50, -18, -12, 0.05)),
    # 3 upswing, fast: the head has passed the bottom between frames and is coming up through the front
    (plant(19, 16, (120, 150), (46, 125), sw=(62, 32), blade=30, gap=8, **G2), (40, 12, -8, 0.1)),
    # 4 upswing, high: up on the toes, the axe up and out to the right
    (plant(19, 8, (110, 140), (55, 122), lift=1, sw=(34, -6), blade=-28, gap=8, **G2), (34, 28, -8, 0.15)),
    # 5 takeoff: the feet leave the ground as the axe eases into the top
    (plant(20, 2, TUCK_N, TUCK_F, lift=5, sw=(24, -12), blade=-44, gap=8, **G2), (32, 30, -8, 0.2)),
    # 6 apex: the top of the leap, the haft almost still while the wrists turn the axe over (the head is seen edge-on)
    (plant(21, 2, TUCK_N, TUCK_F, lift=8.5, sw=(22, -10), blade=-60, gap=8, **G2), (30, 32, -8, 0.2)),
    # 7 downswing begins (slow out of the apex): still near the top of the arc, falling slowly
    (plant(21.5, 4, TUCK_N, TUCK_F, lift=8, sw=(20, -12), blade=-48, gap=8, **G2), (30, 31, -8, 0.2)),
    # 8 downswing, fast: legs reach for the ground, the axe comes down in front
    (plant(22, 12, (60, 130), (40, 122), lift=5, sw=(20, -6), blade=-14, gap=8, **G2), (29, 30, -8, 0.2)),
    # 9 contact: the fastest step; feet touch, the head lands in front of the body
    (plant(26, 24, (135, 155), (30, 130), sw=(30, 2), blade=54, gap=8, squash=0.5, **G2), (27, 32, 6, 0.2)),
    # 10 squash: hips low, front knee folded, the head bites a little deeper
    (plant(27, 34, (145, 162), (22, 142), sw=(24, -6), blade=51, gap=8, squash=1.0, **G2), (26, 34, 6, 0.2)),
    # 11 recover: the axe comes out of the ground and back toward the ready
    (plant(22, 20, (130, 152), (42, 122), sw=(60, 32), blade=25, gap=8, **G2), (34, 22, 0, 0.1)),
]
# the edge leads every move; at the two direction changes (coil -> upswing, apex -> downswing) the head turns over through a narrow,
# edge-on frame instead of jumping to the other side of the haft
HFLIP = [1, 1, 1, -1, -1, -1, 0.35, 1, 1, 1, 1, 1, 1]
MS = [150, 170, 70, 50, 50, 70, 130, 70, 50, 230, 160, 140]


X_SHIFT = 3
EDGE_STEP = 26.0                # the axe edge never travels more than this many cells between frames
Y_SHIFT = -3.0                  # the painted boots sit a little below the rig's ground line: lift the whole animation so they end inside the cell


def sequence():
    poses = []
    for p, (yaw, tw, ht, dp) in KEYS:
        q = dict(p)
        q["yaw"], q["twist"], q["hturn"], q["depth"] = yaw, tw, ht, dp
        poses.append(q)
    poses.append(dict(poses[0]))
    for p in poses:
        p["root"] = (p["root"][0] + X_SHIFT, p["root"][1] + Y_SHIFT)
    for p, f in zip(poses, HFLIP):
        p["hflip"] = f
    return poses, MS + [MS[0] + 40]


def denoise(rgba, iters=2):
    """Calm a choppy generated base: recolour pixels that disagree with their whole neighbourhood, fill pinholes, drop one-pixel spurs."""
    a = rgba.copy()
    for _ in range(iters):
        al = a[..., 3] > 0
        rgb = a[..., :3].copy()
        H, W = al.shape
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if not al[y, x]:
                    continue
                cols = [tuple(rgb[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and al[y + dy, x + dx]]
                if len(cols) < 5:
                    continue
                me = tuple(rgb[y, x])
                if cols.count(me) <= 1:
                    best = max(set(cols), key=cols.count)
                    if cols.count(best) >= 4:
                        a[y, x, :3] = best
        p = np.pad(al, 1)
        nb = sum(p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        a[al & (nb <= 1), 3] = 0                             # spurs
        holes = (~al) & (nb >= 7)
        for y, x in zip(*np.nonzero(holes)):
            cols = [tuple(rgb[y + dy, x + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and 0 <= y + dy < H and 0 <= x + dx < W and al[y + dy, x + dx]]
            if cols:
                a[y, x, :3] = max(set(cols), key=cols.count)
                a[y, x, 3] = 255
    return a


def clean_frame(o, min_piece=10):
    """No stray pixels: drop small detached pieces and one-pixel spurs (run before the effects go on)."""
    for _ in range(2):
        al = o[..., 3] > 0
        lab, n = ndi.label(al, np.ones((3, 3)))
        sz = np.bincount(lab.ravel())
        small = np.isin(lab, [k for k in range(1, n + 1) if sz[k] < min_piece])
        o[small, 3] = 0
        al = o[..., 3] > 0
        p = np.pad(al, 1)
        nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        o[al & (nb <= 1), 3] = 0
        bright = o[..., :3].astype(int).sum(2) > 480
        o[al & (nb <= 2) & bright, 3] = 0          # light specks hanging off the blade rim


def outline_weapon(pup, pose, o):
    """A soft outline: each ring pixel takes a palette tone about 62% as bright as the weapon pixels beside it (never the darkest tone)."""
    depth = float(pose.get("depth", 0.0))
    hi = pup.hires(pose, 1.0 + getattr(pup, "depth_scale", 0.05) * depth, 0.0, only=("blade",))
    wcell = bp.to_cell(hi, pup.palette)
    wm = wcell[..., 3] > 0
    ring = ndi.binary_dilation(wm, np.ones((3, 3), bool)) & ~wm
    if not ring.any():
        return
    w = wm.astype(float)
    k = np.ones((3, 3))
    cnt = ndi.convolve(w, k, mode="constant")
    mean = np.stack([ndi.convolve(wcell[..., c].astype(float) * w, k, mode="constant") / np.maximum(cnt, 1) for c in range(3)], axis=2)
    pal = pup.palette.astype(float)
    for y, x in zip(*np.nonzero(ring)):
        tgt = mean[y, x] * 0.62
        o[y, x, :3] = pup.palette[np.argmin(((pal - tgt) ** 2).sum(1))]
        o[y, x, 3] = 255


def axe_edge(look, pose):
    """Midpoint of the axe's cutting edge (screen cells): along the haft to 19, then out across the head by 9 on the head side."""
    J = b3.sh3(look, pose, 1)
    h = J["haft"]
    a = math.radians(pose["blade"])
    f = pose.get("hflip", 1)
    return (h[0] + math.cos(a) * 19 + math.cos(a + math.pi / 2) * 9 * f, h[1] + math.sin(a) * 19 + math.sin(a + math.pi / 2) * 9 * f)


def axe_head(look, pose, dist=22):
    J = b3.sh3(look, pose, 1)
    h = J["haft"]
    a = math.radians(pose["blade"])
    return (h[0] + math.cos(a) * math.cos(J["_ys"] * b3.WEAPON_TURN) * dist, h[1] + math.sin(a) * dist), J


def puffs(o, x, y, n=3, size=1.0, seed=0, spread=6):
    """Dust that hugs the ground and touches the feet: flattened clusters on y 57-61."""
    DUST, DUST2 = (206, 192, 166), (164, 150, 128)
    rng = np.random.default_rng(seed)
    for k in range(n):
        cx = x + rng.uniform(-spread, spread) * size
        cy = 59.5 - rng.uniform(0, 2.0)
        rx, ry = rng.uniform(2.0, 3.2) * size, rng.uniform(1.1, 1.8) * size
        for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1 and 0 <= xx < 64 and 0 <= yy < 64 and o[yy, xx, 3] == 0:
                    o[yy, xx, :3] = DUST if (xx + yy + k) % 3 else DUST2
                    o[yy, xx, 3] = 255


def _puff(o, cx, cy, r, tone=0):
    """A round dust puff: cream body, lighter top, darker underside."""
    BODY, LIGHT, DARK = (206, 192, 166), (236, 226, 205), (150, 136, 116)
    if tone:
        BODY, LIGHT, DARK = (176, 162, 138), (206, 192, 166), (128, 116, 100)
    for yy in range(int(cy - r) - 1, int(cy + r) + 2):
        for xx in range(int(cx - r) - 1, int(cx + r) + 2):
            dd = math.hypot(xx - cx, yy - cy)
            if dd <= r and 0 <= xx < 64 and 0 <= yy < 64 and o[yy, xx, 3] == 0:
                col = LIGHT if (yy < cy - r * 0.35 and dd < r * 0.85) else DARK if yy > cy + r * 0.45 else BODY
                o[yy, xx, :3] = col
                o[yy, xx, 3] = 255


def impact(o, x, stage):
    """The slam as a puff burst: stage 0 a white flash at the head, a ring of puffs and flying chunks; stage 1 the puffs rise and spread; stage 2 they settle low and fade."""
    WHITE = (245, 248, 255)
    x = min(max(x, 12), 52)
    if stage == 0:
        spots = [(-10, 59, 2.4), (-5, 57.5, 2.8), (6, 57.5, 2.8), (11, 59, 2.4), (0, 56.5, 2.2)]
        chunks = [(-8, 52), (9, 51), (-2, 49), (4, 53)]
    elif stage == 1:
        spots = [(-14, 58.5, 3.0), (-8, 55, 3.4), (8, 55, 3.4), (14, 58.5, 3.0), (0, 53.5, 2.8)]
        chunks = [(-12, 48), (13, 47), (-5, 45), (6, 46)]
    else:
        spots = [(-17, 59, 2.6), (-10, 57.5, 2.8), (10, 57.5, 2.8), (17, 59, 2.6)]
        chunks = []
    for dx, cy, r in spots:
        cx = min(max(x + dx, 3), 60)
        _puff(o, cx, cy, r, tone=1 if stage == 2 else 0)
    for dx, cy in chunks:                                    # solid 2x2 debris
        for ox in (0, 1):
            for oy in (0, 1):
                px, py = int(min(max(x + dx, 1), 61) + ox), int(cy + oy)
                if 0 <= px < 64 and 0 <= py < 64 and o[py, px, 3] == 0:
                    o[py, px, :3] = (160, 146, 126) if (ox + oy) % 2 else (200, 186, 160)
                    o[py, px, 3] = 255


def shake(o, dx, dy):
    """Screen shake on the impact: the whole frame shifts a cell or two."""
    src = o.copy()
    o[:] = 0
    h, w = src.shape[:2]
    for y in range(h):
        for x in range(w):
            if src[y, x, 3] and 0 <= x + dx < w and 0 <= y + dy < h:
                o[y + dy, x + dx] = src[y, x]


def smear(o, poses, fi, look, n=14):
    """One curved smear that follows the axe head's path on a fast step (tapered, bright at the head)."""
    import puppet_build as pbd
    pts = []
    for k in range(n):
        ps = br.blend(poses[max(fi - 1, 0)], poses[fi], k / (n - 1))
        pts.append(axe_edge(look, ps))
    pbd.add_trail(o, pts[3:], (245, 248, 255), (200, 215, 235))


SMEAR_KEYS = (4, 9)                # the two strike steps: the rise to the top-right and the slam


def crescent(pup, o, prev, cur, n=18):
    """A solid smear: the band the outer half of the axe head swept between the previous frame and this one, widest at the head and tapering
    behind it, metal tones with a bright outer rim. Painted only on empty background, so it never covers the figure."""
    from PIL import Image, ImageDraw
    look, s = pup.look, pup.scale
    outer, inner = [], []
    for k in range(n):
        u = 0.15 + 0.85 * k / (n - 1)                              # from a little behind the last frame's head right up to this one's (the head stays on top)
        ps = br.blend(prev, cur, u)
        ps["hflip"] = cur.get("hflip", 1)
        J = b3.sh3(look, ps, 1)
        h = J["haft"]
        a = math.radians(ps["blade"])
        f = ps["hflip"]
        dr = (math.cos(a), math.sin(a)); pp = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
        t_in = 23.6 - (1.5 + 8.0 * (k / (n - 1)) ** 1.2)          # radial band (along the haft), widening toward the head
        for lst, t, w in ((outer, 23.6, 7.0), (inner, t_in, 7.0)):
            x, y = h[0] + dr[0] * t + pp[0] * w * f, h[1] + dr[1] * t + pp[1] * w * f
            lst.append((32 + (x - 32) * s, 60.5 + (y - 60.5) * s))
    K = 4                                                          # draw at 4x, then take the majority of each 4x4 block
    m = Image.new("L", (64 * K, 64 * K), 0)
    d = ImageDraw.Draw(m)
    d.polygon([(x * K, y * K) for x, y in outer + inner[::-1]], fill=1)
    d.line([(x * K, y * K) for x, y in outer], fill=2, width=K)
    a4 = np.asarray(m)
    body = (a4 >= 1).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.5
    rim = (a4 == 2).reshape(64, K, 64, K).mean(axis=(1, 3)) >= 0.3
    pal = pup.palette.astype(float)
    tone = lambda c: pup.palette[np.argmin(((pal - np.array(c, float)) ** 2).sum(1))]
    free = o[..., 3] == 0
    o[body & free, :3] = tone((214, 214, 216))
    o[body & rim & free, :3] = tone((232, 227, 217))
    o[body & free, 3] = 255


def effects(pup, poses, frames, keys=None):
    keys = keys or list(range(len(frames)))
    for fi, o in enumerate(frames):
        i = keys[fi]
        (tx, ty), J = axe_head(pup.look, poses[fi])
        an, af = J["ln_ankle"], J["lf_ankle"]
        rear = min(an[0], af[0])
        if i in SMEAR_KEYS and fi > 0:
            crescent(pup, o, poses[fi - 1], poses[fi])
        ex = min(max(axe_edge(pup.look, poses[fi])[0], 12), 52)
        if i == 9:
            impact(o, ex, 0)
            puffs(o, (an[0] + af[0]) / 2, 60, n=4, size=1.2, seed=i)
        if i == 10:
            impact(o, ex, 1)
        if i == 11:
            impact(o, ex, 2)
    for kk, (dx, dy) in ((9, (1, 0)), (10, (-1, 0))):                                # a one-cell screen shake on the impact
        if kk in keys:
            shake(frames[keys.index(kk)], dx, dy)
    for o in frames:
        a = o[..., 3] > 0
        p = np.pad(a, 1)
        nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        o[a & (nb == 0), 3] = 0


def repair_frame(o):
    """Stair-stepped rotated edges: reuse the portrait outline repair (rim pixels snap to a real dark outline tone, interior speckle goes)."""
    import portrait_finish as pf
    from PIL import Image
    al = o[..., 3] > 0
    rgb = np.where(al[..., None], o[..., :3], np.array(pf.KEY)).astype(np.uint8)
    img, _ = pf.repair(Image.fromarray(rgb), face_rows=0.0)
    out = np.asarray(img)
    keep = al & ~((out == np.array(pf.KEY)).all(2))
    o[keep, :3] = out[keep]


def build_frames(pup, poses):
    frames = []
    for pose in poses:
        o = pup.cell(pose)
        outline_weapon(pup, pose, o)
        clean_frame(o)
        repair_frame(o)
        frames.append(o)
    return frames


def step_changes(frames):
    return [((a[..., :3] != b[..., :3]).any(2) | ((a[..., 3] > 0) != (b[..., 3] > 0))).mean() * 100 for a, b in zip(frames[:-1], frames[1:])]


def main():
    vd, prefix = Path(sys.argv[1]), sys.argv[2]
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    limit = float(sys.argv[4]) if len(sys.argv) > 4 else 34.0
    ch = "ragnar"
    look = bw.LOOKS[ch]
    base = b3.view_pose(bw.BASES[ch], VIEW)
    pup = p3.Puppet3D(look, {VIEW: base}, {VIEW: denoise(np.load(vd / f"{ch}_{VIEW}_{seed}_128.npy"))}, views=(VIEW,))
    pup.ground = 60.5 + Y_SHIFT
    pup.proc = {"ln_thigh", "ln_shin", "ln_foot", "lf_thigh", "lf_shin", "lf_foot", "sw_upper", "sw_fore", "sh_upper", "sh_fore", "blade"}
    pup.depth_scale = 0.0                                     # one figure size in every frame (scaling read as wobble)
    pup.scale = 0.95                                          # the standing figure's standard scale (same as the other characters)
    poses, ms = sequence()
    SEL = list(range(12))               # 12 frames, the same count as the swordsman; no automatic in-betweens
    poses, ms = [poses[i] for i in SEL], [ms[i] for i in SEL]
    keys = list(SEL)
    frames = build_frames(pup, poses)
    added = 0
    for _ in range(0):                                         # smoothness (disabled: the frame count is fixed at 12): insert an in-between wherever one step changes too many pixels or moves the axe too far
        chg = step_changes(frames)
        edge = [axe_edge(look, p) for p in poses]
        trav = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(edge[:-1], edge[1:])]
        cand = [(max(c, 40.0 * t / EDGE_STEP), i) for i, (c, t) in enumerate(zip(chg, trav)) if (c > limit or t > EDGE_STEP) and keys[i + 1] != 11]      # the landing impact may pop
        if not cand:
            break
        for c, i in sorted(cand, reverse=True)[::-1]:           # insert from the end so indices stay valid
            mid = cg.lerp_pose(poses[i], poses[i + 1], 0.5)
            mid["hflip"] = poses[i]["hflip"]
            poses.insert(i + 1, mid)
            keys.insert(i + 1, keys[i])
            half = max(30, ms[i] // 2)
            ms[i] = half
            ms.insert(i + 1, half)
            added += 1
        frames = build_frames(pup, poses)
    effects(pup, poses, frames, keys)
    for o in frames:                                          # final pass: nothing the effects left behind may be a stray pixel
        for _ in range(3):
            al = o[..., 3] > 0
            p = np.pad(al, 1)
            nb = sum(p[1 + dy:1 + dy + 64, 1 + dx:1 + dx + 64].astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
            o[al & (nb <= 1), 3] = 0
            spk = al & (nb <= 3) & (o[..., :3].astype(int).sum(2) > 520)
            spk[44:] = False                                  # the ground dust is meant to be light
            o[spk, 3] = 0
        lab, k = ndi.label(o[..., 3] > 0, np.ones((3, 3)))
        sz = np.bincount(lab.ravel())
        o[np.isin(lab, [i for i in range(1, k + 1) if sz[i] < 4]), 3] = 0
    pb.save(frames, prefix, ms)
    chg = step_changes(frames)
    print(f"{ch}: {len(frames)} frames ({added} in-betweens added), palette {len(pup.palette)}, isolated pixels {pb.checks(frames)}, max step change {max(chg):.0f}%")


if __name__ == "__main__":
    main()
